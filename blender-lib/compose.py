"""Zentrales Post-Compositing (Magazin-Callouts, Pop-Untertitel, Headings, SFX-Mix) & H.264-Export.

Liest eine config.json (mit script, captions, voice, total_frames, markers, headings?, sfx)
und rendert das fertige 9:16-MP4 – ohne schwere Boxen, mit animiertem Pop-In.
"""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import re
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
FONT_ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
DEFAULT_AMBIENT = Path("/Volumes/Mac-Projekte/Home/Technik/public/sfx/ambient-bed-soft.wav")
COLORS = {
    "gold": (255, 210, 63),
    "orange": (255, 154, 60),
    "red": (255, 92, 122),
    "cyan": (45, 225, 194),
    "green": (72, 224, 118),
    "white": (255, 255, 255),
    "steel": (255, 255, 255),
}


def fit_rgba_overlay(
    ov_img: Image.Image,
    target_size: tuple[int, int],
    fit: str = "contain",
    anchor: str = "center",
    offset_xy: tuple[int, int] = (0, 0),
    premultiplied: bool = False,
    opacity: float = 1.0,
) -> Image.Image:
    """Skaliert und platziert ein transparentes Overlay ohne schwarze Ränder oder Verzerrung.

    fit:
      - "contain": Seitenverhältnis behalten, transparent auffüllen (Standard)
      - "cover":   Seitenverhältnis behalten, zentriert beschneiden
      - "stretch": Exakt auf target_size dehnen (nur bei bewusster Angabe)
    """
    import numpy as np

    tw, th = target_size
    rgba = np.asarray(ov_img.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = rgba[..., :3]
    alpha = rgba[..., 3:4]

    if premultiplied:
        safe_a = np.where(alpha > 1e-4, alpha, 1.0)
        rgb = np.where(alpha > 1e-4, np.clip(rgb / safe_a, 0.0, 1.0), 0.0)

    sw, sh = ov_img.size
    if (sw, sh) != (tw, th):
        if fit == "stretch":
            nw, nh = tw, th
        elif fit == "cover":
            scale = max(tw / max(1, sw), th / max(1, sh))
            nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
        else:
            scale = min(tw / max(1, sw), th / max(1, sh))
            nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))

        pm = np.concatenate([rgb * alpha, alpha], axis=-1)
        pm_img = Image.fromarray(np.clip(pm * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
        pm_resized = pm_img.resize((nw, nh), Image.Resampling.LANCZOS)
        pm_arr = np.asarray(pm_resized, dtype=np.float32) / 255.0
        r_a = pm_arr[..., 3:4]
        safe_ra = np.where(r_a > 1e-4, r_a, 1.0)
        r_rgb = np.where(r_a > 1e-4, np.clip(pm_arr[..., :3] / safe_ra, 0.0, 1.0), 0.0)
    else:
        nw, nh = sw, sh
        r_rgb, r_a = rgb, alpha

    if opacity < 1.0:
        r_a = r_a * max(0.0, float(opacity))

    out = np.zeros((th, tw, 4), dtype=np.float32)
    ox, oy = int(offset_xy[0]), int(offset_xy[1])
    if anchor == "top":
        px, py = (tw - nw) // 2 + ox, oy
    elif anchor == "bottom":
        px, py = (tw - nw) // 2 + ox, (th - nh) + oy
    else:
        px, py = (tw - nw) // 2 + ox, (th - nh) // 2 + oy

    src_x0, src_y0 = max(0, -px), max(0, -py)
    dst_x0, dst_y0 = max(0, px), max(0, py)
    cw = min(nw - src_x0, tw - dst_x0)
    ch = min(nh - src_y0, th - dst_y0)
    if cw > 0 and ch > 0:
        out[dst_y0:dst_y0 + ch, dst_x0:dst_x0 + cw, :3] = r_rgb[src_y0:src_y0 + ch, src_x0:src_x0 + cw]
        out[dst_y0:dst_y0 + ch, dst_x0:dst_x0 + cw, 3:4] = r_a[src_y0:src_y0 + ch, src_x0:src_x0 + cw]

    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def composite_overlay_rgba(
    base_img: Image.Image,
    ov_img: Image.Image,
    blend: str = "alpha",
) -> Image.Image:
    """Mischt ein bereits eingepasstes RGBA-Overlay über `base_img` (alpha/screen/add)."""
    if blend == "alpha":
        out = base_img.convert("RGBA").copy()
        out.alpha_composite(ov_img.convert("RGBA"))
        return out
    import numpy as np

    b = np.asarray(base_img.convert("RGBA"), dtype=np.float32) / 255.0
    o = np.asarray(ov_img.convert("RGBA"), dtype=np.float32) / 255.0
    a = o[..., 3:4]
    if blend == "add":
        rgb = np.clip(b[..., :3] + o[..., :3] * a, 0.0, 1.0)
    elif blend == "screen":
        scr = 1.0 - (1.0 - b[..., :3]) * (1.0 - o[..., :3])
        rgb = b[..., :3] * (1.0 - a) + scr * a
    else:
        raise ValueError(f"Unbekannter Overlay-Blend-Modus: {blend!r}")
    out_arr = np.concatenate([rgb, b[..., 3:4]], axis=-1)
    return Image.fromarray(np.clip(out_arr * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def resolve_overlay_window(ov_cfg: dict, fps: float, total_frames: int) -> tuple[int, int]:
    """Löst start_s/end_s (FPS-unabhängig) oder start_frame/end_frame in (s_f, e_f) auf."""
    if "start_s" in ov_cfg:
        s_f = max(1, int(round(float(ov_cfg["start_s"]) * fps)) + 1)
    else:
        s_f = int(ov_cfg.get("start_frame", 1))
    if "end_s" in ov_cfg:
        e_f = min(total_frames, int(round(float(ov_cfg["end_s"]) * fps)))
    else:
        e_f = int(ov_cfg.get("end_frame", total_frames))
    return s_f, e_f


def resolve_overlay_local_index(ov_cfg: dict, frame_num: int, fps: float, total_frames: int) -> int | None:
    """Löst das aktive Overlay-Frame FPS-unabhängig auf (unterstützt `source_fps` != Video-`fps`).

    Verhindert Überlauf über den letzten Quellframe (z. B. 1 s 30-fps-Overlay auf 60-fps-Video
    liefert am Frame 60 exakt Quellframe 30 statt 31).
    """
    import math

    s_f, e_f = resolve_overlay_window(ov_cfg, fps, total_frames)
    if not (s_f <= frame_num <= e_f):
        return None
    offset = int(ov_cfg.get("offset", 1))
    src_fps = float(ov_cfg.get("source_fps", ov_cfg.get("fps", fps)))
    if src_fps <= 0 or fps <= 0:
        raise ValueError(f"Ungültige Overlay-FPS: source_fps={src_fps}, video_fps={fps}")
    if abs(src_fps - fps) < 1e-6:
        raw_idx = frame_num - s_f + offset
    else:
        elapsed_s = (frame_num - s_f) / float(fps)
        raw_idx = int(math.floor(elapsed_s * src_fps + 1e-9)) + offset

    if "source_frames" in ov_cfg:
        max_idx = offset + max(0, int(ov_cfg["source_frames"]) - 1)
    else:
        win_dur_s = (e_f - s_f + 1) / float(fps)
        max_idx = offset + max(0, int(round(win_dur_s * src_fps)) - 1)
    return min(raw_idx, max_idx)


def resolve_tracked_marker(marker: dict, tracks: dict, frame_num: int) -> dict:
    """Bindet eine kamerabezogene Beschriftung (Marker) an den 2D-Track des aktuellen Frames."""
    tr_id = marker.get("track")
    if tr_id and tr_id in tracks and str(frame_num) in tracks[tr_id]:
        tdx, tdy = tracks[tr_id][str(frame_num)]
        return {**marker, "dx": max(0.0, min(1.0, float(tdx))), "dy": max(0.0, min(1.0, float(tdy)))}
    return marker


def apply_overlays(
    frame_rgba: Image.Image,
    overlays: list[dict],
    frame_num: int,
    fps: float,
    total_frames: int,
    on_missing_default: str = "warn",
) -> Image.Image:
    """Wendet alle aktiven transparenten PNG-Overlays sauber auf ein Frame an."""
    out = frame_rgba
    target_size = out.size
    for ov_cfg in overlays:
        local_idx = resolve_overlay_local_index(ov_cfg, frame_num, fps, total_frames)
        if local_idx is None:
            continue
        ov_pattern = ov_cfg.get("pattern", "frame_{:04d}.png")
        ov_path = Path(ov_cfg["dir"]) / ov_pattern.format(local_idx)
        on_missing = str(ov_cfg.get("on_missing", on_missing_default))
        if not ov_path.exists():
            msg = f"Overlay-Frame fehlt: {ov_path} (Video-Frame {frame_num}, lokal {local_idx})"
            if on_missing == "error":
                raise FileNotFoundError(msg)
            if on_missing == "warn":
                print(f"WARN: {msg}")
            continue
        ov_raw = Image.open(ov_path)
        ov_fit = fit_rgba_overlay(
            ov_raw,
            target_size=target_size,
            fit=str(ov_cfg.get("fit", "contain")),
            anchor=str(ov_cfg.get("anchor", "center")),
            offset_xy=tuple(ov_cfg.get("offset_xy", (0, 0))),
            premultiplied=bool(ov_cfg.get("premultiplied", False)),
            opacity=float(ov_cfg.get("opacity", 1.0)),
        )
        out = composite_overlay_rgba(out, ov_fit, blend=str(ov_cfg.get("blend", "alpha")))
    return out


def parse_color(val, fallback=(255, 210, 63)):
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        return (int(val[0]), int(val[1]), int(val[2]))
    if isinstance(val, str):
        s = val.strip()
        if s in COLORS:
            return COLORS[s]
        if s.startswith("#") and len(s) == 7:
            try:
                return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))
            except ValueError:
                pass
    return fallback


def load_font(path: str, size: int, index: int = 0):
    return ImageFont.truetype(path, size, index=index)


def draw_shadow_text(overlay: Image.Image, xy, text: str, font, fill, shadow_alpha: int = 210, offset: int = 3, stroke_w: int = 2):
    """Kräftiger, moderner UI-Text: weicher Schatten + dezente Kontur + scharfer Vordergrund."""
    x, y = xy
    draw_ov = ImageDraw.Draw(overlay)
    bbox = draw_ov.textbbox((x, y), text, font=font)
    pad = max(8, offset * 3 + stroke_w)
    bx0, by0 = max(0, int(bbox[0] - pad)), max(0, int(bbox[1] - pad))
    bx1, by1 = min(overlay.width, int(bbox[2] + pad)), min(overlay.height, int(bbox[3] + pad + offset))
    if bx1 > bx0 and by1 > by0:
        sh = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x - bx0, y - by0 + offset), text, font=font, fill=(6, 10, 16, shadow_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=max(2, offset)))
        overlay.alpha_composite(sh, dest=(bx0, by0))
    ImageDraw.Draw(overlay).text(
        (x, y), text, font=font, fill=fill,
        stroke_width=stroke_w, stroke_fill=(8, 12, 18, min(255, shadow_alpha)),
    )


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def build_caption_groups(script_path: Path, captions_path: Path):
    text = script_path.read_text(encoding="utf-8").strip()
    sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text))
    words = json.loads(captions_path.read_text(encoding="utf-8"))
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
    return groups, [g[0] for g in groups]


