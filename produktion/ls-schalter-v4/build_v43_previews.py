"""
build_v43_previews.py – Erzeugt die beiden V4.3-Vergleichsvorschauen (Version A & Version B)
aus den bestehenden 300 Renderframes (inkl. gepatchter F250–F271 Lichtbogen-Ausblendung).

  Version A: Animation + Soundeffekte (ohne Sprecher, ohne Untertitel)
  Version B: Animation + geduckte Soundeffekte + Wisonaut-Sprecher + wort-synchrone Untertitel
             + dezente Kennzeichnung "ZEITLUPE" in Shot 5–6 (ohne unbelegten Zeitlupenfaktor!)
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/v43_polish")
FRAMES_DIR = BASE / "frames"
SFX_MIX = BASE / "mix_sfx_only.wav"
VOICE_WAV = BASE / "voice_proj" / "audio" / "voiceover.wav"
CAPS_JSON = BASE / "voice_proj" / "audio" / "captions.json"

OUT_A = BASE / "V43_Version_A_SFX_only_10s_9x16.mp4"
OUT_B = BASE / "V43_Version_B_Voice_SFX_Subs_10s_9x16.mp4"

FONT_SUB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
ACCENT = (45, 225, 194)
FPS = 30
TOTAL_FRAMES = 300


def _load_captions() -> list[dict]:
    if not CAPS_JSON.exists():
        return []
    raw = json.loads(CAPS_JSON.read_text(encoding="utf-8"))
    words = raw.get("words", raw) if isinstance(raw, dict) else raw
    out = []
    for w in words:
        txt = str(w.get("text", w.get("word", ""))).strip()
        if not txt:
            continue
        t0 = float(w.get("start", float(w.get("startMs", 0)) / 1000.0))
        t1 = float(w.get("end", float(w.get("endMs", t0 * 1000 + 250)) / 1000.0))
        out.append({"text": txt, "start": t0, "end": t1})
    return out


def _group_chunks(words: list[dict], max_words: int = 3) -> list[dict]:
    chunks = []
    cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["text"].endswith((".", "!", "?", "–", ",")):
            chunks.append({"words": cur, "start": cur[0]["start"], "end": cur[-1]["end"]})
            cur = []
    if cur:
        chunks.append({"words": cur, "start": cur[0]["start"], "end": cur[-1]["end"]})
    return chunks


def export_version_a():
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-i", str(FRAMES_DIR / "frame_%04d.jpg"),
        "-i", str(SFX_MIX),
        "-filter_complex", "[1:a]aresample=48000,aformat=channel_layouts=mono,alimiter=limit=0.89:level=false[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-t", "10.000",
        "-c:v", "h264_videotoolbox", "-b:v", "7M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
        "-movflags", "+faststart",
        str(OUT_A),
    ]
    subprocess.run(cmd, check=True)
    print(f"EXPORTED_A: {OUT_A}")


def export_version_b():
    words = _load_captions()
    chunks = _group_chunks(words, max_words=3)
    sample = Image.open(FRAMES_DIR / "frame_0001.jpg")
    w, h = sample.size
    font_sub = ImageFont.truetype(FONT_SUB, max(20, round(h * 0.032)))
    font_tag = ImageFont.truetype(FONT_SUB, max(12, round(h * 0.017)))

    # Audio: Stimme als Master + SFX per Sidechain dezent geduckt -> absolut klare Sprachverständlichkeit!
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-nostdin",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-i", str(VOICE_WAV),
        "-i", str(SFX_MIX),
        "-filter_complex",
        "[1:a]aresample=48000,aformat=channel_layouts=mono,apad=pad_dur=1.2,atrim=0:10.0,asplit=2[v0][vsc];"
        "[2:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:10.0,volume=0.85[sfx_raw];"
        "[sfx_raw][vsc]sidechaincompress=threshold=0.025:ratio=4.5:attack=15:release=260[sfx];"
        "[v0][sfx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=false[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-t", "10.000",
        "-c:v", "h264_videotoolbox", "-b:v", "7M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
        "-movflags", "+faststart",
        str(OUT_B),
    ]

    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f in range(1, TOTAL_FRAMES + 1):
            t = (f - 1) / FPS
            img = Image.open(FRAMES_DIR / f"frame_{f:04d}.jpg").convert("RGBA")
            ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)

            # Zurückhaltender Hinweis "ZEITLUPE" in Shot 5 & Shot 6 (ohne unbelegten Faktor!)
            if 5.30 <= t <= 8.80:
                alpha = 215
                pill = "ZEITLUPE"
                tw = d.textlength(pill, font=font_tag)
                px, py = round(w * 0.05), round(h * 0.045)
                d.rounded_rectangle((px, py, px + tw + 22, py + font_tag.size + 12), radius=8, fill=(14, 18, 24, 165), outline=(*ACCENT, 190), width=1)
                d.text((px + 11, py + 6), pill, font=font_tag, fill=(242, 246, 250, alpha))

            # Dezente wort-synchrone Untertitel im unteren Drittel
            active = next((c for c in chunks if c["start"] - 0.05 <= t <= c["end"] + 0.14), None)
            if active:
                gap = d.textlength(" ", font=font_sub)
                total_w = sum(d.textlength(wd["text"], font=font_sub) for wd in active["words"]) + gap * (len(active["words"]) - 1)
                cx = (w - total_w) * 0.5
                cy = round(h * 0.80)
                for wd in active["words"]:
                    is_hi = wd["start"] - 0.04 <= t <= wd["end"] + 0.06
                    col = (*ACCENT, 255) if is_hi else (248, 250, 252, 255)
                    d.text((cx, cy), wd["text"], font=font_sub, fill=col, stroke_width=3, stroke_fill=(10, 12, 16, 235))
                    cx += d.textlength(wd["text"], font=font_sub) + gap

            img.alpha_composite(ov)
            proc.stdin.write(img.convert("RGB").tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise SystemExit("Version-B-Export fehlgeschlagen")
    print(f"EXPORTED_B: {OUT_B}")


def main():
    export_version_a()
    export_version_b()


if __name__ == "__main__":
    main()
