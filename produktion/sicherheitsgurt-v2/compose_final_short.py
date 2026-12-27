"""
compose_final_short.py – Synchronisiertes mechanisches Sounddesign, saubere Wort-Untertitel & Final-Mux
für das vollständige Wisonaut Sicherheitsgurt-Short (1080×1920, 30 fps, 56,0 s).

Erzeugt:
  - /Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2/sfx_track.wav
  - /Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2/subtitles.ass
  - /Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2/Wisonaut_Sicherheitsgurt_1080x1920_FINAL.mp4
  - /Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2/Wisonaut_Sicherheitsgurt_Pruefbogen.jpg
"""
from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

REPO_ROOT = Path("/Volumes/Mac-Projekte/Home/Technik")
PROD_DIR = REPO_ROOT / "produktion" / "sicherheitsgurt-v2"
VOICE_WAV = PROD_DIR / "audio" / "voiceover.wav"
CAPTIONS_JSON = PROD_DIR / "audio" / "captions.json"

OUT_BASE = Path("/Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2")
FRAMES_DIR = OUT_BASE / "frames"
SFX_WAV = OUT_BASE / "sfx_track.wav"
ASS_FILE = OUT_BASE / "subtitles.ass"
FINAL_MP4 = OUT_BASE / "Wisonaut_Sicherheitsgurt_1080x1920_FINAL.mp4"

SR = 48000
DURATION_S = 56.0
FPS = 30
TOTAL_FRAMES = int(DURATION_S * FPS)  # 1680


# ---------------------------------------------------------------------------
# 1. Prozedurales mechanisches Sounddesign (framegenau synchronisiert!)
# ---------------------------------------------------------------------------

def add_metallic_clack(buf, t_s: float, gain: float = 0.75, pitch_hz: float = 1650.0):
    """Sattes, hartes metallisches Sperrklinken-KLACK im Sägezahnkranz."""
    rng = random.Random(int(t_s * 1000))
    n_start = int(t_s * SR)
    dur_n = int(0.14 * SR)
    for i in range(dur_n):
        idx = n_start + i
        if idx >= len(buf):
            break
        dt = i / SR
        # Harter Impuls-Transient + 3 metallische Eigenmoden + kurzer Körper-Thump
        imp = math.exp(-dt * 180.0) * (rng.uniform(-1.0, 1.0) * 0.65)
        ring = (
            0.50 * math.sin(2.0 * math.pi * pitch_hz * dt) * math.exp(-dt * 42.0)
            + 0.30 * math.sin(2.0 * math.pi * (pitch_hz * 1.63) * dt) * math.exp(-dt * 58.0)
            + 0.25 * math.sin(2.0 * math.pi * 240.0 * dt) * math.exp(-dt * 34.0)
        )
        buf[idx] += gain * (imp + ring)


def add_belt_webbing_slide(buf, t0_s: float, t1_s: float, gain: float = 0.16, fast: bool = False):
    """Realistisches gedämpftes Gewebe-Abrollrauschen des Sicherheitsgurts."""
    rng = random.Random(int(t0_s * 1000) + (99 if fast else 1))
    n0, n1 = int(t0_s * SR), int(t1_s * SR)
    lp = 0.0
    hp = 0.0
    prev = 0.0
    alpha_lp = 0.28 if fast else 0.14
    for idx in range(n0, min(n1, len(buf))):
        u = (idx - n0) / max(1, (n1 - n0))
        env = math.sin(min(1.0, u / 0.15) * math.pi * 0.5) * math.sin(min(1.0, (1.0 - u) / 0.18) * math.pi * 0.5)
        x = rng.uniform(-1.0, 1.0)
        lp = lp + alpha_lp * (x - lp)
        hp = 0.86 * (hp + lp - prev)
        prev = lp
        # Feine Geweberippen-Modulation
        rib = 0.75 + 0.25 * math.sin(2.0 * math.pi * (55.0 if fast else 24.0) * (idx / SR))
        buf[idx] += gain * env * rib * hp


