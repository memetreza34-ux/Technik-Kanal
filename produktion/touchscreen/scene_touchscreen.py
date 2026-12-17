"""Wisonaut Paket-03 Clip 02: Smartphone-Touchscreen (Kapazitives Gitter vs. Holzstift).
Welt: Technik-Schreibtisch (worlds.add_room_desk_world). Akzent: Gold ('gold').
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


def build_touchscreen_scene():
    root = bpy.data.objects.new("TouchRoot", None)
    bpy.context.collection.objects.link(root)

    alu_dark = kit.make_mat("Phone_Chassis", (0.14, 0.16, 0.19), metallic=0.88, roughness=0.24)
    screen_dark = kit.make_mat("Phone_Screen", (0.04, 0.06, 0.09), metallic=0.1, roughness=0.14, emission=0.35)
    glass_clear = kit.make_mat("Phone_Glass", (0.76, 0.90, 0.98), metallic=0.05, roughness=0.06, alpha=0.22)
    wood_stylus = kit.make_mat("Wood_Stylus", (0.58, 0.36, 0.18), metallic=0.0, roughness=0.65)
    finger_skin = kit.make_mat("Finger_Skin", (0.68, 0.43, 0.33), metallic=0.0, roughness=0.60, bump_scale=45.0, bump_strength=0.03)
    finger_nail = kit.make_mat("Finger_Nail", (0.90, 0.78, 0.74), metallic=0.0, roughness=0.18)

    # Animierbare E-Feld- & Kondensator-Gitter-Materialien (Gold!)
    ito_row_mat = kit.make_mat("ITO_Row", (0.28, 0.72, 0.96), metallic=0.1, roughness=0.2, emission=2.6, alpha=0.85)
    ito_col_mat = kit.make_mat("ITO_Col", (1.0, 0.80, 0.24), metallic=0.1, roughness=0.2, emission=2.8, alpha=0.85)
    field_mat = kit.make_mat("E_Field_Mat", (1.0, 0.82, 0.28), metallic=0.0, roughness=0.1, emission=4.2, alpha=0.85)
    hit_node_mat = kit.make_mat("Cap_Drop_Glow", (1.0, 0.80, 0.24), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)

    # =========================================================================
    # 1. REALISTISCHES SMARTPHONE LIEGEND AUF DEM SCHREIBTISCH
    # =========================================================================
    phone_grp = bpy.data.objects.new("Smartphone", None)
    phone_grp.location = (0.0, 0.0, 0.028)
    bpy.context.collection.objects.link(phone_grp)
    phone_grp.parent = root

    kit.add_box("Phone_Body", (0.0, 0.0, 0.0), (0.62, 1.24, 0.042), alu_dark, bevel=0.018, parent=phone_grp)
    kit.add_box("Phone_DisplayBack", (0.0, 0.0, 0.019), (0.56, 1.16, 0.006), screen_dark, bevel=0.008, parent=phone_grp)

    # Kapazitives ITO-Gitter (6 Zeilen x 5 Spalten direkt sichtbar auf dem Display!)
    grid_grp = bpy.data.objects.new("ITO_Grid", None)
    grid_grp.location = (0.0, 0.0, 0.026)
    bpy.context.collection.objects.link(grid_grp)
    grid_grp.parent = phone_grp

    xs = [-0.20, -0.10, 0.0, 0.10, 0.20]
    ys = [-0.42, -0.25, -0.08, 0.09, 0.26, 0.43]
    for y in ys:
        kit.add_curve_tube(f"ITO_X_{y:.2f}", [(-0.24, y, 0.0), (0.24, y, 0.0)], 0.0042, ito_row_mat, res=4, parent=grid_grp)
    for x in xs:
        kit.add_curve_tube(f"ITO_Y_{x:.2f}", [(x, -0.48, 0.0), (x, 0.48, 0.0)], 0.0042, ito_col_mat, res=4, parent=grid_grp)

    # Elektrische Feld-Bögen über dem Treffer-Punkt (0.0, 0.09)
    e_arcs = []
    for ai, off_x in enumerate((-0.07, 0.0, 0.07)):
        pts = [
            (off_x - 0.04, 0.09, 0.006),
            (off_x - 0.02, 0.09, 0.065),
            (off_x + 0.02, 0.09, 0.065),
            (off_x + 0.04, 0.09, 0.006),
        ]
        arc = kit.add_curve_tube(f"EArc_{ai}", pts, 0.0055, field_mat, res=6, parent=grid_grp)
        arc.visible_shadow = False
        e_arcs.append(arc)

    # Treffer-Ring am Kreuzungspunkt (0.0, 0.09) wenn der Finger leitet
    hit_ring = kit.add_torus("Cap_Drop_Ring", (0.0, 0.09, 0.008), 0.055, 0.007, hit_node_mat, parent=grid_grp)
    hit_core = kit.add_sphere("Cap_Drop_Core", (0.0, 0.09, 0.010), 0.022, hit_node_mat, segs=16, rings=10, parent=grid_grp)

    # Abhebendes Deckglas (fährt hoch bei x-ray/grid Zoom!)
    glass_plate = kit.add_box("Phone_TopGlass", (0.0, 0.0, 0.036), (0.58, 1.18, 0.006), glass_clear, bevel=0.008, parent=phone_grp)

    # =========================================================================
    # 2. HOLZSTIFT vs. MENSCHLICHER FINGER (stilisierte realistische Handspitze)
    # =========================================================================
    wood_grp = bpy.data.objects.new("Wood_Stylus_Grp", None)
    wood_grp.location = (-0.42, 0.09, 0.35)
    bpy.context.collection.objects.link(wood_grp)
    wood_grp.parent = root
    kit.add_cyl("Wood_Body", (0.0, 0.0, 0.24), 0.026, 0.44, wood_stylus, rot=(0, -0.35, 0), segs=24, parent=wood_grp)
    kit.add_sphere("Wood_Tip", (0.075, 0.0, 0.035), 0.024, wood_stylus, segs=18, rings=12, parent=wood_grp)

    finger_grp = bpy.data.objects.new("Human_Finger_Grp", None)
    finger_grp.location = (0.45, 0.09, 0.36)
    bpy.context.collection.objects.link(finger_grp)
    finger_grp.parent = root
    kit.add_cyl("Finger_Body", (0.01, 0.0, 0.22), 0.044, 0.42, finger_skin, rot=(0, 0.42, 0), segs=28, parent=finger_grp)
    kit.add_sphere("Finger_Tip", (-0.085, 0.0, 0.035), 0.044, finger_skin, segs=22, rings=14, parent=finger_grp)
    # Realistischer Fingernagel sichtbar auf der Vorder-/Oberseite der Kuppe
    kit.add_box("Finger_Nail", (-0.082, -0.025, 0.078), (0.012, 0.046, 0.055), finger_nail, rot=(0, 0.42, -0.25), bevel=0.005, parent=finger_grp)
    # Zarte Gelenkfalten
    kit.add_torus("Finger_Knuckle1", (-0.015, 0.0, 0.16), 0.043, 0.003, wood_stylus, rot=(0, 0.42, 0), parent=finger_grp)

    # Ladungstropfen wandern aus dem E-Feld direkt IN die Fingerspitze hinein
    drain_dots = [kit.add_sphere(f"DrainDot_{i}", (0, 0, 0), 0.013, hit_node_mat, segs=12, rings=8, parent=grid_grp) for i in range(6)]

    return {
        "root": root,
        "phone_grp": phone_grp,
        "grid_grp": grid_grp,
        "glass": glass_plate,
        "e_arcs": e_arcs,
        "hit_ring": hit_ring,
        "hit_core": hit_core,
        "wood_grp": wood_grp,
        "finger_grp": finger_grp,
        "drain_dots": drain_dots,
        "mats": {"field": field_mat, "hit": hit_node_mat, "ito_col": ito_col_mat},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1590)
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

    t_grid = float(cues.get("grid", 6.5))
    t_wood = float(cues.get("wood", 14.5))
    t_finger = float(cues.get("finger", 24.5))
    t_scan = float(cues.get("scan", 34.5))
    t_outro = float(cues.get("outro", 46.0))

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
    worlds.add_room_desk_world(z_desk=0.0)

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    ts = build_touchscreen_scene()
    mats = ts["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("grid", ts["grid_grp"], (0.0, 0.25, 0.02))
    tracker.add("wood", ts["wood_grp"], (0.075, 0.0, 0.035))
    tracker.add("hit", ts["hit_core"], (0.0, 0.0, 0.02))

    def apply_frame(f: int):
        t = (f - 1) / fps

        cam_kf = [
            (0.0,          Vector((0.25, -2.15, 1.15)), Vector((0.0, 0.05, 0.05))),
            (t_grid + 1.5, Vector((-0.18, -1.65, 0.96)), Vector((0.0, 0.08, 0.06))),
            (t_wood + 2.0, Vector((-0.32, -1.52, 0.84)), Vector((0.0, 0.09, 0.08))),
            (t_finger + 2.0,Vector((0.36, -1.42, 0.78)), Vector((0.0, 0.09, 0.08))),
            (t_scan + 2.0, Vector((0.0, -1.68, 1.05)),  Vector((0.0, 0.09, 0.04))),
            (dur_s + 1.0,  Vector((0.24, -2.18, 1.16)), Vector((0.0, 0.05, 0.05))),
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

        # Deckglas hebt leicht an, um ITO-Gitter kristallklar zu zeigen
        g_lift = kit.ease_in_out_cubic(t_grid - 0.5, t_grid + 1.2, t) * (1.0 - kit.ease_in_out_cubic(t_outro, dur_s, t))
        ts["glass"].location = (0.0, 0.0, 0.036 + 0.14 * g_lift)
        ts["glass"].hide_render = g_lift > 0.65

        # Holzstift-Tap bei t_wood .. t_finger-1.5 (Spitze landet genau auf (0.0, 0.09))
        w_tap = kit.ease_in_out_cubic(t_wood, t_wood + 1.5, t) * (1.0 - kit.ease_in_out_cubic(t_finger - 2.0, t_finger - 0.5, t))
        ts["wood_grp"].location = (-0.075 - 0.45 * (1.0 - w_tap), 0.09, 0.042 + 0.32 * (1.0 - w_tap))

        # Finger-Tap ab t_finger (Spitze landet exakt im Gold-Ring (0.0, 0.09)!)
        f_tap = kit.ease_in_out_cubic(t_finger, t_finger + 1.8, t) * (1.0 - kit.ease_in_out_cubic(t_outro + 0.5, dur_s, t))
        ts["finger_grp"].location = (0.085 + 0.48 * (1.0 - f_tap), 0.09, 0.042 + 0.34 * (1.0 - f_tap))

        # Kapazitätsabfall + Ladungswanderung EXAKT an den physischen Kontakt gekoppelt!
        drop_on = kit.smoothstep(0.90, 1.0, f_tap)
        kit.set_emission(mats["hit"], 7.2 * drop_on, (1.0, 0.80, 0.24))
        kit.set_alpha(mats["hit"], 0.94 * drop_on)
        ts["hit_ring"].hide_render = drop_on <= 0.02
        ts["hit_core"].hide_render = drop_on <= 0.02
        sc_r = 0.85 + 0.35 * math.sin(t * 7.0)
        ts["hit_ring"].scale = (sc_r, sc_r, 1.0)

        # Elektrische Feld-Bögen verformen sich sichtbar stark erst bei echtem Fingerkontakt!
        for ai, arc in enumerate(ts["e_arcs"]):
            arc.scale = (1.0, 1.0, 1.0 - 0.68 * drop_on)

        for i, d in enumerate(ts["drain_dots"]):
            d.hide_render = drop_on <= 0.05
            u = ((t * 1.25 + i / len(ts["drain_dots"])) % 1.0)
            # Fließt direkt aus dem Feld entlang der Fingerachse in die Fingerspitze hinein
            d.location = (0.09 * u, 0.09, 0.015 + 0.17 * u)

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
