"""Post-Compositing (Untertitel, Bauteil-Marker, SFX-Mix) & H.264-Export für LS-Schalter-Short (~49,5 s).

Aufruf:
  python3 compose.py --frames /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/frames_draft \
                     --out /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/Sicherungsautomat-Rohschnitt.mp4
  python3 compose.py --frames /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/frames_final \
                     --out /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/Sicherungsautomat-LS-45s.mp4
"""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont

FPS = 30
TOTAL_FRAMES = 1485
DURATION_S = TOTAL_FRAMES / FPS

BASE_DIR = Path("/Volumes/Mac-Projekte/Home/Technik/produktion/sicherungsautomat/45-sekunden")
SFX_DIR = Path("/Volumes/Mac-Projekte/Home/Technik/public/sfx")
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

GOLD = (255, 198, 64)
ORANGE = (255, 148, 52)
RED = (255, 86, 72)
CYAN = (64, 218, 250)
GREEN = (72, 224, 118)
WHITE = (252, 251, 248)
STEEL = (195, 212, 228)


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def build_caption_groups():
    text = (BASE_DIR / "script-fliesstext.txt").read_text(encoding="utf-8").strip()
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text))
    words = json.loads((BASE_DIR / "audio/captions.json").read_text(encoding="utf-8"))
    lengths = [len(s.split()) for s in sentences]

    groups = []
    if len(words) == sum(lengths):
        offset = 0
        for length in lengths:
            line = words[offset : offset + length]
            for i in range(0, len(line), 3):
                part = line[i : i + 3]
                groups.append((part[0]["startMs"] / 1000.0, part))
            offset += length
    else:
        for i in range(0, len(words), 3):
            part = words[i : i + 3]
            groups.append((part[0]["startMs"] / 1000.0, part))
    marks = [g[0] for g in groups]
    return groups, marks


