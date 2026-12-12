"""3D-Szene für den ~45-Sekunden-Short: Sicherungsautomat / LS-Schalter (B16).

Realistischer deutscher Unterverteiler im Flur (Render-Stufe 2+: echte DIN-Proportionen,
abgerundete Kanten, stilisierte Materialien, flüssige Kamerafahrt in den Seiten-Schnitt).

Aufruf:
  blender --background --python scene.py -- --draft --test --out /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/test_stills
  blender --background --python scene.py -- --draft --out /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/frames_draft
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/frames_final
"""

import json
import os
import sys
from math import cos, pi, radians, sin

import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 1485  # 49.5 s (Voiceover 48.26 s + 1.24 s Ausklang)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/sicherungsautomat/45-sekunden/audio/captions.json"


def parse_cli():
    argv = sys.argv
    draft = "--draft" in argv
    test = "--test" in argv
    out_dir = "/Volumes/T7/Technik-Ausgaben/sicherungsautomat-ls/frames_draft"
    if "--out" in argv:
        idx = argv.index("--out")
        if idx + 1 < len(argv):
            out_dir = argv[idx + 1]
    return draft, test, out_dir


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
        "s1_start": find_word("warum"),                  # 0.27 s
        "s2_start": find_word("eben"),                   # 5.72 s
        "s3_start": find_word("doch"),                   # 8.90 s
        "s3_snap": find_word("schnappt"),                # 9.61 s
        "s3_rot": find_word("rot"),                      # 12.53 s
        "s4_start": find_word("dahinter"),               # 13.76 s
        "s5_start": find_word("schauen"),                # 16.65 s
        "s5_kontakt": find_word("schaltkontakt"),        # 20.00 s
        "s5_spule": find_word("kupferspule"),            # 22.21 s
        "s6_kurz": find_word("kurzschluss", 20000),      # 23.66 s
        "s6_schiesst": find_word("schießt"),             # 24.23 s
        "s7_spule": find_word("kupferspule", 25000),     # 27.75 s
        "s7_magnet": find_word("magnetfeld"),            # 29.26 s
        "s8_bolzen": find_word("stahlbolzen"),           # 31.27 s
        "s8_anker": find_word("schlaganker"),            # 33.50 s
        "s9_reisst": find_word("reißt"),                 # 36.24 s
        "s10_bogen": find_word("lichtbogen"),            # 39.47 s
        "s10_bleche": find_word("löschbleche"),          # 42.56 s
        "s10_zerteilt": find_word("zerteilt"),           # 43.76 s
        "s10_erlischt": find_word("erlischt"),           # 45.01 s
        "s11_schuetzt": find_word("schützt"),            # 45.73 s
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


def build_hallway_cabinet(mats):
    """Echter deutscher Unterverteiler-Sicherungskasten in einer Flurwand."""
    root = bpy.data.objects.new("HallwayCabinet", None)
    bpy.context.collection.objects.link(root)

    # Verputzte warme Flurwand hinter dem Schrank
    kit.add_box("HallwayWall", (0.0, -0.58, 1.1), (10.0, 0.14, 7.0), mats["wall_plaster"], parent=root)
    # Holz-Fußleiste weit unten (Hintergrund-Realismus)
    kit.add_box("Baseboard", (0.0, -0.49, -1.65), (10.0, 0.06, 0.22), mats["oak_trim"], bevel=0.01, parent=root)

    # Eingelassener weißer Unterverteiler-Rahmen (4 Seiten, Innenraum offen)
    kit.add_box("CabBack", (-0.15, -0.46, 1.15), (3.40, 0.06, 2.70), mats["cab_interior"], parent=root)
    kit.add_box("CabTop", (-0.15, -0.10, 2.50), (3.60, 0.78, 0.14), mats["cab_white"], bevel=0.025, parent=root)
    kit.add_box("CabBot", (-0.15, -0.10, -0.20), (3.60, 0.78, 0.14), mats["cab_white"], bevel=0.025, parent=root)
    kit.add_box("CabLeft", (-1.88, -0.10, 1.15), (0.14, 0.78, 2.84), mats["cab_white"], bevel=0.025, parent=root)
    cab_right = kit.add_box("CabRight", (1.58, -0.10, 1.15), (0.14, 0.78, 2.84), mats["cab_white"], bevel=0.025, parent=root)

    # Geöffnete Schranktür links (auf ca. 115° aufgeklappt – sofort als Sicherungskasten erkennbar!)
    door_pivot = bpy.data.objects.new("CabDoorPivot", None)
    door_pivot.location = (-1.92, 0.28, 1.15)
    door_pivot.rotation_euler = (0.0, 0.0, radians(-115.0))
    bpy.context.collection.objects.link(door_pivot)
    door_pivot.parent = root
    kit.add_box("CabDoor", (1.45, 0.0, 0.0), (2.90, 0.06, 2.72), mats["cab_white"], bevel=0.02, parent=door_pivot)
    kit.add_box("CabDoorHandle", (2.65, 0.05, 0.0), (0.08, 0.08, 0.34), mats["chrome"], bevel=0.015, parent=door_pivot)

    # 35-mm-DIN-Hutschiene (galvanisierter Stahl mit typischem Profil)
    kit.add_box("DinRailBack", (-0.15, -0.34, 1.12), (3.10, 0.04, 0.42), mats["galv_steel"], bevel=0.005, parent=root)
    kit.add_box("DinRailTopLip", (-0.15, -0.27, 1.32), (3.10, 0.14, 0.035), mats["galv_steel"], bevel=0.004, parent=root)
    kit.add_box("DinRailBotLip", (-0.15, -0.27, 0.92), (3.10, 0.14, 0.035), mats["galv_steel"], bevel=0.004, parent=root)

    # N- (Blau) & PE- (Grün-Gelb) Sammelschienen oben im Verteiler (echte deutsche Norm!)
    kit.add_box("N_BarBlock", (-0.95, -0.22, 2.18), (1.10, 0.14, 0.14), mats["din_blue"], bevel=0.015, parent=root)
    kit.add_box("PE_BarBlock", (0.55, -0.22, 2.18), (1.10, 0.14, 0.14), mats["din_green"], bevel=0.015, parent=root)
    for i in range(6):
        kit.add_cyl(f"N_Wire_{i}", (-1.30 + i * 0.14, -0.24, 2.34), 0.016, 0.24, mats["din_blue"], segs=12, parent=root)
        kit.add_cyl(f"PE_Wire_{i}", (0.20 + i * 0.14, -0.24, 2.34), 0.016, 0.24, mats["din_pe"], segs=12, parent=root)

    # Weißer Beschriftungsstreifen über den Sicherungen (wie im echten Haushalt)
    kit.add_box("LabelStrip", (-0.15, 0.26, 1.94), (3.00, 0.02, 0.13), mats["label_paper"], bevel=0.003, parent=root)

    # Kupfer-Phasenschiene (Kamm-Schiene) unten zwischen den Automaten
    kit.add_box("BusbarCover", (-0.05, 0.14, 0.28), (2.20, 0.10, 0.12), mats["anthracite"], bevel=0.012, parent=root)

    return root, cab_right


