"""3D-Szene für den 30-Sekunden-Short: Induktionsherd (Kühle Glasplatte vs. heißer Topfboden).

Render-Workflow: 1080×1920, samples=4 (schnell & volle 1080p-Schärfe).
Aufruf:
  blender --background --python scene.py -- --test --out /Volumes/T7/Technik-Ausgaben/induktionsherd-30s/test_stills
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/induktionsherd-30s/frames_final
"""

import json
import sys
from math import cos, pi, radians, sin

import bpy

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 900  # 30.0 s (Voiceover 29.19 s)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/induktionsherd/30-sekunden/audio/captions.json"


def parse_cli():
    out_dir = "/Volumes/T7/Technik-Ausgaben/induktionsherd-30s/frames_final"
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        if idx + 1 < len(sys.argv):
            out_dir = sys.argv[idx + 1]
    return out_dir


def load_timings():
    with open(CAPTIONS_PATH, "r", encoding="utf-8") as fh:
        words = json.load(fh)

    def find_word(substr, min_ms=0):
        low = substr.lower()
        for w in words:
            if w["startMs"] >= min_ms and low in w["text"].strip().lower():
                return w["startMs"] / 1000.0
        raise RuntimeError(f"Wort nicht gefunden: {substr}")

    return {
        "s2_cut": find_word("schauen"),          # 6.00 s
        "s3_coil": find_word("kupferspule"),     # 9.15 s
        "s4_ac": find_word("wechselstrom"),      # 12.68 s
        "s4_mag": find_word("magnetfeld"),       # 15.24 s
        "s5_glass": find_word("durchdringt"),    # 16.14 s
        "s6_pot": find_word("metallboden"),      # 19.40 s
        "s6_eddy": find_word("wirbelströme"),    # 22.53 s
        "s7_heat": find_word("erhitzt"),         # 25.99 s
        "s7_cool": find_word("kühl", 25000),     # 29.18 s
    }


def set_emission(mat, strength: float, color=None):
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Strength"].default_value = strength
        if color is not None:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)


def set_alpha(mat, alpha: float):
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Alpha"].default_value = alpha


