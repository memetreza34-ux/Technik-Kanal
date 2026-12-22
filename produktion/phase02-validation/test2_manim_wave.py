"""Test 2 (Phase 02): Transparentes Manim-Overlay für die Hybrid-Kombination (Blender + Manim + compose.py).

Aufruf:
  /Users/arman/.local/share/uv/tools/manim/bin/manim --format=png --transparent --fps 30 \
    -r 540,960 produktion/phase02-validation/test2_manim_wave.py FieldWaveOverlay \
    --media_dir /Volumes/T7/Technik-Ausgaben/phase02-validation/manim_tmp
"""

import numpy as np
from manim import *

W_CYAN = "#2DE1C2"
W_GOLD = "#FFD23F"
W_DARK = "#141A24"


class FieldWaveOverlay(Scene):
    def construct(self):
        # Transparentes Overlay – kein Hintergrundrechteck setzen!
        axes = Axes(
            x_range=[0, 2 * PI, PI / 2],
            y_range=[-1.15, 1.15, 1.0],
            x_length=5.6,
            y_length=1.8,
            tips=False,
            axis_config={"color": W_DARK, "stroke_opacity": 0.65, "stroke_width": 3},
        ).shift(UP * 3.85)

        wave = axes.plot(lambda x: np.sin(2.0 * x), color="#0B7A75", stroke_width=6)
        dot = Dot(axes.c2p(0, 0), color="#D94E1F", radius=0.11)
        label = Text("50 Hz · Magnetfeld", font="Avenir Next", font_size=34, color=W_DARK, weight=BOLD).next_to(
            axes, UP, buff=0.28
        )

        # Kraftpfeil über der Spule
        arrow = Arrow(
            start=LEFT * 1.9 + DOWN * 2.55,
            end=RIGHT * 0.2 + DOWN * 2.55,
            buff=0.0,
            color="#D94E1F",
            stroke_width=8,
            max_tip_length_to_length_ratio=0.25,
        )
        arrow_lbl = Text("Ankerkraft →", font="Avenir Next", font_size=28, color="#D94E1F", weight=BOLD).next_to(
            arrow, DOWN, buff=0.18
        )

        self.play(Create(axes), FadeIn(label), run_time=0.25)
        self.play(Create(wave), MoveAlongPath(dot, wave), GrowArrow(arrow), FadeIn(arrow_lbl), run_time=1.30, rate_func=linear)
        self.play(FadeOut(axes), FadeOut(wave), FadeOut(dot), FadeOut(label), FadeOut(arrow), FadeOut(arrow_lbl), run_time=0.25)
