"""3D-Technik-Short: Warum blockiert dein Sicherheitsgurt genau beim Unfall?
Mix-Welt: Reale Auto-Innenraum-Szene (B-Säule + Gurt) -> Studio-Schwarz Explosionsansicht -> Rückschnitt.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit
import parts


def add_ratchet_gear(name: str, loc, outer_r: float, inner_r: float, width: float, teeth: int, mat, parent=None):
    """Erstellt ein echtes Sperr-Zahnrad (Sägezahn-Ratsche) aus präzisen Vertices."""
    verts = []
    faces = []
    half_w = width * 0.5
    step = 2.0 * math.pi / teeth

    # Vorne & hinten je (2 * teeth) Randpunkte + Zentrumskranz
    ring_n = teeth * 2
    for side_y in (-half_w, half_w):
        for i in range(teeth):
            a0 = i * step
            a1 = a0 + step * 0.25  # steile Sperrflanke
            a2 = a0 + step * 0.88  # flache Rückflanke
            verts.append((inner_r * math.cos(a0), side_y, inner_r * math.sin(a0)))
            verts.append((outer_r * math.cos(a1), side_y, outer_r * math.sin(a1)))
            verts.append((inner_r * math.cos(a2), side_y, inner_r * math.sin(a2)))
    pts_per_side = teeth * 3

    # Innenbohrung (Nabe) auf beiden Seiten
    hub_r = inner_r * 0.36
    hub_start = len(verts)
    for side_y in (-half_w, half_w):
        for i in range(pts_per_side):
            ang = (i / pts_per_side) * 2.0 * math.pi
            verts.append((hub_r * math.cos(ang), side_y, hub_r * math.sin(ang)))

    # Seitenflächen & Außenkante
    for i in range(pts_per_side):
        ni = (i + 1) % pts_per_side
        # Rückseite (y = -half_w)
        faces.append((hub_start + i, hub_start + ni, ni, i))
        # Vorderseite (y = +half_w)
        f0 = pts_per_side + i
        f1 = pts_per_side + ni
        h0 = hub_start + pts_per_side + i
        h1 = hub_start + pts_per_side + ni
        faces.append((f0, f1, h1, h0))
        # Außenmantel (Zahnflanken)
        faces.append((i, ni, f1, f0))
        # Innenmantel (Bohrung)
        faces.append((hub_start + ni, hub_start + i, h0, h1))

    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_spiral_spring(name: str, loc, r_start: float, r_end: float, turns: float, mat, parent=None):
    """Feine gewundene Spiral-Rückholfeder."""
    pts = []
    steps = int(turns * 28)
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi
        r = r_start + (r_end - r_start) * t
        pts.append((r * math.cos(ang), 0.0, r * math.sin(ang)))
    return kit.add_curve_tube(name, pts, 0.0055, mat, parent=parent)


def build_car_environment(m: dict):
    """Räumliche Auto-Innenraum-Szene: B-Säule, Autositz-Schulter, Türdichtung und Umlenkbeschlag."""
    env = bpy.data.objects.new("CarEnvironment", None)
    bpy.context.collection.objects.link(env)

    seat_mat = kit.make_pbr_mat("CarSeatFabric", "bi_stretch", scale=4.5, tint=(0.24, 0.27, 0.32), metallic=0.0, roughness_mul=1.1, normal_strength=0.65)
    trim_mat = kit.make_mat("BSaeuleTrim", (0.17, 0.18, 0.21), 0.05, 0.45, bump_scale=18.0, bump_strength=0.015)
    rubber_mat = kit.make_mat("DoorSeal", (0.04, 0.045, 0.055), 0.0, 0.65)

    # Rückwand / Türbereich (dezent räumlich)
    kit.add_box("Car_DoorPanel", (0.35, -0.35, 0.1), (1.8, 0.08, 2.2), rubber_mat, parent=env)
    # B-Säule rechts hinter der Gurtrolle
    kit.add_box("Car_BSaeule_Back", (0.0, -0.14, 0.25), (0.32, 0.08, 1.55), trim_mat, bevel=0.018, parent=env)
    # B-Säulen-Verkleidung vorne (wird beim Übergang ausgeblendet)
    cover = kit.add_box("Car_BSaeule_Cover", (0.0, 0.13, 0.22), (0.28, 0.03, 1.45), trim_mat, bevel=0.012, parent=env)
    # Gurt-Auslassschlitz oben an der Verkleidung
    kit.add_box("Car_BeltSlot", (0.0, 0.148, 0.56), (0.11, 0.012, 0.035), m["dark"], bevel=0.004, parent=cover)

    # Autositz-Schulter & Kopfstütze links im Bild (weich geschwungen, rauschfrei)
    seat = kit.add_box("Car_SeatBack", (-0.48, 0.02, 0.02), (0.42, 0.20, 0.95), seat_mat, bevel=0.075, rot=(0.0, 0.08, 0.12), parent=env)
    bpy.ops.object.shade_smooth()
    head = kit.add_box("Car_Headrest", (-0.44, 0.05, 0.66), (0.24, 0.14, 0.26), seat_mat, bevel=0.055, rot=(0.0, 0.05, 0.12), parent=env)
    bpy.ops.object.shade_smooth()

    # Ergonomisches Gurtschloss mit rotem PRESS-Taster und Metall-Steckzunge
    parts.add_ergo_buckle("Car_Buckle", (-0.27, 0.165, -0.16), (0.12, -0.32, 0.0), m, parent=env)

    # Verchromter Umlenkbeschlag oben an der B-Säule + Innensechskant-Schraube
    kit.add_box("Car_AnchorPlate", (0.0, 0.09, 0.68), (0.13, 0.025, 0.07), m["chrome"], bevel=0.008, parent=env)
    parts.add_hex_bolt("Car_AnchorBolt", (0.0, 0.108, 0.685), 0.018, m["steel"], rot=(-math.pi / 2, 0, 0), parent=env)

    return env, cover


def build_retractor(m: dict):
    """Detailreicher Gurtaufroller: Spule, Gurtband, Spiralfeder, Sperrzahnrad, Schwungscheibe & Stahlkugel-Sensor."""
    root = bpy.data.objects.new("Retractor", None)
    bpy.context.collection.objects.link(root)

    belt_mat = kit.make_pbr_mat("SeatbeltWebbing", "bi_stretch", scale=9.0, tint=(0.06, 0.07, 0.09), metallic=0.02, roughness_mul=0.85, normal_strength=0.85)
    pawl_mat = kit.make_mat("PawlBrass", (0.88, 0.64, 0.16), 0.90, 0.20)
    sensor_housing = kit.make_mat("SensorHousing", (0.12, 0.15, 0.20), 0.25, 0.30)
    flywheel_mat = kit.make_mat("FlywheelCyan", (0.14, 0.66, 0.72), 0.84, 0.20)

    # U-förmiger Stahlrahmen des Aufrollers + Innensechskantschrauben
    frame_grp = bpy.data.objects.new("Retractor_Frame", None)
    bpy.context.collection.objects.link(frame_grp)
    frame_grp.parent = root
    kit.add_box("Frame_Back", (0.0, -0.07, 0.0), (0.18, 0.018, 0.22), m["steel"], bevel=0.005, parent=frame_grp)
    kit.add_box("Frame_SideL", (-0.082, 0.0, 0.0), (0.016, 0.15, 0.18), m["steel"], bevel=0.004, parent=frame_grp)
    kit.add_box("Frame_SideR", (0.082, 0.0, 0.0), (0.016, 0.15, 0.18), m["steel"], bevel=0.004, parent=frame_grp)
    parts.add_hex_bolt("Frame_Bolt1", (-0.065, -0.060, 0.085), 0.011, m["chrome"], rot=(-math.pi / 2, 0, 0), parent=frame_grp)
    parts.add_hex_bolt("Frame_Bolt2", (0.065, -0.060, 0.085), 0.011, m["chrome"], rot=(-math.pi / 2, 0, 0), parent=frame_grp)

    # Explosions-Gehäusedeckel links & rechts (fahren auf X-Achse auseinander)
    cap_l = kit.add_cyl("Cap_Left", (-0.11, 0.0, 0.0), 0.085, 0.025, m["dark"], rot=(0, math.pi / 2, 0), segs=32, parent=root)
    cap_r = kit.add_cyl("Cap_Right", (0.11, 0.0, 0.0), 0.095, 0.032, m["dark"], rot=(0, math.pi / 2, 0), segs=32, parent=root)

    # Hauptwelle + Gurtrolle (dreht um X-Achse!)
    spool = bpy.data.objects.new("Spool_Assembly", None)
    bpy.context.collection.objects.link(spool)
    spool.parent = root
    kit.add_cyl("Spool_Axle", (0.0, 0.0, 0.0), 0.018, 0.23, m["chrome"], rot=(0, math.pi / 2, 0), segs=24, parent=spool)
    kit.add_cyl("Spool_Roll", (0.0, 0.0, 0.0), 0.056, 0.125, belt_mat, rot=(0, math.pi / 2, 0), segs=36, parent=spool)

    # Großes Sägezahn-Sperrrad auf der rechten Seite der Welle
    gear = add_ratchet_gear(
        "Ratchet_Gear",
        (0.098, 0.0, 0.0),
        outer_r=0.082,
        inner_r=0.064,
        width=0.016,
        teeth=18,
        mat=m["chrome"],
        parent=spool,
    )
    # Orientierung des Zahnrads korrigieren (Rotationsachse = X)
    gear.rotation_euler = (0, 0, math.pi / 2)

    # Spiral-Rückholfeder links
    spring_grp = bpy.data.objects.new("Spiral_Spring", None)
    bpy.context.collection.objects.link(spring_grp)
    spring_grp.parent = root
    spring_grp.location = (-0.10, 0.0, 0.0)
    spring_grp.rotation_euler = (0, 0, math.pi / 2)
    add_spiral_spring("Spring_Coil", (0, 0, 0), 0.018, 0.068, 4.5, m["copper"], parent=spring_grp)

    # Mechanismus 1: Trägheits-Schwungscheibe (nah am Sperrrad, mit sichtbarer Mitnehmer-Klaue)
    flywheel = bpy.data.objects.new("Flywheel_Inertia", None)
    bpy.context.collection.objects.link(flywheel)
    flywheel.parent = root
    flywheel.location = (0.118, 0.0, 0.0)
    kit.add_cyl("Flywheel_Disc", (0, 0, 0), 0.056, 0.014, flywheel_mat, rot=(0, math.pi / 2, 0), segs=32, parent=flywheel)
    # Exzentrischer Nocken + Verbindungsstift Richtung Sperrklinke
    kit.add_box("Flywheel_Cam", (0.0, 0.036, 0.036), (0.016, 0.026, 0.026), m["gold"], bevel=0.002, parent=flywheel)
    kit.add_cyl("Flywheel_Pin", (-0.012, 0.042, 0.042), 0.006, 0.028, m["gold"], rot=(0, math.pi / 2, 0), segs=16, parent=flywheel)

    # Gebogene Haken-Sperrklinke 1 (oben am Zahnrad mit sichtbarem Drehbolzen am Rahmen)
    pawl_top = parts.add_curved_pawl("Pawl_Top", (0.098, 0.072, 0.078), pawl_mat, m["chrome"], parent=root)

    # Mechanismus 2: Crash-Sensor (Schwere Stahlkugel in Mulde + konturierter Kipphebel unten)
    sensor_grp = bpy.data.objects.new("Crash_Sensor", None)
    bpy.context.collection.objects.link(sensor_grp)
    sensor_grp.parent = root
    sensor_grp.location = (0.098, 0.0, -0.118)

    # Schale / Käfig für die Kugel (halboffen, damit man sie sieht!)
    kit.add_box("Sensor_CupBase", (0.0, 0.0, -0.028), (0.055, 0.075, 0.012), sensor_housing, bevel=0.003, parent=sensor_grp)
    kit.add_box("Sensor_RampFront", (0.0, 0.032, -0.014), (0.055, 0.014, 0.026), sensor_housing, bevel=0.002, rot=(0.45, 0, 0), parent=sensor_grp)
    kit.add_box("Sensor_RampBack", (0.0, -0.032, -0.014), (0.055, 0.014, 0.026), sensor_housing, bevel=0.002, rot=(-0.45, 0, 0), parent=sensor_grp)

    # Schwere Stahlkugel
    ball = kit.add_sphere("Crash_Ball", (0.0, 0.0, 0.0), 0.022, m["chrome"], segs=28, rings=18, parent=sensor_grp)

    # Konturierter Kipphebel über der Kugel mit Lager-Bolzen
    lever = parts.add_contoured_lever("Crash_Lever", (0.0, -0.028, 0.028), m["orange"], m["gold"], m["chrome"], parent=sensor_grp)

    # Gurtband nach oben durch den Umlenkbeschlag & diagonal nach vorne-unten (dezente Ziernaht)
    belt_vert = kit.add_box("Belt_Vertical", (0.0, 0.042, 0.34), (0.095, 0.006, 0.68), belt_mat, parent=root)
    belt_diag = kit.add_box("Belt_Diagonal", (-0.28, 0.25, 0.36), (0.095, 0.008, 0.88), belt_mat, rot=(0.08, 0.68, 0.0), parent=root)
    seam_mat = kit.make_mat("BeltSeam", (0.35, 0.42, 0.52), 0.1, 0.45)
    belt_stripe = kit.add_box("Belt_Stripe", (-0.28, 0.256, 0.36), (0.006, 0.002, 0.86), seam_mat, rot=(0.08, 0.68, 0.0), parent=root)

    # Kraft-/Brems-Pfeile (grün beim langsamen Ziehen entlang des Gurts, rot beim Ruck, orange beim Bremsen)
    arrow_slow = kit.add_arrow("Arrow_Slow", (-0.26, 0.30, 0.32), 0.18, 0.008, m["emerald"], rot=(0.08, -2.45, 0.0), parent=root)
    arrow_pull = kit.add_arrow("Arrow_Pull", (-0.26, 0.30, 0.32), 0.22, 0.011, m["red"], rot=(0.08, -2.45, 0.0), parent=root)
    arrow_brake = kit.add_arrow("Arrow_Brake", (0.098, -0.18, -0.05), 0.12, 0.007, m["orange"], rot=(-math.pi / 2, 0, 0), parent=root)

    return {
        "root": root,
        "frame": frame_grp,
        "cap_l": cap_l,
        "cap_r": cap_r,
        "spool": spool,
        "spring": spring_grp,
        "flywheel": flywheel,
        "pawl_top": pawl_top,
        "sensor": sensor_grp,
        "ball": ball,
        "lever": lever,
        "belt_vert": belt_vert,
        "belt_diag": belt_diag,
        "belt_stripe": belt_stripe,
        "arrow_slow": arrow_slow,
        "arrow_pull": arrow_pull,
        "arrow_brake": arrow_brake,
    }


def set_group_visible(obj, visible: bool):
    obj.hide_render = not visible
    for ch in obj.children:
        set_group_visible(ch, visible)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cues", required=True)
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--frames", default="", help="Optional: kommagetrennte Frame-Nummern für Schnellcheck")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)

    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))
    fps = 30
    total_frames = int(cues["total_frames"])

    w, h = (540, 960) if args.draft else (864, 1536)
    samples = 4 if args.draft else 16

    scene = kit.setup_scene(
        theme="black",
        width=w,
        height=h,
        fps=fps,
        frames=total_frames,
        samples=samples,
        exposure=0.10,
        bloom=not args.draft,
        denoise=True,
        softbox=True,
    )
    kit.setup_lights("night_industry")
    cam, target = kit.setup_camera(scene, lens=40.0, dof=not args.draft, fstop=2.4)
    m = kit.palette()
    # Verchromte Bauteile hochglänzend + gebürsteter PBR-Stahl für Rahmen
    m["chrome"] = kit.make_mat("ChromeStudio", (0.86, 0.90, 0.95), 0.96, 0.18)
    m["steel"] = kit.make_pbr_mat("SteelPBR", "metal_plate", scale=5.0, tint=(0.68, 0.72, 0.78), metallic=0.88, roughness_mul=0.72, normal_strength=0.55)

    # Studio-Boden tief genug für echtes Studio-Schwarz
    stage = kit.add_black_stage(z_floor=-1.25)
    car_env, b_cover = build_car_environment(m)
    ret = build_retractor(m)

    # Zeitmarken in Sekunden -> Frames
    def fr(sec: float) -> int:
        return int(round(sec * fps))

    t_slow_end = cues["slow_end"]          # Ende langsames Ziehen
    t_jerk = cues["jerk_start"]            # Ruckartiges Ziehen
    t_black = cues["black_start"]          # Wechsel auf Studio-Schwarz
    t_mech1 = cues["mech1_start"]          # Mechanismus 1: Schwungscheibe
    t_mech2 = cues["mech2_start"]          # Mechanismus 2: Stahlkugel / Bremsung
    t_outro = cues["outro_start"]          # Rückschnitt ins Auto

    # Kamera-Choreografie (Auto-Umgebung -> zentrierte Explosion auf Schwarz -> Detailblicke -> Rückschnitt)
    shots = [
        (0, 1, (-0.32, 1.48, 0.36), (-0.18, 0.06, 0.20)),                        # Start: Auto-Innenraum + rotes Gurtschloss
        (fr(t_black - 0.5), fr(1.1), (0.30, 0.92, 0.15), (0.01, 0.0, -0.02)),   # Zentrierte Explosionsansicht auf Schwarz
        (fr(t_mech1), fr(1.0), (0.40, 0.56, 0.10), (0.08, 0.0, 0.02)),          # Nah auf Zahnrad + Schwungscheibe + Sperrklinke
        (fr(t_mech2), fr(1.0), (0.36, 0.52, -0.10), (0.09, 0.0, -0.06)),        # Nah auf Stahlkugel + Kipphebel
        (fr(t_outro), fr(1.0), (-0.28, 1.42, 0.32), (-0.16, 0.06, 0.18)),       # Rückschnitt ins Auto
    ]

    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("flywheel", ret["flywheel"], (0.0, 0.0, 0.0))
    tracker.add("pawl", ret["pawl_top"], (0.0, -0.04, -0.01))
    tracker.add("ball", ret["ball"], (0.0, 0.0, 0.0))
    tracker.add("lever", ret["lever"], (0.0, 0.04, 0.01))

    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        t = f / fps

        # 1) Mix-Welt: Auto-Umgebung (Anfang & Ende) vs. Reines Studio-Schwarz (Mitte)
        in_car = (t < t_black) or (t >= t_outro)
        set_group_visible(car_env, in_car)
        set_group_visible(ret["belt_diag"], in_car)
        set_group_visible(ret["belt_stripe"], in_car)

        if in_car:
            kit.set_world_bg(scene, (0.028, 0.034, 0.048), 0.55)
            # B-Säulen-Abdeckung fährt weg vor Übergang, beim Outro wieder sauber zu
            fade = kit.smoothstep(t_black - 0.8, t_black - 0.1, t) if t < t_black else 0.0
            b_cover.location.y = 0.13 + 0.18 * fade
            b_cover.hide_render = fade > 0.85
        else:
            kit.set_world_bg(scene, (0.004, 0.006, 0.010), 0.18)

        # 2) Explosionsansicht auf Schwarz (Schwungscheibe bleibt nah am Zahnrad, Deckel fahren weit raus)
        explode = 0.0
        if t_black <= t < t_outro:
            e_in = kit.ease_out_back(t_black, t_black + 0.9, t)
            e_out = 1.0 - kit.smoothstep(t_outro - 0.6, t_outro, t)
            explode = min(e_in, e_out)

        ret["cap_l"].location.x = -0.11 - 0.16 * explode
        ret["cap_r"].location.x = 0.11 + 0.22 * explode
        ret["spring"].location.x = -0.10 - 0.07 * explode
        ret["flywheel"].location.x = 0.118 + 0.032 * explode

        # 3) Langsames Ziehen (0..t_slow_end) vs. Ruck + Blockade
        spool_rot = 0.0
        diag_slide = 0.0
        if t < t_slow_end:
            spool_rot = 1.8 * t
            diag_slide = 0.06 * math.sin(t * 1.4)
        elif t < t_black:
            # Ruckimpuls bei t_jerk -> blockiert sofort!
            jerk_p = kit.smoothstep(t_jerk, t_jerk + 0.18, t)
            spool_rot = 1.8 * t_slow_end + 0.45 * jerk_p
            diag_slide = 0.06 * math.sin(t_slow_end * 1.4) + 0.025 * jerk_p
        ret["belt_diag"].location = (-diag_slide * 0.65, 0.0, -diag_slide * 0.55)
        ret["belt_stripe"].location = (-diag_slide * 0.65, 0.0, -diag_slide * 0.55)

        # Mechanismus 1 Demo (Schwungscheibe: Drehimpuls genau bei ~14.2s -> 15.0s Schwungscheibe -> 17.7s Sperrklinke)
        pawl_top_rot = 0.0
        fly_lag = 0.0
        if t_mech1 <= t < t_mech2:
            dt = t - t_mech1
            if dt < 4.2:
                spool_rot += 1.4 * dt
            else:
                # Schneller Drehimpuls -> Schwungscheibe bleibt zurück -> Sperrklinke greift sichtbar ins Zahnrad!
                lock1 = kit.ease_out_back(t_mech1 + 4.2, t_mech1 + 5.0, t)
                spool_rot += 1.4 * 4.2 + 0.45 * lock1
                fly_lag = -0.52 * lock1
                pawl_top_rot = -0.48 * lock1

        # Mechanismus 2 Demo (Stahlkugel bei Vollbremsung: genau bei ~22.5s -> 24.7s Stahlkugel -> 26.5s Kipphebel)
        ball_y = 0.0
        ball_z = 0.0
        lever_rot = 0.0
        if t >= t_mech2:
            b_t = kit.ease_out_back(t_mech2 + 3.4, t_mech2 + 4.5, t)
            if t >= t_outro:
                b_t = 1.0
            ball_y = 0.024 * b_t
            ball_z = 0.011 * b_t
            lever_rot = 0.30 * b_t

        ret["spool"].rotation_euler.x = spool_rot
        ret["flywheel"].rotation_euler.x = spool_rot + fly_lag
        ret["pawl_top"].rotation_euler.x = pawl_top_rot
        ret["ball"].location = (0.0, ball_y, ball_z)
        ret["lever"].rotation_euler.x = lever_rot

        # 4) Kraft-Pfeile (grün beim langsamen Ziehen, rot beim Ruck, orange beim Bremsen)
        show_slow = (0.4 <= t < t_slow_end)
        show_pull = (t_jerk <= t < t_black) or (t >= t_outro)
        show_brake = (t_mech2 + 2.9 <= t < t_outro)
        set_group_visible(ret["arrow_slow"], show_slow)
        set_group_visible(ret["arrow_pull"], show_pull)
        set_group_visible(ret["arrow_brake"], show_brake)
        if show_slow:
            ret["arrow_slow"].location.x = -0.34 - 0.04 * (t / max(0.1, t_slow_end))
        if show_pull:
            ret["arrow_pull"].location.x = -0.34 - 0.05 * math.sin((t - t_jerk) * 6.0)
        if show_brake:
            ret["arrow_brake"].location.y = -0.18 + 0.025 * math.sin((t - t_mech2) * 5.0)

        # 5) Mikro-Shake bei Einrast-Momenten
        shake = kit.cam_impact(f, fr(t_jerk + 0.16), dur_f=6, strength=0.009)
        shake += kit.cam_impact(f, fr(t_mech1 + 4.85), dur_f=6, strength=0.008)
        shake += kit.cam_impact(f, fr(t_mech2 + 4.40), dur_f=6, strength=0.008)
        kit.cam_shots(cam, target, f, shots, drift=0.010, shake=shake)
        tracker.record(f)

        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))


if __name__ == "__main__":
    main()
