"""Assembliert alle 5 Phase-03-Stil-Prototypen (MP4 + SFX + Manim-Hybrid + 5er-Vergleichstafel)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_LIB = REPO_ROOT / "blender-lib"
if str(BLENDER_LIB) not in sys.path:
    sys.path.insert(0, str(BLENDER_LIB))

import compose  # noqa: E402
import sound_library as sl  # noqa: E402

BASE = Path("/Volumes/T7/Technik-Ausgaben/phase03-prototypes")
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def encode_mp4(frames_dir: Path, wav_path: Path, out_mp4: Path, fps: int = 30):
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%04d.jpg"),
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"MP4_DONE: {out_mp4}")


def build_p5_hybrid(src_frames: Path, ov_dir: Path, dst_frames: Path, total_frames: int = 150):
    pngs = sorted(ov_dir.glob("frame_*.png"))
    if not pngs:
        raise FileNotFoundError(f"Keine Manim-PNGs in {ov_dir}")
    dst_frames.mkdir(parents=True, exist_ok=True)
    ov_cfg = [
        {
            "dir": str(ov_dir),
            "pattern": "frame_{:04d}.png",
            "start_frame": 8,
            "end_frame": min(total_frames, 7 + len(pngs)),
            "offset": 1,
            "source_frames": len(pngs),
            "fit": "contain",
            "blend": "alpha",
            "on_missing": "error",
        }
    ]
    for f in range(1, total_frames + 1):
        base = Image.open(src_frames / f"frame_{f:04d}.jpg").convert("RGBA")
        out = compose.apply_overlays(base, ov_cfg, frame_num=f, fps=30.0, total_frames=total_frames)
        out.convert("RGB").save(dst_frames / f"frame_{f:04d}.jpg", quality=93)
    print(f"P5_HYBRID_DONE: {dst_frames} ({len(pngs)} Manim frames)")


def main():
    specs = [
        ("p1", "p1_supermarket_eas.mp4", 82, [
            {"sound": "room_tone_home", "t": 0.0, "dur_s": 5.0, "vol": 0.35},
            {"sound": "hum_50hz", "t": 1.2, "dur_s": 2.2, "vol": 0.22},
            {"sound": "ui_tick", "t": 2.25, "vol": 0.90},
            {"sound": "ui_tick", "t": 2.50, "vol": 0.85},
            {"sound": "ui_tick", "t": 2.75, "vol": 0.80},
        ]),
        ("p2", "p2_induction_compare.mp4", 112, [
            {"sound": "room_tone_tech", "t": 0.0, "dur_s": 5.0, "vol": 0.30},
            {"sound": "hum_50hz", "t": 0.6, "dur_s": 4.2, "vol": 0.32},
            {"sound": "valve_hiss", "t": 2.8, "dur_s": 1.9, "vol": 0.36},
        ]),
        ("p3", "p3_subsea_cable.mp4", 115, [
            {"sound": "water_flow", "t": 0.0, "dur_s": 5.0, "vol": 0.38},
            {"sound": "plastic_slide", "t": 0.5, "dur_s": 1.1, "vol": 0.50},
            {"sound": "metal_tap", "t": 1.4, "vol": 0.42},
            {"sound": "data_pulse", "t": 2.6, "vol": 0.72},
            {"sound": "data_pulse", "t": 3.5, "vol": 0.72},
        ]),
        ("p4", "p4_airbag_tensioner.mp4", 78, [
            {"sound": "room_tone_tech", "t": 0.0, "dur_s": 5.0, "vol": 0.28},
            {"sound": "mech_click", "t": 0.68, "vol": 0.85},
            {"sound": "spring_release", "t": 0.76, "vol": 0.68},
            {"sound": "pressure_release", "t": 1.22, "dur_s": 0.9, "vol": 0.88},
            {"sound": "air_whoosh_soft", "t": 2.15, "dur_s": 0.75, "vol": 0.62},
        ]),
        ("p5", "p5_wifi_hybrid.mp4", 98, [
            {"sound": "room_tone_home", "t": 0.0, "dur_s": 5.0, "vol": 0.30},
            {"sound": "data_pulse", "t": 0.5, "vol": 0.55},
            {"sound": "ui_tick", "t": 1.6, "vol": 0.55},
            {"sound": "data_pulse", "t": 2.8, "vol": 0.38},
        ]),
    ]

    # P5 Manim-Overlay zuerst einrechnen
    build_p5_hybrid(BASE / "p5" / "frames", BASE / "p5" / "overlay_png", BASE / "p5" / "hybrid_frames")

    heroes = []
    for pid, mp4_name, hero_f, sfx_events in specs:
        pdir = BASE / pid
        wav = pdir / "sfx.wav"
        sl.mix_events(sfx_events, total_dur_s=5.0, out_wav=wav, manifest_path=pdir / "sfx_manifest.json")
        src_frames = (pdir / "hybrid_frames") if pid == "p5" else (pdir / "frames")
        encode_mp4(src_frames, wav, BASE / mp4_name)
        hero_src = src_frames / f"frame_{hero_f:04d}.jpg"
        hero_dst = BASE / f"hero_{pid}.jpg"
        Image.open(hero_src).convert("RGB").save(hero_dst, quality=93)
        heroes.append((pid, Image.open(hero_dst).convert("RGB")))

    # 5er-Vergleichstafel (nebeneinander)
    w, h = heroes[0][1].size
    tw, th = 360, 640
    pad = 18
    head = 72
    canvas = Image.new("RGB", (tw * 5 + pad * 6, th + head + pad * 2), (242, 245, 249))
    draw = ImageDraw.Draw(canvas)
    f_title = ImageFont.truetype(FONT, 20, index=8)
    f_sub = ImageFont.truetype(FONT, 14, index=0)
    labels = [
        ("P1: Diebstahlsicherung", "Helle Alltagswelt · EAS"),
        ("P2: Induktionskochfeld", "Direktvergleich Stahl vs. Glas"),
        ("P3: Tiefseekabel", "Miniatur & 5-Schicht-Schnitt"),
        ("P4: Airbag & Gurtstraffer", "Filmische 3D-Zeitlupe"),
        ("P5: WLAN-Wohnung", "Isometrie + Manim-Hybrid"),
    ]
    for i, ((pid, im), (title, sub)) in enumerate(zip(heroes, labels)):
        x = pad + i * (tw + pad)
        draw.text((x, 16), title, font=f_title, fill=(20, 26, 36))
        draw.text((x, 42), sub, font=f_sub, fill=(85, 95, 110))
        canvas.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, head))

    sheet = BASE / "phase03_comparison_sheet.jpg"
    canvas.save(sheet, quality=92)
    print(f"SHEET_DONE: {sheet}")


if __name__ == "__main__":
    main()