def build_scene(mats):
    objs = {}
    root = bpy.data.objects.new("KitchenWorld", None)
    bpy.context.collection.objects.link(root)

    # Arbeitsplatte (vorne aufklappbar/ausblendbar für Schnitt unter das Kochfeld!)
    kit.add_box("CounterBack", (0.0, -0.80, -0.22), (8.0, 1.60, 0.44), mats["walnut"], bevel=0.02, parent=root)
    kit.add_box("CounterLeft", (-2.75, 0.45, -0.22), (2.50, 1.50, 0.44), mats["walnut"], bevel=0.02, parent=root)
    kit.add_box("CounterRight", (2.75, 0.45, -0.22), (2.50, 1.50, 0.44), mats["walnut"], bevel=0.02, parent=root)
    objs["counter_front"] = kit.add_box("CounterFront", (0.0, 0.88, -0.22), (3.00, 0.72, 0.44), mats["walnut_cut"], bevel=0.02, parent=root)

    # Fliesen-Rückwand + Gewürzglas für echte Küche
    kit.add_box("BacksplashBase", (0.0, -1.64, 1.8), (8.0, 0.08, 4.0), mats["grout"], parent=root)
    for row in range(9):
        z = 0.16 + row * 0.36
        off = 0.36 if row % 2 else 0.0
        for col in range(-5, 6):
            kit.add_box(f"Tile_{row}_{col}", (col * 0.74 + off, -1.59, z), (0.71, 0.03, 0.33), mats["tile"], bevel=0.008, parent=root)

    kit.add_cyl("SpiceJar", (-1.55, -0.85, 0.22), 0.16, 0.44, mats["ceramic_sage"], segs=24, parent=root)
    kit.add_cyl("SpiceLid", (-1.55, -0.85, 0.46), 0.17, 0.05, mats["walnut"], segs=24, parent=root)

    # --- Induktionskochfeld (z = 0.0 .. 0.06 Glasplatte; z = -0.34 .. 0.0 Technikgehäuse) ---
    # Rahmen nur hinten/links/rechts, damit im Schnitt von vorne die Kupferspule komplett frei liegt!
    kit.add_box("CooktopFrameBack", (0.0, -0.80, 0.025), (2.40, 0.05, 0.05), mats["chrome"], bevel=0.01, parent=root)
    kit.add_box("CooktopFrameL", (-1.18, 0.0, 0.025), (0.05, 1.65, 0.05), mats["chrome"], bevel=0.01, parent=root)
    kit.add_box("CooktopFrameR", (1.18, 0.0, 0.025), (0.05, 1.65, 0.05), mats["chrome"], bevel=0.01, parent=root)
    kit.add_box("GlassPlate", (0.0, 0.0, 0.042), (2.34, 1.58, 0.038), mats["ceran_glass"], bevel=0.008, parent=root)
    # Weiße Kochzone auf dem Glas + Touch-Anzeige vorne
    kit.add_torus("ZoneRing", (0.0, 0.0, 0.063), 0.68, 0.012, mats["zone_mark"], parent=root)
    kit.add_box("TouchPanel", (0.0, 0.62, 0.063), (0.65, 0.14, 0.008), mats["chamber_dark"], bevel=0.003, parent=root)
    objs["touch_led"] = kit.add_box("TouchLED", (0.0, 0.62, 0.068), (0.14, 0.07, 0.006), mats["red_led"], parent=root)

    # Unterbau-Gehäuse unter der Glasplatte (Seiten & Boden, vorne offen für Schnittblick!)
    kit.add_box("SubBoxBack", (0.0, -0.68, -0.22), (2.20, 0.06, 0.46), mats["chamber_dark"], parent=root)
    kit.add_box("SubBoxBot", (0.0, -0.05, -0.42), (2.20, 1.32, 0.05), mats["chamber_dark"], parent=root)

    # --- Flache Kupferspule (Induktor) direkt unter der Glasplatte bei z = -0.09! ---
    kit.add_cyl("FerriteBase", (0.0, 0.0, -0.15), 0.72, 0.05, mats["ferrite"], segs=40, parent=root)
    coil_rings = []
    for i in range(7):
        r = 0.16 + i * 0.078
        c_ring = kit.add_torus(f"CopperCoil_{i}", (0.0, 0.0, -0.085), r, 0.024, mats["copper_coil"], parent=root)
        coil_rings.append(c_ring)
    objs["coil_rings"] = coil_rings

    # --- Kochtopf auf der Glasplatte (z = 0.062 .. 0.92), vorderer Sektor leicht transparent/aufgeschnitten ---
    # Dicker Sandwich-Topfboden (z = 0.07 .. 0.17) – genau hier entstehen die Wirbelströme!
    objs["pot_base"] = kit.add_cyl("PotBase", (0.0, 0.0, 0.115), 0.68, 0.10, mats["pot_base_heat"], segs=48, parent=root)
    kit.add_cyl("PotWall", (0.0, 0.0, 0.54), 0.67, 0.76, mats["pot_steel"], segs=48, parent=root)
    kit.add_torus("PotRim", (0.0, 0.0, 0.92), 0.67, 0.022, mats["chrome"], parent=root)
    kit.add_torus("PotHandleL", (-0.75, 0.0, 0.76), 0.12, 0.024, mats["chrome"], rot=(0, pi / 2, 0), parent=root)
    kit.add_torus("PotHandleR", (0.75, 0.0, 0.76), 0.12, 0.024, mats["chrome"], rot=(0, pi / 2, 0), parent=root)

    # Wasser + 28 Kochblasen im Topf
    kit.add_cyl("Water", (0.0, 0.0, 0.46), 0.62, 0.56, mats["water"], segs=36, parent=root)
    bubbles = []
    for i in range(28):
        ang = i * 2.39996
        rad = 0.08 + (i % 6) * 0.08
        bx, by = cos(ang) * rad, sin(ang) * rad
        b = kit.add_sphere(f"Bubble_{i}", (bx, by, 0.22), 0.020 + (i % 3) * 0.008, mats["bubble"], segs=10, rings=8, parent=root)
        bubbles.append((b, bx, by, i))
    objs["bubbles"] = bubbles

    # --- Cyan-Magnetfeld-Ringe (vertikale Schleifen durch Spule -> Glas -> Topfboden!) ---
    mag_loops = []
    for i in range(6):
        ang = radians(i * 30.0 - 75.0)
        # Stehende Ringe in X-Z-Ebene, leicht gefächert
        r_obj = kit.add_torus(f"MagLoop_{i}", (0.0, 0.0, 0.02), 0.36 + (i % 2) * 0.10, 0.011, mats["mag_cyan"], rot=(pi / 2, 0, ang), parent=root)
        r_obj.scale = (0.0, 0.0, 0.0)
        mag_loops.append((r_obj, i))
    objs["mag_loops"] = mag_loops

    # --- Kreisende orange-goldene Wirbelströme klar sichtbar auf der Oberseite des Topfbodens (z = 0.172) ---
    eddy_rings = []
    for i in range(3):
        r_e = 0.20 + i * 0.17
        e_obj = kit.add_torus(f"EddyRing_{i}", (0.0, 0.0, 0.172), r_e, 0.022, mats["eddy_flow"], parent=root)
        e_obj.scale = (0.0, 0.0, 0.0)
        eddy_rings.append((e_obj, i))
    objs["eddy_rings"] = eddy_rings

    return objs


