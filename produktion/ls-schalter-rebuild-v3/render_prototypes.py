"""
render_prototypes.py – Phase 4 Visueller Prototyp für den grundlegend überarbeiteten
LS-Schalter B16 (Wisonaut v3, Build123d-CAD + Blender 5.2 Cycles Metal GPU).

Rendert 6 hochwertige Einzelbilder (plus 2 Gestaltungsvarianten für die wichtigsten
Einstellungen = insgesamt 10 Stills) direkt auf /Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/.

Ausführung:
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python /Volumes/Mac-Projekte/Home/Technik/produktion/ls-schalter-rebuild-v3/render_prototypes.py
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Vector

CAD_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/cad_parts")
TEX_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/textures")
OUT_MAIN = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/phase4_renders")
OUT_VAR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/phase4_variants")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")
HDRI_PHOTO = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")

OUT_MAIN.mkdir(parents=True, exist_ok=True)
OUT_VAR.mkdir(parents=True, exist_ok=True)

S = 0.01  # 1 mm -> 0.01 BU (muss zu build_mcb_cad.py passen)


# ---------------------------------------------------------------------------
# Reset & Cycles Metal Setup
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.018
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.15

    # Compositor: dezenter Fog-Glow nur für echte heiße Plasma-Lichtbogen-Spitzen
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 2.6
        gl.size = 7
        gl.mix = -0.35
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    return sc


def set_world_hdri(hdri_path: Path, strength: float = 0.55, rot_z: float = 0.0, bg_col=None):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("WisonautWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    if hdri_path.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri_path))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, rot_z)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        if bg_col is not None:
            # Kamera sieht sauberes Studio-Gradient, Reflexionen nutzen echtes HDRI
            lp = nt.nodes.new("ShaderNodeLightPath")
            bg_cam = nt.nodes.new("ShaderNodeBackground")
            bg_cam.inputs["Color"].default_value = (*bg_col, 1.0)
            bg_cam.inputs["Strength"].default_value = 1.0
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
            nt.links.new(bg.outputs["Background"], mix.inputs[1])
            nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
            nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
            return
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (*(bg_col or (0.06, 0.07, 0.09)), 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


# ---------------------------------------------------------------------------
# PBR Materials (AO, micro-bump, realistic anisotropy/roughness)
# ---------------------------------------------------------------------------

def _make_pbr(
    name: str,
    base_col=(0.8, 0.8, 0.8),
    metallic: float = 0.0,
    rough_min: float = 0.25,
    rough_max: float = 0.42,
    noise_scale: float = 65.0,
    bump_strength: float = 0.04,
    ao_dist: float = 0.04,
    ao_dark: float = 0.45,
    coat: float = 0.0,
    stretch_x: float = 1.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (stretch_x, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.12
    ao_ramp.color_ramp.elements[0].color = (ao_dark, ao_dark, ao_dark, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.90
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.85
    mix.inputs[6].default_value = (*base_col, 1.0)
    nt.links.new(ao_ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough_min
    rr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.0012
        nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_emission(name: str, color=(0.55, 0.85, 1.0), strength: float = 35.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _make_image_mat(name: str, img_path: Path, roughness: float = 0.34):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    return {
        "pa_grey": _make_pbr("PA66_LightGrey", (0.76, 0.78, 0.80), 0.0, 0.32, 0.44, 160.0, 0.028, 0.05, 0.48),
        "pa_dark": _make_pbr("PA66_DarkCavity", (0.09, 0.11, 0.13), 0.0, 0.42, 0.58, 180.0, 0.035, 0.04, 0.25),
        "pa_bobbin": _make_pbr("PA66_Bobbin", (0.62, 0.52, 0.38), 0.0, 0.36, 0.50, 140.0, 0.025, 0.03, 0.40),
        "pa_phenolic": _make_pbr("Phenolic_ArcWall", (0.14, 0.11, 0.10), 0.0, 0.46, 0.62, 120.0, 0.04, 0.03, 0.28),
        "toggle_black": _make_pbr("Toggle_Charcoal", (0.05, 0.06, 0.07), 0.0, 0.24, 0.34, 140.0, 0.02, 0.03, 0.35),
        "din_clip_blue": _make_pbr("Clip_Slate", (0.16, 0.22, 0.28), 0.0, 0.34, 0.46, 140.0, 0.02, 0.03, 0.35),
        "copper_enamel": _make_pbr("Copper_Enamel", (0.86, 0.31, 0.11), 0.98, 0.14, 0.22, 90.0, 0.015, 0.025, 0.38, coat=0.65),
        "copper_bar": _make_pbr("Copper_Busbar", (0.82, 0.39, 0.19), 0.97, 0.19, 0.31, 80.0, 0.03, 0.03, 0.40, stretch_x=5.0),
        "brass": _make_pbr("Machined_Brass", (0.84, 0.62, 0.22), 0.96, 0.17, 0.28, 110.0, 0.025, 0.025, 0.38, stretch_x=4.0),
        "steel": _make_pbr("Brushed_Steel", (0.68, 0.71, 0.75), 0.96, 0.16, 0.29, 100.0, 0.028, 0.025, 0.36, stretch_x=6.0),
        "steel_dark": _make_pbr("Deion_SteelPlate", (0.34, 0.37, 0.41), 0.92, 0.26, 0.42, 90.0, 0.04, 0.02, 0.28),
        "silver_agni": _make_pbr("Silver_AgNi", (0.92, 0.93, 0.95), 0.99, 0.09, 0.16, 90.0, 0.012, 0.02, 0.45),
        "bimetal_brass": _make_pbr("Bimetal_MnCuNi", (0.80, 0.48, 0.18), 0.95, 0.18, 0.28, 120.0, 0.022, 0.02, 0.35),
        "bimetal_invar": _make_pbr("Bimetal_Invar", (0.76, 0.80, 0.86), 0.96, 0.15, 0.25, 120.0, 0.022, 0.02, 0.35),
        "bimetal_seam": _make_pbr("Bimetal_WeldSeam", (0.12, 0.10, 0.11), 0.75, 0.35, 0.55, 220.0, 0.06, 0.015, 0.20),
        "flag_green": _make_pbr("Flag_Green", (0.08, 0.58, 0.26), 0.0, 0.28, 0.38, 100.0, 0.01, 0.02, 0.5),
        "flag_red": _make_pbr("Flag_Red", (0.78, 0.12, 0.10), 0.0, 0.28, 0.38, 100.0, 0.01, 0.02, 0.5),
        "wire_brown": _make_pbr("Wire_Brown_L", (0.28, 0.12, 0.06), 0.0, 0.34, 0.46, 120.0, 0.015, 0.03, 0.45, coat=0.25),
        "wire_blue": _make_pbr("Wire_Blue_N", (0.07, 0.28, 0.68), 0.0, 0.34, 0.46, 120.0, 0.015, 0.03, 0.45, coat=0.25),
        "wire_pe": _make_pbr("Wire_GreenYellow_PE", (0.16, 0.56, 0.18), 0.0, 0.34, 0.46, 120.0, 0.015, 0.03, 0.45, coat=0.25),
        "cabinet_white": _make_pbr("Cabinet_RAL9010", (0.82, 0.83, 0.82), 0.05, 0.38, 0.50, 90.0, 0.022, 0.06, 0.45),
        "wall_plaster": _make_pbr("Wall_Plaster", (0.72, 0.71, 0.69), 0.0, 0.78, 0.90, 40.0, 0.08, 0.15, 0.55),
        "studio_dark_floor": _make_pbr("Studio_DarkFloor", (0.055, 0.062, 0.075), 0.10, 0.36, 0.52, 18.0, 0.02, 0.12, 0.30),
        "studio_light_floor": _make_pbr("Studio_LightFloor", (0.84, 0.86, 0.88), 0.0, 0.42, 0.58, 18.0, 0.012, 0.12, 0.55),
        "mcb_label": _make_image_mat("MCB_Label_Mat", TEX_DIR / "mcb_b16_label.png", 0.32),
        "rcd_label": _make_image_mat("RCD_Label_Mat", TEX_DIR / "rcd_40a_label.png", 0.32),
        "arc_core": _make_emission("Arc_Core", (0.70, 0.94, 1.0), 16.0),
        "arc_halo": _make_emission("Arc_Halo", (0.06, 0.52, 1.0), 8.5),
        "arc_violet": _make_emission("Arc_Violet", (0.48, 0.18, 1.0), 6.5),
        "spark_hot": _make_emission("Spark_Hot", (1.0, 0.54, 0.10), 18.0),
    }


# ---------------------------------------------------------------------------
# Import CAD STL + Crisp Hard-Surface Normals (no pillowy shading!)
# ---------------------------------------------------------------------------

def import_stl(name: str, mat: bpy.types.Material, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), parent=None, edge_split_deg: float = 34.0) -> bpy.types.Object:
    path = CAD_DIR / f"{name}.stl"
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.active_object
    obj.name = name
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Saubere CAD-Normalen: Smooth + EdgeSplit bei 34° -> gestochen scharfe Kanten!
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(edge_split_deg)
    if parent is not None:
        obj.parent = parent
    return obj


def make_box(name: str, size_mm, loc_mm, mat, rot_deg=(0, 0, 0), bevel_mm=0.25, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=tuple(c * S for c in size_mm), verts=bm.verts)
    if bevel_mm > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_mm * S, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(38.0)
    if parent is not None:
        obj.parent = parent
    return obj


def make_cyl(name: str, r_mm: float, d_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), segs: int = 28, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_mm * S, radius2=r_mm * S, depth=d_mm * S)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(40.0)
    if parent is not None:
        obj.parent = parent
    return obj


def make_helix(name: str, radius_mm: float, height_mm: float, turns: int, wire_r_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), parent=None, add_leads: bool = False):
    curve = bpy.data.curves.new(f"{name}_C", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = wire_r_mm * S
    curve.bevel_resolution = 6
    sp = curve.splines.new("POLY")
    steps = turns * 28
    sp.points.add(steps)
    for i in range(steps + 1):
        u = i / steps
        ang = u * turns * 2.0 * math.pi
        x = radius_mm * math.cos(ang) * S
        y = radius_mm * math.sin(ang) * S
        z = (u - 0.5) * height_mm * S
        sp.points[i].co = (x, y, z, 1.0)
    if add_leads:
        sp2 = curve.splines.new("POLY")
        sp2.points.add(2)
        sp2.points[0].co = (radius_mm * S, 0.0, -height_mm * 0.5 * S, 1.0)
        sp2.points[1].co = ((radius_mm + 2.5) * S, -1.0 * S, (-height_mm * 0.5 - 3.0) * S, 1.0)
        sp2.points[2].co = ((radius_mm + 3.0) * S, -1.5 * S, (-height_mm * 0.5 - 6.0) * S, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def make_curve_tube(name: str, pts_mm: list[tuple[float, float, float]], r_mm: float, mat, parent=None, smooth: bool = True):
    curve = bpy.data.curves.new(f"{name}_C", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = r_mm * S
    curve.bevel_resolution = 5
    sp = curve.splines.new("NURBS" if smooth else "POLY")
    sp.points.add(len(pts_mm) - 1)
    for i, (x, y, z) in enumerate(pts_mm):
        sp.points[i].co = (x * S, y * S, z * S, 1.0)
    if smooth:
        sp.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def make_label_plane(name: str, w_mm: float, h_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), parent=None):
    bm = bmesh.new()
    hw, hh = w_mm * 0.5 * S, h_mm * 0.5 * S
    v0 = bm.verts.new((-hw, -hh, 0.0))
    v1 = bm.verts.new((hw, -hh, 0.0))
    v2 = bm.verts.new((hw, hh, 0.0))
    v3 = bm.verts.new((-hw, hh, 0.0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv = bm.loops.layers.uv.new()
    coords = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for loop, c in zip(f.loops, coords):
        loop[uv].uv = c
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Hero MCB B16 Cutaway Assembly
# ---------------------------------------------------------------------------

def build_hero_mcb(mats: dict, loc_mm=(0, 0, 0), open_cutaway: bool = True, tripped: bool = True, show_arc: bool = True):
    root = bpy.data.objects.new("Hero_MCB_B16", None)
    bpy.context.collection.objects.link(root)
    root.location = tuple(c * S for c in loc_mm)

    # 1. Präzisions-Gehäuseschalen (Build123d STL)
    import_stl("housing_back", mats["pa_dark"] if open_cutaway else mats["pa_grey"], parent=root)
    import_stl("din_clip", mats["din_clip_blue"], loc_mm=(29.0, 0.0, -40.5), parent=root)

    if open_cutaway:
        import_stl("housing_frame_cutaway", mats["pa_grey"], loc_mm=(0, 0, 0), parent=root)
    else:
        import_stl("housing_front_closed", mats["pa_grey"], parent=root)
        # Sauberes Wisonaut B16 Frontlabel auf der Stirnfläche X = -34.2 mm
        make_label_plane("MCB_Label_Front", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=root)
        # Schaltstellungs-Fenster (rot = AUS / grün = EIN)
        make_box("Flag_Window", (1.2, 7.6, 5.2), (-33.8, 0.0, -10.0), mats["flag_red"] if tripped else mats["flag_green"], bevel_mm=0.2, parent=root)

    # 2. Kipphebel mit echtem Lagerbolzen
    toggle_rot = -32.0 if tripped else 28.0
    import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, toggle_rot, 0), parent=root)
    make_cyl("Toggle_Pin", 1.45, 13.8, (-23.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=root)

    # 3. 6 Messing-Gehäusenieten an den Schrauben-/Nietdomen
    for i, (rx, rz) in enumerate([(29.5, 36.5), (29.5, -36.5), (29.5, 22.0), (-29.0, 18.0), (-29.0, -18.0), (6.0, -37.5)]):
        make_cyl(f"Case_Rivet_{i}", 1.45, 11.5 if open_cutaway else 17.8, (rx, 3.2 if open_cutaway else 0.0, rz), mats["brass"], rot_deg=(90, 0, 0), parent=root)

    # 4. Obere & untere Käfigzugklemmen (Messing + PZ2-Schrauben)
    import_stl("term_in_cage", mats["brass"], loc_mm=(14.0, 0.5, 33.8), parent=root)
    import_stl("term_in_stirrup", mats["steel"], loc_mm=(14.0, 0.5, 33.8), parent=root)
    import_stl("term_in_screw", mats["steel"], loc_mm=(14.0, 0.5, 33.8), parent=root)

    import_stl("term_out_cage", mats["brass"], loc_mm=(14.0, 0.5, -33.8), rot_deg=(180, 0, 0), parent=root)
    import_stl("term_out_stirrup", mats["steel"], loc_mm=(14.0, 0.5, -33.8), rot_deg=(180, 0, 0), parent=root)
    import_stl("term_out_screw", mats["steel"], loc_mm=(14.0, 0.5, -33.8), rot_deg=(180, 0, 0), parent=root)

    # Bei geschlossenem Produktgehäuse keine Innenbauteile durch die Außenwand ragen lassen!
    if not open_cutaway:
        return root

    # 5. Durchgehende Kupfer-Strombahnen (Busbars)
    import_stl("busbar_top_to_coil", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    import_stl("busbar_coil_to_fixed", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    import_stl("busbar_bimetal_to_out", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)

    # 6. Magnetspule auf PA66-Spulenkörper + 10 dichte Lackkupfer-Windungen + Eisenkern + Feder + Schlaganker
    coil_loc = (4.0, 0.2, 15.0)
    import_stl("coil_bobbin", mats["pa_bobbin"], loc_mm=coil_loc, parent=root)
    make_helix("Magnetspule_Helix", 6.5, 14.8, 10, 0.72, coil_loc, mats["copper_enamel"], rot_deg=(0, 90, 0), parent=root, add_leads=True)
    # Rückholfeder innen am Stößel
    make_helix("Plunger_ReturnSpring", 2.3, 6.2, 6, 0.28, (-6.0, 0.2, 15.0), mats["steel"], rot_deg=(0, 90, 0), parent=root)
    plunger_dx = -3.8 if tripped else 0.0
    import_stl("coil_core", mats["steel_dark"], loc_mm=coil_loc, parent=root)
    import_stl("plunger", mats["steel"], loc_mm=(coil_loc[0] + plunger_dx, coil_loc[1], coil_loc[2]), parent=root)
    import_stl("striker", mats["brass"], loc_mm=(coil_loc[0] + plunger_dx, coil_loc[1], coil_loc[2]), parent=root)

    # 7. Zweischicht-Bimetallstreifen mit SICHTBAR GETRENNTEN METALLSCHICHTEN & Schweißnaht
    bm_pivot = bpy.data.objects.new("Bimetal_Group", None)
    bpy.context.collection.objects.link(bm_pivot)
    bm_pivot.location = (18.5 * S, 0.2 * S, -17.5 * S)
    bm_pivot.parent = root

    # Schwerer Messing-Sockel + Justierschraube
    make_box("Bimetal_ClampBase", (6.2, 6.8, 5.2), (0.0, 0.0, 0.0), mats["brass"], bevel_mm=0.3, parent=bm_pivot)
    make_cyl("Bimetal_CalScrew", 1.7, 7.5, (4.8, 0.0, 0.5), mats["steel"], rot_deg=(0, 90, 0), parent=bm_pivot)
    make_cyl("Bimetal_CalNut", 2.7, 2.2, (3.2, 0.0, 0.5), mats["brass"], rot_deg=(0, 90, 0), segs=6, parent=bm_pivot)

    # Zwei sauber gebogene Metall-Lagen (links warmes Mn-Cu-Ni-Messing, rechts kühles Invar-Silberstahl)
    segs = 22
    h_mm = 26.5
    bend_mm = -4.2 if tripped else -0.4
    for layer_idx, (x_off, mat_key, nm) in enumerate([(-0.62, "bimetal_brass", "Bimetal_Layer_HighExp"), (0.62, "bimetal_invar", "Bimetal_Layer_Invar"), (0.0, "bimetal_seam", "Bimetal_BondSeam")]):
        thick = 0.16 if layer_idx == 2 else 1.05
        bm = bmesh.new()
        rings = []
        for i in range(segs + 1):
            u = i / segs
            z = 2.0 + u * h_mm
            dx = bend_mm * (u * u)
            hx = thick * 0.5 * S
            hy = (2.85 if layer_idx == 2 else 2.75) * S
            cx = (x_off + dx) * S
            cz = z * S
            v0 = bm.verts.new((cx - hx, -hy, cz))
            v1 = bm.verts.new((cx + hx, -hy, cz))
            v2 = bm.verts.new((cx + hx, hy, cz))
            v3 = bm.verts.new((cx - hx, hy, cz))
            rings.append((v0, v1, v2, v3))
        for i in range(segs):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((a[k], a[kn], b[kn], b[k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(nm)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(nm, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mats[mat_key])
        obj.parent = bm_pivot

    # 8. Isolierte Auslöseschiene (Trip Bar) mit ECHTEM physischem Kontakt zwischen Bimetallspitze & Schaltschloss!
    # Bimetallspitze liegt bei X = 18.5 + bend_mm (~14.3 if tripped else 18.1), Z = ~11.0 mm
    bar_shift = -2.2 if tripped else 0.0
    make_box("TripBar_Insulated", (21.5, 4.4, 2.2), (3.8 + bar_shift, 0.2, 6.8), mats["pa_phenolic"], bevel_mm=0.3, parent=root)
    make_box("TripBar_ContactPad", (2.6, 5.0, 4.2), (14.6 + bar_shift, 0.2, 7.6), mats["brass"], bevel_mm=0.25, parent=root)

    # 9. Schaltschloss (Auslöseklinke, Kniehebel, Lagerbolzen, Zugfeder)
    import_stl("latch_plate", mats["steel"], loc_mm=(-13.5, 0.2, 7.2), rot_deg=(0, 14.0 if tripped else -4.0, 0), parent=root)
    make_cyl("Latch_Pin", 1.25, 9.5, (-13.5, 0.2, 7.2), mats["brass"], rot_deg=(90, 0, 0), parent=root)
    # Kniehebel-Verbindungsstange vom Kipphebel zum Schaltschloss
    make_curve_tube("Toggle_LinkRod", [(-21.0, 0.2, 3.0), (-15.0, 0.2, 4.5), (-9.0, 0.2, -1.5)], 0.9, mats["steel"], parent=root, smooth=False)
    # Zugfeder am Schaltschloss
    make_helix("Latch_TensionSpring", 1.7, 7.8, 8, 0.26, (-16.5, -1.2, 2.0), mats["steel"], rot_deg=(0, 22, 0), parent=root)

    # 10. Festkontakt, Beweglicher Kontaktarm + AgNi-Silberniete + Geflochtene Kupferlitze
    import_stl("fixed_contact_carrier", mats["copper_bar"], loc_mm=(2.2, 0.2, -11.5), parent=root)
    make_cyl("Fixed_AgNi_Rivet", 2.0, 2.2, (-0.5, 0.2, -13.5), mats["silver_agni"], rot_deg=(0, 90, 0), parent=root)

    arm_rot = 16.0 if tripped else 0.0
    arm_pivot = bpy.data.objects.new("MovingContactPivot", None)
    bpy.context.collection.objects.link(arm_pivot)
    arm_pivot.location = (-8.5 * S, 0.2 * S, -2.0 * S)
    arm_pivot.rotation_euler = (0.0, math.radians(arm_rot), 0.0)
    arm_pivot.parent = root
    import_stl("moving_contact_arm", mats["copper_bar"], parent=arm_pivot)
    make_cyl("Moving_PivotPin", 1.45, 9.2, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=arm_pivot)
    make_cyl("Moving_AgNi_Rivet", 2.0, 2.2, (3.6, 0.0, -11.2), mats["silver_agni"], rot_deg=(0, 90, 0), parent=arm_pivot)

    # Geflochtene Kupferlitze (Pigtail) vom Kontaktarm direkt an den Bimetall-Fuß
    for strand_i, dy in enumerate((-0.7, 0.0, 0.7)):
        pts = [
            (-7.0, 0.2 + dy, -5.5),
            (-2.0, -1.6 + dy * 0.6, -2.0),
            (6.0, -2.0 + dy * 0.5, -5.5),
            (12.5, -1.0 + dy * 0.5, -12.5),
            (17.5, 0.2 + dy * 0.4, -16.5),
        ]
        make_curve_tube(f"Copper_Braid_{strand_i}", pts, 0.62, mats["copper_enamel"], parent=root, smooth=True)

    # 11. Deion-Lichtbogenlöschkammer (11 gestanzte V-Kerben-Löschbleche + Phenolharz-Rahmen)
    chute_root = bpy.data.objects.new("ArcChute", None)
    bpy.context.collection.objects.link(chute_root)
    chute_root.location = (-22.5 * S, 0.2 * S, -22.5 * S)
    chute_root.parent = root
    for i in range(11):
        pz = (i - 5.0) * 2.45
        import_stl("arc_chute_plate", mats["steel_dark"], loc_mm=(0.0, 0.0, pz), parent=chute_root, edge_split_deg=25.0)
    # Phenolharz-Rückwange & Boden-Abstandshalter
    make_box("ArcChute_BackWall", (20.0, 1.5, 29.0), (0.0, 7.6, 0.0), mats["pa_phenolic"], bevel_mm=0.3, parent=chute_root)
    make_box("ArcChute_LeftRail", (1.8, 15.0, 29.0), (-9.8, 0.0, 0.0), mats["pa_phenolic"], bevel_mm=0.3, parent=chute_root)

    # 12. Realistischer mehrsträngiger Plasma-Lichtbogen + Funken (KEIN Zylinder, KEIN weißer Klecks!)
    if show_arc and tripped:
        rng = random.Random(42)
        p_start = Vector((-1.4, -0.3, -13.6))   # Festkontakt-Niet
        p_end = Vector((-13.4, -0.6, -17.6))   # Einlauf in die V-Kerben der Löschbleche
        for s_idx in range(6):
            pts = []
            steps = 12
            spread = 0.55 if s_idx < 2 else 1.45
            for k in range(steps + 1):
                u = k / steps
                base = p_start.lerp(p_end, u)
                env = math.sin(u * math.pi)
                jitter = Vector((rng.uniform(-spread, spread), rng.uniform(-0.5, 0.5), rng.uniform(-spread * 1.2, spread * 1.2))) * env
                base_off = Vector((0, 0, -1.8 * env + (s_idx - 2.5) * 0.55 * env))
                pts.append(tuple(base + base_off + jitter))
            mat_k = "arc_core" if s_idx < 2 else ("arc_halo" if s_idx < 4 else "arc_violet")
            rad = 0.14 if s_idx < 2 else (0.28 if s_idx < 4 else 0.15)
            make_curve_tube(f"PlasmaArc_Filament_{s_idx}", pts, rad, mats[mat_k], parent=root, smooth=False)

        # Feine heiße Funken-Kugeln beim Abreißen des Lichtbogens
        for sp_i in range(18):
            sx = rng.uniform(-15.0, -0.5)
            sy = rng.uniform(-2.2, 1.0)
            sz = rng.uniform(-23.0, -11.8)
            bm_s = bmesh.new()
            bmesh.ops.create_uvsphere(bm_s, u_segments=8, v_segments=6, radius=rng.uniform(0.14, 0.28) * S)
            ms = bpy.data.meshes.new(f"ArcSpark_{sp_i}")
            bm_s.to_mesh(ms)
            bm_s.free()
            so = bpy.data.objects.new(f"ArcSpark_{sp_i}", ms)
            bpy.context.collection.objects.link(so)
            so.location = (sx * S, sy * S, sz * S)
            so.data.materials.append(mats["spark_hot"])
            so.parent = root

        # Dezentes blau-cyan Plasma-Punktlicht für glaubwürdige Reflexionen auf Kupfer & Stahl
        ld = bpy.data.lights.new("Plasma_Arc_Light", type="POINT")
        ld.color = (0.18, 0.68, 1.0)
        ld.energy = 3.6
        ld.shadow_soft_size = 0.03
        lo = bpy.data.objects.new("Plasma_Arc_Light", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (-6.2 * S, -2.0 * S, -15.5 * S)
        lo.parent = root

    return root


def build_panel_environment(mats: dict, hero_root):
    """Realistischer Sicherungskasten (Unterverteilung) mit Nachbar-Automaten, FI-Schalter, Phasenschiene & Kabeln."""
    env = bpy.data.objects.new("Sicherungskasten_Env", None)
    bpy.context.collection.objects.link(env)

    # Genormte 35-mm-Hutschiene (hinter dem Hero-LS bei X = +31 mm)
    import_stl("din_rail", mats["steel"], loc_mm=(27.0, 0.0, 0.0), parent=env)

    # Weiße Rückwand des Verteilerschranks + verputzte Technikraum-Wand dahinter
    make_box("Cabinet_BackPanel", (4.0, 360.0, 240.0), (39.0, 0.0, 0.0), mats["cabinet_white"], bevel_mm=0.8, parent=env)
    make_box("Cabinet_TopRailFrame", (76.0, 360.0, 8.0), (6.0, 0.0, 116.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Cabinet_BotRailFrame", (76.0, 360.0, 8.0), (6.0, 0.0, -116.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Cabinet_LeftWall", (76.0, 8.0, 240.0), (6.0, -176.0, 0.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Cabinet_RightWall", (76.0, 8.0, 240.0), (6.0, 176.0, 0.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Wall_Behind", (6.0, 900.0, 700.0), (48.0, 0.0, 0.0), mats["wall_plaster"], bevel_mm=0.0, parent=env)

    # PE- & N-Messingsammelschienen oben im Kasten
    make_box("Bus_PE", (10.0, 120.0, 8.0), (26.0, -70.0, 86.0), mats["brass"], bevel_mm=0.4, parent=env)
    make_box("Bus_N", (10.0, 120.0, 8.0), (26.0, 70.0, 86.0), mats["brass"], bevel_mm=0.4, parent=env)
    for bi in range(8):
        make_cyl(f"PE_Screw_{bi}", 1.8, 10.0, (24.0, -115.0 + bi * 13.0, 89.0), mats["steel"], parent=env)
        make_cyl(f"N_Screw_{bi}", 1.8, 10.0, (24.0, 25.0 + bi * 13.0, 89.0), mats["steel"], parent=env)

    # Nachbar-Automaten rechts (3 geschlossene B16-Module)
    for idx, y_off in enumerate((18.2, 36.4, 54.6)):
        nb = bpy.data.objects.new(f"Neighbor_MCB_{idx}", None)
        bpy.context.collection.objects.link(nb)
        nb.location = (0.0, y_off * S, 0.0)
        nb.parent = env
        import_stl("housing_back", mats["pa_grey"], parent=nb)
        import_stl("housing_front_closed", mats["pa_grey"], parent=nb)
        import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=nb)
        make_label_plane(f"NB_Label_{idx}", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=nb)
        make_box(f"NB_Flag_{idx}", (1.2, 7.6, 5.2), (-33.8, 0.0, -10.0), mats["flag_green"], bevel_mm=0.2, parent=nb)

    # Links: 2-TE-FI-Schutzschalter (RCD 40A/30mA)
    rcd = bpy.data.objects.new("Neighbor_RCD", None)
    bpy.context.collection.objects.link(rcd)
    rcd.location = (0.0, -30.0 * S, 0.0)
    rcd.scale = (1.0, 2.0, 1.0)
    rcd.parent = env
    import_stl("housing_back", mats["pa_grey"], parent=rcd)
    import_stl("housing_front_closed", mats["pa_grey"], parent=rcd)
    import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=rcd)
    make_label_plane("RCD_Label", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["rcd_label"], rot_deg=(90, 0, -90), parent=rcd)
    make_box("RCD_TestBtn", (4.0, 4.5, 6.0), (-34.8, 3.8, 9.0), mats["wire_blue"], bevel_mm=0.4, parent=rcd)

    # Untere Phasenschiene (Kammschiene) aus Kupfer + grauer Isolierung
    make_box("PhaseComb_Ins", (7.5, 118.0, 8.5), (14.0, 18.0, -45.5), mats["pa_dark"], bevel_mm=0.5, parent=env)
    make_box("PhaseComb_Cu", (2.0, 110.0, 7.0), (14.0, 18.0, -40.5), mats["copper_bar"], bevel_mm=0.2, parent=env)

    # Realistisch verlegte isolierte H07V-U-Adern (braun L, blau N, gelb-grün PE)
    wires = [
        ("Wire_L_Hero", [(14.0, 0.5, 36.0), (16.0, 2.0, 62.0), (22.0, 22.0, 78.0), (26.0, 60.0, 108.0)], "wire_brown"),
        ("Wire_L_1", [(14.0, 18.2, 36.0), (17.0, 20.0, 64.0), (23.0, 45.0, 86.0), (26.0, 75.0, 108.0)], "wire_brown"),
        ("Wire_L_2", [(14.0, 36.4, 36.0), (18.0, 38.0, 66.0), (24.0, 68.0, 88.0), (26.0, 92.0, 108.0)], "wire_brown"),
        ("Wire_L_3", [(14.0, 54.6, 36.0), (19.0, 56.0, 68.0), (25.0, 82.0, 90.0), (26.0, 108.0, 108.0)], "wire_brown"),
        ("Wire_N_1", [(14.0, -25.0, 36.0), (18.0, -15.0, 62.0), (25.0, 32.0, 85.0)], "wire_blue"),
        ("Wire_N_2", [(26.0, 48.0, 86.0), (26.0, 48.0, 108.0)], "wire_blue"),
        ("Wire_PE_1", [(26.0, -90.0, 86.0), (26.0, -90.0, 108.0)], "wire_pe"),
        ("Wire_PE_2", [(26.0, -64.0, 86.0), (26.0, -64.0, 108.0)], "wire_pe"),
        ("Wire_Supply_L", [(14.0, -35.0, -36.0), (16.0, -38.0, -68.0), (22.0, -18.0, -88.0), (26.0, -18.0, -110.0)], "wire_brown"),
        ("Wire_Supply_N", [(14.0, -20.0, -36.0), (17.0, -18.0, -72.0), (24.0, 8.0, -92.0), (26.0, 18.0, -110.0)], "wire_blue"),
    ]
    for nm, pts, mk in wires:
        make_curve_tube(nm, pts, 1.55, mats[mk], parent=env, smooth=True)
    return env


# ---------------------------------------------------------------------------
# Studio Lighting & Camera Helpers
# ---------------------------------------------------------------------------

def add_area_light(name: str, loc_mm, target_mm, energy: float, size_mm: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size_mm * S
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    direction = Vector(target_mm) * S - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def set_camera(loc_mm, target_mm, lens_mm: float = 55.0, fstop: float = 5.6, use_dof: bool = True):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = lens_mm
    cam_d.clip_start = 0.005
    cam_d.clip_end = 50.0
    cam_o = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = tuple(c * S for c in loc_mm)
    direction = Vector(target_mm) * S - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if use_dof:
        cam_d.dof.use_dof = True
        cam_d.dof.focus_distance = direction.length
        cam_d.dof.aperture_fstop = fstop
    sc.camera = cam_o
    return cam_o


def render_shot(out_path: Path, res_x: int = 1280, res_y: int = 720, samples: int = 56):
    sc = bpy.context.scene
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED: {out_path}")


# ---------------------------------------------------------------------------
# All 6 Prototypes (+ 2 Variants each for key shots = 10 high-res stills)
# ---------------------------------------------------------------------------

def shot_01_panel(variant: str):
    reset_scene()
    mats = build_materials()
    hero = build_hero_mcb(mats, open_cutaway=False, tripped=False, show_arc=False)
    build_panel_environment(mats, hero)
    if variant == "A":
        set_world_hdri(HDRI_STUDIO, strength=0.38, rot_z=0.5)
        add_area_light("Key", (-190, -140, 120), (0, 10, 0), 22.0, 160, (1.0, 0.96, 0.90))
        add_area_light("Fill", (-180, 160, 40), (0, 10, 0), 7.5, 220, (0.76, 0.88, 1.0))
        add_area_light("Rim", (-90, -40, 180), (0, 10, 0), 14.0, 120, (0.60, 0.92, 1.0))
        set_camera((-245, -135, 38), (0, 10, 2), lens_mm=42.0, fstop=5.0)
        render_shot(OUT_MAIN / "01_sicherungskasten_varA_studio.jpg", 1280, 720, 56)
    else:
        set_world_hdri(HDRI_PHOTO, strength=0.72, rot_z=1.1)
        add_area_light("Key_Day", (-220, -110, 150), (0, 10, 0), 34.0, 220, (1.0, 0.98, 0.95))
        add_area_light("Fill_Day", (-200, 160, 30), (0, 10, 0), 12.0, 260, (0.90, 0.95, 1.0))
        set_camera((-260, -120, 25), (0, 10, 0), lens_mm=40.0, fstop=6.3)
        render_shot(OUT_VAR / "01_sicherungskasten_varB_hell.jpg", 1280, 720, 56)


def shot_02_product(variant: str):
    reset_scene()
    mats = build_materials()
    hero = build_hero_mcb(mats, open_cutaway=False, tripped=False, show_arc=False)
    import_stl("din_rail", mats["steel"], loc_mm=(27.0, 0.0, 0.0), parent=hero)
    if variant == "A":
        # Clean helles Animagraffs-Produktstudio
        set_world_hdri(HDRI_STUDIO, strength=0.75, rot_z=0.3, bg_col=(0.86, 0.88, 0.91))
        make_box("Studio_Floor", (600, 600, 4), (0, 0, -44.6), mats["studio_light_floor"], bevel_mm=0.0)
        add_area_light("Key_Soft", (-150, -120, 120), (0, 0, 0), 26.0, 180, (1.0, 0.99, 0.97))
        add_area_light("Fill_Right", (-90, 160, 60), (0, 0, 0), 12.0, 180, (0.90, 0.95, 1.0))
        add_area_light("Rim_Back", (120, -60, 130), (0, 0, 0), 16.0, 120, (1.0, 1.0, 1.0))
        set_camera((-195, -135, 32), (0, 0, 0), lens_mm=58.0, fstop=8.0)
        render_shot(OUT_MAIN / "02_produkt_geschlossen_varA_hell.jpg", 1280, 720, 56)
    else:
        # Dramatisches Dark-Tech Studio mit präzisem Cyan-Rimlight
        set_world_hdri(HDRI_STUDIO, strength=0.28, rot_z=0.8, bg_col=(0.032, 0.038, 0.048))
        make_box("Studio_Floor", (600, 600, 4), (0, 0, -44.6), mats["studio_dark_floor"], bevel_mm=0.0)
        add_area_light("Key_Crisp", (-150, -130, 110), (0, 0, 0), 20.0, 120, (1.0, 0.97, 0.93))
        add_area_light("Rim_Cyan", (95, -75, 95), (0, 0, 0), 26.0, 90, (0.28, 0.92, 0.88))
        add_area_light("Rim_Left", (-60, 125, 45), (0, 0, 0), 12.0, 90, (0.75, 0.88, 1.0))
        set_camera((-195, -135, 32), (0, 0, 0), lens_mm=58.0, fstop=6.3)
        render_shot(OUT_VAR / "02_produkt_geschlossen_varB_dark.jpg", 1280, 720, 56)


def shot_03_cutaway(variant: str):
    reset_scene()
    mats = build_materials()
    build_hero_mcb(mats, open_cutaway=True, tripped=True, show_arc=True)
    set_world_hdri(HDRI_STUDIO, strength=0.45, rot_z=0.4, bg_col=(0.045, 0.052, 0.064))
    add_area_light("Key_Front", (-55, -165, 95), (0, 0, -2), 19.0, 150, (1.0, 0.97, 0.92))
    add_area_light("Fill_Cool", (85, -150, -35), (0, 0, -2), 8.5, 160, (0.75, 0.88, 1.0))
    add_area_light("Rim_Top", (25, 65, 130), (0, 0, 0), 16.0, 110, (1.0, 0.95, 0.86))
    if variant == "A":
        # Tiefe 3/4-Schnittperspektive
        set_camera((-82, -165, 22), (0, 0, -1), lens_mm=54.0, fstop=8.0)
        render_shot(OUT_MAIN / "03_innenleben_cutaway_varA_34.jpg", 1280, 720, 64)
    else:
        # Klassische technische Schnittansicht (fast orthogonal, Jared-Owen-Stil)
        set_camera((0, -225, 0), (0, 0, 0), lens_mm=68.0, fstop=11.0, use_dof=False)
        render_shot(OUT_VAR / "03_innenleben_cutaway_varB_seite.jpg", 1280, 720, 64)


def shot_04_bimetal_macro():
    reset_scene()
    mats = build_materials()
    build_hero_mcb(mats, open_cutaway=True, tripped=True, show_arc=False)
    set_world_hdri(HDRI_STUDIO, strength=0.42, rot_z=0.6, bg_col=(0.04, 0.046, 0.058))
    add_area_light("Key_Macro", (-20, -105, 45), (15, 0, -2), 11.0, 75, (1.0, 0.95, 0.88))
    add_area_light("Rim_Warm", (65, -55, 25), (15, 0, -2), 8.5, 55, (1.0, 0.84, 0.62))
    add_area_light("Rim_Cool", (-10, 45, 30), (15, 0, -2), 5.0, 50, (0.65, 0.88, 1.0))
    set_camera((-12, -98, 6), (14.5, 0.0, -2.5), lens_mm=68.0, fstop=6.3)
    render_shot(OUT_MAIN / "04_bimetall_makro.jpg", 1280, 720, 72)


def shot_05_coil_plunger():
    reset_scene()
    mats = build_materials()
    build_hero_mcb(mats, open_cutaway=True, tripped=True, show_arc=False)
    set_world_hdri(HDRI_STUDIO, strength=0.42, rot_z=0.35, bg_col=(0.04, 0.046, 0.058))
    add_area_light("Key_Macro", (-35, -105, 60), (0, 0, 12), 12.0, 80, (1.0, 0.96, 0.90))
    add_area_light("Rim_Cu", (45, -45, 55), (0, 0, 12), 9.0, 55, (1.0, 0.82, 0.64))
    add_area_light("Fill_Blue", (-55, 35, 10), (0, 0, 12), 5.0, 60, (0.60, 0.86, 1.0))
    set_camera((-36, -96, 26), (-1.5, 0.0, 12.0), lens_mm=66.0, fstop=6.3)
    render_shot(OUT_MAIN / "05_magnetspule_schlaganker.jpg", 1280, 720, 72)


def shot_06_arc_chute(variant: str):
    reset_scene()
    mats = build_materials()
    build_hero_mcb(mats, open_cutaway=True, tripped=True, show_arc=True)
    set_world_hdri(HDRI_STUDIO, strength=0.30, rot_z=0.4, bg_col=(0.025, 0.030, 0.040))
    add_area_light("Key_Low", (-45, -95, 20), (-10, 0, -18), 6.5, 80, (1.0, 0.96, 0.92))
    add_area_light("Rim_Edge", (35, -55, -10), (-10, 0, -18), 5.5, 60, (0.75, 0.90, 1.0))
    if variant == "A":
        set_camera((-22, -78, -14), (-10.0, 0.0, -18.5), lens_mm=85.0, fstop=5.6)
        render_shot(OUT_MAIN / "06_lichtbogen_loeschkammer_varA_nah.jpg", 1280, 720, 72)
    else:
        set_camera((-56, -68, -6), (-10.0, 0.0, -18.0), lens_mm=70.0, fstop=6.3)
        render_shot(OUT_VAR / "06_lichtbogen_loeschkammer_varB_34.jpg", 1280, 720, 72)


def main():
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else "all"
    tasks = {
        "01a": lambda: shot_01_panel("A"),
        "01b": lambda: shot_01_panel("B"),
        "02a": lambda: shot_02_product("A"),
        "02b": lambda: shot_02_product("B"),
        "03a": lambda: shot_03_cutaway("A"),
        "03b": lambda: shot_03_cutaway("B"),
        "04": shot_04_bimetal_macro,
        "05": shot_05_coil_plunger,
        "06a": lambda: shot_06_arc_chute("A"),
        "06b": lambda: shot_06_arc_chute("B"),
    }
    if only == "all":
        for fn in tasks.values():
            fn()
    else:
        for key in only.split(","):
            tasks[key.strip()]()
    print("PROTOTYPES_DONE")


if __name__ == "__main__":
    main()
