"""
render_stahlschiff_3d.py – Wisonaut Finale 3D-Produktion:
„Warum schwimmt ein riesiges Stahlschiff, während ein Stück Stahl untergeht?“

5 individuell gestaltete, räumliche 3D-Welten in Blender 5.2 EEVEE Next (Metal GPU, Raytracing, AgX):
  1. UNTERWASSERWELT  (S01a: 0.00–3.30 s)  – God-Rays, 3D-Wellen von unten, Luftblasen, gebürsteter Stahlwürfel
  2. HAFENWELT        (S01b: 3.30–8.85 s & S08: 62.10–69.50 s) – Golden Hour, detailliertes Containerschiff, Portalkräne, Kaimauer, 3D-Ozean
  3. EXPERIMENTIERWELT(S02–S04: 8.85–42.50 s) – Eichenholz-Laborwerkbank, 3D-Waage, Glas-Aquarien, Stahl-zu-Schale-Morph, Überlauf-Messbecher, Dual-Tank
  4. TECHNISCHE INNENWELT (S05–S06: 42.50–56.10 s) – 3D-Schiffsquerschnitt mit Spanten & Luftkammern, animierte Kran-Beladung & Plimsoll-Marke
  5. DRAMATISCHE WELT (S07: 56.10–62.10 s) – Kontrastreiches Leck, ansteigendes Wasser im Rumpf, aufsteigende Blasen, kippender Rumpf

Modi:
  --preview-worlds   Rendert 7 repräsentative 1080×1920-Stills aller Welten zur visuellen Vorabprüfung (~12 s)
  --full             Rendert alle 2085 Frames (1080×1920, 30 fps) resumierbar nach /Volumes/T7/Technik-Ausgaben/stahlschiff-pilot/frames_3d/
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_BASE = Path("/Volumes/T7/Technik-Ausgaben/stahlschiff-pilot")
FRAMES_DIR = OUT_BASE / "frames_3d"
PREVIEW_DIR = OUT_BASE / "world_previews"
OUT_BASE.mkdir(parents=True, exist_ok=True)
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

HDRI_PHOTO = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")

FPS = 30
TOTAL_DURATION_S = 69.5
TOTAL_FRAMES = int(round(TOTAL_DURATION_S * FPS))  # 2085

# Exakte synchronisierte Beat-Grenzen (identisch zu captions.json & Remotion!)
T_S01B = 3.30
T_S02A = 8.85
T_S02B = 13.15
T_S03  = 19.10
T_S04A = 28.00
T_S04B = 36.85
T_S05  = 42.50
T_S06  = 49.30
T_S07  = 56.10
T_S08  = 62.10


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def prog(t: float, t0: float, t1: float) -> float:
    return clamp01((t - t0) / max(1e-5, t1 - t0))


def smoothstep(u: float) -> float:
    u = clamp01(u)
    return u * u * (3.0 - 2.0 * u)


def ease_out(u: float) -> float:
    u = clamp01(u)
    return 1.0 - (1.0 - u) ** 3


def ease_in(u: float) -> float:
    u = clamp01(u)
    return u * u


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp3(a, b, u: float):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


# ---------------------------------------------------------------------------
# EEVEE Next (Blender 5.2 Metal GPU) Engine & Material Builders
# ---------------------------------------------------------------------------

def setup_eevee_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    # Blender 5.2 uses BLENDER_EEVEE (EEVEE Next on Metal GPU)
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            continue

    sc.eevee.taa_render_samples = 16
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.use_shadows = True
    except Exception:
        pass

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    return sc


def set_world_sky(mode: str):
    """Individuelle Licht- und Himmelswelt pro Szene."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new(f"World_{mode}")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")

    if mode == "golden_harbor":
        # Warmer Golden-Hour-Himmel (Gradient von tiefem Blau oben zu warmem Gold am Horizont)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.04, 0.11, 0.19, 1.0)
        e1 = ramp.color_ramp.elements.new(0.47)
        e1.color = (0.95, 0.52, 0.22, 1.0)
        e2 = ramp.color_ramp.elements.new(0.56)
        e2.color = (0.98, 0.78, 0.48, 1.0)
        ramp.color_ramp.elements[-1].position = 0.85
        ramp.color_ramp.elements[-1].color = (0.11, 0.24, 0.42, 1.0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (0.0, 0.0, 0.5)
        mp.inputs["Scale"].default_value = (1.0, 1.0, 0.5)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.15
    elif mode == "underwater":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.008, 0.032, 0.055, 1.0)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (0.02, 0.14, 0.22, 1.0)
        ramp.color_ramp.elements[-1].position = 0.92
        ramp.color_ramp.elements[-1].color = (0.18, 0.55, 0.68, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.95
    elif mode == "lab":
        hdri = HDRI_PHOTO if HDRI_PHOTO.exists() else HDRI_STUDIO
        if hdri.exists():
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = bpy.data.images.load(str(hdri))
            nt.links.new(env.outputs["Color"], bg.inputs["Color"])
            bg.inputs["Strength"].default_value = 0.72
        else:
            bg.inputs["Color"].default_value = (0.82, 0.80, 0.76, 1.0)
            bg.inputs["Strength"].default_value = 0.8
    elif mode == "marine_dark":
        bg.inputs["Color"].default_value = (0.018, 0.042, 0.072, 1.0)
        bg.inputs["Strength"].default_value = 0.65
    else:  # storm_leak
        bg.inputs["Color"].default_value = (0.008, 0.016, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def make_pbr_mat(
    name: str,
    color,
    metallic: float = 0.0,
    roughness: float = 0.35,
    noise_scale: float = 35.0,
    bump_strength: float = 0.05,
    alpha: float = 1.0,
    ior: float = 1.45,
    emission=None,
    emission_strength: float = 0.0,
    wave_bump: bool = False,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if wave_bump:
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.inputs["Scale"].default_value = noise_scale
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif bump_strength > 0.001:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.2
        ramp.color_ramp.elements[0].color = (max(0.03, roughness - 0.08),) * 3 + (1.0,)
        ramp.color_ramp.elements[1].position = 0.8
        ramp.color_ramp.elements[1].color = (min(0.95, roughness + 0.08),) * 3 + (1.0,)
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_water_mat(name: str, color=(0.03, 0.16, 0.24), alpha: float = 0.88, scale: float = 6.5, bump_s: float = 0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "WaterFlowMap"
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = scale
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.55
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_s
    bump.inputs["Distance"].default_value = 0.08

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, mp


def make_wood_mat(name: str = "WarmOakWorkbench"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.44

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.35, 2.2, 0.5)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 1.2
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 4.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.30, 0.19, 0.11, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.48, 0.33, 0.20, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.005

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_light(name: str, ltype: str, loc, target=None, energy: float = 50.0, size: float = 2.0, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(2.2)
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if target is not None:
        d = Vector(target) - Vector(loc)
        obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def set_camera(loc, target, lens: float = 42.0, fstop: float = 4.0, focus=None):
    sc = bpy.context.scene
    if sc.camera is None:
        cd = bpy.data.cameras.new("MainCam")
        cd.sensor_width = 36.0
        cd.clip_start = 0.02
        cd.clip_end = 400.0
        co = bpy.data.objects.new("MainCam", cd)
        bpy.context.collection.objects.link(co)
        sc.camera = co
    co = sc.camera
    cd = co.data
    co.location = loc
    tgt = Vector(target)
    co.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    cd.dof.use_dof = True
    fp = Vector(focus) if focus is not None else tgt
    cd.dof.focus_distance = (fp - Vector(loc)).length
    cd.dof.aperture_fstop = fstop
    return co


def finalize_bm(name: str, bm: bmesh.types.BMesh, mat, bevel: float = 0.0, smooth: bool = True, loc=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        mod.use_clamp_overlap = True
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def add_box(name: str, loc, dims, mat, bevel: float = 0.02, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    obj = finalize_bm(name, bm, mat, bevel=bevel, loc=loc)
    obj.rotation_euler = rot
    if parent is not None:
        obj.parent = parent
    return obj


def add_cyl(name: str, loc, r: float, h: float, mat, segs: int = 32, bevel: float = 0.01, rot=(0, 0, 0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    obj = finalize_bm(name, bm, mat, bevel=bevel, loc=loc)
    obj.rotation_euler = rot
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Detailliertes 3D-Containerschiff (wiederverwendbar für Hafen, Querschnitt, Kran, Leck)
# ---------------------------------------------------------------------------

def build_container_ship(mats, cutaway: bool = False, name_prefix: str = "Ship"):
    """Baut ein detailliertes 3D-Containerschiff (Länge ~18 m im Szenenmaßstab, Breite ~3.4 m)."""
    root = bpy.data.objects.new(f"{name_prefix}_Root", None)
    bpy.context.collection.objects.link(root)

    # 1. Geschwungener Rumpf (bei cutaway=True als echter offener 3D-Längsschnitt!)
    if not cutaway:
        def make_hull_section(z0, z1, mat, suffix):
            bm = bmesh.new()
            xs = [-9.2, -7.8, -5.8, -2.5, 2.5, 5.8, 7.6, 8.6]
            half_w = [0.22, 1.05, 1.58, 1.72, 1.72, 1.62, 1.25, 0.55]
            rings = []
            for x, w in zip(xs, half_w):
                f0 = 0.84 if z0 < -0.5 else 1.0
                rings.append([
                    bm.verts.new((x, -w * f0, z0)),
                    bm.verts.new((x, w * f0, z0)),
                    bm.verts.new((x, w, z1)),
                    bm.verts.new((x, -w, z1)),
                ])
            for i in range(len(rings) - 1):
                r0, r1 = rings[i], rings[i + 1]
                for k in range(4):
                    kn = (k + 1) % 4
                    bm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
            bm.faces.new(rings[0])
            bm.faces.new(list(reversed(rings[-1])))
            obj = finalize_bm(f"{name_prefix}_{suffix}", bm, mat, bevel=0.04)
            obj.parent = root
            return obj

        make_hull_section(-1.55, -0.10, mats["hull_red"], "HullLower")
        make_hull_section(-0.10, 0.04, mats["white_trim"], "WaterlineStripe")
        make_hull_section(0.04, 1.35, mats["hull_navy"], "HullUpper")
    else:
        # Echter offener 3D-Längsschnitt: Rückwand + Boden + Bug- & Heck-Schott, vorne komplett offen!
        add_box(f"{name_prefix}_CutBackLower", (0.0, 1.58, -0.82), (16.6, 0.24, 1.48), mats["hull_red"], bevel=0.03, parent=root)
        add_box(f"{name_prefix}_CutBackUpper", (0.0, 1.58, 0.68), (16.6, 0.24, 1.42), mats["hull_navy"], bevel=0.03, parent=root)
        add_box(f"{name_prefix}_CutBottom", (0.0, 0.68, -1.52), (16.4, 2.05, 0.22), mats["hull_red"], bevel=0.03, parent=root)
        add_box(f"{name_prefix}_CutBowCap", (-8.1, 0.68, -0.05), (0.8, 2.05, 2.95), mats["hull_navy"], bevel=0.05, parent=root)
        add_box(f"{name_prefix}_CutSternCap", (8.1, 0.68, -0.05), (0.8, 2.05, 2.95), mats["hull_navy"], bevel=0.05, parent=root)
        # Helle Schnittkanten-Rahmung vorne (sofort als präziser technischer Querschnitt lesbar!)
        add_box(f"{name_prefix}_CutEdgeBot", (0.0, -0.34, -1.52), (16.4, 0.14, 0.24), mats["steel_brushed"], bevel=0.02, parent=root)
        add_box(f"{name_prefix}_CutEdgeTop", (0.0, -0.34, 1.38), (16.4, 0.14, 0.16), mats["steel_brushed"], bevel=0.02, parent=root)
        # 9 strukturelle Stahlspanten (Ribs) + Doppelboden-Träger im Inneren
        for sx in (-6.4, -4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8, 6.4):
            add_box(f"{name_prefix}_Rib_{sx}", (sx, 0.72, -0.08), (0.16, 1.85, 2.75), mats["steel_brushed"], bevel=0.02, parent=root)
        # Warm leuchtende Luftkammer im Inneren
        air_glow = add_box(f"{name_prefix}_AirChamberGlow", (0.0, 0.72, 0.02), (14.4, 1.45, 2.35), mats["air_chamber"], bevel=0.03, parent=root)

    # Bugwulst vorne (-X)
    bm_bulb = bmesh.new()
    bmesh.ops.create_uvsphere(bm_bulb, u_segments=24, v_segments=16, radius=0.45, matrix=Matrix.Diagonal((1.8, 0.75, 0.85, 1.0)))
    bulb = finalize_bm(f"{name_prefix}_BulbousBow", bm_bulb, mats["hull_red"], loc=(-9.2, 0.0, -0.95))
    bulb.parent = root

    # Deckplatte
    add_box(f"{name_prefix}_MainDeck", (0.0, 0.55 if cutaway else 0.0, 1.38), (15.8, 2.1 if cutaway else 3.35, 0.14), mats["deck_gray"], bevel=0.02, parent=root)

    if not cutaway:
        air_glow = None

    # Plimsoll-Marke außen am Rumpf (Mitte)
    plim = add_cyl(f"{name_prefix}_PlimsollRing", (0.0, -1.73, -0.02), 0.22, 0.04, mats["white_trim"], segs=28, rot=(math.pi / 2, 0, 0), parent=root)
    add_box(f"{name_prefix}_PlimsollLine", (0.0, -1.75, -0.02), (0.72, 0.04, 0.06), mats["white_trim"], bevel=0.005, parent=root)

    # Deckshaus / Brücke hinten (+X = 5.4)
    add_box(f"{name_prefix}_BridgeTower", (5.4, 0.25 if cutaway else 0.0, 2.85), (2.1, 2.4 if cutaway else 3.1, 2.9), mats["bridge_white"], bevel=0.04, parent=root)
    add_box(f"{name_prefix}_BridgeWings", (5.2, 0.0, 4.15), (1.1, 3.9, 0.45), mats["bridge_white"], bevel=0.03, parent=root)
    add_box(f"{name_prefix}_BridgeGlass", (4.62, 0.0, 4.18), (0.12, 3.4, 0.24), mats["window_dark"], bevel=0.01, parent=root)
    # Schornstein (rot/schwarz) + Radarmast
    add_box(f"{name_prefix}_Funnel", (6.55, 0.15, 4.35), (0.95, 1.05, 1.65), mats["hull_red"], bevel=0.05, parent=root)
    add_box(f"{name_prefix}_FunnelTop", (6.55, 0.15, 5.22), (0.98, 1.08, 0.28), mats["steel_dark"], bevel=0.03, parent=root)
    add_cyl(f"{name_prefix}_RadarMast", (5.1, 0.0, 5.15), 0.06, 1.5, mats["white_trim"], segs=16, parent=root)
    add_box(f"{name_prefix}_RadarBar", (5.1, 0.0, 5.75), (0.12, 0.95, 0.08), mats["white_trim"], bevel=0.01, parent=root)

    # 3D-Container mit Wellblech-Bump (4 Reihen × 4 Stapel × 2–3 Lagen)
    c_mats = [mats["cont_orange"], mats["cont_blue"], mats["cont_teal"], mats["cont_red"], mats["cont_yellow"]]
    containers = []
    rng = random.Random(42)
    for col in range(5):
        cx = -5.6 + col * 2.28
        for row_y in ((-0.75, 0.75) if not cutaway else (0.55,)):
            max_h = 3 if col in (1, 2, 3) else 2
            for layer in range(max_h):
                cz = 1.78 + layer * 0.72
                cm = c_mats[(col * 3 + layer + (1 if row_y > 0 else 0)) % len(c_mats)]
                cobj = add_box(
                    f"{name_prefix}_C_{col}_{row_y}_{layer}",
                    (cx, row_y, cz),
                    (2.12, 1.18, 0.66),
                    cm,
                    bevel=0.025,
                    parent=root,
                )
                containers.append(cobj)

    return root, containers, air_glow


def build_shared_materials():
    water_ocean, water_ocean_map = make_water_mat("OceanWater", color=(0.02, 0.15, 0.26), alpha=0.92, scale=4.5, bump_s=0.22)
    water_tank, water_tank_map = make_water_mat("TankWater", color=(0.04, 0.34, 0.62), alpha=0.42, scale=8.0, bump_s=0.07)
    return {
        "steel_brushed": make_pbr_mat("BrushedSteel", (0.58, 0.61, 0.65), metallic=0.95, roughness=0.24, noise_scale=65.0, bump_strength=0.04),
        "steel_dark": make_pbr_mat("DarkSteel", (0.16, 0.18, 0.21), metallic=0.88, roughness=0.34, noise_scale=55.0, bump_strength=0.04),
        "steel_frame": make_pbr_mat("SteelRibs", (0.38, 0.42, 0.46), metallic=0.85, roughness=0.30, noise_scale=50.0, bump_strength=0.03),
        "brass": make_pbr_mat("BrassScale", (0.82, 0.62, 0.24), metallic=0.96, roughness=0.20, noise_scale=80.0, bump_strength=0.02),
        "hull_navy": make_pbr_mat("HullNavy", (0.045, 0.085, 0.13), metallic=0.25, roughness=0.42, noise_scale=28.0, bump_strength=0.04),
        "hull_red": make_pbr_mat("HullOxideRed", (0.48, 0.08, 0.06), metallic=0.15, roughness=0.48, noise_scale=30.0, bump_strength=0.05),
        "bridge_white": make_pbr_mat("BridgeWhite", (0.88, 0.89, 0.90), metallic=0.05, roughness=0.38, noise_scale=40.0, bump_strength=0.02),
        "white_trim": make_pbr_mat("WhiteTrim", (0.94, 0.95, 0.96), metallic=0.05, roughness=0.30, bump_strength=0.0),
        "deck_gray": make_pbr_mat("DeckGray", (0.20, 0.23, 0.26), metallic=0.2, roughness=0.58, noise_scale=35.0, bump_strength=0.05),
        "window_dark": make_pbr_mat("WindowDark", (0.02, 0.05, 0.09), metallic=0.1, roughness=0.06, bump_strength=0.0),
        "cont_orange": make_pbr_mat("ContOrange", (0.78, 0.22, 0.03), metallic=0.15, roughness=0.45, noise_scale=28.0, bump_strength=0.16, wave_bump=True),
        "cont_blue": make_pbr_mat("ContBlue", (0.06, 0.24, 0.56), metallic=0.15, roughness=0.45, noise_scale=28.0, bump_strength=0.16, wave_bump=True),
        "cont_teal": make_pbr_mat("ContTeal", (0.06, 0.40, 0.36), metallic=0.15, roughness=0.45, noise_scale=28.0, bump_strength=0.16, wave_bump=True),
        "cont_red": make_pbr_mat("ContRed", (0.58, 0.09, 0.09), metallic=0.15, roughness=0.45, noise_scale=28.0, bump_strength=0.16, wave_bump=True),
        "cont_yellow": make_pbr_mat("ContYellow", (0.78, 0.56, 0.12), metallic=0.15, roughness=0.45, noise_scale=28.0, bump_strength=0.16, wave_bump=True),
        "crane_yellow": make_pbr_mat("CraneYellow", (0.85, 0.58, 0.08), metallic=0.35, roughness=0.36, noise_scale=35.0, bump_strength=0.03),
        "concrete": make_pbr_mat("QuayConcrete", (0.42, 0.41, 0.39), metallic=0.0, roughness=0.78, noise_scale=22.0, bump_strength=0.10),
        "glass": make_pbr_mat("LabGlass", (0.86, 0.94, 0.98), metallic=0.0, roughness=0.04, alpha=0.22, ior=1.52, bump_strength=0.0),
        "bubble": make_pbr_mat("AirBubble", (0.82, 0.95, 1.0), metallic=0.0, roughness=0.03, alpha=0.48, ior=1.05, emission=(0.55, 0.85, 1.0), emission_strength=0.45, bump_strength=0.0),
        "godray": make_pbr_mat("GodRay", (0.45, 0.85, 0.95), metallic=0.0, roughness=1.0, alpha=0.032, emission=(0.45, 0.85, 0.95), emission_strength=0.9, bump_strength=0.0),
        "air_chamber": make_pbr_mat("AirChamber", (0.98, 0.62, 0.22), metallic=0.0, roughness=0.3, alpha=0.34, emission=(0.98, 0.56, 0.14), emission_strength=2.6, bump_strength=0.0),
        "leak_red": make_pbr_mat("LeakWarning", (0.95, 0.14, 0.12), metallic=0.0, roughness=0.2, emission=(0.95, 0.14, 0.12), emission_strength=3.5, bump_strength=0.0),
        "wood": make_wood_mat(),
        "lab_wall": make_pbr_mat("LabWallWarm", (0.76, 0.74, 0.70), metallic=0.0, roughness=0.68, noise_scale=18.0, bump_strength=0.03),
        "water_ocean": water_ocean,
        "water_ocean_map": water_ocean_map,
        "water_tank": water_tank,
        "water_tank_map": water_tank_map,
    }


# ---------------------------------------------------------------------------
# WORLD 1: UNTERWASSERWELT (S01a: 0.00 - 3.30 s)
# ---------------------------------------------------------------------------

def build_world_underwater(mats):
    set_world_sky("underwater")
    make_light("SunUnderwater", "SUN", (2.0, -4.0, 12.0), (0, 0, 0), energy=6.5, color=(0.78, 0.96, 1.0))
    make_light("KeyUnderwater", "AREA", (2.5, -5.5, 3.0), (0, 0, -1.0), energy=180.0, size=5.0, color=(0.82, 0.95, 1.0))
    make_light("FillUnderwater", "AREA", (-3.5, -5.0, -3.0), (0, 0, -2.5), energy=90.0, size=6.0, color=(0.18, 0.62, 0.78))

    # Animierte Wasseroberfläche oben (Z = +3.2)
    bm_surf = bmesh.new()
    bmesh.ops.create_grid(bm_surf, x_segments=24, y_segments=24, size=12.0)
    for v in bm_surf.verts:
        v.co.z = 3.2 + 0.12 * math.sin(v.co.x * 1.2) * math.cos(v.co.y * 1.1)
    surf = finalize_bm("WaterSurfaceTop", bm_surf, mats["water_tank"])

    # Volumetrische Lichtstrahlen (God-Rays von oben schräg ins Tiefe)
    for i, (rx, ry, ang) in enumerate([(-2.2, 1.8, -0.22), (-0.4, 2.6, -0.16), (1.6, 2.2, -0.24), (3.1, 3.0, -0.18)]):
        bm_r = bmesh.new()
        bmesh.ops.create_cone(bm_r, cap_ends=False, segments=16, radius1=1.35, radius2=0.35, depth=12.0)
        ray = finalize_bm(f"GodRay_{i}", bm_r, mats["godray"], loc=(rx, ry, -1.8))
        ray.rotation_euler = (0.0, ang, 0.0)

    # Massiver gebürsteter Stahlwürfel
    cube = add_box("SteelCubeHook", (0.0, 0.0, 2.8), (1.35, 1.35, 1.35), mats["steel_brushed"], bevel=0.07)

    # 22 3D-Luftblasen (folgen dem Stahlwürfel dynamisch)
    bubbles = []
    rng = random.Random(108)
    for i in range(22):
        bm_b = bmesh.new()
        r = rng.uniform(0.05, 0.16)
        bmesh.ops.create_uvsphere(bm_b, u_segments=16, v_segments=12, radius=r)
        b = finalize_bm(f"Bubble_{i}", bm_b, mats["bubble"])
        bubbles.append((b, rng.uniform(-0.95, 0.95), rng.uniform(-0.85, 0.85), rng.uniform(0.3, 4.2)))

    return {"cube": cube, "bubbles": bubbles, "surf": surf}


def update_world_underwater(rig, mats, t: float):
    u = prog(t, 0.15, T_S01B)
    z = lerp(3.4, -4.6, ease_in(u))
    rig["cube"].location = (0.0, 0.0, z)
    rig["cube"].rotation_euler = (u * 0.85, u * 1.15, u * 0.45)
    mats["water_tank_map"].inputs["Location"].default_value = (t * 0.35, t * 0.18, 0.0)
    for b, bx, by, boff in rig["bubbles"]:
        bz = z + 0.85 + boff * (0.4 + u * 1.3)
        b.location = (bx + 0.12 * math.sin(t * 4.0 + boff * 3.0), by, min(3.1, bz))
        b.hide_render = (z > 2.95)
    cam_z = lerp(1.1, -3.2, ease_in(u))
    set_camera((0.4, -7.2, cam_z + 0.4), (0.0, 0.0, z), lens=44.0, fstop=3.2, focus=(0.0, 0.0, z))


# ---------------------------------------------------------------------------
# WORLD 2: HAFENWELT (S01b: 3.30-8.85 s & S08 Finale: 62.10-69.50 s)
# ---------------------------------------------------------------------------

def build_world_harbor(mats):
    set_world_sky("golden_harbor")
    make_light("GoldenSun", "SUN", (22.0, 18.0, 9.5), (0, 0, 0), energy=5.2, color=(1.0, 0.84, 0.62))
    make_light("SkyFill", "AREA", (-14.0, -18.0, 14.0), (0, 0, 1.0), energy=220.0, size=14.0, color=(0.74, 0.86, 1.0))

    # Großer 3D-Ozean mit sanften Wellen
    bm_sea = bmesh.new()
    bmesh.ops.create_grid(bm_sea, x_segments=48, y_segments=48, size=90.0)
    for v in bm_sea.verts:
        v.co.z = 0.08 * math.sin(v.co.x * 0.55) + 0.06 * math.cos(v.co.y * 0.65)
    finalize_bm("HarborOcean", bm_sea, mats["water_ocean"], loc=(0, 10.0, 0.0))

    # Detailliertes 3D-Containerschiff
    ship_root, _, air_glow = build_container_ship(mats, cutaway=False, name_prefix="HarborShip")

    # Optionaler dezenter Luftkammer-Glow-Kern für den Finale-Payoff (S08)
    payoff_glow = add_box("PayoffAirGlow", (-0.4, -1.78, 0.25), (10.5, 0.08, 1.45), mats["air_chamber"], bevel=0.02, parent=ship_root)
    payoff_glow.hide_render = True

    # Räumliche Hafenkulisse im Hintergrund (Kaimauer, Lagerhallen, 3 Portalkräne!)
    add_box("QuayWall", (0.0, 18.0, 0.6), (85.0, 16.0, 2.8), mats["concrete"], bevel=0.08)
    for wx in (-22.0, 16.0):
        add_box(f"Warehouse_{wx}", (wx, 23.0, 3.8), (14.0, 6.0, 4.2), mats["deck_gray"], bevel=0.05)
    for kx in (-12.5, -1.5, 9.5):
        add_box(f"CraneLegL_{kx}", (kx - 1.2, 13.5, 5.5), (0.55, 0.55, 9.0), mats["crane_yellow"], bevel=0.02)
        add_box(f"CraneLegR_{kx}", (kx + 1.2, 13.5, 5.5), (0.55, 0.55, 9.0), mats["crane_yellow"], bevel=0.02)
        add_box(f"CraneBoom_{kx}", (kx, 9.8, 9.4), (0.8, 11.5, 0.65), mats["crane_yellow"], bevel=0.02)
        add_box(f"CraneTower_{kx}", (kx, 14.5, 11.2), (2.8, 0.6, 2.8), mats["crane_yellow"], bevel=0.02)

    return {"ship": ship_root, "payoff_glow": payoff_glow}


def update_world_harbor(rig, mats, t: float, is_finale: bool = False):
    mats["water_ocean_map"].inputs["Location"].default_value = (t * 0.22, t * 0.08, 0.0)
    if not is_finale:
        u = smoothstep(prog(t, T_S01B, T_S02A))
        rig["ship"].location = (lerp(-2.6, 1.2, u), 0.0, 0.05 * math.sin(t * 1.8))
        rig["ship"].rotation_euler = (0.015 * math.sin(t * 1.5), 0.008 * math.cos(t * 1.3), 0.0)
        rig["payoff_glow"].hide_render = True
        cam_loc = lerp3((-18.5, -24.5, 4.2), (-10.5, -31.5, 6.4), u)
        tgt = lerp3((-1.5, 0.0, 1.8), (0.5, 0.0, 1.9), u)
        set_camera(cam_loc, tgt, lens=34.0, fstop=5.6, focus=(0.0, 0.0, 1.5))
    else:
        u = smoothstep(prog(t, T_S08, TOTAL_DURATION_S))
        rig["ship"].location = (lerp(-1.2, 2.4, u), 0.0, 0.05 * math.sin(t * 1.6))
        rig["ship"].rotation_euler = (0.012 * math.sin(t * 1.4), 0.006 * math.cos(t * 1.1), 0.0)
        # Kurzes warmes Aufleuchten der inneren Luftkammer bei t=65.2..68.4s
        rig["payoff_glow"].hide_render = not (65.0 <= t <= 68.4)
        cam_loc = lerp3((-11.5, -28.0, 5.2), (-16.5, -35.0, 8.2), u)
        tgt = lerp3((0.0, 0.0, 1.6), (1.0, 0.0, 1.5), u)
        set_camera(cam_loc, tgt, lens=34.0, fstop=5.6, focus=(0.0, 0.0, 1.5))


# ---------------------------------------------------------------------------
# WORLD 3: EXPERIMENTIERWELT (S02: Waage & Schmelzen, S03: Form-Morph, S04: Überlauf & Dual-Tank)
# ---------------------------------------------------------------------------

def build_glass_tank(name: str, loc, w: float, d: float, h: float, mats):
    """Räumliches 3D-Glasaquarium mit Metall-Eckrahmen und animierbarem Wasser-Block."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    th = 0.045
    # Glaswände (vorne, hinten, links, rechts, Boden)
    add_box(f"{name}_GlassFront", (0, -d / 2, h / 2), (w, th, h), mats["glass"], bevel=0.005, parent=root)
    add_box(f"{name}_GlassBack", (0, d / 2, h / 2), (w, th, h), mats["glass"], bevel=0.005, parent=root)
    add_box(f"{name}_GlassL", (-w / 2, 0, h / 2), (th, d, h), mats["glass"], bevel=0.005, parent=root)
    add_box(f"{name}_GlassR", (w / 2, 0, h / 2), (th, d, h), mats["glass"], bevel=0.005, parent=root)
    add_box(f"{name}_Base", (0, 0, 0.03), (w + 0.08, d + 0.08, 0.06), mats["steel_dark"], bevel=0.01, parent=root)
    # 4 dunkle Aluminium-Eckpfosten (geben sofort räumliche Kontur!)
    for sx in (-w / 2, w / 2):
        for sy in (-d / 2, d / 2):
            add_box(f"{name}_Post_{sx}_{sy}", (sx, sy, h / 2), (0.06, 0.06, h + 0.02), mats["steel_dark"], bevel=0.008, parent=root)
    # Wasser-Volumen (Z-Skalierung steuert den Wasserstand!)
    water = add_box(f"{name}_Water", (0, 0, 0.5), (w - 0.10, d - 0.10, 1.0), mats["water_tank"], bevel=0.01, parent=root)
    return root, water


def build_world_lab(mats):
    set_world_sky("lab")
    make_light("LabKey", "AREA", (-4.5, -5.5, 7.5), (0, 0, 1.2), energy=260.0, size=5.0, color=(1.0, 0.96, 0.90))
    make_light("LabRim", "AREA", (5.5, 4.5, 6.0), (0, 0, 1.2), energy=180.0, size=4.0, color=(0.82, 0.92, 1.0))

    # Warme Eichenholz-Werkbank + architektonische Wand mit Tiefe (KEIN steriles Weiß!)
    add_box("WorkbenchTop", (0.0, 0.0, -0.25), (18.0, 9.0, 0.5), mats["wood"], bevel=0.04)
    add_box("LabBackWall", (0.0, 4.8, 4.5), (20.0, 0.4, 11.0), mats["lab_wall"], bevel=0.0)

    # --- A. 3D-Balkenwaage (S02a) ---
    scale_root = bpy.data.objects.new("LabScaleRoot", None)
    bpy.context.collection.objects.link(scale_root)
    add_cyl("ScaleBase", (0, 0, 0.12), 0.72, 0.24, mats["steel_dark"], segs=36, bevel=0.02, parent=scale_root)
    add_cyl("ScalePillar", (0, 0, 1.15), 0.14, 1.95, mats["brass"], segs=28, bevel=0.01, parent=scale_root)
    beam_piv = bpy.data.objects.new("ScaleBeamPivot", None)
    bpy.context.collection.objects.link(beam_piv)
    beam_piv.location = (0, 0, 2.08)
    beam_piv.parent = scale_root
    add_box("ScaleBeam", (0, 0, 0), (3.8, 0.18, 0.16), mats["brass"], bevel=0.02, parent=beam_piv)
    add_box("ScalePanL", (-1.55, 0, 0.12), (1.15, 1.15, 0.06), mats["steel_frame"], bevel=0.01, parent=beam_piv)
    add_box("ScalePanR", (1.55, 0, 0.12), (1.15, 1.15, 0.06), mats["steel_frame"], bevel=0.01, parent=beam_piv)
    add_box("ScaleSteelCube", (-1.55, 0, 0.62), (0.88, 0.88, 0.88), mats["steel_brushed"], bevel=0.04, parent=beam_piv)
    add_box("ScaleWaterCube", (1.55, 0, 0.62), (0.88, 0.88, 0.88), mats["water_tank"], bevel=0.03, parent=beam_piv)
    add_box("ScaleWaterFrame", (1.55, 0, 0.62), (0.91, 0.91, 0.91), mats["glass"], bevel=0.02, parent=beam_piv)

    # --- B. Haupt-Überlauftank + Messbecher (S02b, S03, S04a) ---
    main_tank, main_water = build_glass_tank("MainTank", (-0.55, 0.0, 0.0), 3.1, 2.2, 3.0, mats)
    # Überlaufrohr aus Messing + Messbecher rechts
    add_cyl("OverflowPipeH", (1.30, 0.0, 1.85), 0.09, 0.65, mats["brass"], segs=20, rot=(0, math.pi / 2, 0), parent=main_tank)
    add_cyl("OverflowPipeV", (1.60, 0.0, 1.65), 0.09, 0.45, mats["brass"], segs=20, parent=main_tank)
    overflow_stream = add_cyl("OverflowStream", (1.60, 0.0, 0.95), 0.055, 1.2, mats["water_tank"], segs=16, parent=main_tank)
    beaker_root, beaker_water = build_glass_tank("CatchBeaker", (1.60, 0.0, 0.0), 1.15, 1.15, 1.45, mats)
    beaker_root.parent = main_tank

    # Massiver Klotz & Hohle Stahlschale im Haupttank (echte 3D-Wände!)
    solid_block = add_box("LabSolidBlock", (-0.55, 0.0, 1.8), (0.95, 0.95, 0.95), mats["steel_brushed"], bevel=0.04)
    # Hohle 3D-Stahlschale (U-Boot-/Bootsform aus Boden + 4 dünnen Wänden -> echte Hohlräume!)
    shell_root = bpy.data.objects.new("HollowSteelShell", None)
    bpy.context.collection.objects.link(shell_root)
    shell_root.location = (-0.55, 0.0, 2.0)
    sw, sd, sh, st = 2.15, 1.45, 0.95, 0.10
    add_box("ShellFloor", (0, 0, -sh / 2 + st / 2), (sw, sd, st), mats["steel_brushed"], bevel=0.02, parent=shell_root)
    add_box("ShellWallL", (-sw / 2 + st / 2, 0, 0), (st, sd, sh), mats["steel_brushed"], bevel=0.02, parent=shell_root)
    add_box("ShellWallR", (sw / 2 - st / 2, 0, 0), (st, sd, sh), mats["steel_brushed"], bevel=0.02, parent=shell_root)
    add_box("ShellWallB", (0, sd / 2 - st / 2, 0), (sw, st, sh), mats["steel_brushed"], bevel=0.02, parent=shell_root)
    add_box("ShellWallF", (0, -sd / 2 + st / 2, -0.15), (sw, st, sh - 0.30), mats["steel_brushed"], bevel=0.02, parent=shell_root)
    shell_air = add_box("ShellAirGlow", (0, 0, 0.02), (sw - 0.25, sd - 0.25, sh - 0.20), mats["air_chamber"], bevel=0.02, parent=shell_root)

    # --- C. Dual-Tank-Vergleich (S04b) ---
    dual_root = bpy.data.objects.new("DualTankRoot", None)
    bpy.context.collection.objects.link(dual_root)
    t_left, w_left = build_glass_tank("TankLeft", (-1.55, 0.0, 0.0), 2.4, 2.0, 2.9, mats)
    t_right, w_right = build_glass_tank("TankRight", (1.55, 0.0, 0.0), 2.4, 2.0, 2.9, mats)
    t_left.parent = dual_root
    t_right.parent = dual_root
    dual_cube = add_box("DualCube", (-1.55, 0.0, 2.0), (0.82, 0.82, 0.82), mats["steel_brushed"], bevel=0.04, parent=dual_root)
    dual_shell = bpy.data.objects.new("DualShell", None)
    bpy.context.collection.objects.link(dual_shell)
    dual_shell.parent = dual_root
    dual_shell.location = (1.55, 0.0, 1.9)
    add_box("DSFloor", (0, 0, -0.35), (1.75, 1.30, 0.09), mats["steel_brushed"], bevel=0.02, parent=dual_shell)
    add_box("DSL", (-0.83, 0, 0), (0.09, 1.30, 0.80), mats["steel_brushed"], bevel=0.02, parent=dual_shell)
    add_box("DSR", (0.83, 0, 0), (0.09, 1.30, 0.80), mats["steel_brushed"], bevel=0.02, parent=dual_shell)
    add_box("DSB", (0, 0.60, 0), (1.75, 0.09, 0.80), mats["steel_brushed"], bevel=0.02, parent=dual_shell)
    add_box("DSAir", (0, 0, 0.02), (1.52, 1.05, 0.62), mats["air_chamber"], bevel=0.02, parent=dual_shell)

    return {
        "scale_root": scale_root,
        "beam_piv": beam_piv,
        "main_tank": main_tank,
        "main_water": main_water,
        "beaker_root": beaker_root,
        "beaker_water": beaker_water,
        "overflow_stream": overflow_stream,
        "solid_block": solid_block,
        "shell_root": shell_root,
        "shell_air": shell_air,
        "dual_root": dual_root,
        "w_left": w_left,
        "w_right": w_right,
        "dual_cube": dual_cube,
        "dual_shell": dual_shell,
    }


def set_hidden_recursive(obj, hide: bool):
    obj.hide_render = hide
    for c in obj.children:
        set_hidden_recursive(c, hide)


def set_water_level(water_obj, level_h: float):
    water_obj.scale = (1.0, 1.0, max(0.02, level_h))
    water_obj.location.z = max(0.02, level_h) * 0.5 + 0.06


def update_world_lab(rig, mats, t: float):
    mats["water_tank_map"].inputs["Location"].default_value = (t * 0.18, t * 0.09, 0.0)
    # Erst alles ausblenden, dann gezielt aktivieren
    set_hidden_recursive(rig["scale_root"], True)
    set_hidden_recursive(rig["main_tank"], True)
    rig["solid_block"].hide_render = True
    set_hidden_recursive(rig["shell_root"], True)
    set_hidden_recursive(rig["dual_root"], True)

    if t < T_S02B:
        # S02a: 3D-Balkenwaage (Stahl 7,85 t vs. Wasser 1,0 t) – komplett im 9:16-Bild!
        set_hidden_recursive(rig["scale_root"], False)
        u = ease_out(prog(t, T_S02A + 0.35, 11.4))
        rig["beam_piv"].rotation_euler = (0.0, math.radians(lerp(0.0, -18.5, u)), 0.0)
        set_camera((0.4, -11.8, 2.75), (0.0, 0.0, 1.75), lens=38.0, fstop=4.5, focus=(0.0, 0.0, 1.8))
    elif t < T_S03:
        # S02b: Massiver Stahlklotz sinkt im 3D-Glasaquarium
        set_hidden_recursive(rig["main_tank"], False)
        set_hidden_recursive(rig["beaker_root"], True)
        rig["overflow_stream"].hide_render = True
        rig["solid_block"].hide_render = False
        u = prog(t, T_S02B, T_S03)
        z = lerp(2.85, 0.56, ease_in(prog(u, 0.22, 0.85)))
        rig["solid_block"].location = (-0.55, 0.0, z)
        rig["solid_block"].rotation_euler = (0.0, u * 0.25, u * 0.35)
        set_water_level(rig["main_water"], 1.85 + 0.10 * smoothstep(prog(u, 0.35, 0.65)))
        set_camera((0.6, -10.4, 2.8), (-0.55, 0.0, 1.45), lens=38.0, fstop=4.5, focus=(-0.55, 0.0, 1.4))
    elif t < T_S04A:
        # S03: Stahlblock -> hohle Stahlschale (gleiche Masse, neue Form -> schwimmt!)
        set_hidden_recursive(rig["main_tank"], False)
        set_hidden_recursive(rig["beaker_root"], True)
        rig["overflow_stream"].hide_render = True
        u_morph = smoothstep(prog(t, T_S03 + 0.4, 23.6))
        u_float = ease_out(prog(t, 23.5, 26.8))
        if u_morph < 0.38:
            rig["solid_block"].hide_render = False
            s = u_morph / 0.38
            rig["solid_block"].scale = (lerp(1.0, 1.9, s), lerp(1.0, 1.3, s), lerp(1.0, 0.55, s))
            rig["solid_block"].location = (-0.55, 0.0, 2.55)
            rig["solid_block"].rotation_euler = (0, 0, 0)
        else:
            set_hidden_recursive(rig["shell_root"], False)
            rig["solid_block"].scale = (1.0, 1.0, 1.0)
            rig["shell_air"].hide_render = u_morph < 0.62
            rig["shell_root"].location = (-0.55, 0.0, lerp(2.55, 1.92 + 0.05 * math.sin(t * 2.8), u_float))
        set_water_level(rig["main_water"], 1.85 + 0.36 * u_float)
        set_camera((0.8, -10.8, 3.05), (-0.55, 0.0, 1.60), lens=38.0, fstop=4.5, focus=(-0.55, 0.0, 1.65))
    elif t < T_S04B:
        # S04a: Überlauftank mit Messbecher – komplett im Bild inkl. Messingrohr & Wasserstrahl!
        set_hidden_recursive(rig["main_tank"], False)
        set_hidden_recursive(rig["shell_root"], False)
        u_dip = smoothstep(prog(t, T_S04A + 0.4, 34.8))
        rig["shell_root"].location = (-0.55, 0.0, lerp(2.65, 1.82, u_dip))
        set_water_level(rig["main_water"], 1.78 + 0.14 * u_dip)
        rig["overflow_stream"].hide_render = u_dip < 0.12
        set_water_level(rig["beaker_water"], 0.05 + 1.08 * u_dip)
        set_camera((0.35, -13.2, 2.95), (0.15, 0.0, 1.45), lens=38.0, fstop=4.8, focus=(0.15, 0.0, 1.45))
    else:
        # S04b: Dual-Tank-Vergleich – beide Aquarien komplett im 9:16-Rahmen!
        set_hidden_recursive(rig["dual_root"], False)
        u = ease_out(prog(t, T_S04B + 0.2, 41.2))
        rig["dual_cube"].location = (-1.55, 0.0, lerp(2.25, 0.50, u))
        rig["dual_shell"].location = (1.55, 0.0, lerp(2.35, 1.88 + 0.04 * math.sin(t * 3.0), u))
        set_water_level(rig["w_left"], 1.72 + 0.08 * u)
        set_water_level(rig["w_right"], 1.72 + 0.44 * u)
        set_camera((0.0, -14.8, 3.15), (0.0, 0.0, 1.45), lens=38.0, fstop=5.2, focus=(0.0, 0.0, 1.45))


# ---------------------------------------------------------------------------
# WORLD 4 & 5: TECHNISCHE INNENWELT (S05, S06) & DRAMATISCHES LECK (S07)
# ---------------------------------------------------------------------------

def build_world_marine_cutaway(mats):
    set_world_sky("marine_dark")
    make_light("MarineKey", "AREA", (-9.0, -16.0, 10.0), (0, 0, 0.5), energy=1800.0, size=12.0, color=(0.95, 0.97, 1.0))
    make_light("MarineFillFront", "AREA", (6.0, -14.0, 2.5), (0, 0, 0.0), energy=1100.0, size=10.0, color=(0.75, 0.88, 1.0))
    make_light("MarineRim", "AREA", (8.0, 12.0, 9.0), (0, 0, 1.0), energy=650.0, size=8.0, color=(0.55, 0.78, 1.0))
    make_light("InteriorWarm", "POINT", (0.0, 0.4, 0.2), energy=220.0, color=(1.0, 0.65, 0.28))

    # Animierte transparente Meeres-Ebene (hinter dem Schnitt Y > +1.65, damit der komplette Querschnitt frei sichtbar ist!)
    bm_w = bmesh.new()
    bmesh.ops.create_grid(bm_w, x_segments=32, y_segments=20, size=36.0)
    for v in bm_w.verts:
        v.co.y += 19.8
    finalize_bm("MarineWaterBack", bm_w, mats["water_ocean"], loc=(0, 0, 0.0))
    # Dünne transparente Wasser-Schnittscheibe vorne (zeigt exakt die Wasserlinie am Rumpf!)
    add_box("WaterlineCutPlane", (0.0, -0.45, -2.55), (34.0, 0.08, 5.1), mats["water_tank"], bevel=0.0)

    # Detailliertes 3D-Containerschiff im Längsschnitt (mit Spanten & Luftkammern!)
    ship_root, containers, air_glow = build_container_ship(mats, cutaway=True, name_prefix="CutShip")

    # Animierter Hafenkran für S06 (Beladung & Tiefgang)
    crane_root = bpy.data.objects.new("PortCraneRoot", None)
    bpy.context.collection.objects.link(crane_root)
    add_box("PortCraneBoom", (-1.0, 0.5, 6.2), (14.0, 0.65, 0.55), mats["crane_yellow"], bevel=0.03, parent=crane_root)
    crane_cable = add_cyl("PortCraneCable", (-0.8, 0.55, 4.9), 0.04, 2.6, mats["steel_brushed"], segs=12, parent=crane_root)
    crane_box = add_box("PortCraneContainer", (-0.8, 0.55, 3.5), (2.12, 1.18, 0.66), mats["cont_orange"], bevel=0.025, parent=crane_root)

    # Leck-Riss + ansteigendes Wasser im Inneren für S07 (Dramatische Welt)
    leak_root = bpy.data.objects.new("LeakGroup", None)
    bpy.context.collection.objects.link(leak_root)
    leak_root.parent = ship_root
    add_box("LeakCrack", (-3.2, -0.14, -0.75), (0.65, 0.14, 0.45), mats["leak_red"], bevel=0.02, rot=(0, 0.35, 0), parent=leak_root)
    flood_water = add_box("FloodWaterInside", (0.0, 0.55, -0.95), (10.5, 1.12, 0.10), mats["water_tank"], bevel=0.02, parent=leak_root)

    return {
        "ship": ship_root,
        "air_glow": air_glow,
        "crane_root": crane_root,
        "crane_box": crane_box,
        "crane_cable": crane_cable,
        "leak_root": leak_root,
        "flood_water": flood_water,
    }


def update_world_marine(rig, mats, t: float):
    mats["water_ocean_map"].inputs["Location"].default_value = (t * 0.25, 0.0, 0.0)
    if t < T_S06:
        # S05: 3D-Schiffsquerschnitt – ruhige Fahrt an Spanten & leuchtenden Luftkammern vorbei
        set_hidden_recursive(rig["crane_root"], True)
        set_hidden_recursive(rig["leak_root"], True)
        rig["air_glow"].hide_render = False
        u = smoothstep(prog(t, T_S05, T_S06))
        rig["ship"].location = (0.0, 0.0, 0.05 * math.sin(t * 1.8))
        rig["ship"].rotation_euler = (0.0, 0.0, 0.0)
        cam_loc = lerp3((-5.5, -26.5, 2.2), (4.5, -24.5, 2.8), u)
        set_camera(cam_loc, (0.0, 0.0, 0.6), lens=38.0, fstop=5.0, focus=(0.0, 0.0, 0.5))
    elif t < T_S07:
        # S06: Beladung durch Portalkran -> Schiff taucht sichtbar tiefer bis zur Plimsoll-Marke!
        set_hidden_recursive(rig["crane_root"], False)
        set_hidden_recursive(rig["leak_root"], True)
        rig["air_glow"].hide_render = True
        u = smoothstep(prog(t, T_S06 + 0.3, 55.2))
        rig["ship"].location = (0.0, 0.0, -u * 0.72)
        rig["ship"].rotation_euler = (0.0, 0.0, 0.0)
        box_z = lerp(5.1, 3.05, clamp01(u * 1.35))
        rig["crane_box"].location = (-0.8, 0.55, box_z)
        rig["crane_cable"].location = (-0.8, 0.55, (6.2 + box_z) * 0.5)
        rig["crane_cable"].scale = (1.0, 1.0, max(0.1, (6.2 - box_z) / 2.6))
        set_camera((-2.5, -28.0, 3.0), (0.0, 0.0, 1.45), lens=36.0, fstop=5.6, focus=(0.0, 0.0, 1.2))
    else:
        # S07: Dramatisches Leck – dunkles Wasser flutet den Rumpf, Schiff neigt sich und sinkt!
        set_hidden_recursive(rig["crane_root"], True)
        set_hidden_recursive(rig["leak_root"], False)
        u = smoothstep(prog(t, T_S07 + 0.25, T_S08 - 0.1))
        rig["air_glow"].hide_render = u > 0.65
        rig["ship"].location = (0.0, 0.0, -0.55 - u * 1.15)
        rig["ship"].rotation_euler = (0.0, math.radians(-u * 11.5), 0.0)
        fh = 0.15 + u * 2.05
        rig["flood_water"].scale = (1.0, 1.0, fh / 0.10)
        rig["flood_water"].location = (0.0, 0.55, -1.12 + fh * 0.5)
        set_camera(lerp3((-3.5, -24.5, 1.6), (-2.0, -22.5, 0.8), u), (-0.5, 0.0, -0.1), lens=38.0, fstop=4.5, focus=(-1.0, 0.0, -0.2))


# ---------------------------------------------------------------------------
# Segment-Renderer (baut jede der 4 Welt-Szenen genau 1x und rendert alle zugehörigen Frames!)
# ---------------------------------------------------------------------------

def render_segment(world_kind: str, frames_list: list[tuple[int, Path]], is_finale: bool = False):
    todo = [(fr, p) for (fr, p) in frames_list if not (p.exists() and p.stat().st_size > 12_000)]
    if not todo:
        return
    sc = setup_eevee_scene()
    mats = build_shared_materials()
    if world_kind == "underwater":
        rig = build_world_underwater(mats)
    elif world_kind == "harbor":
        rig = build_world_harbor(mats)
    elif world_kind == "lab":
        rig = build_world_lab(mats)
    else:
        rig = build_world_marine_cutaway(mats)

    for idx, (fr, out_p) in enumerate(todo):
        t = (fr - 1) / FPS
        if world_kind == "underwater":
            update_world_underwater(rig, mats, t)
        elif world_kind == "harbor":
            update_world_harbor(rig, mats, t, is_finale=is_finale)
        elif world_kind == "lab":
            update_world_lab(rig, mats, t)
        else:
            update_world_marine(rig, mats, t)
        sc.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        if (idx + 1) % 40 == 0 or idx + 1 == len(todo):
            print(f"[{world_kind}{'_fin' if is_finale else ''}] {idx + 1}/{len(todo)} (frame {fr})", flush=True)


def main():
    preview = "--preview-worlds" in sys.argv
    if preview:
        # 7 repräsentative 1080×1920-Stills aus allen 5 Welten zur visuellen Vorabprüfung!
        render_segment("underwater", [(48, PREVIEW_DIR / "01_unterwasser_stahlwuerfel.jpg")])
        render_segment("harbor", [(180, PREVIEW_DIR / "02_hafenwelt_containerschiff.jpg")], is_finale=False)
        render_segment("lab", [
            (340, PREVIEW_DIR / "03_labor_balkenwaage.jpg"),
            (780, PREVIEW_DIR / "04_labor_hohle_schale.jpg"),
            (1030, PREVIEW_DIR / "05_labor_ueberlauftank.jpg"),
            (1220, PREVIEW_DIR / "06_labor_dualtank_vergleich.jpg"),
        ])
        render_segment("marine", [
            (1380, PREVIEW_DIR / "07_innenwelt_querschnitt.jpg"),
            (1620, PREVIEW_DIR / "08_kran_beladung.jpg"),
            (1800, PREVIEW_DIR / "09_dramatisches_leck.jpg"),
        ])
        print("ALL 9 WORLD PREVIEWS SAVED IN:", PREVIEW_DIR)
        return

    # Full 2085-Frame-Render, sauber nach Welten gruppiert (jeder Szenenaufbau nur 1×!)
    seg_under, seg_harbor1, seg_lab, seg_marine, seg_harbor2 = [], [], [], [], []
    for fr in range(1, TOTAL_FRAMES + 1):
        t = (fr - 1) / FPS
        p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
        if t < T_S01B:
            seg_under.append((fr, p))
        elif t < T_S02A:
            seg_harbor1.append((fr, p))
        elif t < T_S05:
            seg_lab.append((fr, p))
        elif t < T_S08:
            seg_marine.append((fr, p))
        else:
            seg_harbor2.append((fr, p))

    render_segment("underwater", seg_under)
    render_segment("harbor", seg_harbor1, is_finale=False)
    render_segment("lab", seg_lab)
    render_segment("marine", seg_marine)
    render_segment("harbor", seg_harbor2, is_finale=True)
    print("ALL 2085 3D FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
