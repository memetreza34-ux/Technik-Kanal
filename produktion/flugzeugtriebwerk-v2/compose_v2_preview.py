"""
compose_v2_preview.py – Synchronisierte Motion-Graphics-Overlays (Live-Balken, Live-Druck-/Temp-Zähler,
Wellen-Kreislauf-Schema, wortgenaue Gold-Highlight-Untertitel), dynamische Musik, kausale Turbofan-SFX,
Final-Mux (720×1280 HD-Vorschau, 30 fps, 93,50 s) & Post-AAC-Audio-QA für Episode 1 V2.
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
PROJ_DIR = REPO_ROOT / "produktion" / "flugzeugtriebwerk-v2"
VOICE_WAV = PROJ_DIR / "audio" / "voiceover.wav"
CAPTIONS_JSON = PROJ_DIR / "audio" / "captions.json"

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2")
FRAMES_DIR = OUT_DIR / "frames"
MUSIC_WAV = OUT_DIR / "music_v2_93s.wav"
SFX_WAV = OUT_DIR / "sfx_v2_93s.wav"
SUBS_ASS = OUT_DIR / "wisonaut_v2_motion_subs.ass"
PREVIEW_MP4 = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_V2_Vorschau_720x1280.mp4"
QA_SHEET = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_V2_12Frames_QA.jpg"

SR = 48000
DUR_S = 93.50
TOTAL_FRAMES = 2805


def write_wav_mono(path: Path, samples: list[float]):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        i16 = [max(-32767, min(32767, int(math.tanh(s) * 26000))) for s in samples]
        wf.writeframes(struct.pack("<" + "h" * len(i16), *i16))


def generate_music_bed():
    n = int(DUR_S * SR)
    buf = [0.0] * n
    chords = [
        (164.81, 196.00, 246.94, 329.63),  # Em
        (130.81, 196.00, 261.63, 329.63),  # C
        (196.00, 246.94, 293.66, 392.00),  # G
        (146.83, 220.00, 293.66, 369.99),  # D
    ]
    bpm = 108.0
    beat_s = 60.0 / bpm
    for i in range(n):
        t = i / SR
        if t < 0.7:
            env = t / 0.7
        elif 49.0 <= t < 50.0:
            env = 1.0 - 0.55 * ((t - 49.0) / 1.0)
        elif 50.0 <= t < 51.4:
            env = 0.45 + 0.55 * ((t - 50.0) / 1.4)
        elif t > DUR_S - 2.6:
            env = max(0.0, (DUR_S - t) / 2.6)
        else:
            env = 1.0
        bar_idx = int(t / (beat_s * 4.0)) % len(chords)
        c = chords[2] if t >= 84.5 else chords[bar_idx]
        pad = sum(0.12 * math.sin(2.0 * math.pi * f * t) for f in c[:3])
        sub_t = t % (beat_s * 0.5)
        pluck_f = c[int(t / (beat_s * 0.5)) % len(c)] * 2.0
        pluck = 0.14 * math.exp(-sub_t * 11.5) * math.sin(2.0 * math.pi * pluck_f * t)
        q_t = t % beat_s
        pulse = 0.11 * math.exp(-q_t * 15.0) * math.sin(2.0 * math.pi * (c[0] * 0.5) * t)
        buf[i] = env * 0.28 * (pad + pluck + pulse)
    write_wav_mono(MUSIC_WAV, buf)
    print("V2 MUSIC SAVED:", MUSIC_WAV)


def generate_causal_sfx():
    n = int(DUR_S * SR)
    buf = [0.0] * n
    rng = random.Random(2027)
    lp_rumble = 0.0
    lp_air = 0.0
    ph_fan = 0.0
    ph_comp = 0.0
    ph_turb = 0.0
    for i in range(n):
        t = i / SR
        w = rng.uniform(-1.0, 1.0)
        lp_rumble = 0.985 * lp_rumble + 0.015 * w
        lp_air = 0.92 * lp_air + 0.08 * w
        val = 0.0

        # B01-B03 (0..14.25s): Spool-up & Übergang
        if t < 14.25:
            env = min(1.0, t / 0.5) * min(1.0, (14.25 - t) / 0.4)
            ph_fan += 2.0 * math.pi * (145.0 + 165.0 * (t / 14.25)) / SR
            val += env * (0.30 * lp_rumble + 0.09 * math.sin(ph_fan) + 0.05 * lp_air)
        # B04-B07 (14.25..34.95s): Fan-Sog, Verkleidung öffnet (17.8..20.2s), kalter Nebenstrom
        elif t < 34.95:
            env = min(1.0, (t - 14.25) / 0.3) * min(1.0, (34.95 - t) / 0.3)
            ph_fan += 2.0 * math.pi * 168.0 / SR
            val += env * (0.24 * lp_air + 0.07 * math.sin(ph_fan))
            if 17.8 <= t <= 20.2:
                st = (t - 17.8) / 2.4
                val += math.sin(math.pi * st) * 0.14 * math.sin(2.0 * math.pi * (260.0 + 130.0 * st) * t)
        # B08-B09 (34.95..49.45s): Ansteigendes Verdichter-Pfeifen (1x -> 40x)
        elif t < 49.45:
            u = (t - 34.95) / 14.5
            env = min(1.0, (t - 34.95) / 0.3) * min(1.0, (49.45 - t) / 0.3)
            ph_comp += 2.0 * math.pi * (400.0 + 560.0 * u) / SR
            val += env * (0.13 * math.sin(ph_comp) + 0.05 * math.sin(ph_comp * 1.5) + 0.14 * lp_air)
        # B10-B11 (49.45..61.80s): Kerosin-Zischen + ruhiges, kontinuierliches Brennen (KEIN Explosionsknall!)
        elif t < 61.80:
            env = min(1.0, (t - 49.45) / 0.4) * min(1.0, (61.80 - t) / 0.3)
            hiss = 0.22 * lp_air if t < 52.8 else 0.14 * lp_air
            burn = 0.46 * lp_rumble if t >= 52.5 else 0.22 * lp_rumble
            val += env * (burn + hiss)
        # B12-B13 (61.80..78.20s): Hochdrehende Turbine + resonanter Wellen-Antrieb
        elif t < 78.20:
            env = min(1.0, (t - 61.80) / 0.3) * min(1.0, (78.20 - t) / 0.3)
            ph_turb += 2.0 * math.pi * 320.0 / SR
            val += env * (0.26 * lp_rumble + 0.16 * lp_air + 0.09 * math.sin(ph_turb))
        # B14 (78.20..93.50s): Doppelschub & Steigflug
        else:
            u = (t - 78.20) / 15.3
            env = min(1.0, (t - 78.20) / 0.35) * max(0.0, (93.50 - t) / 1.8)
            val += env * (0.46 * lp_rumble + 0.24 * lp_air * (1.0 - 0.35 * u))

        buf[i] = val * 0.50
    write_wav_mono(SFX_WAV, buf)
    print("V2 SFX SAVED:", SFX_WAV)


def fmt_ass_time(ms: float) -> str:
    cs = int(round(max(0.0, ms) / 10.0))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def build_synced_motion_ass():
    """Erzeugt wortgenaue Untertitel + dynamisch animierte Motion-Graphics-Anzeigen (Live-Zähler & Split-Balken!)."""
    words = json.loads(CAPTIONS_JSON.read_text())
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or w["text"].endswith((".", "?", "!", ":", "–")):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: WisonautSub,Helvetica Neue,44,&H00FFFFFF,&H00FFFFFF,&H0012161E,&H88000000,-1,0,0,0,100,100,0,0,1,3.2,1.8,2,46,46,205,1
Style: MotionTitle,Helvetica Neue,30,&H0048C9F7,&H00FFFFFF,&H000D131D,&H99000000,-1,0,0,0,100,100,1.2,0,1,2.6,1.5,8,40,40,105,1
Style: MotionCyan,Helvetica Neue,30,&H00FFE020,&H00FFFFFF,&H000D131D,&H99000000,-1,0,0,0,100,100,1.0,0,1,2.6,1.5,8,40,40,155,1
Style: MotionHot,Helvetica Neue,30,&H002068FF,&H00FFFFFF,&H000D131D,&H99000000,-1,0,0,0,100,100,1.0,0,1,2.6,1.5,8,40,40,155,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # 1. Exakt sprachsynchrone Motion-Graphics-Beats (oben im sicheren Blickfeld, animiert!)
    static_beats = [
        (2.60,  4.85, "MotionTitle", "> 100 SPORTWAGEN AN KRAFT"),
        (6.20,  9.55, "MotionHot",   "HEISSER FEUERSTRAHL  ≈  NUR 20 % SCHUB"),
        (11.10, 14.20, "MotionTitle", "300 TONNEN FLUGZEUG"),
        (17.70, 22.10, "MotionCyan",  "> 1 TONNE LUFT / SEK  →  2 STRÖME"),
        (25.10, 30.40, "MotionCyan",  "90 % KALT (NEBENSTROM)  ·  10 % KERN"),
        (30.60, 34.90, "MotionCyan",  "KALTER NEBENSTROM  =  ~80 % SCHUB"),
        (52.80, 56.55, "MotionHot",   "KONTINUIERLICHE VERBRENNUNG"),
        (56.70, 61.75, "MotionHot",   "~2.000 °C  ·  STETIGE EXPANSION →"),
        (65.10, 71.15, "MotionTitle", "TURBINE  =  UMGEKEHRTES WINDRAD"),
        (71.25, 78.15, "MotionTitle", "TURBINE  →  STAHLWELLE  →  VERDICHTER & FAN"),
        (84.50, 89.20, "MotionTitle", "← SCHUB  (RÜCKSTOSSPRINZIP)"),
    ]
    for t0, t1, st, txt in static_beats:
        lines.append(
            f"Dialogue: 1,{fmt_ass_time(t0*1000)},{fmt_ass_time(t1*1000)},{st},,0,0,0,,{{\\fad(180,180)}}{txt}\n"
        )

    # 2. LIVE-HOCHZÄHLENDER DRUCK- & TEMPERATUR-ZÄHLER exakt synchron zu B09 (40.0s .. 49.4s)!
    steps = 20
    t_a, t_b = 40.0, 49.4
    for s in range(steps):
        u = s / (steps - 1)
        ts0 = t_a + (t_b - t_a) * (s / steps)
        ts1 = t_a + (t_b - t_a) * ((s + 1) / steps)
        bar_n = int(round(1 + 9 * u))
        bar = "█" * bar_n + "░" * (10 - bar_n)
        pr = int(round(1 + 39 * u))
        tc = int(round(20 + 530 * u))
        st_name = "MotionCyan" if u < 0.45 else ("MotionTitle" if u < 0.75 else "MotionHot")
        lines.append(
            f"Dialogue: 1,{fmt_ass_time(ts0*1000)},{fmt_ass_time(ts1*1000)},{st_name},,0,0,0,,DRUCK {pr}×  [{bar}]  {tc} °C\n"
        )

    # 3. Wortgenaue Gold-Highlight-Untertitel
    for ch in chunks:
        for idx, aw in enumerate(ch):
            t0 = aw["startMs"]
            t1 = ch[idx + 1]["startMs"] if idx + 1 < len(ch) else aw["endMs"]
            if t1 <= t0 + 20:
                t1 = t0 + 120
            parts = []
            for j, w in enumerate(ch):
                txt = w["text"].replace("{", "").replace("}", "")
                if j == idx:
                    parts.append(f"{{\\c&H0048C9F7&}}{txt}{{\\c&H00FFFFFF&}}")
                else:
                    parts.append(txt)
            lines.append(
                f"Dialogue: 2,{fmt_ass_time(t0)},{fmt_ass_time(t1)},WisonautSub,,0,0,0,,{' '.join(parts)}\n"
            )

    SUBS_ASS.write_text("".join(lines), encoding="utf-8")
    print("V2 MOTION SUBTITLES WRITTEN:", SUBS_ASS)


def compose_preview():
    missing = [fr for fr in range(1, TOTAL_FRAMES + 1)
               if not (FRAMES_DIR / f"frame_{fr:04d}.jpg").exists()
               or (FRAMES_DIR / f"frame_{fr:04d}.jpg").stat().st_size < 8_000]
    if missing:
        raise RuntimeError(f"Missing/corrupt V2 frames ({len(missing)}): first 10 = {missing[:10]}")
    print(f"ALL {TOTAL_FRAMES} V2 FRAMES VERIFIED!")

    generate_music_bed()
    generate_causal_sfx()
    build_synced_motion_ass()

    ass_escaped = str(SUBS_ASS).replace(":", "\\:")
    filter_complex = (
        f"[0:v]ass='{ass_escaped}'[vout];"
        "[1:a]volume=1.08[vo];"
        "[2:a]volume=0.22[mus];"
        "[3:a]volume=0.34[sfx];"
        "[vo][mus][sfx]amix=inputs=3:duration=longest:normalize=0,"
        "alimiter=limit=0.80:level=disabled[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", "30", "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
        "-i", str(VOICE_WAV),
        "-i", str(MUSIC_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-profile:v", "high", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{DUR_S:.2f}", "-movflags", "+faststart",
        str(PREVIEW_MP4)
    ], check=True)
    print("V2 PREVIEW MP4 SAVED:", PREVIEW_MP4, f"({PREVIEW_MP4.stat().st_size / (1024*1024):.1f} MB)")

    probe = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
        "-of", "compact", str(PREVIEW_MP4)
    ], capture_output=True, text=True, check=True)
    print("FFPROBE:\n" + probe.stdout.strip())

    lufs = subprocess.run([
        "ffmpeg", "-i", str(PREVIEW_MP4), "-af", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    print("POST-AAC EBUR128:\n" + "\n".join(lufs.stderr.splitlines()[-12:]))

    subprocess.run([
        "ffmpeg", "-y", "-i", str(PREVIEW_MP4),
        "-vf", "fps=12/93.5,scale=360:640,tile=4x3",
        "-frames:v", "1", "-update", "1", "-q:v", "2", str(QA_SHEET)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("V2 QA SHEET SAVED:", QA_SHEET)


if __name__ == "__main__":
    compose_preview()
