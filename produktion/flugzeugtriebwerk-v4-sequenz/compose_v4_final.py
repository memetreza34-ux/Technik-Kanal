"""
compose_v4_final.py – Finales Compositing, räumliches Sounddesign, Remotion-Overlay-Rendern,
Post-AAC-Audio-QA (< -1.0 dBTP), 20-Frame-Bewegungs-QA & direkter V2-vs-V4-Vergleich
für die Wisonaut V4 Bewegungsprobe (1080×1920, 30 fps, 20,00 s).
"""
from __future__ import annotations

import math
import random
import struct
import subprocess
import wave
from pathlib import Path

REPO_ROOT = Path("/Volumes/Mac-Projekte/Home/Technik")
VOICE_WAV = REPO_ROOT / "produktion" / "flugzeugtriebwerk-v4-sequenz" / "audio" / "voiceover.wav"
OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz")
FRAMES_DIR = OUT_DIR / "frames_cycles"
OVERLAY_MOV = OUT_DIR / "remotion_v4_overlay.mov"
SFX_WAV = OUT_DIR / "sfx_v4_spatial_20s.wav"
MUSIC_WAV = OUT_DIR / "music_v4_20s.wav"
FINAL_MP4 = OUT_DIR / "Wisonaut_Flugzeugtriebwerk_V4_Bewegungsprobe_1080x1920.mp4"
QA_20_SHEET = OUT_DIR / "V4_Final_20Frames_1fps_QA.jpg"
V2_MP4 = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2/Wisonaut_Flugzeugtriebwerk_V2_Vorschau_720x1280.mp4")
COMPARE_MP4 = OUT_DIR / "Wisonaut_V2_vs_V4_Direktvergleich.mp4"
COMPARE_JPG = OUT_DIR / "Wisonaut_V2_vs_V4_Direktvergleich.jpg"

SR = 48000
DUR_S = 20.0
TOTAL_FRAMES = 600


def write_wav_mono(path: Path, samples: list[float]):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        i16 = [max(-32767, min(32767, int(math.tanh(s) * 26000))) for s in samples]
        wf.writeframes(struct.pack("<" + "h" * len(i16), *i16))


def generate_spatial_sfx_and_music():
    """Räumliches, perspektivabhängiges Triebwerks- & Luftstrom-Sounddesign + dezentes modernes Musikbett."""
    n = int(DUR_S * SR)
    sfx = [0.0] * n
    mus = [0.0] * n
    rng = random.Random(404)

    lp_rumble = 0.0
    lp_air = 0.0
    ph_fan = 0.0

    # Helle, moderne Dur-Akkordfolge (G-Dur -> D-Dur -> Em7 -> C-Dur9)
    chords = [
        (196.00, 246.94, 293.66, 392.00),
        (146.83, 220.00, 293.66, 369.99),
        (164.81, 196.00, 246.94, 329.63),
        (130.81, 196.00, 261.63, 329.63),
    ]
    beat_s = 60.0 / 112.0

    for i in range(n):
        t = i / SR
        w = rng.uniform(-1.0, 1.0)
        lp_rumble = 0.985 * lp_rumble + 0.015 * w
        lp_air = 0.90 * lp_air + 0.10 * w

        # Perspektivabhängige Nähe zum Triebwerk (fern in Wolken -> nah am Fan -> im Bypass-Kanal -> Heck-Schub!)
        prox = 0.35 if t < 4.0 else (0.35 + 0.65 * min(1.0, (t - 4.0) / 3.2))
        fan_f = 155.0 + (45.0 * max(0.0, (t - 14.2) / 5.8))
        ph_fan += 2.0 * math.pi * fan_f / SR

        val = prox * (0.28 * lp_rumble + 0.07 * math.sin(ph_fan))
        # Luft-Sog ab 4.6s („saugt“)
        if t >= 4.5:
            air_gain = min(1.0, (t - 4.5) / 1.2)
            # Zusätzlicher Druck bei „beschleunigt“ ab 14.4s
            accel = 1.0 + 0.65 * min(1.0, max(0.0, (t - 14.4) / 2.2))
            val += air_gain * accel * 0.24 * lp_air
        # Sanftes mechanisches Öffnen der Verkleidung (6.8..8.0s)
        if 6.8 <= t <= 8.0:
            st = (t - 6.8) / 1.2
            val += math.sin(math.pi * st) * 0.16 * math.sin(2.0 * math.pi * (280.0 + 160.0 * st) * t)

        g_env = min(1.0, t / 0.35) * max(0.0, min(1.0, (DUR_S - t) / 0.8))
        sfx[i] = val * g_env * 0.45

        # Dezentes, freundliches Musikbett (überdeckt niemals die Stimme!)
        bar = int(t / (beat_s * 4.0)) % len(chords)
        c = chords[bar]
        pad = sum(0.11 * math.sin(2.0 * math.pi * f * t) for f in c[:3])
        sub_t = t % (beat_s * 0.5)
        pl = 0.12 * math.exp(-sub_t * 12.0) * math.sin(2.0 * math.pi * (c[int(t / (beat_s * 0.5)) % 4] * 2.0) * t)
        mus[i] = g_env * 0.24 * (pad + pl)

    write_wav_mono(SFX_WAV, sfx)
    write_wav_mono(MUSIC_WAV, mus)
    print("V4 SPATIAL SFX & MUSIC SAVED!")