def draw_magazine_callout(overlay: Image.Image, w: int, h: int, m: dict, t: float, font_title, font_sub):
    """Magazin-Callout ohne schwere Box: Titel + Unterzeile, farbige Unterstreichung -> Hinweislinie -> Ring-Punkt."""
    s0, s1 = m["start"], m["end"]
    in_t = min(1.0, (t - s0) / 0.25)
    out_t = min(1.0, (s1 - t) / 0.20)
    alpha = ease(in_t) * ease(out_t)
    if alpha <= 0.02:
        return

    pop = ease_out_back(in_t)
    col = parse_color(m.get("color", "gold"), COLORS["gold"])
    a = round(248 * alpha)
    sh_a = round(210 * alpha)
    draw = ImageDraw.Draw(overlay)
    sx = w / 1080.0

    lx, ly = int(m["ax"] * w), int(m["ay"] * h)
    dx, dy = int(m["dx"] * w), int(m["dy"] * h)

    label = m.get("label") or m.get("title") or ""
    sub = m.get("sub", "")
    tw = draw.textlength(label, font=font_title)
    sw = draw.textlength(sub, font=font_sub) if sub else 0.0
    line_len = max(tw, sw)

    # Textblock links oder rechts am Ankerpunkt, sicher innerhalb der Ränder (rechts 120px frei)
    on_left = lx < dx
    tx0 = max(round(60 * sx), min(lx - round(line_len) if on_left else lx, w - round(130 * sx) - round(line_len)))
    tx1 = tx0 + round(line_len)
    line_y = ly + round(6 * sx)
    anchor_x = tx1 if on_left else tx0

    # Hinweislinie wächst animiert vom Text zum Bauteil
    px = round(anchor_x + (dx - anchor_x) * ease(in_t))
    py = round(line_y + (dy - line_y) * ease(in_t))
    draw.line([(tx0, line_y), (tx1, line_y)], fill=(*col, a), width=max(3, round(4.5 * sx)))
    draw.line([(anchor_x, line_y), (px, py)], fill=(*col, a), width=max(2, round(3.8 * sx)))

    # Ring-Punkt am Bauteil mit Pop-In
    r_outer = max(5, round(11 * sx * pop))
    r_inner = max(3, round(5 * sx * pop))
    draw.ellipse((dx - r_outer, dy - r_outer, dx + r_outer, dy + r_outer), fill=(12, 16, 22, round(195 * alpha)), outline=(*col, a), width=max(2, round(3.5 * sx)))
    draw.ellipse((dx - r_inner, dy - r_inner, dx + r_inner, dy + r_inner), fill=(*col, a))

    # Größerer, kräftiger Callout-Text sauber ÜBER der Unterstreichung (kein Durchstreichen!)
    if sub:
        ty = ly - round(94 * sx)
        draw_shadow_text(overlay, (tx0, ty), label, font_title, (*COLORS["white"], a), shadow_alpha=sh_a, offset=max(2, round(3 * sx)), stroke_w=max(1, round(2 * sx)))
        draw_shadow_text(overlay, (tx0, ty + round(48 * sx)), sub, font_sub, (*COLORS["steel"], a), shadow_alpha=sh_a, offset=max(2, round(2 * sx)), stroke_w=max(1, round(1.5 * sx)))
    else:
        ty = ly - round(54 * sx)
        draw_shadow_text(overlay, (tx0, ty), label, font_title, (*COLORS["white"], a), shadow_alpha=sh_a, offset=max(2, round(3 * sx)), stroke_w=max(1, round(2 * sx)))


