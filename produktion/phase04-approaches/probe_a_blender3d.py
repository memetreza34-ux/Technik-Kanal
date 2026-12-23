"""Phase 04 – Probe A: Reine Blender-3D-Animation & dynamische Szenenregie (6,0 s, 180 Frames, 30 fps).

Erklärt vollständig: „Warum wird auf Induktion nur der Stahltopf heiß?“
  - 0,0–1,6 s: Ausgangszustand (beide Töpfe auf dunkler Glaskeramik)
  - 1,2–2,5 s: Glaskeramik-Platte gleitet elegant weg -> **Freilegung beider Kupferspulen**!
  - 1,8–4,5 s: Pulsierende Magnetfeld-Ringe auf BEIDEN Seiten, aber **Wirbelstrom-Glühen + Siedeblasen
               NUR im ferromagnetischen Stahltopf**!
  - 4,2–6,0 s: Kamera schwingt zurück auf den klaren A/B-Aha-Vergleich.

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase04-approaches/probe_a_blender3d.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase04-approaches/probe_a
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
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=180)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def make_mat(name, color, metallic=0.0, roughness=0.35, alpha=1.0, transmission=0.0, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def add_box(name, size, loc, mat, bevel=0.015):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def add_coil(name, cx, cy, cz, mat_cu, mat_ferrite):
    cd = bpy.data.curves.new(name, type="CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = 0.020
    cd.bevel_resolution = 6
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    n = 180
    sp.points.add(n)
    for i in range(n + 1):
        u = i / n
        ang = u * 8.0 * 2.0 * math.pi
        r = 0.14 + 0.58 * u
        sp.points[i].co = (cx + r * math.cos(ang), cy + r * math.sin(ang), cz, 1.0)
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.data.materials.append(mat_cu)
    for k in range(6):
        ang = k * (math.pi / 3.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx + 0.42 * math.cos(ang), cy + 0.42 * math.sin(ang), cz - 0.048), rotation=(0, 0, ang))
        bar = bpy.context.active_object
        bar.scale = (0.62, 0.072, 0.045)
        bpy.ops.object.transform_apply(scale=True)
        bar.data.materials.append(mat_ferrite)
    return co


def aim_cam(cam, loc, target, lens):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def build_scene(width: int, height: int, total_frames: int):
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = total_frames
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("InductWorld")
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if HDRI_WARM.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_WARM))
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.35
    else:
        bg.inputs["Color"].default_value = (0.04, 0.05, 0.07, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    mat_wall = make_mat("Wall", (0.11, 0.13, 0.16), roughness=0.62)
    mat_cab = make_mat("Cabinet", (0.055, 0.062, 0.072), roughness=0.58)
    mat_chassis = make_mat("Chassis", (0.15, 0.16, 0.18), metallic=0.85, roughness=0.36)
    mat_glass_plate = make_mat("GlassPlate", (0.02, 0.03, 0.035), roughness=0.06, alpha=0.88)
    mat_trim = make_mat("Trim", (0.72, 0.75, 0.79), metallic=0.95, roughness=0.26)
    mat_cu = make_mat("Copper", (0.88, 0.42, 0.15), metallic=0.96, roughness=0.22)
    mat_ferrite = make_mat("Ferrite", (0.12, 0.13, 0.15), metallic=0.35, roughness=0.55)
    mat_steel = make_mat("Steel", (0.76, 0.78, 0.82), metallic=0.96, roughness=0.24)
    mat_hot_base = make_mat("HotBase", (0.28, 0.16, 0.12), metallic=0.86, roughness=0.30, emission=(1.0, 0.28, 0.04), em_strength=0.0)
    mat_glass_pot = make_mat("GlassPot", (0.82, 0.93, 0.99), roughness=0.05, alpha=0.34, transmission=0.72)
    mat_water = make_mat("Water", (0.58, 0.84, 0.96), roughness=0.04, alpha=0.52)
    mat_field = make_mat("MagField", (0.18, 0.84, 0.98), emission=(0.16, 0.82, 1.0), em_strength=3.0)
    mat_eddy = make_mat("Eddy", (1.0, 0.42, 0.06), emission=(1.0, 0.38, 0.05), em_strength=0.0)

    # Geschlossene Umgebung (Unterschrank + Rückwand + Chassis)
    add_box("back_wall", (12.0, 0.2, 6.0), (0.0, 2.7, 2.2), mat_wall, bevel=0.0)
    add_box("cabinet", (12.0, 4.4, 3.2), (0.0, 0.85, -1.98), mat_cab, bevel=0.02)
    add_box("chassis", (4.6, 2.0, 0.12), (0.0, 0.0, -0.34), mat_chassis, bevel=0.01)
    add_box("trim_l", (0.07, 2.2, 0.08), (-2.25, 0.0, -0.04), mat_trim, bevel=0.01)
    add_box("trim_r", (0.07, 2.2, 0.08), (2.25, 0.0, -0.04), mat_trim, bevel=0.01)

    # Animierte Glaskeramik-Platte (fährt zur Enthüllung der Spulen nach hinten weg!)
    glass_plate = add_box("glass_cover", (4.42, 2.15, 0.06), (0.0, 0.0, -0.03), mat_glass_plate, bevel=0.008)

    # Zwei archimedische Kupferspulen
    add_coil("coil_l", -1.06, 0.0, -0.21, mat_cu, mat_ferrite)
    add_coil("coil_r", 1.06, 0.0, -0.21, mat_cu, mat_ferrite)

    # Links: Stahltopf (-1.06)
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.76, depth=0.09, location=(-1.06, 0.0, 0.055))
    hot_bot = bpy.context.active_object
    for p in hot_bot.data.polygons:
        p.use_smooth = True
    hot_bot.data.materials.append(mat_hot_base)

    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.78, depth=0.78, end_fill_type="NOTHING", location=(-1.06, 0.0, 0.49))
    wall_s = bpy.context.active_object
    wall_s.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.042
    wall_s.data.materials.append(mat_steel)
    for p in wall_s.data.polygons:
        p.use_smooth = True

    bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.03, location=(-1.06, 0.0, 0.88))
    rim_s = bpy.context.active_object
    rim_s.data.materials.append(mat_steel)
    for p in rim_s.data.polygons:
        p.use_smooth = True

    # Rechts: Glastopf (+1.06)
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.72, depth=0.76, end_fill_type="NOTHING", location=(1.06, 0.0, 0.40))
    wall_g = bpy.context.active_object
    wall_g.modifiers.new("Solidify", "SOLIDIFY").thickness = 0.034
    wall_g.data.materials.append(mat_glass_pot)
    for p in wall_g.data.polygons:
        p.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.67, depth=0.44, location=(1.06, 0.0, 0.28))
    wg = bpy.context.active_object
    wg.data.materials.append(mat_water)

    # Pulsierende Wechselfeld-Ringe auf BEIDEN Seiten
    rings_l, rings_r = [], []
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.48, minor_radius=0.016, location=(-1.06, 0.0, -0.18 + i * 0.16))
        rl = bpy.context.active_object
        rl.data.materials.append(mat_field)
        rings_l.append(rl)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.48, minor_radius=0.016, location=(1.06, 0.0, -0.18 + i * 0.16))
        rr = bpy.context.active_object
        rr.data.materials.append(mat_field)
        rings_r.append(rr)

    # Rotierende Wirbelstrom-Ringe NUR im Stahlboden!
    eddy_rings = []
    for i in range(2):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.28 + i * 0.24, minor_radius=0.022, location=(-1.06, 0.0, 0.12))
        er = bpy.context.active_object
        er.data.materials.append(mat_eddy)
        eddy_rings.append(er)

    # Siedeperlen im Stahltopf
    rng = random.Random(3)
    bubbles = []
    for i in range(18):
        r = rng.uniform(0.08, 0.56)
        ang = rng.uniform(0, 2 * math.pi)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=rng.uniform(0.025, 0.05), location=(-1.06 + r * math.cos(ang), r * math.sin(ang), 0.15))
        b = bpy.context.active_object
        b.data.materials.append(mat_water)
        bubbles.append((b, rng.uniform(0, 1)))

    # Licht-Setup
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -3.4, 3.6))
    k = bpy.context.active_object
    k.data.energy = 260.0
    k.data.color = (1.0, 0.92, 0.80)
    k.data.size = 2.8
    k.rotation_euler = (math.radians(48), 0.0, math.radians(-28))

    bpy.ops.object.light_add(type="AREA", location=(3.4, -2.0, 2.8))
    fl = bpy.context.active_object
    fl.data.energy = 140.0
    fl.data.color = (0.76, 0.89, 1.0)
    fl.data.size = 3.0
    fl.rotation_euler = (math.radians(58), 0.0, math.radians(48))

    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.2, 1.9))
    st = bpy.context.active_object
    st.data.energy = 110.0
    st.data.color = (1.0, 0.78, 0.50)
    st.data.shape = "RECTANGLE"
    st.data.size = 6.0
    st.data.size_y = 0.14
    st.rotation_euler = (math.radians(15), 0.0, 0.0)

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    hot_bsdf = mat_hot_base.node_tree.nodes.get("Principled BSDF")
    eddy_bsdf = mat_eddy.node_tree.nodes.get("Principled BSDF")

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        # 1. Glaskeramik fährt elegant zurück (F28..68) -> Freilegung beider Kupferspulen!
        u_open = smoothstep((f - 28) / 40.0)
        glass_plate.location.y = 1.65 * u_open
        glass_plate.keyframe_insert("location", index=1, frame=f)

        # 2. Wärme & Wirbelströme bauen sich ab F52 auf (nur im Stahltopf!)
        heat = smoothstep((f - 52) / 68.0)
        hot_bsdf.inputs["Emission Strength"].default_value = 5.2 * heat
        hot_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        eddy_bsdf.inputs["Emission Strength"].default_value = 6.0 * heat
        eddy_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

        for i, er in enumerate(eddy_rings):
            s = max(0.01, heat * (0.90 + 0.14 * math.sin(t * 10.0 + i * 1.4)))
            er.scale = (s, s, 1.0)
            er.keyframe_insert("scale", frame=f)

        # 3. Pulsierende Feldwellen auf BEIDEN Seiten
        for i, (rl, rr) in enumerate(zip(rings_l, rings_r)):
            ph = (t * 2.2 + i * 0.33) % 1.0
            z = -0.22 + 1.05 * ph
            s = 0.72 + 0.32 * math.sin(ph * math.pi)
            rl.location.z = z
            rr.location.z = z
            rl.scale = (s, s, 1.0)
            rr.scale = (s, s, 1.0)
            rl.keyframe_insert("location", index=2, frame=f)
            rr.keyframe_insert("location", index=2, frame=f)
            rl.keyframe_insert("scale", frame=f)
            rr.keyframe_insert("scale", frame=f)

        # 4. Siedeperlen steigen im Stahltopf auf
        for b, off in bubbles:
            if heat < 0.2:
                b.scale = (0.001, 0.001, 0.001)
            else:
                ph = (t * 1.35 + off) % 1.0
                b.location.z = 0.16 + 0.85 * ph
                sv = heat * math.sin(ph * math.pi)
                b.scale = (max(0.001, sv), max(0.001, sv), max(0.001, sv))
            b.keyframe_insert("location", index=2, frame=f)
            b.keyframe_insert("scale", frame=f)

        # 5. Dynamische Szenenregie-Kamera (Establishing -> Runter in Schnitt -> Hoch auf Vergleich!)
        u_in = smoothstep((f - 22) / 56.0)
        u_out = smoothstep((f - 110) / 52.0)
        cx = 0.25 * (1.0 - u_in) - 0.55 * u_in + 0.55 * u_out
        cy = -7.6 + 2.3 * u_in - 1.9 * u_out
        cz = 2.05 - 0.95 * u_in + 0.65 * u_out
        tx = -0.35 * u_in + 0.35 * u_out
        tz = 0.25 - 0.22 * u_in + 0.18 * u_out
        aim_cam(cam, (cx, cy, cz), (tx, 0.0, tz), 35.0 + 9.0 * u_in - 7.0 * u_out)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    build_scene(args.width, args.height, args.frames)
    sc = bpy.context.scene
    for f in range(1, args.frames + 1):
        sc.frame_set(f)
        sc.render.filepath = str(frames_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print(f"PROBE_A_DONE: {frames_dir}")


if __name__ == "__main__":
    main()
