"""
scene_ls_v2.py – Wisonaut Referenz-Short „Leitungsschutzschalter“ (Phase 6)
100 % Pure-Code Blender 5.2 LTS (0 Credits).

Nutzt:
  - worlds.add_workshop_world() (reale, gedimmte Werkstatt-Umgebung statt Dauer-Schwarz)
  - electro_parts.build_mcb_assembly() (wiederverwendbare 15-teilige LS-Baugruppe)
  - keyframes.py (echte Blender-5.2-F-Curves, animate_mechanical_snap, 180°-Motion-Blur)
  - kit.TrackRecorder (pixelgenau mitwandernde Bauteil-Callouts)
  - storyboard_bridge.py (liest Timing aus storyboard.json)

CLI:
  blender --background --python scene_ls_v2.py -- --out <frames_dir> [--quality draft|final] [--duration <sec>] [--aspect 9x16|16x9]
"""
from __future__ import annotations

import argparse
import json
import math
import os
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
import pro_materials as pm
import storyboard_bridge as sbb


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tracks", default="")
    ap.add_argument("--quality", choices=["draft", "final"], default="draft")
    ap.add_argument("--duration", type=float, default=0.0)
    ap.add_argument("--aspect", choices=["9x16", "16x9"], default="9x16")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--only-frames", default="", help="Kommagetrennte Frame-Nummern für schnellen Check")
    return ap.parse_args(argv)


def setup_render(scene, quality: str, aspect: str, fps: int):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = fps
    if aspect == "16x9":
        w, h = (960, 540) if quality == "draft" else (1920, 1080)
    else:
        w, h = (540, 960) if quality == "draft" else (864, 1536)
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.eevee.taa_render_samples = 8 if quality == "draft" else 16
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = quality == "final"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.25
    kf.enable_cinema_motion_blur(scene, shutter=0.45)


def setup_lighting():
    # Gedimmte Werkstatt-Beleuchtung: warmes Key-Light + kühles Rim-Light für klare Silhouetten
    def add_area(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    add_area("KeyLight", (0.28, -0.34, 0.34), (0.0, 0.0, 0.09), energy=14.0, size=0.35, color=(1.0, 0.94, 0.86))
    add_area("RimLight", (-0.30, 0.22, 0.28), (0.0, 0.0, 0.09), energy=9.5, size=0.28, color=(0.72, 0.88, 1.0))
    add_area("FillLight", (-0.18, -0.30, 0.14), (0.0, 0.0, 0.08), energy=3.5, size=0.40, color=(0.82, 0.90, 1.0))

    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("WisonautWorld")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.025, 0.032, 0.045, 1.0)
        bg.inputs["Strength"].default_value = 0.7


