"""Composite editorial typography + procedural mechanical SFX onto Sample A (Blender Planetary Gearset)."""

from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_BLENDER_LIB = Path("/Volumes/Mac-Projekte/Home/Technik/blender-lib")
if str(REPO_BLENDER_LIB) not in sys.path:
    sys.path.insert(0, str(REPO_BLENDER_LIB))

import sound_library as sl  # noqa: E402

BASE = Path("/Volumes/T7/Technik-Ausgaben/code-only-experiments/blender-planet")
FRAMES_DIR = BASE / "frames"
OUT_MP4 = Path("/Volumes/T7/Technik-Ausgaben/code-only-experiments/Wisonaut_CodeOnly_A_Planetengetriebe_1080x1920.mp4")
FONT = "/System/Library/Fonts/Avenir Next.ttc"

W, H, FPS = 1080, 1920, 30
DUR_S = 9.0
TOTAL_FRAMES = int(FPS * DUR_S)

INK = (18, 26, 38)
MUTED = (72, 86, 104)
CRIMSON = (176, 36, 34)
BRASS = (184, 128, 30)


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def main():
    sfx_wav = BASE / "planetary_sfx.wav"
    sl.mix_events(
        [
            {"sound": "room_tone_tech", "t": 0.0, "dur_s": DUR_S, "vol": 0.25},
            {"sound": "air_whoosh_soft", "t": 0.2, "dur_s": 1.1, "vol": 0.45},
            {"sound": "gear_whir", "t": 0.6, "dur_s": 2.0, "vol": 0.36},
            {"sound": "mech_click", "t": 2.55, "vol": 0.62},
            {"sound": "gear_whir", "t": 2.7, "dur_s": 3.0, "vol": 0.28},
            {"sound": "relay_snap", "t": 5.8, "vol": 0.58},
            {"sound": "gear_whir", "t": 5.9, "dur_s": 2.9, "vol": 0.52},
        ],
        total_dur_s=DUR_S,
        out_wav=sfx_wav,
        manifest_path=BASE / "sfx_manifest.json",
    )

    vid_only = BASE / "planetary_raw.mp4"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        str(vid_only),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    f_eye = ImageFont.truetype(FONT, 24, index=8)
    f_title = ImageFont.truetype(FONT, 72, index=8)
    f_sub = ImageFont.truetype(FONT, 32, index=4)
    f_lbl = ImageFont.truetype(FONT, 28, index=8)
    f_big = ImageFont.truetype(FONT, 54, index=8)

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        src = Image.open(FRAMES_DIR / f"frame_{f:04d}.png").convert("RGB")
        im = src.resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Clean Swiss-editorial top header on luminous ivory studio space
        a_hdr = ease(t / 0.25)
        ab = round(255 * a_hdr)
        d.text((74, 102), "100 % CODE · BLENDER CYCLES & INVOLUTEN-MATHE", font=f_eye, fill=(*CRIMSON, ab))
        tt = "PLANETENGETRIEBE"
        d.text((74, 140), tt, font=f_title, fill=(*INK, ab))
        tw = d.textlength(tt, font=f_title)
        d.text((74 + tw, 140), ".", font=f_title, fill=(*CRIMSON, ab))
        d.text((74, 224), "Wie 3 Zahnräder das Drehmoment vervierfachen.", font=f_sub, fill=(*MUTED, ab))

        # Exact live angle tracking mirroring build_planetary.py!
        if t < 2.4:
            theta_c = 0.25 * math.pi * ease(t / 2.4)
        elif t < 5.6:
            theta_c = 0.25 * math.pi + 0.35 * math.pi * ((t - 2.4) / 3.2)
        else:
            theta_c = 0.60 * math.pi + 0.90 * math.pi * ease((t - 5.6) / 3.4)
        theta_s = 4.0 * theta_c
        turns_s = theta_s / (2.0 * math.pi)
        turns_c = theta_c / (2.0 * math.pi)

        # Bottom translucent telemetry pill showing live 4 : 1 gear ratio!
        card_y0, card_y1 = 1605, 1790
        d.rounded_rectangle((72, card_y0, W - 72, card_y1), radius=28, fill=(255, 255, 255, 212), outline=(205, 210, 218, 220), width=2)

        d.text((112, card_y0 + 30), "SONNENRAD (Z=12)", font=f_lbl, fill=(*BRASS, 255))
        d.text((112, card_y0 + 76), f"{turns_s:.2f}× Umdr.", font=f_big, fill=(*INK, 255))

        d.text((W - 430, card_y0 + 30), "TRÄGER (AUSGANG)", font=f_lbl, fill=(*CRIMSON, 255))
        d.text((W - 430, card_y0 + 76), f"{turns_c:.2f}× Umdr.", font=f_big, fill=(*INK, 255))

        # Center ratio badge
        bx = W // 2
        d.text((bx - 36, card_y0 + 82), "4:1", font=ImageFont.truetype(FONT, 38, index=8), fill=(*MUTED, 255))

        im.alpha_composite(ov)
        proc.stdin.write(im.convert("RGB").tobytes())

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg-Encoding fehlgeschlagen")

    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(vid_only), "-i", str(sfx_wav),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
        ],
        check=True,
    )
    print(f"PLANETARY_DONE: {OUT_MP4}")


if __name__ == "__main__":
    main()