def main():
    out_dir = parse_cli()
    t_map = load_timings()

    scene = kit.setup_scene(
        theme="warm_workshop",
        width=1080,
        height=1920,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=4,
        exposure=-0.06,
        bloom=True,
    )

    kit.add_light("KitchenKey", "AREA", (1.8, 2.8, 3.0), 230, (1.0, 0.90, 0.76), size=2.4, rot=(0.95, 0.15, 2.55))
    kit.add_light("WindowFill", "AREA", (-2.4, 2.0, 2.0), 125, (0.72, 0.86, 1.0), size=2.6, rot=(1.05, 0.0, -2.3))
    kit.add_light("UnderRim", "POINT", (0.0, 0.95, -0.15), 22, (1.0, 0.85, 0.65))

    cam, target = kit.setup_camera(scene, lens=42.0, dof=True, fstop=3.6)

    mats = {
        "walnut": kit.make_mat("Walnut", (0.18, 0.10, 0.05), 0.0, 0.38, bump_scale=22.0, bump_strength=0.04),
        "walnut_cut": kit.make_mat("WalnutCut", (0.18, 0.10, 0.05), 0.0, 0.38, alpha=1.0),
        "tile": kit.make_mat("SlateTile", (0.16, 0.18, 0.21), 0.06, 0.26),
        "grout": kit.make_mat("Grout", (0.06, 0.07, 0.08), 0.0, 0.85),
        "ceramic_sage": kit.make_mat("Sage", (0.18, 0.36, 0.32), 0.04, 0.20),
        "chrome": kit.make_mat("Chrome", (0.86, 0.89, 0.92), 0.96, 0.15),
        "chamber_dark": kit.make_mat("ChamberDark", (0.03, 0.035, 0.045), 0.12, 0.45),
        "ferrite": kit.make_mat("Ferrite", (0.08, 0.09, 0.11), 0.3, 0.50),
        "ceran_glass": kit.make_mat("CeranGlass", (0.06, 0.14, 0.22), 0.05, 0.06, alpha=0.42),
        "zone_mark": kit.make_mat("ZoneMark", (0.82, 0.86, 0.92), 0.0, 0.25, emission=0.45),
        "red_led": kit.make_mat("RedLED", (1.0, 0.18, 0.08), 0.0, 0.2, emission=4.0),
        "copper_coil": kit.make_mat("CopperCoil", (0.88, 0.44, 0.14), 0.92, 0.18, emission=0.0),
        "pot_steel": kit.make_mat("PotSteel", (0.76, 0.80, 0.84), 0.92, 0.20, alpha=0.28),
        "pot_base_heat": kit.make_mat("PotBaseHeat", (0.58, 0.62, 0.68), 0.90, 0.22, emission=0.0),
        "water": kit.make_mat("Water", (0.16, 0.52, 0.84), 0.0, 0.06, alpha=0.34),
        "bubble": kit.make_mat("Bubble", (0.92, 0.97, 1.0), 0.0, 0.05, emission=0.45, alpha=0.75),
        "mag_cyan": kit.make_mat("MagCyan", (0.08, 0.84, 1.0), 0.0, 0.15, emission=4.6, alpha=0.80),
        "eddy_flow": kit.make_flow_mat("EddyFlow", (1.0, 0.36, 0.04), (1.0, 0.84, 0.18), scale=8.0, emission=5.2),
    }

    objs = build_scene(mats)

    f_cut = int(round(t_map["s2_cut"] * FPS))       # 180
    f_coil = int(round(t_map["s3_coil"] * FPS))     # 274
    f_ac = int(round(t_map["s4_ac"] * FPS))         # 380
    f_mag = int(round(t_map["s4_mag"] * FPS))       # 457
    f_pot = int(round(t_map["s6_pot"] * FPS))       # 582
    f_eddy = int(round(t_map["s6_eddy"] * FPS))     # 676
    f_heat = int(round(t_map["s7_heat"] * FPS))     # 780

    # Durchgehende, fließende Kamerafahrt
    shots = [
        (0, 1, (0.35, 3.65, 1.38), (0.0, 0.0, 0.36)),           # S1: Echte Küche, Topf kocht auf Induktionsfeld
        (45, 110, (0.20, 2.95, 1.08), (0.0, 0.0, 0.28)),        # S1->S2: Sanft tiefer zum Kochfeld
        (f_cut, 65, (0.18, 2.35, -0.04), (0.0, 0.0, -0.08)),    # S2->S3: Blick wandert direkt unter die Glasplatte zur Kupferspule!
        (f_ac, 65, (0.30, 2.25, 0.34), (0.0, 0.0, 0.05)),       # S4: Wechselstrom + Magnetfeld-Ringe durchs Glas
        (f_pot - 10, 65, (0.25, 1.95, 0.82), (0.0, 0.0, 0.16)), # S6: Schräg von oben auf Topfboden + Wirbelströme!
        (f_heat + 20, 95, (0.38, 3.45, 1.24), (0.0, 0.0, 0.30)),# S7: Rückzug in 3/4-Totale (Topf heiß vs. Glas kühl)
    ]

    def apply_frame(f: int):
        kit.cam_shots(cam, target, f, shots, drift=0.010)

        # Vordere Arbeitsplatte gleitet ab S2 sauber nach unten/vorne weg, damit Spule sichtbar wird
        cut_t = kit.ease_in_out_cubic(f_cut, f_cut + 28, f) * (1.0 - kit.ease_in_out_cubic(f_heat + 25, TOTAL_FRAMES - 15, f))
        objs["counter_front"].location = (0.0, 0.88 + 1.2 * cut_t, -0.22 - 0.5 * cut_t)
        set_alpha(mats["walnut_cut"], 1.0 - kit.smoothstep(0.1, 0.7, cut_t))
        objs["counter_front"].hide_render = cut_t > 0.75

        # Wechselstrom in der Kupferspule (pulsiert ab f_ac, orange)
        ac_on = kit.smoothstep(f_ac - 12, f_ac + 10, f)
        ac_pulse = 0.65 + 0.35 * sin(f * 0.65)
        set_emission(mats["copper_coil"], 2.4 * ac_on * ac_pulse, (1.0, 0.48, 0.12))

        # Cyan-Magnetfeld-Schleifen durchdringen die Glasplatte ab f_mag
        mag_vis = kit.smoothstep(f_ac + 25, f_mag + 10, f) * (1.0 - 0.35 * kit.smoothstep(f_heat + 20, TOTAL_FRAMES, f))
        for r_obj, idx in objs["mag_loops"]:
            s_m = mag_vis * (0.90 + 0.14 * sin(f * 0.35 + idx * 0.8))
            r_obj.scale = (s_m, s_m, s_m)

        # Kreisende Wirbelströme + glühender Topfboden ab f_pot / f_eddy
        eddy_vis = kit.smoothstep(f_pot + 10, f_eddy + 8, f)
        kit.update_flow(mats["eddy_flow"], f, speed=0.08, axis=0)
        for e_obj, idx in objs["eddy_rings"]:
            e_obj.scale = (eddy_vis, eddy_vis, eddy_vis)
            e_obj.rotation_euler = (0.0, 0.0, f * 0.08 * (1 if idx % 2 == 0 else -1))

        heat_t = kit.smoothstep(f_eddy, f_heat + 25, f)
        set_emission(mats["pot_base_heat"], 2.2 * heat_t, (1.0, 0.42, 0.08) if heat_t > 0.05 else (0.58, 0.62, 0.68))

        # Kochblasen im Topf
        for b, bx, by, idx in objs["bubbles"]:
            phase = ((f * (0.025 + (idx % 4) * 0.006)) + idx * 0.13) % 1.0
            b.location = (bx + 0.02 * sin(f * 0.2 + idx), by, 0.19 + phase * 0.54)
            sc = 0.45 + 0.80 * phase
            b.scale = (sc, sc, sc)

    test_frames = (30, f_coil + 15, f_mag + 15, f_eddy + 15, f_heat + 15, TOTAL_FRAMES - 20)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
