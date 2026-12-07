"""Post-Compositing (Untertitel, Bauteil-Marker, SFX-Mix) & H.264-Export für Wasserkocher-Short.

Aufruf:
  python3 compose.py --frames /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/frames_draft \
                     --out /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/Wasserkocher-Rohschnitt.mp4
  python3 compose.py --frames /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/frames_final \
                     --out /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/Wasserkocher-Bimetall-30s.mp4
"""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont

FPS = 30
TOTAL_FRAMES = 750
DURATION_S = TOTAL_FRAMES / FPS

BASE_DIR = Path("/Volumes/Mac-Projekte/Home/Technik/produktion/wasserkocher/30-sekunden")
SFX_DIR = Path("/Volumes/Mac-Projekte/Home/Technik/public/sfx")
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

GOLD = (255, 196, 64)
ORANGE = (255, 152, 56)
CYAN = (64, 214, 245)
WHITE = (252, 251, 248)
STEEL = (195, 212, 228)


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def build_caption_groups():
    text = (BASE_DIR / "script-fliesstext.txt").read_text(encoding="utf-8").strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    words = json.loads((BASE_DIR / "audio/captions.json").read_text(encoding="utf-8"))
    lengths = [len(s.split()) for s in sentences]
    assert len(words) == sum(lengths), f"Wortzahl stimmt nicht: {len(words)} vs {sum(lengths)}"

    groups = []
    offset = 0
    for length in lengths:
        line = words[offset : offset + length]
        for i in range(0, len(line), 3):
            part = line[i : i + 3]
            groups.append((part[0]["startMs"] / 1000.0, part))
        offset += length
    marks = [g[0] for g in groups]
    return groups, marks


def draw_marker(overlay: Image.Image, w: int, h: int, label: str, x_frac: float, y_frac: float, dot_x_frac: float, dot_y_frac: float, color, alpha: float, font):
    if alpha <= 0.02:
        return
    a = round(240 * alpha)
    bg_a = round(175 * alpha)
    draw = ImageDraw.Draw(overlay)
    sx = w / 1080.0

    lx, ly = int(x_frac * w), int(y_frac * h)
    dx, dy = int(dot_x_frac * w), int(dot_y_frac * h)

    # Dezente Hinweislinie + Punkt am Bauteil
    draw.line([(lx, ly), (dx, dy)], fill=(*color, a), width=max(2, round(3 * sx)))
    r = max(4, round(7 * sx))
    draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=(*color, a), outline=(14, 18, 24, a), width=max(1, round(2 * sx)))

    tw = draw.textlength(label, font=font)
    pad_x = round(18 * sx)
    pad_y = round(10 * sx)
    th = round(34 * sx)
    # Box links/zentriert am Ankerpunkt, sicher innerhalb des linken/rechten Rands (rechts 120px frei!)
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

    # Dezenter unterer Verlauf (damit einzeiliger Untertitel immer kontrastreich lesbar ist)
    shade = Image.new("RGBA", (w, h))
    shade_draw = ImageDraw.Draw(shade)
    y_shade_start = int(0.66 * h)
    for y in range(y_shade_start, h):
        frac = (y - y_shade_start) / max(1, h - y_shade_start)
        alpha = round(145 * ease(frac))
        shade_draw.line((0, y, w, y), fill=(8, 11, 16, alpha))

    groups, marks = build_caption_groups()

    # Kontextuelle Bauteil-Marker (nur in den passenden Erklär-Sekunden, Bedienflächen frei!)
    markers = [
        # (start_s, end_s, text, anchor_x, anchor_y, dot_x, dot_y, color)
        (7.1, 9.6, "Dampfkanal", 0.60, 0.34, 0.43, 0.42, ORANGE),
        (10.9, 13.3, "Bimetall-Scheibe", 0.56, 0.31, 0.48, 0.44, GOLD),
        (14.1, 16.3, "Messing · dehnt stark", 0.54, 0.28, 0.48, 0.445, ORANGE),
        (14.6, 16.3, "Stahl · dehnt kaum", 0.54, 0.59, 0.48, 0.482, STEEL),
        (18.4, 20.3, "Stromkontakt offen", 0.56, 0.65, 0.48, 0.56, CYAN),
    ]

    # Audio-Filtergraph: Voiceover im Vordergrund + dezente lokale SFX an den exakten Momenten
    voice_wav = BASE_DIR / "audio/voiceover.wav"
    sfx_events = [
        (SFX_DIR / "click-mech.wav", 5150, 0.42),   # S2: Schalter springt hoch
        (SFX_DIR / "whoosh-soft.wav", 6600, 0.22),  # S3: Griff öffnet Schnittansicht
        (SFX_DIR / "click-mech.wav", 17900, 0.50),  # S6: Bimetall schnappt um
        (SFX_DIR / "spark-zap.wav", 18420, 0.22),   # S6: Stromkontakt öffnet
        (SFX_DIR / "chime-clear.wav", 22400, 0.16), # S7: sanfter Abschluss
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
    cap_y = round(1420 * sx)  # Exakt nach docs/RAHMEN.md (1420 bei 1920 Höhe, ab 1530 frei!)

    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f in range(1, TOTAL_FRAMES + 1):
            t = (f - 1) / FPS
            frame = Image.open(frames_dir / f"frame_{f:04d}.jpg").convert("RGBA")
            frame.alpha_composite(shade)

            overlay = Image.new("RGBA", (w, h))

            # 1. Bauteil-Marker
            for s0, s1, label, ax, ay, dx, dy, col in markers:
                if s0 <= t <= s1:
                    a = ease((t - s0) / 0.22) * ease((s1 - t) / 0.22)
                    draw_marker(overlay, w, h, label, ax, ay, dx, dy, col, a, marker_font)

            # 2. Einzeiliger Karaoke-Untertitel (y=1420, max 860px breit, nie zweizeilig!)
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
                            if "strom" in low or "elektronik" in low:
                                fill_col = (*CYAN, a_byte)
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
