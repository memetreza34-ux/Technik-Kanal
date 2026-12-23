"""P3 (Phase 03): Tiefseekabel – Miniaturwelt, Skalensprung & teleskopischer Querschnitt.

Ruhige blaue Tiefsee-Stimmung: Meeresoberfläche + Meeresgrund + aufgeschnittenes Tiefseekabel
mit 5 deutlich getrennten Schutzschichten:
  1. Schwarzer PE-Außenmantel
  2. Verzinkte Stahldraht-Bewehrung (12 Einzeldrähte)
  3. Kupfer-Stromleiter-Rohr
  4. Gel-/Polycarbonat-Isolationshülle
  5. 6 Glasfaserbündel im Kern mit laufendem Cyan-Daten-Lichtpuls!

Die Schichten ziehen sich teleskopisch auseinander während die Kamera weich näher taucht.

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03-prototypes/p3_subsea_cable.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03-prototypes/p3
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


def make_mat(name, color, metallic=0.0, roughness=0.4, alpha=1.0, emission=None, em_strength=0.0):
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


def add_cyl_x(name, radius, length, x_center, mat, segs=48, hollow_thick=0.0):
    fill = "NOTHING" if hollow_thick > 0 else "NGON"
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=segs, radius=radius, depth=length,
        end_fill_type=fill, location=(x_center, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0)
    )
    o = bpy.context.active_object
    o.name = name
    if hollow_thick > 0:
        sol = o.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = hollow_thick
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

    world = bpy.data.worlds.new("OceanWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.02, 0.09, 0.17, 1.0)
    bg.inputs["Strength"].default_value = 1.05

    mat_sand = make_mat("Seabed", (0.12, 0.18, 0.24), roughness=0.92)
    mat_pe = make_mat("PEJacket", (0.06, 0.07, 0.09), roughness=0.45)
    mat_steel = make_mat("ArmorSteel", (0.68, 0.72, 0.76), metallic=0.95, roughness=0.28)
    mat_copper = make_mat("CopperTube", (0.85, 0.41, 0.16), metallic=0.96, roughness=0.24)
    mat_gel = make_mat("GelCore", (0.94, 0.78, 0.24), roughness=0.28, alpha=0.88)
    mat_fiber = make_mat("FiberStrand", (0.16, 0.88, 0.96), roughness=0.14, emission=(0.18, 0.92, 1.0), em_strength=1.2)
    mat_pulse = make_mat("DataPulse", (0.88, 1.0, 1.0), roughness=0.1, emission=(0.65, 1.0, 1.0), em_strength=11.0)
    mat_surface = make_mat("OceanSurface", (0.10, 0.42, 0.62), roughness=0.18, alpha=0.42)

    # Meeresgrund + obere Wasserschicht (räumliche Miniatur-Referenz)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -1.65))
    bed = bpy.context.active_object
    bed.scale = (16.0, 12.0, 0.30)
    bpy.ops.object.transform_apply(scale=True)
    bed.data.materials.append(mat_sand)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 3.6))
    surf = bpy.context.active_object
    surf.scale = (18.0, 12.0, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    surf.data.materials.append(mat_surface)

    # Schicht 1: Schwarzer PE-Außenmantel
    pe_layer = add_cyl_x("layer_pe", 0.72, 3.2, -1.1, mat_pe, segs=48, hollow_thick=0.11)

    # Schicht 2: Verzinkte Stahldraht-Bewehrung (12 Drähte als eigenes Parent-Objekt)
    armor_root = bpy.data.objects.new("armor_root", None)
    armor_root.location = (-0.55, 0.0, 0.0)
    sc.collection.objects.link(armor_root)
    for i in range(12):
        ang = i * (2.0 * math.pi / 12.0)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=16, radius=0.075, depth=3.2,
            location=(0.0, 0.52 * math.cos(ang), 0.52 * math.sin(ang)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        w = bpy.context.active_object
        w.data.materials.append(mat_steel)
        w.parent = armor_root

    # Schicht 3: Kupfer-Stromleiter-Rohr
    cu_layer = add_cyl_x("layer_copper", 0.38, 3.2, -0.05, mat_copper, segs=40, hollow_thick=0.07)

    # Schicht 4: Gel-/Polycarbonat-Schutzrohr
    gel_layer = add_cyl_x("layer_gel", 0.25, 3.2, 0.45, mat_gel, segs=36, hollow_thick=0.06)

    # Schicht 5: 6 Glasfaserbündel im Kern
    fiber_root = bpy.data.objects.new("fiber_root", None)
    fiber_root.location = (0.95, 0.0, 0.0)
    sc.collection.objects.link(fiber_root)
    for i in range(6):
        ang = i * (2.0 * math.pi / 6.0)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=0.036, depth=3.3,
            location=(0.0, 0.11 * math.cos(ang), 0.11 * math.sin(ang)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        fb = bpy.context.active_object
        fb.data.materials.append(mat_fiber)
        fb.parent = fiber_root

    # Laufender Lichtpuls durch die Glasfaser
    pulses = []
    for i in range(2):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.085, location=(0.0, 0.0, 0.0))
        pl = bpy.context.active_object
        pl.data.materials.append(mat_pulse)
        pulses.append(pl)

    # Beleuchtung (kühles Unterwasser-Key + warmes Kantenlicht auf Kupfer)
    bpy.ops.object.light_add(type="AREA", location=(2.6, -4.0, 3.4))
    k = bpy.context.active_object
    k.data.energy = 260.0
    k.data.color = (0.86, 0.96, 1.0)
    k.data.size = 4.2
    k.rotation_euler = (math.radians(52), 0.0, math.radians(32))

    bpy.ops.object.light_add(type="AREA", location=(-3.2, -2.6, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 150.0
    rim.data.color = (1.0, 0.90, 0.72)
    rim.data.size = 3.0
    rim.rotation_euler = (math.radians(66), 0.0, math.radians(-42))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        # Teleskopische Freilegung der 5 Schutzschichten
        u_pe = smoothstep((f - 14) / 36.0)
        u_ar = smoothstep((f - 28) / 36.0)
        u_cu = smoothstep((f - 42) / 36.0)
        u_gl = smoothstep((f - 54) / 36.0)

        pe_layer.location.x = -0.60 - 1.55 * u_pe
        armor_root.location.x = -0.55 - 0.85 * u_ar
        cu_layer.location.x = -0.40 - 0.15 * u_cu
        gel_layer.location.x = -0.20 + 0.55 * u_gl
        fiber_root.location.x = 0.05 + 1.15 * u_gl

        pe_layer.keyframe_insert("location", index=0, frame=f)
        armor_root.keyframe_insert("location", index=0, frame=f)
        cu_layer.keyframe_insert("location", index=0, frame=f)
        gel_layer.keyframe_insert("location", index=0, frame=f)
        fiber_root.keyframe_insert("location", index=0, frame=f)

        # Sanfte Skalensprung-Kamerafahrt (Ozean -> Kabel-Querschnitt)
        u_cam = smoothstep((f - 1) / 115.0)
        cam.location = (2.1 - 0.35 * u_cam, -8.8 + 3.2 * u_cam, 2.4 - 1.35 * u_cam)
        cam.rotation_euler = (math.radians(74.0 + 9.0 * u_cam), 0.0, math.radians(14.0 - 2.0 * u_cam))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

        # Daten-Lichtpulse schießen nach Freilegung durch die Glasfaser
        for i, pl in enumerate(pulses):
            ph = (t * 1.4 + i * 0.5) % 1.0
            pl.location.x = -0.2 + 2.85 * ph
            s = max(0.001, u_gl * (0.85 + 0.35 * math.sin(ph * math.pi)))
            pl.scale = (s * 1.6, s, s)
            pl.keyframe_insert("location", index=0, frame=f)
            pl.keyframe_insert("scale", frame=f)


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
    print(f"P3_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
