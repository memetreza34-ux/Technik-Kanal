"""P2 (Phase 03): Induktionskochfeld – Technischer Direktvergleich (Stahl vs. Glas).

Dunkles, klares Küchen-/Labor-Studio: zwei identische Induktionszonen auf schwarzer Glaskeramik.
Unter beiden arbeitet eine identische Kupferspule mit Wechselfeld.
  - Oben (bzw. links): ferromagnetischer **Stahltopf** -> rote Wirbelströme, glühender Boden, Dampf!
  - Unten (bzw. rechts): nicht-magnetischer **Glastopf** -> Feldlinien laufen wirkungslos durch, Boden bleibt kühl (blau)!

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03-prototypes/p2_induction_compare.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03-prototypes/p2
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=150)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def make_mat(name, color, metallic=0.0, roughness=0.35, alpha=1.0, emission=None, em_strength=0.0, transmission=0.0):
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


def add_coil(name_prefix: str, cx: float, cy: float, cz: float, mat_copper):
    for i in range(4):
        rad = 0.22 + i * 0.14
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.032, location=(cx, cy, cz))
        o = bpy.context.active_object
        o.name = f"{name_prefix}_turn_{i}"
        o.data.materials.append(mat_copper)


def add_pot(name_prefix: str, cx: float, cy: float, cz: float, mat_wall, mat_bottom):
    # Topfboden
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.78, depth=0.10, location=(cx, cy, cz + 0.05))
    bot = bpy.context.active_object
    bot.name = f"{name_prefix}_bottom"
    bot.data.materials.append(mat_bottom)
    # Topfwand (aufgeschnitten/hohl als offener Ring)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.78, depth=0.72, end_fill_type="NOTHING", location=(cx, cy, cz + 0.44))
    wall = bpy.context.active_object
    wall.name = f"{name_prefix}_wall"
    sol = wall.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.06
    wall.data.materials.append(mat_wall)
    # Randwulst
    bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.038, location=(cx, cy, cz + 0.80))
    rim = bpy.context.active_object
    rim.name = f"{name_prefix}_rim"
    rim.data.materials.append(mat_wall)
    return bot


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

    world = bpy.data.worlds.new("LabWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.05, 0.07, 0.10, 1.0)
    bg.inputs["Strength"].default_value = 0.75

    mat_glass_plate = make_mat("CooktopGlass", (0.05, 0.06, 0.08), metallic=0.1, roughness=0.08, alpha=0.42, transmission=0.35)
    mat_copper = make_mat("CopperCoil", (0.86, 0.40, 0.14), metallic=0.95, roughness=0.22)
    mat_steel = make_mat("SteelPot", (0.64, 0.68, 0.72), metallic=0.94, roughness=0.28)
    mat_steel_bot = make_mat("SteelBottom", (0.42, 0.44, 0.48), metallic=0.9, roughness=0.32, emission=(1.0, 0.25, 0.04), em_strength=0.0)
    mat_glass_pot = make_mat("GlassPot", (0.76, 0.90, 0.98), roughness=0.08, alpha=0.38, transmission=0.72)
    mat_glass_bot = make_mat("GlassBottom", (0.28, 0.60, 0.92), roughness=0.15, alpha=0.58, emission=(0.14, 0.52, 0.96), em_strength=0.2)
    mat_field = make_mat("MagField", (0.14, 0.84, 0.92), roughness=0.2, emission=(0.14, 0.88, 0.95), em_strength=2.4)
    mat_eddy = make_mat("EddyCurrent", (1.0, 0.34, 0.08), roughness=0.2, emission=(1.0, 0.36, 0.06), em_strength=0.0)
    mat_steam = make_mat("Steam", (0.94, 0.96, 0.99), roughness=0.9, alpha=0.45)

    # Glaskeramik-Platte (transparent aufgeschnitten für Sicht auf beide Spulen!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    plate = bpy.context.active_object
    plate.scale = (5.0, 2.5, 0.10)
    bpy.ops.object.transform_apply(scale=True)
    plate.data.materials.append(mat_glass_plate)

    # Links: Stahltopf (x=-1.18) | Rechts: Glastopf (x=+1.18)
    add_coil("coil_l", -1.18, 0.0, -0.34, mat_copper)
    add_coil("coil_r", 1.18, 0.0, -0.34, mat_copper)

    add_pot("pot_steel", -1.18, 0.0, 0.08, mat_steel, mat_steel_bot)
    add_pot("pot_glass", 1.18, 0.0, 0.08, mat_glass_pot, mat_glass_bot)

    # Aufsteigende Magnetfeld-Ringe auf BEIDEN Seiten
    rings_l, rings_r = [], []
    for i in range(4):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.52, minor_radius=0.018, location=(-1.18, 0.0, -0.20 + i * 0.22))
        rl = bpy.context.active_object
        rl.data.materials.append(mat_field)
        rings_l.append(rl)

        bpy.ops.mesh.primitive_torus_add(major_radius=0.52, minor_radius=0.018, location=(1.18, 0.0, -0.20 + i * 0.22))
        rr = bpy.context.active_object
        rr.data.materials.append(mat_field)
        rings_r.append(rr)

    # Wirbelströme nur im ferromagnetischen Stahltopfboden!
    eddy_rings = []
    for i in range(2):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.28 + i * 0.24, minor_radius=0.025, location=(-1.18, 0.0, 0.16))
        er = bpy.context.active_object
        er.data.materials.append(mat_eddy)
        eddy_rings.append(er)

    # Aufsteigende Dampf-/Wärmekugeln nur über dem Stahltopf
    puffs = []
    for i in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.14, location=(-1.18 + (i - 2) * 0.18, (i % 2 - 0.5) * 0.25, 0.95))
        pf = bpy.context.active_object
        pf.data.materials.append(mat_steam)
        puffs.append(pf)

    # Beleuchtung
    bpy.ops.object.light_add(type="AREA", location=(-3.0, -4.0, 4.2))
    k = bpy.context.active_object
    k.data.energy = 210.0
    k.data.color = (1.0, 0.96, 0.90)
    k.data.size = 3.8
    k.rotation_euler = (math.radians(52), 0.0, math.radians(-30))

    bpy.ops.object.light_add(type="AREA", location=(3.2, -3.0, 3.6))
    rim = bpy.context.active_object
    rim.data.energy = 140.0
    rim.data.color = (0.72, 0.88, 1.0)
    rim.data.size = 3.2
    rim.rotation_euler = (math.radians(58), 0.0, math.radians(38))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40.0
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.0, -8.2, 2.55)
    cam.rotation_euler = (math.radians(73.0), 0.0, 0.0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    steel_bsdf = mat_steel_bot.node_tree.nodes.get("Principled BSDF")
    eddy_bsdf = mat_eddy.node_tree.nodes.get("Principled BSDF")

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        heat = smoothstep((f - 28) / 92.0)

        # Identische Wechselfeld-Pulse auf beiden Seiten
        for i, (rl, rr) in enumerate(zip(rings_l, rings_r)):
            ph = (t * 2.2 + i * 0.25) % 1.0
            z = -0.32 + 1.38 * ph
            rl.location.z = z
            rr.location.z = z
            s = 0.72 + 0.35 * math.sin(ph * math.pi)
            rl.scale = (s, s, 1.0)
            rr.scale = (s, s, 1.0)
            rl.keyframe_insert("location", index=2, frame=f)
            rr.keyframe_insert("location", index=2, frame=f)
            rl.keyframe_insert("scale", frame=f)
            rr.keyframe_insert("scale", frame=f)

        # Wirbelströme + Glühen nur im Stahltopf
        steel_bsdf.inputs["Emission Strength"].default_value = 5.2 * heat
        steel_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        eddy_bsdf.inputs["Emission Strength"].default_value = 6.5 * heat
        eddy_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        for i, er in enumerate(eddy_rings):
            s = max(0.01, heat * (0.9 + 0.14 * math.sin(t * 9.0 + i * 1.5)))
            er.scale = (s, s, 1.0)
            er.keyframe_insert("scale", frame=f)

        # Dampf steigt über Stahltopf auf
        for i, pf in enumerate(puffs):
            if heat < 0.15:
                pf.scale = (0.001, 0.001, 0.001)
            else:
                ph = (t * 0.85 + i * 0.2) % 1.0
                pf.location.z = 0.78 + 1.65 * ph
                sv = heat * math.sin(ph * math.pi) * (0.85 + 0.7 * ph)
                pf.scale = (max(0.001, sv), max(0.001, sv), max(0.001, sv))
            pf.keyframe_insert("location", index=2, frame=f)
            pf.keyframe_insert("scale", frame=f)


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
    print(f"P2_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
