"""
render_hero_stills.py – Wisonaut Sicherheitsgurt-Aufroller (ELR) Hero-Szenenbilder.

100 % codebasierte, präzise bmesh-CAD-Modellierung + Blender 5.2 Cycles Metal GPU (AgX, OIDN).
Rendert die beiden Abnahme-Hero-Bilder (1080×1920):
  1. 01_gurtaufroller_cutaway_1080x1920.jpg  (Alltags-Kontext an B-Säule + Gehäuse-Schnitt, freilaufend)
  2. 02_sperrmechanik_makro_1080x1920.jpg    (85 mm Makro: Kugel auf Rampe -> Hebel -> Klinke im Zahnkranz)
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2")
OUT_DIR.mkdir(parents=True, exist_ok=True)

HDRI_PHOTO = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")

# Maßstab: 1 mm = 0.01 Blender Units
S = 0.01


def mm(v):
    if isinstance(v, (tuple, list)):
        return tuple(c * S for c in v)
    return v * S


# ---------------------------------------------------------------------------
# Cycles Metal GPU & Scene Setup
# ---------------------------------------------------------------------------

def reset_scene(samples: int = 96):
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
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 4

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05
    return sc


def setup_world(strength: float = 0.65, rot_z: float = 0.85):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("WisonautELRWorld")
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
        bg.inputs["Color"].default_value = (0.72, 0.75, 0.80, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_area_light(name: str, loc_mm, target_mm, energy: float, size_mm: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = mm(size_mm)
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = mm(loc_mm)
    d = Vector(mm(target_mm)) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def set_camera(loc_mm, target_mm, lens_mm: float = 50.0, fstop: float = 4.5, focus_mm=None):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("HeroCam")
    cd.lens = lens_mm
    cd.sensor_width = 36.0
    cd.clip_start = 0.005
    cd.clip_end = 50.0
    co = bpy.data.objects.new("HeroCam", cd)
    bpy.context.collection.objects.link(co)
    co.location = mm(loc_mm)
    tgt = Vector(mm(target_mm))
    co.rotation_euler = (tgt - co.location).to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = True
    fp = Vector(mm(focus_mm)) if focus_mm is not None else tgt
    cd.dof.focus_distance = (fp - co.location).length
    cd.dof.aperture_fstop = fstop
    sc.camera = co
    return co


# ---------------------------------------------------------------------------
# PBR Materials (physically plausible metals, molded ABS, woven webbing)
# ---------------------------------------------------------------------------

def make_metal_mat(name: str, base_color, roughness=0.28, metallic=0.95, noise_scale=85.0, bump_strength=0.04, aniso=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (noise_scale, noise_scale * (4.0 if aniso > 0 else 1.0), noise_scale)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (max(0.03, roughness - 0.09),) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (min(0.85, roughness + 0.10),) * 3 + (1.0,)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_abs_plastic_mat(name: str, base_color, roughness=0.42, bump_strength=0.06):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (roughness - 0.07,) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (roughness + 0.08,) * 3 + (1.0,)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0015

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_webbing_mat(name: str = "SeatbeltWebbing"):
    """Realistisch geripptes Polyester-Gurtband (Fischgrät-/Rippenstruktur)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Längsrippen + feine Querfäden
    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "X"
    wave_y.inputs["Scale"].default_value = 32.0
    wave_y.inputs["Distortion"].default_value = 0.25

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 110.0

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.45

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.15
    col_ramp.color_ramp.elements[0].color = (0.025, 0.028, 0.033, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.85
    col_ramp.color_ramp.elements[1].color = (0.085, 0.092, 0.105, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tc.outputs["Object"], wave_y.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wave_z.inputs["Vector"])
    nt.links.new(wave_y.outputs["Fac"], mix.inputs["A"])
    nt.links.new(wave_z.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_materials():
    return {
        "zinc_steel": make_metal_mat("ZincSteelFrame", (0.58, 0.61, 0.65), roughness=0.30, metallic=0.92, noise_scale=70.0, bump_strength=0.05, aniso=0.25),
        "ratchet_steel": make_metal_mat("RatchetBrushedSteel", (0.70, 0.72, 0.75), roughness=0.22, metallic=0.96, noise_scale=110.0, bump_strength=0.035, aniso=0.45),
        "pawl_dark": make_metal_mat("HardenedPawlSteel", (0.20, 0.22, 0.25), roughness=0.26, metallic=0.92, noise_scale=95.0, bump_strength=0.03),
        "chrome_ball": make_metal_mat("ChromeSensorBall", (0.92, 0.94, 0.97), roughness=0.045, metallic=1.0, noise_scale=200.0, bump_strength=0.005),
        "brass_pin": make_metal_mat("BrassPivotPin", (0.82, 0.62, 0.24), roughness=0.22, metallic=0.95, noise_scale=120.0, bump_strength=0.02),
        "spring_steel": make_metal_mat("SpringSteel", (0.52, 0.54, 0.58), roughness=0.20, metallic=0.96, noise_scale=150.0, bump_strength=0.015),
        "accent_orange": make_metal_mat("AnodizedOrangeLever", (0.88, 0.28, 0.04), roughness=0.28, metallic=0.78, noise_scale=130.0, bump_strength=0.025),
        "abs_housing": make_abs_plastic_mat("ABSHousingBlack", (0.055, 0.060, 0.068), roughness=0.40, bump_strength=0.06),
        "abs_cage": make_abs_plastic_mat("SensorCageCharcoal", (0.12, 0.13, 0.15), roughness=0.38, bump_strength=0.04),
        "cut_edge": make_abs_plastic_mat("CutawayEdgeHighlight", (0.72, 0.22, 0.08), roughness=0.35, bump_strength=0.02),
        "webbing": make_webbing_mat(),
        "bpillar_metal": make_metal_mat("BPillarBodyMetal", (0.22, 0.24, 0.27), roughness=0.46, metallic=0.65, noise_scale=55.0, bump_strength=0.04),
        "interior_trim": make_abs_plastic_mat("CarInteriorTrim", (0.64, 0.65, 0.67), roughness=0.58, bump_strength=0.07),
    }


# ---------------------------------------------------------------------------
# Mesh Helpers (bevels, extrusions, bolts, springs, involute-style ratchet)
# ---------------------------------------------------------------------------

def finalize_obj(name: str, bm: bmesh.types.BMesh, mat, bevel_mm: float = 0.0, bevel_segs: int = 2, smooth: bool = True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel_mm > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = mm(bevel_mm)
        mod.segments = bevel_segs
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        mod.use_clamp_overlap = True
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
        try:
            wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
        except Exception:
            pass
    return obj


def extrude_2d_profile_x(name: str, pts_yz_mm, x0_mm: float, x1_mm: float, mat, bevel_mm: float = 0.35):
    """Extrudiert ein 2D-Profil in der YZ-Ebene entlang X von x0_mm bis x1_mm."""
    bm = bmesh.new()
    v_front = [bm.verts.new((mm(x0_mm), mm(y), mm(z))) for (y, z) in pts_yz_mm]
    v_back = [bm.verts.new((mm(x1_mm), mm(y), mm(z))) for (y, z) in pts_yz_mm]
    n = len(pts_yz_mm)
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_front[j], v_back[j], v_back[i]])
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2)


