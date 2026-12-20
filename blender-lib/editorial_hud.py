"""Wisonaut Swiss-Editorial 3D-Tracked HUD Library (Animagraffs × Real Engineering Style).

Verbindlicher Typografie-Standard für Wisonaut 16:9-YouTube-Videos & Dark-Pro-Shorts:
- Reines Helvetica Neue (Medium / Regular / Light) in Sentence Case (kein schreiendes ALL-CAPS!)
- Off-White (#F2F5F9) + Neutralgrau (#929EAE) – keine bunten Neon-Boxen, kein Cyan-Balken!
- Hauchfeine weiße Haarlinien (`1.5px`) + winziger 3px-Ankerpunkt auf 3D->2D projizierten Bauteilen
- Schneller 1x-Gaussian-Schatten (4x schneller als 2x-Blur, optisch identisch weich!)
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


FONT_HELV = "/System/Library/Fonts/HelveticaNeue.ttc"
# macOS indices: 0=Regular, 1=Bold, 7=Light, 10=Medium

COL_WHITE = (242, 245, 249)
COL_SOFT = (182, 192, 206)
COL_MUTED = (146, 158, 174)
COL_LINE = (232, 238, 246)
COL_WARM = (238, 176, 104)
COL_ALERT = (235, 96, 82)
COL_TEAL = (72, 208, 196)


def load_font(size: int, index: int = 10):
    try:
        return ImageFont.truetype(FONT_HELV, size=size, index=index)
    except Exception:
        return ImageFont.load_default()


def build_font_set(width: int = 1920, supersample: int = 2) -> dict:
    sc = (width / 1920.0) * supersample
    return {
        "h1": load_font(int(42 * sc), index=10),     # Medium
        "h2": load_font(int(23 * sc), index=7),      # Light
        "label": load_font(int(25 * sc), index=10),  # Medium
        "sub": load_font(int(18 * sc), index=0),     # Regular
        "stat": load_font(int(52 * sc), index=10),   # Große Kennzahl (Branch-Style)
        "temp": load_font(int(30 * sc), index=10),   # Medium
        "status": load_font(int(22 * sc), index=0),  # Regular
        "click": load_font(int(36 * sc), index=10),  # Medium
        "split": load_font(int(30 * sc), index=10),  # Medium
    }


def smoothstep(a: float, b: float, x: float) -> float:
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(a: float, b: float, x: float) -> float:
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return 1.0 - (1.0 - t) ** 3


class EditorialCanvas:
    """2x-supersampled Swiss-Editorial Zeichenebene mit schnellem 1x-Weichschatten."""

    def __init__(self, width: int = 1920, height: int = 1080, supersample: int = 2):
        self.width = width
        self.height = height
        self.S = supersample
        self.W = width * supersample
        self.H = height * supersample
        self.sc = self.W / 3840.0
        self.fg = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.sh = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.draw_fg = ImageDraw.Draw(self.fg, "RGBA")
        self.draw_sh = ImageDraw.Draw(self.sh, "RGBA")

    def text(self, pos, txt: str, font, fill=COL_WHITE, alpha: float = 1.0, anchor: str = "la"):
        a = int(max(0, min(255, round(255 * alpha))))
        if a <= 2 or not txt:
            return
        x, y = pos
        self.draw_sh.text((x, y + int(2 * self.sc)), txt, font=font, fill=(4, 7, 12, int(a * 0.72)), anchor=anchor)
        self.draw_fg.text((x, y), txt, font=font, fill=(*fill, a), anchor=anchor)

    def chapter_title(self, title: str, subtitle: str, alpha: float, fonts: dict):
        if alpha <= 0.02:
            return
        x0 = int(self.W * 0.052)
        y0 = int(self.H * 0.060)
        self.text((x0, y0), title, fonts["h1"], COL_WHITE, alpha=alpha, anchor="la")
        if subtitle:
            self.text((x0, y0 + int(84 * self.sc)), subtitle, fonts["h2"], COL_MUTED, alpha=alpha * 0.92, anchor="la")

    def callout(
        self,
        ax: float,
        ay: float,
        lx: float,
        ly: float,
        label: str,
        sublabel: str = "",
        alpha: float = 1.0,
        align_right: bool = False,
        fonts: dict = None,
        dot_color=COL_WHITE,
    ):
        """Zeichnet eine hauchfeine weiße Animagraffs-Haarlinie vom 3D-Punkt (ax, ay) zum Label (lx, ly)."""
        if alpha <= 0.02:
            return
        a = int(max(0, min(255, round(255 * alpha))))
        a_line = int(a * 0.78)
        lw_sh = max(3, int(5 * self.sc))
        lw = max(2, int(2.6 * self.sc))

        if abs(ly - ay) > 18 * self.sc:
            bend_x = ax + (lx - ax) * 0.38
            pts_full = [(ax, ay), (bend_x, ly), (lx, ly)]
        else:
            pts_full = [(ax, ay), (lx, ay)]
            ly = ay

        prog = ease_out_cubic(0.0, 0.75, alpha)
        if len(pts_full) == 3:
            p0, pe, p2 = pts_full
            u1 = min(1.0, prog * 2.0)
            p_mid = (p0[0] + (pe[0] - p0[0]) * u1, p0[1] + (pe[1] - p0[1]) * u1)
            self.draw_sh.line([p0, p_mid], fill=(4, 7, 12, int(a_line * 0.55)), width=lw_sh)
            self.draw_fg.line([p0, p_mid], fill=(*COL_LINE, a_line), width=lw)
            if prog > 0.5:
                u2 = (prog - 0.5) * 2.0
                p_end = (pe[0] + (p2[0] - pe[0]) * u2, pe[1] + (p2[1] - pe[1]) * u2)
                self.draw_sh.line([pe, p_end], fill=(4, 7, 12, int(a_line * 0.55)), width=lw_sh)
                self.draw_fg.line([pe, p_end], fill=(*COL_LINE, a_line), width=lw)
        else:
            p0, p2 = pts_full
            p_end = (p0[0] + (p2[0] - p0[0]) * prog, p0[1] + (p2[1] - p0[1]) * prog)
            self.draw_sh.line([p0, p_end], fill=(4, 7, 12, int(a_line * 0.55)), width=lw_sh)
            self.draw_fg.line([p0, p_end], fill=(*COL_LINE, a_line), width=lw)

        r = max(4, int(5.5 * self.sc))
        self.draw_sh.ellipse((ax - r - 2, ay - r - 2, ax + r + 2, ay + r + 2), fill=(4, 7, 12, int(a * 0.6)))
        self.draw_fg.ellipse((ax - r, ay - r, ax + r, ay + r), fill=(*dot_color, a))

        text_a = smoothstep(0.28, 1.0, alpha)
        if text_a > 0.02:
            pad = int((-22 if align_right else 22) * self.sc)
            anc = "rm" if align_right else "lm"
            tx = lx + pad
            if sublabel:
                self.text((tx, ly - int(16 * self.sc)), label, fonts["label"], COL_WHITE, alpha=text_a, anchor=anc)
                self.text((tx, ly + int(28 * self.sc)), sublabel, fonts["sub"], COL_MUTED, alpha=text_a * 0.92, anchor=anc)
            else:
                self.text((tx, ly), label, fonts["label"], COL_WHITE, alpha=text_a, anchor=anc)

    def status_dot(self, text: str, dot_color, text_color, alpha: float, fonts: dict, rx_frac: float = 0.945, ry_frac: float = 0.075):
        if alpha <= 0.02:
            return
        rx, ry = int(self.W * rx_frac), int(self.H * ry_frac)
        self.text((rx, ry), text, fonts["status"], text_color, alpha=alpha, anchor="rm")
        bbox = self.draw_fg.textbbox((0, 0), text, font=fonts["status"])
        tw = bbox[2] - bbox[0]
        dot_x = rx - tw - int(26 * self.sc)
        dr = int(7 * self.sc)
        self.draw_fg.ellipse((dot_x - dr, ry - dr, dot_x + dr, ry + dr), fill=(*dot_color, int(255 * alpha)))

    def pulse_ring(self, cx: float, cy: float, dt: float, label: str, fonts: dict, color=COL_WHITE):
        if dt < 0.0 or dt > 1.35:
            return
        fade = 1.0 - smoothstep(0.60, 1.35, dt)
        for k in range(2):
            u = max(0.0, min(1.0, (dt - k * 0.08) / 0.55))
            if u <= 0.01:
                continue
            r = (22 + u * 110) * self.sc
            a = int(255 * (1.0 - u) * fade * 0.72)
            if a > 3:
                self.draw_fg.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*color, a), width=max(2, int(3 * self.sc)))
        pop = ease_out_cubic(0.0, 0.12, dt) * fade
        if pop > 0.02 and label:
            self.text((cx, cy - int(84 * self.sc)), label, fonts["click"], color, alpha=pop, anchor="mm")

    def split_headers(self, left_title: str, left_sub: str, right_title: str, right_sub: str, alpha: float, fonts: dict, right_sub_col=COL_WARM):
        if alpha <= 0.02:
            return
        a_div = int(255 * alpha * 0.22)
        self.draw_fg.line([(self.W // 2, int(self.H * 0.10)), (self.W // 2, int(self.H * 0.90))], fill=(*COL_LINE, a_div), width=max(2, int(2 * self.sc)))
        self.text((self.W * 0.25, self.H * 0.075), left_title, fonts["split"], COL_WHITE, alpha=alpha, anchor="mm")
        self.text((self.W * 0.25, self.H * 0.118), left_sub, fonts["sub"], COL_MUTED, alpha=alpha * 0.92, anchor="mm")
        self.text((self.W * 0.75, self.H * 0.075), right_title, fonts["split"], COL_WHITE, alpha=alpha, anchor="mm")
        self.text((self.W * 0.75, self.H * 0.118), right_sub, fonts["sub"], right_sub_col, alpha=alpha * 0.95, anchor="mm")

    def vertical_gauge(self, frac: float, label_top: str, alpha: float, fonts: dict, x_frac: float = 0.064, fill_color=COL_WHITE):
        if alpha <= 0.02:
            return
        a = int(255 * alpha)
        cx = int(self.W * x_frac)
        y_top = int(self.H * 0.30)
        y_bot = int(self.H * 0.72)
        f = max(0.0, min(1.0, frac))
        self.draw_fg.line([(cx, y_top), (cx, y_bot)], fill=(255, 255, 255, int(a * 0.20)), width=max(2, int(3 * self.sc)))
        y_cur = y_bot - int((y_bot - y_top) * f)
        self.draw_fg.line([(cx, y_cur), (cx, y_bot)], fill=(*fill_color, int(a * 0.88)), width=max(3, int(4.5 * self.sc)))
        self.draw_fg.line([(cx - int(10 * self.sc), y_top), (cx + int(10 * self.sc), y_top)], fill=(255, 255, 255, int(a * 0.55)), width=max(2, int(2.5 * self.sc)))
        r = int(6 * self.sc)
        self.draw_fg.ellipse((cx - r, y_cur - r, cx + r, y_cur + r), fill=(*fill_color, a))
        self.text((cx, y_top - int(52 * self.sc)), label_top, fonts["temp"], fill_color, alpha=alpha, anchor="mm")

    def finalize(self) -> Image.Image:
        """Downsampled 1x-Composite mit schnellem 1x-Weichschatten (4x schneller!)."""
        fg_1x = self.fg.resize((self.width, self.height), Image.Resampling.LANCZOS)
        sh_1x = self.sh.resize((self.width, self.height), Image.Resampling.BILINEAR)
        sh_soft = sh_1x.filter(ImageFilter.GaussianBlur(radius=max(1.5, 3.5 * (self.width / 1920.0))))
        return Image.alpha_composite(sh_soft, fg_1x)
