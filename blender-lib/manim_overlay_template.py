"""Vorlage für transparente Manim-Physik-Overlays (9:16 oder 16:9) über Blender-Frames.

Rendert eine PNG-Sequenz mit Alpha-Kanal, die direkt in `compose.py` über `"overlays"`
auf die 3D-Szene gelegt wird (z. B. Magnetfeldlinien, 90°-Winkel, Wellen, Live-Zähler).

Aufruf (9:16 Short, 30 fps, transparent als RGBA-Sequenz):
  /Users/arman/.local/share/uv/tools/manim/bin/manim --transparent --format=mov --fps 30 \
    -r 864,1536 blender-lib/manim_overlay_template.py WisonautOverlayDemo \
    --media_dir /Volumes/T7/Technik-Ausgaben/tmp_manim
  ffmpeg -y -i .../WisonautOverlayDemo.mov -pix_fmt rgba /Volumes/T7/Technik-Ausgaben/tmp_manim/overlay_png/frame_%04d.png

Aufruf (16:9 YouTube, 30 fps, transparent als RGBA-Sequenz):
  /Users/arman/.local/share/uv/tools/manim/bin/manim --transparent --format=mov --fps 30 \
    -r 1920,1080 blender-lib/manim_overlay_template.py WisonautOverlayDemo \
    --media_dir /Volumes/T7/Technik-Ausgaben/tmp_manim
  ffmpeg -y -i .../WisonautOverlayDemo.mov -pix_fmt rgba /Volumes/T7/Technik-Ausgaben/tmp_manim/overlay_png/frame_%04d.png

Hinweis: `--format=png` rendert in Manim CE v0.22 nur das letzte Einzelbild; für echte
Alpha-Sequenzen immer `--transparent --format=mov` + `ffmpeg -pix_fmt rgba` verwenden.
"""

from manim import *

# Exakte Wisonaut-Kanalpalette
W_CYAN = "#2DE1C2"
W_GOLD = "#FFD23F"
W_ORANGE = "#FF8C42"
W_WHITE = "#F4F6FA"


class WisonautOverlayDemo(Scene):
    def construct(self):
        # Transparentes Overlay: kein Hintergrundrechteck setzen!
        axes = Axes(
            x_range=[0, 6.28, 1.57],
            y_range=[-1.2, 1.2, 1.0],
            x_length=5.2,
            y_length=2.2,
            tips=False,
            axis_config={"color": W_WHITE, "stroke_opacity": 0.45, "stroke_width": 2},
        ).shift(UP * 2.2)

        wave = axes.plot(lambda x: np.sin(x), color=W_CYAN, stroke_width=5)
        dot = Dot(axes.c2p(0, 0), color=W_GOLD, radius=0.09)
        label = Text("50 Hz Wechselstrom", font="Avenir Next", font_size=28, color=W_GOLD).next_to(axes, UP, buff=0.25)

        self.play(Create(axes), FadeIn(label), run_time=0.6)
        self.play(Create(wave), MoveAlongPath(dot, wave), run_time=2.0, rate_func=linear)
        self.wait(0.4)
        self.play(FadeOut(axes), FadeOut(wave), FadeOut(dot), FadeOut(label), run_time=0.4)