def add_standard_breaker(name: str, x_pos: float, width: float, mats, parent, is_rcd: bool = False):
    """Realistische DIN-Treppenform eines deutschen LS- oder FI-Schalters."""
    b = bpy.data.objects.new(name, None)
    b.location = (x_pos, 0.0, 1.12)
    bpy.context.collection.objects.link(b)
    b.parent = parent

    # Hauptkörper (hinterer Teil an der Hutschiene)
    kit.add_box(f"{name}_Back", (0, -0.02, 0.0), (width, 0.56, 1.32), mats["mcb_white"], bevel=0.014, parent=b)
    # Mittlerer erhabener DIN-Dom (typische 45-mm-Front)
    kit.add_box(f"{name}_Front", (0, 0.34, 0.0), (width, 0.26, 0.72), mats["mcb_white"], bevel=0.014, parent=b)
    # Klemmen-Aussparungen oben & unten + Messing-Schrauben
    kit.add_box(f"{name}_TermTop", (0, 0.24, 0.55), (width * 0.72, 0.10, 0.16), mats["chamber_dark"], bevel=0.006, parent=b)
    kit.add_box(f"{name}_TermBot", (0, 0.24, -0.55), (width * 0.72, 0.10, 0.16), mats["chamber_dark"], bevel=0.006, parent=b)
    kit.add_cyl(f"{name}_ScrewTop", (0, 0.27, 0.55), 0.036, 0.06, mats["brass"], rot=(pi / 2, 0, 0), segs=16, parent=b)
    kit.add_cyl(f"{name}_ScrewBot", (0, 0.27, -0.55), 0.036, 0.06, mats["brass"], rot=(pi / 2, 0, 0), segs=16, parent=b)

    # Schaltstellungsanzeige (ROT = EIN)
    kit.add_box(f"{name}_Ind", (0, 0.475, 0.18), (min(0.11, width * 0.52), 0.015, 0.065), mats["ind_red"], bevel=0.003, parent=b)

    # Kipphebel (EIN = schräg nach oben!)
    kit.add_box(f"{name}_Toggle", (0, 0.54, 0.04), (width * 0.70, 0.18, 0.085), mats["toggle_dark"], bevel=0.015, rot=(radians(26), 0, 0), parent=b)

    if is_rcd:
        # Blaue/graue Prüftaste "T" am FI-Schalter
        kit.add_box(f"{name}_TestBtn", (width * 0.26, 0.48, 0.22), (0.13, 0.04, 0.11), mats["din_blue"], bevel=0.008, parent=b)
        # 4 obere Adern (3x braun/schwarz/grau + 1x blau)
        for idx, (dx, m_key) in enumerate([(-0.36, "wire_brown"), (-0.12, "wire_black"), (0.12, "wire_grey"), (0.36, "din_blue")]):
            kit.add_cyl(f"{name}_WireTop_{idx}", (dx, 0.14, 0.88), 0.022, 0.56, mats[m_key], segs=14, parent=b)
    else:
        # Braune L1-Abgangsleitung oben raus
        kit.add_cyl(f"{name}_WireTop", (0.0, 0.14, 0.88), 0.022, 0.56, mats["wire_brown"], segs=14, parent=b)

    return b


