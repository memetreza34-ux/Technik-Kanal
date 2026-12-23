"""Assembliert die drei Phase-04-Bewegungsproben (A: Blender 3D, B: Manim 2D, C: Hybrid) + Vergleichstafel."""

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

BASE = Path("/Volumes/T7/Technik-Ausgaben/phase04-approaches")
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def encode_frames(frames_dir: Path, wav_path: Path, out_mp4: Path, fps: int = 30):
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


def mux_mp4_audio(video_in: Path, wav_path: Path, out_mp4: Path):
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(video_in),
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"MP4_DONE: {out_mp4}")


def build_hybrid_frames(src_frames: Path, ov_dir: Path, dst_frames: Path, total_frames: int = 180):
    pngs = sorted(ov_dir.glob("frame_*.png"))
    if not pngs:
        raise FileNotFoundError(f"Keine PNGs in {ov_dir}")
    dst_frames.mkdir(parents=True, exist_ok=True)
    ov_cfg = [
        {
            "dir": str(ov_dir),
            "pattern": "frame_{:04d}.png",
            "start_frame": 1,
            "end_frame": min(total_frames, len(pngs)),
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
    print(f"HYBRID_DONE: {dst_frames} ({len(pngs)} overlay frames)")


def main():
    sfx_wav = BASE / "shared_sfx.wav"
    sl.mix_events(
        [
            {"sound": "room_tone_tech", "t": 0.0, "dur_s": 6.0, "vol": 0.30},
            {"sound": "plastic_slide", "t": 0.95, "dur_s": 1.1, "vol": 0.42},
            {"sound": "hum_50hz", "t": 1.6, "dur_s": 4.2, "vol": 0.28},
            {"sound": "valve_hiss", "t": 2.9, "dur_s": 2.4, "vol": 0.30},
            {"sound": "ui_tick", "t": 4.4, "vol": 0.55},
        ],
        total_dur_s=6.0,
        out_wav=sfx_wav,
        manifest_path=BASE / "sfx_manifest.json",
    )

    # Probe A (reines Blender 3D)
    encode_frames(BASE / "probe_a" / "frames", sfx_wav, BASE / "approach_a_blender3d.mp4")

    # Probe B (reines Manim 2D Motion Graphics)
    b_raw = sorted((BASE / "probe_b_manim").rglob("InductionMotionGraphic.mp4"))[-1]
    mux_mp4_audio(b_raw, sfx_wav, BASE / "approach_b_manim_mograph.mp4")

    # Probe C (Hybrid: Blender 3D + transparentes Manim-HUD)
    build_hybrid_frames(BASE / "probe_a" / "frames", BASE / "probe_c" / "overlay_png", BASE / "probe_c" / "frames")
    encode_frames(BASE / "probe_c" / "frames", sfx_wav, BASE / "approach_c_hybrid.mp4")

    # Vergleichstafel (Standbild bei t = 4,6 s = Frame 138)
    tmp_b = BASE / "hero_b.jpg"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", "4.6", "-i", str(BASE / "approach_b_manim_mograph.mp4"), "-frames:v", "1", str(tmp_b)],
        check=True,
    )
    im_a = Image.open(BASE / "probe_a" / "frames" / "frame_0138.jpg").convert("RGB")
    im_b = Image.open(tmp_b).convert("RGB")
    im_c = Image.open(BASE / "probe_c" / "frames" / "frame_0138.jpg").convert("RGB")

    tw, th = 480, 853
    pad, head = 24, 84
    canvas = Image.new("RGB", (tw * 3 + pad * 4, th + head + pad * 2), (242, 245, 249))
    draw = ImageDraw.Draw(canvas)
    f_t = ImageFont.truetype(FONT, 24, index=8)
    f_s = ImageFont.truetype(FONT, 16, index=0)
    for i, (im, title, sub) in enumerate([
        (im_a, "Ansatz A · Reines Blender 3D", "Szenenregie, Schnitt-Freilegung, Kamera"),
        (im_b, "Ansatz B · Manim 2D-Motion-Graphics", "Redaktionelle Grafik, Live-Werte, AC-Welle"),
        (im_c, "Ansatz C · Hybrid (3D + Manim HUD)", "Plastische Tiefe + präzise Infografik"),
    ]):
        x = pad + i * (tw + pad)
        draw.text((x, 18), title, font=f_t, fill=(20, 26, 36))
        draw.text((x, 48), sub, font=f_s, fill=(85, 95, 110))
        canvas.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, head))

    sheet = BASE / "phase04_comparison_sheet.jpg"
    canvas.save(sheet, quality=92)
    print(f"SHEET_DONE: {sheet}")


if __name__ == "__main__":
    main()
