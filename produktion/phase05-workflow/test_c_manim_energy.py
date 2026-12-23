"""Phase 05 – Test C: Transparentes Manim-Energiefluss-Overlay über den echten CC0-Birnen (9,0 s).

Erklärt sofort ohne Ton:
  - Links (Glühbirne):  95 % Hitze ·  5 % Licht
  - Rechts (LED-Birne): 20 % Wärme · 80 % Licht
"""

from manim import *

GOLD = "#FFD23F"
ORANGE = "#FF6B2B"
CYAN = "#2DE1C2"
WHITE = "#F5F7FA"
MUTED = "#A0AEC0"


class BulbEnergyHybridOverlay(Scene):
    def construct(self):
        # 1. Editorial-Titelkarte (0,0–2,4 s)
        eyebrow = Text("SO FUNKTIONIERT ES WIRKLICH", font="Avenir Next", font_size=18, color=GOLD, weight=BOLD).shift(UP * 5.8 + LEFT * 0.45)
        title_l = Text("GLÜHBIRNE vs. LED", font="Avenir Next", font_size=38, color=WHITE, weight=BOLD).next_to(eyebrow, DOWN, buff=0.14, aligned_edge=LEFT)
        dot = Text(".", font="Avenir Next", font_size=38, color=GOLD, weight=BOLD).next_to(title_l, RIGHT, buff=0.02, aligned_edge=DOWN)
        hook = Text("Wohin fließt der ganze Strom?", font="Avenir Next", font_size=22, color=MUTED).next_to(title_l, DOWN, buff=0.12, aligned_edge=LEFT)
        title_grp = VGroup(eyebrow, title_l, dot, hook)

        # 2. Live-Energiefluss-Balken im unteren Ruhebereich (links Glühbirne, rechts LED)
        lx, rx = -1.95, 1.95
        lbl_l = Text("GLÜHBIRNE", font="Avenir Next", font_size=20, color=ORANGE, weight=BOLD).move_to([lx, -2.55, 0])
        lbl_r = Text("LED-LAMPE", font="Avenir Next", font_size=20, color=CYAN, weight=BOLD).move_to([rx, -2.55, 0])

        # Gestapelte Energiebalken (100 % Strom)
        bar_h_l = RoundedRectangle(width=1.8, height=0.38, corner_radius=0.08, fill_color=ORANGE, fill_opacity=0.95, stroke_width=0).move_to([lx, -3.15, 0])
        txt_h_l = Text("95 % Hitze", font="Avenir Next", font_size=20, color=WHITE, weight=BOLD).move_to(bar_h_l.get_center())
        bar_li_l = RoundedRectangle(width=1.8, height=0.28, corner_radius=0.06, fill_color=GOLD, fill_opacity=0.95, stroke_width=0).move_to([lx, -3.62, 0])
        txt_li_l = Text("5 % Licht", font="Avenir Next", font_size=18, color="#141A24", weight=BOLD).move_to(bar_li_l.get_center())

        bar_li_r = RoundedRectangle(width=1.8, height=0.38, corner_radius=0.08, fill_color=CYAN, fill_opacity=0.95, stroke_width=0).move_to([rx, -3.15, 0])
        txt_li_r = Text("80 % Licht", font="Avenir Next", font_size=20, color="#0B1320", weight=BOLD).move_to(bar_li_r.get_center())
        bar_h_r = RoundedRectangle(width=1.8, height=0.28, corner_radius=0.06, fill_color=ORANGE, fill_opacity=0.80, stroke_width=0).move_to([rx, -3.62, 0])
        txt_h_r = Text("20 % Wärme", font="Avenir Next", font_size=17, color=WHITE, weight=BOLD).move_to(bar_h_r.get_center())

        # 3. Fazit-Zeile
        summary = Text("Gleiches Licht – ein Bruchteil der Hitze.", font="Avenir Next", font_size=24, color=GOLD, weight=BOLD).shift(DOWN * 4.75)

        # Timing exakt auf 9,0 s abgestimmt
        self.play(FadeIn(title_grp, shift=DOWN * 0.2), run_time=0.5)
        self.wait(1.6)
        self.play(FadeOut(title_grp, shift=UP * 0.2), run_time=0.4)
        self.play(
            FadeIn(lbl_l), FadeIn(lbl_r),
            GrowFromEdge(bar_h_l, LEFT), FadeIn(txt_h_l),
            GrowFromEdge(bar_li_r, LEFT), FadeIn(txt_li_r),
            run_time=1.0,
        )
        self.play(
            GrowFromEdge(bar_li_l, LEFT), FadeIn(txt_li_l),
            GrowFromEdge(bar_h_r, LEFT), FadeIn(txt_h_r),
            run_time=0.9,
        )
        self.wait(1.2)
        self.play(FadeIn(summary, shift=UP * 0.2), run_time=0.6)
        self.wait(2.8)