def draw_sth_cover(overlay: Image.Image, w: int, h: int, cov: dict, t: float, font_eye, font_title, font_sub, force_full: bool = False):
    """Intro-Cover-Overlay im so.thats.how-Stil (dunkler Top-Verlauf, gelber Eyebrow, fetter Titel + gelber Punkt)."""
    s1 = cov.get("end", 2.2)
    if not force_full and t > s1:
        return
    alpha = 1.0 if force_full else ease((s1 - t) / 0.35)
    if alpha <= 0.02:
        return
    sx = w / 1080.0
    a = round(255 * alpha)
    draw = ImageDraw.Draw(overlay)

    # Weicher dunkler Verlauf oben für perfekte Lesbarkeit
    y_grad = int(0.32 * h)
    for y in range(0, y_grad):
        ga = round(215 * alpha * (1.0 - ease(y / max(1, y_grad))))
        draw.line((0, y, w, y), fill=(5, 8, 14, ga))

    x0 = round(84 * sx)
    y_eye = round(140 * sx)
    eyebrow = " ".join(list(cov.get("eyebrow", "SO FUNKTIONIERT ES WIRKLICH").upper())) if cov.get("track_eyebrow", False) else cov.get("eyebrow", "SO FUNKTIONIERT ES WIRKLICH").upper()
    accent_name = cov.get("accent_color", "gold")
    gold = parse_color(accent_name, (245, 184, 46))
    draw_shadow_text(overlay, (x0, y_eye), eyebrow, font_eye, (*gold, a), shadow_alpha=round(180 * alpha), offset=2, stroke_w=0)

    title_txt = cov.get("title", "Waschmaschine")
    y_title = round(182 * sx)
    # Mehrzeiliger Titel falls '\n' enthalten
    lines = title_txt.split("\n")
    for li, ln in enumerate(lines):
        ly = y_title + li * round(98 * sx)
        draw_shadow_text(overlay, (x0, ly), ln, font_title, (255, 255, 255, a), shadow_alpha=round(200 * alpha), offset=3, stroke_w=0)
        if li == len(lines) - 1 and cov.get("yellow_dot", True) and not ln.rstrip().endswith(("?", "!", ".")):
            lw = draw.textlength(ln, font=font_title)
            draw_shadow_text(overlay, (x0 + lw, ly), ".", font_title, (*gold, a), shadow_alpha=round(200 * alpha), offset=3, stroke_w=0)

    sub = cov.get("sub", "")
    if sub:
        y_sub = y_title + len(lines) * round(98 * sx) + round(14 * sx)
        draw_shadow_text(overlay, (x0, y_sub), sub, font_sub, (205, 214, 226, a), shadow_alpha=round(180 * alpha), offset=2, stroke_w=0)


