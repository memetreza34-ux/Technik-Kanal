"""Stage 7 Audio & Final MP4 Muxer for Interactive Studio Tape Measure (100 % code-synthesized Foley)."""

from __future__ import annotations

import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("/Volumes/T7/Technik-Ausgaben/interactive-studio-massband")
FONT = "/System/Library/Fonts/Avenir Next.ttc"
SR = 48000
DUR_S = 16.0


def synthesize_tape_measure_audio(out_wav: Path):
    n = int(DUR_S * SR)
    buf = [0.0] * n
    rng = random.Random(2026)
    bp1, bp2 = 0.0, 0.0

    for i in range(n):
        t = i / SR
        wn = rng.uniform(-1.0, 1.0)
        bp1 = 0.72 * bp1 + 0.28 * wn
        bp2 = 0.90 * bp2 + 0.10 * bp1
        hp = wn - bp1

        s = bp2 * 0.025  # warm workshop room tone

        # Beat 1 (0.1..3.5 s): metallic steel blade sliding out of mouth (fine high-freq scrape + subtle ratchet hum)
        if 0.05 <= t <= 3.6:
            env = math.sin(((t - 0.05) / 3.55) * math.pi)
            s += (hp * 0.14 + 0.04 * math.sin(2 * math.pi * 620.0 * t)) * env

        # Beat 2 (3.8..5.4 s): housing lift whoosh
        if 3.8 <= t <= 5.4:
            env = math.sin(((t - 3.8) / 1.6) * math.pi)
            s += bp2 * 0.22 * env

        # Beat 3 (6.2..10.5 s): winding coil tension (rising metallic spring creak/pitch!)
        if 6.2 <= t <= 10.6:
            u = (t - 6.2) / 4.4
            env = math.sin(u * math.pi)
            f_tens = 190.0 + 260.0 * u
            s += (0.08 * math.sin(2 * math.pi * f_tens * t) + hp * 0.08 * (0.4 + 0.6 * u)) * env

        # Beat 4b (11.2..13.4 s): FAST ELASTIC SNAP RETRACTION ZIIIIP!
        if 11.2 <= t <= 13.4:
            u = (t - 11.2) / 2.2
            speed = u ** 0.75
            f_zip = 420.0 + 1150.0 * speed
            s += (hp * 0.30 * (0.4 + 0.8 * speed) + 0.12 * math.sin(2 * math.pi * f_zip * t)) * min(1.0, u / 0.12)

        buf[i] = s

    # Discrete crisp mechanical impacts:
    def add_impact(t_hit: float, dur_ms: float, f1: float, f2: float, gain: float):
        i0 = int(t_hit * SR)
        m = int((dur_ms / 1000.0) * SR)
        for j in range(m):
            if i0 + j >= n:
                break
            tj = j / SR
            env = math.exp(-tj * (6.0 / (dur_ms / 1000.0)))
            buf[i0 + j] += (0.55 * math.sin(2 * math.pi * f1 * tj) + 0.35 * math.sin(2 * math.pi * f2 * tj) + 0.25 * rng.uniform(-1, 1) * math.exp(-tj * 400.0)) * env * gain

    add_impact(3.55, 22, 1850, 3900, 0.42)   # Thumb lock engages!
    add_impact(10.68, 24, 2400, 4600, 0.62)  # Thumb lock snaps UP!
    add_impact(13.40, 55, 340, 1450, 0.85)   # Chrome end-hook CLACKS into rubber bumper!
    add_impact(15.20, 42, 420, 1650, 0.45)   # Front shell clicks closed!

    peak = max(abs(x) for x in buf) or 1.0
    sc = 0.88 / peak if peak > 0.88 else 1.0
    raw = bytearray()
    for x in buf:
        raw.extend(struct.pack("<h", max(-32767, min(32767, int(x * sc * 32767)))))
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(raw))
    print("MASSBAND_AUDIO_DONE:", out_wav)


def main():
    wav = OUT / "massband_foley.wav"
    synthesize_tape_measure_audio(wav)

    out_mp4 = OUT / "Wisonaut_InteractiveStudio_Massband_1080x1920.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", "30", "-i", str(OUT / "frames/frame_%04d.jpg"),
            "-i", str(wav),
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print("MASSBAND_FINAL_MP4_DONE:", out_mp4)

    # 4-Stage Before/After Critique Progress Strip
    picks = [
        ("Vor Kritik (F55)", OUT / "stages/crit_01_pullout.png"),
        ("Nach Kritik (F55)", OUT / "stages/crit_v2_01_pullout.png"),
        ("Vor Kritik Makro (F295)", OUT / "stages/crit_03_macro_tension.png"),
        ("Nach Kritik Makro (F295)", OUT / "stages/crit_v2_03_macro_tension.png"),
    ]
    tw, th = 320, 568
    pad, top, cap = 18, 72, 38
    canvas = Image.new("RGB", (tw * 4 + pad * 5, top + cap + th + pad * 2), (242, 245, 249))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 22), "Interactive Studio · Maßband: Sichtbare Wirkung des blinden Art-Director-Kritikers", font=ImageFont.truetype(FONT, 22, index=8), fill=(18, 26, 38))
    fl = ImageFont.truetype(FONT, 16, index=8)
    for i, (lbl, p) in enumerate(picks):
        x = pad + i * (tw + pad)
        d.text((x, top + 8), lbl, font=fl, fill=(30, 40, 56))
        canvas.paste(Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), (x, top + cap))
    out_jpg = OUT / "Massband_Vorher_Nachher_Kritik.jpg"
    canvas.save(out_jpg, quality=92)
    print("CRITIQUE_STRIP_DONE:", out_jpg)


if __name__ == "__main__":
    main()