def add_cylinder_x(name: str, x0_mm: float, x1_mm: float, y_mm: float, z_mm: float, r_mm: float, mat, segs: int = 48, bevel_mm: float = 0.3):
    bm = bmesh.new()
    length = mm(x1_mm - x0_mm)
    cx = mm((x0_mm + x1_mm) * 0.5)
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=mm(r_mm),
        radius2=mm(r_mm),
        depth=length,
        matrix=Matrix.Translation((cx, mm(y_mm), mm(z_mm))) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2)


def add_hollow_ring_x(name: str, x0_mm: float, x1_mm: float, y_mm: float, z_mm: float, r_in_mm: float, r_out_mm: float, mat, segs: int = 64, bevel_mm: float = 0.25):
    bm = bmesh.new()
    ring_in_0, ring_out_0 = [], []
    ring_in_1, ring_out_1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cy, cz = math.cos(a), math.sin(a)
        ring_in_0.append(bm.verts.new((mm(x0_mm), mm(y_mm + r_in_mm * cy), mm(z_mm + r_in_mm * cz))))
        ring_out_0.append(bm.verts.new((mm(x0_mm), mm(y_mm + r_out_mm * cy), mm(z_mm + r_out_mm * cz))))
        ring_in_1.append(bm.verts.new((mm(x1_mm), mm(y_mm + r_in_mm * cy), mm(z_mm + r_in_mm * cz))))
        ring_out_1.append(bm.verts.new((mm(x1_mm), mm(y_mm + r_out_mm * cy), mm(z_mm + r_out_mm * cz))))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([ring_in_0[i], ring_out_0[i], ring_out_0[j], ring_in_0[j]])
        bm.faces.new([ring_in_1[j], ring_out_1[j], ring_out_1[i], ring_in_1[i]])
        bm.faces.new([ring_out_0[i], ring_out_1[i], ring_out_1[j], ring_out_0[j]])
        bm.faces.new([ring_in_0[j], ring_in_1[j], ring_in_1[i], ring_in_0[i]])
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2)


