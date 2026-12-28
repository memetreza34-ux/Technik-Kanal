"""
compose_final_video.py – Finales Compositing der Stahlschiff-Folge (1080×1920, 30 fps, 69,5 s):
  1. Rendert das transparente Remotion-Overlay (StahlschiffFinalOverlay -> ProRes 4444 mit Alpha)
  2. Legt das transparente Overlay per FFmpeg sauber über die 2085 3D-Blender-Frames
  3. Muxt Wisonaut-Stimme + dynamische Musik + räumliche Wasser-/Hafen-/Kran-SFX
     mit alimiter(level=disabled) und prüft zwingend Post-AAC True Peak < -1,0 dBTP!
  4. Erzeugt einen 16-Frame-Endabnahme-Prüfbogen.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path("/Volumes/Mac-Projekte/Home/Technik")
VOICE_WAV = REPO_ROOT / "produktion" / "stahlschiff-pilot" / "audio" / "voiceover.wav"
OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/stahlschiff-pilot")
FRAMES_3D = OUT_DIR / "frames_3d"
OVERLAY_MOV = OUT_DIR / "overlay_alpha.mov"
MUSIC_WAV = OUT_DIR / "music_bed.wav"
SFX_WAV = OUT_DIR / "sfx_track.wav"
FINAL_MP4 = OUT_DIR / "Wisonaut_Stahlschiff_FINAL_1080x1920.mp4"
FINAL_QA = OUT_DIR / "Wisonaut_Stahlschiff_FINAL_16Frames_QA.jpg"

FPS = 30
DUR_S = 69.5
TOTAL_FRAMES = 2085


def main():
    n_frames = len(list(FRAMES_3D.glob("frame_*.jpg")))
    if n_frames < TOTAL_FRAMES:
        raise RuntimeError(f"Unvollständige 3D-Frames: {n_frames}/{TOTAL_FRAMES}")

    # 1. Transparentes Remotion-Overlay rendern (ProRes 4444 mit Alpha)
    if not OVERLAY_MOV.exists() or OVERLAY_MOV.stat().st_size < 1_000_000:
        subprocess.run([
            "npx", "remotion", "render", "src/index.ts", "StahlschiffFinalOverlay",
            str(OVERLAY_MOV),
            "--codec=prores", "--prores-profile=4444",
            "--image-format=png", "--pixel-format=yuva444p10le",
            "--concurrency=6",
        ], cwd=str(REPO_ROOT), check=True)

    # 2. Final-Compositing + Audio-Mix (alimiter mit level=disabled!)
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(FRAMES_3D / "frame_%04d.jpg"),
        "-i", str(OVERLAY_MOV),
        "-i", str(VOICE_WAV),
        "-i", str(MUSIC_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex",
        (
            "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[vout];"
            "[2:a]aresample=48000,apad=whole_dur=69.5,volume=1.12,asplit=3[vo_m][vo_s][vo_mix];"
            "[3:a]aresample=48000,volume=0.36[mus];"
            "[4:a]aresample=48000,volume=0.60[sfx];"
            "[mus][vo_m]sidechaincompress=threshold=0.03:ratio=4.5:attack=20:release=260[mus_d];"
            "[sfx][vo_s]sidechaincompress=threshold=0.04:ratio=3.0:attack=15:release=180[sfx_d];"
            "[vo_mix][mus_d][sfx_d]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.80:level=disabled:attack=5:release=50[aout]"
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
        "-t", f"{DUR_S:.2f}",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, check=True)
    print("FINAL MP4 SAVED:", FINAL_MP4)

    # 3. Verbindliche Post-AAC-Vermessung (< -1.0 dBTP!)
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

    # 4. 16-Frame-Endabnahme-Prüfbogen
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(FINAL_MP4),
        "-vf", "fps=16/69.5,scale=270:480,tile=8x2:padding=6:margin=6:color=0x111318",
        "-frames:v", "1", str(FINAL_QA),
    ], check=True)
    print("FINAL QA SHEET SAVED:", FINAL_QA)


if __name__ == "__main__":
    main()
