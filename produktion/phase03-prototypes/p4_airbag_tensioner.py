"""P4 (Phase 03): Airbag und Gurtstraffer – Filmische 3D-Zeitlupe in kausaler Reihenfolge.

Tiefes Crashtest-/Werkstatt-Graphit mit gerichtetem Kantenlicht:
  1. Fahrzeugsitz, Bodenblech, Lenksäule + Lenkrad-Nabe, Sicherheitsgurt + Gurtrolle
  2. Stilisierter Dummy-Oberkörper mit Kopf (gelenkig über Hüft-Pivot)
  3. Kausaler Ablauf:
     - F10–35: Aufprall-Verzögerung -> Oberkörper kippt leicht vor
     - F22–48: **Gurtstraffer** zündet & zieht Gurtband straff zurück (orange Impuls-LED an B-Säule)
     - F38–78: **Airbag** entfaltet sich schnell aus der Lenkrad-Nabe
     - F68–118: Oberkörper wird weich vom Airbag abgefangen (Kompression!)

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03-prototypes/p4_airbag_tensioner.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03-prototypes/p4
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


def make_mat(name, color, metallic=0.0, roughness=0.45, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def add_box(name, size, loc, mat, bevel=0.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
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

    world = bpy.data.worlds.new("CrashLab")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.07, 0.08, 0.10, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    mat_floor = make_mat("Floor", (0.14, 0.15, 0.18), roughness=0.72)
    mat_seat = make_mat("Seat", (0.18, 0.20, 0.24), roughness=0.68)
    mat_steel = make_mat("Steel", (0.62, 0.65, 0.70), metallic=0.92, roughness=0.30)
    mat_dummy = make_mat("Dummy", (0.86, 0.68, 0.18), roughness=0.38)
    mat_joint = make_mat("DummyJoint", (0.12, 0.13, 0.15), roughness=0.45)
    mat_belt = make_mat("Seatbelt", (0.10, 0.11, 0.13), roughness=0.80)
    mat_airbag = make_mat("Airbag", (0.94, 0.93, 0.90), roughness=0.78)
    mat_trigger = make_mat("Trigger", (1.0, 0.36, 0.08), roughness=0.25, emission=(1.0, 0.38, 0.06), em_strength=0.0)

    # Fahrzeug-Boden & angedeutete B-Säule
    add_box("car_floor", (7.2, 2.8, 0.18), (0.0, 0.0, -1.25), mat_floor, bevel=0.02)
    add_box("b_pillar", (0.28, 0.36, 3.2), (-1.55, 0.55, 0.35), mat_steel, bevel=0.02)

    # Sitzfläche & Lehne
    add_box("seat_base", (1.25, 0.95, 0.26), (-0.72, 0.0, -0.68), mat_seat, bevel=0.04)
    add_box("seat_back", (0.26, 0.95, 1.55), (-1.28, 0.0, 0.12), mat_seat, bevel=0.04, rot=(0.0, math.radians(-12), 0.0))

    # Gurtstraffer-Trommel an der B-Säule + Zünd-Indikator
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.22, depth=0.30, location=(-1.55, 0.55, -0.65), rotation=(math.pi / 2, 0.0, 0.0))
    reel = bpy.context.active_object
    reel.name = "pretensioner_reel"
    reel.data.materials.append(mat_steel)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(-1.55, 0.32, -0.65))
    trig_led = bpy.context.active_object
    trig_led.name = "pretensioner_pulse"
    trig_led.data.materials.append(mat_trigger)

    # Lenksäule & Lenkrad rechts (+X)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.09, depth=1.65, location=(1.55, 0.0, 0.35), rotation=(0.0, math.radians(68), 0.0))
    col = bpy.context.active_object
    col.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.44, minor_radius=0.055, location=(0.95, 0.0, 0.62), rotation=(0.0, math.radians(68), 0.0))
    wheel = bpy.context.active_object
    wheel.data.materials.append(mat_joint)

    # Aufblasbarer Airbag aus der Lenkrad-Nabe
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.62, location=(0.76, 0.0, 0.64))
    airbag = bpy.context.active_object
    airbag.name = "airbag_bag"
    airbag.scale = (0.02, 0.02, 0.02)
    airbag.data.materials.append(mat_airbag)

    # Stilisierter Dummy-Oberkörper + Kopf über Hüft-Pivot
    hip = bpy.data.objects.new("dummy_hip", None)
    hip.location = (-0.82, 0.0, -0.45)
    sc.collection.objects.link(hip)

    torso = add_box("dummy_torso", (0.50, 0.64, 1.05), (0.0, 0.0, 0.58), mat_dummy, bevel=0.08)
    torso.parent = hip
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=0.28, location=(0.04, 0.0, 1.38))
    head = bpy.context.active_object
    head.name = "dummy_head"
    head.data.materials.append(mat_dummy)
    head.parent = hip
    # Kontrast-Gelenkpunkt an der Hüfte
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0.0, -0.34, 0.02))
    j_hip = bpy.context.active_object
    j_hip.data.materials.append(mat_joint)
    j_hip.parent = hip

    # Diagonal-Sicherheitsgurt (bewegt sich straff mit dem Oberkörper)
    belt = add_box("seatbelt_strap", (0.06, 0.14, 1.55), (-0.42, -0.35, 0.35), mat_belt, bevel=0.01, rot=(0.0, math.radians(32), 0.0))

    # Filmische Crashtest-Beleuchtung
    bpy.ops.object.light_add(type="AREA", location=(-1.8, -4.8, 3.8))
    k = bpy.context.active_object
    k.data.energy = 260.0
    k.data.color = (1.0, 0.96, 0.90)
    k.data.size = 4.0
    k.rotation_euler = (math.radians(52), 0.0, math.radians(-18))

    bpy.ops.object.light_add(type="AREA", location=(2.6, -2.8, 3.0))
    rim = bpy.context.active_object
    rim.data.energy = 175.0
    rim.data.color = (0.76, 0.88, 1.0)
    rim.data.size = 3.4
    rim.rotation_euler = (math.radians(60), 0.0, math.radians(38))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40.0
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (-0.15, -7.8, 0.45)
    cam.rotation_euler = (math.radians(88.0), 0.0, math.radians(-1.0))
    sc.collection.objects.link(cam)
    sc.camera = cam

    trig_bsdf = mat_trigger.node_tree.nodes.get("Principled BSDF")

    for f in range(1, total_frames + 1):
        # 1. Aufprall-Vorverlagerung (F12..56), danach Abfangen & leichtes Zurückfedern (F68..122)
        u_fwd = smoothstep((f - 12) / 48.0)
        u_back = smoothstep((f - 68) / 42.0)
        lean_deg = -6.0 + 36.0 * u_fwd - 14.0 * u_back
        hip.rotation_euler.y = math.radians(lean_deg)
        hip.keyframe_insert("rotation_euler", index=1, frame=f)

        # 2. Gurtstraffer zündet zuerst (F20..46): Rolle dreht, Puls leuchtet, Gurt strafft sich!
        u_ten = smoothstep((f - 20) / 26.0)
        reel.rotation_euler.y = math.radians(-180.0 * u_ten)
        reel.keyframe_insert("rotation_euler", index=1, frame=f)
        pulse_val = 9.0 * smoothstep((f - 18) / 6.0) * (1.0 - smoothstep((f - 36) / 14.0))
        trig_bsdf.inputs["Emission Strength"].default_value = pulse_val
        trig_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        belt.location.x = -0.62 + 0.14 * u_fwd - 0.12 * u_ten
        belt.rotation_euler.y = math.radians(26.0 + 18.0 * u_fwd - 12.0 * u_ten)
        belt.keyframe_insert("location", index=0, frame=f)
        belt.keyframe_insert("rotation_euler", index=1, frame=f)

        # 3. Airbag entfaltet sich rasant (F36..68) und gibt beim Dummy-Aufprall leicht nach (F68..108)
        u_bag = smoothstep((f - 36) / 28.0)
        u_comp = smoothstep((f - 66) / 22.0) * (1.0 - 0.55 * u_back)
        sx = max(0.02, 0.92 * u_bag * (1.0 - 0.24 * u_comp))
        sy = max(0.02, 0.88 * u_bag * (1.0 + 0.10 * u_comp))
        sz = max(0.02, 0.98 * u_bag * (1.0 + 0.10 * u_comp))
        airbag.scale = (sx, sy, sz)
        airbag.location.x = 0.88 - 0.52 * u_bag
        airbag.keyframe_insert("scale", frame=f)
        airbag.keyframe_insert("location", index=0, frame=f)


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
    print(f"P4_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
