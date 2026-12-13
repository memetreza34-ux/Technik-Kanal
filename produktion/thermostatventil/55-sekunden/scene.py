"""3D-CAD-Szene für den ~46,5-s-Short: Heizkörper-Thermostatventil.

Realistische Wohnzimmer-Umgebung (Fensterbank, Flachheizkörper, Kupferrohr) +
CAD-Schnitt durch Thermostatkopf (Wachsdehnstoffelement, Skala 1..5, Stahlstift)
und Messing-Ventil (Spiralfeder via update_helix_spring, Ventilteller, Wasserstrom).

Aufruf:
  blender --background --python scene.py -- --test --out /Volumes/T7/Technik-Ausgaben/thermostatventil-46s/test_stills
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/thermostatventil-46s/frames_final
"""

import sys
from math import cos, pi, radians, sin

import bpy

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 1395  # 46.5 s (Voiceover 44.94 s)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/thermostatventil/55-sekunden/audio/captions.json"


def parse_cli():
    out_dir = "/Volumes/T7/Technik-Ausgaben/thermostatventil-46s/frames_final"
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        if idx + 1 < len(argv := sys.argv):
            out_dir = argv[idx + 1]
    return out_dir


def build_room_and_radiator(mats):
    root = bpy.data.objects.new("RoomWorld", None)
    bpy.context.collection.objects.link(root)

    # Warme Zimmerwand, Eichen-Parkett, Fußleiste & Fensterbank oben
    kit.add_box("RoomWall", (0.2, -0.58, 0.2), (9.0, 0.12, 6.0), mats["wall"], parent=root)
    kit.add_box("Floor", (0.2, 0.8, -1.65), (9.0, 4.0, 0.10), mats["oak"], parent=root)
    kit.add_box("Baseboard", (0.2, -0.50, -1.52), (9.0, 0.05, 0.18), mats["white_paint"], bevel=0.008, parent=root)
    kit.add_box("WindowSill", (0.8, -0.34, 0.92), (4.2, 0.56, 0.09), mats["oak"], bevel=0.015, parent=root)

    # Gerippter weißer Flachheizkörper rechts (x = +0.58 .. +2.65, z = -1.10 .. +0.62)
    rad = bpy.data.objects.new("Radiator", None)
    bpy.context.collection.objects.link(rad)
    rad.parent = root
    kit.add_box("RadBody", (1.62, -0.26, -0.24), (2.05, 0.18, 1.66), mats["rad_white"], bevel=0.025, parent=rad)
    kit.add_box("RadTopGrille", (1.62, -0.26, 0.60), (2.06, 0.19, 0.03), mats["rad_white"], bevel=0.008, parent=rad)
    for i in range(14):
        rx = 0.68 + i * 0.14
        kit.add_box(f"RadRib_{i}", (rx, -0.16, -0.24), (0.045, 0.025, 1.56), mats["rad_rib"], bevel=0.006, parent=rad)

    # Kupfer-Steigrohr von unten (-Z) ins Ventil + Anschlussrohr in den Heizkörper
    kit.add_curve_tube("SupplyPipe", [(0.02, -0.20, -1.65), (0.02, -0.20, -0.55), (0.02, -0.18, -0.20)], 0.055, mats["copper"], parent=root)
    kit.add_curve_tube("ReturnPipe", [(0.34, -0.20, 0.0), (0.50, -0.22, 0.0), (0.62, -0.25, 0.0)], 0.052, mats["copper"], parent=root)

    return root