def draw_marker(overlay: Image.Image, w: int, h: int, label: str, x_frac: float, y_frac: float, dot_x_frac: float, dot_y_frac: float, color, alpha: float, font):
    if alpha <= 0.02:
        return
    a = round(242 * alpha)
    bg_a = round(182 * alpha)
    draw = ImageDraw.Draw(overlay)
    sx = w / 1080.0

    lx, ly = int(x_frac * w), int(y_frac * h)
    dx, dy = int(dot_x_frac * w), int(dot_y_frac * h)

    draw.line([(lx, ly), (dx, dy)], fill=(*color, a), width=max(2, round(3 * sx)))
    r = max(4, round(7 * sx))
    draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=(*color, a), outline=(14, 18, 24, a), width=max(1, round(2 * sx)))

    tw = draw.textlength(label, font=font)
    pad_x = round(18 * sx)
    pad_y = round(10 * sx)
    th = round(34 * sx)
    bx0 = max(round(40 * sx), min(lx - round(tw / 2) - pad_x, w - round(130 * sx) - round(tw) - 2 * pad_x))
    by0 = ly - th - pad_y
    bx1 = bx0 + round(tw) + 2 * pad_x
    by1 = ly + pad_y // 2
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=round(12 * sx), fill=(12, 16, 22, bg_a), outline=(*color, a), width=max(1, round(2 * sx)))
    draw.text((bx0 + pad_x, by0 + pad_y // 2 - round(2 * sx)), label, font=font, fill=(*WHITE, a))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    frames_dir = Path(args.frames)
    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    first = Image.open(frames_dir / "frame_0001.jpg")
    w, h = first.size
    sx = w / 1080.0

    cap_font_size = max(24, round(56 * sx))
    marker_font_size = max(16, round(32 * sx))
    cap_font = ImageFont.truetype(FONT_BOLD, cap_font_size)
    marker_font = ImageFont.truetype(FONT_BOLD, marker_font_size)

    shade = Image.new("RGBA", (w, h))
    shade_draw = ImageDraw.Draw(shade)
    y_shade_start = int(0.66 * h)
    for y in range(y_shade_start, h):
        frac = (y - y_shade_start) / max(1, h - y_shade_start)
        alpha = round(150 * ease(frac))
        shade_draw.line((0, y, w, y), fill=(8, 11, 16, alpha))

    groups, marks = build_caption_groups()

    # Kontextuelle Bauteil-Marker synchron zu captions.json
    markers = [
        (19.8, 22.1, "Schaltkontakt", 0.68, 0.50, 0.61, 0.56, ORANGE),
        (22.2, 26.8, "Kupferspule", 0.54, 0.25, 0.40, 0.35, ORANGE),
        (29.1, 31.3, "Magnetfeld", 0.58, 0.25, 0.42, 0.36, CYAN),
        (33.4, 36.1, "Schlaganker", 0.58, 0.27, 0.60, 0.40, STEEL),
        (39.4, 42.3, "Lichtbogen", 0.64, 0.34, 0.62, 0.46, CYAN),
        (42.5, 45.4, "Löschbleche", 0.60, 0.30, 0.40, 0.43, CYAN),
    ]

    voice_wav = BASE_DIR / "audio/voiceover.wav"
    sfx_events = [
        (SFX_DIR / "click-mech.wav", 9650, 0.48),   # S3: Demo-Hebel schnappt runter
        (SFX_DIR / "whoosh-soft.wav", 15200, 0.22), # S4: Orbit in den Seitenschnitt
        (SFX_DIR / "impact-sub.wav", 24200, 0.28),  # S6: Kurzschluss schießt hoch
        (SFX_DIR / "click-mech.wav", 34100, 0.52),  # S8: Schlaganker löst Klinke aus
        (SFX_DIR / "spark-zap.wav", 39500, 0.26),   # S10: Lichtbogen zündet
        (SFX_DIR / "chime-clear.wav", 46500, 0.16), # S11: Sicherer Abschluss
    ]

    cmd = [
        "ffmpeg", "-v", "error", "-nostdin", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-i", str(voice_wav),
    ]
    filter_parts = ["[1:a]apad[v0]"]
    mix_labels = ["[v0]"]
    for idx, (sfx_path, delay_ms, vol) in enumerate(sfx_events, start=2):
        cmd += ["-i", str(sfx_path)]
        filter_parts.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=mono,volume={vol},adelay={delay_ms}|{delay_ms}[s{idx}]")
        mix_labels.append(f"[s{idx}]")

    filter_parts.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]")
    filter_complex = ";".join(filter_parts)

    cmd += [
        "-filter_complex", filter_complex,
        "-map", "0:v", "-map", "[aout]",
        "-t", f"{DURATION_S:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
        "-movflags", "+faststart",
        str(out_mp4),
    ]

    max_cap_w = round(860 * sx)
    cap_y = round(1420 * sx)

    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f in range(1, TOTAL_FRAMES + 1):
            t = (f - 1) / FPS
            frame = Image.open(frames_dir / f"frame_{f:04d}.jpg").convert("RGBA")
            frame.alpha_composite(shade)

            overlay = Image.new("RGBA", (w, h))

            for s0, s1, label, ax, ay, dx, dy, col in markers:
                if s0 <= t <= s1:
                    a = ease((t - s0) / 0.22) * ease((s1 - t) / 0.22)
                    draw_marker(overlay, w, h, label, ax, ay, dx, dy, col, a, marker_font)

            gi = bisect_right(marks, t) - 1
            if gi >= 0:
                g_start, part = groups[gi]
                g_end = min(part[-1]["endMs"] / 1000.0 + 0.26, marks[gi + 1] if gi + 1 < len(marks) else DURATION_S)
                alpha = ease((t - g_start) / 0.09) * ease((g_end - t) / 0.09)
                if alpha > 0.02:
                    items = [w_item["text"].strip() for w_item in part]
                    full_line = " ".join(items)
                    draw = ImageDraw.Draw(overlay)
                    font_use = cap_font
                    line_w = draw.textlength(full_line, font=font_use)
                    if line_w > max_cap_w:
                        scaled_sz = max(18, int(cap_font_size * (max_cap_w / line_w)))
                        font_use = ImageFont.truetype(FONT_BOLD, scaled_sz)
                        line_w = draw.textlength(full_line, font=font_use)

                    x = (w - line_w) / 2.0
                    active_idx = max(0, bisect_right([w_item["startMs"] / 1000.0 for w_item in part], t) - 1)
                    a_byte = round(255 * alpha)
                    stroke_w = max(2, round(4 * sx))

                    for j, word_txt in enumerate(items):
                        is_active = j == active_idx
                        low = word_txt.lower()
                        if is_active:
                            if any(k in low for k in ("kurzschluss", "rot", "überhitzung")):
                                fill_col = (*RED, a_byte)
                            elif any(k in low for k in ("magnet", "lichtbogen", "funke", "löschbleche")):
                                fill_col = (*CYAN, a_byte)
                            elif "grün" in low:
                                fill_col = (*GREEN, a_byte)
                            else:
                                fill_col = (*GOLD, a_byte)
                        else:
                            fill_col = (*WHITE, a_byte)
                        draw.text(
                            (x, cap_y),
                            word_txt,
                            font=font_use,
                            fill=fill_col,
                            stroke_width=stroke_w,
                            stroke_fill=(10, 14, 20, a_byte),
                        )
                        x += draw.textlength(word_txt + " ", font=font_use)

            frame.alpha_composite(overlay)
            proc.stdin.write(frame.convert("RGB").tobytes())

        proc.stdin.close()
        if proc.wait() != 0:
            raise SystemExit("FFmpeg-Export fehlgeschlagen!")

    print(f"EXPORT_DONE: {out_mp4}")


if __name__ == "__main__":
    main()
