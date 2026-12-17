"""Wisonaut Paket-03 Clip 04: Filterkaffeemaschine (Gaslift-Steigrohr ohne Pumpe).
Welt: Helle Tageslicht-Küche (worlds.add_kitchen_world(style="bright")). Akzent: Orange ('orange').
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
import worlds
import physics_fx


def set_tree_hidden(obj, hidden: bool):
    obj.hide_render = hidden
    for ch in obj.children:
        set_tree_hidden(ch, hidden)


def build_coffee_machine():
    root = bpy.data.objects.new("CoffeeRoot", None)
    bpy.context.collection.objects.link(root)

    body_dark = kit.make_mat("CM_Dark", (0.10, 0.11, 0.13), metallic=0.15, roughness=0.32)
    steel = kit.make_mat("CM_Steel", (0.80, 0.84, 0.88), metallic=0.92, roughness=0.20)
    glass = kit.make_mat("CM_Glass", (0.78, 0.90, 0.96), metallic=0.04, roughness=0.06, alpha=0.22)
    coffee_brown = kit.make_mat("CM_Coffee", (0.11, 0.045, 0.018), metallic=0.0, roughness=0.16, alpha=1.0)
    coffee_grounds_mat = kit.make_mat("CM_Grounds", (0.16, 0.08, 0.035), metallic=0.0, roughness=0.88)
    valve_gold = kit.make_mat("CM_Valve", (0.96, 0.72, 0.20), metallic=0.90, roughness=0.22)
    heater_cold_mat = kit.make_mat("CM_Heater", (0.36, 0.32, 0.30), metallic=0.75, roughness=0.30, emission=0.0)
    water_cold = kit.make_mat("CM_WaterCold", (0.20, 0.70, 0.98), metallic=0.0, roughness=0.08, emission=1.1, alpha=0.80)
    water_hot = kit.make_mat("CM_WaterHot", (1.0, 0.56, 0.20), metallic=0.0, roughness=0.08, emission=0.0, alpha=0.0)
    slug_water_mat = kit.make_mat("CM_WaterSlug", (0.24, 0.78, 1.0), metallic=0.0, roughness=0.08, emission=2.6, alpha=0.90)
    bubble_mat = kit.make_mat("CM_Bubble", (1.0, 0.92, 0.78), metallic=0.0, roughness=0.08, emission=4.2, alpha=0.95)

    # Offener Cutaway-Sockel (vorne offen, damit Hufeisen-Heizelement & Rückschlagklappe voll sichtbar sind!)
    kit.add_box("CM_BaseBack", (-0.02, 0.14, 0.045), (0.52, 0.08, 0.09), body_dark, bevel=0.01, parent=root)
    kit.add_box("CM_BaseFloor", (-0.02, 0.0, 0.015), (0.52, 0.36, 0.03), body_dark, bevel=0.008, parent=root)
    kit.add_box("CM_HotPlate", (0.11, -0.02, 0.075), (0.24, 0.26, 0.025), steel, bevel=0.005, parent=root)

    # Rückwärtige Säule hinter dem Tank (verdeckt weder Tank noch Ventil noch Steigrohr!)
    kit.add_box("CM_TowerBack", (-0.18, 0.14, 0.42), (0.16, 0.08, 0.70), body_dark, bevel=0.012, parent=root)
    # Oberer Brühkopf
    kit.add_box("CM_TopArm", (-0.01, 0.02, 0.74), (0.48, 0.26, 0.075), steel, bevel=0.012, parent=root)

    # Aufgeschnittener Filterkorb rechts oben (offene Vorderseite zeigt Kaffeepulver!)
    kit.add_box("CM_FilterBack", (0.11, 0.05, 0.56), (0.20, 0.10, 0.15), body_dark, bevel=0.012, parent=root)
    kit.add_cyl("CM_CoffeeGrounds", (0.11, -0.02, 0.54), 0.078, 0.07, coffee_grounds_mat, segs=24, parent=root)

    # Realistische Glaskanne rechts (klar vom Steigrohr getrennt!) mit Henkel & offenem Durchlauf-Kragen
    kit.add_cyl("CM_Carafe", (0.11, -0.02, 0.235), 0.112, 0.28, glass, segs=36, parent=root)
    kit.add_torus("CM_CarafeRim", (0.11, -0.02, 0.375), 0.110, 0.012, body_dark, parent=root)
    kit.add_curve_tube("CM_CarafeHandle", [(0.22, -0.02, 0.34), (0.285, -0.02, 0.28), (0.285, -0.02, 0.18), (0.22, -0.02, 0.14)], 0.012, body_dark, res=6, parent=root)
    # Undurchsichtige satte Kaffeeflüssigkeit von Kannenboden z=0.095 nach oben wachsend (kein graues Z-Fighting!)
    coffee_pivot = bpy.data.objects.new("CM_CoffeePivot", None)
    coffee_pivot.location = (0.11, -0.02, 0.098)
    bpy.context.collection.objects.link(coffee_pivot)
    coffee_pivot.parent = root
    kit.add_cyl("CM_CoffeeLiquid", (0.0, 0.0, 0.095), 0.103, 0.19, coffee_brown, segs=32, parent=coffee_pivot)

    # Wassertank ganz links (klarer Blick aufs blaue Wasser!)
    kit.add_box("CM_TankWall", (-0.18, 0.0, 0.44), (0.15, 0.18, 0.46), glass, bevel=0.01, parent=root)
    tank_water = kit.add_box("CM_TankWater", (-0.18, 0.0, 0.39), (0.13, 0.16, 0.34), water_cold, bevel=0.008, parent=root)

    # Hufeisen-Heizelement FREI SICHTBAR im vorderen Sockel-Ausschnitt!
    horse_pts = [
        (-0.12, -0.07, 0.055),
        (-0.02, -0.09, 0.055),
        (0.05, -0.04, 0.055),
        (0.05, 0.04, 0.055),
        (-0.02, 0.07, 0.055),
        (-0.12, 0.05, 0.055),
    ]
    kit.add_curve_tube("CM_HeaterRing", horse_pts, 0.016, heater_cold_mat, res=8, parent=root)

    # Sichtbares Rückschlagklappen-Gehäuse + schwenkende Gold-Klappe unter dem Tank (x=-0.14, z=0.14)
    kit.add_torus("CM_ValveSeat", (-0.145, -0.01, 0.14), 0.032, 0.006, steel, rot=(0, 0, 0), parent=root)
    valve_pivot = bpy.data.objects.new("CM_ValvePivot", None)
    valve_pivot.location = (-0.17, -0.01, 0.14)
    bpy.context.collection.objects.link(valve_pivot)
    valve_pivot.parent = root
    kit.add_box("CM_CheckValveFlap", (0.026, 0.0, 0.0), (0.052, 0.038, 0.009), valve_gold, bevel=0.002, parent=valve_pivot)

    # Gesamter Steigrohr-Pfad dicht geführt (keine NURBS-Abdrift zwischen Röhre & Dampfblasen!)
    riser_pts = [
        (-0.16, -0.01, 0.24),
        (-0.15, -0.01, 0.17),
        (-0.145, -0.01, 0.11),
        (-0.12, -0.01, 0.065),
        (-0.075, -0.01, 0.055),
        (-0.075, -0.01, 0.16),
        (-0.075, -0.01, 0.32),
        (-0.075, -0.01, 0.48),
        (-0.075, -0.01, 0.64),
        (-0.070, -0.01, 0.70),
        (-0.03, -0.015, 0.72),
        (0.04, -0.02, 0.72),
        (0.10, -0.02, 0.715),
        (0.11, -0.02, 0.67),
        (0.11, -0.02, 0.61),
    ]
    kit.add_curve_tube("CM_RiserGlass", riser_pts, 0.022, glass, res=6, parent=root)
    riser_hot_tube = kit.add_curve_tube("CM_RiserHot", riser_pts[4:], 0.012, water_hot, res=6, parent=root)

    # Abwechselnde blaue Wasserpfropfen & helle Dampfblasen im Steigrohr (nur wenn es kocht!)
    bubbles = [kit.add_sphere(f"SteigBubble_{i}", (0, 0, 0), 0.016, bubble_mat, segs=12, rings=8, parent=root) for i in range(6)]
    water_slugs = [kit.add_sphere(f"WaterSlug_{i}", (0, 0, 0), 0.015, slug_water_mat, segs=12, rings=8, parent=root) for i in range(6)]
    # Kaffeetropfen fallen exakt aus dem offenen Filterkorb (z=0.50) auf die Kannenflüssigkeit
    drops = [kit.add_sphere(f"Drop_{i}", (0, 0, 0), 0.010, coffee_brown, segs=10, rings=8, parent=root) for i in range(5)]

    heater_anchor = bpy.data.objects.new("Anchor_Heater", None)
    heater_anchor.location = (-0.02, -0.09, 0.055)
    bpy.context.collection.objects.link(heater_anchor)
    heater_anchor.parent = root

    valve_anchor = bpy.data.objects.new("Anchor_Valve", None)
    valve_anchor.location = (-0.145, -0.01, 0.14)
    bpy.context.collection.objects.link(valve_anchor)
    valve_anchor.parent = root

    riser_anchor = bpy.data.objects.new("Anchor_Riser", None)
    riser_anchor.location = (-0.075, -0.01, 0.44)
    bpy.context.collection.objects.link(riser_anchor)
    riser_anchor.parent = root

    return {
        "root": root,
        "valve": valve_pivot,
        "coffee": coffee_pivot,
        "tank_water": tank_water,
        "riser_pts": riser_pts,
        "riser_hot": riser_hot_tube,
        "bubbles": bubbles,
        "water_slugs": water_slugs,
        "drops": drops,
        "heater_anchor": heater_anchor,
        "valve_anchor": valve_anchor,
        "riser_anchor": riser_anchor,
        "mats": {"heater": heater_cold_mat, "hot": water_hot, "bubble": bubble_mat},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1470)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--frames", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)

    fps = 30
    total_frames = args.total_frames
    dur_s = total_frames / fps
    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))

    t_heat = float(cues.get("heat", 9.0))
    t_valve = float(cues.get("valve", 16.5))
    t_boil = float(cues.get("boil", 20.5))
    t_rise = float(cues.get("rise", 32.0))
    t_outro = float(cues.get("outro", 42.0))

    scene = kit.setup_scene(
        theme="light",
        hdri="studio_small_09",
        width=args.width,
        height=args.height,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=-0.06,
        bloom=True,
        denoise=False,
        engine="EEVEE",
    )
    worlds.add_kitchen_world(z_counter=0.0, style="bright")

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    cm = build_coffee_machine()
    mats = cm["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("heater", cm["heater_anchor"], (0.0, 0.0, 0.0))
    tracker.add("valve", cm["valve_anchor"], (0.0, 0.0, 0.0))
    tracker.add("riser", cm["riser_anchor"], (0.0, 0.0, 0.0))

    def apply_frame(f: int):
        t = (f - 1) / fps
        cam_kf = [
            (0.0,          Vector((0.26, -1.88, 0.68)),  Vector((0.0, 0.0, 0.36))),
            (t_heat - 2.0, Vector((-0.20, -1.16, 0.34)), Vector((-0.07, 0.0, 0.14))),
            (t_valve + 2.5,Vector((-0.24, -1.10, 0.30)), Vector((-0.09, 0.0, 0.13))),
            (t_boil + 3.0, Vector((-0.18, -1.30, 0.56)), Vector((-0.03, 0.0, 0.38))),
            (t_rise + 2.0, Vector((0.22, -1.48, 0.62)),  Vector((0.04, 0.0, 0.38))),
            (dur_s + 1.0,  Vector((0.26, -1.92, 0.70)),  Vector((0.0, 0.0, 0.36))),
        ]
        c_pos, t_pos = cam_kf[-1][1], cam_kf[-1][2]
        for idx in range(len(cam_kf) - 1):
            t0, p0, g0 = cam_kf[idx]
            t1, p1, g1 = cam_kf[idx + 1]
            if t0 <= t <= t1:
                u = kit.ease_in_out_cubic(t0, t1, t)
                c_pos = p0.lerp(p1, u)
                t_pos = g0.lerp(g1, u)
                break
        cam.location = c_pos
        target.location = t_pos

        # Heizring glüht erst ab t_heat hoch!
        heat_on = kit.smoothstep(t_heat - 1.0, t_heat + 1.5, t)
        kit.set_emission(mats["heater"], 4.8 * heat_on, (1.0, 0.38, 0.10))

        # Sieden + Dampfschub erst ab t_boil (NICHT vorher schon!)
        boil_on = kit.smoothstep(t_boil - 1.5, t_boil + 1.0, t)
        kit.set_emission(mats["hot"], 2.4 * boil_on, (1.0, 0.52, 0.18))
        kit.set_alpha(mats["hot"], 0.65 * boil_on)
        cm["riser_hot"].hide_render = boil_on <= 0.05

        # Rückschlagklappe öffnet sanft beim Nachfließen und schnappt bei jedem Dampfstoß dicht zu!
        pulse = max(0.0, math.sin(t * 7.5)) * boil_on
        cm["valve"].rotation_euler = (0.0, -0.55 * (1.0 - pulse), 0.0)

        for i in range(len(cm["bubbles"])):
            b = cm["bubbles"][i]
            ws = cm["water_slugs"][i]
            b.hide_render = boil_on <= 0.05
            ws.hide_render = boil_on <= 0.05
            u_b = ((t * 0.72 + i / 6.0) % 1.0)
            u_w = ((t * 0.72 + (i + 0.5) / 6.0) % 1.0)
            pos_b, _ = kit.eval_curve(cm["riser_pts"][4:], u_b)
            pos_w, _ = kit.eval_curve(cm["riser_pts"][4:], u_w)
            b.location = pos_b
            ws.location = pos_w
            sc = 0.75 + 0.40 * u_b
            b.scale = (sc, sc, sc)

        drip_on = kit.smoothstep(t_rise - 0.5, t_rise + 1.0, t)
        for i, dr in enumerate(cm["drops"]):
            dr.hide_render = drip_on <= 0.05
            u = ((t * 1.2 + i / 5.0) % 1.0)
            dr.location = (0.11, -0.02, 0.47 - 0.25 * u)

        # Kaffee wächst sauber vom Boden der Kanne nach oben (ohne graue Scheibe am Start!)
        fill_frac = kit.smoothstep(t_rise - 1.0, dur_s - 2.0, t)
        cm["coffee"].hide_render = fill_frac <= 0.02
        cm["coffee"].scale = (1.0, 1.0, max(0.01, fill_frac))

    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None
    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        apply_frame(f)
        bpy.context.view_layer.update()
        tracker.record(f)
        out_file = out_dir / f"frame_{f:04d}.jpg"
        if only_frames is None and out_file.exists() and out_file.stat().st_size > 1000:
            continue
        scene.render.filepath = str(out_file)
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))


if __name__ == "__main__":
    main()
