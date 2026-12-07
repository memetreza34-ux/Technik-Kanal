"""3D-CAD-Szene für den ~45,5-s-Short: Elektrischer Toaster.

Echte Küche (kit.add_kitchen_stage) + abgerundeter Edelstahl-Toaster im CAD-Schnitt:
Toastscheiben (bräunen sichtbar), Heizdrähte, gespannte Spiralfeder (update_helix_spring),
Schaltkontakt, Elektromagnet + Ankerplatte, Timer-Platine & Auslöse-Katapult.

Aufruf:
  blender --background --python scene.py -- --test --out /Volumes/T7/Technik-Ausgaben/toaster-45s/test_stills
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/toaster-45s/frames_final
"""

import sys
from math import cos, pi, radians, sin

import bpy

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 1365  # 45.5 s (Voiceover 43.87 s)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/toaster/55-sekunden/audio/captions.json"


def parse_cli():
    out_dir = "/Volumes/T7/Technik-Ausgaben/toaster-45s/frames_final"
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        if idx + 1 < len(sys.argv):
            out_dir = sys.argv[idx + 1]
    return out_dir


def build_toaster(mats):
    objs = {}
    root = bpy.data.objects.new("Toaster", None)
    root.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(root)

    # Schwarzer isolierter Sockel (z = 0.0 .. 0.10) + Netzkabel hinten links
    kit.add_box("ToasterFoot", (0.0, 0.0, 0.05), (1.76, 1.06, 0.10), mats["black_plastic"], bevel=0.025, parent=root)
    kit.add_curve_tube("PowerCord", [(-0.75, -0.45, 0.04), (-1.20, -0.65, 0.03), (-1.85, -0.75, 0.03)], 0.028, mats["black_plastic"], parent=root)

    # Abgerundetes Edelstahl-Gehäuse (hintere Hälfte + linke/rechte Seitenwand, oben Schlitze)
    kit.add_box("ShellBack", (0.0, -0.46, 0.60), (1.72, 0.06, 1.02), mats["steel_body"], bevel=0.025, parent=root)
    kit.add_box("ShellLeft", (-0.83, 0.0, 0.60), (0.06, 0.96, 1.02), mats["steel_body"], bevel=0.025, parent=root)
    kit.add_box("ShellRight", (0.83, 0.0, 0.60), (0.06, 0.96, 1.02), mats["steel_body"], bevel=0.025, parent=root)
    kit.add_box("ShellTopBack", (0.0, -0.34, 1.10), (1.70, 0.28, 0.04), mats["chrome"], bevel=0.012, parent=root)
    kit.add_box("ShellTopMid", (0.0, 0.0, 1.10), (1.40, 0.12, 0.04), mats["chrome"], bevel=0.01, parent=root)
    kit.add_box("ShellFloor", (0.0, 0.0, 0.11), (1.64, 0.90, 0.03), mats["chamber_dark"], parent=root)

    # Abnehmbare vordere Edelstahl-Schale (gleitet in S2 weg!)
    cover = bpy.data.objects.new("ToasterFrontCover", None)
    cover.location = (0, 0, 0)
    bpy.context.collection.objects.link(cover)
    cover.parent = root
    kit.add_box("ShellFront", (0.0, 0.46, 0.60), (1.72, 0.06, 1.02), mats["steel_cover"], bevel=0.025, parent=cover)
    kit.add_box("ShellTopFront", (0.0, 0.34, 1.10), (1.70, 0.28, 0.04), mats["chrome_cover"], bevel=0.012, parent=cover)
    objs["cover"] = cover

    # --- 1. BRÄUNUNGSREGLER + TIMER-PLATINE (+X Seite, rechts am Gehäuse) ---
    kit.add_box("TimerPCB", (0.64, 0.22, 0.38), (0.04, 0.30, 0.26), mats["pcb_green"], bevel=0.005, parent=root)
    kit.add_box("TimerChip", (0.61, 0.22, 0.40), (0.02, 0.10, 0.10), mats["black_plastic"], parent=root)
    objs["timer_led"] = kit.add_sphere("TimerLED", (0.62, 0.32, 0.46), 0.022, mats["led_orange"], parent=root)
    # Drehregler außen auf der rechten Stirnseite (x = +0.88)
    kit.add_cyl("DialKnob", (0.89, 0.22, 0.36), 0.11, 0.08, mats["black_plastic"], rot=(0, pi / 2, 0), segs=28, parent=root)
    kit.add_cyl("DialRing", (0.87, 0.22, 0.36), 0.12, 0.02, mats["chrome"], rot=(0, pi / 2, 0), segs=28, parent=root)

    # --- 2. TOASTSCHLITTEN, HEBEL & KRÄFTIGE SPIRALFEDER (+X = +0.58) ---
    # Feste Führungsstange (x = +0.58, z = 0.14 .. 1.04)
    kit.add_cyl("GuideRod", (0.58, -0.04, 0.59), 0.020, 0.90, mats["chrome"], segs=16, parent=root)

    # Beweglicher Schlitten (Toast-Träger + Bedienhebel + Stahl-Ankerplatte unten!)
    carriage = bpy.data.objects.new("Carriage", None)
    carriage.location = (0.0, 0.0, 0.42)  # oben = 0.42, unten = 0.0
    bpy.context.collection.objects.link(carriage)
    carriage.parent = root

    # Zwei Toast-Körbe / Bodenbügel
    kit.add_box("ToastTrayBack", (-0.12, -0.18, 0.36), (1.02, 0.14, 0.03), mats["chrome"], parent=carriage)
    kit.add_box("ToastTrayFront", (-0.12, 0.18, 0.36), (1.02, 0.14, 0.03), mats["chrome"], parent=carriage)
    kit.add_box("CarriageBridge", (0.48, -0.02, 0.36), (0.28, 0.44, 0.04), mats["steel_body"], bevel=0.008, parent=carriage)
    # Äußerer schwarzer Bedienhebel rechts (+X)
    kit.add_box("LeverStem", (0.80, -0.04, 0.48), (0.24, 0.06, 0.045), mats["chrome"], parent=carriage)
    kit.add_box("LeverKnob", (0.96, -0.04, 0.48), (0.14, 0.18, 0.075), mats["black_plastic"], bevel=0.018, parent=carriage)
    # Stahl-Ankerplatte ganz unten am Schlitten (dockt bei z_carriage=0 an den Elektromagneten an!)
    kit.add_box("ArmaturePlate", (0.48, -0.04, 0.24), (0.18, 0.14, 0.025), mats["steel_bright"], bevel=0.004, parent=carriage)

    # Zwei realistische Toastscheiben (mit goldener Kruste & weicher Toastform!)
    toast_prof = [(-0.42, 0.0), (-0.42, 0.62), (-0.36, 0.72), (-0.18, 0.76), (0.18, 0.76), (0.36, 0.72), (0.42, 0.62), (0.42, 0.0)]
    for lbl, y_t in (("Back", -0.18), ("Front", 0.18)):
        t_obj = kit.add_extruded_profile(f"Toast_{lbl}", toast_prof, 0.11, 0.0, mats["toast"], bevel=0.012, parent=carriage)
        # Rotieren so dass Toastscheibe in X-Z steht, Dicke entlang Y!
        t_obj.rotation_euler = (pi / 2.0, 0.0, 0.0)
        t_obj.location = (-0.14, y_t, 0.38)
    objs["carriage"] = carriage

    # Kräftige Rückhol-Spiralfeder (zwischen Schlitten z_top und oberem Halter z=1.04 – dehnt sich beim Runterdrücken!)
    objs["return_spring"] = kit.add_helix_spring("ReturnSpring", (0.58, -0.04, 0.78), (0.58, -0.04, 1.04), 0.055, 0.011, 8.0, mats["chrome"], parent=root)

    # --- 3. ELEKTROMAGNET & SCHALTKONTAKT AM BODEN ---
    # Elektromagnet genau unter der Ankerplatte (x = +0.48, y = -0.04, z = 0.16)
    kit.add_cyl("MagCore", (0.48, -0.04, 0.17), 0.045, 0.11, mats["steel_bright"], segs=20, parent=root)
    for i in range(5):
        kit.add_torus(f"MagCoil_{i}", (0.48, -0.04, 0.13 + i * 0.018), 0.068, 0.010, mats["copper"], parent=root)
    # Cyan-Magnetfeld-Ringe über dem Elektromagneten
    mag_rings = []
    for i in range(3):
        mr = kit.add_torus(f"MagField_{i}", (0.48, -0.04, 0.21 + i * 0.028), 0.095 + i * 0.02, 0.006, mats["mag_cyan"], parent=root)
        mr.scale = (0.0, 0.0, 0.0)
        mag_rings.append(mr)
    objs["mag_rings"] = mag_rings

    # Schaltkontakt unten (x = +0.30, z = 0.16)
    kit.add_box("FixedContact", (0.28, -0.04, 0.13), (0.08, 0.08, 0.03), mats["copper"], bevel=0.004, parent=root)
    contact_arm = kit.add_box("MovingContact", (0.34, -0.04, 0.18), (0.14, 0.06, 0.02), mats["copper"], bevel=0.004, parent=root)
    objs["contact_arm"] = contact_arm

    # Strom-Leitung zum Elektromagneten & Heizdrähten (leuchtet cyan wenn Kontakt zu!)
    objs["power_bus"] = kit.add_box("PowerBus", (0.12, -0.04, 0.14), (0.34, 0.025, 0.025), mats["current_flow"], bevel=0.004, parent=root)

    # --- 4. GLÜHENDE HEIZDRÄHTE (vor & hinter den Toastscheiben!) ---
    heaters = []
    for hx_idx, hy in enumerate((-0.34, -0.02, 0.34)):
        # Glimmer-Trägerplatte + Zickzack-Heizdraht-Stäbe (vorderste Platte mit Gehäuse wegfahren)
        plate_parent = objs["cover"] if hx_idx == 2 else root
        kit.add_box(f"MicaPlate_{hx_idx}", (-0.14, hy, 0.58), (1.06, 0.012, 0.72), mats["mica"], parent=plate_parent)
        for row in range(6):
            hz = 0.28 + row * 0.115
            hw = kit.add_cyl(f"HeaterWire_{hx_idx}_{row}", (-0.14, hy + (0.014 if row % 2 == 0 else -0.014), hz), 0.012, 1.00, mats["heater_glow"], rot=(0, pi / 2, 0), segs=12, parent=root)
            heaters.append(hw)
    objs["heaters"] = heaters

    return objs


