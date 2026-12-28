"""
build_animatic_audio.py – Dynamische Musik, kausale Wasser-/Hafen-/Mechanik-SFX,
Final-Mux (alimiter mit level=disabled!) & verpflichtende Post-AAC-True-Peak-Vermessung (< -1,0 dBTP)
für das Stahlschiff-Animatic (69,5 s, 1080×1920, 30 fps).
"""
from __future__ import annotations

import math
import random
import re
import struct
import subprocess
import wave
from pathlib import Path

REPO_ROOT = Path("/Volumes/Mac-Projekte/Home/Technik")
VOICE_WAV = REPO_ROOT / "produktion" / "stahlschiff-pilot" / "audio" / "voiceover.wav"
OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/stahlschiff-pilot")
OUT_DIR.mkdir(parents=True, exist_ok=True)

VIDEO_ONLY = OUT_DIR / "animatic_video_only.mp4"
MUSIC_WAV = OUT_DIR / "music_bed.wav"
SFX_WAV = OUT_DIR / "sfx_track.wav"
FINAL_MP4 = OUT_DIR / "Wisonaut_Stahlschiff_Animatic_1080x1920.mp4"
QA_SHEET = OUT_DIR / "Stahlschiff_Animatic_16Frames_QA.jpg"

SR = 48000
DUR_S = 69.5


def write_wav_mono(path: Path, samples: list[float]):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        i16 = [max(-32767, min(32767, int(math.tanh(s) * 26000))) for s in samples]
        wf.writeframes(struct.pack("<" + "h" * len(i16), *i16))


def generate_music_bed():
    """Warmes, modernes Minimal-Synth/Pluck-Musikbett mit dramatischem Stopp beim Leck (56.1-58.2s) & Dur-Payoff."""
    n = int(DUR_S * SR)
    buf = [0.0] * n
    # Akkordfolge (Hz): D-Moll -> Bb-Dur -> F-Dur -> C-Dur (ab 62.1s offener F-Dur9 Schluss)
    chords = [
        (146.83, 220.00, 293.66, 349.23),  # Dm
        (116.54, 174.61, 233.08, 293.66),  # Bb
        (174.61, 220.00, 261.63, 349.23),  # F
        (130.81, 196.00, 261.63, 329.63),  # C
    ]
    bpm = 104.0
    beat_s = 60.0 / bpm
    for i in range(n):
        t = i / SR
        # Musik-Dramaturgie: sanfter Einstieg, kurzer spannender Stopp beim Leck (56.1..58.4s!), warmer Schluss
        if t < 0.8:
            env = t / 0.8
        elif 56.0 <= t < 56.3:
            env = 1.0 - (t - 56.0) / 0.3
        elif 56.3 <= t < 58.6:
            env = 0.08  # spürbare Stille beim Leck!
        elif 58.6 <= t < 59.6:
            env = 0.08 + 0.92 * ((t - 58.6) / 1.0)
        elif t > DUR_S - 2.2:
            env = max(0.0, (DUR_S - t) / 2.2)
        else:
            env = 1.0

        bar_idx = int(t / (beat_s * 4.0)) % len(chords)
        c = chords[2] if t >= 62.1 else chords[bar_idx]
        # Warmes Pad (tiefe Sinus-Schichten)
        pad = 0.0
        for f in c[:3]:
            pad += 0.14 * math.sin(2.0 * math.pi * f * t)
        # Sanfter rhythmischer Pluck auf jedem Achtel
        sub_t = t % (beat_s * 0.5)
        pluck_note = c[int(t / (beat_s * 0.5)) % len(c)] * 2.0
        pluck = 0.16 * math.exp(-sub_t * 11.0) * math.sin(2.0 * math.pi * pluck_note * t)
        # Leichter warmer Puls auf jedem Viertel
        q_t = t % beat_s
        pulse = 0.12 * math.exp(-q_t * 14.0) * math.sin(2.0 * math.pi * (c[0] * 0.5) * t)
        buf[i] = env * 0.32 * (pad + pluck + pulse)

    write_wav_mono(MUSIC_WAV, buf)
    print("MUSIC BED SAVED:", MUSIC_WAV)


def add_splash(buf, t0: float, gain: float = 0.72, dur: float = 0.65):
    rng = random.Random(int(t0 * 1000))
    n0, nd = int(t0 * SR), int(dur * SR)
    lp = 0.0
    for i in range(nd):
        idx = n0 + i
        if idx >= len(buf):
            break
        dt = i / SR
        lp = lp + 0.18 * (rng.uniform(-1.0, 1.0) - lp)
        bloop = 0.45 * math.sin(2.0 * math.pi * (240.0 + 360.0 * dt) * dt) * math.exp(-dt * 12.0)
        buf[idx] += gain * (lp * math.exp(-dt * 5.2) + bloop)


def add_ship_horn(buf, t0: float, gain: float = 0.42, dur: float = 1.8):
    n0, nd = int(t0 * SR), int(dur * SR)
    for i in range(nd):
        idx = n0 + i
        if idx >= len(buf):
            break
        dt = i / SR
        env = min(1.0, dt / 0.25) * min(1.0, (dur - dt) / 0.45)
        sig = (
            0.55 * math.sin(2.0 * math.pi * 88.0 * dt)
            + 0.35 * math.sin(2.0 * math.pi * 132.0 * dt)
            + 0.20 * math.sin(2.0 * math.pi * 176.0 * dt)
        )
        buf[idx] += gain * env * sig