def build_thermostat_and_valve(mats):
    objs = {}
    root = bpy.data.objects.new("ThermostatAssembly", None)
    root.location = (0.0, -0.18, 0.0)  # Ventilmitte bei x=0, y=-0.18, z=0
    bpy.context.collection.objects.link(root)

    # --- 1. MESSING-VENTILUNTERTEIL (hintere Schnitt-Hälfte + offener Wasserkanal!) ---
    kit.add_box("ValveBackBody", (0.0, -0.09, -0.02), (0.68, 0.06, 0.42), mats["brass"], bevel=0.015, parent=root)
    kit.add_box("ValveWallTop", (0.0, -0.02, 0.17), (0.66, 0.14, 0.04), mats["brass"], bevel=0.008, parent=root)
    kit.add_box("ValveWallBotL", (-0.21, -0.02, -0.19), (0.24, 0.14, 0.04), mats["brass"], bevel=0.008, parent=root)
    kit.add_box("ValveWallBotR", (0.21, -0.02, -0.19), (0.24, 0.14, 0.04), mats["brass"], bevel=0.008, parent=root)
    # Dunkler Hohlraum im Ventil für hohen Kontrast
    kit.add_box("ValveCavity", (0.0, -0.055, -0.01), (0.60, 0.03, 0.32), mats["chamber_dark"], parent=root)
    # Ventilsitz-Ring (dort dichtet der Ventilteller ab!)
    kit.add_box("ValveSeatTop", (0.09, -0.01, 0.11), (0.045, 0.12, 0.10), mats["brass_dark"], bevel=0.004, parent=root)
    kit.add_box("ValveSeatBot", (0.09, -0.01, -0.13), (0.045, 0.12, 0.10), mats["brass_dark"], bevel=0.004, parent=root)

    # Chrom-Überwurfmutter (als hinterer Halbring, damit der Stift im Schnitt sichtbar bleibt)
    kit.add_box("UnionNutBack", (-0.34, -0.09, 0.0), (0.10, 0.10, 0.36), mats["chrome"], bevel=0.012, parent=root)

    # --- 2. BEWEGLICHER VENTILTELLER + RÜCKHOL-SPIRALFEDER (über update_helix_spring!) ---
    valve_disc = bpy.data.objects.new("ValveDisc", None)
    valve_disc.location = (0.02, 0.0, 0.0)
    bpy.context.collection.objects.link(valve_disc)
    valve_disc.parent = root
    kit.add_cyl("DiscBrass", (0.0, 0.0, 0.0), 0.085, 0.032, mats["brass"], rot=(0, pi / 2, 0), segs=24, parent=valve_disc)
    kit.add_cyl("DiscRubber", (0.020, 0.0, 0.0), 0.082, 0.014, mats["rubber"], rot=(0, pi / 2, 0), segs=24, parent=valve_disc)
    objs["valve_disc"] = valve_disc

    # Echte Chrom-Spiralfeder zwischen Ventilteller (x_local) und rechtem Federlager (x = +0.28)
    objs["valve_spring"] = kit.add_helix_spring("ValveSpring", (0.05, 0.0, 0.0), (0.28, 0.0, 0.0), 0.052, 0.010, 6.5, mats["chrome"], parent=root)
    kit.add_box("SpringSeatR", (0.29, -0.01, 0.0), (0.035, 0.12, 0.14), mats["brass_dark"], bevel=0.004, parent=root)

    # --- 3. WEISSER THERMOSTATKOPF (links von x = -0.38 .. -1.35) ---
    # Hintere Schnitt-Hälfte des weißen Gehäuses (bleibt stehen!)
    kit.add_box("HeadBackWall", (-0.86, -0.14, 0.0), (0.94, 0.04, 0.44), mats["head_white"], bevel=0.015, parent=root)
    kit.add_box("HeadWallTop", (-0.86, -0.04, 0.21), (0.94, 0.20, 0.04), mats["head_white"], bevel=0.01, parent=root)
    kit.add_box("HeadWallBot", (-0.86, -0.04, -0.21), (0.94, 0.20, 0.04), mats["head_white"], bevel=0.01, parent=root)
    kit.add_box("HeadInnerDark", (-0.86, -0.10, 0.0), (0.88, 0.03, 0.36), mats["chamber_dark"], parent=root)

    # Drehgriff / Skalenring (bewegt sich bei Stufe 3 -> 5 entlang X und dreht sich leicht!)
    dial_group = bpy.data.objects.new("DialGroup", None)
    dial_group.location = (0, 0, 0)
    bpy.context.collection.objects.link(dial_group)
    dial_group.parent = root
    kit.add_cyl("DialCapEnd", (-1.33, -0.02, 0.0), 0.22, 0.06, mats["head_white"], rot=(0, pi / 2, 0), segs=36, parent=dial_group)
    kit.add_cyl("DialScaleRing", (-1.18, -0.02, 0.0), 0.225, 0.18, mats["scale_grey"], rot=(0, pi / 2, 0), segs=36, parent=dial_group)
    # 3D-Zahlen auf dem Skalenring (1 .. 5)
    for idx, num in enumerate(("1", "2", "3", "4", "5")):
        ang = radians((idx - 2) * 32.0)
        ly = -0.02 + cos(ang) * 0.228
        lz = sin(ang) * 0.228
        kit.add_text_label(f"ScaleNum_{num}", num, (-1.18, ly, lz), (pi / 2 - ang, 0, pi), 0.062, mats["print_dark"], parent=dial_group)
    objs["dial_group"] = dial_group

    # Abnehmbare vordere Thermostat- & Ventil-Schale (gleitet in S2 sauber weg!)
    cover = bpy.data.objects.new("FrontCutCover", None)
    cover.location = (0, 0, 0)
    bpy.context.collection.objects.link(cover)
    cover.parent = root
    kit.add_cyl("HeadFrontShell", (-0.82, 0.0, 0.0), 0.225, 0.86, mats["head_cover"], rot=(0, pi / 2, 0), segs=36, parent=cover)
    for i in range(5):
        kit.add_box(f"VentSlot_{i}", (-0.80 + i * 0.09, 0.22, 0.0), (0.032, 0.02, 0.26), mats["slot_cover"], bevel=0.004, parent=cover)
    kit.add_box("ValveFrontCover", (0.0, 0.08, -0.01), (0.68, 0.05, 0.42), mats["brass_cover"], bevel=0.012, parent=cover)
    objs["cover"] = cover
    objs["vent_slots"] = [bpy.data.objects[f"VentSlot_{i}"] for i in range(5)]

    # --- 4. WACHSDEHNSTOFFELEMENT (halb-offener Kupferzylinder + glühendes Spezialwachs + Stahlstift!) ---
    kit.add_box("WaxCylBack", (-0.88, -0.07, 0.0), (0.38, 0.06, 0.24), mats["copper"], bevel=0.012, parent=root)
    kit.add_box("WaxCylTop", (-0.88, -0.01, 0.105), (0.38, 0.14, 0.035), mats["copper"], bevel=0.006, parent=root)
    kit.add_box("WaxCylBot", (-0.88, -0.01, -0.105), (0.38, 0.14, 0.035), mats["copper"], bevel=0.006, parent=root)
    # Sichtbares Wachs im aufgeschnittenen Zylinder
    objs["wax_core"] = kit.add_cyl("WaxCore", (-0.88, 0.01, 0.0), 0.078, 0.30, mats["wax_glow"], rot=(0, pi / 2, 0), segs=24, parent=root)

    # Polierter Stahlstift (reicht vom Wachs-Zylinder bis direkt an den Ventilteller!)
    objs["steel_pin"] = kit.add_cyl("SteelPin", (-0.36, 0.0, 0.0), 0.026, 0.72, mats["chrome"], rot=(0, pi / 2, 0), segs=20, parent=root)

    # --- 5. ANIMIERTE HEIZWASSER-STRÖMUNGSPARTIKEL (entlang eval_curve!) ---
    water_pts = [
        (0.02, 0.0, -0.45),
        (0.02, 0.0, -0.15),
        (0.06, 0.0, -0.02),
        (0.16, 0.0, 0.0),
        (0.45, 0.0, 0.0),
        (0.75, 0.0, -0.08),
    ]
    objs["water_pts"] = water_pts
    water_dots = []
    for i in range(14):
        d = kit.add_sphere(f"WaterFlow_{i}", (0, 0, 0), 0.026, mats["water_hot"], segs=12, rings=8, parent=root)
        water_dots.append((d, i))
    objs["water_dots"] = water_dots

    return objs


