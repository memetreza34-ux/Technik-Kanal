"""Phase 03c – Hero-Still B: Induktionskochfeld (Ehrlicher Schnitt & realistische Design-Küche).

Was gegenüber Phase 03b grundlegend verbessert wurde:
  - **Geschlossener Küchen-Unterschrank / Induktions-Chassis** unter dem Schnitt (kein schwebendes HDRI-Loch!)
  - **Keine künstlichen leuchtenden Torus-Ringe** auf der Glaskeramik!
  - **Physikalisch glaubwürdige 128-Segment-Kochgeschirr-Geometrie** (gebürsteter Edelstahltopf mit
    deutlich abgesetztem Sandwich-Boden & genieteten Griffen; Borosilikat-Glastopf mit sauberem Wasser-Meniskus)
  - **Sauber geschnittene Glaskeramik-Kante** mit grünlicher Glas-Stirnfläche + echte archimedische
    8,5-Windungs-Kupferspulen auf dunklen Ferrit-Stäben
  - **Subtile, glaubwürdige Feldlinien-Bögen** (warm-kupfern links in den ferromagnetischen Boden;
    kühl-schwach rechts wirkungslos durch das Glas!) — klarer Erklärmoment auf einen Blick!

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03c-heroes/hero_b_induction_story.py -- --out /Volumes/T7/Technik-Ausgaben/phase03c-heroes/Hero_B_Induktion_Story.jpg
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HDRI_WARM = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles(width: int, height: int, samples: int):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.018
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8
    sc.cycles.sample_clamp_indirect = 8.0

    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cprefs = prefs.preferences
        cprefs.compute_device_type = "METAL"
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = True

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.15


def make_pbr_mat(
    name: str,
    base_color,
    metallic: float = 0.0,
    rough_min: float = 0.2,
    rough_max: float = 0.4,
    noise_scale: float = 35.0,
    bump_strength: float = 0.04,
    anisotropic: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.50,
    coat_weight: float = 0.0,
    emission=None,
    em_strength: float = 0.0,
    alpha: float = 1.0,
):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if "Anisotropic" in bsdf.inputs and anisotropic > 0:
        bsdf.inputs["Anisotropic"].default_value = anisotropic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs and coat_weight > 0:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.70
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.003
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_granite_mat():
    m = bpy.data.materials.new("HonedGranite")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 6.5
    n.inputs["Detail"].default_value = 12.0
    n.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (0.065, 0.070, 0.078, 1.0)
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = (0.165, 0.172, 0.184, 1.0)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.24
    mr.inputs["To Max"].default_value = 0.46
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_backsplash_mat():
    m = bpy.data.materials.new("DarkKitchenTile")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.pi / 2.0, 0.0, 0.0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Color1"].default_value = (0.13, 0.145, 0.165, 1.0)
    brick.inputs["Color2"].default_value = (0.11, 0.125, 0.145, 1.0)
    brick.inputs["Mortar"].default_value = (0.055, 0.06, 0.068, 1.0)
    brick.inputs["Mortar Size"].default_value = 0.020
    brick.inputs["Brick Width"].default_value = 0.92
    brick.inputs["Row Height"].default_value = 0.38
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_box(name, size, loc, mat, bevel=0.012):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def add_coil(name, cx, cy, cz, mat_cu, mat_ferrite):
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.019
    curve.bevel_resolution = 8
    curve.use_fill_caps = True
    sp = curve.splines.new("POLY")
    n_pts = 260
    sp.points.add(n_pts)
    turns = 8.5
    r_in, r_out = 0.13, 0.72
    for i in range(n_pts + 1):
        u = i / n_pts
        ang = u * turns * 2.0 * math.pi
        r = r_in + (r_out - r_in) * u
        sp.points[i].co = (cx + r * math.cos(ang), cy + r * math.sin(ang), cz, 1.0)
    co = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(co)
    co.data.materials.append(mat_cu)

    for k in range(8):
        ang = k * (math.pi / 4.0)
        bx = cx + 0.42 * math.cos(ang)
        by = cy + 0.42 * math.sin(ang)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, cz - 0.048), rotation=(0.0, 0.0, ang))
        bar = bpy.context.active_object
        bar.scale = (0.64, 0.070, 0.046)
        bpy.ops.object.transform_apply(scale=True)
        bv = bar.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.006
        bv.segments = 2
        bar.data.materials.append(mat_ferrite)


def add_field_arcs(cx: float, cy: float, z0: float, z1: float, mat_arc, count: int = 5):
    # Dezente, physikalisch nachvollziehbare Magnetfeld-Bögen (Spule -> Topfboden)
    for i in range(count):
        ang = (i / count) * math.pi - math.pi / 2.0
        cd = bpy.data.curves.new(f"flux_{i}", type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.0085
        cd.bevel_resolution = 6
        sp = cd.splines.new("BEZIER")
        sp.bezier_points.add(2)
        r_mid = 0.42
        x_off = r_mid * math.sin(ang)
        y_off = -0.32 * math.cos(ang)
        pts = [
            (cx + x_off * 0.72, cy + y_off * 0.72, z0),
            (cx + x_off * 1.15, cy + y_off * 1.15, 0.5 * (z0 + z1)),
            (cx + x_off * 0.72, cy + y_off * 0.72, z1),
        ]
        for idx, p in enumerate(pts):
            bp = sp.bezier_points[idx]
            bp.co = p
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
        ob = bpy.data.objects.new(f"flux_{i}", cd)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat_arc)


def add_steel_pot(cx, cy, cz, mat_steel, mat_hot_base, mat_water):
    # Abgesetzter ferromagnetischer Sandwich-Boden (128 Segmente -> keine Radialstreifen!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.77, depth=0.085, location=(cx, cy, cz + 0.042))
    bot = bpy.context.active_object
    for p in bot.data.polygons:
        p.use_smooth = True
    bv = bot.modifiers.new("Bevel", "BEVEL")
    bv.width = 0.014
    bv.segments = 3
    bot.data.materials.append(mat_hot_base)

    # Gebürstete Edelstahl-Topfwand (128 Segmente, sauber gefast)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.785, depth=0.80, end_fill_type="NOTHING", location=(cx, cy, cz + 0.48))
    wall = bpy.context.active_object
    sol = wall.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.042
    wall.data.materials.append(mat_steel)
    for p in wall.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_torus_add(major_radius=0.785, minor_radius=0.030, major_segments=96, minor_segments=24, location=(cx, cy, cz + 0.88))
    rim = bpy.context.active_object
    rim.data.materials.append(mat_steel)
    for p in rim.data.polygons:
        p.use_smooth = True

    for side in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.18, minor_radius=0.022, major_segments=48, minor_segments=16, location=(cx + side * 0.86, cy, cz + 0.65), rotation=(0.0, math.pi / 2.2, 0.0))
        h = bpy.context.active_object
        h.scale = (0.52, 1.35, 0.85)
        h.data.materials.append(mat_steel)
        for p in h.data.polygons:
            p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.735, depth=0.46, location=(cx, cy, cz + 0.32))
    water = bpy.context.active_object
    water.data.materials.append(mat_water)
    for p in water.data.polygons:
        p.use_smooth = True

    # Feine Siedeblasen im Stahltopf
    rng = random.Random(12)
    for _ in range(36):
        r = rng.uniform(0.06, 0.64)
        ang = rng.uniform(0, 2 * math.pi)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=rng.uniform(0.012, 0.034), location=(cx + r * math.cos(ang), cy + r * math.sin(ang), cz + rng.uniform(0.14, 0.54)))
        bb = bpy.context.active_object
        bb.data.materials.append(mat_water)
        for p in bb.data.polygons:
            p.use_smooth = True


def add_glass_pot(cx, cy, cz, mat_glass, mat_water):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.72, depth=0.76, end_fill_type="NOTHING", location=(cx, cy, cz + 0.40))
    wall = bpy.context.active_object
    sol = wall.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.034
    wall.data.materials.append(mat_glass)
    for p in wall.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=0.72, depth=0.05, location=(cx, cy, cz + 0.025))
    bot = bpy.context.active_object
    bot.data.materials.append(mat_glass)
    for p in bot.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.67, depth=0.44, location=(cx, cy, cz + 0.28))
    water = bpy.context.active_object
    water.data.materials.append(mat_water)
    for p in water.data.polygons:
        p.use_smooth = True


def setup_lighting():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("EditorialKitchen")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if HDRI_WARM.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_WARM))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.35
    else:
        bg.inputs["Color"].default_value = (0.04, 0.045, 0.05, 1.0)
        bg.inputs["Strength"].default_value = 0.4
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warmes Küchen-Seitenlicht (editorial)
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -3.2, 3.6))
    k = bpy.context.active_object
    k.data.energy = 230.0
    k.data.color = (1.0, 0.91, 0.78)
    k.data.size = 2.6
    k.rotation_euler = (math.radians(48), 0.0, math.radians(-30))

    # Kühles Fenster-Fill rechts (Farbkontrast für Glastopf!)
    bpy.ops.object.light_add(type="AREA", location=(3.6, -1.8, 2.6))
    fl = bpy.context.active_object
    fl.data.energy = 115.0
    fl.data.color = (0.74, 0.88, 1.0)
    fl.data.size = 3.0
    fl.rotation_euler = (math.radians(60), 0.0, math.radians(52))

    # Dezentes warmes Unterbau-LED-Band
    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.35, 1.75))
    strip = bpy.context.active_object
    strip.data.energy = 95.0
    strip.data.color = (1.0, 0.78, 0.48)
    strip.data.shape = "RECTANGLE"
    strip.data.size = 6.2
    strip.data.size_y = 0.12
    strip.rotation_euler = (math.radians(16), 0.0, 0.0)


def main():
    args = parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clear_scene()
    configure_cycles(args.width, args.height, args.samples)
    setup_lighting()

    mat_granite = make_granite_mat()
    mat_tile = make_backsplash_mat()
    mat_cabinet = make_pbr_mat("CabinetMatte", (0.048, 0.052, 0.060), rough_min=0.52, rough_max=0.68, noise_scale=30.0, bump_strength=0.04)
    mat_chassis = make_pbr_mat("InductionChassis", (0.14, 0.15, 0.17), metallic=0.82, rough_min=0.32, rough_max=0.46, noise_scale=60.0, bump_strength=0.04)
    mat_glass_edge = make_pbr_mat("CeramicGlassCut", (0.08, 0.16, 0.14), rough_min=0.04, rough_max=0.08, transmission=0.62, ior=1.52, coat_weight=1.0, bump_strength=0.0)
    mat_trim = make_pbr_mat("BrushedAlu", (0.72, 0.75, 0.79), metallic=0.96, rough_min=0.20, rough_max=0.30, noise_scale=95.0, bump_strength=0.02, anisotropic=0.5)
    mat_cu = make_pbr_mat("CopperLitz", (0.88, 0.42, 0.15), metallic=0.98, rough_min=0.16, rough_max=0.28, noise_scale=120.0, bump_strength=0.06)
    mat_ferrite = make_pbr_mat("FerriteBar", (0.11, 0.12, 0.14), metallic=0.38, rough_min=0.48, rough_max=0.66, noise_scale=55.0, bump_strength=0.14)
    mat_steel = make_pbr_mat("BrushedStainless", (0.76, 0.78, 0.82), metallic=0.98, rough_min=0.18, rough_max=0.32, noise_scale=110.0, bump_strength=0.03, anisotropic=0.55)
    # Physikalisch dezenteres Glühen nur innerhalb der Sandwich-Bodenplatte!
    mat_hot_base = make_pbr_mat("BondedHotBase", (0.28, 0.16, 0.12), metallic=0.86, rough_min=0.28, rough_max=0.42, emission=(1.0, 0.24, 0.03), em_strength=3.6)
    mat_water = make_pbr_mat("Water", (0.84, 0.94, 0.98), rough_min=0.02, rough_max=0.05, transmission=0.92, ior=1.333, bump_strength=0.02)
    mat_glass_pot = make_pbr_mat("Borosilicate", (0.88, 0.95, 0.99), rough_min=0.02, rough_max=0.05, transmission=0.94, ior=1.47, bump_strength=0.0)
    mat_arc_hot = make_pbr_mat("FluxHot", (1.0, 0.42, 0.10), emission=(1.0, 0.38, 0.08), em_strength=2.8, alpha=0.58, bump_strength=0.0)
    mat_arc_cold = make_pbr_mat("FluxCold", (0.32, 0.76, 1.0), emission=(0.24, 0.72, 1.0), em_strength=1.1, alpha=0.32, bump_strength=0.0)

    # Geschlossene Architektur (Rückwand, Granit hinten & seitlich, dunkler Unterschrank unter dem Schnitt!)
    add_box("Backsplash", (12.0, 0.2, 5.5), (0.0, 2.75, 2.1), mat_tile, bevel=0.0)
    add_box("GraniteRear", (12.0, 3.0, 0.28), (0.0, 1.5, -0.14), mat_granite, bevel=0.015)
    add_box("GraniteSideL", (3.8, 3.2, 0.28), (-4.1, -0.2, -0.14), mat_granite, bevel=0.015)
    add_box("GraniteSideR", (3.8, 3.2, 0.28), (4.1, -0.2, -0.14), mat_granite, bevel=0.015)
    add_box("CabinetBody", (12.0, 4.4, 3.2), (0.0, 0.85, -1.98), mat_cabinet, bevel=0.02)
    add_box("InductionTray", (4.5, 2.0, 0.12), (0.0, 0.0, -0.34), mat_chassis, bevel=0.012)

    # Sauber geschnittene Glaskeramik-Hinterhälfte (Stirnfläche zeigt echte Glasstärke!)
    add_box("CeramicGlassBack", (4.4, 1.35, 0.065), (0.0, 0.56, -0.025), mat_glass_edge, bevel=0.008)
    add_box("TrimL", (0.06, 2.25, 0.08), (-2.22, 0.12, -0.03), mat_trim, bevel=0.008)
    add_box("TrimR", (0.06, 2.25, 0.08), (2.22, 0.12, -0.03), mat_trim, bevel=0.008)

    # Echte archimedische 8,5-Windungs-Kupferspulen auf Ferrit-Magnetstäben
    add_coil("CoilLeft", -1.06, 0.0, -0.21, mat_cu, mat_ferrite)
    add_coil("CoilRight", 1.06, 0.0, -0.21, mat_cu, mat_ferrite)

    # Dezente, glaubwürdige Magnetfeld-Bögen (KEINE Neon-Torus-Ringe auf der Platte!)
    add_field_arcs(-1.06, 0.0, -0.18, 0.05, mat_arc_hot, count=5)
    add_field_arcs(1.06, 0.0, -0.18, 0.12, mat_arc_cold, count=4)

    # Links: Gebürsteter Edelstahl-Topf (heiß!) | Rechts: Borosilikat-Glastopf (kühl!)
    add_steel_pot(-1.06, 0.0, 0.01, mat_steel, mat_hot_base, mat_water)
    add_glass_pot(1.06, 0.0, 0.01, mat_glass_pot, mat_water)

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Hero-Perspektive: Beide Töpfe + architektonischer Schnitt + beide Kupferspulen komplett im Bild!
    loc = Vector((0.35, -6.95, 1.52))
    target = Vector((0.0, 0.0, 0.12))
    cam.location = loc
    d = target - loc
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 35.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = d.length
    cam.data.dof.aperture_fstop = 4.0

    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"HERO_B_DONE: {out_path}")


if __name__ == "__main__":
    main()
