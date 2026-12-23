"""P5 (Phase 03): WLAN in einer hellen Wohnungs-Isometrie (Blender 3D + Manim-Hybrid).

Zeigt ein offenes 3D-Miniaturzimmer: Boden, Beton-Trennwand, Router mit zwei Antennen,
Schreibtisch/Laptop links, Sofa + Smartphone hinter der Wand rechts.
Konzentrische Funkwellen breiten sich aus und werden an der Wand sichtbar gedämpft!
Darüber kommt per `compose.py` ein transparentes Manim-Overlay (`p5_manim_wifi.py`).

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03-prototypes/p5_wifi_home.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03-prototypes/p5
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


def make_mat(name, color, metallic=0.0, roughness=0.55, emission=None, em_strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def add_box(name, size, loc, mat, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(mat)
    return o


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

    world = bpy.data.worlds.new("HomeIso")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.87, 0.89, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.92

    mat_floor = make_mat("WoodFloor", (0.72, 0.58, 0.42), roughness=0.62)
    mat_wall = make_mat("ConcreteWall", (0.74, 0.76, 0.79), roughness=0.80)
    mat_router = make_mat("RouterBody", (0.14, 0.16, 0.20), roughness=0.35)
    mat_sofa = make_mat("Sofa", (0.28, 0.42, 0.56), roughness=0.85)
    mat_desk = make_mat("Desk", (0.84, 0.82, 0.78), roughness=0.52)
    mat_wave_strong = make_mat("WaveStrong", (0.04, 0.68, 0.64), roughness=0.2, emission=(0.06, 0.78, 0.72), em_strength=2.4)
    mat_wave_weak = make_mat("WaveWeak", (0.88, 0.48, 0.12), roughness=0.2, emission=(0.94, 0.48, 0.12), em_strength=1.4, alpha=0.55)

    # Offene Miniatur-Wohnung (Boden + Beton-Trennwand)
    add_box("floor", (6.2, 3.6, 0.16), (0.0, 0.0, -0.08), mat_floor, bevel=0.03)
    add_box("wall_center", (0.28, 3.6, 2.35), (0.35, 0.0, 1.18), mat_wall, bevel=0.02)

    # Router links (mit 2 Antennen)
    add_box("desk", (1.2, 0.85, 0.72), (-1.85, 0.2, 0.36), mat_desk, bevel=0.02)
    add_box("router", (0.62, 0.36, 0.12), (-1.75, 0.2, 0.78), mat_router, bevel=0.02)
    for sx in (-1.96, -1.54):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.026, depth=0.52, location=(sx, 0.26, 1.08))
        ant = bpy.context.active_object
        ant.data.materials.append(mat_router)

    # Sofa + Smartphone rechts hinter der Betonwand
    add_box("sofa_base", (1.65, 0.95, 0.42), (1.85, 0.25, 0.21), mat_sofa, bevel=0.04)
    add_box("sofa_back", (1.65, 0.26, 0.82), (1.85, 0.62, 0.56), mat_sofa, bevel=0.04)
    add_box("phone", (0.24, 0.42, 0.04), (1.55, -0.05, 0.46), mat_router, bevel=0.01)

    # Starke Funkwellen-Ringe links vom Router
    strong_rings = []
    for i in range(4):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.024, location=(-1.75, 0.2, 1.02))
        r = bpy.context.active_object
        r.data.materials.append(mat_wave_strong)
        strong_rings.append(r)

    # Gedämpfte Wellen rechts hinter der Wand
    weak_rings = []
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.018, location=(0.65, 0.2, 1.02))
        r = bpy.context.active_object
        r.data.materials.append(mat_wave_weak)
        weak_rings.append(r)

    bpy.ops.object.light_add(type="AREA", location=(-2.5, -4.5, 5.2))
    k = bpy.context.active_object
    k.data.energy = 260.0
    k.data.color = (1.0, 0.98, 0.94)
    k.data.size = 4.6
    k.rotation_euler = (math.radians(48), 0.0, math.radians(-24))

    bpy.ops.object.light_add(type="AREA", location=(3.4, -2.8, 3.8))
    fl = bpy.context.active_object
    fl.data.energy = 110.0
    fl.data.color = (0.85, 0.92, 1.0)
    fl.data.size = 3.5
    fl.rotation_euler = (math.radians(56), 0.0, math.radians(36))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40.0
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.0, -9.8, 4.8)
    cam.rotation_euler = (math.radians(63.0), 0.0, 0.0)
    sc.collection.objects.link(cam)
    sc.camera = cam

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        for i, r in enumerate(strong_rings):
            ph = (t * 0.95 + i * 0.25) % 1.0
            s = 0.25 + 3.65 * ph
            r.scale = (s, s, 0.8)
            r.keyframe_insert("scale", frame=f)

        for i, r in enumerate(weak_rings):
            ph = (t * 0.95 + i * 0.33 + 0.12) % 1.0
            s = 0.35 + 2.45 * ph
            r.scale = (s, s, 0.65)
            r.location.x = 0.55 + 1.35 * ph
            r.keyframe_insert("scale", frame=f)
            r.keyframe_insert("location", index=0, frame=f)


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
    print(f"P5_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
