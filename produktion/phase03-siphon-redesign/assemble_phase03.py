"""Phase 03 Audio + Motion Muxing + Direct Phase 02 vs Phase 03 Comparison Sheet."""

from __future__ import annotations

import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("/Volumes/T7/Technik-Ausgaben/phase03-siphon-redesign")
FONT = "/System/Library/Fonts/Avenir Next.ttc"
SR = 48000
DUR_S = 11.5


def synthesize_siphon_v3_audio(out_wav: Path):
    n = int(DUR_S * SR)
    buf = bytearray()
    rng = random.Random(11)
    bp1, bp2 = 0.0, 0.0
    for i in range(n):
        t = i / SR
        wn = rng.uniform(-1.0, 1.0)
        bp1 = 0.84 * bp1 + 0.16 * wn
        bp2 = 0.94 * bp2 + 0.06 * bp1

        # Water flow (0.1..3.5 s)
        w_env = max(0.0, min(1.0, (t - 0.1) / 0.3)) * max(0.0, min(1.0, (3.6 - t) / 0.5))
        water = (bp1 - bp2 * 0.5) * 0.40 * w_env * (0.85 + 0.15 * math.sin(2 * math.pi * 6.0 * t))

        # Cutaway slide (3.5..4.9 s)
        c_env = max(0.0, math.sin(max(0.0, min(1.0, (t - 3.5) / 1.4)) * math.pi))
        slide = bp2 * 0.16 * c_env

        # Blocked sewer hum (5.8..8.2 s) -> opens into eerie airy draft when dry (8.8..11.5 s)
        g_env = max(0.0, min(1.0, (t - 5.8) / 0.45)) * max(0.0, min(1.0, (DUR_S - t) / 0.45))
        dry_boost = max(0.0, min(1.0, (t - 8.7) / 0.8))
        hum = (0.06 * math.sin(2 * math.pi * (88.0 + 34.0 * dry_boost) * t) + 0.10 * dry_boost * bp1) * g_env

        val = max(-0.92, min(0.92, water + slide + hum + bp2 * 0.03))
        buf.extend(struct.pack("<h", int(val * 32767)))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(buf))
    print("AUDIO_V3_DONE:", out_wav)


def build_sheets():
    # 1. 3-Keyframe strip for Variant A
    def make_3x(kf_dir: Path, title: str, items, out_jpg: Path):
        tw, th = 400, 711
        pad, top, cap = 22, 74, 38
        canvas = Image.new("RGB", (tw * 3 + pad * 4, top + cap + th + pad * 2), (244, 246, 250))
        d = ImageDraw.Draw(canvas)
        d.text((pad, 22), title, font=ImageFont.truetype(FONT, 24, index=8), fill=(18, 26, 38))
        fl = ImageFont.truetype(FONT, 17, index=8)
        for i, (fn, lbl) in enumerate(items):
            x = pad + i * (tw + pad)
            d.text((x, top + 8), lbl, font=fl, fill=(36, 46, 62))
            canvas.paste(Image.open(kf_dir / fn).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, top + cap))
        canvas.save(out_jpg, quality=92)
        print("STRIP_DONE:", out_jpg)

    make_3x(
        OUT / "var_a_stylized3d/keyframes",
        "Phase 03 · Variante A (Premium Stylized 3D) — 3 Keyframes (1080×1920, Cycles Metal GPU)",
        [
            ("kf01_sink_brass.png", "1 · Petrol-Bad, Messing-Hahn & Wasser"),
            ("kf02_water_blocked.png", "2 · Sperrwasser blockiert Kanalgas"),
            ("kf03_dry_breakthrough.png", "3 · Ausgetrocknet: Gas steigt auf"),
        ],
        OUT / "Variante_A_Stylized3D_Keyframes_3x.jpg",
    )
    make_3x(
        OUT / "var_b_motion25d/keyframes",
        "Phase 03 · Variante B (Moderne 2.5D-Motion-Illustration) — 3 Keyframes (1080×1920, Remotion)",
        [
            ("kf01_sink_flow.png", "1 · Architektur-Bad & Wasserstrahl"),
            ("kf02_water_sealed.png", "2 · Wasserverschluss dicht"),
            ("kf03_dry_breakthrough.png", "3 · Ausgetrocknet: Geruch frei"),
        ],
        OUT / "Variante_B_Motion25D_Keyframes_3x.jpg",
    )

    # 2. Direct Comparison: Phase 02 Siphon vs Phase 03 Var A vs Phase 03 Var B (2 rows: Sealed & Dry/Opening)
    tw, th = 380, 675
    pad, top, cap = 22, 76, 42
    cols = [
        ("Phase 02 (Alt) · Blasses Bad & Gas-Kugeln", Path("/Volumes/T7/Technik-Ausgaben/phase02-premium-shorts/konzept_b_siphon/keyframes/kf05_gas_blocked.png")),
        ("Phase 03 · Variante A (Premium Stylized 3D)", OUT / "var_a_stylized3d/keyframes/kf02_water_blocked.png"),
        ("Phase 03 · Variante B (2.5D-Illustration)", OUT / "var_b_motion25d/keyframes/kf02_water_sealed.png"),
    ]
    canvas = Image.new("RGB", (tw * 3 + pad * 4, top + cap + th + pad * 2), (242, 245, 249))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 22), "Direktvergleich Siphon: Phase 02 vs. Phase 03 Variante A (3D) & Variante B (2.5D)", font=ImageFont.truetype(FONT, 23, index=8), fill=(18, 26, 38))
    fl = ImageFont.truetype(FONT, 16, index=8)
    for i, (lbl, p) in enumerate(cols):
        x = pad + i * (tw + pad)
        d.text((x, top + 10), lbl, font=fl, fill=(30, 40, 56))
        canvas.paste(Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, top + cap))
    out_cmp = OUT / "Phase02_vs_Phase03_Siphon_Vergleich.jpg"
    canvas.save(out_cmp, quality=92)
    print("COMPARE_DONE:", out_cmp)


def main():
    wav = OUT / "siphon_v3_audio.wav"
    synthesize_siphon_v3_audio(wav)

    # Mux Variant B (full 1080x1920!)
    raw_b = OUT / "var_b_motion25d/var_b_raw.mp4"
    if raw_b.exists():
        out_b = OUT / "Siphon_Phase03_Variante_B_Motion25D_1080x1920.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw_b), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_b)], check=True)
        print("FINAL_B_DONE:", out_b)

    # Mux Variant A (540x960 EEVEE motion sample)
    fr_a = OUT / "var_a_stylized3d/frames"
    if (fr_a / "frame_0001.jpg").exists():
        out_a = OUT / "Siphon_Phase03_Variante_A_Stylized3D_540x960.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", str(fr_a / "frame_%04d.jpg"), "-i", str(wav), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_a)], check=True)
        print("FINAL_A_DONE:", out_a)

    build_sheets()


if __name__ == "__main__":
    main()
