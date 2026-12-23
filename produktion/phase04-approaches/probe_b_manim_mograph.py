"""Phase 04 – Probe B: Reine 2D-Motion-Graphics (Manim CE v0.22.1, 6,0 s, 540×960, 30 fps).

Kompletter Stilbruch zu 3D: redaktionelle Bewegungsgrafik auf tiefem Anthrazit-Grund (#0E131B).
Erklärt exakt denselben Vorgang: „Warum wird auf Induktion nur der Stahltopf heiß?“
  - Oben: Titel + klarer A/B-Vergleich (STAHL magnetisch vs. GLAS nicht magnetisch)
  - Mitte: animierte Spulen, wandernde Magnetfeld-Linien, rotierende Wirbelstrom-Ringe NUR im Stahl
  - Unten: Live-Temperaturbalken (22 °C -> 100 °C vs. 22 °C) + pulsierende AC-Sinuswelle!

Aufruf:
  /Users/arman/.local/share/uv/tools/manim/bin/manim --format=mp4 --fps 30 -r 540,960 \
    produktion/phase04-approaches/probe_b_manim_mograph.py InductionMotionGraphic \
    --media_dir /Volumes/T7/Technik-Ausgaben/phase04-approaches/probe_b_manim
"""

import numpy as np
from manim import *

BG = "#0E131B"
CARD = "#161E2B"
CYAN = "#2DE1C2"
ORANGE = "#FF7A2F"
GOLD = "#FFD23F"
BLUE = "#4FA3FF"
WHITE = "#F3F6FA"
MUTED = "#8A97AB"


