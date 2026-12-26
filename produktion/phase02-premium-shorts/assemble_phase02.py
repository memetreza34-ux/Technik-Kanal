"""Phase 02 Audio & Playblast Assembler (100 % code-synthesized Foley + FFmpeg muxing + Comparison Sheets).

Erzeugt:
  1. Framegenaue mechanische Freilauf-Klicks aus `pawl_clicks.json` + Einrast-Klonk -> Playblast A MP4
  2. Realistisches Wasserfließen, Rohrgurgeln & subtiles Kanal-Brummen -> Playblast B MP4
  3. 6-Keyframe-Übersichtstafel für Konzept A, 6-Keyframe-Übersichtstafel für Konzept B
  4. Direkte Vergleichstafel (Phase 02 A & B vs. bisherige Wisonaut-Produktionen)
"""

from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("/Volumes/T7/Technik-Ausgaben/phase02-premium-shorts")
FONT = "/System/Library/Fonts/Avenir Next.ttc"
SR = 48000


def write_wav(path: Path, samples: list[float]):
    buf = bytearray()
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.88 / max(peak, 1e-5) if peak > 0.88 else 1.0
    for s in samples:
        v = max(-1.0, min(1.0, s * scale))
        buf.extend(struct.pack("<h", int(v * 32767)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(buf))


def synthesize_freehub_audio(clicks_json: Path, out_wav: Path):
    data = json.loads(clicks_json.read_text(encoding="utf-8"))
    dur = float(data["dur_s"])
    clicks = data["clicks"]
    lock_t = data.get("lock_time") or 9.25
    n = int(dur * SR)
    buf = [0.0] * n
    rng = random.Random(42)

    # Subtle outdoor bike-path breeze / tire roll bed
    lp = 0.0
    for i in range(n):
        t = i / SR
        wn = rng.uniform(-1.0, 1.0)
        lp = 0.96 * lp + 0.04 * wn
        # Tire roll louder in wide shots, quieter in macro
        macro_duck = 0.45 if 5.0 < t < 11.2 else 1.0
        buf[i] += lp * 0.06 * macro_duck

    # Frame-exact metallic brass-pawl clicks (sharp 14ms damped high-Q steel resonance!)
    click_len = int(0.018 * SR)
    for tc in clicks:
        i0 = int(tc * SR)
        # Slightly closer/crisper during macro!
        gain = 0.58 if 5.0 <= tc <= 9.3 else 0.34
        f_ring = 3650.0 + rng.uniform(-180.0, 180.0)
        f_body = 1480.0 + rng.uniform(-90.0, 90.0)
        for j in range(click_len):
            idx = i0 + j
            if idx >= n:
                break
            tj = j / SR
            env = math.exp(-tj * 340.0)
            imp = (0.55 * math.sin(2 * math.pi * f_ring * tj)
                   + 0.35 * math.sin(2 * math.pi * f_body * tj)
                   + 0.25 * rng.uniform(-1, 1) * math.exp(-tj * 900.0))
            buf[idx] += imp * env * gain

    # Single solid mechanical ENGAGEMENT THUNK at lock_t!
    i0 = int(lock_t * SR)
    for j in range(int(0.075 * SR)):
        idx = i0 + j
        if idx >= n:
            break
        tj = j / SR
        env = math.exp(-tj * 68.0)
        thunk = 0.65 * math.sin(2 * math.pi * 240.0 * tj) + 0.35 * math.sin(2 * math.pi * 920.0 * tj) * math.exp(-tj * 160.0)
        buf[idx] += thunk * env * 0.72

    # Gentle chain drive hum after engagement (9.3..13.5 s)
    for i in range(int(9.3 * SR), n):
        t = i / SR
        env = min(1.0, (t - 9.3) / 0.4) * min(1.0, (dur - t) / 0.5)
        buf[i] += (0.045 * math.sin(2 * math.pi * 165.0 * t) + 0.025 * math.sin(2 * math.pi * 330.0 * t)) * env

    write_wav(out_wav, buf)
    print(f"AUDIO_A_DONE: {out_wav} ({len(clicks)} synced pawl clicks)")


def synthesize_siphon_audio(dur_s: float, out_wav: Path):
    n = int(dur_s * SR)
    buf = [0.0] * n
    rng = random.Random(7)

    bp1, bp2 = 0.0, 0.0
    for i in range(n):
        t = i / SR
        wn = rng.uniform(-1.0, 1.0)
        # Water stream (0.1..4.2 s) -> smooth filtered pink-like rush + soft splash ripples
        w_env = max(0.0, min(1.0, (t - 0.1) / 0.35)) * max(0.0, min(1.0, (4.3 - t) / 0.65))
        bp1 = 0.84 * bp1 + 0.16 * wn
        bp2 = 0.94 * bp2 + 0.06 * bp1
        water = (bp1 - bp2 * 0.5) * 0.42 * w_env * (0.85 + 0.15 * math.sin(2 * math.pi * 6.5 * t))

        # Subtle cutaway slide (5.4..7.0 s)
        c_env = max(0.0, math.sin(max(0.0, min(1.0, (t - 5.4) / 1.6)) * math.pi))
        slide = bp2 * 0.18 * c_env

        # Soft hollow pipe resonance when sewer gas rises & hits water wall (8.2..11.8 s)
        g_env = max(0.0, min(1.0, (t - 8.2) / 0.5)) * max(0.0, min(1.0, (12.0 - t) / 0.6))
        gas_hum = (0.07 * math.sin(2 * math.pi * 92.0 * t) + 0.03 * math.sin(2 * math.pi * 138.0 * t)) * g_env

        # Gentle room tone
        room = bp2 * 0.035
        buf[i] = water + slide + gas_hum + room

    write_wav(out_wav, buf)
    print(f"AUDIO_B_DONE: {out_wav}")


def mux_playblast(frames_dir: Path, wav_path: Path, out_mp4: Path):
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", "30", "-i", str(frames_dir / "frame_%04d.jpg"),
            "-i", str(wav_path),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
    )
    print(f"PLAYBLAST_MP4_DONE: {out_mp4}")


