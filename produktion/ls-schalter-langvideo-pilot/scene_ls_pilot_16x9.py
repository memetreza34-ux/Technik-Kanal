"""
scene_ls_pilot_16x9.py – Wisonaut 16:9 Langvideo-Pilotsequenz „Leitungsschutzschalter“ (Phase 7).
Demonstriert direkte Wiederverwendung von blender-lib/electro_parts.py (build_mcb_assembly)
mit eigenständiger, ruhiger 16:9-Langvideo-Kameradramaturgie.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT / "blender-lib"))

import bpy
from mathutils import Vector

import kit
import worlds
import keyframes as kf
import electro_parts as ep
import storyboard_bridge as sbb


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tracks", default="")
    ap.add_argument("--quality", choices=["draft", "final"], default="draft")
    ap.add_argument("--duration", type=float, default=0.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--max-seconds", type=float, default=0.0, help="Rendert nur die ersten N Sekunden als günstigen Preview-Clip")
    ap.add_argument("--only-frames", default="")
    return ap.parse_args(argv)


def main():
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    sb = sbb.load_storyboard(SCRIPT_DIR / "storyboard.json")
    sb_dur = sbb.total_duration(sb)
    dur = args.duration if args.duration > 0 else sb_dur
    fps = args.fps
    total_frames = max(1, int(round(dur * fps)))
    scale = dur / max(sb_dur, 1e-3)
    wins = sbb.compute_scene_windows(sb)

    def f_at(sec: float) -> int:
        return max(1, min(total_frames, int(round(sec * scale * fps)) + 1))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = fps
    w, h = (960, 540) if args.quality == "draft" else (1280, 720)
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.eevee.taa_render_samples = 8 if args.quality == "draft" else 14
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.25
    kf.enable_cinema_motion_blur(scene, shutter=0.45)

    # Gedimmte Werkstatt-Beleuchtung im 16:9-Format
    for name, loc, tgt, energy, size, col in [
        ("Key16x9", (0.32, -0.36, 0.36), (0.0, 0.0, 0.09), 15.0, 0.38, (1.0, 0.94, 0.86)),
        ("Rim16x9", (-0.34, 0.24, 0.30), (0.0, 0.0, 0.09), 10.0, 0.30, (0.72, 0.88, 1.0)),
        ("Fill16x9", (-0.22, -0.32, 0.14), (0.0, 0.0, 0.08), 4.0, 0.42, (0.82, 0.90, 1.0)),
    ]:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy, ld.size, ld.color = energy, size, col
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    worlds.add_workshop_world(z_bench=0.0)
    mcb = ep.build_mcb_assembly("LS_B16_16x9", loc=(0.0, 0.0, 0.09))

    cam_obj, cam_target = kf.add_camera_rig("Cam16x9", cam_loc=(-0.09, -0.24, 0.12), target_loc=(0.0, 0.0, 0.09), lens=40.0, fstop=4.0, use_dof=False)
    scene.camera = cam_obj

    # P01: Ruhiger 16:9-Einstieg + Kipphebel-Auslösung
    p1_0, p1_1 = wins["p01_einstieg_dilemma"]
    kf.key_loc(cam_obj, f_at(p1_0), (-0.09, -0.24, 0.12))
    kf.key_loc(cam_target, f_at(p1_0), (0.0, 0.0, 0.09))
    kf.key_rot(mcb["toggle_pivot"], f_at(p1_0), (0.0, math.radians(-22.0), 0.0))
    kf.animate_mechanical_snap(mcb["toggle_pivot"], "rotation_euler", (0.0, math.radians(-22.0), 0.0), (0.0, math.radians(24.0), 0.0), f_at(p1_0 + 5.9), f_at(p1_0 + 6.2), overshoot=0.12)

    # P02: Gehäuse-Öffnung im breiten 16:9-Querschnitt
    p2_0, p2_1 = wins["p02_zwei_kennlinien"]
    kf.key_loc(mcb["housing_front"], f_at(p2_0), (0.0, -0.0075, 0.0))
    kf.key_loc(mcb["housing_front"], f_at(p2_0 + 2.4), (0.0, -0.10, 0.09))
    kf.key_loc(cam_obj, f_at(p2_0 + 2.6), (0.0, -0.19, 0.098))
    kf.key_loc(cam_target, f_at(p2_0 + 2.6), (0.0, 0.0, 0.09))
    kf.key_rot(mcb["toggle_pivot"], f_at(p2_1 - 0.4), (0.0, math.radians(-22.0), 0.0))

    # P03: Thermische Überlast (Bimetall)
    p3_0, p3_1 = wins["p03_thermische_ueberlast"]
    kf.key_loc(cam_obj, f_at(p3_0 + 1.0), (0.022, -0.13, 0.102))
    kf.key_loc(cam_target, f_at(p3_0 + 1.0), (0.010, 0.0, 0.100))
    sk = mcb["bimetal"].data.shape_keys.key_blocks["BEND"]
    sk.value = 0.0
    sk.keyframe_insert("value", frame=f_at(p3_0 + 2.0))
    sk.value = 1.0
    sk.keyframe_insert("value", frame=f_at(p3_0 + 11.2))
    kf.animate_mechanical_snap(mcb["latch_arm"], "rotation_euler", (0.0, 0.0, 0.0), (0.0, math.radians(-26.0), 0.0), f_at(p3_0 + 11.4), f_at(p3_0 + 11.7), overshoot=0.10)
    sk.value = 1.0
    sk.keyframe_insert("value", frame=f_at(p3_1 - 1.0))
    sk.value = 0.0
    sk.keyframe_insert("value", frame=f_at(p3_1))
    kf.key_rot(mcb["latch_arm"], f_at(p3_1), (0.0, 0.0, 0.0))

    # P04: Magnetische Schnellauslösung + Kontakttrennung + Löschkammer
    p4_0, p4_1 = wins["p04_magnetisch_und_loeschung"]
    kf.key_loc(cam_obj, f_at(p4_0 + 1.0), (-0.005, -0.125, 0.105))
    kf.key_loc(cam_target, f_at(p4_0 + 1.0), (-0.004, 0.0, 0.102))
    kf.key_loc(mcb["plunger"], f_at(p4_0 + 4.8), (0.002, -0.001, 0.014))
    kf.animate_mechanical_snap(mcb["plunger"], "location", (0.002, -0.001, 0.014), (-0.010, -0.001, 0.014), f_at(p4_0 + 4.9), f_at(p4_0 + 5.15), overshoot=0.08)
    kf.animate_mechanical_snap(mcb["latch_arm"], "rotation_euler", (0.0, 0.0, 0.0), (0.0, math.radians(-28.0), 0.0), f_at(p4_0 + 5.15), f_at(p4_0 + 5.4), overshoot=0.12)
    kf.key_loc(cam_obj, f_at(p4_0 + 9.5), (-0.004, -0.130, 0.072))
    kf.key_loc(cam_target, f_at(p4_0 + 9.5), (-0.004, 0.0, 0.072))
    kf.key_rot(mcb["moving_contact_pivot"], f_at(p4_0 + 10.2), (0.0, 0.0, 0.0))
    kf.animate_mechanical_snap(mcb["moving_contact_pivot"], "rotation_euler", (0.0, 0.0, 0.0), (0.0, math.radians(-38.0), 0.0), f_at(p4_0 + 10.4), f_at(p4_0 + 10.7), overshoot=0.14)
    kf.animate_mechanical_snap(mcb["toggle_pivot"], "rotation_euler", (0.0, math.radians(-22.0), 0.0), (0.0, math.radians(24.0), 0.0), f_at(p4_0 + 10.5), f_at(p4_0 + 10.8), overshoot=0.12)
    kf.key_scale(mcb["arc_glow"], f_at(p1_0), (0.0, 0.0, 0.0))
    kf.key_scale(mcb["arc_glow"], f_at(p4_0 + 10.6), (0.0, 0.0, 0.0))
    kf.key_scale(mcb["arc_glow"], f_at(p4_0 + 10.85), (1.0, 1.0, 1.0))
    kf.key_scale(mcb["arc_glow"], f_at(p4_0 + 11.4), (0.0, 0.0, 0.0))

    # P05: 16:9-Synthese-Fahrt
    p5_0, p5_1 = wins["p05_synthese_ausblick"]
    kf.key_loc(cam_obj, f_at(p5_0 + 1.0), (0.0, -0.20, 0.096))
    kf.key_loc(cam_target, f_at(p5_0 + 1.0), (0.0, 0.0, 0.09))
    kf.key_loc(cam_obj, total_frames, (0.02, -0.21, 0.100))
    kf.key_loc(cam_target, total_frames, (0.0, 0.0, 0.09))

    tracker = kit.TrackRecorder(scene, cam_obj)
    tracker.add("toggle", mcb["toggle_pivot"])
    tracker.add("bimetal", mcb["bimetal"])
    tracker.add("coil", mcb["coil"])
    tracker.add("latch", mcb["latch_arm"])
    tracker.add("arc_chute", mcb["arc_chute"])

    only = [int(x.strip()) for x in args.only_frames.split(",") if x.strip()]
    if only:
        frames = only
    elif args.max_seconds > 0:
        frames = list(range(1, min(total_frames, max(1, int(round(args.max_seconds * fps)))) + 1))
    else:
        frames = list(range(1, total_frames + 1))
    for f in frames:
        scene.frame_set(f)
        tracker.record(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if args.tracks:
        Path(args.tracks).parent.mkdir(parents=True, exist_ok=True)
        tracker.save(args.tracks)
    print(f"RENDER_PILOT_16X9_OK: {len(frames)} frames -> {out_dir}")


if __name__ == "__main__":
    main()
