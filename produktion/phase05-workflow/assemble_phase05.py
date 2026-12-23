"""Assembliert alle drei Phase-05-MP4-Vorschauen (A: R3F/Remotion, B: Blender CC0, C: Hybrid CC0+Manim) + Vergleichstafel."""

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

BASE = Path("/Volumes/T7/Technik-Ausgaben/phase05-workflow")
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def encode_frames(frames_dir: Path, wav_path: Path, out_mp4: Path, fps: int = 30):
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", str(fps),
            "-i", str(frames_dir / "frame_%04d.jpg"),
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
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
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"MP4_DONE: {out_mp4}")


def build_hybrid(src_frames: Path, ov_dir: Path, dst_frames: Path, total_frames: int = 270):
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
    wav = BASE / "phase05_sfx.wav"
    sl.mix_events(
        [
            {"sound": "room_tone_home", "t": 0.0, "dur_s": 9.0, "vol": 0.28},
            {"sound": "relay_snap", "t": 1.25, "vol": 0.72},
            {"sound": "hum_50hz", "t": 1.35, "dur_s": 6.8, "vol": 0.16},
            {"sound": "ui_tick", "t": 2.7, "vol": 0.50},
            {"sound": "ui_tick", "t": 3.6, "vol": 0.50},
            {"sound": "data_pulse", "t": 5.8, "vol": 0.48},
        ],
        total_dur_s=9.0,
        out_wav=wav,
        manifest_path=BASE / "sfx_manifest.json",
    )

    # Test A: Remotion + Three.js + React Three Fiber + CC0 GLTF
    mux_mp4_audio(BASE / "test_a_raw.mp4", wav, BASE / "test_a_remotion_r3f.mp4")

    # Test B: Blender 5.2 + CC0 GLTF
    encode_frames(BASE / "test_b" / "frames", wav, BASE / "test_b_blender_cc0.mp4")

    # Test C: Hybrid (Blender CC0 + Manim Energiefluss-Overlay)
    build_hybrid(BASE / "test_b" / "frames", BASE / "test_c" / "overlay_png", BASE / "test_c" / "frames", total_frames=270)
    encode_frames(BASE / "test_c" / "frames", wav, BASE / "test_c_hybrid_cc0_manim.mp4")

    # Vergleichstafel bei t = 6,8 s (Frame 204)
    tmp_a = BASE / "hero_a.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "6.8", "-i", str(BASE / "test_a_remotion_r3f.mp4"), "-frames:v", "1", str(tmp_a)], check=True)
    im_a = Image.open(tmp_a).convert("RGB")
    im_b = Image.open(BASE / "test_b" / "frames" / "frame_0204.jpg").convert("RGB")
    im_c = Image.open(BASE / "test_c" / "frames" / "frame_0204.jpg").convert("RGB")

    tw, th = 480, 853
    pad, head = 24, 86
    canvas = Image.new("RGB", (tw * 3 + pad * 4, th + head + pad * 2), (242, 245, 249))
    dr = ImageDraw.Draw(canvas)
    f_t = ImageFont.truetype(FONT, 22, index=8)
    f_s = ImageFont.truetype(FONT, 15, index=0)
    for i, (im, title, sub) in enumerate([
        (im_a, "Test A · Remotion + R3F + CC0", "Helles Studio, React-Motion-Design"),
        (im_b, "Test B · Blender 5.2 + CC0", "Dunkles Studio, HDRI, Wärmepartikel"),
        (im_c, "Test C · Hybrid (CC0 + Manim)", "Echte 3D-Assets + Energiefluss-Grafik"),
    ]):
        x = pad + i * (tw + pad)
        dr.text((x, 18), title, font=f_t, fill=(20, 26, 36))
        dr.text((x, 48), sub, font=f_s, fill=(85, 95, 110))
        canvas.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, head))

    sheet = BASE / "phase05_comparison_sheet.jpg"
    canvas.save(sheet, quality=92)
    print(f"SHEET_DONE: {sheet}")


if __name__ == "__main__":
    main()
