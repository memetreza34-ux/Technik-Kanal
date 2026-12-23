"""Transparentes Manim-Overlay für P5 (WLAN: Signalstärke vor und hinter der Wand)."""

import numpy as np
from manim import *


class WifiHybridOverlay(Scene):
    def construct(self):
        axes = Axes(
            x_range=[0, 10, 2],
            y_range=[-1.2, 1.2, 1.0],
            x_length=5.8,
            y_length=1.7,
            tips=False,
            axis_config={"color": "#141A24", "stroke_opacity": 0.6, "stroke_width": 3},
        ).shift(UP * 3.8)

        # Gedämpfte Sinuswelle (simuliert Wanddämpfung ab x = 5!)
        wave = axes.plot(
            lambda x: np.sin(2.4 * x) * (1.0 if x < 5.0 else 0.34),
            color="#0B7A75",
            stroke_width=6,
        )
        wall_line = DashedLine(
            axes.c2p(5.0, -1.15), axes.c2p(5.0, 1.15),
            color="#D94E1F", stroke_width=4, dash_length=0.12
        )
        title = Text("WLAN · Dämpfung durch Wand", font="Avenir Next", font_size=30, color="#141A24", weight=BOLD).next_to(
            axes, UP, buff=0.25
        )
        lbl_l = Text("stark", font="Avenir Next", font_size=24, color="#0B7A75", weight=BOLD).next_to(
            axes.c2p(2.4, -1.15), DOWN, buff=0.16
        )
        lbl_r = Text("geschwächt", font="Avenir Next", font_size=24, color="#D94E1F", weight=BOLD).next_to(
            axes.c2p(7.5, -1.15), DOWN, buff=0.16
        )

        self.play(Create(axes), Create(wall_line), FadeIn(title), run_time=0.4)
        self.play(Create(wave), FadeIn(lbl_l), FadeIn(lbl_r), run_time=3.6, rate_func=linear)
        self.play(FadeOut(axes), FadeOut(wall_line), FadeOut(wave), FadeOut(title), FadeOut(lbl_l), FadeOut(lbl_r), run_time=0.5)
