"""3D-CAD-Szene für den ~33-Sekunden-Short: Druckkugelschreiber (Klick-Mechanik).

Realistische Schreibtisch-Umgebung + CAD-Profile (Metallclip, Spiralfeder,
Drücker, schräg verzahntes Sperrrad, tiefe/flache Führungsnuten im Schnitt).

Aufruf:
  blender --background --python scene.py -- --test --out /Volumes/T7/Technik-Ausgaben/kugelschreiber-35s/test_stills
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/kugelschreiber-35s/frames_final
"""

import json
import sys
from math import cos, pi, radians, sin

import bpy

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 990  # 33.0 s (Voiceover 32.11 s)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/kugelschreiber/35-sekunden/audio/captions.json"


def parse_cli():
    out_dir = "/Volumes/T7/Technik-Ausgaben/kugelschreiber-35s/frames_final"
    if "--out" in sys.argv:
        idx = sys.argv.index("--out")
        if idx + 1 < len(sys.argv):
            out_dir = sys.argv[idx + 1]
    return out_dir


def add_cone(name: str, loc, r1: float, r2: float, h: float, mat, rot=(0, 0, 0), segs: int = 36, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_desk(mats):
    root = bpy.data.objects.new("DeskWorld", None)
    bpy.context.collection.objects.link(root)

    # Warmer Eichen-Schreibtisch (z = 0)
    kit.add_box("DeskTop", (0.0, 0.0, -0.14), (8.0, 5.0, 0.28), mats["oak"], bevel=0.02, parent=root)
    # Dunkle Studio-/Zimmerwand hinten
    kit.add_box("RoomWall", (0.0, -2.2, 2.2), (9.0, 0.1, 5.0), mats["wall_bg"], parent=root)

    # Echter weißer Notizblock mit Spirale/Kopfstreifen unter dem Kugelschreiber
    kit.add_box("NotepadBase", (-0.15, 0.0, 0.022), (1.75, 2.25, 0.044), mats["paper"], bevel=0.008, rot=(0, 0, radians(6)), parent=root)
    kit.add_box("NotepadHeader", (-0.23, 0.96, 0.046), (1.75, 0.24, 0.008), mats["pen_blue"], bevel=0.003, rot=(0, 0, radians(6)), parent=root)
    # Feine Schreiblinien auf dem Block
    for i in range(7):
        ly = 0.65 - i * 0.22
        kit.add_box(f"PadLine_{i}", (-0.15 + ly * sin(radians(-6)), ly, 0.045), (1.50, 0.008, 0.002), mats["line_grey"], rot=(0, 0, radians(6)), parent=root)

    # Kaffeetasse rechts hinten (echtes Schreibtisch-Ambiente)
    kit.add_cyl("CoffeeMug", (1.42, -0.75, 0.26), 0.24, 0.52, mats["ceramic"], segs=32, parent=root)
    kit.add_cyl("CoffeeInside", (1.42, -0.75, 0.48), 0.21, 0.02, mats["coffee"], segs=24, parent=root)
    kit.add_torus("MugHandle", (1.66, -0.75, 0.27), 0.12, 0.028, mats["ceramic"], rot=(pi / 2, 0, 0), parent=root)

    return root


def build_pen(mats):
    objs = {}
    # Kugelschreiber-Root schwebt leicht geneigt über dem Notizblock (Spitze unten bei z = 0.20)
    pen = bpy.data.objects.new("BallpointPen", None)
    pen.location = (0.0, 0.0, 0.22)
    pen.rotation_euler = (0.0, radians(-10.0), 0.0)
    bpy.context.collection.objects.link(pen)

    # --- 1. UNTERE SCHREIBSPITZE (hintere Hälfte bleibt stehen, vordere Schale öffnet im Schnitt!) ---
    add_cone("TipConeBack", (0.0, -0.055, 0.22), 0.025, 0.095, 0.44, mats["chrome_back"], parent=pen)
    kit.add_box("TipCollarBack", (0.0, -0.08, 0.45), (0.24, 0.05, 0.04), mats["chrome_back"], bevel=0.006, parent=pen)

    # --- 2. GRIFFZONE (offene hintere C-Schale, damit die Spiralfeder komplett sichtbar wird!) ---
    kit.add_box("GripBackWall", (0.0, -0.105, 0.78), (0.24, 0.035, 0.62), mats["grip_dark"], bevel=0.01, parent=pen)
    kit.add_box("GripSideL", (-0.115, -0.03, 0.78), (0.03, 0.16, 0.62), mats["grip_dark"], bevel=0.008, parent=pen)
    kit.add_box("GripSideR", (0.115, -0.03, 0.78), (0.03, 0.16, 0.62), mats["grip_dark"], bevel=0.008, parent=pen)

    # --- 3. HAUPTSCHAFT (hinterer Halbzylinder bei y=-0.09 als echte C-Schale, vorne komplett offen!) ---
    # Extrudiertes U-/C-Profil in X-Y (entlang Z extrudiert) wäre am saubersten; hier 3-teilige Rückwand:
    kit.add_box("BarrelBackWall", (0.0, -0.11, 1.82), (0.26, 0.04, 1.48), mats["pen_blue"], bevel=0.012, parent=pen)
    kit.add_box("BarrelSideL", (-0.125, -0.03, 1.82), (0.035, 0.18, 1.48), mats["pen_blue"], bevel=0.008, parent=pen)
    kit.add_box("BarrelSideR", (0.125, -0.03, 1.82), (0.035, 0.18, 1.48), mats["pen_blue"], bevel=0.008, parent=pen)
    kit.add_box("InnerHousing", (0.0, -0.075, 1.86), (0.21, 0.03, 1.38), mats["chamber_dark"], bevel=0.006, parent=pen)

    # Abnehmbare vordere Komplett-Schale (Spitze + Griff + blauer Schaft – gleitet in S2 komplett weg!)
    cover = bpy.data.objects.new("BarrelCover", None)
    cover.location = (0, 0, 0)
    bpy.context.collection.objects.link(cover)
    cover.parent = pen
    add_cone("TipConeFront", (0.0, 0.0, 0.22), 0.034, 0.138, 0.44, mats["chrome_cover"], parent=cover)
    kit.add_cyl("TipCollarFront", (0.0, 0.0, 0.45), 0.142, 0.04, mats["chrome_cover"], segs=36, parent=cover)
    kit.add_cyl("GripCore", (0.0, 0.0, 0.78), 0.134, 0.62, mats["grip_cover"], segs=36, parent=cover)
    for i in range(6):
        kit.add_torus(f"GripRing_{i}", (0.0, 0.0, 0.55 + i * 0.085), 0.135, 0.012, mats["grip_cover"], parent=cover)
    kit.add_cyl("BarrelFront", (0.0, 0.0, 1.82), 0.142, 1.48, mats["pen_blue_cover"], segs=36, parent=cover)
    kit.add_cyl("TopRing", (0.0, 0.0, 2.54), 0.145, 0.045, mats["chrome_cover"], segs=36, parent=cover)
    objs["cover"] = cover

    # Echter Metall-Taschenclip rechts am Schaft (CAD-Profil, verdeckt das Innenleben im Schnitt nicht!)
    clip_yz = [(0.11, 2.48), (0.24, 2.44), (0.24, 1.72), (0.17, 1.66), (0.17, 1.74), (0.20, 1.76), (0.20, 2.38), (0.11, 2.40)]
    clip_obj = kit.add_extruded_profile("PocketClip", clip_yz, 0.07, 0.0, mats["chrome"], bevel=0.005, parent=pen)
    clip_obj.rotation_euler = (pi / 2.0, 0.0, 0.0)
    clip_obj.location = (0.02, 0.0, 0.0)

    # --- 4. DIE MINE (fährt zwischen 0.0 und -0.18 in Z aus/ein!) ---
    refill = bpy.data.objects.new("Refill", None)
    refill.location = (0, 0, 0)
    bpy.context.collection.objects.link(refill)
    refill.parent = pen
    kit.add_cyl("RefillTube", (0.0, 0.02, 1.15), 0.036, 1.56, mats["refill_plastic"], segs=24, parent=refill)
    kit.add_cyl("RefillInk", (0.0, 0.02, 1.05), 0.026, 1.25, mats["ink_blue"], segs=20, parent=refill)
    # Messing-Schreibspitze + kleine Kugel unten
    add_cone("RefillBrassTip", (0.0, 0.02, 0.25), 0.010, 0.036, 0.26, mats["brass"], parent=refill)
    kit.add_sphere("RefillBall", (0.0, 0.02, 0.115), 0.011, mats["chrome"], segs=12, rings=8, parent=refill)
    # Feder-Anschlagflügel an der Mine (auf Höhe z = 0.72)
    kit.add_cyl("RefillStop", (0.0, 0.02, 0.72), 0.068, 0.035, mats["brass"], segs=24, parent=refill)
    objs["refill"] = refill

    # --- 5. ECHTE GEWICKELTE SPIRALFEDER (unten zwischen z = 0.25 und RefillStop z = 0.70!) ---
    spring_root = bpy.data.objects.new("SpringRoot", None)
    spring_root.location = (0.0, 0.02, 0.26)
    bpy.context.collection.objects.link(spring_root)
    spring_root.parent = pen
    kit.add_helix_spring("ReturnSpring", (0, 0, 0.0), (0, 0, 0.44), 0.056, 0.009, 10.0, mats["chrome"], parent=spring_root)
    objs["spring_root"] = spring_root

    # --- 6. FÜHRUNGSNUTEN & FLACHE RASTSTEGE IM GEHÄUSE (z = 1.92 .. 2.34) ---
    # 4 cyan-umrandete Längsrippen im Inneren: dazwischen tiefe Nuten und auf halber Höhe die flachen Stege!
    for idx, x_rib in enumerate((-0.075, -0.025, 0.025, 0.075)):
        # Tiefe Führungsrippe an der Innenwand (hinter den Zähnen, damit Mechanik frei sichtbar bleibt!)
        kit.add_box(f"GuideRib_{idx}", (x_rib, -0.035, 2.22), (0.018, 0.055, 0.28), mats["guide_cyan"], bevel=0.003, parent=pen)
        # Flacher Raststeg (Genau hier bleibt das Drehrad beim 1. Klick hängen!)
        kit.add_box(f"RestStop_{idx}", (x_rib + 0.024, -0.025, 2.13), (0.022, 0.055, 0.045), mats["stop_orange"], bevel=0.003, parent=pen)

    # --- 7. DAS DREHRAD / SPERRRAD (GOLD/MESSING, dreht sich um Z-Achse & wandert hoch/runter!) ---
    cam_rotator = bpy.data.objects.new("CamRotator", None)
    cam_rotator.location = (0.0, 0.02, 2.18)
    bpy.context.collection.objects.link(cam_rotator)
    cam_rotator.parent = pen
    kit.add_cyl("CamCore", (0, 0, 0), 0.068, 0.24, mats["brass"], segs=24, parent=cam_rotator)
    # 4 markante schräge Sperrflügel außen am Drehrad
    for i in range(4):
        ang = i * pi / 2.0
        fx, fy = cos(ang) * 0.076, sin(ang) * 0.076
        kit.add_box(f"CamTooth_{i}", (fx, fy, 0.04), (0.024, 0.024, 0.14), mats["gold_glow"], bevel=0.004, rot=(0, 0, ang), parent=cam_rotator)
    objs["cam_rotator"] = cam_rotator

    # --- 8. DER DRÜCKER / PLUNGER (oben, Chrom, mit Sägezähnen unten) ---
    plunger = bpy.data.objects.new("Plunger", None)
    plunger.location = (0.0, 0.02, 2.52)
    bpy.context.collection.objects.link(plunger)
    plunger.parent = pen
    kit.add_cyl("PlungerButton", (0, 0, 0.24), 0.105, 0.34, mats["chrome"], segs=32, parent=plunger)
    kit.add_cyl("PlungerShaft", (0, 0, -0.02), 0.072, 0.26, mats["steel"], segs=24, parent=plunger)
    for i in range(4):
        ang = i * pi / 2.0 + pi / 4.0
        kit.add_box(f"PlungerTooth_{i}", (cos(ang) * 0.068, sin(ang) * 0.068, -0.17), (0.022, 0.022, 0.09), mats["chrome"], bevel=0.003, parent=plunger)
    objs["plunger"] = plunger

    return pen, objs


def main():
    out_dir = parse_cli()
    cues = kit.load_cues(CAPTIONS_PATH, {
        "demo1": "ersten",
        "demo2": "zweiten",
        "cut": "schauen",
        "spring": "spiralfeder",
        "parts": "greifen",
        "cam": "drehrad",
        "grooves": "führungsnuten",
        "click1": "schiebt",
        "rel1": "loslässt",
        "rest": "stegen",
        "click2": "zweiten",
        "nut": "tiefe",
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

    kit.add_light("DeskKey", "AREA", (2.0, 2.8, 3.2), 250, (1.0, 0.91, 0.78), size=2.4, rot=(0.95, 0.15, 2.4))
    kit.add_light("DeskFill", "AREA", (-2.2, 2.2, 2.0), 125, (0.74, 0.88, 1.0), size=2.6, rot=(1.05, 0.0, -2.2))
    kit.add_light("BackRim", "AREA", (0.5, -1.2, 2.6), 115, (1.0, 0.84, 0.62), size=1.8, rot=(-0.85, 0.0, 0.3))

    cam, target = kit.setup_camera(scene, lens=44.0, dof=True, fstop=4.0)

    mats = {
        "oak": kit.make_mat("OakDesk", (0.24, 0.14, 0.07), 0.0, 0.40, bump_scale=22.0, bump_strength=0.04),
        "wall_bg": kit.make_mat("WallBg", (0.12, 0.14, 0.17), 0.0, 0.80),
        "paper": kit.make_mat("Paper", (0.92, 0.90, 0.85), 0.0, 0.70),
        "line_grey": kit.make_mat("LineGrey", (0.58, 0.64, 0.72), 0.0, 0.60),
        "ceramic": kit.make_mat("Ceramic", (0.86, 0.84, 0.78), 0.04, 0.22),
        "coffee": kit.make_mat("Coffee", (0.14, 0.07, 0.03), 0.0, 0.08),
        "chrome": kit.make_mat("Chrome", (0.88, 0.91, 0.95), 0.96, 0.14),
        "chrome_back": kit.make_mat("ChromeBack", (0.76, 0.80, 0.86), 0.94, 0.18),
        "chrome_cover": kit.make_mat("ChromeCover", (0.88, 0.91, 0.95), 0.96, 0.14, alpha=1.0),
        "steel": kit.make_mat("Steel", (0.68, 0.74, 0.80), 0.92, 0.20),
        "brass": kit.make_mat("Brass", (0.88, 0.66, 0.18), 0.92, 0.20),
        "gold_glow": kit.make_mat("GoldGlow", (1.0, 0.72, 0.16), 0.70, 0.22, emission=0.8),
        "grip_dark": kit.make_mat("GripDark", (0.08, 0.09, 0.11), 0.05, 0.62),
        "grip_cover": kit.make_mat("GripCover", (0.08, 0.09, 0.11), 0.05, 0.62, alpha=1.0),
        "pen_blue": kit.make_mat("PenBlue", (0.07, 0.24, 0.56), 0.45, 0.22),
        "pen_blue_cover": kit.make_mat("PenBlueCover", (0.07, 0.24, 0.56), 0.45, 0.22, alpha=1.0),
        "chamber_dark": kit.make_mat("ChamberDark", (0.04, 0.05, 0.07), 0.12, 0.48),
        "refill_plastic": kit.make_mat("RefillPlastic", (0.78, 0.86, 0.94), 0.05, 0.12, alpha=0.45),
        "ink_blue": kit.make_mat("InkBlue", (0.05, 0.18, 0.62), 0.0, 0.20),
        "guide_cyan": kit.make_mat("GuideCyan", (0.10, 0.78, 0.96), 0.10, 0.25, emission=1.2),
        "stop_orange": kit.make_mat("StopOrange", (1.0, 0.48, 0.08), 0.10, 0.25, emission=1.6),
    }

    build_desk(mats)
    _, objs = build_pen(mats)

    f_cut = cues["cut"]["frame"]           # ~164
    f_spring = cues["spring"]["frame"]     # ~240
    f_parts = cues["parts"]["frame"]       # ~317
    f_click1 = cues["click1"]["frame"]     # ~528
    f_rel1 = cues["rel1"]["frame"]         # ~609
    f_rest = cues["rest"]["frame"]         # ~714
    f_click2 = 792                         # 26.40 s ("Beim zweiten Klick ...")
    f_nut = cues["nut"]["frame"]           # ~890

    # Durchgehende, fließende Kamerafahrt (Notizblock -> Spiralfeder -> Klickwerk -> Rückzug!)
    shots = [
        (0, 1, (0.45, 4.10, 1.75), (-0.15, 0.0, 1.30)),           # S1: Schreibtisch-Totale mit Notizblock & Kugelschreiber
        (35, 95, (0.35, 3.15, 1.35), (-0.12, 0.0, 1.05)),         # S1: Näher bei Demo-Klicks
        (f_cut, 55, (0.18, 0.92, 0.72), (-0.11, 0.0, 0.66)),      # S2: Makro direkt auf die Spiralfeder unten!
        (f_spring + 35, 58, (0.22, 0.85, 2.36), (-0.39, 0.0, 2.30)), # S3: Makro-Hochfahrt ins Klick-Werk (Drücker, Drehrad, Nuten)
        (f_parts, 85, (0.38, 0.82, 2.32), (-0.39, 0.0, 2.28)),    # S3->S4: Leichte Umkreisung für 3D-Tiefe der Zähne
        (f_click1, 130, (0.26, 0.84, 2.28), (-0.38, 0.0, 2.24)),  # S4: Klick 1 + Einrasten am Steg
        (f_click2 + 35, 95, (0.48, 4.00, 1.70), (-0.14, 0.0, 1.25)), # S5: Rückzug auf den Schreibtisch
    ]

    def set_alpha(mat, alpha: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Alpha"].default_value = alpha

    def apply_frame(f: int):
        kit.cam_shots(cam, target, f, shots, drift=0.008)

        # 1. Vordere Schaft-, Griff- & Spitzen-Schale gleitet ab f_cut nach vorne-links weg!
        cut_open = kit.ease_in_out_cubic(f_cut, f_cut + 28, f) * (1.0 - kit.ease_in_out_cubic(f_nut + 10, TOTAL_FRAMES - 15, f))
        objs["cover"].location = (-0.35 * cut_open, 0.85 * cut_open, 0.0)
        al = 1.0 - kit.smoothstep(0.10, 0.65, cut_open)
        set_alpha(mats["pen_blue_cover"], al)
        set_alpha(mats["chrome_cover"], al)
        set_alpha(mats["grip_cover"], al)
        objs["cover"].hide_render = cut_open > 0.68

        # 2. Mechanik-Zyklen:
        #    - Demo im Intro: Klick 1 bei f=42..65, Klick 2 bei f=118..140
        #    - Erklärung im Schnitt: Klick 1 bei f_click1 (528), Loslassen f_rel1 (609), Klick 2 bei f_click2 (820), Loslassen f_nut (890)
        demo_push1 = kit.pulse(f, 38, 26)
        demo_latch = kit.smoothstep(48, 56, f) * (1.0 - kit.smoothstep(126, 136, f))
        demo_push2 = kit.pulse(f, 115, 24)

        push1 = kit.pulse(f, f_click1 - 5, 85)
        latch1 = kit.smoothstep(f_click1 + 35, f_rel1 + 15, f) * (1.0 - kit.smoothstep(f_nut - 10, f_nut + 14, f))
        push2 = kit.pulse(f, f_click2 + 25, 75)

        plunger_press = max(demo_push1, demo_push2, push1, push2)
        mine_out = max(demo_latch, latch1, 0.95 * max(push1, push2))

        # Drücker drückt bis -0.22 nach unten, schnellt beim Loslassen auf 0 (oder -0.05 im eingerasteten Zustand)
        plunger_z = 2.52 - 0.22 * plunger_press - 0.04 * mine_out
        objs["plunger"].location = (0.0, 0.02, plunger_z)

        # Drehrad: wandert beim Drücken mit runter (-0.22), rastet beim Loslassen auf -0.13 (flacher Steg!) und dreht sich je +45°!
        rot_1 = kit.ease_out_back(f_rel1 - 12, f_rel1 + 18, f) * radians(45.0)
        rot_2 = kit.ease_out_back(f_nut - 14, f_nut + 16, f) * radians(45.0)
        cam_z = 2.18 - 0.22 * plunger_press - 0.13 * mine_out
        objs["cam_rotator"].location = (0.0, 0.02, cam_z)
        objs["cam_rotator"].rotation_euler = (0.0, 0.0, rot_1 + rot_2)

        # Mine fährt unten sichtbar bis -0.17 heraus, Feder staucht sich von 1.0 auf 0.62!
        mine_drop = 0.17 * max(mine_out, plunger_press)
        objs["refill"].location = (0.0, 0.0, -mine_drop)
        objs["spring_root"].scale = (1.0, 1.0, 1.0 - 0.38 * (mine_drop / 0.17))

    test_frames = (25, 80, f_spring + 15, f_parts + 30, f_click1 + 40, f_rest + 10, f_nut + 25)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
