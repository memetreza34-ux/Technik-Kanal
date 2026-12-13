"""Erzeugt eine hochdetaillierte 2K-Leiterplatten-Textur (PCB) für den Rauchmelder.
Koordinaten-Mapping: Bildmitte (1024, 1024) entspricht (x=0, y=0) auf der runden PCB-Scheibe (Radius R=0.250).
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path("/Volumes/T7/Technik-Ausgaben/rauchmelder-short/textures/pcb_albedo.png")
OUT.parent.mkdir(parents=True, exist_ok=True)

SIZE = 2048
CX = CY = SIZE // 2
R_WORLD = 0.250
SCALE = (SIZE * 0.48) / R_WORLD  # world units -> px


def w2p(x: float, y: float):
    # In Blender UV für top face eines Zylinders: u = 0.5 + x/(2R), v = 0.5 + y/(2R) -> PIL y ist invertiert!
    px = CX + x * SCALE
    py = CY - y * SCALE
    return (round(px), round(py))


def main():
    img = Image.new("RGB", (SIZE, SIZE), (12, 68, 38))
    draw = ImageDraw.Draw(img)

    # Dunkelgrüne Lötstopplack-Basis mit feinem Glasfaser-Muster
    for i in range(0, SIZE, 8):
        col = (14, 74, 41) if (i // 8) % 2 == 0 else (11, 64, 35)
        draw.line([(0, i), (SIZE, i)], fill=col, width=2)
        draw.line([(i, 0), (i, SIZE)], fill=col, width=2)

    # Äußerer Gold-Masse-Ring
    r_px = round(0.238 * SCALE)
    draw.ellipse((CX - r_px, CY - r_px, CX + r_px, CY + r_px), outline=(215, 174, 62), width=16)
    r_in = round(0.226 * SCALE)
    draw.ellipse((CX - r_in, CY - r_in, CX + r_in, CY + r_in), outline=(28, 105, 58), width=5)

    # Leiterbahnen (Kupfer unter Lötstopplack = helleres Smaragdgrün + Gold-Vias)
    trace_col = (34, 132, 74)
    gold = (224, 182, 68)
    silk = (232, 238, 232)

    traces = [
        # Fotodiode -> Mikrochip
        [(0.005, -0.095), (0.005, -0.135), (0.070, -0.135), (0.125, -0.105)],
        [(0.018, -0.095), (0.018, -0.125), (0.068, -0.125), (0.125, -0.095)],
        # Mikrochip -> Piezo-Summer
        [(0.155, -0.075), (0.185, -0.045), (0.185, 0.055), (0.140, 0.095)],
        [(0.145, -0.070), (0.172, -0.045), (0.172, 0.048), (0.132, 0.088)],
        # Mikrochip -> Alarm-LED vorne
        [(0.125, -0.120), (0.085, -0.165), (0.012, -0.188)],
        [(0.132, -0.128), (0.090, -0.174), (-0.012, -0.188)],
        # Batterie links-hinten -> IR-LED & Mikrochip
        [(-0.145, 0.095), (-0.175, 0.055), (-0.175, 0.025), (-0.125, 0.025)],
        [(-0.135, 0.110), (-0.188, 0.060), (-0.188, -0.085), (-0.120, -0.145), (0.095, -0.145), (0.125, -0.115)],
        # IR-LED -> Kondensatoren
        [(-0.115, 0.010), (-0.150, -0.025), (-0.150, -0.105)],
        [(-0.125, 0.002), (-0.162, -0.030), (-0.162, -0.105)],
        # Zusätzliche feine Bus-Leiterbahnen für realistische Dichte
        [(-0.080, -0.165), (-0.045, -0.165), (-0.020, -0.140)],
        [(0.050, 0.155), (0.095, 0.155), (0.125, 0.125)],
        [(-0.060, 0.165), (0.010, 0.165), (0.040, 0.135)],
    ]

    for pts in traces:
        p_pts = [w2p(x, y) for x, y in pts]
        draw.line(p_pts, fill=trace_col, width=10, joint="curve")
        for px, py in (p_pts[0], p_pts[-1]):
            draw.ellipse((px - 11, py - 11, px + 11, py + 11), fill=gold, outline=(120, 92, 24), width=2)
            draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(18, 22, 26))

    # Kleine Gold-Vias rund um die Messkammer
    for i in range(20):
        ang = i * (2 * math.pi / 20)
        vx, vy = 0.152 * math.cos(ang), 0.015 + 0.152 * math.sin(ang)
        px, py = w2p(vx, vy)
        draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=gold)
        draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(14, 18, 20))

    # Silkscreen-Umrisse & Beschriftungen
    r_ch = round(0.138 * SCALE)
    cx_ch, cy_ch = w2p(0.0, 0.015)
    draw.ellipse((cx_ch - r_ch, cy_ch - r_ch, cx_ch + r_ch, cy_ch + r_ch), outline=silk, width=4)

    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 26)
        font_sm = ImageFont.truetype("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
        font_sm = font

    labels = [
        (0.115, -0.150, "IC1 MCU", font),
        (0.105, 0.162, "BZ1 PIEZO", font),
        (-0.185, -0.155, "C1  C2", font),
        (-0.045, -0.212, "LED1 ALARM", font_sm),
        (-0.185, 0.145, "BAT 9V", font),
        (-0.055, 0.175, "EN 14604 OPT-V3", font_sm),
    ]
    for lx, ly, txt, fnt in labels:
        draw.text(w2p(lx, ly), txt, fill=silk, font=fnt)

    # SMD-Pads-Cluster neben dem IC
    for row in range(3):
        for col_i in range(4):
            sx = 0.055 + col_i * 0.014
            sy = -0.165 + row * 0.012
            px, py = w2p(sx, sy)
            draw.rectangle((px - 9, py - 5, px - 2, py + 5), fill=gold)
            draw.rectangle((px + 2, py - 5, px + 9, py + 5), fill=gold)

    img.save(OUT)
    print(f"PCB_TEXTURE_OK: {OUT} ({SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