def draw_sth_callout(overlay: Image.Image, w: int, h: int, m: dict, t: float, font_lbl):
    """Schlanker Diagramm-Callout im so.thats.how-Stil (kleine orange/weiße Großbuchstaben + dünne Linie)."""
    s0, s1 = m["start"], m["end"]
    in_t = min(1.0, (t - s0) / 0.22)
    out_t = min(1.0, (s1 - t) / 0.20)
    alpha = ease(in_t) * ease(out_t)
    if alpha <= 0.02:
        return
    sx = w / 1080.0
    a = round(245 * alpha)
    col = parse_color(m.get("color", "orange"), COLORS["orange"])
    draw = ImageDraw.Draw(overlay)

    lx, ly = int(m["ax"] * w), int(m["ay"] * h)
    dx, dy = int(m["dx"] * w), int(m["dy"] * h)
    label = m.get("label") or m.get("title") or "".upper()
    tw = draw.textlength(label, font=font_lbl)
    tx0 = max(round(50 * sx), min(int(lx - tw * 0.5), w - round(90 * sx) - int(tw)))

    px = round(lx + (dx - lx) * ease(in_t))
    py = round(ly + round(18 * sx) + (dy - (ly + round(18 * sx))) * ease(in_t))
    draw.line([(lx, ly + round(18 * sx)), (px, py)], fill=(*col, a), width=max(2, round(2.5 * sx)))
    r = max(3, round(5 * sx))
    draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=(*col, a))
    draw_shadow_text(overlay, (tx0, ly - round(14 * sx)), label, font_lbl, (*col, a), shadow_alpha=round(200 * alpha), offset=2, stroke_w=0)


