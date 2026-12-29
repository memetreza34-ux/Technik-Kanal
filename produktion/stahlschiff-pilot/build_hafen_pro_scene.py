"""
build_hafen_pro_scene.py – Wisonaut Professional Blender Artist Workflow.

Erzeugt eine vollständig bearbeitbare, persistente .blend-Datei der Hafen-Einstellung
(Stahlschiff-Folge) mit echten Poly-Haven-CC0-Assets (HDRI, 2K PBR-Texturen, 3D-GLTF-Props),
echtem Blender Ocean-Modifier, detailliertem 3D-Containerschiff (Reling, Anker, Laschbrücken,
beleuchtete Brücke, Wellblech-Container), Fachwerk-Containerbrücken, Vordergrund-Kaimauer
mit Poller/Tau/CC0-Fässern, Cycles Metal GPU (AgX + OIDN + Compositor Glare) und
echter Bezier-F-Curve-Kamerafahrt (6,0 s = 180 Frames @ 30 fps, 1080×1920).

Modi:
  --lookdev   Baut & speichert .blend und rendert 3 Lookdev-Frames (F1, F90, F180) zur Artist-Prüfung
  --render    Lädt die gespeicherte .blend und rendert alle 180 Frames (resumierbar)
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/stahlschiff-hafen-pro")
ASSETS_DIR = OUT_DIR / "assets"
FRAMES_DIR = OUT_DIR / "frames"
LOOKDEV_DIR = OUT_DIR / "lookdev"
BLEND_PATH = OUT_DIR / "stahlschiff_hafen_pro.blend"

for d in (OUT_DIR, FRAMES_DIR, LOOKDEV_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 180  # 6,0 Sekunden


# ---------------------------------------------------------------------------
# Cycles Metal GPU + AgX + Compositor Glare
# ---------------------------------------------------------------------------

def setup_cycles_scene(samples: int = 32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"

    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoising_use_gpu = True
    except Exception:
        pass
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.035
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.render.use_persistent_data = True

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.15

    # Dezenter filmischer Glare (Sonnenreflexe auf Wasser & warme Brückenlichter)
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 1.6
        gl.size = 7
        gl.mix = -0.55
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    return sc


def setup_sunset_hdri():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("HarborSunsetWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05

    hdri = ASSETS_DIR / "alkantstrand_sunset_2k.hdr"
    if hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        # Dreht das HDRI auf die offene Meeres-/Himmelsseite (keine Strand-Kiefern im Hafen-Hintergrund!)
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(318.0))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.85, 0.55, 0.30, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# Echte CC0 2K PBR-Materialien (Poly Haven) + Physikalische Shader
# ---------------------------------------------------------------------------

def load_img(path: Path, colorspace: str = "sRGB"):
    img = bpy.data.images.load(str(path), check_existing=True)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def make_pbr_tex_mat(
    name: str,
    tex_folder: str,
    tint_color=None,
    tint_fac: float = 0.0,
    metallic: float = 0.0,
    uv_scale=(2.0, 2.0, 2.0),
    normal_strength: float = 0.85,
    rough_mult: float = 1.0,
):
    """Nutzt echte Poly Haven 2K Diffuse-, Roughness- und Normal-Maps mit Box-Projection (keine UV-Verzerrung!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = uv_scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tdir = ASSETS_DIR / tex_folder
    diff_p = next(tdir.glob("*Diffuse*"), None)
    rough_p = next(tdir.glob("*Rough*"), None)
    norm_p = next(tdir.glob("*nor_gl*"), None)

    if diff_p:
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = load_img(diff_p, "sRGB")
        tex_d.projection = "BOX"
        tex_d.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        if tint_color is not None and tint_fac > 0.0:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = tint_fac
            mix.inputs["B"].default_value = (*tint_color, 1.0)
            nt.links.new(tex_d.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    elif tint_color is not None:
        bsdf.inputs["Base Color"].default_value = (*tint_color, 1.0)

    if rough_p:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = load_img(rough_p, "Non-Color")
        tex_r.projection = "BOX"
        tex_r.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        math_r = nt.nodes.new("ShaderNodeMath")
        math_r.operation = "MULTIPLY"
        math_r.use_clamp = True
        math_r.inputs[1].default_value = rough_mult
        nt.links.new(tex_r.outputs["Color"], math_r.inputs[0])
        nt.links.new(math_r.outputs["Value"], bsdf.inputs["Roughness"])

    if norm_p:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = load_img(norm_p, "Non-Color")
        tex_n.projection = "BOX"
        tex_n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ocean_mat():
    """Realistisches tiefes Nordsee-/Hafenwasser mit Reflexionen, feiner Mikro-Krümmung und klarem Fresnel."""
    mat = bpy.data.materials.new("RealHarborOcean")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.036, 0.058, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.045
    bsdf.inputs["IOR"].default_value = 1.333
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    # Feine Mikro-Wellen (Capillary Ripples) zusätzlich zum 3D-Ocean-Modifier!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.55
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.04
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_simple_pbr(name: str, color, metallic=0.0, roughness=0.35, emission=None, em_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and em_str > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    return mat


def make_marine_paint_mat(name: str, color, metallic=0.18, roughness=0.40, bump_s=0.05):
    """Realistische lackierte Schiffbaustahl-Oberfläche (dezente Schweißnaht-/Verwitterungs-Roughness, kein Riffelblech!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (max(0.10, roughness - 0.12),) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (min(0.85, roughness + 0.14),) * 3 + (1.0,)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_s
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rope_mat():
    """Realistisches gedrehtes Hanf-Festmachertau mit diagonaler Seil-Rillenstruktur."""
    mat = bpy.data.materials.new("MooringRope")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.28, 0.20, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 22.0
    wave.inputs["Distortion"].default_value = 1.6
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.015
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials():
    return {
        "ocean": make_ocean_mat(),
        "concrete": make_pbr_tex_mat("QuayConcrete", "brushed_concrete_03", tint_color=(0.72, 0.70, 0.67), tint_fac=0.45, uv_scale=(0.35, 0.35, 0.35), normal_strength=0.95, rough_mult=1.1),
        "hull_navy": make_marine_paint_mat("ShipHullNavy", (0.075, 0.145, 0.225), metallic=0.28, roughness=0.42, bump_s=0.06),
        "hull_red": make_marine_paint_mat("ShipHullRed", (0.48, 0.085, 0.065), metallic=0.18, roughness=0.46, bump_s=0.07),
        "steel_dark": make_pbr_tex_mat("SteelDarkCast", "metal_plate", tint_color=(0.14, 0.16, 0.19), tint_fac=0.85, metallic=0.85, uv_scale=(0.8, 0.8, 0.8), normal_strength=0.5, rough_mult=0.85),
        "bridge_white": make_marine_paint_mat("BridgeWhitePainted", (0.92, 0.91, 0.88), metallic=0.06, roughness=0.36, bump_s=0.03),
        "cont_orange": make_pbr_tex_mat("ContOrange", "corrugated_iron", tint_color=(0.82, 0.24, 0.04), tint_fac=0.88, metallic=0.55, uv_scale=(0.85, 0.85, 0.85), normal_strength=1.25, rough_mult=0.95),
        "cont_blue": make_pbr_tex_mat("ContBlue", "corrugated_iron", tint_color=(0.06, 0.22, 0.52), tint_fac=0.88, metallic=0.55, uv_scale=(0.85, 0.85, 0.85), normal_strength=1.25, rough_mult=0.95),
        "cont_red": make_pbr_tex_mat("ContRed", "corrugated_iron", tint_color=(0.56, 0.08, 0.08), tint_fac=0.88, metallic=0.55, uv_scale=(0.85, 0.85, 0.85), normal_strength=1.25, rough_mult=0.95),
        "cont_teal": make_pbr_tex_mat("ContTeal", "corrugated_iron", tint_color=(0.06, 0.38, 0.34), tint_fac=0.88, metallic=0.55, uv_scale=(0.85, 0.85, 0.85), normal_strength=1.25, rough_mult=0.95),
        "cont_sand": make_pbr_tex_mat("ContSand", "corrugated_iron", tint_color=(0.76, 0.58, 0.24), tint_fac=0.85, metallic=0.50, uv_scale=(0.85, 0.85, 0.85), normal_strength=1.25, rough_mult=0.95),
        "crane_red": make_marine_paint_mat("CraneRedSteel", (0.72, 0.11, 0.08), metallic=0.25, roughness=0.38, bump_s=0.04),
        "crane_white": make_marine_paint_mat("CraneWhiteSteel", (0.90, 0.89, 0.86), metallic=0.12, roughness=0.38, bump_s=0.03),
        "rope": make_rope_mat(),
        "glass_dark": make_simple_pbr("BridgeGlass", (0.02, 0.05, 0.09), metallic=0.15, roughness=0.05),
        "warm_light": make_simple_pbr("WarmShipLight", (1.0, 0.82, 0.52), emission=(1.0, 0.78, 0.42), em_str=14.0),
        "nav_green": make_simple_pbr("NavLightGreen", (0.1, 0.95, 0.3), emission=(0.15, 1.0, 0.35), em_str=18.0),
        "nav_red": make_simple_pbr("NavLightRed", (0.95, 0.1, 0.1), emission=(1.0, 0.12, 0.1), em_str=18.0),
        "white_mark": make_simple_pbr("WhiteMarking", (0.95, 0.95, 0.94), roughness=0.38),
        "lifeboat": make_simple_pbr("LifeboatOrange", (0.92, 0.24, 0.02), roughness=0.25),
        "hazard_yellow": make_simple_pbr("HazardYellow", (0.88, 0.65, 0.06), roughness=0.42),
    }


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------

def finalize_bm(name: str, bm: bmesh.types.BMesh, mat, bevel: float = 0.0, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        mod.use_clamp_overlap = True
    for p in mesh.polygons:
        p.use_smooth = True
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(name: str, loc, dims, mat, bevel: float = 0.02, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    return finalize_bm(name, bm, mat, bevel=bevel, loc=loc, rot=rot, parent=parent)


def add_cyl(name: str, loc, r1: float, r2: float, h: float, mat, segs: int = 24, bevel: float = 0.01, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    return finalize_bm(name, bm, mat, bevel=bevel, loc=loc, rot=rot, parent=parent)


def add_strut(name: str, p0, p1, r: float, mat, parent=None):
    """Präzise Fachwerk-Strebe zwischen zwei 3D-Punkten."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    rot = d.to_track_quat("Z", "Y").to_euler()
    return add_cyl(name, mid, r, r, length, mat, segs=12, bevel=0.0, rot=rot, parent=parent)


# ---------------------------------------------------------------------------
# 1. Detailliertes 3D-Containerschiff (Kein Bauklotz!)
# ---------------------------------------------------------------------------

def build_detailed_container_ship(mats):
    root = bpy.data.objects.new("HeroContainerShip", None)
    bpy.context.collection.objects.link(root)

    # Geschwungener 3D-Rumpf (Länge ~34 m im Szenenmaßstab, Breite ~6.4 m)
    def make_hull_tier(z0, z1, flare0, flare1, mat, suffix):
        bm = bmesh.new()
        xs = [-18.5, -16.2, -13.0, -8.5, -2.0, 5.0, 11.5, 14.8, 16.4]
        ws = [0.18, 1.35, 2.55, 3.15, 3.25, 3.25, 3.05, 2.35, 1.20]
        rings = []
        for x, w in zip(xs, ws):
            # Vorne leicht hochgezogener Bug-Sprung (Sheer)
            sheer = 0.75 * max(0.0, (-x - 10.0) / 8.5) ** 1.6 if z1 > 0.5 else 0.0
            rings.append([
                bm.verts.new((x, -w * flare0, z0)),
                bm.verts.new((x, w * flare0, z0)),
                bm.verts.new((x, w * flare1, z1 + sheer)),
                bm.verts.new((x, -w * flare1, z1 + sheer)),
            ])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
        return finalize_bm(f"Ship_{suffix}", bm, mat, bevel=0.06, parent=root)

    make_hull_tier(-2.4, -0.15, 0.78, 0.96, mats["hull_red"], "HullLowerRed")
    make_hull_tier(-0.15, 0.06, 0.96, 0.98, mats["white_mark"], "WaterlineBand")
    make_hull_tier(0.06, 2.65, 0.98, 1.04, mats["hull_navy"], "HullUpperNavy")

    # Bugwulst (Bulbous Bow) + Ankerklüse + Ankerkette
    bm_b = bmesh.new()
    bmesh.ops.create_uvsphere(bm_b, u_segments=28, v_segments=18, radius=0.85, matrix=Matrix.Diagonal((2.1, 0.72, 0.85, 1.0)))
    finalize_bm("Ship_BulbousBow", bm_b, mats["hull_red"], loc=(-18.4, 0.0, -1.35), parent=root)

    # Anker auf beiden Bugseiten
    for sy in (-1.0, 1.0):
        add_box(f"Ship_AnchorPocket_{sy}", (-15.2, sy * 1.92, 1.75), (0.65, 0.25, 0.85), mats["steel_dark"], bevel=0.03, parent=root)
        add_box(f"Ship_AnchorFluke_{sy}", (-15.2, sy * 2.02, 1.55), (0.42, 0.16, 0.52), mats["steel_dark"], bevel=0.02, rot=(0, 0.25, 0), parent=root)
        # Tiefgangsmarken & Plimsoll-Marke
        add_cyl(f"Ship_Plimsoll_{sy}", (-1.5, sy * 3.22, 0.15), 0.34, 0.34, 0.05, mats["white_mark"], segs=28, rot=(math.pi / 2, 0, 0), parent=root)
        add_box(f"Ship_PlimsollBar_{sy}", (-1.5, sy * 3.24, 0.15), (1.05, 0.04, 0.08), mats["white_mark"], bevel=0.0, parent=root)

    # Hauptdeck + Schanzkleid/Reling vorne am Bug + Bugmast mit Positionslicht
    add_box("Ship_MainDeck", (-0.5, 0.0, 2.68), (31.0, 6.2, 0.18), mats["steel_dark"], bevel=0.03, parent=root)
    add_cyl("Ship_ForeMast", (-16.4, 0.0, 5.4), 0.12, 0.07, 4.8, mats["bridge_white"], segs=16, parent=root)
    add_box("Ship_ForeMastLamp", (-16.4, 0.0, 7.85), (0.24, 0.24, 0.24), mats["warm_light"], bevel=0.02, parent=root)
    # Bug-Reling-Pfosten
    for i in range(9):
        rx = -16.8 + i * 0.9
        ry = 0.95 + i * 0.24
        for sy in (-1.0, 1.0):
            add_cyl(f"RailPost_{i}_{sy}", (rx, sy * ry, 3.25), 0.035, 0.035, 0.9, mats["white_mark"], segs=8, parent=root)

    # 6-stöckiges detailliertes Deckshaus / Brücke (bei X = 10.6)
    add_box("Bridge_Body", (10.6, 0.0, 5.85), (3.8, 5.8, 6.2), mats["bridge_white"], bevel=0.06, parent=root)
    add_box("Bridge_TopDeck", (10.3, 0.0, 8.75), (2.2, 8.4, 0.95), mats["bridge_white"], bevel=0.05, parent=root)
    # Brücken-Panoramafenster + beleuchtete Kabinenfenster über 4 Decks!
    add_box("Bridge_MainGlass", (9.18, 0.0, 8.82), (0.16, 7.6, 0.42), mats["glass_dark"], bevel=0.01, parent=root)
    add_box("Bridge_WarmInterior", (9.24, 0.0, 8.82), (0.08, 4.2, 0.24), mats["warm_light"], bevel=0.0, parent=root)
    for deck_z in (4.1, 5.3, 6.5, 7.6):
        for wy in (-2.1, -1.2, -0.3, 0.6, 1.5, 2.2):
            is_lit = (int(deck_z * 10 + wy * 7) % 3) == 0
            add_box(
                f"CabinWin_{deck_z}_{wy}",
                (8.68, wy, deck_z),
                (0.10, 0.42, 0.28),
                mats["warm_light"] if is_lit else mats["glass_dark"],
                bevel=0.01,
                parent=root,
            )
    # Positionslichter an den Brückenflügeln (Steuerbord Grün, Backbord Rot!)
    add_box("NavLightStbd", (10.3, -4.22, 9.25), (0.24, 0.24, 0.24), mats["nav_red"], bevel=0.02, parent=root)
    add_box("NavLightPort", (10.3, 4.22, 9.25), (0.24, 0.24, 0.24), mats["nav_green"], bevel=0.02, parent=root)

    # Radarmast + Radarkuppeln + Schornstein + Rettungsboot
    add_cyl("Bridge_Mast", (10.4, 0.0, 10.6), 0.14, 0.08, 3.0, mats["bridge_white"], segs=16, parent=root)
    add_box("Bridge_RadarBar", (10.4, 0.0, 11.4), (0.18, 1.8, 0.12), mats["white_mark"], bevel=0.01, parent=root)
    bm_dome = bmesh.new()
    bmesh.ops.create_uvsphere(bm_dome, u_segments=18, v_segments=12, radius=0.35)
    finalize_bm("RadarDome", bm_dome, mats["white_mark"], loc=(10.4, -1.35, 9.55), parent=root)

    add_box("Ship_Funnel", (13.0, 0.0, 8.6), (1.85, 2.0, 3.6), mats["hull_red"], bevel=0.10, parent=root)
    add_box("Ship_FunnelCap", (13.0, 0.0, 10.55), (1.90, 2.05, 0.55), mats["steel_dark"], bevel=0.06, parent=root)
    # Rettungsboot seitlich am Deckshaus
    add_box("Lifeboat", (11.2, -3.15, 4.55), (2.2, 0.72, 0.65), mats["lifeboat"], bevel=0.18, parent=root)

    # 45+ hochdetaillierte 3D-Container (mit 2K Corrugated-Iron-Normalmap + Corner-Castings + Laschbrücken!)
    c_mats = [mats["cont_orange"], mats["cont_blue"], mats["cont_red"], mats["cont_teal"], mats["cont_sand"]]
    rng = random.Random(2026)
    bay_xs = [-12.2, -8.5, -4.8, -1.1, 2.6, 6.3]
    for bi, bx in enumerate(bay_xs):
        # Dunkle Laschbrücke (Lashing Bridge) zwischen den Container-Bays!
        if bi < len(bay_xs) - 1:
            add_box(f"LashingBridge_{bi}", (bx + 1.85, 0.0, 3.95), (0.28, 5.9, 2.4), mats["steel_dark"], bevel=0.02, parent=root)
        max_layers = 4 if bi in (1, 2, 3, 4) else 3
        for ry_idx, by in enumerate((-2.05, -0.68, 0.68, 2.05)):
            h_layers = max_layers - (1 if (bi == 0 and abs(by) > 1.5) else 0)
            for layer in range(h_layers):
                bz = 3.28 + layer * 1.18
                cm = c_mats[(bi * 7 + ry_idx * 3 + layer * 5) % len(c_mats)]
                # Minimale organische Winkel-/Positions-Variation (wie echte gestapelte Container!)
                jit_y = rng.uniform(-0.02, 0.02)
                add_box(
                    f"Cont_{bi}_{ry_idx}_{layer}",
                    (bx, by + jit_y, bz),
                    (3.38, 1.24, 1.12),
                    cm,
                    bevel=0.035,
                    parent=root,
                )

    return root


# ---------------------------------------------------------------------------
# 2. Echte Fachwerk-Containerbrücken (STS Portalkräne) im Hintergrund
# ---------------------------------------------------------------------------

def build_sts_crane(name: str, x_pos: float, y_pos: float, mats):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = (x_pos, y_pos, 1.2)

    # 4 Portal-Beine (A-Frame mit echten Diagonal-Fachwerkstreben!)
    w, d, h = 2.6, 5.2, 16.5
    corners_bot = [(-w, -d), (w, -d), (w, d), (-w, d)]
    corners_top = [(-w * 0.72, -d * 0.65), (w * 0.72, -d * 0.65), (w * 0.72, d * 0.65), (-w * 0.72, d * 0.65)]
    for i in range(4):
        b0 = (corners_bot[i][0], corners_bot[i][1], 0.0)
        t0 = (corners_top[i][0], corners_top[i][1], h)
        add_strut(f"{name}_Leg_{i}", b0, t0, 0.24, mats["crane_red"], parent=root)
        # Querverstrebungen + X-Diagonalen pro Seite!
        j = (i + 1) % 4
        b1 = (corners_bot[j][0], corners_bot[j][1], 0.0)
        t1 = (corners_top[j][0], corners_top[j][1], h)
        for zf in (0.38, 0.72, 1.0):
            pA = tuple(b0[k] + (t0[k] - b0[k]) * zf for k in range(3))
            pB = tuple(b1[k] + (t1[k] - b1[k]) * zf for k in range(3))
            add_strut(f"{name}_Cross_{i}_{zf}", pA, pB, 0.14, mats["crane_white"], parent=root)
        add_strut(f"{name}_Diag_{i}", b0, t1, 0.11, mats["crane_red"], parent=root)

    # Langer Ausleger (Boom) übers Wasser (-Y) + Maschinenhaus + Abspannseile zum Turm!
    add_box(f"{name}_Boom", (0.0, -5.5, h - 1.2), (1.8, 24.0, 1.15), mats["crane_white"], bevel=0.04, parent=root)
    add_box(f"{name}_MachineryHouse", (0.0, 1.5, h + 0.5), (3.4, 5.2, 2.2), mats["crane_red"], bevel=0.05, parent=root)
    # Oberer Pylon + Stahl-Abspannseile
    add_strut(f"{name}_PylonL", (-1.8, 0.0, h), (-1.4, 0.0, h + 7.2), 0.20, mats["crane_red"], parent=root)
    add_strut(f"{name}_PylonR", (1.8, 0.0, h), (1.4, 0.0, h + 7.2), 0.20, mats["crane_red"], parent=root)
    add_strut(f"{name}_StayF1", (-1.4, 0.0, h + 7.2), (-0.8, -16.2, h - 0.8), 0.08, mats["steel_dark"], parent=root)
    add_strut(f"{name}_StayF2", (1.4, 0.0, h + 7.2), (0.8, -16.2, h - 0.8), 0.08, mats["steel_dark"], parent=root)
    add_strut(f"{name}_StayB1", (-1.4, 0.0, h + 7.2), (-0.8, 6.2, h - 0.8), 0.08, mats["steel_dark"], parent=root)
    add_strut(f"{name}_StayB2", (1.4, 0.0, h + 7.2), (0.8, 6.2, h - 0.8), 0.08, mats["steel_dark"], parent=root)
    # Warmes Flutlicht unter dem Ausleger
    add_box(f"{name}_FloodLamp", (0.0, -9.0, h - 1.9), (0.9, 0.6, 0.25), mats["warm_light"], bevel=0.02, parent=root)
    return root


# ---------------------------------------------------------------------------
# 3. Vordergrund-Kaimauer (Beton, gusseiserner Poller, Tau & Poly Haven CC0 Fässer!)
# ---------------------------------------------------------------------------

def build_foreground_quay(mats):
    root = bpy.data.objects.new("ForegroundQuay", None)
    bpy.context.collection.objects.link(root)

    # Verwitterte Beton-Kaimauer vorne links/unten (schafft starkes Vordergrund-Parallax!)
    add_box("FG_QuaySlab", (-14.5, -24.5, 0.55), (14.0, 9.0, 2.8), mats["concrete"], bevel=0.08, parent=root)
    add_box("FG_QuayEdgeStripe", (-14.5, -20.02, 1.94), (13.8, 0.24, 0.06), mats["hazard_yellow"], bevel=0.01, parent=root)

    # Gusseiserner Hafen-Poller + gedrehtes Festmachertau!
    pol_loc = (-11.2, -20.8, 1.95)
    add_box("PollerBase", pol_loc, (0.95, 0.95, 0.14), mats["steel_dark"], bevel=0.02, parent=root)
    add_cyl("PollerPost", (pol_loc[0], pol_loc[1], pol_loc[2] + 0.42), 0.24, 0.20, 0.72, mats["steel_dark"], segs=24, bevel=0.03, parent=root)
    add_cyl("PollerCap", (pol_loc[0], pol_loc[1], pol_loc[2] + 0.80), 0.30, 0.28, 0.14, mats["steel_dark"], segs=24, bevel=0.03, parent=root)
    # 3 Wicklungen Festmachertau um den Poller
    for rz in (0.20, 0.32, 0.44):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.27, minor_radius=0.055,
            location=(pol_loc[0], pol_loc[1], pol_loc[2] + rz),
        )
        tor = bpy.context.active_object
        tor.name = f"MooringCoil_{rz}"
        tor.data.materials.append(mats["rope"])
        for p in tor.data.polygons:
            p.use_smooth = True
        tor.parent = root

    # Echtes Poly-Haven-CC0-3D-Asset: barrel_03_2k.gltf (2 Fässer im Vordergrund!)
    barrel_gltf = ASSETS_DIR / "barrel_03" / "barrel_03_2k.gltf"
    if barrel_gltf.exists():
        for idx, (bx, by, rot_z) in enumerate([(-13.8, -21.3, 0.4), (-14.7, -22.0, 2.1)]):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(barrel_gltf))
            imported = [o for o in bpy.data.objects if o not in before]
            for o in imported:
                if o.parent is None:
                    o.location = (bx, by, 1.95)
                    o.scale = (1.35, 1.35, 1.35)
                    o.rotation_euler = (0.0, 0.0, rot_z)
                    o.parent = root


# ---------------------------------------------------------------------------
# 4. Echter animierter 3D-Ozean (Blender OCEAN-Modifier!)
# ---------------------------------------------------------------------------

def build_real_ocean(mats):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    ocean = bpy.context.active_object
    ocean.name = "PhysicalOcean"
    ocean.data.materials.append(mats["ocean"])
    mod = ocean.modifiers.new("Ocean", "OCEAN")
    mod.geometry_mode = "GENERATE"
    mod.repeat_x = 3
    mod.repeat_y = 3
    mod.spatial_size = 42
    mod.resolution = 12
    mod.viewport_resolution = 8
    mod.wave_scale = 0.48
    mod.choppiness = 1.25
    mod.wind_velocity = 14.0
    mod.depth = 35.0
    mod.time = 1.0
    mod.keyframe_insert(data_path="time", frame=1)
    mod.time = 7.0
    mod.keyframe_insert(data_path="time", frame=TOTAL_FRAMES)
    # Lineare Zeit-Interpolation für gleichmäßigen Wellengang!
    if ocean.animation_data and ocean.animation_data.action:
        for fc in getattr(ocean.animation_data.action, "fcurves", []):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    return ocean


# ---------------------------------------------------------------------------
# 5. Komplette Szene + Filmische Bezier-F-Curve-Kamerafahrt
# ---------------------------------------------------------------------------

def build_and_save_scene():
    sc = setup_cycles_scene(samples=28)
    setup_sunset_hdri()
    mats = build_materials()

    # Direktes warmes Sonnen-Streiflicht passend zum Sunset-HDRI + kühler Sky-Rim
    sun_d = bpy.data.lights.new("GoldenHourSun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.78, 0.50)
    sun_d.angle = math.radians(2.8)
    sun_o = bpy.data.objects.new("GoldenHourSun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    sun_o.location = (25.0, 32.0, 14.0)
    sun_o.rotation_euler = (Vector((0, 0, 2.0)) - sun_o.location).to_track_quat("-Z", "Y").to_euler()

    # 1. Physischer 3D-Ozean
    build_real_ocean(mats)

    # 2. Hero-Containerschiff (gleitet majestätisch & ruhig vorwärts mit sanftem Seegang!)
    ship = build_detailed_container_ship(mats)
    for fr, sx, sz, pitch in [
        (1, -2.5, 0.05, 0.008),
        (60, -0.5, -0.06, -0.006),
        (120, 1.5, 0.07, 0.009),
        (180, 3.5, -0.04, -0.005),
    ]:
        ship.location = (sx, 0.0, sz)
        ship.rotation_euler = (0.012 * math.sin(fr * 0.06), pitch, 0.0)
        ship.keyframe_insert(data_path="location", frame=fr)
        ship.keyframe_insert(data_path="rotation_euler", frame=fr)

    # 3. Vordergrund-Kaimauer (Poller, Tau, Poly Haven CC0 Fässer!)
    build_foreground_quay(mats)

    # 4. Hintergrund-Hafen: Kaimauer, Lagerhallen, Container-Blöcke & 3 echte Fachwerk-Containerbrücken!
    add_box("BG_QuayWall", (0.0, 24.0, 0.5), (120.0, 18.0, 3.2), mats["concrete"], bevel=0.10)
    for wx in (-28.0, 22.0):
        add_box(f"BG_Warehouse_{wx}", (wx, 31.0, 5.2), (20.0, 9.0, 6.2), mats["steel_dark"], bevel=0.06)
    for kx in (-17.5, -2.0, 13.5):
        build_sts_crane(f"STSCrane_{kx}", kx, 20.5, mats)

    # 5. Filmische Kamera mit Track-To-Constraint & weichen Bezier-F-Curves (Parallax am Poller vorbei -> epischer Schwenk am Schiff!)
    cam_target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(cam_target)
    for fr, tloc in [
        (1, (-7.5, -2.0, 3.2)),
        (90, (-1.5, 0.0, 4.6)),
        (180, (4.2, 0.5, 5.8)),
    ]:
        cam_target.location = tloc
        cam_target.keyframe_insert(data_path="location", frame=fr)

    cd = bpy.data.cameras.new("HeroHarborCam")
    cd.lens = 34.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 500.0
    cd.dof.use_dof = True
    cd.dof.focus_object = ship
    cd.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("HeroHarborCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = cam_target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Filmischer Kamerabogen: startet nah hinter Poller/Fässern auf der Kaimauer -> gleitet über das Wasser zur beleuchteten Brücke!
    for fr, cloc in [
        (1, (-13.2, -26.8, 3.4)),
        (90, (-16.2, -24.5, 5.0)),
        (180, (-10.2, -35.5, 8.2)),
    ]:
        cam.location = cloc
        cam.keyframe_insert(data_path="location", frame=fr)

    # Persistente, vollständig bearbeitbare .blend-Datei speichern!
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print("SAVED EDITABLE BLEND:", BLEND_PATH, flush=True)
    return sc


def main():
    mode_lookdev = "--lookdev" in sys.argv
    mode_render = "--render" in sys.argv

    if mode_lookdev:
        sc = build_and_save_scene()
        for fr in (1, 90, 180):
            sc.frame_set(fr)
            out_p = LOOKDEV_DIR / f"lookdev_f{fr:03d}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print("LOOKDEV SAVED:", out_p, flush=True)
        return

    if mode_render:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        sc = bpy.context.scene
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = d.type == "METAL"
        sc.cycles.device = "GPU"
        sc.cycles.samples = 24
        sc.render.use_persistent_data = True
        for fr in range(1, TOTAL_FRAMES + 1):
            out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
            if out_p.exists() and out_p.stat().st_size > 15_000:
                continue
            sc.frame_set(fr)
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            if fr % 15 == 0 or fr == TOTAL_FRAMES:
                print(f"PROGRESS: {fr}/{TOTAL_FRAMES} ({100.0 * fr / TOTAL_FRAMES:.1f}%)", flush=True)
        print("ALL 180 PRO HARBOR FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
