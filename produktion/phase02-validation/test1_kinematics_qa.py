"""Test 1 (Phase 02): Artikulierte Mechanik + Live-Geometrie- & Kinematik-Prüfung (`geometry_qa.py`).

Rendert 2,0 s (60 Frames, 30 fps, 540x960) einer klaren Spule→Anker→Klinke→Kontaktarm-Kette
in hellem Studio-Licht (EEVEE) und schreibt einen geprüften JSON-Bericht.
Zudem optional Modus `--world schema` für Test 3 (zweite visuelle Welt derselben Mechanik).

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase02-validation/test1_kinematics_qa.py -- --world bright --out-dir /Volumes/T7/Technik-Ausgaben/phase02-validation/test1
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_LIB = REPO_ROOT / "blender-lib"
if str(BLENDER_LIB) not in sys.path:
    sys.path.insert(0, str(BLENDER_LIB))

import geometry_qa as gqa  # noqa: E402


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--world", choices=("bright", "schema"), default="bright")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=60)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, color, metallic: float = 0.0, roughness: float = 0.4, emission=None, emission_strength: float = 0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def add_box(name: str, size, loc, mat, bevel: float = 0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    obj.data.materials.append(mat)
    return obj


def add_cyl(name: str, radius: float, depth: float, loc, rot, mat, segs: int = 32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def build_scene(world_mode: str, width: int, height: int, total_frames: int):
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = total_frames
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    # AgX Farbmanagement
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.0

    # Welt-spezifische Palette & Lichtstimmung
    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")

    if world_mode == "bright":
        bg.inputs["Color"].default_value = (0.72, 0.76, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 0.72
        mat_base = make_mat("Base", (0.58, 0.62, 0.68), metallic=0.0, roughness=0.68)
        mat_steel = make_mat("Steel", (0.36, 0.40, 0.46), metallic=0.92, roughness=0.26)
        mat_brass = make_mat("Brass", (0.78, 0.58, 0.16), metallic=0.95, roughness=0.24)
        mat_copper = make_mat("Copper", (0.74, 0.30, 0.10), metallic=0.95, roughness=0.26)
        mat_latch = make_mat("Latch", (0.14, 0.17, 0.22), metallic=0.72, roughness=0.34)
        mat_silver = make_mat("Silver", (0.95, 0.96, 0.98), metallic=0.98, roughness=0.14)
        mat_accent = make_mat("Accent", (0.86, 0.28, 0.08), metallic=0.1, roughness=0.36)
        key_col, key_e = (1.0, 0.97, 0.92), 145.0
        rim_col, rim_e = (0.78, 0.88, 1.0), 65.0
    else:
        # Stilisierte technische Kontrastwelt (Schema)
        bg.inputs["Color"].default_value = (0.04, 0.06, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.85
        mat_base = make_mat("Base", (0.09, 0.12, 0.16), metallic=0.15, roughness=0.55)
        mat_steel = make_mat("Steel", (0.34, 0.42, 0.52), metallic=0.85, roughness=0.32)
        mat_brass = make_mat("Brass", (0.95, 0.76, 0.22), metallic=0.85, roughness=0.24, emission=(0.95, 0.72, 0.18), emission_strength=0.45)
        mat_copper = make_mat("Copper", (0.14, 0.84, 0.74), metallic=0.4, roughness=0.26, emission=(0.18, 0.88, 0.76), emission_strength=0.95)
        mat_latch = make_mat("Latch", (0.22, 0.28, 0.36), metallic=0.7, roughness=0.34)
        mat_silver = make_mat("Silver", (1.0, 0.88, 0.42), metallic=0.9, roughness=0.16, emission=(1.0, 0.82, 0.25), emission_strength=1.4)
        mat_accent = make_mat("Accent", (0.98, 0.45, 0.16), metallic=0.2, roughness=0.30, emission=(1.0, 0.42, 0.12), emission_strength=1.2)
        key_col, key_e = (0.88, 0.96, 1.0), 110.0
        rim_col, rim_e = (0.20, 0.90, 0.82), 85.0

    # Bodenplatte / Rückwand als ruhiger Anker
    add_box("plate_back", (5.6, 0.25, 7.6), (0.0, 1.35, 0.0), mat_base, bevel=0.05)

    # Spulenkörper (Kupferwicklung)
    coil = add_cyl("coil_body", radius=0.58, depth=1.50, loc=(-1.35, 0.0, 0.15), rot=(0.0, math.pi / 2, 0.0), mat=mat_copper, segs=40)
    add_cyl("coil_flange_l", radius=0.72, depth=0.10, loc=(-2.08, 0.0, 0.15), rot=(0.0, math.pi / 2, 0.0), mat=mat_brass, segs=40)
    add_cyl("coil_flange_r", radius=0.72, depth=0.10, loc=(-0.62, 0.0, 0.15), rot=(0.0, math.pi / 2, 0.0), mat=mat_brass, segs=40)

    # Beweglicher Schlaganker (fährt entlang +X in die Klinke)
    plunger = add_cyl("striker_plunger", radius=0.22, depth=1.80, loc=(-0.95, 0.0, 0.15), rot=(0.0, math.pi / 2, 0.0), mat=mat_steel, segs=32)

    # Auslöseklinke (steht exakt vor der Schlaganker-Spitze, kippt sauber ohne Durchdringung)
    latch_pivot = bpy.data.objects.new("latch_pivot", None)
    latch_pivot.location = (0.58, 0.0, -0.45)
    sc.collection.objects.link(latch_pivot)
    latch_bar = add_box("latch_bar", (0.22, 0.42, 1.15), (0.0, 0.0, 0.42), mat_latch, bevel=0.02)
    latch_bar.parent = latch_pivot

    # Fester Kontakt (flächiger Anschlag links) & beweglicher Kontakt (rechts, exakt bündig bei F1!)
    fixed_contact = add_box("contact_fixed", (0.26, 0.50, 0.56), (1.18, 0.0, 0.88), mat_silver, bevel=0.02)

    arm_pivot = bpy.data.objects.new("arm_pivot", None)
    arm_pivot.location = (1.55, 0.0, -0.82)
    sc.collection.objects.link(arm_pivot)
    arm_bar = add_box("contact_arm", (0.20, 0.36, 1.95), (0.0, 0.0, 0.96), mat_brass, bevel=0.02)
    arm_bar.parent = arm_pivot
    moving_contact = add_box("contact_moving", (0.24, 0.50, 0.56), (-0.12, 0.0, 1.70), mat_silver, bevel=0.02)
    moving_contact.parent = arm_pivot

    # Kleiner Anzeiger / Kipphebel oben als Status-Hinweis
    indicator = add_box("status_indicator", (0.55, 0.25, 0.22), (1.15, -0.32, 1.78), mat_accent, bevel=0.02)

    # Licht-Setup (3-Punkt, weich)
    bpy.ops.object.light_add(type="AREA", location=(-3.4, -4.6, 3.8))
    key = bpy.context.active_object
    key.data.energy = key_e
    key.data.color = key_col
    key.data.size = 4.2
    key.rotation_euler = (math.radians(58), 0.0, math.radians(-32))

    bpy.ops.object.light_add(type="AREA", location=(3.6, -2.5, 2.8))
    rim = bpy.context.active_object
    rim.data.energy = rim_e
    rim.data.color = rim_col
    rim.data.size = 3.0
    rim.rotation_euler = (math.radians(65), 0.0, math.radians(48))

    # Kamera sauber auf 9:16-Gesamtmechanik eingerahmt (Spule, Anker, Klinke & Kontakte komplett sichtbar)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_data)
    cam.location = (-0.05, -13.2, 0.72)
    cam.rotation_euler = (math.radians(87.2), 0.0, math.radians(0.5))
    sc.collection.objects.link(cam)
    sc.camera = cam

    # Kausale Kinematik (Strike F8..22 -> Latch F20..34 -> Contact Arm F28..48)
    for f in range(1, total_frames + 1):
        u_strike = smoothstep((f - 8) / 14.0)
        u_latch = smoothstep((f - 20) / 14.0)
        u_arm = smoothstep((f - 28) / 20.0)

        # Anker-Spitze bewegt sich von x=-0.05 auf x=+0.45 (stößt sauber an Klinke bei x=0.47!)
        plunger.location.x = -0.95 + 0.50 * u_strike
        plunger.keyframe_insert(data_path="location", index=0, frame=f)

        # Positive Y-Rotation kippt oberes Ende der Klinke nach rechts (+X), weg vom Anker
        latch_pivot.rotation_euler.y = math.radians(28.0 * u_latch)
        latch_pivot.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

        # Positiver Winkel um Y schwenkt das obere Ende des Kontaktarms nach rechts (+X) -> Öffnung!
        arm_pivot.rotation_euler.y = math.radians(24.0 * u_arm)
        arm_pivot.keyframe_insert(data_path="rotation_euler", index=1, frame=f)

        indicator.location.z = 1.78 - 0.18 * u_arm
        indicator.keyframe_insert(data_path="location", index=2, frame=f)

    return {
        "coil": coil,
        "plunger": plunger,
        "latch_bar": latch_bar,
        "fixed_contact": fixed_contact,
        "moving_contact": moving_contact,
        "arm_bar": arm_bar,
    }


def run_live_qa(out_dir: Path):
    sc = bpy.context.scene
    eval_names = ["coil_body", "striker_plunger", "latch_bar", "contact_fixed", "contact_moving", "contact_arm"]
    allow = [
        ("coil_body", "striker_plunger"),
        ("contact_arm", "contact_moving"),
    ]

    results = {}
    for label, f_num, expect_closed in (("closed", 1, True), ("mid_trip", 32, False), ("open", 60, False)):
        sc.frame_set(f_num)
        parts = gqa.extract_blender_parts(obj_names=eval_names)
        cfg = {
            "max_extent": 8.0,
            "max_origin_distance": 8.0,
            "penetration_tol": 0.03,
            "allow_overlap_pairs": allow,
            "contacts": [
                {"a": "contact_fixed", "b": "contact_moving", "axis": "x", "target_gap": 0.0, "tol": 0.05}
            ] if expect_closed else [],
            "causal_events": {"drive": 8, "latch": 20, "contact_arm": 28},
            "causal_order": ["drive", "latch", "contact_arm"],
            "min_gap_frames": 4,
        }
        rep = gqa.run_geometry_qa(parts, cfg)
        if not expect_closed:
            by_name = {p.name: p for p in parts}
            rep.metrics["contact_gap_x_open"] = round(
                gqa.axis_gap_and_overlap(by_name["contact_fixed"], by_name["contact_moving"], "x"), 4
            )
        results[label] = rep.to_dict()
        print(f"--- Frame {f_num} ({label}) ---")
        print(rep.summary())

    qa_path = out_dir / "qa_report.json"
    qa_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return results


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    build_scene(args.world, args.width, args.height, args.frames)
    if args.world == "bright":
        run_live_qa(out_dir)

    sc = bpy.context.scene
    for f in range(1, args.frames + 1):
        sc.frame_set(f)
        sc.render.filepath = str(frames_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    print(f"RENDER_DONE: {frames_dir} ({args.frames} frames, world={args.world})")


if __name__ == "__main__":
    main()