def add_cover_slide(buf, t0_s: float, t1_s: float, gain: float = 0.18):
    """Dezentes Kunststoff-/Mechanik-Gleiten beim Wegfahren der B-Säulen-Verkleidung."""
    rng = random.Random(4201)
    n0, n1 = int(t0_s * SR), int(t1_s * SR)
    lp = 0.0
    for idx in range(n0, min(n1, len(buf))):
        u = (idx - n0) / max(1, (n1 - n0))
        env = math.sin(u * math.pi)
        x = rng.uniform(-1.0, 1.0)
        lp = lp + 0.08 * (x - lp)
        tone = 0.22 * math.sin(2.0 * math.pi * (140.0 + 90.0 * u) * (idx / SR))
        buf[idx] += gain * env * (lp * 1.4 + tone)


def add_ball_roll(buf, t0_s: float, t1_s: float, gain: float = 0.24):
    """Feines metallisches Rollen der Chromstahl-Kugel auf der Sensor-Rampe."""
    rng = random.Random(7702)
    n0, n1 = int(t0_s * SR), int(t1_s * SR)
    lp = 0.0
    for idx in range(n0, min(n1, len(buf))):
        u = (idx - n0) / max(1, (n1 - n0))
        dt = (idx - n0) / SR
        env = math.sin(u * math.pi)
        x = rng.uniform(-1.0, 1.0)
        lp = lp + 0.22 * (x - lp)
        freq = 520.0 + 380.0 * u
        rumble = 0.45 * math.sin(2.0 * math.pi * freq * dt) + 0.35 * lp
        buf[idx] += gain * env * rumble


def add_spring_release(buf, t_s: float, gain: float = 0.42):
    """Helles metallisches Feder-Schnappen beim Lösen der Sperrklinke."""
    n0 = int(t_s * SR)
    dur_n = int(0.22 * SR)
    for i in range(dur_n):
        idx = n0 + i
        if idx >= len(buf):
            break
        dt = i / SR
        sig = (
            0.55 * math.sin(2.0 * math.pi * (1280.0 + 420.0 * dt) * dt) * math.exp(-dt * 24.0)
            + 0.35 * math.sin(2.0 * math.pi * 2450.0 * dt) * math.exp(-dt * 38.0)
        )
        buf[idx] += gain * sig


def add_ratchet_ticks(buf, t0_s: float, t1_s: float, rate_hz: float = 4.2, gain: float = 0.14):
    """Sehr leises, präzises Freilauf-Drehgeräusch (subtile Mechanik-Textur)."""
    t = t0_s
    while t < t1_s:
        add_metallic_clack(buf, t, gain=gain, pitch_hz=2850.0)
        t += 1.0 / rate_hz


