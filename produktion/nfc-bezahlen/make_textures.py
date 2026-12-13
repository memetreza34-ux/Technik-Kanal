"""Erzeugt 2K-Texturen für den NFC-Short:
1) card_front.png (1600x1008, ISO/IEC 7810 ID-1 Seitenverhältnis 85.6x53.98)
2) screen_idle.png (1024x1280) – Terminal-Anzeige "Bitte Karte halten · 14,90 €"
3) screen_done.png (1024x1280) – Terminal-Anzeige "Bezahlt · Grüner Haken"
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path("/Volumes/T7/Technik-Ausgaben/nfc-short/textures")
OUT.mkdir(parents=True, exist_ok=True)

FONT_AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
FONT_ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def fnt(size: int, bold: bool = True, idx: int = 8):
    try:
        return ImageFont.truetype(FONT_AVENIR, size, index=idx if bold else 4)
    except Exception:
        return ImageFont.truetype(FONT_ARIAL_BOLD, size)


def draw_nfc_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, color, width: int):
    for r in (26, 46, 66, 86):
        rr = int(r * scale)
        bbox = (cx - rr, cy - rr, cx + rr, cy + rr)
        draw.arc(bbox, start=-48, end=48, fill=color, width=width)


def make_card_front():
    w, h = 1600, 1008
    img = Image.new("RGB", (w, h), (16, 24, 38))
    draw = ImageDraw.Draw(img)

    # Dezenter diagonaler Premium-Verlauf (dunkles Schieferblau -> Mitternacht)
    for y in range(h):
        for x in range(0, w, 4):
            t = (x / w) * 0.65 + (y / h) * 0.35
            r = int(16 + 18 * (1.0 - t) + 12 * math.sin(t * math.pi))
            g = int(28 + 26 * (1.0 - t) + 16 * math.sin(t * math.pi))
            b = int(48 + 38 * (1.0 - t))
            draw.line([(x, y), (x + 3, y)], fill=(r, g, b))

    # Feine gebürstete Linienstruktur
    for y in range(0, h, 3):
        c = 8 if (y // 3) % 2 == 0 else 0
        if c:
            draw.line([(0, y), (w, y)], fill=(22, 34, 52), width=1)

    # Dezente geometrische Cyan-Akzentlinie
    draw.arc((-280, -320, 1480, 1380), start=12, end=85, fill=(38, 175, 196), width=3)
    draw.arc((-120, -180, 1680, 1520), start=18, end=78, fill=(28, 128, 148), width=2)

    # Wisonaut Pay Logo oben links
    draw.text((92, 74), "WISONAUT", fill=(235, 244, 250), font=fnt(52, True, 8))
    draw.text((405, 86), "PAY", fill=(45, 225, 194), font=fnt(38, True, 0))
    draw.text((w - 260, 82), "DEBIT", fill=(165, 185, 205), font=fnt(34, True, 0))

    # Kontaktlos-Symbol neben Chip-Position (Chip ist bei x~210..420, y~380..540)
    draw_nfc_icon(draw, 470, 460, 0.92, (205, 225, 238), width=10)

    # Kreditkartennummer
    draw.text((96, 650), "4210   ••••   ••••   8842", fill=(228, 236, 244), font=fnt(54, True, 0))

    # Footer
    draw.text((96, 845), "GÜLTIG BIS", fill=(132, 154, 176), font=fnt(20, False, 4))
    draw.text((96, 875), "12/29", fill=(225, 235, 245), font=fnt(34, True, 0))
    draw.text((w - 340, 855), "NFC · 13,56 MHz", fill=(45, 225, 194), font=fnt(26, True, 0))

    # Feiner heller Rand
    draw.rectangle((10, 10, w - 10, h - 10), outline=(58, 82, 110), width=4)

    out = OUT / "card_front.png"
    img.save(out)
    print("OK:", out)


def make_terminal_screen(approved: bool):
    w, h = 1024, 1280
    bg = (10, 18, 28) if not approved else (8, 28, 22)
    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    # Feine Statusleiste oben
    draw.rectangle((0, 0, w, 92), fill=(16, 26, 40) if not approved else (12, 42, 32))
    draw.text((54, 28), "TERMINAL · NFC", fill=(170, 192, 212), font=fnt(30, True, 0))
    draw.ellipse((w - 86, 36, w - 58, 64), fill=(45, 225, 194))

    # Betrag
    draw.text((w // 2, 230), "BETRAG", fill=(142, 166, 188), font=fnt(34, False, 4), anchor="mm")
    draw.text((w // 2, 340), "14,90 €", fill=(248, 252, 255), font=fnt(128, True, 8), anchor="mm")

    cx, cy = w // 2, 700
    if not approved:
        # Pulsierendes Cyan-Kreis-Target + NFC-Wellen
        draw.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), outline=(36, 140, 132), width=8)
        draw.ellipse((cx - 148, cy - 148, cx + 148, cy + 148), fill=(14, 34, 44), outline=(45, 225, 194), width=10)
        draw_nfc_icon(draw, cx - 58, cy, 1.55, (45, 225, 194), width=16)
        draw.text((w // 2, 1020), "KARTE HIER HALTEN", fill=(235, 244, 250), font=fnt(44, True, 8), anchor="mm")
        draw.text((w // 2, 1085), "13,56 MHz bereit", fill=(45, 225, 194), font=fnt(30, False, 4), anchor="mm")
    else:
        # Grüner Bestätigungskreis + Haken
        draw.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=(14, 58, 42), outline=(62, 232, 152), width=14)
        draw.line([(cx - 86, cy + 8), (cx - 22, cy + 74), (cx + 96, cy - 62)], fill=(255, 255, 255), width=26, joint="curve")
        draw.text((w // 2, 1020), "BEZAHLT", fill=(255, 255, 255), font=fnt(64, True, 8), anchor="mm")
        draw.text((w // 2, 1095), "Zahlung bestätigt", fill=(62, 232, 152), font=fnt(34, True, 0), anchor="mm")

    out = OUT / ("screen_done.png" if approved else "screen_idle.png")
    img.save(out)
    print("OK:", out)


if __name__ == "__main__":
    make_card_front()
    make_terminal_screen(False)
    make_terminal_screen(True)