class InductionMotionGraphic(Scene):
    def construct(self):
        self.camera.background_color = BG

        # Titel-Header
        eyebrow = Text("INDUKTION · DIREKTVERGLEICH", font="Avenir Next", font_size=20, color=GOLD, weight=BOLD).shift(UP * 6.35)
        title = Text("Warum glüht nur Stahl?", font="Avenir Next", font_size=40, color=WHITE, weight=BOLD).next_to(eyebrow, DOWN, buff=0.18)

        # Zwei Vergleichs-Karten (oben/unten sauber im 9:16-Format!)
        left_x, right_x = -2.05, 2.05
        divider = DashedLine(UP * 4.4, DOWN * 2.5, color="#2A3547", stroke_width=3, dash_length=0.18)

        lbl_steel = Text("STAHL", font="Avenir Next", font_size=28, color=ORANGE, weight=BOLD).move_to([left_x, 4.15, 0])
        sub_steel = Text("magnetisch", font="Avenir Next", font_size=20, color=MUTED).next_to(lbl_steel, DOWN, buff=0.08)

        lbl_glass = Text("GLAS", font="Avenir Next", font_size=28, color=BLUE, weight=BOLD).move_to([right_x, 4.15, 0])
        sub_glass = Text("nicht magnetisch", font="Avenir Next", font_size=20, color=MUTED).next_to(lbl_glass, DOWN, buff=0.08)

        # Stilisierte Töpfe
        pot_steel = RoundedRectangle(width=2.6, height=1.7, corner_radius=0.12, color=WHITE, stroke_width=4, fill_color="#1D2634", fill_opacity=1.0).move_to([left_x, 1.85, 0])
        steel_base = RoundedRectangle(width=2.6, height=0.28, corner_radius=0.06, color=ORANGE, stroke_width=0, fill_color="#4A5568", fill_opacity=1.0).move_to([left_x, 1.12, 0])

        pot_glass = RoundedRectangle(width=2.6, height=1.7, corner_radius=0.12, color=BLUE, stroke_width=4, fill_color="#142334", fill_opacity=0.65).move_to([right_x, 1.85, 0])

        # Spulen darunter
        coil_l = VGroup(*[Line([left_x - 1.05, -0.05 - i * 0.14, 0], [left_x + 1.05, -0.05 - i * 0.14, 0], color="#D97432", stroke_width=7) for i in range(3)])
        coil_r = VGroup(*[Line([right_x - 1.05, -0.05 - i * 0.14, 0], [right_x + 1.05, -0.05 - i * 0.14, 0], color="#D97432", stroke_width=7) for i in range(3)])

        # Magnetfeld-Pfeile (laufen auf beiden Seiten nach oben)
        arrows_l = VGroup(*[Arrow([left_x + dx, -0.02, 0], [left_x + dx, 1.35, 0], buff=0, color=CYAN, stroke_width=4, max_tip_length_to_length_ratio=0.22) for dx in (-0.65, 0.0, 0.65)])
        arrows_r = VGroup(*[Arrow([right_x + dx, -0.02, 0], [right_x + dx, 2.55, 0], buff=0, color=CYAN, stroke_width=4, max_tip_length_to_length_ratio=0.15) for dx in (-0.65, 0.0, 0.65)])

        # Rotierende Wirbelstrom-Ringe NUR im Stahlboden!
        eddy_l = VGroup(*[Circle(radius=0.22, color=ORANGE, stroke_width=5).move_to([left_x + dx, 1.12, 0]) for dx in (-0.6, 0.6)])
        eddy_lbl = Text("Wirbelströme!", font="Avenir Next", font_size=22, color=ORANGE, weight=BOLD).move_to([left_x, 2.0, 0])
        pass_lbl = Text("läuft durch", font="Avenir Next", font_size=22, color=BLUE).move_to([right_x, 2.0, 0])

        # Temperatur-Balken & Zahlen
        t_val = ValueTracker(22.0)
        bar_bg_l = RoundedRectangle(width=0.55, height=2.2, corner_radius=0.08, color="#2A3547", fill_color=CARD, fill_opacity=1.0).move_to([left_x, -1.75, 0])
        bar_bg_r = RoundedRectangle(width=0.55, height=2.2, corner_radius=0.08, color="#2A3547", fill_color=CARD, fill_opacity=1.0).move_to([right_x, -1.75, 0])

        bar_fill_l = always_redraw(lambda: RoundedRectangle(
            width=0.45,
            height=max(0.25, 2.05 * ((t_val.get_value() - 10.0) / 95.0)),
            corner_radius=0.06,
            stroke_width=0,
            fill_color=ORANGE,
            fill_opacity=1.0,
        ).align_to(bar_bg_l, DOWN).shift(UP * 0.06))

        bar_fill_r = RoundedRectangle(width=0.45, height=0.28, corner_radius=0.06, stroke_width=0, fill_color=BLUE, fill_opacity=1.0).align_to(bar_bg_r, DOWN).shift(UP * 0.06)

        temp_txt_l = always_redraw(lambda: Text(f"{int(round(t_val.get_value()))} °C", font="Avenir Next", font_size=30, color=ORANGE, weight=BOLD).next_to(bar_bg_l, RIGHT, buff=0.2))
        temp_txt_r = Text("22 °C", font="Avenir Next", font_size=30, color=BLUE, weight=BOLD).next_to(bar_bg_r, RIGHT, buff=0.2)

        # AC-Sinuswelle unten als gemeinsamer Taktgeber
        axes = Axes(x_range=[0, 4 * PI, PI], y_range=[-1.1, 1.1, 1], x_length=6.4, y_length=1.1, tips=False, axis_config={"color": "#2A3547", "stroke_width": 2}).shift(DOWN * 4.25)
        wave = axes.plot(lambda x: np.sin(2 * x), color=CYAN, stroke_width=5)
        ac_lbl = Text("Gleiches Wechselfeld unter beiden Spulen", font="Avenir Next", font_size=22, color=CYAN).next_to(axes, DOWN, buff=0.22)

        # Fazit-Banner am Ende
        conclusion = Text("Hitze entsteht direkt im Topfboden", font="Avenir Next", font_size=26, color=GOLD, weight=BOLD).shift(DOWN * 6.0)

        # Choreography (exakt 6,0 s!)
        self.play(FadeIn(eyebrow, shift=DOWN * 0.2), FadeIn(title, shift=DOWN * 0.2), Create(divider), run_time=0.55)
        self.play(
            FadeIn(lbl_steel), FadeIn(sub_steel), FadeIn(lbl_glass), FadeIn(sub_glass),
            Create(pot_steel), FadeIn(steel_base), Create(pot_glass),
            Create(coil_l), Create(coil_r),
            FadeIn(bar_bg_l), FadeIn(bar_bg_r), FadeIn(bar_fill_l), FadeIn(bar_fill_r),
            FadeIn(temp_txt_l), FadeIn(temp_txt_r),
            run_time=0.85,
        )
        self.play(Create(axes), Create(wave), FadeIn(ac_lbl), GrowArrow(arrows_l[0]), GrowArrow(arrows_l[1]), GrowArrow(arrows_l[2]), GrowArrow(arrows_r[0]), GrowArrow(arrows_r[1]), GrowArrow(arrows_r[2]), run_time=0.9)
        self.play(
            FadeIn(eddy_l), FadeIn(eddy_lbl), FadeIn(pass_lbl),
            steel_base.animate.set_fill(ORANGE),
            t_val.animate.set_value(100.0),
            Rotate(eddy_l[0], angle=4 * PI),
            Rotate(eddy_l[1], angle=-4 * PI),
            run_time=2.5,
            rate_func=linear,
        )
        self.play(FadeIn(conclusion, shift=UP * 0.25), Indicate(eddy_lbl, color=GOLD), run_time=0.7)
        self.wait(0.5)