def draw_heading(overlay: Image.Image, w: int, h: int, hd: dict, t: float, font_hd):
    s0, s1 = hd["start"], hd["end"]
    alpha = ease((t - s0) / 0.22) * ease((s1 - t) / 0.22)
    if alpha <= 0.02:
        return
    sx = w / 1080.0
    a = round(242 * alpha)
    col = parse_color(hd.get("color", "gold"), COLORS["gold"])
    draw = ImageDraw.Draw(overlay)
    parts = [p for p in re.split(r"(\[[^\]]+\])", hd["text"].upper()) if p]
    plain_txt = "".join(p[1:-1] if p.startswith("[") and p.endswith("]") else p for p in parts)
    tw = draw.textlength(plain_txt, font=font_hd)
    x = (w - tw) / 2.0
    y = round(305 * sx)
    draw.line([(x, y + round(44 * sx)), (x + tw, y + round(44 * sx))], fill=(*col, a), width=max(2, round(3.5 * sx)))
    cx = x
    for part in parts:
        is_acc = part.startswith("[") and part.endswith("]")
        txt = part[1:-1] if is_acc else part
        fill_c = (*col, a) if is_acc else (*COLORS["white"], a)
        draw_shadow_text(overlay, (cx, y), txt, font_hd, fill_c, shadow_alpha=round(200 * alpha), offset=max(2, round(3 * sx)), stroke_w=max(1, round(2 * sx)))
        cx += draw.textlength(txt, font=font_hd)


