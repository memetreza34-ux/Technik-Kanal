"""
compose_flugzeugtriebwerk_final.py – Final-Compositing, Dynamische Musik, kausale Turbofan-SFX,
wortgenaue Wisonaut-Untertitel (ASS aus Whisper captions.json), Cover & Post-AAC-Audio-QA
für Wisonaut Premium Episode 1: „Wie funktioniert ein Flugzeugtriebwerk?“ (92,0 s, 1080×1920, 30 fps).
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
PROJ_DIR = REPO_ROOT / "produktion" / "flugzeugtriebwerk-pro"
VOICE_WAV = PROJ_DIR / "audio" / "voiceover.wav"
CAPTIONS_JSON = PROJ_DIR / "audio" / "captions.json"

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro")
FRAMES_DIR = OUT_DIR / "frames"
MUSIC_WAV = OUT_DIR / "music_bed_92s.wav"
SFX_WAV = OUT_DIR / "sfx_turbofan_92s.wav"
SUBS_ASS = OUT_DIR / "wisonaut_subtitles.ass"
FINAL_MP4 = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_FINAL_1080x1920.mp4"
COVER_JPG = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_Cover_1080x1920.jpg"
QA_SHEET = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_12Frames_QA.jpg"

SR = 48000
DUR_S = 92.0
TOTAL_FRAMES = 2760


def write_wav_mono(path: Path, samples: list[float]):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        i16 = [max(-32767, min(32767, int(math.tanh(s) * 26000))) for s in samples]
        wf.writeframes(struct.pack("<" + "h" * len(i16), *i16))


def generate_music_bed():
    """Moderner, zurückhaltender Tech-Score mit Spannungsbogen (Start -> Verdichter -> Zündung -> Steigflug-Payoff)."""
    n = int(DUR_S * SR)
    buf = [0.0] * n
    # Akkorde (Hz): Em -> C -> G -> D (ab 82.4s heller G-Dur9-Steigflug-Abschluss)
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
        if t < 0.8:
            env = t / 0.8
        elif 49.0 <= t < 50.0:
            env = 1.0 - 0.65 * ((t - 49.0) / 1.0)  # kurzer Spannungs-Dip vor Brennkammer-Zündung!
        elif 50.0 <= t < 51.4:
            env = 0.35 + 0.65 * ((t - 50.0) / 1.4)
        elif t > DUR_S - 2.6:
            env = max(0.0, (DUR_S - t) / 2.6)
        else:
            env = 1.0

        bar_idx = int(t / (beat_s * 4.0)) % len(chords)
        c = chords[2] if t >= 82.4 else chords[bar_idx]
        pad = sum(0.12 * math.sin(2.0 * math.pi * f * t) for f in c[:3])
        sub_t = t % (beat_s * 0.5)
        pluck_f = c[int(t / (beat_s * 0.5)) % len(c)] * 2.0
        pluck = 0.14 * math.exp(-sub_t * 11.5) * math.sin(2.0 * math.pi * pluck_f * t)
        q_t = t % beat_s
        pulse = 0.11 * math.exp(-q_t * 15.0) * math.sin(2.0 * math.pi * (c[0] * 0.5) * t)
        buf[i] = env * 0.28 * (pad + pluck + pulse)

    write_wav_mono(MUSIC_WAV, buf)
    print("MUSIC BED SAVED:", MUSIC_WAV)


def generate_turbofan_sfx():
    """Kausales Turbofan-Sounddesign synchron zur Physik & Timeline (kein generisches Whoosh-Gewitter)."""
    n = int(DUR_S * SR)
    buf = [0.0] * n
    rng = random.Random(2026)

    lp_rumble = 0.0
    lp_air = 0.0
    phase_fan = 0.0
    phase_comp = 0.0
    phase_turb = 0.0

    for i in range(n):
        t = i / SR
        w = rng.uniform(-1.0, 1.0)
        lp_rumble = 0.985 * lp_rumble + 0.015 * w
        lp_air = 0.92 * lp_air + 0.08 * w

        val = 0.0

        # S1 & S2 (0.0..14.25s): A350-Triebwerk-Spool-up & tiefes Startbahn-Rauschen
        if t < 14.3:
            env = min(1.0, t / 0.6) * min(1.0, (14.3 - t) / 0.4)
            f_spool = 140.0 + 180.0 * (t / 14.3)
            phase_fan += 2.0 * math.pi * f_spool / SR
            val += env * (0.34 * lp_rumble + 0.10 * math.sin(phase_fan) + 0.06 * lp_air)

        # S3 (14.25..35.0s): Fan-Sog + mechanisches Öffnen der Verkleidung (16.6..19.5s) + kalter Nebenstrom
        if 14.25 <= t < 35.0:
            env = min(1.0, (t - 14.25) / 0.35) * min(1.0, (35.0 - t) / 0.35)
            phase_fan += 2.0 * math.pi * 165.0 / SR
            val += env * (0.20 * lp_air + 0.07 * math.sin(phase_fan))
            if 16.6 <= t <= 19.5:
                st = (t - 16.6) / 2.9
                s_env = math.sin(math.pi * st)
                val += s_env * 0.14 * math.sin(2.0 * math.pi * (280.0 + 140.0 * st) * t)

        # S4 (35.0..49.5s): Steigendes hochfrequentes Verdichter-Pfeifen (Druck steigt auf 40x!)
        if 35.0 <= t < 49.5:
            u = (t - 35.0) / 14.5
            env = min(1.0, (t - 35.0) / 0.4) * min(1.0, (49.5 - t) / 0.3)
            f_c = 420.0 + 520.0 * u
            phase_comp += 2.0 * math.pi * f_c / SR
            val += env * (0.12 * math.sin(phase_comp) + 0.05 * math.sin(phase_comp * 1.5) + 0.15 * lp_air)

        # S5 (49.5..60.0s): Kerosin-Einspritzung & tiefes, warmes Brennkammer-Grollen (~2000 °C)
        if 49.5 <= t < 60.0:
            env = min(1.0, (t - 49.5) / 0.35) * min(1.0, (60.0 - t) / 0.35)
            ign = math.exp(-max(0.0, t - 50.2) * 3.0) if t >= 50.2 else 0.0
            val += env * (0.48 * lp_rumble + 0.14 * lp_air) + ign * 0.32 * lp_rumble

        # S6 (60.0..82.4s): Rasende Turbine + resonanter Wellen-Antrieb + starker Doppelschub ab 76s
        if 60.0 <= t < 82.4:
            env = min(1.0, (t - 60.0) / 0.35) * min(1.0, (82.4 - t) / 0.35)
            phase_turb += 2.0 * math.pi * 310.0 / SR
            thrust_boost = 1.0 + (0.85 if t >= 76.0 else 0.0)
            val += env * thrust_boost * (0.28 * lp_rumble + 0.18 * lp_air + 0.08 * math.sin(phase_turb))

        # S7 (82.4..92.0s): Majestätischer Abhebe- & Steigflug-Vorbeiflug
        if t >= 82.4:
            u = (t - 82.4) / 9.6
            env = min(1.0, (t - 82.4) / 0.4) * max(0.0, (92.0 - t) / 1.8)
            val += env * (0.42 * lp_rumble + 0.22 * lp_air * (1.0 - 0.45 * u))

        buf[i] = val * 0.52

    write_wav_mono(SFX_WAV, buf)
    print("SFX TRACK SAVED:", SFX_WAV)


def fmt_ass_time(ms: float) -> str:
    cs = int(round(max(0.0, ms) / 10.0))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def build_ass_subtitles():
    """Erzeugt saubere, wortgenau hervorgehobene Wisonaut-Untertitel + 4 dezente Fach-Callouts."""
    words = json.loads(CAPTIONS_JSON.read_text())

    # Gruppiere in kompakte 3-Wort-Zeilen für maximale Handy-Lesbarkeit
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or w["text"].endswith((".", "?", "!", ":", "–")):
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
Style: WisonautSub,Helvetica Neue,66,&H00FFFFFF,&H00FFFFFF,&H0012161E,&H88000000,-1,0,0,0,100,100,0,0,1,4.5,2.5,2,70,70,310,1
Style: PhysicsBadge,Helvetica Neue,44,&H0048C9F7,&H00FFFFFF,&H0010141C,&H99000000,-1,0,0,0,100,100,1.5,0,1,3.5,2.0,8,60,60,155,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    # 4 dezente, zeitgenaue Physik-Callouts oben im sicheren Bereich (kein dauerhaftes HUD!)
    badges = [
        (25.0, 34.8, "90 % KALTER NEBENSTROM  ·  ~80 % SCHUB"),
        (39.6, 49.4, "AXIALVERDICHTER  ·  40× DRUCK  ·  >500 °C"),
        (52.4, 59.8, "RINGBRENNKAMMER  ·  ~2000 °C"),
        (69.4, 76.2, "TURBINE  →  STAHLWELLE  →  VERDICHTER & FAN"),
    ]
    for t0, t1, txt in badges:
        lines.append(
            f"Dialogue: 1,{fmt_ass_time(t0*1000)},{fmt_ass_time(t1*1000)},PhysicsBadge,,0,0,0,,{{\\fad(220,220)}}{txt}\n"
        )

    # Wortgenaue Highlight-Untertitel (aktives Wort in Wisonaut-Gold #F7C948 -> ASS BGR &H0048C9F7&)
    for ch in chunks:
        for idx, active_w in enumerate(ch):
            t0 = active_w["startMs"]
            t1 = ch[idx + 1]["startMs"] if idx + 1 < len(ch) else active_w["endMs"]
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
    print("SUBTITLES WRITTEN:", SUBS_ASS)


def build_cover():
    """Erstellt ein kontrastreiches 1080×1920-Cover direkt aus dem schärfsten Cycles-Schnittmodell."""
    src = OUT_DIR / "lookdev" / "turbofan_S3_cutaway_f780.jpg"
    if not src.exists():
        src = FRAMES_DIR / "frame_0780.jpg"
    vf = (
        "drawbox=x=0:y=0:w=1080:h=460:color=black@0.58:t=fill,"
        "drawtext=expansion=none:text='WISONAUT':fontcolor=#F7C948:fontsize=46:x=(w-text_w)/2:y=95,"
        "drawtext=expansion=none:text='WIE FUNKTIONIERT EIN':fontcolor=white:fontsize=66:x=(w-text_w)/2:y=175,"
        "drawtext=expansion=none:text='FLUGZEUGTRIEBWERK?':fontcolor=#F7C948:fontsize=74:x=(w-text_w)/2:y=265,"
        "drawbox=x=0:y=1680:w=1080:h=240:color=black@0.52:t=fill,"
        "drawtext=expansion=none:text='80 % SCHUB OHNE FEUER':fontcolor=white:fontsize=52:x=(w-text_w)/2:y=1765"
    )
    subprocess.run([
        "ffmpeg", "-y", "-i", str(src), "-vf", vf, "-frames:v", "1", "-update", "1", "-q:v", "2", str(COVER_JPG)
    ], check=True)
    print("COVER SAVED:", COVER_JPG)


def compose_and_verify():
    # 1. Prüfe Vollständigkeit aller 2760 Cycles-Frames!
    missing = []
    for fr in range(1, TOTAL_FRAMES + 1):
        p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
        if not p.exists() or p.stat().st_size < 10_000:
            missing.append(fr)
    if missing:
        raise RuntimeError(f"Missing/corrupt frames ({len(missing)}): first 10 = {missing[:10]}")
    print(f"ALL {TOTAL_FRAMES} CYCLES FRAMES VERIFIED!")

    generate_music_bed()
    generate_turbofan_sfx()
    build_ass_subtitles()
    build_cover()

    # 2. Final-Mux: 2760 Cycles-Frames + ASS-Untertitel + Stimme + geduckte Musik + kausale SFX + alimiter!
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
        "-c:v", "libx264", "-profile:v", "high", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{DUR_S:.2f}", "-movflags", "+faststart",
        str(FINAL_MP4)
    ], check=True)
    print("FINAL MP4 SAVED:", FINAL_MP4, f"({FINAL_MP4.stat().st_size / (1024*1024):.1f} MB)")

    # 3. ffprobe & Post-AAC True Peak Vermessung (< -1.0 dBTP!)
    probe = subprocess.run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_name,width,height,r_frame_rate,nb_frames",
        "-of", "compact", str(FINAL_MP4)
    ], capture_output=True, text=True, check=True)
    print("FFPROBE:\n" + probe.stdout.strip())

    lufs = subprocess.run([
        "ffmpeg", "-i", str(FINAL_MP4), "-af", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True)
    print("POST-AAC EBUR128:\n" + "\n".join(lufs.stderr.splitlines()[-12:]))

    # 4. 12-Frame-QA-Kontaktbogen direkt aus dem fertigen MP4!
    subprocess.run([
        "ffmpeg", "-y", "-i", str(FINAL_MP4),
        "-vf", "fps=12/92,scale=360:640,tile=4x3",
        "-frames:v", "1", "-q:v", "2", str(QA_SHEET)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("QA CONTACT SHEET SAVED:", QA_SHEET)


if __name__ == "__main__":
    compose_and_verify()
