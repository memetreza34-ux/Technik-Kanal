"""Wisonaut Paket-03 Clip 01: Kühlschrank (Wärmepumpe in echter Küche).
Welt: Moderne Küche (worlds.add_kitchen_world). Akzent: Cyan ('cyan').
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


def build_fridge():
    root = bpy.data.objects.new("FridgeRoot", None)
    root.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(root)

    # Materialien
    inox = kit.make_mat("Fridge_Inox", (0.72, 0.75, 0.79), metallic=0.88, roughness=0.24)
    inner_white = kit.make_mat("Fridge_InnerWhite", (0.90, 0.92, 0.94), metallic=0.0, roughness=0.28)
    gasket_dark = kit.make_mat("Fridge_Dark", (0.06, 0.07, 0.08), metallic=0.2, roughness=0.45)
    shelf_glass = kit.make_mat("Fridge_Glass", (0.76, 0.92, 0.98), metallic=0.05, roughness=0.06, alpha=0.40)
    copper_mat = kit.make_mat("Fridge_Copper", (0.90, 0.48, 0.22), metallic=0.95, roughness=0.22)
    food_orange = kit.make_mat("Food_OJ", (0.96, 0.62, 0.14), metallic=0.0, roughness=0.22)
    food_green = kit.make_mat("Food_Apple", (0.36, 0.78, 0.28), metallic=0.0, roughness=0.28)
    cond_black = kit.make_mat("Fridge_CondBlack", (0.07, 0.08, 0.10), metallic=0.55, roughness=0.32)

    # Animierbare Kältemittel-/Wärme-Materialien
    cold_mat = kit.make_mat("Refrig_ColdCyan", (0.18, 0.88, 0.78), metallic=0.0, roughness=0.1, emission=4.6, alpha=0.85)
    hot_mat = kit.make_mat("Refrig_HotRed", (1.0, 0.34, 0.14), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    comp_mat = kit.make_mat("Comp_TankHot", (0.07, 0.08, 0.10), metallic=0.55, roughness=0.30, emission=0.0)
    comp_glow = kit.make_mat("Comp_Glow", (1.0, 0.45, 0.18), metallic=0.2, roughness=0.2, emission=0.0, alpha=0.0)

    # Kühlschrank-Hauptgehäuse (steht auf Küchenboden z=0, Arbeitsplatte weicht seitlich!)
    body = bpy.data.objects.new("Fridge_Body", None)
    body.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(body)
    body.parent = root

    # Gehäuse-Schale (Rückwand, Seitenwände, Deckel, Boden – vorne offen für Innenansicht!)
    kit.add_box("F_Back", (0.0, 0.24, 0.52), (0.68, 0.04, 1.04), inox, bevel=0.01, parent=body)
    kit.add_box("F_Left", (-0.32, 0.0, 0.52), (0.04, 0.52, 1.04), inox, bevel=0.01, parent=body)
    kit.add_box("F_Right", (0.32, 0.0, 0.52), (0.04, 0.52, 1.04), inox, bevel=0.01, parent=body)
    kit.add_box("F_Top", (0.0, 0.0, 1.02), (0.68, 0.52, 0.04), inox, bevel=0.01, parent=body)
    kit.add_box("F_Bottom", (0.0, 0.0, 0.04), (0.68, 0.52, 0.06), inox, bevel=0.01, parent=body)
    # Weiße Innenauskleidung hinten
    kit.add_box("F_InnerWall", (0.0, 0.21, 0.54), (0.58, 0.02, 0.90), inner_white, parent=body)

    # 2 Glasböden (mit Luftabstand zur Rückwand, damit nichts durch die Kühlschlange schneidet)
    kit.add_box("F_Shelf_0.38", (0.0, -0.02, 0.38), (0.56, 0.36, 0.014), shelf_glass, bevel=0.002, parent=body)
    kit.add_box("F_Shelf_0.64", (0.0, -0.03, 0.64), (0.56, 0.34, 0.014), shelf_glass, bevel=0.002, parent=body)
    # Orangensaft-Flasche + grüne Äpfel + Milchkarton klar vor der Schlange platziert
    kit.add_cyl("Juice_Body", (-0.14, -0.04, 0.48), 0.046, 0.18, food_orange, segs=24, parent=body)
    kit.add_cyl("Juice_Cap", (-0.14, -0.04, 0.58), 0.022, 0.03, inner_white, segs=18, parent=body)
    kit.add_sphere("Apple_1", (0.12, -0.04, 0.43), 0.042, food_green, segs=18, rings=12, parent=body)
    kit.add_sphere("Apple_2", (0.18, 0.04, 0.43), 0.038, food_green, segs=18, rings=12, parent=body)
    kit.add_cyl("Milk_Carton", (0.14, -0.06, 0.74), 0.046, 0.18, inner_white, segs=4, rot=(0, 0, 0.78), parent=body)

    # Fronttür (anfangs leicht angelehnt für ersten Einblick, schwenkt voll auf, schließt vor Rückseitendrehung)
    door = bpy.data.objects.new("Fridge_Door", None)
    door.location = (-0.33, -0.27, 0.52)
    bpy.context.collection.objects.link(door)
    door.parent = body
    kit.add_box("Door_Slab", (0.33, 0.0, 0.0), (0.68, 0.04, 1.04), inox, bevel=0.012, parent=door)
    kit.add_box("Door_Handle", (0.61, -0.04, 0.10), (0.024, 0.03, 0.42), copper_mat, bevel=0.006, parent=door)

    # Verdampfer-Rohrschlange oben an der Rückwand (z=0.72..0.93, klar getrennt vom Regal & Karton)
    evap_pts = [
        (-0.20, 0.19, 0.92), (0.16, 0.19, 0.92), (0.20, 0.19, 0.92), (0.20, 0.19, 0.85),
        (0.16, 0.19, 0.85), (-0.16, 0.19, 0.85), (-0.20, 0.19, 0.85), (-0.20, 0.19, 0.78),
        (-0.16, 0.19, 0.78), (0.16, 0.19, 0.78), (0.20, 0.19, 0.78), (0.20, 0.19, 0.72),
        (-0.20, 0.19, 0.72),
    ]
    kit.add_curve_tube("Evaporator_Coil", evap_pts, 0.012, cold_mat, res=8, parent=body)
    evap_dots = [kit.add_sphere(f"EvapDot_{i}", (0, 0, 0), 0.016, cold_mat, segs=12, rings=8, parent=body) for i in range(6)]
    # Wärme-Absorptions-Partikel steigen von den Lebensmitteln hoch in den Verdampfer
    absorb_dots = [kit.add_sphere(f"AbsorbDot_{i}", (0, 0, 0), 0.012, cold_mat, segs=10, rings=8, parent=body) for i in range(5)]

    # Rückseite: Schwarzer Kompressor unten + exakt geführtes Verflüssiger-Gitter hinten (geschlossener Kreislauf!)
    comp_grp = bpy.data.objects.new("Compressor_Grp", None)
    comp_grp.location = (0.0, 0.34, 0.14)
    bpy.context.collection.objects.link(comp_grp)
    comp_grp.parent = body
    kit.add_cyl("Comp_Tank", (0.0, 0.0, 0.0), 0.095, 0.18, comp_mat, rot=(0, math.pi / 2, 0), segs=28, parent=comp_grp)
    comp_ring = kit.add_torus("Comp_GlowRing", (0.0, 0.0, 0.0), 0.104, 0.008, comp_glow, rot=(0, math.pi / 2, 0), parent=comp_grp)

    # Geschlossene Rohr-Geometrie mit engeren Ecken (kein Überschwingen über den Kühlschrank hinaus!)
    cond_pts = [(0.08, 0.31, 0.21), (0.18, 0.28, 0.28), (0.21, 0.28, 0.34)]
    for row in range(6):
        z = 0.34 + row * 0.105
        if row % 2 == 0:
            cond_pts.extend([(-0.17, 0.28, z), (-0.21, 0.28, z)])
            if row < 5:
                cond_pts.extend([(-0.21, 0.28, z + 0.052), (-0.21, 0.28, z + 0.105)])
        else:
            cond_pts.extend([(0.17, 0.28, z), (0.21, 0.28, z)])
            if row < 5:
                cond_pts.extend([(0.21, 0.28, z + 0.052), (0.21, 0.28, z + 0.105)])
    # Rücklaufleitung oben links zurück ins Gehäuse (zum Verdampfer)
    cond_pts.extend([(0.21, 0.26, 0.88), (0.20, 0.21, 0.90)])
    kit.add_curve_tube("Condenser_Grid", cond_pts, 0.011, cond_black, res=8, parent=body)
    cond_glow_tube = kit.add_curve_tube("Condenser_HotOverlay", cond_pts, 0.0125, hot_mat, res=8, parent=body)
    # Saugleitung vom Verdampfer runter zum Kompressor
    kit.add_curve_tube("Suction_Pipe", [(-0.20, 0.21, 0.72), (-0.18, 0.28, 0.32), (-0.08, 0.31, 0.19)], 0.009, cond_black, res=6, parent=body)

    # Dünne schwarze Stützstäbe exakt hinter dem Gitter
    for x in (-0.16, -0.055, 0.055, 0.16):
        kit.add_box(f"GridBar_{x:.3f}", (x, 0.275, 0.60), (0.006, 0.006, 0.56), cond_black, parent=body)

    # Kompressor-/Verflüssiger-Flusspunkte & sanft aufsteigende Wärmewellen direkt hinter dem Gitter (keine großen Torus-Ringe!)
    comp_dots = [kit.add_sphere(f"CondDot_{i}", (0, 0, 0), 0.016, hot_mat, segs=10, rings=8, parent=body) for i in range(6)]
    heat_up = [kit.add_sphere(f"HeatWisp_{i}", (0, 0, 0), 0.014, hot_mat, segs=10, rings=8, parent=body) for i in range(8)]

    return {
        "root": root,
        "body": body,
        "door": door,
        "comp_grp": comp_grp,
        "comp_ring": comp_ring,
        "evap_pts": evap_pts,
        "evap_dots": evap_dots,
        "absorb_dots": absorb_dots,
        "cond_pts": cond_pts,
        "comp_dots": comp_dots,
        "cond_glow": cond_glow_tube,
        "heat_up": heat_up,
        "mats": {"cold": cold_mat, "hot": hot_mat, "comp": comp_glow, "comp_tank": comp_mat},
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

    t_open = float(cues.get("open", 4.5))
    t_evap = float(cues.get("evap", 14.0))
    t_back = float(cues.get("back", 21.5))
    t_comp = float(cues.get("comp", 24.0))
    t_heat = float(cues.get("heat", 33.5))
    t_outro = float(cues.get("outro", 42.5))

    scene = kit.setup_scene(
        theme="light",
        hdri="studio_small_09",
        width=args.width,
        height=args.height,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=-0.08,
        bloom=True,
        denoise=False,
        engine="EEVEE",
    )
    worlds.add_kitchen_world(z_counter=0.0, style="modern")

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    fr = build_fridge()
    mats = fr["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("evap", fr["body"], (0.0, 0.19, 0.85))
    tracker.add("comp", fr["comp_grp"], (0.0, 0.0, 0.04))
    tracker.add("condenser", fr["body"], (0.0, 0.28, 0.62))

    def apply_frame(f: int):
        t = (f - 1) / fps

        # Kühlschrank dreht sich von Front (+Y zeigt nach hinten) weich um 175° auf die Rückseite ab t_back!
        turn = kit.ease_in_out_cubic(t_back, t_back + 2.2, t) * (1.0 - kit.ease_in_out_cubic(t_outro + 0.5, t_outro + 2.5, t))
        fr["body"].rotation_euler = (0.0, 0.0, math.pi * 0.96 * turn)

        # Tür bereits am Anfang leicht angelehnt (Neugier auf Kälte innen!), schwenkt dann ganz auf
        crack = 0.14 * (1.0 - kit.ease_in_out_cubic(t_back - 1.2, t_back, t))
        d_open = (crack + (1.0 - crack) * kit.ease_in_out_cubic(t_open - 1.0, t_open + 1.0, t)) * (1.0 - kit.ease_in_out_cubic(t_back - 0.8, t_back + 0.2, t))
        fr["door"].rotation_euler = (0.0, 0.0, -2.05 * d_open)
        set_tree_hidden(fr["door"], d_open > 0.65)

        cam_kf = [
            (0.0,         Vector((0.45, -2.75, 1.05)), Vector((0.0, 0.0, 0.54))),
            (t_open + 1.4,Vector((-0.25, -2.25, 0.96)), Vector((0.0, 0.06, 0.56))),
            (t_evap + 1.5,Vector((0.20, -1.95, 0.92)), Vector((0.0, 0.12, 0.64))),
            (t_back + 2.2,Vector((0.36, -2.35, 0.92)), Vector((0.0, 0.0, 0.44))),
            (t_comp + 2.0,Vector((-0.38, -1.92, 0.66)), Vector((0.0, 0.0, 0.28))),
            (t_heat + 2.0,Vector((0.26, -2.25, 0.98)), Vector((0.0, 0.0, 0.56))),
            (dur_s + 1.0, Vector((0.42, -2.78, 1.08)), Vector((0.0, 0.0, 0.54))),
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

        # Verdampfer-Kühlung innen + sichtbare Wärmeaufnahme von den Lebensmitteln
        ev_on = kit.smoothstep(t_evap - 2.0, t_evap + 0.6, t)
        kit.set_emission(mats["cold"], 3.4 + 2.2 * ev_on, (0.18, 0.88, 0.78))
        for i, d in enumerate(fr["evap_dots"]):
            d.hide_render = ev_on <= 0.02
            u = ((t * 0.45 + i / len(fr["evap_dots"])) % 1.0)
            pos, _ = kit.eval_curve(fr["evap_pts"], u)
            d.location = pos
        for i, ad in enumerate(fr["absorb_dots"]):
            ad.hide_render = ev_on <= 0.05
            u = ((t * 0.55 + i / len(fr["absorb_dots"])) % 1.0)
            ax = -0.14 + 0.07 * i
            ad.location = (ax, -0.02 + 0.19 * u, 0.48 + 0.34 * u)
            ad.scale = (1.0 - 0.5 * u, 1.0 - 0.5 * u, 1.0 - 0.5 * u)

        # Kompressor-Vibration + sichtbare Aufheizung & Gasfluss ins Gitter
        comp_on = kit.smoothstep(t_comp - 0.4, t_comp + 0.8, t)
        pulse = 1.0 + 0.03 * comp_on * math.sin(t * 28.0)
        fr["comp_grp"].location = (0.006 * comp_on * math.sin(t * 68.0), 0.34, 0.14)
        fr["comp_grp"].scale = (pulse, pulse, pulse)
        kit.set_emission(mats["comp"], 5.8 * comp_on, (1.0, 0.45, 0.18))
        kit.set_emission(mats["comp_tank"], 1.8 * comp_on, (0.95, 0.28, 0.10))
        fr["comp_ring"].hide_render = comp_on <= 0.02

        hot_on = kit.smoothstep(t_heat - 0.6, t_heat + 0.8, t)
        flow_on = max(comp_on * 0.55, hot_on)
        kit.set_emission(mats["hot"], 4.2 * flow_on, (1.0, 0.32, 0.14))
        kit.set_alpha(mats["hot"], 0.88 * hot_on)
        fr["cond_glow"].hide_render = hot_on <= 0.02
        for i, cd in enumerate(fr["comp_dots"]):
            cd.hide_render = comp_on <= 0.05
            u = ((t * 0.38 + i / len(fr["comp_dots"])) % 1.0)
            pos, _ = kit.eval_curve(fr["cond_pts"], u)
            cd.location = pos
        for hi, hr in enumerate(fr["heat_up"]):
            hr.hide_render = hot_on <= 0.05
            u = ((t * 0.65 + hi / len(fr["heat_up"])) % 1.0)
            hx = -0.15 + (hi % 4) * 0.10 + 0.02 * math.sin(t * 5.0 + hi)
            hy = 0.31 + 0.07 * u
            hz = 0.38 + 0.54 * u
            hr.location = (hx, hy, hz)
            sc = 1.15 - 0.65 * u
            hr.scale = (sc, sc, sc)

    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None
    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        apply_frame(f)
        bpy.context.view_layer.update()
        tracker.record(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))


if __name__ == "__main__":
    main()
