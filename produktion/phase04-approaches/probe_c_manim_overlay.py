"""Phase 04 – Probe C: Transparentes Manim-Infografik-Overlay über der Blender-3D-Szene (6,0 s).

Verwandelt Probe A durch synchronisierte Beschriftungen, Live-Temperaturzähler und ein klares
Fazit-Banner in eine hybride Erklär-Animation (Blender 3D + Manim + compose.py).
"""

from manim import *

CYAN = "#2DE1C2"
ORANGE = "#FF7A2F"
GOLD = "#FFD23F"
BLUE = "#5BB0FF"
WHITE = "#F5F7FA"


class InductionHybridHUD(Scene):
    def construct(self):
        # Kompaktes oberes Header-Label
        hdr = Text("Induktion · Echtzeit-Vergleich", font="Avenir Next", font_size=26, color=GOLD, weight=BOLD).shift(UP * 5.65)
        sub_ac = Text("50 kHz Wechselfeld unter beiden Töpfen", font="Avenir Next", font_size=20, color=CYAN).next_to(hdr, DOWN, buff=0.14)

        # Links / Rechts über den 3D-Töpfen
        t_val = ValueTracker(22.0)
        lbl_s = Text("STAHL", font="Avenir Next", font_size=24, color=ORANGE, weight=BOLD).move_to([-1.85, 3.35, 0])
        lbl_g = Text("GLAS", font="Avenir Next", font_size=24, color=BLUE, weight=BOLD).move_to([1.85, 3.35, 0])

        temp_s = always_redraw(lambda: Text(
            f"{int(round(t_val.get_value()))} °C", font="Avenir Next", font_size=36, color=ORANGE, weight=BOLD
        ).next_to(lbl_s, DOWN, buff=0.12))
        temp_g = Text("22 °C", font="Avenir Next", font_size=36, color=BLUE, weight=BOLD).next_to(lbl_g, DOWN, buff=0.12)

        # Unten in der ruhigen dunklen Unterschrank-Zone!
        phase_txt = Text("Nur magnetischer Boden erzeugt Wirbelströme", font="Avenir Next", font_size=24, color=WHITE, weight=BOLD).shift(DOWN * 3.85)
        phase_line = Line(LEFT * 2.8, RIGHT * 2.8, color=GOLD, stroke_width=4).next_to(phase_txt, DOWN, buff=0.14)

        self.play(FadeIn(hdr, shift=DOWN * 0.15), FadeIn(sub_ac), run_time=0.55)
        self.wait(0.8)
        self.play(FadeIn(lbl_s), FadeIn(lbl_g), FadeIn(temp_s), FadeIn(temp_g), run_time=0.45)
        self.play(t_val.animate.set_value(100.0), run_time=2.5, rate_func=linear)
        self.play(FadeIn(phase_txt, shift=UP * 0.2), Create(phase_line), run_time=0.6)
        self.wait(1.1)
