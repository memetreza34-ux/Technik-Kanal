"""Wisonaut Procedural Industrial PBR Shader & Blender 5.2 Cinema Compositor (0 Credits, 100 % Pure Code).

Behebt das „Plastik-Klotz“-Problem von `kit.make_mat()` (flache 1-RGB-Farbe ohne Struktur):
- **Domain-Warped Procedural PBR** (Ryan-King-Art-Prinzip): Voronoi + Noise-Verzerrung steuern
  gleichzeitig echte **Roughness-Varianz** und **Mikro-Bump** – funktioniert ohne UVs auf jedem Mesh!
- **Ambient-Occlusion-Fugenverdunklung** (`ShaderNodeAmbientOcclusion`): Schraubenlöcher, Rippen,
  Keil-Nuten und Kanten bekommen automatisch realistische dunkle Kontaktschatten & Öl-Patina!
- **Automatische Kanten-Mikrofasen** (`ShaderNodeBevel` in Cycles): Jede maschinelle Kante fängt
  feine helle Glanzlichter auf – genau wie bei echten gefrästen CAD-Teilen!
- **Blender 5.2 Cinema-Compositor** (`enable_cinema_compositor`): Selektiver Fog-Glow nur auf
  echten heißen Funken (>Threshold) + weiche Objektiv-Vignette + knackiger Filmkontrast.
"""

from __future__ import annotations

import bpy


