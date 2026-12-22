"""
render_v4_stills.py – Wisonaut LS-Schalter V4 (Cinematic Engineering).
Build123d-CAD + Blender 5.2 Cycles Metal GPU + PBR-Materialien + echtes Mechanik-Rig
+ prozeduraler Lichtbogen V4 (dynamisch an Kontakt- & Leitschienen-Koordinaten gebunden!).

Rendert die 8 geforderten hochwertigen Einzelbilder (1280×720, Cycles Metal GPU, AgX, OIDN)
direkt auf /Volumes/T7/Technik-Ausgaben/ls-schalter-v4/renders_v4/.

Unterstützt getrennte physikalische Auslöseszenarien:
  - scenario="short_circuit" (Kurzschluss: Magnetspule/Schlaganker aktiv, Bimetall gerade!)
  - scenario="overload"      (Überlast: Bimetall gebogen, Schlaganker in Ruhe!)
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

CAD_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/cad_parts")
TEX_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/textures")
OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/renders_v4")
HDRI_PHOTO = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")

OUT_DIR.mkdir(parents=True, exist_ok=True)
S = 0.01  # 1 mm -> 0.01 BU (muss zu build_mcb_cad_v4.py passen)


# ---------------------------------------------------------------------------
# Cycles Metal GPU Setup & Lighting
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
    sc.cycles.transparent_max_bounces = 6

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.05  # verhindert überbelichteten weißen Kunststoff!

    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 2.8
        gl.size = 6
        gl.mix = -0.45
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    return sc


def set_world_bright(strength: float = 0.62, rot_z: float = 1.05):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("WisonautV4World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    hdri = HDRI_PHOTO if HDRI_PHOTO.exists() else HDRI_STUDIO
    if hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, rot_z)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.78, 0.80, 0.84, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_area_light(name: str, loc_mm, target_mm, energy: float, size_mm: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size_mm * S
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = tuple(c * S for c in loc_mm)
    d = Vector(target_mm) * S - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def set_camera(loc_mm, target_mm, lens_mm: float = 50.0, fstop: float = 5.6, use_dof: bool = True):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens_mm
    cd.clip_start = 0.005
    cd.clip_end = 50.0
    co = bpy.data.objects.new("Cam", cd)
    bpy.context.collection.objects.link(co)
    co.location = tuple(c * S for c in loc_mm)
    d = Vector(target_mm) * S - co.location
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if use_dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = d.length
        cd.dof.aperture_fstop = fstop
    sc.camera = co
    return co


# ---------------------------------------------------------------------------
# Phase 3: Industrielle PBR-Materialien (maßstabsgetreu, keine Spielzeugoptik!)
# ---------------------------------------------------------------------------

def _pbr(
    name: str,
    base_col=(0.7, 0.7, 0.7),
    metallic: float = 0.0,
    rough_min: float = 0.25,
    rough_max: float = 0.40,
    scale: float = 80.0,
    bump_str: float = 0.03,
    ao_dist: float = 0.035,
    ao_dark: float = 0.42,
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

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.60
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = (ao_dark, ao_dark, ao_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.85
    mix.inputs[6].default_value = (*base_col, 1.0)
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = rough_min
    rr.inputs["To Max"].default_value = rough_max
    nt.links.new(n.outputs["Fac"], rr.inputs["Value"])
    nt.links.new(rr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_str > 0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.0009
        nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _em(name: str, col, strength: float):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*col, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _img_mat(name: str, path: Path, rough: float = 0.34):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path))
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_materials() -> dict[str, bpy.types.Material]:
    return {
        # Kunststoffe: leicht abgedunkelt gegen Ausfressen unter Keylight + feine Spritzgussstruktur!
        "pa_grey": _pbr("V4_PA66_LightGrey", (0.68, 0.70, 0.73), 0.0, 0.34, 0.48, 220.0, 0.032, 0.045, 0.44),
        "pa_dark": _pbr("V4_PA66_DarkCavity", (0.085, 0.10, 0.12), 0.0, 0.44, 0.62, 240.0, 0.04, 0.038, 0.24),
        "pa_bobbin": _pbr("V4_PA66_Bobbin", (0.58, 0.48, 0.34), 0.0, 0.36, 0.50, 180.0, 0.028, 0.03, 0.38),
        "pa_phenolic": _pbr("V4_Phenolic", (0.14, 0.10, 0.09), 0.0, 0.48, 0.64, 150.0, 0.045, 0.03, 0.26),
        "duct_grey": _pbr("V4_PVC_Duct", (0.44, 0.47, 0.51), 0.0, 0.38, 0.52, 160.0, 0.022, 0.05, 0.40),
        "toggle_black": _pbr("V4_Toggle", (0.05, 0.06, 0.075), 0.0, 0.26, 0.38, 180.0, 0.022, 0.03, 0.34),
        "din_clip": _pbr("V4_DinClip", (0.15, 0.21, 0.27), 0.0, 0.36, 0.48, 160.0, 0.02, 0.03, 0.34),
        # Metalle: gebürsteter Stahl, verzinkt, Kupfer mit dezenter Oxidation, Lackkupfer, Messing, AgNi-Silber
        "copper_enamel": _pbr("V4_Copper_Enamel", (0.83, 0.29, 0.10), 0.98, 0.13, 0.21, 110.0, 0.014, 0.025, 0.36, coat=0.72),
        "copper_bar": _pbr("V4_Copper_Ox", (0.76, 0.36, 0.17), 0.96, 0.20, 0.34, 90.0, 0.034, 0.03, 0.38, stretch_x=5.0),
        "copper_braid": _pbr("V4_Copper_Braid", (0.80, 0.38, 0.18), 0.97, 0.22, 0.36, 260.0, 0.065, 0.02, 0.30, stretch_x=8.0),
        "brass": _pbr("V4_Brass", (0.82, 0.60, 0.20), 0.96, 0.18, 0.30, 120.0, 0.026, 0.025, 0.36, stretch_x=4.0),
        "steel": _pbr("V4_BrushedSteel", (0.64, 0.67, 0.72), 0.96, 0.18, 0.31, 110.0, 0.030, 0.025, 0.34, stretch_x=6.5),
        "zinc_rail": _pbr("V4_GalvZinc", (0.58, 0.61, 0.65), 0.92, 0.26, 0.42, 48.0, 0.036, 0.04, 0.38),
        "deion_plate": _pbr("V4_Deion_CopperZinc", (0.42, 0.41, 0.43), 0.93, 0.24, 0.40, 100.0, 0.038, 0.02, 0.26),
        "silver_agni": _pbr("V4_Silver_AgNi", (0.91, 0.92, 0.94), 0.99, 0.10, 0.18, 95.0, 0.015, 0.02, 0.44),
        "bimetal_brass": _pbr("V4_Bimetal_MnCuNi", (0.80, 0.48, 0.18), 0.95, 0.18, 0.28, 125.0, 0.024, 0.02, 0.35),
        "bimetal_invar": _pbr("V4_Bimetal_Invar", (0.74, 0.78, 0.84), 0.96, 0.15, 0.25, 125.0, 0.024, 0.02, 0.35),
        "bimetal_seam": _pbr("V4_Bimetal_WeldSeam", (0.11, 0.09, 0.10), 0.75, 0.38, 0.56, 240.0, 0.06, 0.015, 0.20),
        "flag_green": _pbr("V4_Flag_Green", (0.08, 0.56, 0.25), 0.0, 0.28, 0.40, 100.0, 0.01, 0.02, 0.48),
        "flag_red": _pbr("V4_Flag_Red", (0.76, 0.11, 0.09), 0.0, 0.28, 0.40, 100.0, 0.01, 0.02, 0.48),
        "wire_brown": _pbr("V4_Wire_L", (0.26, 0.11, 0.055), 0.0, 0.34, 0.48, 130.0, 0.016, 0.03, 0.42, coat=0.22),
        "wire_blue": _pbr("V4_Wire_N", (0.06, 0.25, 0.64), 0.0, 0.34, 0.48, 130.0, 0.016, 0.03, 0.42, coat=0.22),
        "wire_pe": _pbr("V4_Wire_PE", (0.15, 0.52, 0.17), 0.0, 0.34, 0.48, 130.0, 0.016, 0.03, 0.42, coat=0.22),
        "cabinet_white": _pbr("V4_Cabinet", (0.74, 0.76, 0.77), 0.04, 0.42, 0.56, 85.0, 0.024, 0.07, 0.44),
        "mcb_label": _img_mat("V4_MCB_Label", TEX_DIR / "mcb_b16_v4.png", 0.34),
        "rcd_label": _img_mat("V4_RCD_Label", TEX_DIR / "rcd_40a_v4.png", 0.34),
        "panel_strip": _img_mat("V4_Panel_Strip", TEX_DIR / "panel_strip_v4.png", 0.40),
        "arc_core": _em("V4_Arc_Core", (0.82, 0.96, 1.0), 19.0),
        "arc_halo": _em("V4_Arc_Halo", (0.08, 0.54, 1.0), 8.2),
        "arc_violet": _em("V4_Arc_Violet", (0.46, 0.20, 1.0), 6.0),
        "spark_hot": _em("V4_Spark", (1.0, 0.58, 0.14), 16.0),
    }


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------

def import_stl(name: str, mat, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), parent=None, edge_split_deg: float = 34.0):
    bpy.ops.wm.stl_import(filepath=str(CAD_DIR / f"{name}.stl"))
    obj = bpy.context.active_object
    obj.name = name
    obj.location = tuple(c * S for c in loc_mm)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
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
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.location = tuple(c * S for c in loc_mm)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(38.0)
    if parent is not None:
        o.parent = parent
    return o


def make_cyl(name: str, r_mm: float, d_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), segs: int = 28, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_mm * S, radius2=r_mm * S, depth=d_mm * S)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.location = tuple(c * S for c in loc_mm)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    es.split_angle = math.radians(40.0)
    if parent is not None:
        o.parent = parent
    return o


def make_helix(name: str, radius_mm: float, height_mm: float, turns: int, wire_r_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), parent=None, add_leads: bool = False):
    curve = bpy.data.curves.new(f"{name}_C", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = wire_r_mm * S
    curve.bevel_resolution = 6
    sp = curve.splines.new("POLY")
    steps = turns * 30
    sp.points.add(steps)
    for i in range(steps + 1):
        u = i / steps
        ang = u * turns * 2.0 * math.pi
        sp.points[i].co = (radius_mm * math.cos(ang) * S, radius_mm * math.sin(ang) * S, (u - 0.5) * height_mm * S, 1.0)
    if add_leads:
        sp2 = curve.splines.new("POLY")
        sp2.points.add(2)
        sp2.points[0].co = (radius_mm * S, 0.0, -height_mm * 0.5 * S, 1.0)
        sp2.points[1].co = ((radius_mm + 2.4) * S, -0.8 * S, (-height_mm * 0.5 - 2.8) * S, 1.0)
        sp2.points[2].co = ((radius_mm + 2.8) * S, -1.2 * S, (-height_mm * 0.5 - 5.2) * S, 1.0)
    o = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(o)
    o.location = tuple(c * S for c in loc_mm)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    return o


def make_tube(name: str, pts_mm: list[tuple[float, float, float]], r_mm: float, mat, parent=None, smooth: bool = True):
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
    o = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    return o


def make_label_plane(name: str, w_mm: float, h_mm: float, loc_mm, mat, rot_deg=(0, 0, 0), parent=None):
    bm = bmesh.new()
    hw, hh = w_mm * 0.5 * S, h_mm * 0.5 * S
    f = bm.faces.new((
        bm.verts.new((-hw, -hh, 0.0)),
        bm.verts.new((hw, -hh, 0.0)),
        bm.verts.new((hw, hh, 0.0)),
        bm.verts.new((-hw, hh, 0.0)),
    ))
    uv = bm.loops.layers.uv.new()
    for loop, c in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv].uv = c
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    o.location = tuple(c * S for c in loc_mm)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    return o


# ---------------------------------------------------------------------------
# Phase 5: Prozeduraler Lichtbogen V4 (dynamisch zwischen realen Kontaktpunkten!)
# ---------------------------------------------------------------------------

def build_procedural_arc_v4(
    mats: dict,
    parent,
    p_moving_mm: Vector,
    p_fixed_mm: Vector,
    stage: str = "split",  # "ignite" | "climb" | "split"
    seed: int = 7,
):
    """
    Erzeugt einen zeitlich & geometrisch plausiblen Plasma-Lichtbogen DIREKT zwischen
    den echten Koordinaten von Bewegkontakt-Niet, Festkontakt-Niet, Leitschiene und Deion-Blechen.
    KEINE Skalierung um den Weltursprung!
    """
    rng = random.Random(seed)
    arc_root = bpy.data.objects.new("PlasmaArcV4", None)
    bpy.context.collection.objects.link(arc_root)
    arc_root.parent = parent

    if stage == "ignite":
        # Frisch gezündeter kurzer Lichtbogen direkt zwischen den sich trennenden AgNi-Nieten
        pairs = [(p_fixed_mm, p_moving_mm, 0.16, "arc_core"), (p_fixed_mm, p_moving_mm, 0.30, "arc_halo")]
        light_pos = (p_fixed_mm + p_moving_mm) * 0.5
        light_energy = 3.2
    elif stage == "climb":
        # Lichtbogen wandert über die Lichtbogenleitschiene in Richtung Löschkammer-Einlauf
        p_runner_lo = Vector((-7.5, -0.2, -16.5))
        p_runner_hi = Vector((-12.2, -0.3, -14.8))
        pairs = [
            (p_fixed_mm, p_moving_mm, 0.12, "arc_core"),
            (p_runner_lo, p_runner_hi, 0.15, "arc_core"),
            (p_runner_lo, p_runner_hi, 0.28, "arc_halo"),
            (p_fixed_mm, p_runner_hi, 0.13, "arc_violet"),
        ]
        light_pos = (p_runner_lo + p_runner_hi) * 0.5
        light_energy = 4.2
    else:
        # Vollständig in die V-Kerben der Deion-Bleche eingezogen & in mehrere Teilbögen zerlegt!
        p_chute_in = Vector((-13.2, -0.3, -19.0))
        pairs = [
            (Vector((-8.5, -0.2, -16.2)), Vector((-13.6, -0.3, -15.5)), 0.13, "arc_core"),
            (Vector((-8.5, -0.2, -18.5)), Vector((-13.6, -0.3, -18.8)), 0.13, "arc_core"),
            (Vector((-8.5, -0.2, -21.0)), Vector((-13.6, -0.3, -21.8)), 0.12, "arc_core"),
            (Vector((-8.0, -0.3, -16.5)), Vector((-14.0, -0.4, -18.5)), 0.26, "arc_halo"),
            (Vector((-8.2, -0.3, -19.2)), Vector((-14.0, -0.4, -21.6)), 0.24, "arc_halo"),
            (p_fixed_mm, p_chute_in, 0.12, "arc_violet"),
        ]
        light_pos = Vector((-11.5, -1.6, -18.5))
        light_energy = 4.8

    for idx, (a, b, rad, mk) in enumerate(pairs):
        steps = 12
        pts = []
        for k in range(steps + 1):
            u = k / steps
            env = math.sin(u * math.pi)
            p = a.lerp(b, u)
            # Kohärente harmonische Auslenkung + feines Plasma-Jitter (kein Chaos-Zickzack!)
            wave = math.sin(u * math.pi * 2.5 + idx * 1.4) * 0.55 * env
            jit = Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.22, 0.22), rng.uniform(-0.45, 0.45) + wave)) * env
            pts.append(tuple(p + jit))
        make_tube(f"ArcV4_Strand_{idx}", pts, rad, mats[mk], parent=arc_root, smooth=False)

    # Zurückhaltende, physikalisch glaubwürdige Mikro-Funken (kein Hollywood-Feuerwerk!)
    for sp_i in range(9):
        p = light_pos + Vector((rng.uniform(-4.5, 2.5), rng.uniform(-1.5, 0.8), rng.uniform(-3.5, 3.0)))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=rng.uniform(0.11, 0.20) * S)
        m = bpy.data.meshes.new(f"ArcV4_Spark_{sp_i}")
        bm.to_mesh(m)
        bm.free()
        o = bpy.data.objects.new(f"ArcV4_Spark_{sp_i}", m)
        bpy.context.collection.objects.link(o)
        o.location = tuple(p * S)
        o.data.materials.append(mats["spark_hot"])
        o.parent = arc_root

    ld = bpy.data.lights.new("ArcV4_Light", type="POINT")
    ld.color = (0.20, 0.68, 1.0)
    ld.energy = light_energy
    ld.shadow_soft_size = 0.025
    lo = bpy.data.objects.new("ArcV4_Light", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = tuple((light_pos + Vector((0, -1.8, 0))) * S)
    lo.parent = arc_root
    return arc_root


# ---------------------------------------------------------------------------
# Phase 4: Mechanisch gekoppelter LS-Schalter V4 (Kurzschluss vs. Überlast)
# ---------------------------------------------------------------------------

def build_mcb_v4(
    mats: dict,
    open_cutaway: bool = True,
    scenario: str = "short_circuit",
    trip_progress: float = 1.0,  # 0.0 = geschlossen, 0.35 = anfangs getrennt, 1.0 = voll offen
    arc_stage: str | None = "split",
):
    root = bpy.data.objects.new("Hero_MCB_V4", None)
    bpy.context.collection.objects.link(root)

    # Rückschale & Schnittkanten-Rahmen (umschließt alle 13 Deion-Bleche!)
    import_stl("housing_back", mats["pa_dark"] if open_cutaway else mats["pa_grey"], parent=root)
    import_stl("din_clip", mats["din_clip"], loc_mm=(29.0, 0.0, -40.5), parent=root)

    if open_cutaway:
        import_stl("housing_frame_cutaway", mats["pa_grey"], parent=root)
    else:
        import_stl("housing_front_closed", mats["pa_grey"], parent=root)
        make_label_plane("MCB_Label_V4", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=root)
        flag_mat = mats["flag_red"] if trip_progress > 0.5 else mats["flag_green"]
        make_box("Flag_Window_V4", (1.0, 4.2, 2.8), (-33.85, 0.0, -14.8), flag_mat, bevel_mm=0.18, parent=root)

    # Kipphebel (gekoppelt an trip_progress!)
    toggle_rot = 28.0 - 60.0 * trip_progress
    import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, toggle_rot, 0), parent=root)
    make_cyl("Toggle_Pin", 1.45, 13.8, (-23.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=root)

    # 6 Messing-Nieten
    for i, (rx, rz) in enumerate([(29.8, 36.8), (29.8, -36.8), (29.8, 22.0), (-29.5, 18.0), (-29.5, -18.0), (2.5, -37.5)]):
        make_cyl(f"Rivet_{i}", 1.45, 11.5 if open_cutaway else 17.8, (rx, 3.2 if open_cutaway else 0.0, rz), mats["brass"], rot_deg=(90, 0, 0), parent=root)

    # Präzise Käfigzugklemmen (PZ2-Gewindeschrauben + saubere Klemmbügel ohne Doppeloffset!)
    for pfx, z_p, r_d in [("term_in", 33.8, (0, 0, 0)), ("term_out", -33.8, (180, 0, 0))]:
        import_stl(f"{pfx}_cage", mats["brass"], loc_mm=(14.0, 0.5, z_p), rot_deg=r_d, parent=root)
        import_stl(f"{pfx}_screw", mats["steel"], loc_mm=(14.0, 0.5, z_p), rot_deg=r_d, parent=root)
    make_box("term_in_stirrup", (7.4, 10.2, 1.2), (14.0, 0.5, 34.3), mats["steel"], bevel_mm=0.15, parent=root)
    make_box("term_out_stirrup", (7.4, 10.2, 1.2), (14.0, 0.5, -34.3), mats["steel"], bevel_mm=0.15, parent=root)

    if not open_cutaway:
        return root

    # Strombahnen + obere Lichtbogen-Leitschiene
    import_stl("busbar_top_to_coil", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    import_stl("busbar_coil_to_fixed", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    import_stl("busbar_bimetal_to_out", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    import_stl("upper_arc_runner", mats["copper_bar"], loc_mm=(0, 0.2, 0), parent=root)

    # Magnetspule + Eisenkern + Rückholfeder + Schlaganker (NUR bei Kurzschluss aktiv!)
    coil_loc = (4.0, 0.2, 15.0)
    import_stl("coil_bobbin", mats["pa_bobbin"], loc_mm=coil_loc, parent=root)
    make_helix("Coil_CopperHelix", 6.5, 14.8, 10, 0.72, coil_loc, mats["copper_enamel"], rot_deg=(0, 90, 0), parent=root, add_leads=True)
    plunger_dx = -4.0 * min(1.0, trip_progress * 1.6) if scenario == "short_circuit" else 0.0
    # Rückholfeder im Feder-Zentrierkragen (komprimiert sich real mit plunger_dx!)
    spr_len = max(3.6, 6.4 + plunger_dx * 0.65)
    make_helix("Plunger_ReturnSpring", 2.35, spr_len, 6, 0.26, (-5.6 + plunger_dx * 0.3, 0.2, 15.0), mats["steel"], rot_deg=(0, 90, 0), parent=root)
    import_stl("coil_core", mats["steel"], loc_mm=coil_loc, parent=root)
    import_stl("plunger", mats["steel"], loc_mm=(coil_loc[0] + plunger_dx, coil_loc[1], coil_loc[2]), parent=root)
    import_stl("striker", mats["brass"], loc_mm=(coil_loc[0] + plunger_dx, coil_loc[1], coil_loc[2]), parent=root)

    # Zweischicht-Bimetall + Justierschraube (bleibt innerhalb X <= 24.5 mm -> KEINE Kollision mit Hutschiene!)
    bm_pivot = bpy.data.objects.new("BimetalV4", None)
    bpy.context.collection.objects.link(bm_pivot)
    bm_pivot.location = (17.0 * S, 0.2 * S, -17.5 * S)
    bm_pivot.parent = root
    make_box("Bimetal_Base", (5.8, 6.6, 5.0), (0.0, 0.0, 0.0), mats["brass"], bevel_mm=0.25, parent=bm_pivot)
    make_cyl("Bimetal_CalScrew", 1.5, 4.6, (4.2, 0.0, 0.4), mats["steel"], rot_deg=(0, 90, 0), parent=bm_pivot)
    make_cyl("Bimetal_CalNut", 2.35, 1.9, (3.2, 0.0, 0.4), mats["brass"], rot_deg=(0, 90, 0), segs=6, parent=bm_pivot)

    bend_mm = -4.2 * trip_progress if scenario == "overload" else -0.25
    segs = 22
    h_mm = 25.5
    for idx, (x_off, mk, nm) in enumerate([(-0.62, "bimetal_brass", "Bimetal_MnCuNi"), (0.62, "bimetal_invar", "Bimetal_Invar"), (0.0, "bimetal_seam", "Bimetal_Seam")]):
        thick = 0.16 if idx == 2 else 1.05
        bm = bmesh.new()
        rings = []
        for i in range(segs + 1):
            u = i / segs
            z = 2.0 + u * h_mm
            cx = (x_off + bend_mm * (u * u)) * S
            cz = z * S
            hx = thick * 0.5 * S
            hy = (2.82 if idx == 2 else 2.72) * S
            rings.append((bm.verts.new((cx - hx, -hy, cz)), bm.verts.new((cx + hx, -hy, cz)), bm.verts.new((cx + hx, hy, cz)), bm.verts.new((cx - hx, hy, cz))))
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
        o = bpy.data.objects.new(nm, mesh)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mats[mk])
        o.parent = bm_pivot

    # Isolierte Auslöseschiene (reagiert auf Kurzschluss-Stößel ODER Überlast-Bimetall!)
    bar_dx = -2.2 * trip_progress
    make_box("TripBar_Body", (21.0, 4.2, 2.2), (3.4 + bar_dx, 0.2, 6.8), mats["pa_phenolic"], bevel_mm=0.28, parent=root)
    make_box("TripBar_Pad", (2.6, 4.8, 4.0), (14.2 + bar_dx, 0.2, 7.6), mats["brass"], bevel_mm=0.22, parent=root)

    # Schaltschloss mit Gabelbolzen & Zugfeder (gekoppelt an trip_progress!)
    latch_rot = -4.0 + 18.0 * trip_progress
    import_stl("latch_plate", mats["steel"], loc_mm=(-13.5, 0.2, 7.2), rot_deg=(0, latch_rot, 0), parent=root)
    make_cyl("Latch_PivotPin", 1.25, 9.6, (-13.5, 0.2, 7.2), mats["brass"], rot_deg=(90, 0, 0), parent=root)
    make_cyl("Latch_EyePin", 0.72, 6.0, (-17.6, 0.2, 5.4), mats["steel"], rot_deg=(90, 0, 0), parent=root)
    make_tube("Toggle_LinkYoke", [(-21.0, 0.2, 2.4), (-16.2, 0.2, 4.4), (-9.0, 0.2, -1.6)], 0.85, mats["steel"], parent=root, smooth=False)
    make_helix("Latch_TensionSpring", 1.65, 7.4 - 1.2 * trip_progress, 8, 0.25, (-16.2, -1.2, 2.0), mats["steel"], rot_deg=(0, 22, 0), parent=root)

    # Festkontakt + Beweglicher Kontaktarm + AgNi-Silberniete
    import_stl("fixed_contact_carrier", mats["copper_bar"], loc_mm=(2.2, 0.2, -11.5), parent=root)
    p_fixed_rivet = Vector((-0.5, 0.2, -13.5))
    make_cyl("Fixed_AgNi", 2.0, 2.2, tuple(p_fixed_rivet), mats["silver_agni"], rot_deg=(0, 90, 0), parent=root)

    arm_deg = 22.0 * trip_progress
    arm_pivot = bpy.data.objects.new("MovingContactPivot", None)
    bpy.context.collection.objects.link(arm_pivot)
    piv_mm = Vector((-8.5, 0.2, -2.0))
    arm_pivot.location = tuple(piv_mm * S)
    arm_pivot.rotation_euler = (0.0, math.radians(arm_deg), 0.0)
    arm_pivot.parent = root
    import_stl("moving_contact_arm", mats["copper_bar"], parent=arm_pivot)
    make_cyl("Moving_PivotPin", 1.45, 9.2, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=arm_pivot)
    rivet_local = Vector((3.6, 0.0, -11.2))
    make_cyl("Moving_AgNi", 2.0, 2.2, tuple(rivet_local), mats["silver_agni"], rot_deg=(0, 90, 0), parent=arm_pivot)

    # Dynamische Weltkoordinate des beweglichen Kontaktniets (für Lichtbogen V4 & Litze!)
    rot_m = Matrix.Rotation(math.radians(arm_deg), 3, "Y")
    p_moving_rivet = piv_mm + (rot_m @ rivet_local)
    p_braid_start = piv_mm + (rot_m @ Vector((1.2, 0.0, -3.5)))

    # Geflochtene 7-strängige Kupferlitze mit gequetschten Messing-Endhülsen!
    make_cyl("Braid_Ferrule_A", 1.25, 2.8, tuple(p_braid_start), mats["brass"], rot_deg=(0, 90, 0), parent=root)
    make_cyl("Braid_Ferrule_B", 1.35, 3.0, (15.5, 0.2, -16.8), mats["brass"], rot_deg=(0, 90, 0), parent=root)
    for si in range(5):
        dy = (si - 2.0) * 0.36
        dz = math.sin(si * 1.3) * 0.28
        pts = [
            tuple(p_braid_start + Vector((0.8, dy, dz))),
            (-1.5, -1.6 + dy * 0.5, -1.8 + dz),
            (5.5, -1.8 + dy * 0.4, -5.8 - dz),
            (11.5, -0.9 + dy * 0.4, -12.6 + dz),
            (15.2, 0.2 + dy * 0.3, -16.8),
        ]
        make_tube(f"Copper_Braid_V4_{si}", pts, 0.34, mats["copper_braid"], parent=root, smooth=True)

    # 13 feine Deion-Löschbleche VOLLSTÄNDIG innerhalb der Gehäuse-Tasche, OHNE Kontaktarm-Kollision!
    chute = bpy.data.objects.new("ArcChute_V4", None)
    bpy.context.collection.objects.link(chute)
    chute.location = (-19.0 * S, 0.2 * S, -24.6 * S)
    chute.parent = root
    for i in range(13):
        import_stl("arc_chute_plate", mats["deion_plate"], loc_mm=(0.0, 0.0, (i - 6.0) * 1.80), parent=chute, edge_split_deg=25.0)
    make_box("ArcChute_BackWall", (16.8, 1.4, 24.5), (0.0, 6.8, 0.0), mats["pa_phenolic"], bevel_mm=0.2, parent=chute)

    if arc_stage is not None and trip_progress > 0.15:
        build_procedural_arc_v4(mats, root, p_moving_rivet, p_fixed_rivet, stage=arc_stage, seed=7)

    return root


# ---------------------------------------------------------------------------
# Sicherungskasten V4 (Verdrahtungskanäle, Beschriftungsstreifen, saubere Klemmen!)
# ---------------------------------------------------------------------------

def build_panel_v4(mats: dict):
    env = bpy.data.objects.new("Sicherungskasten_V4", None)
    bpy.context.collection.objects.link(env)

    # Verzinkte 35-mm-Hutschiene + Befestigungsschrauben
    import_stl("din_rail", mats["zinc_rail"], loc_mm=(27.0, 0.0, 0.0), parent=env)
    for sy in (-70.0, 145.0):
        make_cyl(f"Rail_MountScrew_{sy}", 2.6, 3.0, (34.2, sy, 0.0), mats["steel"], rot_deg=(0, 90, 0), parent=env)

    # Schrank-Rückwand & Seitenwände
    make_box("Cab_Back", (4.0, 440.0, 270.0), (39.0, 48.0, 0.0), mats["cabinet_white"], bevel_mm=0.8, parent=env)
    make_box("Cab_Top", (78.0, 440.0, 8.0), (5.0, 48.0, 131.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Cab_Bot", (78.0, 440.0, 8.0), (5.0, 48.0, -131.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    make_box("Cab_Right", (78.0, 8.0, 270.0), (5.0, 264.0, 0.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)

    # Geschlitzte graue PVC-Verdrahtungskanäle oben & unten (Adern enden SAUBER im Kanal!)
    make_box("Duct_Top", (26.0, 380.0, 24.0), (24.0, 50.0, 108.0), mats["duct_grey"], bevel_mm=0.8, parent=env)
    make_box("Duct_Bot", (26.0, 380.0, 24.0), (24.0, 50.0, -108.0), mats["duct_grey"], bevel_mm=0.8, parent=env)
    for dy in range(-120, 220, 16):
        make_box(f"DuctSlot_T_{dy}", (3.0, 5.5, 16.0), (10.5, dy, 105.0), mats["pa_dark"], bevel_mm=0.2, parent=env)
        make_box(f"DuctSlot_B_{dy}", (3.0, 5.5, 16.0), (10.5, dy, -105.0), mats["pa_dark"], bevel_mm=0.2, parent=env)

    # Beschriftungsstreifen unter der Hutschiene (Stromkreis-Namen!)
    make_label_plane("Panel_Circuit_Strip", 118.0, 14.5, (10.5, 42.0, -64.0), mats["panel_strip"], rot_deg=(90, 0, -90), parent=env)

    # Isolierte N-Sammelschiene SAUBER rechts von den braunen L-Adern (KEINE Kollision!)
    make_box("N_Block_Housing", (16.0, 74.0, 16.0), (26.0, 152.0, 76.0), mats["wire_blue"], bevel_mm=0.8, parent=env)
    make_box("N_Block_Brass", (10.0, 64.0, 9.0), (24.0, 152.0, 76.0), mats["brass"], bevel_mm=0.3, parent=env)
    for i in range(5):
        make_cyl(f"N_TermScrew_{i}", 1.9, 10.0, (22.0, 128.0 + i * 12.0, 81.5), mats["steel"], parent=env)

    # Untere isolierte Phasenschiene (Kammschiene)
    make_box("PhaseComb_Ins", (7.5, 118.0, 8.0), (14.0, 38.0, -45.5), mats["pa_dark"], bevel_mm=0.5, parent=env)
    make_box("PhaseComb_Cu", (2.0, 110.0, 6.8), (14.0, 38.0, -40.8), mats["copper_bar"], bevel_mm=0.2, parent=env)

    # 3 geschlossene Nachbar-B16 + 1 zweipoliger FI-Schutzschalter rechts (+Y)
    for idx, y_off in enumerate((18.2, 36.4, 54.6)):
        nb = bpy.data.objects.new(f"NB_MCB_{idx}", None)
        bpy.context.collection.objects.link(nb)
        nb.location = (0.0, y_off * S, 0.0)
        nb.parent = env
        import_stl("housing_back", mats["pa_grey"], parent=nb)
        import_stl("housing_front_closed", mats["pa_grey"], parent=nb)
        import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=nb)
        make_label_plane(f"NB_Lbl_{idx}", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=nb)
        make_box(f"NB_Flg_{idx}", (1.0, 4.2, 2.8), (-33.85, 0.0, -14.8), mats["flag_green"], bevel_mm=0.18, parent=nb)

    rcd = bpy.data.objects.new("NB_RCD", None)
    bpy.context.collection.objects.link(rcd)
    rcd.location = (0.0, 84.0 * S, 0.0)
    rcd.scale = (1.0, 2.0, 1.0)
    rcd.parent = env
    import_stl("housing_back", mats["pa_grey"], parent=rcd)
    import_stl("housing_front_closed", mats["pa_grey"], parent=rcd)
    import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=rcd)
    make_label_plane("RCD_Lbl", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["rcd_label"], rot_deg=(90, 0, -90), parent=rcd)
    make_box("RCD_TestBtn", (3.6, 4.2, 5.6), (-34.6, 3.8, 8.8), mats["wire_blue"], bevel_mm=0.35, parent=rcd)

    # Sauber in die Verdrahtungskanäle & N-Klemme geführte H07V-U-Adern (KEIN freies Ende!)
    wires = [
        ("W_L0", [(14.0, 0.5, 36.0), (14.5, 0.5, 68.0), (17.0, 12.0, 92.0), (20.0, 16.0, 108.0)], "wire_brown"),
        ("W_L1", [(14.0, 18.2, 36.0), (14.5, 18.2, 68.0), (17.0, 28.0, 92.0), (20.0, 32.0, 108.0)], "wire_brown"),
        ("W_L2", [(14.0, 36.4, 36.0), (14.5, 36.4, 68.0), (17.0, 44.0, 92.0), (20.0, 48.0, 108.0)], "wire_brown"),
        ("W_L3", [(14.0, 54.6, 36.0), (14.5, 54.6, 68.0), (17.0, 62.0, 92.0), (20.0, 66.0, 108.0)], "wire_brown"),
        ("W_N_RCD", [(14.0, 88.0, 36.0), (16.5, 96.0, 60.0), (22.0, 118.0, 72.0), (24.0, 128.0, 76.0)], "wire_blue"),
        ("W_N_Out", [(24.0, 152.0, 80.0), (23.0, 152.0, 98.0), (22.0, 152.0, 108.0)], "wire_blue"),
        ("W_PE_Out", [(22.0, 178.0, 78.0), (22.0, 178.0, 108.0)], "wire_pe"),
        ("W_Sup_L", [(14.0, 84.0, -36.0), (15.5, 84.0, -70.0), (18.5, 64.0, -96.0), (21.0, 54.0, -108.0)], "wire_brown"),
        ("W_Sup_N", [(14.0, 72.0, -36.0), (15.5, 72.0, -72.0), (18.5, 50.0, -96.0), (21.0, 38.0, -108.0)], "wire_blue"),
    ]
    for nm, pts, mk in wires:
        make_tube(nm, pts, 1.55, mats[mk], parent=env, smooth=True)
    return env


def setup_bright_lights():
    set_world_bright(strength=0.62, rot_z=1.05)
    add_area_light("Key_Soft", (-215, -125, 145), (0, 18, 0), 30.0, 240, (1.0, 0.98, 0.95))
    add_area_light("Fill_Cool", (-195, 170, 35), (0, 18, 0), 11.0, 260, (0.86, 0.93, 1.0))
    add_area_light("Rim_Edge", (85, -90, 130), (0, 0, 0), 13.0, 130, (1.0, 0.97, 0.92))


def render_shot(out_name: str, samples: int = 56, rx: int = 1280, ry: int = 720):
    sc = bpy.context.scene
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    path = OUT_DIR / out_name
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f"V4_RENDERED: {path}")


# ---------------------------------------------------------------------------
# Phase 8: Alle 8 geforderten hochwertigen V4-Einzelbilder
# ---------------------------------------------------------------------------

def main():
    shots = [
        ("01_sicherungskasten.jpg", False, "short_circuit", 0.0, None, (-255, -135, 22), (0, 42, 0), 38.0, 6.3, 56),
        ("02_ls_schalter_aussen.jpg", False, "short_circuit", 0.0, None, (-175, -122, 22), (-4, 0, 0), 56.0, 7.1, 56),
        ("03_vollstaendiger_querschnitt.jpg", True, "short_circuit", 1.0, "split", (-68, -195, 12), (0, 0, -2), 54.0, 9.0, 64),
        ("04_magnetspule_makro.jpg", True, "short_circuit", 0.85, None, (-12, -96, 13), (2.5, 0, 14.5), 76.0, 6.3, 68),
        ("05_ausloesemechanik_makro.jpg", True, "short_circuit", 0.65, None, (-32, -88, 6), (-11, 0, 3.5), 78.0, 5.6, 68),
        ("06_kontakttrennung.jpg", True, "short_circuit", 0.35, "ignite", (-16, -78, -11), (-4.5, 0, -13.0), 84.0, 5.6, 72),
        ("07_lichtbogen.jpg", True, "short_circuit", 0.65, "climb", (-18, -80, -13), (-7.5, 0, -16.0), 80.0, 5.6, 72),
        ("08_loeschkammer.jpg", True, "short_circuit", 1.0, "split", (-28, -86, -18), (-12.5, 0, -21.5), 78.0, 5.6, 72),
    ]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else "all"
    for fname, is_open, scen, tp, astage, cloc, ctgt, lens, fst, samp in shots:
        if only != "all" and not any(fname.startswith(k.strip()) for k in only.split(",")):
            continue
        reset_scene()
        mats = build_materials()
        setup_bright_lights()
        build_panel_v4(mats)
        build_mcb_v4(mats, open_cutaway=is_open, scenario=scen, trip_progress=tp, arc_stage=astage)
        set_camera(cloc, ctgt, lens_mm=lens, fstop=fst)
        render_shot(fname, samples=samp)
    print("V4_ALL_STILLS_DONE")


if __name__ == "__main__":
    main()
