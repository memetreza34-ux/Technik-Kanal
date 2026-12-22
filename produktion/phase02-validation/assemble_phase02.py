"""Baut alle 3 Phase-02-Validierungs-MP4s + Vergleichstafel (inkl. SFX aus sound_library.py).

Aufruf:
  /Users/arman/.local/share/uv/tools/manim/bin/python produktion/phase02-validation/assemble_phase02.py
"""

from __future__ import annotations

import shutil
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

BASE = Path("/Volumes/T7/Technik-Ausgaben/phase02-validation")
FONT = "/System/Library/Fonts/Avenir Next.ttc"


def encode_frames_with_audio(frames_dir: Path, wav_path: Path, out_mp4: Path, fps: int = 30):
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-framerate", str(fps),
        "-i", str(frames_dir / "frame_%04d.jpg"),
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"MP4_DONE: {out_mp4}")


def build_sfx_test1(out_wav: Path, manifest: Path):
    sl.mix_events(
        events=[
            {"sound": "room_tone_tech", "t": 0.0, "dur_s": 2.0, "vol": 0.45},
            {"sound": "relay_snap", "t": 0.27, "vol": 0.72},
            {"sound": "spring_release", "t": 0.67, "vol": 0.60},
            {"sound": "mech_click", "t": 0.94, "vol": 0.85},
        ],
        total_dur_s=2.0,
        out_wav=out_wav,
        manifest_path=manifest,
    )


def build_sfx_test2(out_wav: Path, manifest: Path):
    sl.mix_events(
        events=[
            {"sound": "hum_50hz", "t": 0.0, "dur_s": 2.0, "vol": 0.35},
            {"sound": "ui_tick", "t": 0.10, "vol": 0.70},
            {"sound": "data_pulse", "t": 0.40, "vol": 0.65},
            {"sound": "relay_snap", "t": 0.27, "vol": 0.55},
            {"sound": "mech_click", "t": 0.94, "vol": 0.70},
        ],
        total_dur_s=2.0,
        out_wav=out_wav,
        manifest_path=manifest,
    )


def stage_manim_frames(manim_tmp: Path, dest_dir: Path) -> int:
    # Nutzt bereits extrahierte RGBA-PNGs oder extrahiert sie aus Manims transparentem .mov
    existing = sorted(dest_dir.glob("frame_*.png")) if dest_dir.exists() else []
    if existing:
        print(f"MANIM_READY: {len(existing)} frames in {dest_dir}")
        return len(existing)
    movs = sorted(manim_tmp.rglob("FieldWaveOverlay.mov"))
    if not movs:
        raise FileNotFoundError(f"Kein FieldWaveOverlay.mov in {manim_tmp} gefunden")
    dest_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(movs[-1]), "-pix_fmt", "rgba", str(dest_dir / "frame_%04d.png")],
        check=True,
    )
    pngs = sorted(dest_dir.glob("frame_*.png"))
    print(f"MANIM_STAGED: {len(pngs)} frames -> {dest_dir}")
    return len(pngs)


def build_hybrid_frames(src_frames: Path, ov_dir: Path, dst_frames: Path, total_frames: int = 60, ov_count: int = 54):
    dst_frames.mkdir(parents=True, exist_ok=True)
    end_f = min(total_frames, 3 + ov_count)
    ov_cfg = [
        {
            "dir": str(ov_dir),
            "pattern": "frame_{:04d}.png",
            "start_frame": 4,
            "end_frame": end_f,
            "offset": 1,
            "fit": "contain",
            "blend": "alpha",
            "on_missing": "error",
        }
    ]
    for f in range(1, total_frames + 1):
        base = Image.open(src_frames / f"frame_{f:04d}.jpg").convert("RGBA")
        out = compose.apply_overlays(base, ov_cfg, frame_num=f, fps=30.0, total_frames=total_frames)
        out.convert("RGB").save(dst_frames / f"frame_{f:04d}.jpg", quality=93)
    print(f"HYBRID_FRAMES_DONE: {dst_frames} ({total_frames} frames)")


def build_comparison_sheet(frame_num: int = 45):
    im_bright = Image.open(BASE / "test1_bright" / "frames" / f"frame_{frame_num:04d}.jpg").convert("RGB")
    im_hybrid = Image.open(BASE / "test2_hybrid" / "frames" / f"frame_{frame_num:04d}.jpg").convert("RGB")
    im_schema = Image.open(BASE / "test3_schema" / "frames" / f"frame_{frame_num:04d}.jpg").convert("RGB")

    w, h = im_bright.size
    pad = 24
    head = 76
    canvas = Image.new("RGB", (w * 3 + pad * 4, h + head + pad * 2), (242, 245, 249))
    draw = ImageDraw.Draw(canvas)
    f_title = ImageFont.truetype(FONT, 26, index=8)
    f_sub = ImageFont.truetype(FONT, 18, index=0)

    items = [
        (im_bright, "Test 1: Hell-Studio + Geometry QA", "Artikulierte Mechanik (EEVEE)"),
        (im_hybrid, "Test 2: Hybrid Blender + Manim", "Transparentes Alpha-Overlay (compose.py)"),
        (im_schema, "Test 3: Dunkles Technik-Schema", "Gleiche Mechanik, andere Bildwelt"),
    ]
    for i, (im, title, sub) in enumerate(items):
        x = pad + i * (w + pad)
        draw.text((x, 14), title, font=f_title, fill=(20, 26, 36))
        draw.text((x, 46), sub, font=f_sub, fill=(85, 95, 110))
        canvas.paste(im, (x, head))

    out = BASE / "phase02_comparison_sheet.jpg"
    canvas.save(out, quality=92)
    print(f"SHEET_DONE: {out}")


def main():
    sfx1 = BASE / "test1_bright" / "sfx.wav"
    sfx2 = BASE / "test2_hybrid" / "sfx.wav"
    build_sfx_test1(sfx1, BASE / "test1_bright" / "sfx_manifest.json")
    build_sfx_test2(sfx2, BASE / "test2_hybrid" / "sfx_manifest.json")

    encode_frames_with_audio(BASE / "test1_bright" / "frames", sfx1, BASE / "test1_kinematics_qa.mp4")

    ov_dir = BASE / "test2_hybrid" / "overlay_png"
    ov_count = stage_manim_frames(BASE / "manim_tmp", ov_dir)
    build_hybrid_frames(BASE / "test1_bright" / "frames", ov_dir, BASE / "test2_hybrid" / "frames", total_frames=60, ov_count=ov_count)
    encode_frames_with_audio(BASE / "test2_hybrid" / "frames", sfx2, BASE / "test2_hybrid_blender_manim.mp4")

    encode_frames_with_audio(BASE / "test3_schema" / "frames", sfx1, BASE / "test3_world_b_schema.mp4")
    build_comparison_sheet(frame_num=42)


if __name__ == "__main__":
    main()
