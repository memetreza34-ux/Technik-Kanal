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
        bad = gqa.check_no_penetration([a, b], tol=0.05)
        self.assertEqual(len(bad), 1)
        self.assertAlmostEqual(bad[0].value, 1.0, places=3)

        ok = gqa.check_no_penetration([a, b], tol=0.05, allow_overlap_pairs=[("latch", "bimetal")])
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
            cfg_skip = [{"dir": td, "start_frame": 1, "end_frame": 10, "on_missing": "skip"}]
            out = compose.apply_overlays(base, cfg_skip, frame_num=1, fps=30.0, total_frames=10)
            self.assertEqual(out.size, (64, 64))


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