def add_metal_thud(buf, t0: float, gain: float = 0.65, pitch: float = 190.0):
    rng = random.Random(int(t0 * 1000) + 7)
    n0, nd = int(t0 * SR), int(0.24 * SR)
    for i in range(nd):
        idx = n0 + i
        if idx >= len(buf):
            break
        dt = i / SR
        imp = 0.5 * rng.uniform(-1.0, 1.0) * math.exp(-dt * 75.0)
        body = 0.6 * math.sin(2.0 * math.pi * pitch * dt) * math.exp(-dt * 20.0)
        buf[idx] += gain * (imp + body)


def add_water_rush(buf, t0: float, dur: float, gain: float = 0.36):
    rng = random.Random(int(t0 * 1000) + 31)
    n0, nd = int(t0 * SR), int(dur * SR)
    lp = 0.0
    for i in range(nd):
        idx = n0 + i
        if idx >= len(buf):
            break
        u = i / max(1, nd)
        env = math.sin(u * math.pi)
        lp = lp + 0.14 * (rng.uniform(-1.0, 1.0) - lp)
        buf[idx] += gain * env * lp


def generate_sfx():
    n = int(DUR_S * SR)
    buf = [0.0] * n
    # S01a: Stahlwürfel platscht ins Wasser (0.55s) + Blasen
    add_splash(buf, 0.55, gain=0.78, dur=0.75)
    # S01b: Tiefes Containerschiff-Horn im Hafen (3.45s)
    add_ship_horn(buf, 3.45, gain=0.38, dur=1.9)
    # S02: Waage knallt unter Stahlblock runter (9.6s) + Schmelz-Platsch (16.4s)
    add_metal_thud(buf, 9.60, gain=0.62, pitch=175.0)
    add_splash(buf, 16.40, gain=0.60, dur=0.65)
    # S03: Hohle Schale landet sanft im Wasser (24.5s)
    add_splash(buf, 24.50, gain=0.42, dur=0.55)
    # S04: Wasser fließt über (29.5s)
    add_water_rush(buf, 29.50, dur=3.5, gain=0.32)
    # S05: Röntgen-Schnitt öffnet sich (42.55s)
    add_metal_thud(buf, 42.55, gain=0.38, pitch=340.0)
    # S06: Container setzen aufs Deck auf (50.6s, 52.1s)
    add_metal_thud(buf, 50.60, gain=0.58, pitch=150.0)
    add_metal_thud(buf, 52.20, gain=0.55, pitch=160.0)
    # S07: Dramatisches Leck – Wassereinbruch (56.25s)
    add_metal_thud(buf, 56.20, gain=0.68, pitch=120.0)
    add_water_rush(buf, 56.30, dur=4.5, gain=0.48)
    # S08: Hafen-Payoff sanftes Schiffshorn (62.4s)
    add_ship_horn(buf, 62.40, gain=0.30, dur=2.0)

    write_wav_mono(SFX_WAV, buf)
    print("SFX WAV SAVED:", SFX_WAV)


def mux_and_verify():
    # Wichtig nach Master-Standard V1: alimiter mit level=disabled -> kein Auto-Gain!
    cmd = [
        "ffmpeg", "-y",
        "-i", str(VIDEO_ONLY),
        "-i", str(VOICE_WAV),
        "-i", str(MUSIC_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex",
        (
            "[1:a]aresample=48000,apad=whole_dur=69.5,volume=1.10,asplit=3[vo_m][vo_s][vo_mix];"
            "[2:a]aresample=48000,volume=0.36[mus];"
            "[3:a]aresample=48000,volume=0.58[sfx];"
            "[mus][vo_m]sidechaincompress=threshold=0.03:ratio=4.5:attack=20:release=260[mus_d];"
            "[sfx][vo_s]sidechaincompress=threshold=0.04:ratio=3.0:attack=15:release=180[sfx_d];"
            "[vo_mix][mus_d][sfx_d]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.80:level=disabled:attack=5:release=50[aout]"
        ),
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-t", f"{DUR_S:.2f}",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, check=True)
    print("FINAL ANIMATIC MP4 SAVED:", FINAL_MP4)

    # Verbindliche Post-AAC-Vermessung!
    eb = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(FINAL_MP4), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    tail = "\n".join(eb.stderr.splitlines()[-14:])
    print("=== POST-AAC EBUR128 ===")
    print(tail)
    m = re.search(r"Peak:\s*([+-]?[0-9.]+)\s*dBFS", tail)
    if m:
        tp = float(m.group(1))
        print(f"VERIFIED POST-AAC TRUE PEAK: {tp:+.1f} dBTP (Limit: < -1.0 dBTP)")
        if tp >= -1.0:
            raise RuntimeError(f"POST-AAC TRUE PEAK VERLETZT: {tp} dBTP >= -1.0 dBTP!")

    # 16-Frame-QA-Kontaktbogen (alle ~4,3 s)
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(FINAL_MP4),
        "-vf", "fps=16/69.5,scale=270:480,tile=8x2:padding=6:margin=6:color=0x111318",
        "-frames:v", "1", str(QA_SHEET),
    ], check=True)
    print("QA SHEET SAVED:", QA_SHEET)


if __name__ == "__main__":
    generate_music_bed()
    generate_sfx()
    mux_and_verify()