def add_hex_bolt(name: str, loc_mm, axis: str, head_r_mm: float, head_h_mm: float, shaft_r_mm: float, shaft_l_mm: float, mat):
    """Präzise Sechskantschraube mit Flansch/Unterlegscheibe."""
    bm = bmesh.new()
    rot = Matrix.Identity(4)
    if axis == "X":
        rot = Matrix.Rotation(math.pi / 2, 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(-math.pi / 2, 4, "X")
    base = Matrix.Translation(mm(loc_mm)) @ rot

    # Unterlegscheibe
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=mm(head_r_mm * 1.28), radius2=mm(head_r_mm * 1.28), depth=mm(1.8),
        matrix=base @ Matrix.Translation((0, 0, mm(0.9))),
    )
    # Sechskantkopf
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6,
        radius1=mm(head_r_mm), radius2=mm(head_r_mm * 0.96), depth=mm(head_h_mm),
        matrix=base @ Matrix.Translation((0, 0, mm(1.8 + head_h_mm * 0.5))),
    )
    # Schaft
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=24,
        radius1=mm(shaft_r_mm), radius2=mm(shaft_r_mm), depth=mm(shaft_l_mm),
        matrix=base @ Matrix.Translation((0, 0, -mm(shaft_l_mm * 0.5))),
    )
    return finalize_obj(name, bm, mat, bevel_mm=0.35, bevel_segs=2)