def build_hero_breaker(mats):
    """Der zentrale B16-LS-Schalter mit vollständigem realistischem Innenleben im Seitenschnitt!"""
    objs = {}
    root = bpy.data.objects.new("HeroMCB", None)
    root.location = (0.0, 0.0, 1.12)
    bpy.context.collection.objects.link(root)

    w = 0.28
    # --- Linke feste Gehäuseschale (bleibt als Hintergrund im Seitenschnitt!) ---
    kit.add_box("Hero_LeftWallBack", (-w * 0.44, -0.02, 0.0), (0.032, 0.56, 1.32), mats["mcb_white"], bevel=0.008, parent=root)
    kit.add_box("Hero_LeftWallFront", (-w * 0.44, 0.34, 0.0), (0.032, 0.26, 0.72), mats["mcb_white"], bevel=0.008, parent=root)
    # Dunkler kontrastierender Innenraum-Rücken (damit Spule, Schlaganker & Löschbleche perfekt abheben!)
    kit.add_box("Hero_InnerBackplate", (-w * 0.36, 0.06, 0.0), (0.02, 0.74, 1.24), mats["chamber_dark"], parent=root)

    # Obere & untere Außenkanten + echte Messing-Kastenklemmen
    kit.add_box("Hero_TopCap", (0, -0.02, 0.65), (w, 0.56, 0.04), mats["mcb_white"], bevel=0.008, parent=root)
    kit.add_box("Hero_BotCap", (0, -0.02, -0.65), (w, 0.56, 0.04), mats["mcb_white"], bevel=0.008, parent=root)
    kit.add_box("Hero_FrontFaceTop", (0, 0.46, 0.27), (w, 0.035, 0.19), mats["mcb_white"], bevel=0.006, parent=root)
    kit.add_box("Hero_FrontFaceBot", (0, 0.46, -0.24), (w, 0.035, 0.24), mats["mcb_white"], bevel=0.006, parent=root)
    # Schlitz-Rückwand hinter dem Kipphebel (damit Front geschlossen und echt aussieht)
    kit.add_box("Hero_ToggleSlotBack", (0, 0.43, 0.04), (w * 0.84, 0.025, 0.28), mats["anthracite"], parent=root)

    # Klemmen oben & unten (Messing-Käfig + Schraube)
    kit.add_box("Hero_CageTop", (0, 0.16, 0.54), (0.14, 0.14, 0.14), mats["brass"], bevel=0.01, parent=root)
    kit.add_cyl("Hero_ScrewTop", (0, 0.24, 0.54), 0.038, 0.06, mats["chrome"], rot=(pi / 2, 0, 0), segs=16, parent=root)
    kit.add_box("Hero_CageBot", (0, 0.16, -0.54), (0.14, 0.14, 0.14), mats["brass"], bevel=0.01, parent=root)
    kit.add_cyl("Hero_ScrewBot", (0, 0.24, -0.54), 0.038, 0.06, mats["chrome"], rot=(pi / 2, 0, 0), segs=16, parent=root)

    # Braune L1-Leitungen oben & unten (Eingang & Ausgang)
    kit.add_cyl("Hero_WireIn", (0.0, 0.16, -0.78), 0.024, 0.36, mats["wire_brown"], segs=16, parent=root)
    kit.add_cyl("Hero_WireOut", (0.0, 0.16, 0.88), 0.024, 0.56, mats["wire_brown"], segs=16, parent=root)

    # --- Abnehmbare rechte Gehäuseschale (gleitet in S5 nach +X weg!) ---
    cover = bpy.data.objects.new("HeroSideCover", None)
    cover.location = (0, 0, 0)
    bpy.context.collection.objects.link(cover)
    cover.parent = root
    kit.add_box("Hero_RightWallBack", (w * 0.44, -0.02, 0.0), (0.036, 0.56, 1.32), mats["mcb_cover"], bevel=0.010, parent=cover)
    kit.add_box("Hero_RightWallFront", (w * 0.44, 0.34, 0.0), (0.036, 0.26, 0.72), mats["mcb_cover"], bevel=0.010, parent=cover)
    objs["side_cover"] = cover

    # --- Schaltstellungsanzeige (ROT = EIN / GRÜN = AUS) ---
    objs["ind_window"] = kit.add_box("Hero_IndWindow", (0.0, 0.48, 0.20), (0.13, 0.018, 0.072), mats["hero_ind"], bevel=0.003, parent=root)

    # --- Beweglicher Kipphebel (pivotiert um X-Achse bei y=0.38, z=0.04) ---
    toggle_pivot = bpy.data.objects.new("HeroTogglePivot", None)
    toggle_pivot.location = (0.0, 0.38, 0.04)
    bpy.context.collection.objects.link(toggle_pivot)
    toggle_pivot.parent = root
    kit.add_cyl("ToggleHub", (0.0, 0.0, 0.0), 0.055, 0.16, mats["toggle_dark"], rot=(0, pi / 2, 0), segs=20, parent=toggle_pivot)
    kit.add_box("ToggleArm", (0.0, 0.15, 0.0), (0.19, 0.20, 0.082), mats["toggle_dark"], bevel=0.016, parent=toggle_pivot)
    objs["toggle_pivot"] = toggle_pivot

    # --- Auslöseklinke / Schaltschloss (zwischen Schlaganker und Hebel) ---
    latch_pivot = bpy.data.objects.new("LatchPivot", None)
    latch_pivot.location = (0.0, 0.24, 0.06)
    bpy.context.collection.objects.link(latch_pivot)
    latch_pivot.parent = root
    kit.add_box("LatchBar", (0.0, 0.02, 0.07), (0.065, 0.04, 0.18), mats["steel_bright"], bevel=0.006, parent=latch_pivot)
    kit.add_cyl("LatchPin", (0.0, 0.0, 0.0), 0.022, 0.11, mats["brass"], rot=(0, pi / 2, 0), segs=16, parent=latch_pivot)
    objs["latch_pivot"] = latch_pivot

    # --- 1. Elektromagnetische Kupferspule (Kurzschlussauslöser) ---
    # Sitzt im oberen/mittleren Bereich (y = -0.06, z = 0.18), Achse entlang Y (schießt nach +Y zur Klinke!)
    coil_y, coil_z = -0.04, 0.18
    kit.add_cyl("CoilBobbin", (0.0, coil_y, coil_z), 0.078, 0.28, mats["bobbin_dark"], rot=(pi / 2, 0, 0), segs=24, parent=root)
    for i in range(9):
        wy = coil_y - 0.12 + i * 0.030
        kit.add_torus(f"CoilTurn_{i}", (0.0, wy, coil_z), 0.095, 0.014, mats["copper_coil"], rot=(pi / 2, 0, 0), parent=root)

    # Leuchtende Cyan-Magnetfeld-Ringe um die Kupferspule (erscheinen in S7!)
    mag_rings = []
    for i in range(5):
        ry = coil_y - 0.10 + i * 0.05
        r_obj = kit.add_torus(f"MagField_{i}", (0.0, ry, coil_z), 0.145 + (i % 2) * 0.025, 0.008, mats["mag_cyan"], rot=(pi / 2, 0, 0), parent=root)
        r_obj.scale = (0.0, 0.0, 0.0)
        mag_rings.append((r_obj, i))
    objs["mag_rings"] = mag_rings

    # --- 2. Polierter Stahl-Schlaganker (schießt aus der Spule nach +Y auf die Klinke!) ---
    plunger = bpy.data.objects.new("PlungerRoot", None)
    plunger.location = (0.0, coil_y, coil_z)
    bpy.context.collection.objects.link(plunger)
    plunger.parent = root
    kit.add_cyl("PlungerCore", (0.0, 0.0, 0.0), 0.052, 0.22, mats["steel_bright"], rot=(pi / 2, 0, 0), segs=20, parent=plunger)
    kit.add_cyl("PlungerTip", (0.0, 0.15, 0.0), 0.024, 0.12, mats["chrome"], rot=(pi / 2, 0, 0), segs=16, parent=plunger)
    objs["plunger"] = plunger

    # --- 3. Thermisches Bimetall (oben links im Gehäuse angedeutet für echten LS-Aufbau) ---
    kit.add_box("BimetalStrip", (0.0, -0.18, 0.44), (0.07, 0.026, 0.24), mats["steel_bright"], bevel=0.004, parent=root)

    # --- 4. Schaltkontakt (Fester Kontakt + weit aufreißender beweglicher Kupferarm!) ---
    # Fester Kontakt bei (y = 0.22, z = -0.22)
    kit.add_box("FixedContactBar", (0.0, 0.20, -0.34), (0.08, 0.05, 0.24), mats["copper"], bevel=0.006, parent=root)
    kit.add_cyl("FixedContactPad", (0.0, 0.18, -0.22), 0.032, 0.028, mats["chrome"], rot=(pi / 2, 0, 0), segs=16, parent=root)

    # Beweglicher Kontaktarm (Scharnier bei y = 0.18, z = -0.02; schwenkt nach hinten -Y Richtung Löschkammer!)
    contact_pivot = bpy.data.objects.new("ContactPivot", None)
    contact_pivot.location = (0.0, 0.18, -0.01)
    bpy.context.collection.objects.link(contact_pivot)
    contact_pivot.parent = root
    kit.add_box("MovingArm", (0.0, 0.0, -0.11), (0.07, 0.035, 0.24), mats["copper"], bevel=0.005, parent=contact_pivot)
    kit.add_cyl("MovingPad", (0.0, 0.02, -0.21), 0.030, 0.026, mats["chrome"], rot=(pi / 2, 0, 0), segs=16, parent=contact_pivot)
    objs["contact_pivot"] = contact_pivot

    # --- 5. Lichtbogen-Löschkammer (Deion-Kammer: 9 parallele Stahl-Löschbleche!) ---
    # Sitzt klassisch unten/hinten im LS-Schalter (y = -0.22 .. +0.02, z = -0.52 .. -0.14)
    kit.add_box("ArcRunnerRail", (0.0, 0.05, -0.30), (0.06, 0.24, 0.022), mats["copper"], rot=(radians(24), 0, 0), bevel=0.003, parent=root)
    for i in range(9):
        pz = -0.50 + i * 0.042
        kit.add_box(f"SplitterPlate_{i}", (0.0, -0.13, pz), (0.11, 0.22, 0.014), mats["steel_plate"], bevel=0.002, parent=root)

    # --- 6. Animierter 3D-Lichtbogen (Hauptbogen + 8 Teillichtbögen zwischen den Löschblechen!) ---
    arc_main = []
    for i in range(7):
        seg = kit.add_sphere(f"ArcMain_{i}", (0.0, 0.14, -0.22), 0.024, mats["arc_hot"], segs=10, rings=8, parent=root)
        seg.scale = (0.0, 0.0, 0.0)
        arc_main.append((seg, i))
    objs["arc_main"] = arc_main

    arc_splits = []
    for i in range(8):
        pz = -0.479 + i * 0.042
        sp = kit.add_box(f"ArcSplit_{i}", (0.0, -0.10, pz), (0.09, 0.14, 0.022), mats["arc_split"], bevel=0.004, parent=root)
        sp.scale = (0.0, 0.0, 0.0)
        arc_splits.append((sp, i))
    objs["arc_splits"] = arc_splits

    # --- 7. Leuchtende Strompfad-Segmente (unten -> Kontakt -> Spule -> oben) ---
    objs["flow_in"] = kit.add_cyl("FlowIn", (0.0, 0.19, -0.42), 0.017, 0.24, mats["current_in"], segs=12, parent=root)
    objs["flow_mid"] = kit.add_cyl("FlowMid", (0.0, 0.14, 0.08), 0.017, 0.22, mats["current_out"], rot=(radians(-28), 0, 0), segs=12, parent=root)
    objs["flow_top"] = kit.add_cyl("FlowTop", (0.0, 0.06, 0.39), 0.017, 0.30, mats["current_out"], rot=(radians(-22), 0, 0), segs=12, parent=root)

    # Kurzer Funke beim Kontaktabriss
    objs["sparks"] = kit.add_spark_burst("ArcSparks", (0.02, 0.14, -0.22), mats["arc_hot"], count=14, radius=0.014, parent=root)

    return root, objs