def main():
    out_dir = parse_cli()
    cues = kit.load_cues(CAPTIONS_PATH, {
        "cut": "schauen",
        "lever": "hebel",
        "spring": "spiralfeder",
        "contact": "schaltkontakt",
        "wire": "heizdrähte",
        "mag": "elektromagneten",
        "plate": "metallplatte",
        "glow": "glühen",
        "dial": "drehregler",
        "cut_pwr": "unterbricht",
        "pop": "katapultiert",
        "plug": "stecker",
    }, fps=FPS)

    scene = kit.setup_scene(
        theme="warm_workshop",
        width=1080,
        height=1920,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=4,
        exposure=-0.04,
        bloom=True,
    )

    # Echte Küche aus unserer zentralen Library (1 Mesh-Fliesenwand + Arbeitsplatte + Requisiten + Licht!)
    kit.add_kitchen_stage(z_counter=0.0, cut_front=False, add_props=True, add_lights=True)
    kit.add_light("InnerSpot", "POINT", (0.45, 0.75, 0.45), 18, (1.0, 0.95, 0.88))

    cam, target = kit.setup_camera(scene, lens=42.0, dof=True, fstop=4.0)

    mats = {
        "black_plastic": kit.make_mat("BlackPlastic", (0.04, 0.045, 0.055), 0.10, 0.35),
        "steel_body": kit.make_mat("SteelBody", (0.68, 0.72, 0.76), 0.90, 0.24, bump_scale=70.0, bump_strength=0.02),
        "steel_cover": kit.make_mat("SteelCover", (0.68, 0.72, 0.76), 0.90, 0.24, alpha=1.0),
        "steel_bright": kit.make_mat("SteelBright", (0.80, 0.84, 0.88), 0.94, 0.16),
        "chrome": kit.make_mat("Chrome", (0.90, 0.92, 0.95), 0.96, 0.14),
        "chrome_cover": kit.make_mat("ChromeCover", (0.90, 0.92, 0.95), 0.96, 0.14, alpha=1.0),
        "chamber_dark": kit.make_mat("ChamberDark", (0.04, 0.045, 0.06), 0.15, 0.48),
        "copper": kit.make_mat("Copper", (0.86, 0.42, 0.16), 0.92, 0.20),
        "pcb_green": kit.make_mat("PCBGreen", (0.06, 0.36, 0.18), 0.10, 0.32),
        "mica": kit.make_mat("Mica", (0.38, 0.36, 0.34), 0.1, 0.55),
        "toast": kit.make_mat("Toast", (0.82, 0.64, 0.36), 0.0, 0.78, bump_scale=45.0, bump_strength=0.08),
        "heater_glow": kit.make_mat("HeaterGlow", (0.45, 0.32, 0.25), 0.5, 0.35, emission=0.0),
        "led_orange": kit.make_mat("LedOrange", (1.0, 0.45, 0.08), 0.0, 0.2, emission=0.0),
        "mag_cyan": kit.make_mat("MagCyan", (0.10, 0.85, 1.0), 0.0, 0.15, emission=4.2, alpha=0.82),
        "current_flow": kit.make_flow_mat("CurrentFlow", (0.04, 0.48, 0.88), (0.18, 0.94, 1.0), scale=7.0, emission=0.0),
    }

    objs = build_toaster(mats)

    f_cut = cues["cut"]["frame"]           # ~218
    f_lever = 286                          # "Wenn du den Hebel nach unten drückst..."
    f_cont = cues["contact"]["frame"]      # ~449
    f_mag = cues["mag"]["frame"]           # ~566
    f_glow = cues["glow"]["frame"]         # ~815
    f_cut_pwr = cues["cut_pwr"]["frame"]   # ~990
    f_pop = cues["pop"]["frame"]           # ~1138
    f_plug = cues["plug"]["frame"]         # ~1254

    # Durchgehende, fließende Kamerafahrt
    shots = [
        (0, 1, (0.45, 4.85, 1.32), (0.04, 0.0, 0.55)),            # S1: Echte Küche mit Edelstahl-Toaster (komplett im Bild)
        (35, 110, (0.55, 3.85, 1.12), (0.12, 0.0, 0.54)),        # S1->S2: Leicht näher auf Hebel & Toast
        (f_cut, 60, (0.52, 1.95, 0.62), (0.42, 0.0, 0.42)),      # S2: Gehäuse öffnet -> Blick auf Feder & Schaltkontakt
        (f_mag - 15, 65, (0.48, 1.65, 0.45), (0.42, 0.0, 0.25)), # S3: Tiefer auf Elektromagnet, Ankerplatte & Strom
        (f_glow - 15, 65, (0.28, 2.25, 0.72), (0.16, 0.0, 0.50)),# S4: Öffnet auf glühende Heizdrähte, Toast & Timer
        (f_cut_pwr, 65, (0.48, 1.72, 0.48), (0.42, 0.0, 0.30)),  # S5: Timer unterbricht -> Magnet aus -> Katapult!
        (f_plug - 10, 85, (0.45, 4.65, 1.28), (0.04, 0.0, 0.54)),# S6: Rückzug auf Küche (Stecker-Test ohne Einrasten)
    ]

    def set_alpha(mat, alpha: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Alpha"].default_value = alpha

    def set_mat(mat, col, em: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = em

    def apply_frame(f: int):
        imp = kit.cam_impact(f, f_pop - 4, dur_f=6, strength=0.018)
        kit.cam_shots(cam, target, f, shots, drift=0.008, shake=imp)

        # 1. Vordere Edelstahl-Schale gleitet ab f_cut zur Seite & am Schluss zurück
        cut_open = kit.ease_in_out_cubic(f_cut, f_cut + 28, f) * (1.0 - kit.ease_in_out_cubic(f_plug - 15, f_plug + 30, f))
        objs["cover"].location = (0.0, 0.95 * cut_open, 0.0)
        al = 1.0 - kit.smoothstep(0.12, 0.65, cut_open)
        set_alpha(mats["steel_cover"], al)
        set_alpha(mats["chrome_cover"], al)
        hide_cov = cut_open > 0.70
        objs["cover"].hide_render = hide_cov
        for ch in objs["cover"].children:
            ch.hide_render = hide_cov

        # 2. Schlitten- & Hebel-Position:
        #    - Intro-Demo (f=30..100): kurz runter & gehalten
        #    - Hauptzyklus: drückt ab f_lever (286) runter, rastet bei Magnet ein, schnellt bei f_pop (1138) hoch!
        #    - Ohne-Strom-Demo (f_plug+10 .. f_plug+55): wird kurz gedrückt, springt sofort wieder hoch (rastet NICHT ein!)
        down_main = kit.ease_in_out_cubic(f_lever, f_lever + 40, f) * (1.0 - kit.ease_out_back(f_pop - 12, f_pop + 6, f))
        no_power_test = kit.pulse(f, f_plug + 10, 44)
        down = max(down_main, no_power_test)

        z_carr = 0.42 * (1.0 - down)
        objs["carriage"].location = (0.0, 0.0, z_carr)

        # Echte physikalische Spiralfeder (dehnt sich beim Runterdrücken von 0.66..1.04 auf 0.24..1.04!)
        spring_bot = 0.36 + z_carr
        kit.update_helix_spring(objs["return_spring"], (0.58, -0.04, spring_bot), (0.58, -0.04, 1.04), 0.055, 8.0)

        # 3. Schaltkontakt & Strom (aktiv sobald unten eingerastet, bis Timer bei f_cut_pwr unterbricht!)
        contact_closed = kit.smoothstep(f_cont - 12, f_cont + 6, f) * (1.0 - kit.smoothstep(f_cut_pwr, f_cut_pwr + 8, f))
        objs["contact_arm"].rotation_euler = (0.0, radians(16.0 * (1.0 - contact_closed)), 0.0)

        kit.update_flow(mats["current_flow"], f, speed=0.06, axis=0)
        cur_bsdf = mats["current_flow"].node_tree.nodes.get("Principled BSDF")
        if cur_bsdf:
            cur_bsdf.inputs["Emission Strength"].default_value = 4.4 * contact_closed

        # 4. Elektromagnet-Feld & Timer-LED
        for mr in objs["mag_rings"]:
            s_m = contact_closed * (0.9 + 0.12 * sin(f * 0.3))
            mr.scale = (s_m, s_m, s_m)
        set_mat(mats["led_orange"], (1.0, 0.45, 0.08), 3.8 * contact_closed)

        # 5. Heizdrähte glühen orange + Toast bräunt langsam von hell nach goldbraun!
        heat_glow = contact_closed * kit.smoothstep(f_cont + 20, f_glow, f)
        set_mat(mats["heater_glow"], (1.0, 0.36, 0.06) if heat_glow > 0.05 else (0.45, 0.32, 0.25), 4.6 * heat_glow)

        brown = kit.smoothstep(f_cont + 60, f_cut_pwr, f)
        toast_col = (0.82 - 0.38 * brown, 0.64 - 0.34 * brown, 0.36 - 0.22 * brown)
        set_mat(mats["toast"], toast_col, 0.0)

    test_frames = (25, f_lever + 60, f_mag + 30, f_glow + 20, f_pop + 20, f_plug + 30, TOTAL_FRAMES - 15)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