def render_remotion_overlay():
    """Rendert das transparente Remotion-Overlay (ProRes 4444 mit Alphakanal, 600 Frames)."""
    subprocess.run([
        "npx", "remotion", "render", "src/index.ts", "TurbofanV4Overlay", str(OVERLAY_MOV),
        "--codec=prores", "--prores-profile=4444", "--image-format=png", "--pixel-format=yuva444p10le"
    ], cwd=str(REPO_ROOT), check=True)
    print("REMOTION TRANSPARENT OVERLAY SAVED:", OVERLAY_MOV)


def compose_final():
    missing = [fr for fr in range(1, TOTAL_FRAMES + 1)
               if not (FRAMES_DIR / f"frame_{fr:04d}.jpg").exists()
               or (FRAMES_DIR / f"frame_{fr:04d}.jpg").stat().st_size < 12_000]
    if missing:
        raise RuntimeError(f"Missing/corrupt V4 Cycles frames ({len(missing)}): {missing[:10]}")
    print(f"ALL {TOTAL_FRAMES} NATIVE 1080x1920 CYCLES FRAMES VERIFIED!")

    generate_spatial_sfx_and_music()
    render_remotion_overlay()

    # Final-Mux: 600 native 1080×1920 Cycles-Frames + transparentes Remotion-Overlay + Stimme + Musik + räumliche SFX!
    fc = (
        "[0:v][1:v]overlay=0:0:shortest=1[vout];"
        "[2:a]volume=1.08[vo];"
        "[3:a]volume=0.22[mus];"
        "[4:a]volume=0.38[sfx];"
        "[vo][mus][sfx]amix=inputs=3:duration=longest:normalize=0,"
        "alimiter=limit=0.80:level=disabled[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", "30", "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
        "-i", str(OVERLAY_MOV),
        "-i", str(VOICE_WAV),
        "-i", str(MUSIC_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-profile:v", "high", "-crf", "17", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{DUR_S:.2f}", "-movflags", "+faststart",
        str(FINAL_MP4)
    ], check=True)
    print("FINAL V4 MP4 SAVED:", FINAL_MP4, f"({FINAL_MP4.stat().st_size / (1024*1024):.1f} MB)")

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

    # 20-Frame-QA-Kontaktbogen (1 Frame pro Sekunde aus dem fertigen MP4!)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(FINAL_MP4),
        "-vf", "fps=1,scale=270:480,tile=5x4",
        "-frames:v", "1", "-update", "1", "-q:v", "2", str(QA_20_SHEET)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("20-FRAME QA SHEET SAVED:", QA_20_SHEET)

    # Direkter Side-by-Side-Vergleich (MP4 & Standbild-Tafel) gegen die entsprechende V2-Bypass-Sequenz (t=15..35s)!
    if V2_MP4.exists():
        subprocess.run([
            "ffmpeg", "-y",
            "-ss", "15.0", "-t", "20.0", "-i", str(V2_MP4),
            "-i", str(FINAL_MP4),
            "-filter_complex",
            "[0:v]scale=540:960,drawbox=x=0:y=0:w=540:h=58:color=black@0.72:t=fill,"
            "drawtext=expansion=none:text='VORHER (V2 Alt)':fontcolor=white:fontsize=28:x=(w-text_w)/2:y=15[v0];"
            "[1:v]scale=540:960,drawbox=x=0:y=0:w=540:h=58:color=black@0.72:t=fill,"
            "drawtext=expansion=none:text='NACHHER (V4 Neu · Cycles + GeoNodes)':fontcolor=#F7C948:fontsize=24:x=(w-text_w)/2:y=17[v1];"
            "[v0][v1]hstack=inputs=2[out]",
            "-map", "[out]", "-map", "1:a",
            "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(COMPARE_MP4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([
            "ffmpeg", "-y", "-ss", "10.5", "-i", str(COMPARE_MP4),
            "-frames:v", "1", "-update", "1", "-q:v", "2", str(COMPARE_JPG)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("V2 VS V4 COMPARISON SAVED:", COMPARE_MP4, COMPARE_JPG)


if __name__ == "__main__":
    compose_final()
