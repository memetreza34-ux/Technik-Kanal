"""Regressionstests für Phase 02: geometry_qa, compose-Overlays und sound_library.

Aufruf:
  /Users/arman/.local/share/uv/tools/manim/bin/python -m unittest blender-lib/test_phase02.py -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
BLENDER_LIB = REPO_ROOT / "blender-lib"
if str(BLENDER_LIB) not in sys.path:
    sys.path.insert(0, str(BLENDER_LIB))

import compose  # noqa: E402
import geometry_qa as gqa  # noqa: E402
import sound_library as sl  # noqa: E402


class TestGeometryQA(unittest.TestCase):
    def test_bbox_outlier_catches_build123d_scale_bug(self):
        parts = [
            gqa.PartBox("housing", (-20, -9, -40), (20, 9, 40)),
            gqa.PartBox("coil_core", (646, -4, -10), (654, 4, 10)),
            gqa.PartBox("striker", (-1305, -2, -5), (-1297, 2, 5)),
        ]
        issues = gqa.check_bbox_outliers(parts, max_extent=120.0, max_origin_distance=120.0)
        flagged = {i.part for i in issues}
        self.assertIn("coil_core", flagged)
        self.assertIn("striker", flagged)
        self.assertNotIn("housing", flagged)

    def test_contact_gap_positive_and_negative(self):
        fixed_closed = gqa.PartBox("contact_fixed", (-5.0, -2.0, -2.0), (-2.8, 2.0, 2.0))
        moving_closed = gqa.PartBox("contact_moving", (-2.8, -2.0, -2.0), (-0.6, 2.0, 2.0))
        gap_ok, issues_ok = gqa.check_contact_gap(fixed_closed, moving_closed, axis="x", target_gap=0.0, tol=0.1)
        self.assertAlmostEqual(gap_ok, 0.0, places=4)
        self.assertEqual(issues_ok, [])

        moving_gap = gqa.PartBox("contact_moving", (-0.6, -2.0, -2.0), (1.6, 2.0, 2.0))
        gap_bad, issues_bad = gqa.check_contact_gap(fixed_closed, moving_gap, axis="x", target_gap=0.0, tol=0.1)
        self.assertAlmostEqual(gap_bad, 2.2, places=4)
        self.assertEqual(len(issues_bad), 1)
        self.assertEqual(issues_bad[0].check, "contact_gap")

    def test_penetration_and_allow_overlap_pairs(self):
        a = gqa.PartBox("bimetal", (-2.0, -2.0, -5.0), (2.0, 2.0, 5.0))
        b = gqa.PartBox("latch", (1.0, -2.0, -5.0), (5.0, 2.0, 5.0))
        bad, _ = gqa.check_no_penetration([a, b], tol=0.05)
        self.assertEqual(len(bad), 1)
        self.assertAlmostEqual(bad[0].value, 1.0, places=3)

        ok, _ = gqa.check_no_penetration([a, b], tol=0.05, allow_overlap_pairs=[("latch", "bimetal")])
        self.assertEqual(ok, [])

    def test_parent_child_scale_warnings_and_errors(self):
        parts = [
            gqa.PartBox("parent_rig", (-1, -1, -1), (1, 1, 1), scale_xyz=(1.0, 2.0, 1.0)),
            gqa.PartBox("child_arm", (-1, -1, -1), (1, 1, 1), scale_xyz=(1.0, 1.0, 1.0), parent="parent_rig"),
            gqa.PartBox("huge_part", (-1, -1, -1), (1, 1, 1), scale_xyz=(100.0, 100.0, 100.0)),
        ]
        issues = gqa.check_parent_child_scale(parts)
        checks = {i.check for i in issues}
        self.assertIn("non_uniform_scale", checks)
        self.assertIn("parent_scale_inheritance", checks)
        self.assertIn("scale_range", checks)

    def test_contact_gap_catches_lateral_y_and_z_offset(self):
        # X-Abstand ist exakt 0.0, aber Y-Achse liegt weit auseinander -> MUSS FEHLSCHLAGEN!
        a = gqa.PartBox("contact_fixed", (-5.0, 0.0, 0.0), (-2.8, 2.0, 2.0))
        b_y_miss = gqa.PartBox("contact_moving", (-2.8, 100.0, 0.0), (-0.6, 102.0, 2.0))
        gap, issues = gqa.check_contact_gap(a, b_y_miss, axis="x", target_gap=0.0, tol=0.1)
        self.assertAlmostEqual(gap, 0.0, places=4)
        self.assertTrue(any(i.check == "contact_lateral_miss" and "Y" in i.message for i in issues))

        # Z-Achse verfehlt -> MUSS ebenfalls fehlschlagen
        b_z_miss = gqa.PartBox("contact_moving", (-2.8, 0.0, 50.0), (-0.6, 2.0, 52.0))
        _, issues_z = gqa.check_contact_gap(a, b_z_miss, axis="x", target_gap=0.0, tol=0.1)
        self.assertTrue(any(i.check == "contact_lateral_miss" and "Z" in i.message for i in issues_z))

    def test_empty_scene_does_not_pass(self):
        rep = gqa.run_geometry_qa([])
        self.assertFalse(rep.passed)
        self.assertTrue(any(i.check == "empty_scene" for i in rep.issues))
        self.assertTrue(gqa.run_geometry_qa([], {"allow_empty": True}).passed)

    def test_run_geometry_qa_executes_motion_paths(self):
        a = gqa.PartBox("arm", (-1, -1, -1), (1, 1, 1))
        rep_bad = gqa.run_geometry_qa(
            [a],
            {"motion_paths": {"arm": {"positions": {1: (0, 0, 0), 2: (50, 0, 0)}, "max_step": 0.5}}},
        )
        self.assertFalse(rep_bad.passed)
        self.assertTrue(any(i.check == "motion_jump" for i in rep_bad.issues))

        rep_ok = gqa.run_geometry_qa(
            [a],
            {"motion_paths": {"arm": {"positions": {1: (0, 0, 0), 2: (0.2, 0, 0)}, "max_step": 0.5}}},
        )
        self.assertTrue(rep_ok.passed)

    def test_obb_sat_clears_rotated_aabb_false_positive_and_catches_real_hit(self):
        import math

        def make_obb_box(name: str, cx: float, cy: float, cz: float, hx: float, hy: float, hz: float, yaw_deg: float):
            ang = math.radians(yaw_deg)
            c, s = math.cos(ang), math.sin(ang)
            ax_x = (c, s, 0.0)
            ax_y = (-s, c, 0.0)
            ax_z = (0.0, 0.0, 1.0)
            corners = []
            for sx in (-hx, hx):
                for sy in (-hy, hy):
                    for sz in (-hz, hz):
                        px = cx + sx * ax_x[0] + sy * ax_y[0]
                        py = cy + sx * ax_x[1] + sy * ax_y[1]
                        pz = cz + sz
                        corners.append((px, py, pz))
            xs = [p[0] for p in corners]
            ys = [p[1] for p in corners]
            zs = [p[2] for p in corners]
            return gqa.PartBox(
                name=name,
                min_xyz=(min(xs), min(ys), min(zs)),
                max_xyz=(max(xs), max(ys), max(zs)),
                obb_corners=tuple(corners),
                obb_axes=(ax_x, ax_y, ax_z),
            )

        # Schräger Riegel neben festem Block: AABBs überlappen, echte 3D-OBBs sind getrennt!
        fixed = make_obb_box("plunger", 0.0, 0.0, 0.0, 1.0, 0.25, 0.25, 0.0)
        tilted_clear = make_obb_box("latch_clear", 1.55, 1.00, 0.0, 1.0, 0.15, 0.25, -45.0)
        self.assertGreater(gqa.box_penetration_depth(fixed, tilted_clear), 0.05)
        self.assertEqual(gqa.sat_obb_penetration(fixed, tilted_clear), 0.0)
        issues, cleared = gqa.check_no_penetration([fixed, tilted_clear], tol=0.03, use_obb=True)
        self.assertEqual(issues, [])
        self.assertEqual(cleared, 1)

        # Tatsächlich durchdringendes Bauteil MUSS weiterhin als ERROR erkannt werden!
        tilted_hit = make_obb_box("latch_hit", 1.05, 0.05, 0.0, 1.0, 0.15, 0.25, 45.0)
        issues_hit, _ = gqa.check_no_penetration([fixed, tilted_hit], tol=0.03, use_obb=True)
        self.assertEqual(len(issues_hit), 1)
        self.assertIn("OBB/SAT", issues_hit[0].message)

    def test_sequence_qa_catches_missing_frame_and_disappeared_part(self):
        # 1. Fehlender Frame F2 muss Fehler auslösen (außer allow_frame_gaps=True)
        gapped = {
            1: [gqa.PartBox("arm", (0, 0, 0), (1, 1, 1))],
            3: [gqa.PartBox("arm", (0.2, 0, 0), (1.2, 1, 1))],
        }
        rep_gap = gqa.run_sequence_qa(gapped)
        self.assertFalse(rep_gap.passed)
        self.assertTrue(any(i.check == "missing_frame" and i.part == "F2" for i in rep_gap.issues))
        self.assertTrue(gqa.run_sequence_qa(gapped, {"allow_frame_gaps": True}).passed)

        # 2. Unbemerkt verschwundenes Bauteil muss Fehler auslösen (außer allow_dynamic_parts)
        vanish = {
            1: [gqa.PartBox("arm", (0, 0, 0), (1, 1, 1)), gqa.PartBox("bolt", (2, 0, 0), (3, 1, 1))],
            2: [gqa.PartBox("arm", (0.2, 0, 0), (1.2, 1, 1))],
        }
        rep_vanish = gqa.run_sequence_qa(vanish)
        self.assertFalse(rep_vanish.passed)
        self.assertTrue(any(i.check == "part_disappeared" and "bolt" in i.part for i in rep_vanish.issues))
        self.assertTrue(gqa.run_sequence_qa(vanish, {"allow_dynamic_parts": ["bolt"]}).passed)

    def test_sequence_qa_catches_mid_frame_jump(self):
        frames = {
            1: [gqa.PartBox("arm", (0, 0, 0), (1, 1, 1))],
            2: [gqa.PartBox("arm", (0.2, 0, 0), (1.2, 1, 1))],
            3: [gqa.PartBox("arm", (5.0, 0, 0), (6.0, 1, 1))],  # versteckter Zwischenframe-Sprung!
            4: [gqa.PartBox("arm", (5.2, 0, 0), (6.2, 1, 1))],
        }
        rep = gqa.run_sequence_qa(frames, max_step_per_frame=0.5)
        self.assertFalse(rep.passed)
        self.assertTrue(any(i.check == "motion_jump" for i in rep.issues))

    def test_causal_sequence_and_motion_jump(self):
        self.assertEqual(
            gqa.check_causal_sequence({"drive": 10, "latch": 14, "arm": 19}, ["drive", "latch", "arm"], min_gap_frames=1),
            [],
        )
        bad = gqa.check_causal_sequence({"drive": 10, "latch": 10, "arm": 19}, ["drive", "latch", "arm"], min_gap_frames=1)
        self.assertEqual(len(bad), 1)

        smooth = {1: (0, 0, 0), 2: (0.2, 0, 0), 3: (0.4, 0, 0)}
        jumpy = {1: (0, 0, 0), 2: (0.2, 0, 0), 3: (9.0, 0, 0)}
        self.assertEqual(gqa.check_motion_path_jumps("arm", smooth, max_step=0.5), [])
        self.assertEqual(len(gqa.check_motion_path_jumps("arm", jumpy, max_step=0.5)), 1)


class TestComposeOverlays(unittest.TestCase):
    def test_contain_preserves_aspect_and_no_black_fringe(self):
        # Helle 16:9-Linie auf transparentem Grund -> einpassen in 9:16 auf weißem Hintergrund
        ov = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
        ImageDraw.Draw(ov).line((20, 90, 300, 90), fill=(255, 255, 255, 255), width=12)

        fitted = compose.fit_rgba_overlay(ov, target_size=(180, 320), fit="contain")
        arr = np.asarray(fitted)
        # Oben und unten müssen voll transparent sein (Letterbox ohne Verzerrung)
        self.assertEqual(int(arr[10, 90, 3]), 0)
        self.assertEqual(int(arr[310, 90, 3]), 0)

        # Auf weißer Basis dürfen beim Alpha-Compositing KEINE dunklen Ränder entstehen!
        base = Image.new("RGBA", (180, 320), (240, 240, 240, 255))
        comp = compose.composite_overlay_rgba(base, fitted, blend="alpha")
        c_arr = np.asarray(comp)[..., :3]
        self.assertGreaterEqual(int(c_arr.min()), 235)

    def test_time_window_and_blend_modes(self):
        s_f, e_f = compose.resolve_overlay_window({"start_s": 0.5, "end_s": 1.5}, fps=30.0, total_frames=90)
        self.assertEqual((s_f, e_f), (16, 45))

        base = Image.new("RGBA", (64, 64), (100, 100, 100, 255))
        ov = Image.new("RGBA", (64, 64), (50, 120, 200, 255))
        scr = np.asarray(compose.composite_overlay_rgba(base, ov, blend="screen"))
        add = np.asarray(compose.composite_overlay_rgba(base, ov, blend="add"))
        self.assertGreater(int(scr[32, 32, 2]), int(np.asarray(base)[32, 32, 2]))
        self.assertEqual(int(add[32, 32, 2]), 255)

    def test_missing_frame_error_and_skip(self):
        base = Image.new("RGBA", (64, 64), (120, 120, 120, 255))
        with tempfile.TemporaryDirectory() as td:
            cfg = [{"dir": td, "start_frame": 1, "end_frame": 10, "on_missing": "error"}]
            with self.assertRaises(FileNotFoundError):
                compose.apply_overlays(base, cfg, frame_num=1, fps=30.0, total_frames=10)
            # Strict-Default (ohne explizites on_missing im Dict) MUSS ebenfalls abbrechen!
            cfg_default = [{"dir": td, "start_frame": 1, "end_frame": 10}]
            with self.assertRaises(FileNotFoundError):
                compose.apply_overlays(base, cfg_default, frame_num=1, fps=30.0, total_frames=10, on_missing_default="error")
            cfg_skip = [{"dir": td, "start_frame": 1, "end_frame": 10, "on_missing": "skip"}]
            out = compose.apply_overlays(base, cfg_skip, frame_num=1, fps=30.0, total_frames=10)
            self.assertEqual(out.size, (64, 64))

    def test_cross_fps_overlay_mapping(self):
        # 60-fps-Overlay auf 30-fps-Video: Frame 1->1, Frame 2->3, Frame 3->5
        ov_60 = {"dir": "/tmp", "start_frame": 1, "end_frame": 10, "source_fps": 60.0, "offset": 1}
        self.assertEqual(compose.resolve_overlay_local_index(ov_60, frame_num=1, fps=30.0, total_frames=30), 1)
        self.assertEqual(compose.resolve_overlay_local_index(ov_60, frame_num=2, fps=30.0, total_frames=30), 3)
        self.assertEqual(compose.resolve_overlay_local_index(ov_60, frame_num=3, fps=30.0, total_frames=30), 5)
        # 24-fps-Overlay auf 30-fps-Video: Frame 16 (0.5 s) -> 13
        ov_24 = {"dir": "/tmp", "start_s": 0.0, "end_s": 1.0, "source_fps": 24.0, "offset": 1}
        self.assertEqual(compose.resolve_overlay_local_index(ov_24, frame_num=16, fps=30.0, total_frames=30), 13)
        # 1 s 30-fps-Overlay auf 60-fps-Video: am letzten Frame 60 darf NIEMALS Quellframe 31 angefordert werden!
        ov_30_on_60 = {"dir": "/tmp", "start_frame": 1, "end_frame": 60, "source_fps": 30.0, "offset": 1}
        self.assertEqual(compose.resolve_overlay_local_index(ov_30_on_60, frame_num=1, fps=60.0, total_frames=60), 1)
        self.assertEqual(compose.resolve_overlay_local_index(ov_30_on_60, frame_num=60, fps=60.0, total_frames=60), 30)

    def test_overlay_config_validation_catches_bad_values(self):
        bad_cfg = {
            "accent_color": "gold",
            "overlays": [
                {"fit": "warp", "blend": "xor", "on_missing": "ignore", "opacity": 1.5, "source_fps": -10, "start_s": 2.0, "end_s": 1.0}
            ],
        }
        issues = compose.validate_compose_config(bad_cfg)
        joined = "\n".join(issues)
        for token in ("dir", "fit='warp'", "blend='xor'", "on_missing='ignore'", "opacity=1.5", "source_fps=-10", "start_s=2.0"):
            self.assertIn(token, joined)

    def test_tracked_marker_and_both_aspect_ratios(self):
        marker = {"label": "Spule", "track": "coil", "dx": 0.1, "dy": 0.1}
        tracks = {"coil": {"15": [0.42, 1.3]}}
        resolved = compose.resolve_tracked_marker(marker, tracks, frame_num=15)
        self.assertAlmostEqual(resolved["dx"], 0.42, places=3)
        self.assertAlmostEqual(resolved["dy"], 1.0, places=3)

        # 9:16-Overlay in 16:9-Ziel (und umgekehrt) darf nicht verzerren
        ov_vert = Image.new("RGBA", (180, 320), (0, 0, 0, 0))
        ImageDraw.Draw(ov_vert).line((90, 20, 90, 300), fill=(255, 255, 255, 255), width=10)
        fit_land = compose.fit_rgba_overlay(ov_vert, target_size=(320, 180), fit="contain")
        arr_land = np.asarray(fit_land)
        self.assertEqual(int(arr_land[90, 10, 3]), 0)
        self.assertEqual(int(arr_land[90, 310, 3]), 0)


class TestSoundLibrary(unittest.TestCase):
    def test_all_categories_and_generators(self):
        expected = {
            "mechanik",
            "elektronik",
            "fluessigkeiten",
            "luft_druck",
            "materialien",
            "umgebung",
            "digital",
        }
        self.assertTrue(expected.issubset(set(sl.CATEGORIES)))
        for spec in sl.list_sounds():
            sig = sl.synthesize(spec.name, dur_s=min(0.25, spec.default_dur_s))
            self.assertGreater(len(sig), 0)
            self.assertTrue(np.all(np.isfinite(sig)))
            self.assertGreater(float(np.max(np.abs(sig))), 0.01)

    def test_mix_events_writes_wav_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            out_wav = Path(td) / "mix.wav"
            out_manifest = Path(td) / "manifest.json"
            sl.mix_events(
                events=[
                    {"sound": "room_tone_tech", "t": 0.0, "dur_s": 1.0, "vol": 0.5},
                    {"sound": "relay_snap", "t": 0.35, "vol": 0.9},
                    {"sound": "ui_tick", "t": 0.70, "vol": 0.7},
                ],
                total_dur_s=1.0,
                out_wav=out_wav,
                manifest_path=out_manifest,
            )
            self.assertTrue(out_wav.exists())
            with wave.open(str(out_wav), "rb") as wf:
                self.assertEqual(wf.getframerate(), 48000)
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getnframes(), 48000)
            manifest = json.loads(out_manifest.read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["events"]), 3)


if __name__ == "__main__":
    unittest.main()