def build_keyframe_sheet(kf_dir: Path, title: str, items: list[tuple[str, str]], out_jpg: Path):
    tw, th = 360, 640
    pad, top, cap = 20, 74, 38
    cols, rows = 3, 2
    cw = cols * tw + (cols + 1) * pad
    ch = top + rows * (cap + th + pad) + pad
    canvas = Image.new("RGB", (cw, ch), (244, 246, 250))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 22), title, font=ImageFont.truetype(FONT, 24, index=8), fill=(18, 26, 38))
    fl = ImageFont.truetype(FONT, 17, index=8)
    for idx, (fname, lbl) in enumerate(items):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = top + r * (cap + th + pad)
        d.text((x, y + 8), lbl, font=fl, fill=(36, 46, 62))
        im = Image.open(kf_dir / fname).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, y + cap))
    canvas.save(out_jpg, quality=92)
    print(f"KF_SHEET_DONE: {out_jpg}")


def build_comparison_sheet():
    items = [
        ("Alt · Kugelschreiber", Path("/Volumes/T7/Technik-Ausgaben/kugelschreiber-35s/Kugelschreiber-35s.mp4"), 10.0),
        ("Alt · Türschloss", Path("/Volumes/T7/Technik-Ausgaben/tuerschloss-58s/Tuerschloss-58s.mp4"), 16.0),
        ("Alt · Planetengetriebe", Path("/Volumes/T7/Technik-Ausgaben/code-only-experiments/Wisonaut_CodeOnly_A_Planetengetriebe_1080x1920.mp4"), 4.4),
        ("Phase 02 A · Freilauf (Makro)", OUT / "konzept_a_freilauf/keyframes/kf04_macro_ratchet.png", None),
        ("Phase 02 B · Siphon (Sperre)", OUT / "konzept_b_siphon/keyframes/kf05_gas_blocked.png", None),
    ]
    tw, th = 310, 551
    pad, top, cap = 18, 74, 42
    cw = len(items) * tw + (len(items) + 1) * pad
    ch = top + cap + th + pad * 2
    canvas = Image.new("RGB", (cw, ch), (242, 245, 249))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 22), "Phase 02 Vergleich: Bisherige Produktionen vs. Neue Konzepte A (Freilauf) & B (Siphon)", font=ImageFont.truetype(FONT, 22, index=8), fill=(18, 26, 38))
    fl = ImageFont.truetype(FONT, 15, index=8)
    for i, (lbl, src, ts) in enumerate(items):
        x = pad + i * (tw + pad)
        d.text((x, top + 10), lbl, font=fl, fill=(30, 40, 56))
        if ts is not None:
            tp = OUT / f"_tmp_cmp_{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.2f}", "-i", str(src), "-frames:v", "1", str(tp)], check=True)
            im = Image.open(tp).convert("RGB")
            tp.unlink(missing_ok=True)
        else:
            im = Image.open(src).convert("RGB")
        canvas.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, top + cap))
    out_jpg = OUT / "Phase02_Vergleich_Bisher_vs_Neu.jpg"
    canvas.save(out_jpg, quality=92)
    print(f"COMPARE_SHEET_DONE: {out_jpg}")