def validate_compose_config(cfg: dict) -> list[str]:
    """Prüft feste Wisonaut-Qualitätsregeln (Titel-Cut, Akzentfarbe, Ruhezone, SFX-Pfade)."""
    issues: list[str] = []
    accent = cfg.get("accent_color", "gold")
    cov = cfg.get("cover") or {}
    if cov:
        if float(cov.get("end", 2.4)) > 2.8:
            issues.append(f"Titel-Einblendung cover.end={cov.get('end')}s überschreitet 2.8s")
        if cov.get("accent_color") and cov.get("accent_color") != accent:
            issues.append(f"Uneinheitliche Akzentfarbe: cover={cov.get('accent_color')} != accent_color={accent}")
    if cfg.get("headings"):
        issues.append("Zwischen-Überschriften (headings) im laufenden Clip sind nicht erlaubt")
    for idx, m in enumerate(cfg.get("markers", [])):
        if m.get("color") and m.get("color") != accent:
            issues.append(f"Marker[{idx}] '{m.get('label')}' hat abweichende Farbe {m.get('color')} != {accent}")
        ay = float(m.get("ay", 0.24))
        if not (0.10 <= ay <= 0.75):
            issues.append(f"Marker[{idx}] '{m.get('label')}' ay={ay} verletzt Ruhezone [0.10..0.75]")
    for idx, s in enumerate(cfg.get("sfx", [])):
        if not Path(s["path"]).exists():
            issues.append(f"SFX[{idx}] fehlt: {s['path']}")
    valid_fits = {"contain", "cover", "stretch"}
    valid_blends = {"alpha", "screen", "add"}
    valid_missing = {"error", "warn", "skip"}
    for idx, ov in enumerate(cfg.get("overlays", [])):
        if not ov.get("dir"):
            issues.append(f"Overlay[{idx}] fehlt Pflichtfeld 'dir'")
        if ov.get("fit", "contain") not in valid_fits:
            issues.append(f"Overlay[{idx}] hat ungültiges fit='{ov.get('fit')}'")
        if ov.get("blend", "alpha") not in valid_blends:
            issues.append(f"Overlay[{idx}] hat ungültiges blend='{ov.get('blend')}'")
        if ov.get("on_missing", "warn") not in valid_missing:
            issues.append(f"Overlay[{idx}] hat ungültiges on_missing='{ov.get('on_missing')}'")
        opacity = float(ov.get("opacity", 1.0))
        if not (0.0 <= opacity <= 1.0):
            issues.append(f"Overlay[{idx}] opacity={opacity} außerhalb [0.0..1.0]")
        src_fps = ov.get("source_fps", ov.get("fps"))
        if src_fps is not None and float(src_fps) <= 0:
            issues.append(f"Overlay[{idx}] hat ungültige source_fps={src_fps}")
        if "start_s" in ov and "end_s" in ov and float(ov["start_s"]) >= float(ov["end_s"]):
            issues.append(f"Overlay[{idx}] start_s={ov['start_s']} >= end_s={ov['end_s']}")
        if "start_frame" in ov and "end_frame" in ov and int(ov["start_frame"]) > int(ov["end_frame"]):
            issues.append(f"Overlay[{idx}] start_frame={ov['start_frame']} > end_frame={ov['end_frame']}")
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--upscale-1080", action="store_true")
    ap.add_argument("--hw", action="store_true", help="Nutze Apple Silicon h264_videotoolbox statt libx264")
    ap.add_argument("--still-frame", type=int, default=0, help="Rendert nur 1 Prüf-JPEG statt MP4")
    ap.add_argument("--check-frames", default="", help="Kommagetrennte Frame-Nummern für schnellen 4-Punkt-Check inkl. Callouts & Untertitel")
    ap.add_argument("--strict", action="store_true", help="Bricht bei Qualitätsregel-Verstoß ab")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    cfg_issues = validate_compose_config(cfg)
    for iss in cfg_issues:
        print(f"CHECK_WARN: {iss}")
    if args.strict and cfg_issues:
        raise SystemExit(f"compose.py --strict fehlgeschlagen ({len(cfg_issues)} Verstöße)")
    fps = cfg.get("fps", 30)
    total_frames = cfg["total_frames"]
    dur_s = total_frames / fps
    style = cfg.get("style", "default")
    cover_cfg = cfg.get("cover", None)

    frames_dir = Path(args.frames)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    first = Image.open(frames_dir / "frame_0001.jpg")
    w, h = first.size
    is_landscape = w > h
    sx = (h / 1080.0) if is_landscape else (w / 1080.0)

    cap_font_size = max(24, round(56 * sx))
    title_font_size = max(20, round(42 * sx))
    sub_font_size = max(16, round(28 * sx))
    hd_font_size = max(18, round(36 * sx))

    cap_font = ImageFont.truetype(FONT_ARIAL_BOLD, cap_font_size)      # Wie am Anfang (Arial Bold)
    title_font = load_font(FONT_AVENIR, title_font_size, index=8)      # Avenir Next Heavy
    sub_font = load_font(FONT_AVENIR, sub_font_size, index=0)          # Avenir Next Bold
    hd_font = load_font(FONT_AVENIR, hd_font_size, index=8)            # Avenir Next Heavy
    sth_eye_font = load_font(FONT_AVENIR, max(14, round(26 * sx)), index=0)
    sth_title_font = load_font(FONT_AVENIR, max(36, round(92 * sx)), index=8)
    sth_sub_font = load_font(FONT_AVENIR, max(18, round(32 * sx)), index=4)
    sth_lbl_font = load_font(FONT_AVENIR, max(16, round(28 * sx)), index=0)

    shade = Image.new("RGBA", (w, h))
    sd = ImageDraw.Draw(shade)
    y0 = int(0.66 * h)
    for y in range(y0, h):
        sd.line((0, y, w, y), fill=(8, 11, 16, round(175 * ease((y - y0) / max(1, h - y0)))))

    groups, marks = build_caption_groups(Path(cfg["script"]), Path(cfg["captions"]))
    markers = cfg.get("markers", [])
    headings = cfg.get("headings", [])
    highlights = cfg.get("highlights", {})
    default_accent = parse_color(cfg.get("accent_color", "gold"), COLORS["gold"])
    overlays = cfg.get("overlays", [])
    tracks = json.loads(Path(cfg["tracks"]).read_text(encoding="utf-8")) if cfg.get("tracks") and Path(cfg["tracks"]).exists() else {}
    max_cap_w = round(w * (0.78 if is_landscape else 0.80))
    cap_y = round(h * (0.83 if is_landscape else 0.74))

    def render_frame_img(f: int) -> Image.Image:
        t = (f - 1) / fps
        frame = Image.open(frames_dir / f"frame_{f:04d}.jpg").convert("RGBA")

        # Optionale transparente Manim-/Motion-Overlays (PNG-Sequenz mit Alpha-Kanal)
        frame = apply_overlays(
            frame,
            overlays,
            frame_num=f,
            fps=fps,
            total_frames=total_frames,
            on_missing_default="error" if args.strict else "warn",
        )

        frame.alpha_composite(shade)
        overlay = Image.new("RGBA", (w, h))

        if cover_cfg:
            draw_sth_cover(overlay, w, h, cover_cfg, t, sth_eye_font, sth_title_font, sth_sub_font)

        for hd in headings:
            if hd["start"] <= t <= hd["end"]:
                draw_heading(overlay, w, h, hd, t, hd_font)

        for m in markers:
            if m["start"] <= t <= m["end"]:
                m_use = resolve_tracked_marker(m, tracks, f)
                if style == "sothatshow":
                    draw_sth_callout(overlay, w, h, m_use, t, sth_lbl_font)
                else:
                    draw_magazine_callout(overlay, w, h, m_use, t, title_font, sub_font)

        gi = bisect_right(marks, t) - 1
        if gi >= 0:
            g_start, part = groups[gi]
            g_end = min(part[-1]["endMs"] / 1000.0 + 0.26, marks[gi + 1] if gi + 1 < len(marks) else dur_s)
            alpha = ease((t - g_start) / 0.04) * ease((g_end - t) / 0.04)
            if alpha > 0.02:
                items = [w_item["text"].strip() for w_item in part]
                full_line = " ".join(items)
                draw = ImageDraw.Draw(overlay)
                font_use = cap_font
                line_w = draw.textlength(full_line, font=font_use)
                if line_w > max_cap_w:
                    font_use = ImageFont.truetype(FONT_ARIAL_BOLD, max(18, int(cap_font_size * (max_cap_w / line_w))))
                    line_w = draw.textlength(full_line, font=font_use)

                x = (w - line_w) / 2.0
                active_idx = max(0, bisect_right([w_item["startMs"] / 1000.0 for w_item in part], t) - 1)
                a_byte = round(255 * alpha)
                stroke_w = max(2, round(4 * sx))

                for j, word_txt in enumerate(items):
                    is_active = j == active_idx
                    if style == "sothatshow":
                        ww = draw.textlength(word_txt, font=font_use)
                        if is_active:
                            pad_x, pad_y = round(12 * sx), round(4 * sx)
                            draw.rounded_rectangle(
                                (x - pad_x, cap_y - pad_y, x + ww + pad_x, cap_y + cap_font_size + pad_y * 2),
                                radius=max(6, round(12 * sx)),
                                fill=(224, 122, 24, a_byte),
                            )
                        draw_shadow_text(overlay, (x, cap_y), word_txt, font_use, (255, 255, 255, a_byte), shadow_alpha=round(180 * alpha), offset=2, stroke_w=0)
                    else:
                        fill_col = COLORS["white"]
                        if is_active:
                            fill_col = default_accent
                            low = word_txt.lower()
                            for c_name, keys in highlights.items():
                                if any(k in low for k in keys):
                                    fill_col = COLORS.get(c_name, default_accent)
                                    break
                        draw.text(
                            (x, cap_y),
                            word_txt,
                            font=font_use,
                            fill=(*fill_col, a_byte),
                            stroke_width=stroke_w,
                            stroke_fill=(10, 14, 20, a_byte),
                        )
                    x += draw.textlength(word_txt + " ", font=font_use)

        frame.alpha_composite(overlay)
        return frame.convert("RGB")

    if args.check_frames.strip():
        chk_dir = out_path if out_path.suffix == "" else out_path.parent
        chk_dir.mkdir(parents=True, exist_ok=True)
        for raw_f in args.check_frames.split(","):
            raw_f = raw_f.strip()
            if not raw_f:
                continue
            cf = int(raw_f)
            if not (frames_dir / f"frame_{cf:04d}.jpg").exists():
                print(f"CHECK_SKIP: frame_{cf:04d}.jpg nicht gefunden")
                continue
            out_jpg = chk_dir / f"check_{cf:04d}.jpg"
            render_frame_img(cf).save(out_jpg, quality=92)
            print(f"CHECK_DONE: {out_jpg}")
        return

    if args.still_frame > 0:
        render_frame_img(args.still_frame).save(out_path, quality=92)
        print(f"STILL_DONE: {out_path}")
        return

    if cover_cfg and cover_cfg.get("export_jpg"):
        cf = cover_cfg.get("still_frame", 15)
        c_img = Image.open(frames_dir / f"frame_{cf:04d}.jpg").convert("RGBA")
        c_img.alpha_composite(shade)
        c_ov = Image.new("RGBA", (w, h))
        draw_sth_cover(c_ov, w, h, cover_cfg, 0.0, sth_eye_font, sth_title_font, sth_sub_font, force_full=True)
        c_img.alpha_composite(c_ov)
        c_img.convert("RGB").save(cover_cfg["export_jpg"], quality=94)
        print(f"COVER_DONE: {cover_cfg['export_jpg']}")

    cmd = [
        "ffmpeg", "-v", "error", "-nostdin", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", cfg["voice"],
    ]
    filter_parts = ["[1:a]apad,asplit=2[v0][vsc]"]
    mix_labels = ["[v0]"]
    next_idx = 2

    amb_cfg = cfg.get("ambient", True)
    amb_path = None
    amb_vol = 0.35
    if isinstance(amb_cfg, dict):
        amb_path = Path(amb_cfg.get("path", DEFAULT_AMBIENT))
        amb_vol = float(amb_cfg.get("vol", 0.35))
    elif amb_cfg is True and DEFAULT_AMBIENT.exists():
        amb_path = DEFAULT_AMBIENT
    elif isinstance(amb_cfg, str) and amb_cfg not in ("", "none", "false"):
        amb_path = DEFAULT_AMBIENT if amb_cfg == "auto" else Path(amb_cfg)

    if amb_path is not None and amb_path.exists():
        cmd += ["-stream_loop", "-1", "-i", str(amb_path)]
        fade_out_st = max(0.2, dur_s - 0.8)
        filter_parts.append(
            f"[{next_idx}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{dur_s:.3f},volume={amb_vol:.3f},afade=t=in:d=0.4,afade=t=out:st={fade_out_st:.3f}:d=0.8[amb_raw]"
        )
        filter_parts.append(
            "[amb_raw][vsc]sidechaincompress=threshold=0.02:ratio=4:attack=20:release=250[amb]"
        )
        mix_labels.append("[amb]")
        next_idx += 1
    else:
        filter_parts[0] = "[1:a]apad[v0]"

    sfx_items = list(cfg.get("sfx", []))
    if cfg.get("storyboard"):
        try:
            import storyboard_bridge as _sbb
            sb_path = Path(cfg["storyboard"])
            if sb_path.exists():
                sb_data = _sbb.load_storyboard(sb_path)
                repo_root = Path(__file__).resolve().parent.parent
                sfx_items.extend(_sbb.extract_compose_sfx(sb_data, repo_root))
        except Exception as _exc:
            print(f"WARN: storyboard sound_events nicht geladen: {_exc}")

    for sfx in sfx_items:
        s_path = sfx.get("path")
        if not s_path or not Path(s_path).exists():
            continue
        delay_ms = int(sfx["ms"]) if "ms" in sfx else int(round(float(sfx.get("t", 0.0)) * 1000.0))
        s_vol = float(sfx.get("vol", sfx.get("volume", 0.25)))
        cmd += ["-i", str(s_path)]
        filter_parts.append(f"[{next_idx}:a]aresample=48000,aformat=channel_layouts=mono,volume={s_vol:.3f},adelay={delay_ms}|{delay_ms}[s{next_idx}]")
        mix_labels.append(f"[s{next_idx}]")
        next_idx += 1

    target_size = (1920, 1080) if w > h else (1080, 1920)
    vf = [f"-vf", f"scale={target_size[0]}:{target_size[1]}:flags=lanczos"] if (args.upscale_1080 and (w, h) != target_size) else []
    v_codec = ["-c:v", "h264_videotoolbox", "-b:v", "12M", "-pix_fmt", "yuv420p"] if args.hw else ["-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p"]

    filter_parts.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,alimiter=limit=0.89:level=false[aout]")
    cmd += [
        "-filter_complex", ";".join(filter_parts),
        "-map", "0:v", "-map", "[aout]",
        *vf,
        "-t", f"{dur_s:.3f}",
        *v_codec,
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
        "-movflags", "+faststart",
        str(out_path),
    ]

    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f in range(1, total_frames + 1):
            proc.stdin.write(render_frame_img(f).tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise SystemExit("FFmpeg-Export fehlgeschlagen!")

    print(f"EXPORT_DONE: {out_path}")


if __name__ == "__main__":
    main()