def generate_sfx_wav():
    n_total = int(DURATION_S * SR)
    buf = [0.0] * n_total

    # Sehr dezente, warme Autoinnenraum-Grundatmosphäre (kaum hörbar, verhindert digitale Stille)
    rng = random.Random(101)
    lp = 0.0
    for i in range(n_total):
        lp = lp + 0.015 * (rng.uniform(-1.0, 1.0) - lp)
        buf[i] += 0.012 * lp

    # Shot 1: Langsames Ziehen (0.2..3.3s), schneller Ruck (3.65..4.20s), hartes Blockieren KLACK (4.20s!)
    add_belt_webbing_slide(buf, 0.20, 3.30, gain=0.18, fast=False)
    add_belt_webbing_slide(buf, 3.65, 4.22, gain=0.34, fast=True)
    add_metallic_clack(buf, 4.20, gain=0.88, pitch_hz=1520.0)

    # Shot 2: Animierte Freilegung der Verkleidung (9.35..11.90s)
    add_cover_slide(buf, 9.35, 11.90, gain=0.22)

    # Shot 3: Gleichmäßiges freies Drehen (16.30..21.75s)
    add_belt_webbing_slide(buf, 16.40, 21.70, gain=0.14, fast=False)
    add_ratchet_ticks(buf, 16.60, 21.60, rate_hz=3.6, gain=0.09)

    # Shot 4: Brems-Sensor Makro – Kugel rollt Rampe hoch (28.95..31.35s) -> hartes Verriegelungs-KLACK (31.38s!)
    add_belt_webbing_slide(buf, 22.00, 31.30, gain=0.11, fast=False)
    add_ball_roll(buf, 28.95, 31.35, gain=0.30)
    add_metallic_clack(buf, 31.38, gain=0.92, pitch_hz=1620.0)

    # Shot 5: Kurz entspannen (35.8s), schneller Ruck (42.75..43.60s) -> Trägheits-KLACK (43.58s!)
    add_spring_release(buf, 35.85, gain=0.32)
    add_belt_webbing_slide(buf, 42.75, 43.60, gain=0.36, fast=True)
    add_metallic_clack(buf, 43.58, gain=0.90, pitch_hz=1710.0)

    # Shot 6: Kurz locker lassen -> Feder zieht Sperre zurück (49.55s) -> freies sanftes Laufen (51.0..55.2s)
    add_spring_release(buf, 49.55, gain=0.45)
    add_belt_webbing_slide(buf, 51.00, 55.20, gain=0.14, fast=False)

    # Soft-Clipping Schutz & 16-bit PCM Export
    with wave.open(str(SFX_WAV), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        samples_i16 = [max(-32767, min(32767, int(math.tanh(s) * 28000))) for s in buf]
        wf.writeframes(struct.pack("<" + "h" * len(samples_i16), *samples_i16))
    print("SFX WAV SAVED:", SFX_WAV)


# ---------------------------------------------------------------------------
# 2. Dezente, perfekt lesbare Untertitel (2–4 Wörter pro Phrase aus captions.json)
# ---------------------------------------------------------------------------

def fmt_ass_time(ms: float) -> str:
    cs = max(0, int(round(ms / 10.0)))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    cs %= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def generate_ass_subtitles():
    caps = json.loads(CAPTIONS_JSON.read_text(encoding="utf-8"))
    words = caps if isinstance(caps, list) else caps.get("captions", caps.get("words", []))
    # Gruppiere in kompakte 3-Wort-Phrasen (bzw. Satzende) – sauber lesbar, null Überladung!
    chunks = []
    cur = []
    for w in words:
        txt = w.get("text", "").strip()
        if not txt:
            continue
        cur.append((txt, float(w.get("startMs", 0)), float(w.get("endMs", 0))))
        if len(cur) >= 3 or txt[-1] in ".?!,:–":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: WisonautSub,Helvetica Neue,58,&H00FFFFFF,&H0000B4FF,&H00121418,&H80000000,-1,0,0,0,100,100,0.5,0,1,4.5,2.0,2,70,70,255,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for idx, ch in enumerate(chunks):
        st = ch[0][1]
        en = ch[-1][2]
        if idx + 1 < len(chunks):
            next_st = chunks[idx + 1][1][1] if False else chunks[idx + 1][0][1]
            en = min(en + 140.0, max(en, next_st - 20.0))
        text = " ".join(w[0] for w in ch).replace("{", "").replace("}", "")
        lines.append(f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},WisonautSub,,0,0,0,,{text}\n")

    ASS_FILE.write_text("".join(lines), encoding="utf-8")
    print(f"ASS SUBTITLES SAVED: {ASS_FILE} ({len(chunks)} Phrasen)")


# ---------------------------------------------------------------------------
# 3. Final FFmpeg Mux (Frames + Voiceover + Sidechain-Ducked SFX + Subtitles)
# ---------------------------------------------------------------------------

def mux_final_video():
    frame_count = len(list(FRAMES_DIR.glob("frame_*.jpg")))
    if frame_count < TOTAL_FRAMES:
        raise RuntimeError(f"Unvollständige Frames: {frame_count}/{TOTAL_FRAMES} in {FRAMES_DIR}")

    ass_escaped = str(ASS_FILE).replace("\\", "/").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
        "-i", str(VOICE_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex",
        (
            f"[0:v]ass='{ass_escaped}',format=yuv420p[vout];"
            "[1:a]aresample=48000,apad=whole_dur=56.0,volume=1.05,asplit=2[vo_sc][vo_mix];"
            "[2:a]aresample=48000,volume=0.85[sfx];"
            "[sfx][vo_sc]sidechaincompress=threshold=0.04:ratio=3.5:attack=15:release=180[sfx_duck];"
            "[vo_mix][sfx_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.84:attack=5:release=50[aout]"
        ),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-t", f"{DURATION_S:.2f}",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, check=True)
    print("FINAL MP4 SAVED:", FINAL_MP4)


def main():
    generate_sfx_wav()
    generate_ass_subtitles()
    mux_final_video()


if __name__ == "__main__":
    main()