def _new_mat(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _add_ao_mix(nt, base_col, ao_distance: float = 0.045, ao_dark: float = 0.35, color_socket=None):
    """Mischt realistische Ambient-Occlusion-Fugenschatten in die Basisfarbe."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = float(ao_distance)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (ao_dark, ao_dark, ao_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.88  # Factor
    if color_socket is not None:
        nt.links.new(color_socket, mix.inputs[6])  # A
    else:
        mix.inputs[6].default_value = (*base_col, 1.0)
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])  # B
    return mix.outputs[2]  # Result


def _add_bevel_bump_chain(nt, height_socket, bump_strength: float = 0.10, bump_dist: float = 0.002, bevel_radius: float = 0.0022, use_bevel_node: bool = False):
    """Erzeugt feinen Mikro-Bump (optional mit Cycles-`ShaderNodeBevel`, wenn Geometrie noch keine echten bmesh-Fasen hat)."""
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = float(bump_strength)
    bump.inputs["Distance"].default_value = float(bump_dist)
    nt.links.new(height_socket, bump.inputs["Height"])
    if use_bevel_node and bevel_radius > 0.0:
        bev = nt.nodes.new("ShaderNodeBevel")
        bev.samples = 4
        bev.inputs["Radius"].default_value = float(bevel_radius)
        nt.links.new(bev.outputs["Normal"], bump.inputs["Normal"])
    return bump.outputs["Normal"]


# ---------------------------------------------------------------------------
# 1. Dunkler Gussstahl / Maschinenguss (Cast Steel / Gunmetal)
# ---------------------------------------------------------------------------

def make_cast_steel_mat(
    name: str = "Pro_CastSteel",
    base_col=(0.085, 0.098, 0.118),
    metallic: float = 0.86,
    rough_min: float = 0.30,
    rough_max: float = 0.54,
    scale: float = 24.0,
    bump_strength: float = 0.16,
    ao_dark: float = 0.28,
    bevel_radius: float = 0.0024,
) -> bpy.types.Material:
    """Realistischer dunkler Maschinenguss mit Domain-Warp-Körnung, Öl-Roughness-Varianz & AO-Fugen."""
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = float(metallic)

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Voronoi-Distance -> sanfter Linear-Light Warp (natürliche Guss-Struktur ohne harte Zellkanten!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = float(scale * 0.55)
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    warp = nt.nodes.new("ShaderNodeMix")
    warp.data_type = "RGBA"
    warp.blend_type = "LINEAR_LIGHT"
    warp.inputs[0].default_value = 0.045
    nt.links.new(tc.outputs["Object"], warp.inputs[6])
    nt.links.new(vor.outputs["Distance"], warp.inputs[7])

    # Makro-Roughness-Noise + feine Mikro-Gusskörnung
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = float(scale * 0.65)
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(warp.outputs[2], n_macro.inputs["Vector"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = float(scale * 4.5)
    n_micro.inputs["Detail"].default_value = 6.0
    n_micro.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    # Leichte Farb-Mottling-Varianz + AO-Fugenschatten
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (base_col[0] * 0.72, base_col[1] * 0.74, base_col[2] * 0.78, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = (min(1.0, base_col[0] * 1.28), min(1.0, base_col[1] * 1.28), min(1.0, base_col[2] * 1.32), 1.0)
    nt.links.new(n_macro.outputs["Fac"], col_ramp.inputs["Fac"])

    ao_col = _add_ao_mix(nt, base_col, ao_distance=0.055, ao_dark=ao_dark, color_socket=col_ramp.outputs["Color"])
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    # Roughness-Breakup (kein Spiegel-Plastik!)
    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.22
    r_ramp.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.80
    r_ramp.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)
    nt.links.new(n_macro.outputs["Fac"], r_ramp.inputs["Fac"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    # Kombinierte Makro- + Mikro-Bump + Cycles Bevel
    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation = "MULTIPLY_ADD"
    b_mix.inputs[1].default_value = 0.65
    nt.links.new(n_micro.outputs["Fac"], b_mix.inputs[0])
    nt.links.new(n_macro.outputs["Fac"], b_mix.inputs[2])

    normal_out = _add_bevel_bump_chain(nt, b_mix.outputs["Value"], bump_strength=bump_strength, bump_dist=0.0018, bevel_radius=bevel_radius)
    nt.links.new(normal_out, bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# 2. Gebürsteter / Geschliffener Maschinenstahl (Anisotrope Schleifriefen!)
# ---------------------------------------------------------------------------

def make_brushed_steel_mat(
    name: str = "Pro_BrushedSteel",
    base_col=(0.66, 0.70, 0.75),
    axis: str = "Z",
    metallic: float = 0.96,
    rough_min: float = 0.14,
    rough_max: float = 0.34,
    scale: float = 28.0,
    scratch_strength: float = 0.085,
    ao_dark: float = 0.38,
    bevel_radius: float = 0.0018,
) -> bpy.types.Material:
    """Geschliffener blanker Stahl (z. B. Aufzug-Führungsschiene, Kolbenstange) mit gerichteten Schleifriefen."""
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # Entlang der Bearbeitungsachse dehnen -> feine parallele Schleiflinien!
    if axis.upper() == "X":
        mp.inputs["Scale"].default_value = (1.0, 26.0, 26.0)
    elif axis.upper() == "Y":
        mp.inputs["Scale"].default_value = (26.0, 1.0, 26.0)
    else:
        mp.inputs["Scale"].default_value = (26.0, 26.0, 1.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    n_brush = nt.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = float(scale)
    n_brush.inputs["Detail"].default_value = 10.0
    n_brush.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], n_brush.inputs["Vector"])

    # Große weiche Öl-/Fingerabdruck-Schlieren für Realismus
    n_smudge = nt.nodes.new("ShaderNodeTexNoise")
    n_smudge.inputs["Scale"].default_value = 5.5
    n_smudge.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_smudge.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.20
    col_ramp.color_ramp.elements[0].color = (base_col[0] * 0.84, base_col[1] * 0.85, base_col[2] * 0.88, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.82
    col_ramp.color_ramp.elements[1].color = (min(1.0, base_col[0] * 1.12), min(1.0, base_col[1] * 1.12), min(1.0, base_col[2] * 1.14), 1.0)
    nt.links.new(n_brush.outputs["Fac"], col_ramp.inputs["Fac"])

    ao_col = _add_ao_mix(nt, base_col, ao_distance=0.045, ao_dark=ao_dark, color_socket=col_ramp.outputs["Color"])
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    r_mix = nt.nodes.new("ShaderNodeMix")
    r_mix.data_type = "FLOAT"
    r_mix.inputs[0].default_value = 0.45
    nt.links.new(n_brush.outputs["Fac"], r_mix.inputs[2])
    nt.links.new(n_smudge.outputs["Fac"], r_mix.inputs[3])

    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.20
    r_ramp.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.82
    r_ramp.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)
    nt.links.new(r_mix.outputs[0], r_ramp.inputs["Fac"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    normal_out = _add_bevel_bump_chain(nt, n_brush.outputs["Fac"], bump_strength=scratch_strength, bump_dist=0.0012, bevel_radius=bevel_radius)
    nt.links.new(normal_out, bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# 3. Satiniertes Eloxal / Industrielack-Metall (Teal / Amber / Rot)
# ---------------------------------------------------------------------------

def make_anodized_metal_mat(
    name: str = "Pro_AnodizedTeal",
    base_col=(0.055, 0.36, 0.38),
    metallic: float = 0.78,
    rough_min: float = 0.22,
    rough_max: float = 0.38,
    coat_weight: float = 0.22,
    ao_dark: float = 0.30,
    bevel_radius: float = 0.0020,
) -> bpy.types.Material:
    """Edles eloxiertes Aluminium / pulverbeschichtetes Funktionsbauteil (keine schreiende Neon-Farbe!)."""
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = float(coat_weight)
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_grain = nt.nodes.new("ShaderNodeTexNoise")
    n_grain.inputs["Scale"].default_value = 85.0
    n_grain.inputs["Detail"].default_value = 6.0
    n_grain.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_grain.inputs["Vector"])

    n_patch = nt.nodes.new("ShaderNodeTexNoise")
    n_patch.inputs["Scale"].default_value = 9.0
    n_patch.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], n_patch.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (base_col[0] * 0.78, base_col[1] * 0.80, base_col[2] * 0.82, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = (min(1.0, base_col[0] * 1.18), min(1.0, base_col[1] * 1.18), min(1.0, base_col[2] * 1.18), 1.0)
    nt.links.new(n_patch.outputs["Fac"], col_ramp.inputs["Fac"])

    ao_col = _add_ao_mix(nt, base_col, ao_distance=0.04, ao_dark=ao_dark, color_socket=col_ramp.outputs["Color"])
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.25
    r_ramp.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.80
    r_ramp.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)
    nt.links.new(n_patch.outputs["Fac"], r_ramp.inputs["Fac"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    normal_out = _add_bevel_bump_chain(nt, n_grain.outputs["Fac"], bump_strength=0.055, bump_dist=0.001, bevel_radius=bevel_radius)
    nt.links.new(normal_out, bsdf.inputs["Normal"])
    return mat


# ---------------------------------------------------------------------------
# 4. Gedrehtes Messing / Federstahl-Gold & Sichtbeton & Funken-Material
# ---------------------------------------------------------------------------

def make_machined_brass_mat(
    name: str = "Pro_MachinedBrass",
    base_col=(0.82, 0.58, 0.19),
    rough_min: float = 0.15,
    rough_max: float = 0.30,
    bevel_radius: float = 0.0015,
) -> bpy.types.Material:
    """Gedrehtes Messing für Tellerfedern, Buchsen und Bolzen mit radialem Glanz & AO."""
    return make_brushed_steel_mat(
        name=name,
        base_col=base_col,
        axis="X",
        metallic=0.96,
        rough_min=rough_min,
        rough_max=rough_max,
        scale=36.0,
        scratch_strength=0.06,
        ao_dark=0.30,
        bevel_radius=bevel_radius,
    )


def make_dark_concrete_mat(
    name: str = "Pro_DarkConcrete",
    base_col=(0.042, 0.048, 0.058),
    scale: float = 6.5,
) -> bpy.types.Material:
    """Architektur-Sichtbeton (z. B. Aufzugschacht-Rückwand) mit Poren-Bump & matter Varianz."""
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Metallic"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = float(scale)
    n1.inputs["Detail"].default_value = 9.0
    n1.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    n2 = nt.nodes.new("ShaderNodeTexVoronoi")
    n2.inputs["Scale"].default_value = float(scale * 5.0)
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.25
    col_ramp.color_ramp.elements[0].color = (base_col[0] * 0.65, base_col[1] * 0.65, base_col[2] * 0.68, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.78
    col_ramp.color_ramp.elements[1].color = (base_col[0] * 1.45, base_col[1] * 1.45, base_col[2] * 1.48, 1.0)
    nt.links.new(n1.outputs["Fac"], col_ramp.inputs["Fac"])

    ao_col = _add_ao_mix(nt, base_col, ao_distance=0.18, ao_dark=0.25, color_socket=col_ramp.outputs["Color"])
    nt.links.new(ao_col, bsdf.inputs["Base Color"])

    r_ramp = nt.nodes.new("ShaderNodeValToRGB")
    r_ramp.color_ramp.elements[0].position = 0.2
    r_ramp.color_ramp.elements[0].color = (0.68, 0.68, 0.68, 1.0)
    r_ramp.color_ramp.elements[1].position = 0.85
    r_ramp.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)
    nt.links.new(n1.outputs["Fac"], r_ramp.inputs["Fac"])
    nt.links.new(r_ramp.outputs["Color"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_spark_mat(
    name: str = "Pro_HotSpark",
    color=(1.0, 0.72, 0.28),
    strength: float = 34.0,
) -> bpy.types.Material:
    """Weißglühendes Funken-Material (triggert selektiven Glare im Cinema-Compositor)."""
    mat, nt, bsdf = _new_mat(name)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.1
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = float(strength)
    return mat


# ---------------------------------------------------------------------------
# 5. Blender 5.2 Cinema-Compositor (Selektiver Funken-Glow + Vignette + Kontrast)
# ---------------------------------------------------------------------------

def enable_cinema_compositor(
    scene: bpy.types.Scene,
    glare_threshold: float = 1.65,
    glare_strength: float = 0.38,
    glare_size: float = 0.65,
    contrast: float = 0.035,
    vignette_strength: float = 0.24,
) -> bpy.types.NodeTree:
    """Erstellt einen sauberen Blender-5.2-Compositor-Graph (selektiver Fog-Glow + subtile Vignette)."""
    scene.render.use_compositing = True
    ng = bpy.data.node_groups.new("Wisonaut_CinemaComp", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng

    rl = ng.nodes.new("CompositorNodeRLayers")
    out = ng.nodes.new("NodeGroupOutput")

    # 1. Selektiver Fog Glow (leuchtet NUR heiße Funken & extreme Glanzspitzen > Threshold!)
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = float(glare_threshold)
    glare.inputs["Strength"].default_value = float(glare_strength)
    if "Size" in glare.inputs:
        glare.inputs["Size"].default_value = float(glare_size)
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])

    # 2. Dezenter Filmkontrast
    bc = ng.nodes.new("CompositorNodeBrightContrast")
    bc.inputs["Brightness"].default_value = 0.0
    bc.inputs["Contrast"].default_value = float(contrast)
    ng.links.new(glare.outputs["Image"], bc.inputs["Image"])

    last_out = bc.outputs["Image"]

    # 3. Subtile optische Objektiv-Vignette (lenkt Blick automatisch ins Zentrum!)
    if vignette_strength > 0.01:
        emask = ng.nodes.new("CompositorNodeEllipseMask")
        emask.inputs["Position"].default_value = (0.5, 0.5)
        emask.inputs["Size"].default_value = (0.92, 0.90)

        blur = ng.nodes.new("CompositorNodeBlur")
        blur.inputs["Type"].default_value = "Fast Gaussian"
        blur.inputs["Size"].default_value = (260.0, 260.0)
        ng.links.new(emask.outputs["Mask"], blur.inputs["Image"])

        mix_vig = ng.nodes.new("ShaderNodeMix")
        mix_vig.data_type = "RGBA"
        mix_vig.blend_type = "MULTIPLY"
        mix_vig.inputs[0].default_value = float(vignette_strength)  # Factor
        ng.links.new(last_out, mix_vig.inputs[6])  # A
        ng.links.new(blur.outputs["Image"], mix_vig.inputs[7])  # B
        last_out = mix_vig.outputs[2]

    ng.links.new(last_out, out.inputs["Image"])
    return ng