def add_helical_spring(name: str, p0_mm, p1_mm, radius_mm: float, wire_r_mm: float, turns: float, mat):
    """Echte 3D-Schraubenfeder zwischen zwei Punkten p0_mm und p1_mm."""
    v0 = Vector(mm(p0_mm))
    v1 = Vector(mm(p1_mm))
    vec = v1 - v0
    length = vec.length
    z_dir = vec.normalized()
    up = Vector((1, 0, 0)) if abs(z_dir.x) < 0.8 else Vector((0, 1, 0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = mm(wire_r_mm)
    curve_data.bevel_resolution = 6
    spline = curve_data.splines.new("POLY")
    steps = int(turns * 24)
    spline.points.add(steps)
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi
        # Enden leicht verjüngen für saubere Ösenanlage
        r_local = mm(radius_mm) * (0.25 if (i == 0 or i == steps) else 1.0)
        pos = v0 + z_dir * (t * length) + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * r_local
        spline.points[i].co = (pos.x, pos.y, pos.z, 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


# ---------------------------------------------------------------------------
# ELR Seatbelt Retractor Assembly (all coordinates in mm, Spool axis = X)
# ---------------------------------------------------------------------------

def build_ratchet_wheel(mats, x0_mm=26.0, x1_mm=32.5, num_teeth=22, r_root=25.5, r_tip=31.0, rot_deg=0.0):
    """Asymmetrischer Sägezahn-Sperrkranz (steile Sperrflanke, flache Rückflanke)."""
    pts = []
    rot = math.radians(rot_deg)
    for i in range(num_teeth):
        a0 = rot + 2.0 * math.pi * i / num_teeth
        da = 2.0 * math.pi / num_teeth
        # 4 Punkte pro Zahn für präzise steile Sperrflanke & schmalen Zahnkopf
        a_root = a0
        a_steep = a0 + da * 0.14
        a_tip_end = a0 + da * 0.28
        a_back = a0 + da * 0.88
        pts.append((r_root * math.cos(a_root), r_root * math.sin(a_root)))
        pts.append((r_tip * math.cos(a_steep), r_tip * math.sin(a_steep)))
        pts.append((r_tip * math.cos(a_tip_end), r_tip * math.sin(a_tip_end)))
        pts.append((r_root * math.cos(a_back), r_root * math.sin(a_back)))

    wheel = extrude_2d_profile_x("RatchetWheel", pts, x0_mm, x1_mm, mats["ratchet_steel"], bevel_mm=0.28)
    # Zentrale Nabe + Vertiefung + Seegerring-Optik
    add_cylinder_x("RatchetHub", x0_mm - 2.0, x1_mm + 2.8, 0.0, 0.0, 12.5, mats["zinc_steel"], segs=40, bevel_mm=0.35)
    add_cylinder_x("SpoolShaftEnd", x0_mm - 4.0, x1_mm + 5.5, 0.0, 0.0, 6.2, mats["pawl_dark"], segs=32, bevel_mm=0.25)
    # 6 runde Erleichterungs-Bohrungen als optische Aussparungs-Ringe auf der Zahnradfläche
    for k in range(6):
        ak = rot + math.radians(k * 60.0 + 15.0)
        hy = 18.2 * math.cos(ak)
        hz = 18.2 * math.sin(ak)
        add_cylinder_x(f"WheelBoss_{k}", x1_mm - 0.6, x1_mm + 0.8, hy, hz, 2.4, mats["pawl_dark"], segs=24, bevel_mm=0.15)
    return wheel


def build_elr_retractor(mats, locked: bool = False):
    """
    Baut den kompletten Auto-Gurtaufroller:
    - B-Säulen-Trägerblech & Verkleidung im Hintergrund (Realitätskontext)
    - U-förmiger verzinkter Stahlrahmen (X = -32 bis +32 mm, Z = -55 bis +48 mm)
    - Gurtspule mit aufgewickeltem Polyester-Gurtband + nach oben laufendem Gurt
    - Präziser 22-Zahn-Sägezahn-Sperrkranz auf der rechten Seite (X = 26..32.5 mm)
    - Gehärtete Stahl-Sperrklinke mit Messing-Lagerbolzen + Schraubenfeder
    - Konischer Kugelsensor-Käfig unter dem Zahnkranz mit polierter Stahlkugel + orange eloxiertem Auslösehebel
    - Aufgeschnittenes mattschwarzes ABS-Gehäuse (Cutaway auf der rechten Seite)
    """
    # 1. B-Säulen-Karosserieblech & helle Verkleidung im Hintergrund (Y = -48 mm)
    bm_bp = bmesh.new()
    bmesh.ops.create_cube(
        bm_bp, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -52.0, 15.0))) @ Matrix.Diagonal((mm(190.0), mm(8.0), mm(360.0), 1.0)),
    )
    finalize_obj("BPillarPlate", bm_bp, mats["bpillar_metal"], bevel_mm=1.2)

    # Vertikale Karosserie-Versteifungssicken auf der B-Säule
    for sx in (-62.0, 62.0):
        bm_rib = bmesh.new()
        bmesh.ops.create_cube(
            bm_rib, size=1.0,
            matrix=Matrix.Translation(mm((sx, -46.5, 15.0))) @ Matrix.Diagonal((mm(18.0), mm(5.0), mm(320.0), 1.0)),
        )
        finalize_obj(f"BPillarRib_{sx}", bm_rib, mats["bpillar_metal"], bevel_mm=1.5)

    # Helle Fahrzeug-Innenverkleidungskante rechts/links im Hintergrund (Depth & Realismus)
    bm_trim = bmesh.new()
    bmesh.ops.create_cube(
        bm_trim, size=1.0,
        matrix=Matrix.Translation(mm((-105.0, -32.0, 20.0))) @ Matrix.Diagonal((mm(26.0), mm(42.0), mm(360.0), 1.0)),
    )
    finalize_obj("InteriorTrimEdge", bm_trim, mats["interior_trim"], bevel_mm=4.0)

    # 2. U-förmiger verzinkter Stahlrahmen (Rückenplatte + linker & rechter Schenkel)
    # Rückenplatte (verschraubt an B-Säule bei Y = -36..-32 mm)
    bm_back = bmesh.new()
    bmesh.ops.create_cube(
        bm_back, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -37.0, -14.0))) @ Matrix.Diagonal((mm(62.0), mm(4.5), mm(118.0), 1.0)),
    )
    finalize_obj("FrameBackplate", bm_back, mats["zinc_steel"], bevel_mm=0.8)

    # Befestigungs-Schraube M10 unten an der B-Säulen-Lasche
    add_hex_bolt("BPillarBoltBottom", (0.0, -34.5, -56.0), "Y", head_r_mm=8.5, head_h_mm=6.0, shaft_r_mm=5.0, shaft_l_mm=18.0, mat=mats["ratchet_steel"])
    add_hex_bolt("BPillarBoltTop", (0.0, -34.5, 36.0), "Y", head_r_mm=6.5, head_h_mm=4.8, shaft_r_mm=3.8, shaft_l_mm=14.0, mat=mats["ratchet_steel"])

    # Linker & rechter Schenkel des U-Rahmens (mit geschwungener Industriekontur, inkl. Sensor-Lasche unten)
    side_profile = [
        (-35.0, -68.0),
        (26.0, -68.0),
        (37.0, -34.0),
        (37.0, 22.0),
        (16.0, 40.0),
        (-35.0, 40.0),
    ]
    extrude_2d_profile_x("FrameWallLeft", side_profile, -31.0, -26.5, mats["zinc_steel"], bevel_mm=0.55)
    # Rechter Schenkel sitzt sauber hinter dem Sperrkranz (X = 21.0..25.2 mm)
    extrude_2d_profile_x("FrameWallRight", side_profile, 21.0, 25.2, mats["zinc_steel"], bevel_mm=0.55)

    # Oberer Gurtführungsbügel (verchromter Stahlbügel durch den das Gurtband läuft)
    bm_guide = bmesh.new()
    bmesh.ops.create_cube(
        bm_guide, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -12.0, 44.0))) @ Matrix.Diagonal((mm(64.0), mm(18.0), mm(4.5), 1.0)),
    )
    finalize_obj("WebbingGuideBar", bm_guide, mats["zinc_steel"], bevel_mm=0.9)

    # 3. Gurtspule & gewebtes Polyester-Gurtband (X = -25 bis +20 mm)
    add_cylinder_x("SpoolCore", -26.0, 21.5, 0.0, 0.0, 14.0, mats["zinc_steel"], segs=40, bevel_mm=0.3)
    # Aufgewickelte Gurtlagen (Zylinder mit feiner Rippenstruktur)
    add_hollow_ring_x("SpoolWebbingRoll", -24.5, 19.5, 0.0, 0.0, 14.0, 28.5, mats["webbing"], segs=64, bevel_mm=0.6)
    # Seitliche Aluminium-Flanschscheiben der Spule
    add_hollow_ring_x("SpoolFlangeLeft", -25.8, -24.3, 0.0, 0.0, 10.0, 30.2, mats["ratchet_steel"], segs=56, bevel_mm=0.25)
    add_hollow_ring_x("SpoolFlangeRight", 19.3, 20.8, 0.0, 0.0, 10.0, 30.2, mats["ratchet_steel"], segs=56, bevel_mm=0.25)

    # Nach oben laufendes Gurtband (tangential von der Spule durch den Führungsbügel nach oben!)
    bm_belt = bmesh.new()
    belt_pts = [
        (-24.0, 26.8, 8.0),
        (19.0, 26.8, 8.0),
        (19.0, 24.6, 8.0),
        (-24.0, 24.6, 8.0),
    ]
    # Extrusion nach oben leicht nach hinten geneigt (wie im Auto zur B-Säulen-Umlenkung)
    segs_z = 16
    rings = []
    for k in range(segs_z + 1):
        t = k / segs_z
        z = 4.0 + t * 155.0
        # Leichte S-Kurve von der Rolle durch die Führung nach oben
        y_off = 25.8 * (1.0 - t * 0.65) - 6.0 * math.sin(t * math.pi * 0.7)
        r = [
            bm_belt.verts.new(mm((-24.0, y_off + 1.1, z))),
            bm_belt.verts.new(mm((19.0, y_off + 1.1, z))),
            bm_belt.verts.new(mm((19.0, y_off - 1.1, z))),
            bm_belt.verts.new(mm((-24.0, y_off - 1.1, z))),
        ]
        rings.append(r)
    for k in range(segs_z):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            bm_belt.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm_belt.faces.new(rings[0])
    bm_belt.faces.new(list(reversed(rings[-1])))
    finalize_obj("SeatbeltStrap", bm_belt, mats["webbing"], bevel_mm=0.25, bevel_segs=2)

    # 4. Sägezahn-Sperrkranz (X = 26.0..32.5 mm)
    # Winkel exakt so gewählt, dass unten eine steile Sperrflanke formschlüssig an der Klinkennase anliegt
    wheel_rot = -15.5 if locked else 4.0
    build_ratchet_wheel(mats, x0_mm=26.0, x1_mm=32.5, num_teeth=22, r_root=25.5, r_tip=31.0, rot_deg=wheel_rot)

    # 5. Gehärtete Stahl-Sperrklinke (Locking Pawl) mit Lagerbolzen bei (Y = 27.5, Z = -28.5)
    pivot_y, pivot_z = 27.5, -28.5
    # Klinken-Geometrie im lokalen Koordinatensystem (Drehpunkt = 0,0; Nase zeigt nach links-oben zum Zahnkranz!)
    pawl_local = [
        (-4.5, -5.0),
        (5.2, -4.6),
        (6.4, 1.5),
        (2.4, 5.8),
        (-12.5, 7.2),   # obere Flanke zur Sperrnase
        (-21.2, 8.8),   # scharfe gehärtete Sperrnase (greift formschlüssig in Zahnlücke!)
        (-21.8, 4.6),   # Sperr-Kontaktfläche
        (-13.5, 0.8),   # Unterseite (Kontaktfläche für den orangefarbenen Auslösehebel)
        (-5.5, -1.8),
    ]
    # Drehwinkel: im gesperrten Zustand sauber nach oben in die Zahnlücke geschwenkt (kein Clipping!)
    pawl_angle_deg = 17.5 if locked else -3.5
    ang_rad = math.radians(pawl_angle_deg)
    ca, sa = math.cos(ang_rad), math.sin(ang_rad)
    pawl_world = [
        (pivot_y + py * ca - pz * sa, pivot_z + py * sa + pz * ca)
        for (py, pz) in pawl_local
    ]
    extrude_2d_profile_x("LockingPawl", pawl_world, 26.2, 32.3, mats["pawl_dark"], bevel_mm=0.30)
    # Messing-Lagerbolzen der Sperrklinke (verankert im rechten Rahmen-Schenkel)
    add_cylinder_x("PawlPivotPin", 21.0, 35.5, pivot_y, pivot_z, 3.5, mats["brass_pin"], segs=32, bevel_mm=0.25)

    # Echte wendelförmige Rückholfeder zwischen Rahmen-Stift (Y=32.5, Z=-10.5) und Klinken-Haken
    add_cylinder_x("SpringAnchorPin", 24.5, 34.0, 32.5, -10.5, 2.0, mats["brass_pin"], segs=24, bevel_mm=0.15)
    hook_y = pivot_y + (-1.5 * ca - 5.2 * sa)
    hook_z = pivot_z + (-1.5 * sa + 5.2 * ca)
    add_helical_spring(
        "PawlReturnSpring",
        (30.5, 32.5, -10.5),
        (30.5, hook_y, hook_z),
        radius_mm=2.1,
        wire_r_mm=0.46,
        turns=7.5,
        mat=mats["spring_steel"],
    )

    # 6. Fahrzeug-Kugelsensor (Ball-in-Cup) sauber bündig an FrameWallRight (X = 25.4..34.8 mm, null Durchdringung!)
    # Präzise V-Rampen-Mulde bei Zentrum (Y = 2.0, Z = -60.5) -> man sieht sofort die schräge Rampe!
    cup_y, cup_z = 2.0, -60.5
    cradle_profile = [
        (cup_y - 17.5, cup_z - 5.5),
        (cup_y + 17.5, cup_z - 5.5),
        (cup_y + 17.5, cup_z + 7.2),
        (cup_y + 13.0, cup_z + 7.2),
        (cup_y + 2.2, cup_z + 0.0),   # rechter Rampen-Boden
        (cup_y - 2.2, cup_z + 0.0),   # linker Rampen-Boden
        (cup_y - 13.0, cup_z + 7.2),  # linke Rampe oben
        (cup_y - 17.5, cup_z + 7.2),
    ]
    extrude_2d_profile_x("SensorRampCradle", cradle_profile, 25.4, 34.8, mats["abs_cage"], bevel_mm=0.35)
    # Rückwand der Rampen-Mulde (bündig an FrameWallRight)
    bm_cback = bmesh.new()
    bmesh.ops.create_cube(
        bm_cback, size=1.0,
        matrix=Matrix.Translation(mm((26.2, cup_y, cup_z + 1.0))) @ Matrix.Diagonal((mm(1.6), mm(35.0), mm(12.5), 1.0)),
    )
    finalize_obj("SensorCradleBack", bm_cback, mats["abs_cage"], bevel_mm=0.2)

    # Polierte Chromstahl-Kugel (Radius = 7.0 mm, X = 30.2 mm mittig in der Mulde!)
    # Rampenwinkel ~ 33°:
    # - Normal (locked=False): liegt ruhig tief in der Mitte (Y = cup_y, Z = cup_z + 7.0 = -53.5)
    # - Bremsung (locked=True): rollt sauber rechts die Rampe hoch (Y = cup_y + 6.4, Z = cup_z + 10.6 = -49.9)
    ball_r = 7.0
    ball_y = cup_y + (6.4 if locked else 0.0)
    ball_z = cup_z + (10.6 if locked else 7.0)
    bm_ball = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm_ball, u_segments=48, v_segments=32, radius=mm(ball_r),
        matrix=Matrix.Translation(mm((30.2, ball_y, ball_z))),
    )
    finalize_obj("SensorSteelBall", bm_ball, mats["chrome_ball"], bevel_mm=0.0)

    # Orange-eloxierter Auslösehebel (Sensor Lever) liegt tangential AUF der Stahlkugel auf (null Clipping!)
    # Kugel-Oberkante:
    # - Normal:  Z = -53.5 + 7.0 = -46.5 bei Y = 2.0
    # - Locked:  Z = -49.9 + 7.0 = -42.9 bei Y = 8.4 -> hebt Hebelspitze bei Y = 15.5 auf Z ~ -34.5 an (direkt unter Klinke!)
    lev_piv_y, lev_piv_z = -14.5, -45.5
    lev_local = [
        (-2.8, -2.2),
        (16.0, -2.0),   # flache Auflage direkt auf der Stahlkugel
        (24.5, -0.5),
        (31.5, 4.8),    # Drucknase, die direkt an der Unterseite der Sperrklinke anliegt!
        (29.8, 7.2),
        (16.0, 1.8),
        (-2.8, 2.2),
    ]
    lev_angle_deg = 12.5 if locked else 0.5
    la = math.radians(lev_angle_deg)
    cl, sl = math.cos(la), math.sin(la)
    lev_world = [
        (lev_piv_y + py * cl - pz * sl, lev_piv_z + py * sl + pz * cl)
        for (py, pz) in lev_local
    ]
    extrude_2d_profile_x("SensorTriggerLever", lev_world, 27.6, 32.0, mats["accent_orange"], bevel_mm=0.28)
    add_cylinder_x("LeverPivotPin", 24.5, 34.2, lev_piv_y, lev_piv_z, 2.1, mats["brass_pin"], segs=24, bevel_mm=0.15)

    # 7. Linke Federkassette (schwarzes Spritzguss-Gehäuse auf der gegenüberliegenden Seite X = -44..-31 mm)
    add_cylinder_x("RetractorSpringCase", -44.0, -31.0, 0.0, 0.0, 32.5, mats["abs_housing"], segs=48, bevel_mm=1.2)
    # 4 Spritzguss-Verstärkungsrippen auf der linken Kappe
    for k in range(4):
        ak = math.radians(k * 45.0)
        bm_r = bmesh.new()
        bmesh.ops.create_cube(
            bm_r, size=1.0,
            matrix=Matrix.Translation(mm((-44.5, 0.0, 0.0)))
            @ Matrix.Rotation(ak, 4, "X")
            @ Matrix.Diagonal((mm(2.2), mm(56.0), mm(2.5), 1.0)),
        )
        finalize_obj(f"SpringCaseRib_{k}", bm_r, mats["abs_housing"], bevel_mm=0.35)

    # 8. Aufgeschnittenes rechtes ABS-Schutzgehäuse (Cutaway-Schale hinten/oben, öffnet Blick auf Zahnrad & Sensor!)
    bm_cov = bmesh.new()
    segs_h = 40
    # Nur den hinteren/oberen Bogen (von 80° bis 235°) stehen lassen -> echter technischer Gehäuseschnitt!
    for i in range(segs_h):
        a0 = math.radians(75.0 + 160.0 * i / segs_h)
        a1 = math.radians(75.0 + 160.0 * (i + 1) / segs_h)
        r_in, r_out = 36.5, 39.5
        x_in, x_out = 25.0, 41.0
        pts0 = [
            (x_in, r_in * math.cos(a0), r_in * math.sin(a0)),
            (x_in, r_out * math.cos(a0), r_out * math.sin(a0)),
            (x_out, r_out * math.cos(a0), r_out * math.sin(a0)),
            (x_out, r_in * math.cos(a0), r_in * math.sin(a0)),
        ]
        pts1 = [
            (x_in, r_in * math.cos(a1), r_in * math.sin(a1)),
            (x_in, r_out * math.cos(a1), r_out * math.sin(a1)),
            (x_out, r_out * math.cos(a1), r_out * math.sin(a1)),
            (x_out, r_in * math.cos(a1), r_in * math.sin(a1)),
        ]
        v0 = [bm_cov.verts.new(mm(p)) for p in pts0]
        v1 = [bm_cov.verts.new(mm(p)) for p in pts1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_cov.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
    finalize_obj("RightHousingCutaway", bm_cov, mats["abs_housing"], bevel_mm=0.45)

    # Dezente Schnittkanten-Markierung (sauber abgeschrägter orange-roter Streifen an der offenen Kante)
    bm_edge = bmesh.new()
    for a_deg in (75.0, 235.0):
        ar = math.radians(a_deg)
        r_mid = 38.0
        bmesh.ops.create_cube(
            bm_edge, size=1.0,
            matrix=Matrix.Translation(mm((33.0, r_mid * math.cos(ar), r_mid * math.sin(ar))))
            @ Matrix.Rotation(ar, 4, "X")
            @ Matrix.Diagonal((mm(16.2), mm(3.2), mm(1.2), 1.0)),
        )
    finalize_obj("CutawayEdgeAccent", bm_edge, mats["cut_edge"], bevel_mm=0.15)


# ---------------------------------------------------------------------------
# Render Both 1080×1920 Hero Stills
# ---------------------------------------------------------------------------

def render_hero_1():
    """Hero 1: Alltags-Kontext an B-Säule + sauberer 3/4-Gehäuseschnitt (frei laufend)."""
    sc = reset_scene(samples=96)
    setup_world(strength=0.68, rot_z=0.75)
    mats = make_materials()
    build_elr_retractor(mats, locked=False)

    # Studio-Licht: warmes Key-Light vorne links-oben, kühles Rim-Light hinten rechts, weiches Fill
    add_area_light("KeyLight", (175.0, 140.0, 180.0), (15.0, 0.0, 0.0), energy=14.0, size_mm=140.0, color=(1.0, 0.96, 0.90))
    add_area_light("RimLight", (120.0, -90.0, 140.0), (20.0, 0.0, -10.0), energy=9.5, size_mm=90.0, color=(0.82, 0.91, 1.0))
    add_area_light("FillLight", (95.0, 160.0, -85.0), (20.0, 5.0, -25.0), energy=4.2, size_mm=160.0, color=(0.94, 0.96, 1.0))

    # 46 mm 3/4-Perspektive: zeigt den kompletten Gurtaufroller (ohne Abschneidung!), B-Säule, Gurtband & Sensor
    set_camera(
        loc_mm=(232.0, 152.0, 24.0),
        target_mm=(10.0, -2.0, -4.0),
        lens_mm=46.0,
        fstop=5.6,
        focus_mm=(28.0, 4.0, -14.0),
    )
    out_path = OUT_DIR / "01_gurtaufroller_cutaway_1080x1920.jpg"
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print("RENDERED HERO 1:", out_path)


def render_hero_2():
    """Hero 2: 85 mm Makro-Aha-Moment – Stahlkugel rollt Rampe hoch -> Hebel -> Klinke sperrt Zahnkranz."""
    sc = reset_scene(samples=112)
    setup_world(strength=0.62, rot_z=1.15)
    mats = make_materials()
    build_elr_retractor(mats, locked=True)

    # Präzises Makro-Licht: betont die gefasten Stahlzähne, Chromkugel-Reflexion & den orangenen Hebel
    add_area_light("MacroKey", (135.0, 95.0, 85.0), (28.0, 8.0, -28.0), energy=10.5, size_mm=85.0, color=(1.0, 0.97, 0.92))
    add_area_light("MacroRim", (110.0, -55.0, 45.0), (28.0, 8.0, -24.0), energy=8.0, size_mm=70.0, color=(0.80, 0.90, 1.0))
    add_area_light("MacroBounce", (105.0, 75.0, -95.0), (29.0, 6.0, -34.0), energy=3.8, size_mm=100.0, color=(1.0, 0.92, 0.85))

    # 72 mm Makro, f/3.8 – zeigt die gesamte Wirkkette klar: V-Rampe + Kugel -> oranger Hebel -> Klinke -> Zahnkranz + Feder!
    set_camera(
        loc_mm=(192.0, 46.0, -28.0),
        target_mm=(29.0, 8.0, -34.0),
        lens_mm=72.0,
        fstop=3.8,
        focus_mm=(30.0, 8.0, -35.0),
    )
    out_path = OUT_DIR / "02_sperrmechanik_makro_1080x1920.jpg"
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print("RENDERED HERO 2:", out_path)


if __name__ == "__main__":
    render_hero_1()
    render_hero_2()
