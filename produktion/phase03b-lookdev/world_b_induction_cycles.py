"""Phase 03b – Konzept B: Design-Küche Induktionskochfeld (Blender 5.2 Cycles Metal GPU, 1080×1920).

Reale, lebendige Umgebung statt dunklem Blockout-Labor:
  - Naturstein-/Granit-Arbeitsplatte (prozedurale Aderung + Rauheitsvariation)
  - Geflieste Küchen-Rückwand mit warmem LED-Unterbau-Streifen
  - Eingelassenes schwarzes Glaskeramik-Kochfeld mit gebürstetem Edelstahl-Rahmen
  - Echter **Archimedischer Spiral-Kupferdraht** (mehrere Windungen) auf **Ferrit-Magnetstäben**
  - Gebürsteter Edelstahl-Topf links (abgesetzter Sandwich-Boden, gebogene Bügelgriffe,
    echtes heißes Wasser + feine Perlen + leuchtende Wirbelstrom-Zone im Schnitt!)
  - Borosilikat-Glastopf rechts (dünnwandige Glas-Transmission + kühles Wasser!)
  - Drei unterschiedliche 1080×1920-Kameraperspektiven mit echtem HDRI, DoF & OpenImageDenoise.

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03b-lookdev/world_b_induction_cycles.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03b-lookdev/concept_b
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HDRI_WARM = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--samples", type=int, default=64)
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
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 6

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
    sc.view_settings.exposure = 0.0


def make_pbr_mat(
    name: str,
    base_color,
    metallic: float = 0.0,
    rough_min: float = 0.2,
    rough_max: float = 0.4,
    noise_scale: float = 24.0,
    bump_strength: float = 0.05,
    transmission: float = 0.0,
    ior: float = 1.50,
    coat_weight: float = 0.0,
    emission=None,
    em_strength: float = 0.0,
):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs and coat_weight > 0:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.3
    mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_granite_mat():
    m = bpy.data.materials.new("GraniteCounter")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[0].color = (0.09, 0.095, 0.105, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (0.24, 0.25, 0.27, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.18
    mr.inputs["To Max"].default_value = 0.42
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def make_backsplash_mat():
    m = bpy.data.materials.new("KitchenTile")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    # Auf vertikaler Rückwand (X-Z-Ebene) sauber als Quer-Fliesen ausrichten!
    mapping.inputs["Rotation"].default_value = (math.pi / 2.0, 0.0, 0.0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Color1"].default_value = (0.20, 0.22, 0.25, 1.0)
    brick.inputs["Color2"].default_value = (0.17, 0.19, 0.22, 1.0)
    brick.inputs["Mortar"].default_value = (0.09, 0.10, 0.11, 1.0)
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Brick Width"].default_value = 0.90
    brick.inputs["Row Height"].default_value = 0.38
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.28
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_beveled_box(name, size, loc, mat, bevel=0.015):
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


def add_archimedean_coil(name: str, cx: float, cy: float, cz: float, mat_cu, mat_ferrite):
    # Echte mehrlagige Kupferspirale (Flachspule mit 9 Windungen!)
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.020
    curve.bevel_resolution = 8
    sp = curve.splines.new("POLY")
    n_pts = 220
    sp.points.add(n_pts)
    turns = 8.5
    r_in, r_out = 0.14, 0.72
    for i in range(n_pts + 1):
        u = i / n_pts
        ang = u * turns * 2.0 * math.pi
        r = r_in + (r_out - r_in) * u
        sp.points[i].co = (cx + r * math.cos(ang), cy + r * math.sin(ang), cz, 1.0)
    co = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(co)
    co.data.materials.append(mat_cu)

    # 8 strahlenförmige Ferrit-Magnetstäbe direkt unter der Spule
    for k in range(8):
        ang = k * (math.pi / 4.0)
        bx = cx + 0.42 * math.cos(ang)
        by = cy + 0.42 * math.sin(ang)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, cz - 0.048), rotation=(0.0, 0.0, ang))
        bar = bpy.context.active_object
        bar.scale = (0.64, 0.068, 0.046)
        bpy.ops.object.transform_apply(scale=True)
        bv = bar.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.006
        bv.segments = 2
        bar.data.materials.append(mat_ferrite)
    return co


def add_steel_pot(cx: float, cy: float, cz: float, mat_steel, mat_hot_disc, mat_water):
    # Sandwich-Boden (ferromagnetische Stahlplatte)
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.78, depth=0.09, location=(cx, cy, cz + 0.045))
    bot = bpy.context.active_object
    for p in bot.data.polygons:
        p.use_smooth = True
    bv = bot.modifiers.new("Bevel", "BEVEL")
    bv.width = 0.015
    bv.segments = 3
    bot.data.materials.append(mat_hot_disc)

    # Hohle gebürstete Edelstahl-Topfwand
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.79, depth=0.82, end_fill_type="NOTHING", location=(cx, cy, cz + 0.49))
    wall = bpy.context.active_object
    sol = wall.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.045
    wall.data.materials.append(mat_steel)
    for p in wall.data.polygons:
        p.use_smooth = True

    # Wulstrand
    bpy.ops.mesh.primitive_torus_add(major_radius=0.79, minor_radius=0.032, location=(cx, cy, cz + 0.90))
    rim = bpy.context.active_object
    rim.data.materials.append(mat_steel)
    for p in rim.data.polygons:
        p.use_smooth = True

    # Zwei gebogene Seitengriffe
    for side in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.18, minor_radius=0.024, location=(cx + side * 0.86, cy, cz + 0.66), rotation=(0.0, math.pi / 2.2, 0.0))
        h = bpy.context.active_object
        h.scale = (0.55, 1.35, 0.85)
        h.data.materials.append(mat_steel)
        for p in h.data.polygons:
            p.use_smooth = True

    # Heißes Wasser + feine Siedeblasen
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.73, depth=0.46, location=(cx, cy, cz + 0.34))
    water = bpy.context.active_object
    water.data.materials.append(mat_water)
    for p in water.data.polygons:
        p.use_smooth = True

    rng = random.Random(7)
    for i in range(28):
        r = rng.uniform(0.08, 0.62)
        ang = rng.uniform(0, 2 * math.pi)
        br = rng.uniform(0.015, 0.042)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=br, location=(cx + r * math.cos(ang), cy + r * math.sin(ang), cz + rng.uniform(0.14, 0.56)))
        bb = bpy.context.active_object
        bb.data.materials.append(mat_water)
        for p in bb.data.polygons:
            p.use_smooth = True


def add_glass_pot(cx: float, cy: float, cz: float, mat_glass, mat_water):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.72, depth=0.78, end_fill_type="NOTHING", location=(cx, cy, cz + 0.41))
    wall = bpy.context.active_object
    sol = wall.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.036
    wall.data.materials.append(mat_glass)
    for p in wall.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.72, depth=0.05, location=(cx, cy, cz + 0.025))
    bot = bpy.context.active_object
    bot.data.materials.append(mat_glass)
    for p in bot.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.67, depth=0.44, location=(cx, cy, cz + 0.28))
    water = bpy.context.active_object
    water.data.materials.append(mat_water)
    for p in water.data.polygons:
        p.use_smooth = True


def setup_lighting():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("KitchenWorld")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if HDRI_WARM.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_WARM))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.55
    else:
        bg.inputs["Color"].default_value = (0.08, 0.08, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.6
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warmes Küchen-Oberlicht
    bpy.ops.object.light_add(type="AREA", location=(-1.8, -2.8, 3.6))
    k = bpy.context.active_object
    k.data.energy = 240.0
    k.data.color = (1.0, 0.92, 0.80)
    k.data.size = 2.6
    k.rotation_euler = (math.radians(48), 0.0, math.radians(-28))

    # Kühles Fenster-Fill rechts
    bpy.ops.object.light_add(type="AREA", location=(3.6, -1.6, 2.5))
    fl = bpy.context.active_object
    fl.data.energy = 120.0
    fl.data.color = (0.76, 0.89, 1.0)
    fl.data.size = 3.0
    fl.rotation_euler = (math.radians(62), 0.0, math.radians(52))

    # Warmer LED-Streifen an der Rückwand
    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.3, 1.9))
    strip = bpy.context.active_object
    strip.data.energy = 85.0
    strip.data.color = (1.0, 0.80, 0.52)
    strip.data.shape = "RECTANGLE"
    strip.data.size = 6.0
    strip.data.size_y = 0.14
    strip.rotation_euler = (math.radians(15), 0.0, 0.0)


def aim_camera(cam, loc, target, lens: float, fstop: float = 3.2):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    configure_cycles(args.width, args.height, args.samples)
    setup_lighting()

    mat_granite = make_granite_mat()
    mat_tile = make_backsplash_mat()
    mat_glass_top = make_pbr_mat("CeramicGlass", (0.015, 0.018, 0.022), rough_min=0.04, rough_max=0.08, coat_weight=1.0, bump_strength=0.0)
    mat_trim = make_pbr_mat("AluTrim", (0.76, 0.78, 0.82), metallic=0.96, rough_min=0.18, rough_max=0.28, noise_scale=85.0, bump_strength=0.02)
    mat_copper = make_pbr_mat("CopperLitz", (0.90, 0.43, 0.16), metallic=0.98, rough_min=0.15, rough_max=0.26, noise_scale=120.0, bump_strength=0.06)
    mat_ferrite = make_pbr_mat("FerriteCore", (0.14, 0.15, 0.17), metallic=0.35, rough_min=0.45, rough_max=0.65, noise_scale=55.0, bump_strength=0.12)
    mat_steel = make_pbr_mat("BrushedSteel", (0.78, 0.80, 0.83), metallic=0.98, rough_min=0.18, rough_max=0.30, noise_scale=100.0, bump_strength=0.03)
    mat_hot_disc = make_pbr_mat("HotSteelDisc", (0.36, 0.24, 0.20), metallic=0.88, rough_min=0.25, rough_max=0.40, emission=(1.0, 0.26, 0.03), em_strength=4.8)
    mat_water = make_pbr_mat("ClearWater", (0.82, 0.94, 0.98), rough_min=0.02, rough_max=0.06, transmission=0.92, ior=1.333, bump_strength=0.03)
    mat_glass_pot = make_pbr_mat("Borosilicate", (0.88, 0.95, 0.99), rough_min=0.02, rough_max=0.05, transmission=0.94, ior=1.47, bump_strength=0.0)
    mat_ring_glow = make_pbr_mat("ZoneRing", (1.0, 0.34, 0.06), emission=(1.0, 0.32, 0.06), em_strength=4.5, bump_strength=0.0)
    mat_cold_glow = make_pbr_mat("ColdRing", (0.18, 0.72, 1.0), emission=(0.16, 0.70, 1.0), em_strength=2.2, bump_strength=0.0)

    # Arbeitsplatte & Rückwand
    counter = add_beveled_box("Countertop", (10.0, 6.2, 0.36), (0.0, 0.4, -0.36), mat_granite, bevel=0.02)
    add_beveled_box("Backsplash", (10.0, 0.2, 4.6), (0.0, 2.75, 1.9), mat_tile, bevel=0.0)

    # Glaskeramik-Kochfeld + gebürsteter Alurahmen
    glass_plate = add_beveled_box("CooktopPlate", (4.4, 2.35, 0.07), (0.0, 0.0, -0.035), mat_glass_top, bevel=0.01)
    add_beveled_box("CooktopTrimF", (4.5, 0.06, 0.09), (0.0, -1.19, -0.03), mat_trim, bevel=0.01)
    add_beveled_box("CooktopTrimL", (0.06, 2.42, 0.09), (-2.22, 0.0, -0.03), mat_trim, bevel=0.01)
    add_beveled_box("CooktopTrimR", (0.06, 2.42, 0.09), (2.22, 0.0, -0.03), mat_trim, bevel=0.01)

    # Deko-Kontext im Hintergrund (Ölflasche & Gewürzglas für echte Küchenstimmung)
    mat_olive = make_pbr_mat("OliveBottle", (0.18, 0.28, 0.08), rough_min=0.08, rough_max=0.14, transmission=0.65, ior=1.52, bump_strength=0.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.18, depth=0.95, location=(-2.3, 1.95, 0.30))
    bottle = bpy.context.active_object
    for p in bottle.data.polygons:
        p.use_smooth = True
    bottle.data.materials.append(mat_olive)

    # Zwei echte Archimedische Induktionsspulen unter dem Kochfeld
    add_archimedean_coil("CoilLeft", -1.08, 0.0, -0.22, mat_copper, mat_ferrite)
    add_archimedean_coil("CoilRight", 1.08, 0.0, -0.22, mat_copper, mat_ferrite)

    # Leuchtende Induktions-Markierungsringe auf der Glasplatte
    bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.012, location=(-1.08, 0.0, 0.005))
    bpy.context.active_object.data.materials.append(mat_ring_glow)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.76, minor_radius=0.012, location=(1.08, 0.0, 0.005))
    bpy.context.active_object.data.materials.append(mat_cold_glow)

    # Links: Gebürsteter Edelstahl-Topf (heiß!) | Rechts: Borosilikat-Glastopf (kühl!)
    add_steel_pot(-1.08, 0.0, 0.01, mat_steel, mat_hot_disc, mat_water)
    add_glass_pot(1.08, 0.0, 0.01, mat_glass_pot, mat_water)

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # B1: Realistische Design-Küche (beide Töpfe komplett im 9:16-Bild!)
    aim_camera(cam, loc=(0.55, -7.25, 2.55), target=(0.0, 0.08, 0.30), lens=32.0, fstop=4.0)
    bpy.context.scene.render.filepath = str(out_dir / "B1_kueche_establishing.jpg")
    bpy.ops.render.render(write_still=True)

    # B2: Architektonischer Schnitt (Arbeitsplatte + Glasplatte ausgeblendet -> beide Spulen komplett im Bild!)
    glass_plate.hide_render = True
    counter.hide_render = True
    aim_camera(cam, loc=(0.0, -7.05, 1.85), target=(0.0, 0.0, 0.12), lens=34.0, fstop=4.2)
    bpy.context.scene.render.filepath = str(out_dir / "B2_spulen_schnitt_vergleich.jpg")
    bpy.ops.render.render(write_still=True)

    # B3: Schräg-Makroaufnahme auf echte Kupfer-Flachspule & Ferrit-Kerne unter dem heißen Topfboden
    aim_camera(cam, loc=(-0.05, -2.65, 0.88), target=(-1.05, 0.0, -0.14), lens=46.0, fstop=3.2)
    bpy.context.scene.render.filepath = str(out_dir / "B3_induktionsspule_makro.jpg")
    bpy.ops.render.render(write_still=True)

    print(f"CONCEPT_B_DONE: {out_dir}")


if __name__ == "__main__":
    main()