def main():
    out_dir = parse_cli()
    cues = kit.load_cues(CAPTIONS_PATH, {
        "cut": "schauen",
        "wax": "wachs",
        "warm": "wärmer",
        "expand": "dehnt",
        "pin": "stahlstift",
        "disc": "ventilteller",
        "less": "weniger",
        "cool": "kühlt",
        "spring": "spiralfeder",
        "stage5": "fünf",
        "dist": "abstand",
    }, fps=FPS)

    scene = kit.setup_scene(
        theme="warm_workshop",
        width=1080,
        height=1920,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=4,
        exposure=-0.02,
        bloom=True,
    )

    kit.add_light("RoomKey", "AREA", (1.6, 2.8, 3.0), 240, (1.0, 0.92, 0.80), size=2.4, rot=(0.95, 0.15, 2.5))
    kit.add_light("WindowFill", "AREA", (-2.4, 2.2, 2.0), 135, (0.76, 0.88, 1.0), size=2.6, rot=(1.05, 0.0, -2.2))
    kit.add_light("CutSpot", "POINT", (-0.4, 0.85, 0.25), 18, (1.0, 0.96, 0.90))

    cam, target = kit.setup_camera(scene, lens=44.0, dof=True, fstop=4.2)

    mats = {
        "wall": kit.make_mat("RoomWall", (0.24, 0.26, 0.29), 0.0, 0.78),
        "oak": kit.make_mat("OakFloor", (0.24, 0.14, 0.07), 0.0, 0.40, bump_scale=22.0, bump_strength=0.04),
        "white_paint": kit.make_mat("WhitePaint", (0.86, 0.86, 0.84), 0.05, 0.30),
        "rad_white": kit.make_mat("RadWhite", (0.88, 0.88, 0.87), 0.10, 0.26),
        "rad_rib": kit.make_mat("RadRib", (0.80, 0.81, 0.81), 0.10, 0.30),
        "head_white": kit.make_mat("HeadWhite", (0.90, 0.90, 0.88), 0.06, 0.22),
        "head_cover": kit.make_mat("HeadCover", (0.90, 0.90, 0.88), 0.06, 0.22, alpha=1.0),
        "scale_grey": kit.make_mat("ScaleGrey", (0.68, 0.70, 0.73), 0.08, 0.28),
        "print_dark": kit.make_mat("PrintDark", (0.12, 0.14, 0.18), 0.0, 0.35),
        "chamber_dark": kit.make_mat("ChamberDark", (0.04, 0.045, 0.06), 0.12, 0.48),
        "slot_cover": kit.make_mat("SlotCover", (0.04, 0.045, 0.06), 0.12, 0.48, alpha=1.0),
        "brass": kit.make_mat("Brass", (0.86, 0.64, 0.18), 0.92, 0.20),
        "brass_dark": kit.make_mat("BrassDark", (0.64, 0.46, 0.12), 0.90, 0.26),
        "brass_cover": kit.make_mat("BrassCover", (0.86, 0.64, 0.18), 0.92, 0.20, alpha=1.0),
        "copper": kit.make_mat("Copper", (0.84, 0.42, 0.16), 0.92, 0.20),
        "chrome": kit.make_mat("Chrome", (0.90, 0.92, 0.95), 0.96, 0.14),
        "rubber": kit.make_mat("Rubber", (0.05, 0.055, 0.06), 0.0, 0.65),
        "wax_glow": kit.make_mat("WaxGlow", (0.95, 0.48, 0.08), 0.05, 0.22, emission=0.8),
        "water_hot": kit.make_mat("WaterHot", (1.0, 0.38, 0.08), 0.0, 0.15, emission=3.8),
    }

    build_room_and_radiator(mats)
    objs = build_thermostat_and_valve(mats)

    f_cut = cues["cut"]["frame"]           # ~149
    f_wax = cues["wax"]["frame"]           # ~285
    f_warm = cues["warm"]["frame"]         # ~339
    f_exp = cues["expand"]["frame"]        # ~415
    f_pin = cues["pin"]["frame"]           # ~499
    f_disc = cues["disc"]["frame"]         # ~626
    f_cool = cues["cool"]["frame"]         # ~756
    f_spring = cues["spring"]["frame"]     # ~858
    f_stage5 = cues["stage5"]["frame"]     # ~946
    f_dist = cues["dist"]["frame"]         # ~1077

    # Durchgehende, fließende Kamerafahrt
    shots = [
        (0, 1, (-0.38, 4.15, 0.32), (-0.12, -0.18, -0.14)),         # S1: Heizkörper + Fensterbank + kompletter Thermostatkopf
        (30, 100, (-0.35, 2.65, 0.18), (-0.25, -0.18, -0.04)),      # S1->S2: Näher auf den Thermostatkopf
        (f_cut, 60, (-0.62, 1.55, 0.12), (-0.65, -0.18, 0.0)),      # S2: Schnitt öffnet -> Blick auf Wachs-Zylinder
        (f_pin - 15, 65, (-0.25, 1.48, 0.10), (-0.25, -0.18, 0.0)), # S3: Folgt dem Stahlstift zum Federventil
        (f_disc - 15, 65, (-0.02, 1.38, 0.08), (0.02, -0.18, -0.02)),# S4: Makro auf Ventilteller, Spiralfeder & Wasserstrom
        (f_cool, 75, (-0.22, 1.65, 0.12), (-0.28, -0.18, 0.0)),     # S5: Abkühlen -> Spiralfeder drückt Ventil wieder auf
        (f_stage5, 75, (-0.75, 1.90, 0.18), (-0.72, -0.18, 0.0)),   # S6: Blick auf Drehgriff (Stufe 3 -> 5) & Abstand
        (TOTAL_FRAMES - 135, 105, (-0.32, 3.95, 0.30), (-0.10, -0.18, -0.12)), # S7: Rückzug in Wohnzimmer-Totale
    ]

    def set_alpha(mat, alpha: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Alpha"].default_value = alpha

    def set_emission(mat, strength: float, col=None):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Strength"].default_value = strength
            if col is not None:
                bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
                bsdf.inputs["Base Color"].default_value = (*col, 1.0)

    def apply_frame(f: int):
        # Mikro-Impuls beim Schließen des Ventils und Drehen auf Stufe 5
        imp = kit.cam_impact(f, f_disc + 12, dur_f=5, strength=0.012) + kit.cam_impact(f, f_dist - 10, dur_f=5, strength=0.014)
        kit.cam_shots(cam, target, f, shots, drift=0.008, shake=imp)

        # 1. Vordere Schale öffnet ab f_cut und schließt ganz am Ende wieder
        cut_open = kit.ease_in_out_cubic(f_cut, f_cut + 28, f) * (1.0 - kit.ease_in_out_cubic(TOTAL_FRAMES - 110, TOTAL_FRAMES - 30, f))
        objs["cover"].location = (0.0, 0.85 * cut_open, 0.0)
        al = 1.0 - kit.smoothstep(0.12, 0.68, cut_open)
        set_alpha(mats["head_cover"], al)
        set_alpha(mats["brass_cover"], al)
        set_alpha(mats["slot_cover"], al)
        hide_cov = cut_open > 0.65
        objs["cover"].hide_render = hide_cov
        for vs in objs["vent_slots"]:
            vs.hide_render = hide_cov

        # 2. Wärme-Zyklus:
        #    - f_warm..f_disc: Raum wird warm -> Wachs glüht & dehnt sich aus (0 -> 1) -> Stift schiebt Ventilteller zu!
        #    - f_cool..f_stage5: Raum kühlt ab -> Wachs zieht sich zusammen (1 -> 0) -> Spiralfeder drückt Ventil auf!
        warm_up = kit.smoothstep(f_warm, f_disc + 20, f)
        cool_down = kit.smoothstep(f_cool + 10, f_spring + 35, f)
        wax_expand = warm_up * (1.0 - cool_down)

        # Wachs glüht & dehnt sich sichtbar entlang X aus
        set_emission(mats["wax_glow"], 0.6 + 2.8 * wax_expand, (1.0, 0.45 - 0.10 * wax_expand, 0.06))
        objs["wax_core"].scale = (1.0, 1.0, 1.0 + 0.28 * wax_expand)

        # Stahlstift & Ventilteller verschieben sich synchron nach rechts (+X bis +0.092 = komplett dicht auf Ventilsitz!)
        stroke = 0.092 * wax_expand
        objs["steel_pin"].location = (-0.36 + stroke, 0.0, 0.0)
        objs["valve_disc"].location = (0.00 + stroke, 0.0, 0.0)

        # Echte physikalische Spiralfeder-Stauchung via update_helix_spring (Drahtdicke bleibt 100 % rund!)
        kit.update_helix_spring(objs["valve_spring"], (0.03 + stroke, 0.0, 0.0), (0.28, 0.0, 0.0), 0.052, 6.5)

        # 3. Stufe 3 -> Stufe 5 Drehgriff-Animation (ab f_dist - 25):
        dial_shift = kit.ease_out_back(f_dist - 25, f_dist + 25, f) * (1.0 - kit.ease_in_out_cubic(TOTAL_FRAMES - 95, TOTAL_FRAMES - 35, f))
        objs["dial_group"].location = (-0.11 * dial_shift, 0.0, 0.0)
        objs["dial_group"].rotation_euler = (radians(-64.0 * dial_shift), 0.0, 0.0)

        # 4. Warmwasser-Strömung durchs Ventil (entlang eval_curve, verlangsamt/stoppt wenn Ventil zu!)
        flow_rate = max(0.08, 1.0 - 0.92 * wax_expand)
        water_vis = kit.smoothstep(f_cut, f_cut + 20, f) * (1.0 - kit.smoothstep(TOTAL_FRAMES - 105, TOTAL_FRAMES - 40, f))
        for dot, idx in objs["water_dots"]:
            u = ((f * 0.018 * flow_rate) + idx / len(objs["water_dots"])) % 1.0
            pos, _ = kit.eval_curve(objs["water_pts"], u)
            dot.location = pos
            s = water_vis * flow_rate * (sin(pi * u) ** 0.4)
            dot.scale = (s, s, s)

    test_frames = (30, f_wax + 15, f_pin + 15, f_disc + 25, f_spring + 25, f_dist + 25, TOTAL_FRAMES - 20)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
