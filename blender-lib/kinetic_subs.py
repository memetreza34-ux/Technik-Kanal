"""Wisonaut 2026 Viral Floating-Pill Subtitles & 2-Line Question Hooks (0 Credits).

Direkt abgeleitet aus Armans 4 viralen Instagram-Referenzen (@sparethoughtstudios 531K Likes,
@so.thats.how, @zekoshows, @inside_decoded):
- **KEIN schwerer schwarzer Kasten mehr hinter dem ganzen Untertitel!**
- **Floating Single-Word-Pill (`draw_floating_pill_subtitle`)**: Luftiger, gestochen scharfer
  weißer Text mit weichem Drop-Shadow – NUR das aktuell gesprochene Wort bekommt eine enge,
  knackige farbige Pill (`#2F7CF6` Blau, `#FF7A2F` Orange oder `#FF3B30` Alarm-Rot)!
- **2-Zeilen-Frage-Hook (`draw_question_hook`)**: Nur in Sek. 0–2,5 (Zeile 1 Weiß, Zeile 2 Akzentfarbe),
  verschwindet danach komplett!
- **Mikro-Hinweis (`draw_micro_disclaimer`)**: Zarter Glaubwürdigkeits-Hinweis (`Feld sichtbar gemacht ·
  in echt unsichtbar` oder `3D-Rekonstruktion`) wie bei @sparethoughtstudios & @inside_decoded!
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


FONT_HELV = "/System/Library/Fonts/HelveticaNeue.ttc"  # 0=Reg, 1=Bold, 7=Light, 10=Medium

COL_WHITE = (248, 250, 254)
COL_BLUE_PILL = (46, 118, 246)
COL_ORANGE_PILL = (242, 112, 36)
COL_RED_PILL = (232, 54, 48)
COL_TEAL_PILL = (22, 178, 158)
COL_GOLD = (255, 192, 48)


def load_font(size: int, index: int = 10):
    try:
        return ImageFont.truetype(FONT_HELV, size=size, index=index)
    except Exception:
        return ImageFont.load_default()


def smoothstep(a: float, b: float, x: float) -> float:
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def build_word_groups(captions_path: Path, max_words: int = 3) -> list[list[dict]]:
    """Gruppiert Whisper-Wörter in knackige 2–3-Wort-Gruppen ohne Satzgrenzen zu zerreißen."""
    words = json.loads(captions_path.read_text(encoding="utf-8"))
    groups, cur = [], []
    for w in words:
        txt = w["text"].strip()
        if not txt or txt == "–":
            continue
        cur.append({"text": txt, "start": w["startMs"] / 1000.0, "end": w["endMs"] / 1000.0})
        if len(cur) >= max_words or txt.endswith((".", "!", "?", ":")):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def _draw_soft_shadow_text(ov: Image.Image, xy, text: str, font, fill, shadow_alpha: int = 215, offset: int = 3):
    x, y = xy
    draw_tmp = ImageDraw.Draw(ov, "RGBA")
    bbox = draw_tmp.textbbox((x, y), text, font=font)
    pad = 14
    bx0, by0 = max(0, int(bbox[0] - pad)), max(0, int(bbox[1] - pad))
    bx1, by1 = min(ov.width, int(bbox[2] + pad)), min(ov.height, int(bbox[3] + pad + offset))
    if bx1 > bx0 and by1 > by0:
        sh = Image.new("RGBA", (bx1 - bx0, by1 - by0), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x - bx0, y - by0 + offset), text, font=font, fill=(4, 7, 14, shadow_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=4.5))
        ov.alpha_composite(sh, dest=(bx0, by0))
    ImageDraw.Draw(ov, "RGBA").text((x, y), text, font=font, fill=fill)


def draw_question_hook(
    ov: Image.Image,
    t: float,
    line1: str,
    line2: str,
    end_s: float = 2.6,
    accent_col=COL_GOLD,
    y_top: int = 235,
):
    """Viraler 2-Zeilen-Frage-Hook oben im freien Bildraum (nur Sek. 0–2,6, danach komplett weg!)."""
    if t > end_s + 0.35:
        return
    a = smoothstep(0.04, 0.25, t) * (1.0 - smoothstep(end_s - 0.15, end_s + 0.30, t))
    if a <= 0.02:
        return
    ia = int(255 * a)
    f_hook = load_font(54, index=1)
    draw = ImageDraw.Draw(ov, "RGBA")

    w1 = draw.textlength(line1, font=f_hook)
    w2 = draw.textlength(line2, font=f_hook)
    _draw_soft_shadow_text(ov, ((ov.width - w1) * 0.5, y_top), line1, f_hook, (*COL_WHITE, ia), shadow_alpha=int(220 * a))
    _draw_soft_shadow_text(ov, ((ov.width - w2) * 0.5, y_top + 68), line2, f_hook, (*accent_col, ia), shadow_alpha=int(220 * a))


def draw_floating_pill_subtitle(
    ov: Image.Image,
    t: float,
    groups: list[list[dict]],
    font_sub=None,
    pill_col=COL_BLUE_PILL,
    danger_col=COL_RED_PILL,
    danger_keywords=("alarm", "piept", "gestohlen", "falsch", "reißt", "durchbrennt"),
    y_center: int = 1425,
):
    """Schwebender Untertitel OHNE schweren schwarzen Balken – NUR das aktive Wort sitzt in einer engen farbigen Pill!"""
    active = None
    for g in groups:
        if g[0]["start"] - 0.06 <= t <= g[-1]["end"] + 0.16:
            active = g
            break
    if not active:
        return

    if font_sub is None:
        font_sub = load_font(56, index=10)
    draw = ImageDraw.Draw(ov, "RGBA")
    sp_w = draw.textlength(" ", font=font_sub)
    ws = [draw.textlength(w["text"], font=font_sub) for w in active]
    total_w = sum(ws) + sp_w * max(0, len(active) - 1)

    cx = (ov.width - total_w) * 0.5
    ty = y_center - 30
    for w, ww in zip(active, ws):
        is_now = w["start"] - 0.04 <= t <= w["end"] + 0.06
        if is_now:
            is_danger = any(k in w["text"].lower() for k in danger_keywords)
            p_col = danger_col if is_danger else pill_col
            pad_x, pad_y = 14, 6
            draw.rounded_rectangle(
                (int(cx - pad_x), int(ty - pad_y), int(cx + ww + pad_x), int(ty + 62 + pad_y)),
                radius=12,
                fill=(*p_col, 242),
            )
            draw.text((cx, ty), w["text"], font=font_sub, fill=(*COL_WHITE, 255))
        else:
            _draw_soft_shadow_text(ov, (cx, ty), w["text"], font_sub, (*COL_WHITE, 248), shadow_alpha=225, offset=3)
        cx += ww + sp_w


def draw_micro_disclaimer(ov: Image.Image, text: str, alpha: float = 0.85, pos: str = "bottom_left"):
    """Feiner Glaubwürdigkeits-Hinweis wie bei @sparethoughtstudios & @inside_decoded."""
    if alpha <= 0.02 or not text:
        return
    ia = int(230 * alpha)
    f_disc = load_font(22, index=0)
    draw = ImageDraw.Draw(ov, "RGBA")
    tw = draw.textlength(text, font=f_disc)
    if pos == "top_right":
        x0 = ov.width - tw - 54
        y0 = 112
        draw.rounded_rectangle((int(x0 - 16), int(y0 - 8), int(x0 + tw + 16), int(y0 + 34)), radius=8, fill=(255, 200, 48, int(215 * alpha)))
        draw.text((x0, y0), text, font=f_disc, fill=(14, 18, 26, ia))
    else:
        x0 = 56
        y0 = 1525
        _draw_soft_shadow_text(ov, (x0, y0), text, f_disc, (218, 224, 234, ia), shadow_alpha=int(180 * alpha), offset=2)