def main():
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    sb = sbb.load_storyboard(SCRIPT_DIR / "storyboard.json")
    sb_dur = sbb.total_duration(sb)
    dur = args.duration if args.duration > 0 else sb_dur
    fps = args.fps
    total_frames = max(1, int(round(dur * fps)))

    # Zeit-Skalierungsfaktor, falls reale Stimme leicht kürzer/länger als Plan ist
    scale = dur / max(sb_dur, 1e-3)
    wins = sbb.compute_scene_windows(sb)

    def sec_to_frame(sec: float) -> int:
        return max(1, min(total_frames, int(round(sec * scale * fps)) + 1))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    setup_render(scene, args.quality, args.aspect, fps)
    setup_lighting()

    # Reale Werkstatt-Bühne (kein Dauer-Schwarz!)
    worlds.add_workshop_world(z_bench=0.0)

    # Wiederverwendbare LS-Schalter-Baugruppe leicht erhöht über der Werkbank
    mcb = ep.build_mcb_assembly("LS_B16", loc=(0.0, 0.0, 0.09))

    # Kamera + Target-Rig
    cam_obj, cam_target = kf.add_camera_rig(
        "WisonautCam",
        cam_loc=(0.01, -0.26, 0.11),
        target_loc=(0.0, 0.0, 0.09),
        lens=52.0 if args.aspect == "9x16" else 42.0,
        fstop=4.0,
        use_dof=False,
    )
    scene.camera = cam_obj

    # --- Fachlich motivierte Kameraführung & Mechanik-Animation ---
    # S01: Alltagsfrage & sichtbarer Auslösevorgang am Kipphebel (leichte 3D-Schrägansicht für Tiefe)
    s1_0, s1_1 = wins["s01_alltagsfrage_ausloesung"]
    kf.key_loc(cam_obj, sec_to_frame(s1_0), (-0.075, -0.255, 0.118))
    kf.key_loc(cam_target, sec_to_frame(s1_0), (-0.005, 0.0, 0.09))
    kf.key_rot(mcb["toggle_pivot"], sec_to_frame(s1_0), (0.0, math.radians(-22.0), 0.0))
    kf.animate_mechanical_snap(
        mcb["toggle_pivot"],
        "rotation_euler",
        val_start=(0.0, math.radians(-22.0), 0.0),
        val_end=(0.0, math.radians(24.0), 0.0),
        frame_start=sec_to_frame(s1_0 + 1.9),
        frame_hit=sec_to_frame(s1_0 + 2.2),
        overshoot=0.12,
    )

    # S02: Gehäuse öffnen (Vorderdeckel gleitet weg)
    s2_0, s2_1 = wins["s02_gehaeuse_oeffnen"]
    kf.key_loc(mcb["housing_front"], sec_to_frame(s2_0), (0.0, -0.0075, 0.0))
    kf.key_loc(mcb["housing_front"], sec_to_frame(s2_0 + 2.0), (0.0, -0.095, 0.085))
    kf.key_loc(cam_obj, sec_to_frame(s2_0 + 2.2), (0.0, -0.21, 0.10))
    kf.key_loc(cam_target, sec_to_frame(s2_0 + 2.2), (0.0, 0.0, 0.09))
    # Kipphebel wieder scharf für die Erklärung der Auslösewege
    kf.key_rot(mcb["toggle_pivot"], sec_to_frame(s2_1 - 0.3), (0.0, math.radians(-22.0), 0.0))

    # S03: Thermische Auslösung über Bimetallstreifen (Shape-Key "BEND")
    s3_0, s3_1 = wins["s03_thermisch_bimetall"]
    kf.key_loc(cam_obj, sec_to_frame(s3_0 + 0.8), (0.025, -0.145, 0.105))
    kf.key_loc(cam_target, sec_to_frame(s3_0 + 0.8), (0.012, 0.0, 0.102))
    sk_bend = mcb["bimetal"].data.shape_keys.key_blocks["BEND"]
    sk_bend.value = 0.0
    sk_bend.keyframe_insert("value", frame=sec_to_frame(s3_0 + 1.8))
    sk_bend.value = 1.0
    sk_bend.keyframe_insert("value", frame=sec_to_frame(s3_0 + 10.5))
    kf.animate_mechanical_snap(
        mcb["latch_arm"],
        "rotation_euler",
        val_start=(0.0, 0.0, 0.0),
        val_end=(0.0, math.radians(-26.0), 0.0),
        frame_start=sec_to_frame(s3_0 + 10.65),
        frame_hit=sec_to_frame(s3_0 + 10.95),
        overshoot=0.10,
    )
    # Bimetall entspannt für Kurzschluss-Szenario
    sk_bend.value = 1.0
    sk_bend.keyframe_insert("value", frame=sec_to_frame(s3_1 - 0.7))
    sk_bend.value = 0.0
    sk_bend.keyframe_insert("value", frame=sec_to_frame(s3_1))
    kf.key_rot(mcb["latch_arm"], sec_to_frame(s3_1), (0.0, 0.0, 0.0))

    # S04: Magnetische Schnellauslösung bei Kurzschluss (Spule + Schlaganker)
    s4_0, s4_1 = wins["s04_magnetisch_kurzschluss"]
    kf.key_loc(cam_obj, sec_to_frame(s4_0 + 0.8), (-0.005, -0.135, 0.108))
    kf.key_loc(cam_target, sec_to_frame(s4_0 + 0.8), (-0.004, 0.0, 0.104))
    kf.key_loc(mcb["plunger"], sec_to_frame(s4_0 + 8.9), (0.002, -0.001, 0.014))
    kf.animate_mechanical_snap(
        mcb["plunger"],
        "location",
        val_start=(0.002, -0.001, 0.014),
        val_end=(-0.010, -0.001, 0.014),
        frame_start=sec_to_frame(s4_0 + 9.0),
        frame_hit=sec_to_frame(s4_0 + 9.25),
        overshoot=0.08,
    )
    kf.animate_mechanical_snap(
        mcb["latch_arm"],
        "rotation_euler",
        val_start=(0.0, 0.0, 0.0),
        val_end=(0.0, math.radians(-28.0), 0.0),
        frame_start=sec_to_frame(s4_0 + 9.25),
        frame_hit=sec_to_frame(s4_0 + 9.5),
        overshoot=0.12,
    )

    # S05: Mechanische Kontakttrennung & Deion-Löschkammer
    s5_0, s5_1 = wins["s05_kontakttrennung_loeschkammer"]
    kf.key_loc(cam_obj, sec_to_frame(s5_0 + 0.5), (-0.004, -0.140, 0.072))
    kf.key_loc(cam_target, sec_to_frame(s5_0 + 0.5), (-0.004, 0.0, 0.072))
    kf.key_rot(mcb["moving_contact_pivot"], sec_to_frame(s5_0 + 1.35), (0.0, 0.0, 0.0))
    kf.animate_mechanical_snap(
        mcb["moving_contact_pivot"],
        "rotation_euler",
        val_start=(0.0, 0.0, 0.0),
        val_end=(0.0, math.radians(-38.0), 0.0),
        frame_start=sec_to_frame(s5_0 + 1.45),
        frame_hit=sec_to_frame(s5_0 + 1.75),
        overshoot=0.14,
    )
    kf.animate_mechanical_snap(
        mcb["toggle_pivot"],
        "rotation_euler",
        val_start=(0.0, math.radians(-22.0), 0.0),
        val_end=(0.0, math.radians(24.0), 0.0),
        frame_start=sec_to_frame(s5_0 + 1.55),
        frame_hit=sec_to_frame(s5_0 + 1.85),
        overshoot=0.12,
    )
    # Kontrollierter Lichtbogen: synchron zu 'Lichtbogen' (s5_0 + 2.8) bis Löschung in Löschkammer (+4.3)
    kf.key_scale(mcb["arc_glow"], sec_to_frame(s1_0), (0.0, 0.0, 0.0))
    kf.key_scale(mcb["arc_glow"], sec_to_frame(s5_0 + 2.7), (0.0, 0.0, 0.0))
    kf.key_scale(mcb["arc_glow"], sec_to_frame(s5_0 + 2.95), (1.0, 1.0, 1.0))
    kf.key_scale(mcb["arc_glow"], sec_to_frame(s5_0 + 4.3), (0.0, 0.0, 0.0))

    # S06: Aha-Finale – ruhige Totale auf beide Schutzsysteme
    s6_0, s6_1 = wins["s06_aha_finale"]
    kf.key_loc(cam_obj, sec_to_frame(s6_0 + 0.8), (0.0, -0.22, 0.098))
    kf.key_loc(cam_target, sec_to_frame(s6_0 + 0.8), (0.0, 0.0, 0.09))
    kf.key_loc(cam_obj, total_frames, (0.015, -0.23, 0.102))
    kf.key_loc(cam_target, total_frames, (0.0, 0.0, 0.09))

    # TrackRecorder für pixelgenau mitwandernde Callouts
    tracker = kit.TrackRecorder(scene, cam_obj)
    tracker.add("toggle", mcb["toggle_pivot"])
    tracker.add("bimetal", mcb["bimetal"])
    tracker.add("coil", mcb["coil"])
    tracker.add("plunger", mcb["plunger"])
    tracker.add("latch", mcb["latch_arm"])
    tracker.add("contact", mcb["moving_contact_pivot"])
    tracker.add("arc_chute", mcb["arc_chute"])

    only = [int(x.strip()) for x in args.only_frames.split(",") if x.strip()]
    frames_to_render = only if only else list(range(1, total_frames + 1))

    for f in frames_to_render:
        scene.frame_set(f)
        tracker.record(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if args.tracks:
        Path(args.tracks).parent.mkdir(parents=True, exist_ok=True)
        tracker.save(args.tracks)
    print(f"RENDER_LS_OK: {len(frames_to_render)} frames -> {out_dir}")


if __name__ == "__main__":
    main()