def main():
    # A
    a_dir = OUT / "konzept_a_freilauf"
    synthesize_freehub_audio(a_dir / "pawl_clicks.json", a_dir / "freilauf_audio.wav")
    if (a_dir / "playblast/frame_0001.jpg").exists():
        mux_playblast(a_dir / "playblast", a_dir / "freilauf_audio.wav", OUT / "Konzept_A_Fahrrad_Freilauf_Playblast_540x960.mp4")
    if (a_dir / "keyframes/kf01_establishing.png").exists():
        build_keyframe_sheet(
            a_dir / "keyframes",
            "Konzept A · Fahrrad-Freilauf — 6 Keyframes (1080×1920, Cycles Metal GPU)",
            [
                ("kf01_establishing.png", "1 · Alltag Radweg (F25)"),
                ("kf02_hub_approach.png", "2 · Annäherung Nabe (F115)"),
                ("kf03_cutaway_reveal.png", "3 · Freilegung Kassette (F150)"),
                ("kf04_macro_ratchet.png", "4 · Makro Rollen / Klick (F215)"),
                ("kf05_macro_lock.png", "5 · Makro Treten / Lock (F305)"),
                ("kf06_payoff.png", "6 · Payoff Beschleunigen (F385)"),
            ],
            OUT / "Konzept_A_Freilauf_Keyframes_6x.jpg",
        )

    # B
    b_dir = OUT / "konzept_b_siphon"
    synthesize_siphon_audio(13.5, b_dir / "siphon_audio.wav")
    if (b_dir / "playblast/frame_0001.jpg").exists():
        mux_playblast(b_dir / "playblast", b_dir / "siphon_audio.wav", OUT / "Konzept_B_Siphon_Playblast_540x960.mp4")
    if (b_dir / "keyframes/kf01_sink_water.png").exists():
        build_keyframe_sheet(
            b_dir / "keyframes",
            "Konzept B · Siphon — 6 Keyframes (1080×1920, Cycles Metal GPU)",
            [
                ("kf01_sink_water.png", "1 · Bad & Wasserstrahl (F35)"),
                ("kf02_under_vanity.png", "2 · Fahrt unters Becken (F140)"),
                ("kf03_cutaway_open.png", "3 · Rohrschnitt öffnet (F195)"),
                ("kf04_water_seal.png", "4 · Sperrwasser im Bogen (F235)"),
                ("kf05_gas_blocked.png", "5 · Kanalgas prallt ab (F305)"),
                ("kf06_payoff.png", "6 · Ruhiger Abschluss (F385)"),
            ],
            OUT / "Konzept_B_Siphon_Keyframes_6x.jpg",
        )

    if (a_dir / "keyframes/kf04_macro_ratchet.png").exists() and (b_dir / "keyframes/kf05_gas_blocked.png").exists():
        build_comparison_sheet()


if __name__ == "__main__":
    main()