def main():
    draft, test, out_dir = parse_cli()
    t_map = load_timings()

    width, height = (540, 960) if draft else (1080, 1920)
    samples = 4 if draft else 8
    scene = kit.setup_scene(
        theme="warm_workshop",
        width=width,
        height=height,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=samples,
        exposure=-0.08,
        bloom=True,
    )

    # Warmes Flur-Deckenlicht + kühles Tageslicht-Fill + präzises Innenlicht für den Schnitt
    kit.add_light("HallwayKey", "AREA", (1.8, 3.2, 3.2), 260, (1.0, 0.92, 0.80), size=2.4, rot=(0.95, 0.15, 2.55))
    kit.add_light("HallwayFill", "AREA", (-2.6, 2.6, 2.0), 140, (0.76, 0.88, 1.0), size=2.8, rot=(1.05, 0.0, -2.35))
    kit.add_light("SideCutLight", "AREA", (2.8, 0.6, 1.8), 115, (0.95, 0.97, 1.0), size=1.8, rot=(1.2, 0.0, 1.4))

    cam, target = kit.setup_camera(scene, lens=44.0, dof=True, fstop=4.0)

    mats = {
        "wall_plaster": kit.make_mat("WallPlaster", (0.28, 0.27, 0.25), 0.0, 0.82, bump_scale=35.0, bump_strength=0.03),
        "oak_trim": kit.make_mat("OakTrim", (0.20, 0.12, 0.06), 0.0, 0.45),
        "cab_white": kit.make_mat("CabWhite", (0.78, 0.80, 0.82), 0.08, 0.26),
        "cab_interior": kit.make_mat("CabInterior", (0.07, 0.08, 0.10), 0.20, 0.48),
        "galv_steel": kit.make_mat("GalvSteel", (0.56, 0.60, 0.64), 0.86, 0.30, bump_scale=60.0, bump_strength=0.02),
        "mcb_white": kit.make_mat("McbWhite", (0.86, 0.86, 0.84), 0.04, 0.24),
        "mcb_cover": kit.make_mat("McbCover", (0.86, 0.86, 0.84), 0.04, 0.24, alpha=1.0),
        "label_paper": kit.make_mat("LabelPaper", (0.92, 0.91, 0.88), 0.0, 0.65),
        "anthracite": kit.make_mat("Anthracite", (0.08, 0.09, 0.11), 0.10, 0.36),
        "toggle_dark": kit.make_mat("ToggleDark", (0.10, 0.11, 0.13), 0.12, 0.28),
        "chamber_dark": kit.make_mat("ChamberDark", (0.032, 0.038, 0.048), 0.12, 0.50),
        "bobbin_dark": kit.make_mat("BobbinDark", (0.06, 0.07, 0.09), 0.05, 0.42),
        "brass": kit.make_mat("Brass", (0.84, 0.62, 0.18), 0.90, 0.22),
        "copper": kit.make_mat("Copper", (0.84, 0.40, 0.16), 0.92, 0.20),
        "copper_coil": kit.make_mat("CopperCoil", (0.88, 0.44, 0.16), 0.92, 0.18, emission=0.0),
        "chrome": kit.make_mat("Chrome", (0.88, 0.91, 0.94), 0.96, 0.14),
        "steel_bright": kit.make_mat("SteelBright", (0.72, 0.78, 0.84), 0.92, 0.18),
        "steel_plate": kit.make_mat("SteelPlate", (0.50, 0.56, 0.62), 0.88, 0.28),
        "din_blue": kit.make_mat("DinBlue", (0.06, 0.32, 0.78), 0.05, 0.30),
        "din_green": kit.make_mat("DinGreen", (0.12, 0.58, 0.22), 0.05, 0.30),
        "din_pe": kit.make_mat("DinPE", (0.72, 0.82, 0.12), 0.05, 0.30),
        "wire_brown": kit.make_mat("WireBrown", (0.34, 0.16, 0.07), 0.05, 0.34),
        "wire_black": kit.make_mat("WireBlack", (0.05, 0.055, 0.06), 0.05, 0.36),
        "wire_grey": kit.make_mat("WireGrey", (0.38, 0.40, 0.44), 0.05, 0.34),
        "ind_red": kit.make_mat("IndRed", (0.95, 0.12, 0.08), 0.0, 0.22, emission=1.2),
        "hero_ind": kit.make_mat("HeroInd", (0.95, 0.12, 0.08), 0.0, 0.22, emission=1.5),
        "mag_cyan": kit.make_mat("MagCyan", (0.08, 0.82, 1.0), 0.0, 0.15, emission=5.0, alpha=0.78),
        "arc_hot": kit.make_mat("ArcHot", (0.55, 0.92, 1.0), 0.0, 0.10, emission=11.0),
        "arc_split": kit.make_mat("ArcSplit", (0.45, 0.88, 1.0), 0.0, 0.12, emission=8.0, alpha=0.88),
        "current_in": kit.make_flow_mat("CurrentIn", (0.95, 0.78, 0.10), (1.0, 0.95, 0.45), scale=6.0, emission=3.8),
        "current_out": kit.make_flow_mat("CurrentOut", (0.95, 0.78, 0.10), (1.0, 0.95, 0.45), scale=6.0, emission=3.8),
    }

    cab_root, cab_right = build_hallway_cabinet(mats)

    # Linke Nachbar-Automaten (bleiben stehen)
    add_standard_breaker("FI_RCD", -1.24, 0.96, mats, cab_root, is_rcd=True)
    add_standard_breaker("MCB_L2", -0.59, 0.275, mats, cab_root)
    add_standard_breaker("MCB_L1", -0.295, 0.275, mats, cab_root)

    # Rechte Nachbar-Automaten (gleiten beim Seiten-Orbit sanft aus dem Blickfeld!)
    right_group = bpy.data.objects.new("RightNeighbors", None)
    right_group.location = (0, 0, 0)
    bpy.context.collection.objects.link(right_group)
    right_group.parent = cab_root
    add_standard_breaker("MCB_R1", 0.295, 0.275, mats, right_group)
    add_standard_breaker("MCB_R2", 0.59, 0.275, mats, right_group)
    add_standard_breaker("MCB_R3", 0.885, 0.275, mats, right_group)

    # Unser Hero-LS-Schalter exakt in der Mitte (x = 0.0)
    _, objs = build_hero_breaker(mats)

    # Frame-Cues aus Whisper-Zeitmarken
    f_s2 = int(round(t_map["s2_start"] * FPS))          # 172
    f_s3_snap = int(round(t_map["s3_snap"] * FPS))      # 288
    f_s3_rot = int(round(t_map["s3_rot"] * FPS))        # 376
    f_s4 = int(round(t_map["s4_start"] * FPS))          # 413
    f_s5 = int(round(t_map["s5_start"] * FPS))          # 499
    f_s6_kurz = int(round(t_map["s6_kurz"] * FPS))      # 710
    f_s7_mag = int(round(t_map["s7_magnet"] * FPS))     # 878
    f_s8_bolz = int(round(t_map["s8_bolzen"] * FPS))    # 938
    f_s8_ank = int(round(t_map["s8_anker"] * FPS))      # 1005
    f_s9_reis = int(round(t_map["s9_reisst"] * FPS))    # 1087
    f_s10_bog = int(round(t_map["s10_bogen"] * FPS))    # 1184
    f_s10_ble = int(round(t_map["s10_bleche"] * FPS))   # 1277
    f_s10_zer = int(round(t_map["s10_zerteilt"] * FPS)) # 1313
    f_s10_erl = int(round(t_map["s10_erlischt"] * FPS)) # 1350
    f_s11 = int(round(t_map["s11_schuetzt"] * FPS))     # 1372

    # Eine einzige fließende 3D-Kamera-Choreografie (Front -> 82° Seiten-Schnitt -> Makro -> Rück-Orbit!)
    shots = [
        (0, 1, (-0.52, 4.75, 1.32), (-0.18, 0.0, 1.05)),            # S1: Echter Flur-Sicherungskasten mit offener Tür & Flurwand
        (45, 110, (-0.18, 2.50, 1.22), (0.0, 0.35, 1.08)),          # S2: Sanfte Fahrt auf mittleren B16
        (f_s3_snap - 18, 55, (-0.12, 1.85, 1.18), (0.0, 0.44, 1.12)), # S3: Nah auf Hebel & Rot->Grün-Fenster
        (f_s4 + 10, 88, (2.35, 0.32, 1.12), (0.0, 0.06, 1.02)),     # S4->S5: Fließender 82°-Orbit in den Seiten-Schnitt!
        (f_s6_kurz - 12, 65, (1.82, 0.16, 1.24), (0.0, 0.04, 1.18)),# S6->S7: Näher an Kupferspule & Kurzschlussstrom
        (f_s7_mag - 8, 55, (1.52, 0.16, 1.28), (0.0, 0.04, 1.24)),  # S7->S8: Makro auf Spule, Magnetfeld & Schlaganker
        (f_s8_ank, 52, (1.64, 0.28, 1.16), (0.0, 0.14, 1.12)),      # S8: Folgt dem Schlaganker zur Klinke & Hebel
        (f_s9_reis - 10, 52, (1.52, 0.12, 0.90), (0.0, 0.0, 0.80)), # S9->S10: Schwenk runter auf Kontakt, Lichtbogen & Löschbleche
        (f_s10_ble - 8, 42, (1.42, -0.04, 0.84), (0.0, -0.06, 0.76)), # S10: Makro auf die 9 Löschbleche
        (f_s11, 95, (-0.48, 4.55, 1.30), (-0.14, 0.0, 1.04)),       # S11: Fließender Rück-Orbit in den Flur-Sicherungskasten!
    ]

    def set_flow_color(mat, col_a, col_b, strength):
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Emission Strength"].default_value = strength
        for node in nt.nodes:
            if node.type == "VALTORGB":
                node.color_ramp.elements[0].color = (*col_a, 1.0)
                node.color_ramp.elements[1].color = (*col_b, 1.0)

    def apply_frame(f: int):
        # 1. Fließende Kamera
        kit.cam_shots(cam, target, f, shots, drift=0.008)

        # 2. Rechte Nachbar-Automaten, rechte Schrankwand & rechte Hero-Schale weichen im Schnitt aus
        cut_open = kit.ease_in_out_cubic(f_s4 + 12, f_s5 + 22, f) * (1.0 - kit.ease_in_out_cubic(f_s11 - 6, f_s11 + 52, f))
        right_group.location = (2.8 * cut_open, 0.0, 0.0)
        right_group.hide_render = cut_open > 0.70
        cab_right.hide_render = cut_open > 0.15

        cover_open = kit.ease_in_out_cubic(f_s5 - 4, f_s5 + 26, f) * (1.0 - kit.ease_in_out_cubic(f_s11 + 4, f_s11 + 56, f))
        objs["side_cover"].location = (0.75 * cover_open, 0.0, 0.0)
        set_alpha(mats["mcb_cover"], 1.0 - kit.smoothstep(0.15, 0.75, cover_open))
        objs["side_cover"].hide_render = cover_open > 0.78

        # 3. Kipphebel & Schaltstellungsfenster (ROT = EIN, GRÜN = AUS)
        #    - S3: Demo-Auslösung bei f_s3_snap (fällt runter, Fenster Rot -> Grün)
        #    - S4/S5: Geht für die Innen-Erklärung sanft zurück auf EIN (Rot)
        #    - S8 (f_s8_ank + 18): Finale echte Auslösung durch Schlaganker!
        demo_trip = kit.ease_out_back(f_s3_snap, f_s3_snap + 14, f)
        demo_reset = kit.ease_in_out_cubic(f_s4 + 4, f_s4 + 28, f)
        real_trip = kit.ease_out_back(f_s8_ank + 16, f_s8_ank + 30, f)
        tripped = max(demo_trip * (1.0 - demo_reset), real_trip)

        # Hebel: +26° = EIN (oben), -28° = AUS (unten)
        objs["toggle_pivot"].rotation_euler = (radians(26.0 - 54.0 * tripped), 0.0, 0.0)

        # Schaltfenster: Rot (EIN) -> Grün (AUS)
        is_green = (demo_trip * (1.0 - demo_reset) > 0.5) or (real_trip > 0.5)
        if is_green:
            set_emission(mats["hero_ind"], 1.8, (0.10, 0.86, 0.28))
        else:
            set_emission(mats["hero_ind"], 1.6, (0.95, 0.12, 0.08))

        # 4. Stromfluss: Normal (Gelb) -> Kurzschluss (pulsierendes Knallrot!) -> AUS nach Kontaktabriss!
        surge = kit.smoothstep(f_s6_kurz, f_s6_kurz + 18, f)
        contact_open_t = kit.ease_out_back(f_s9_reis - 12, f_s9_reis + 10, f)
        pulse_red = 0.82 + 0.30 * sin(f * 0.55)

        flow_spd = 0.05 + 0.16 * surge
        kit.update_flow(mats["current_in"], f, speed=flow_spd, axis=2)
        kit.update_flow(mats["current_out"], f, speed=flow_spd, axis=2)

        col_a = (0.95 + 0.05 * surge, 0.78 - 0.68 * surge, 0.10 - 0.06 * surge)
        col_b = (1.0, 0.95 - 0.65 * surge, 0.45 - 0.35 * surge)
        in_str = (3.6 + 3.2 * surge * pulse_red) * (1.0 - 0.80 * kit.smoothstep(f_s10_erl - 10, f_s10_erl + 8, f))
        out_str = (3.6 + 3.4 * surge * pulse_red) * (1.0 - kit.smoothstep(f_s9_reis - 4, f_s9_reis + 8, f))
        # Nur im Schnitt sichtbar (damit vorne nichts durchs Gehäuse scheint)
        vis_flow = kit.smoothstep(0.15, 0.6, cover_open)
        set_flow_color(mats["current_in"], col_a, col_b, in_str * vis_flow)
        set_flow_color(mats["current_out"], col_a, col_b, out_str * vis_flow)
        for k_obj in ("flow_in", "flow_mid", "flow_top"):
            objs[k_obj].hide_render = vis_flow < 0.05

        # Kupferspule glüht bei Kurzschluss leicht rötlich-warm auf
        coil_glow = surge * (1.0 - kit.smoothstep(f_s9_reis, f_s9_reis + 25, f))
        set_emission(mats["copper_coil"], 1.4 * coil_glow, (0.95, 0.42 - 0.15 * coil_glow, 0.14))

        # 5. Cyan-Magnetfeld um die Kupferspule (S7–S8)
        mag_vis = kit.smoothstep(f_s7_mag - 18, f_s7_mag + 12, f) * (1.0 - kit.smoothstep(f_s9_reis, f_s9_reis + 22, f))
        for r_obj, idx in objs["mag_rings"]:
            s_ring = mag_vis * (0.92 + 0.16 * sin(f * 0.28 + idx * 0.9))
            r_obj.scale = (s_ring, s_ring, s_ring)

        # 6. Stahl-Schlaganker schießt aus der Spule nach vorn (+Y) und stößt die Klinke auf!
        plunge_t = kit.ease_out_back(f_s8_bolz, f_s8_bolz + 18, f)
        objs["plunger"].location = (0.0, -0.04 + 0.14 * plunge_t, 0.18)
        latch_hit = kit.ease_out_back(f_s8_ank, f_s8_ank + 16, f)
        objs["latch_pivot"].rotation_euler = (radians(34.0 * latch_hit), 0.0, 0.0)

        # 7. Beweglicher Kupfer-Kontaktarm reißt weit nach hinten (-Y, 46°) auf!
        objs["contact_pivot"].rotation_euler = (radians(-46.0 * contact_open_t), 0.0, 0.0)

        # 8. Heißer 3D-Lichtbogen: entsteht am Kontaktspalt -> wandert in die 9 Löschbleche -> zerteilt -> erlischt!
        arc_born = kit.smoothstep(f_s10_bog - 12, f_s10_bog + 4, f)
        arc_travel = kit.ease_in_out_cubic(f_s10_ble - 28, f_s10_ble + 6, f)
        arc_die_main = 1.0 - kit.smoothstep(f_s10_zer - 12, f_s10_zer + 10, f)
        main_strength = arc_born * arc_die_main

        for seg, idx in objs["arc_main"]:
            u = idx / 6.0
            # Basislinie zwischen beweglichem und festem Kontakt, wandert nach -Y in die Löschkammer
            y_start = 0.06 - 0.18 * arc_travel
            y_end = 0.18 - 0.26 * arc_travel
            ay = y_start + (y_end - y_start) * u + 0.018 * sin(f * 1.4 + idx * 2.1)
            az = -0.19 - 0.08 * u + 0.022 * cos(f * 1.7 + idx * 1.8) - 0.12 * arc_travel
            ax = 0.015 * sin(f * 1.9 + idx * 2.7)
            seg.location = (ax, ay, az)
            sc = main_strength * (0.75 + 0.45 * sin(f * 0.9 + idx))
            seg.scale = (sc, sc, sc)

        # 8 Teillichtbögen zwischen den 9 Löschblechen: leuchten hell auf, kühlen ab & erlöschen bei f_s10_erl!
        split_on = kit.smoothstep(f_s10_ble - 8, f_s10_zer + 6, f)
        split_off = 1.0 - kit.smoothstep(f_s10_erl - 18, f_s10_erl + 4, f)
        split_vis = split_on * split_off
        # Farbwechsel beim Abkühlen: weiß-cyan -> tiefblau/violett -> aus
        cool_t = kit.smoothstep(f_s10_zer + 8, f_s10_erl, f)
        set_emission(mats["arc_split"], 8.5 * split_vis, (0.45 - 0.25 * cool_t, 0.90 - 0.65 * cool_t, 1.0))
        for sp, idx in objs["arc_splits"]:
            flick = 0.78 + 0.25 * sin(f * 1.3 + idx * 1.5)
            s_val = split_vis * flick
            sp.scale = (s_val, s_val, s_val)

        # Kurzer Funke beim Kontaktabriss
        kit.animate_sparks(objs["sparks"], f, f_s10_bog - 8, 18, spread=0.26, gravity=0.14)

    test_frames = (40, f_s3_snap + 20, f_s5 + 45, f_s7_mag + 18, f_s8_ank + 24, f_s10_bog + 15, f_s10_zer + 10, f_s11 + 85)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
