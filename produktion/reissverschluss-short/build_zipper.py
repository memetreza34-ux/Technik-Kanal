"""Setzt den fertigen @so.thats.how-inspirierten Reißverschluss-Short zusammen (Typo + SFX + MP4 + Vergleichstafel)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
BLENDER_LIB = REPO_ROOT / "blender-lib"
if str(BLENDER_LIB) not in sys.path:
    sys.path.insert(0, str(BLENDER_LIB))

import sound_library as sl  # noqa: E402

BASE = Path("/Volumes/T7/Technik-Ausgaben/reissverschluss-short")
FONT_AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
GOLD = (245, 196, 52)
WHITE = (248, 250, 252)


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def draw_editorial_overlays(img: Image.Image, t: float) -> Image.Image:
    w, h = img.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # 1. @so.thats.how-inspirierte Intro-Titelkarte (0.0–2.45 s, weich ausblendend!)
    if t <= 2.45:
        a = ease((2.45 - t) / 0.45) * ease(t / 0.18 + 0.35)
        ab = round(255 * a)
        # Dezenter oberer Dunkelverlauf für perfektes Kontrastverhältnis
        for y in range(int(0.30 * h)):
            ga = round(165 * a * (1.0 - ease(y / (0.30 * h))))
            d.line((0, y, w, y), fill=(6, 10, 18, ga))

        f_eye = ImageFont.truetype(FONT_AVENIR, 16, index=8)
        f_title = ImageFont.truetype(FONT_AVENIR, 46, index=8)
        f_sub = ImageFont.truetype(FONT_AVENIR, 20, index=4)

        x0, y0 = 42, 74
        d.text((x0, y0), "SO FUNKTIONIERT ES WIRKLICH", font=f_eye, fill=(*GOLD, ab))
        title_txt = "REISSVERSCHLUSS"
        d.text((x0 + 2, y0 + 28), title_txt, font=f_title, fill=(0, 0, 0, round(140 * a)))
        d.text((x0, y0 + 26), title_txt, font=f_title, fill=(*WHITE, ab))
        tw = d.textlength(title_txt, font=f_title)
        d.text((x0 + tw, y0 + 26), ".", font=f_title, fill=(*GOLD, ab))
        d.text((x0, y0 + 82), "Ein kleiner Keil verhakt jeden Zahn.", font=f_sub, fill=(215, 224, 236, ab))

    # 2. Dezente, rhythmische Ein-Zeilen-Untertitel im unteren Ruhebereich (y ≈ 78 %)
    caps = [
        (0.2, 2.2, "Zwei Reihen aus", "Messing."),
        (2.4, 4.5, "Der", "Y-Keil drückt sie zusammen."),
        (4.6, 6.9, "Jeder Zahn rastet", "sauber ein."),
    ]
    f_cap = ImageFont.truetype(FONT_AVENIR, 28, index=8)
    for t0, t1, left_txt, accent_txt in caps:
        if t0 <= t <= t1:
            a = ease((t - t0) / 0.12) * ease((t1 - t) / 0.18)
            ab = round(255 * a)
            w_l = d.textlength(left_txt + " ", font=f_cap)
            w_r = d.textlength(accent_txt, font=f_cap)
            x = (w - (w_l + w_r)) / 2.0
            y = int(0.79 * h)
            # Weicher Schatten
            d.text((x + 2, y + 2), left_txt, font=f_cap, fill=(0, 0, 0, round(180 * a)))
            d.text((x, y), left_txt, font=f_cap, fill=(*WHITE, ab))
            d.text((x + w_l + 2, y + 2), accent_txt, font=f_cap, fill=(0, 0, 0, round(180 * a)))
            d.text((x + w_l, y), accent_txt, font=f_cap, fill=(*GOLD, ab))

    out = img.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


def main():
    frames_in = BASE / "frames"
    frames_out = BASE / "composed_frames"
    frames_out.mkdir(parents=True, exist_ok=True)
    total = 210

    for f in range(1, total + 1):
        t = (f - 1) / 30.0
        im = Image.open(frames_in / f"frame_{f:04d}.jpg").convert("RGB")
        draw_editorial_overlays(im, t).save(frames_out / f"frame_{f:04d}.jpg", quality=93)

    # Präzise mechanische Reißverschluss-Klicks synchron zu den 13 Zahnpaaren!
    events = [{"sound": "room_tone_home", "t": 0.0, "dur_s": 7.0, "vol": 0.28}]
    for i in range(13):
        t_click = 1.25 + i * 0.34
        events.append({"sound": "mech_click", "t": round(t_click, 3), "vol": 0.58 if i % 2 == 0 else 0.46, "seed": 100 + i})
    events.append({"sound": "metal_tap", "t": 5.85, "vol": 0.65})
    wav = BASE / "zipper_sfx.wav"
    sl.mix_events(events, total_dur_s=7.0, out_wav=wav, manifest_path=BASE / "sfx_manifest.json")

    mp4 = BASE / "wisonaut_reissverschluss_7s.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-framerate", "30",
            "-i", str(frames_out / "frame_%04d.jpg"),
            "-i", str(wav),
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1",
            "-shortest", "-movflags", "+faststart",
            str(mp4),
        ],
        check=True,
    )
    print(f"MP4_DONE: {mp4}")

    # 3-Frame-Strip (Intro-Titelkarte, Y-Keil-Enthüllung, verriegeltes Finale)
    picks = [(22, "0,7 s · Editorial-Hook"), (108, "3,6 s · Y-Keil verhakt Zähne"), (190, "6,3 s · Verriegelt")]
    tw, th = 420, 747
    pad, head = 20, 62
    canvas = Image.new("RGB", (tw * 3 + pad * 4, th + head + pad * 2), (242, 245, 249))
    dr = ImageDraw.Draw(canvas)
    f_t = ImageFont.truetype(FONT_AVENIR, 20, index=8)
    for i, (fn, lbl) in enumerate(picks):
        x = pad + i * (tw + pad)
        dr.text((x, 20), lbl, font=f_t, fill=(20, 26, 36))
        im = Image.open(frames_out / f"frame_{fn:04d}.jpg").convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        canvas.paste(im, (x, head))
    strip = BASE / "reissverschluss_storyboard_strip.jpg"
    canvas.save(strip, quality=92)
    print(f"STRIP_DONE: {strip}")


if __name__ == "__main__":
    main()
