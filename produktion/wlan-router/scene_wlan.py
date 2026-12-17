"""Wisonaut Paket-03 Clip 06: WLAN-Router (Holztür vs. Stahlbetonwand im Wohnzimmer).
Welt: Echtes Wohnzimmer mit Eichenboden & Putzwand (worlds.add_livingroom_world). Akzent: Cyan ('cyan').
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


def build_wlan_scene():
    root = bpy.data.objects.new("WLANRoot", None)
    bpy.context.collection.objects.link(root)

    router_black = kit.make_mat("Router_Black", (0.06, 0.07, 0.08), metallic=0.15, roughness=0.28)
    wood_door = kit.make_pbr_mat("Door_Wood", "oak_veneer_01", scale=1.5, tint=(0.68, 0.50, 0.34))
    concrete_wall = kit.make_pbr_mat("Wall_Concrete", "concrete_floor_worn_001", scale=1.8, tint=(0.48, 0.50, 0.54))
    steel_rebar = kit.make_mat("Rebar_Steel", (0.64, 0.68, 0.74), metallic=0.92, roughness=0.26)
    sideboard_walnut = kit.make_pbr_mat("Sideboard_Walnut", "american_walnut_veneer", scale=1.4, tint=(0.64, 0.48, 0.36))

    # Animierbare Funkwellen-Materialien (Cyan!)
    led_cyan = kit.make_mat("Router_LED", (0.18, 0.88, 0.78), metallic=0.0, roughness=0.1, emission=4.6)
    wave_mat = kit.make_mat("WLAN_WaveCyan", (0.18, 0.88, 0.78), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    bounce_mat = kit.make_mat("WLAN_BounceRed", (1.0, 0.36, 0.40), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)

    # Sideboard + Router links bei x = -0.62
    kit.add_box("Sideboard", (-0.64, 0.08, 0.14), (0.48, 0.52, 0.28), sideboard_walnut, bevel=0.015, parent=root)
    r_grp = bpy.data.objects.new("WLAN_Router", None)
    r_grp.location = (-0.62, 0.08, 0.32)
    bpy.context.collection.objects.link(r_grp)
    r_grp.parent = root
    kit.add_box("Router_Body", (0.0, 0.0, 0.0), (0.28, 0.22, 0.06), router_black, bevel=0.012, parent=r_grp)
    # 3 Antennen
    for ay in (-0.08, 0.0, 0.08):
        kit.add_cyl(f"Ant_{ay:.2f}", (-0.10, ay, 0.12), 0.011, 0.22, router_black, rot=(0, -0.12, 0), segs=16, parent=r_grp)
    kit.add_box("Router_LED", (0.12, 0.0, 0.01), (0.015, 0.16, 0.014), led_cyan, parent=r_grp)

    # Test-Hindernis in der Mitte (x = 0.06): Holztür mit Rahmen & Klinke vs. Stahlbetonwand mit Stahlgitter!
    wood_panel = bpy.data.objects.new("Obstacle_Wood", None)
    wood_panel.location = (0.06, 0.08, 0.36)
    bpy.context.collection.objects.link(wood_panel)
    wood_panel.parent = root
    kit.add_box("Wood_PanelMesh", (0.0, 0.0, 0.0), (0.055, 0.64, 0.78), wood_door, bevel=0.01, parent=wood_panel)
    kit.add_box("Wood_DoorFrame", (0.0, 0.0, 0.0), (0.075, 0.68, 0.80), sideboard_walnut, bevel=0.008, parent=wood_panel)
    kit.add_box("Wood_Handle", (-0.045, -0.22, -0.04), (0.03, 0.10, 0.022), steel_rebar, bevel=0.004, parent=wood_panel)
    kit.add_box("Wood_HandleR", (0.045, -0.22, -0.04), (0.03, 0.10, 0.022), steel_rebar, bevel=0.004, parent=wood_panel)

    concrete_panel = bpy.data.objects.new("Obstacle_Concrete", None)
    concrete_panel.location = (0.06, 0.08, 0.36)
    bpy.context.collection.objects.link(concrete_panel)
    concrete_panel.parent = root
    # Halb-aufgeschnittene Betonwand zeigt Stahlgitter-Bewehrung im Inneren!
    kit.add_box("Conc_Lower", (0.0, 0.0, -0.22), (0.14, 0.68, 0.34), concrete_wall, bevel=0.01, parent=concrete_panel)
    kit.add_box("Conc_Upper", (0.0, 0.22, 0.16), (0.14, 0.24, 0.44), concrete_wall, bevel=0.01, parent=concrete_panel)
    for rz in (-0.02, 0.12, 0.26):
        kit.add_cyl(f"RebarH_{rz:.2f}", (0.0, 0.0, rz), 0.011, 0.64, steel_rebar, rot=(math.pi / 2, 0, 0), segs=12, parent=concrete_panel)
    for ry in (-0.22, -0.08, 0.06):
        kit.add_cyl(f"RebarV_{ry:.2f}", (0.0, ry, 0.14), 0.011, 0.42, steel_rebar, segs=12, parent=concrete_panel)

    # Laptop rechts als Empfänger (x = 0.72)
    kit.add_box("Laptop_Table", (0.72, 0.08, 0.14), (0.42, 0.48, 0.28), sideboard_walnut, bevel=0.015, parent=root)
    kit.add_box("Laptop_Base", (0.72, 0.08, 0.295), (0.26, 0.32, 0.02), router_black, bevel=0.005, parent=root)
    kit.add_box("Laptop_Screen", (0.82, 0.08, 0.41), (0.018, 0.32, 0.22), router_black, bevel=0.005, rot=(0, -0.22, 0), parent=root)

    # Funkwellen-Ringe (fließen etwas höher auf z=0.42, damit nichts den Laptop-Tisch schneidet!)
    waves_main = []
    for i in range(7):
        wmat = kit.make_mat(f"WLWave_{i}", (0.18, 0.88, 0.78), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"WL_Tor_{i}", (0.0, 0.08, 0.42), 0.12, 0.0065, wmat, rot=(0, math.pi / 2, 0), parent=root)
        tor.visible_shadow = False
        tor.hide_render = True
        waves_main.append((tor, wmat))

    waves_bounce = []
    for i in range(5):
        bmat = kit.make_mat(f"WLBnc_{i}", (1.0, 0.38, 0.42), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"WL_Bnc_{i}", (0.0, 0.08, 0.42), 0.12, 0.006, bmat, rot=(0, math.pi / 2, 0), parent=root)
        tor.visible_shadow = False
        tor.hide_render = True
        waves_bounce.append((tor, bmat))

    return {
        "root": root,
        "router": r_grp,
        "wood": wood_panel,
        "concrete": concrete_panel,
        "waves_main": waves_main,
        "waves_bounce": waves_bounce,
    }


def set_tree_hidden(obj, hidden: bool):
    obj.hide_render = hidden
    for ch in obj.children:
        set_tree_hidden(ch, hidden)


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

    t_wood = float(cues.get("wood", 11.0))
    t_conc = float(cues.get("concrete", 19.5))
    t_bounce = float(cues.get("bounce", 28.0))
    t_outro = float(cues.get("outro", 44.0))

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
    worlds.add_livingroom_world(z_floor=0.0)

    cam, target = kit.setup_camera(scene, lens=31.0, dof=False)
    wl = build_wlan_scene()

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("router", wl["router"], (0.0, 0.0, 0.08))
    tracker.add("obstacle", wl["concrete"], (0.0, 0.0, 0.14))

    def apply_frame(f: int):
        t = (f - 1) / fps

        # Konsequente 3/4-Totale mit Luft links & rechts (Router-Antennen & Laptop nie beschnitten, Stahlgitter immer klar!)
        cam_kf = [
            (0.0,            Vector((-0.55, -3.55, 1.05)), Vector((0.05, 0.08, 0.36))),
            (t_wood + 1.5,   Vector((-0.72, -3.35, 1.02)), Vector((0.05, 0.08, 0.36))),
            (t_conc + 2.0,   Vector((-0.82, -3.15, 0.98)), Vector((0.06, 0.08, 0.38))),
            (t_bounce + 2.0, Vector((-0.68, -2.95, 0.96)), Vector((0.02, 0.08, 0.40))),
            (t_outro + 2.0,  Vector((-0.45, -3.30, 1.02)), Vector((0.05, 0.08, 0.38))),
            (dur_s + 1.0,    Vector((-0.55, -3.55, 1.05)), Vector((0.05, 0.08, 0.36))),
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

        # Sanftes Ein-/Ausfahren statt 1-Frame-Pop (Holztür ab t_wood, Stahlbetonwand ab t_conc)
        w_in = kit.ease_out_cubic(t_wood - 0.5, t_wood + 0.4, t) * (1.0 - kit.ease_in_out_cubic(t_conc - 0.6, t_conc - 0.05, t))
        c_in = kit.ease_out_cubic(t_conc - 0.2, t_conc + 0.6, t)
        wl["wood"].location = (0.06, 0.08, 0.36 + 1.25 * (1.0 - w_in))
        wl["concrete"].location = (0.06, 0.08, 0.36 + 1.25 * (1.0 - c_in))
        set_tree_hidden(wl["wood"], w_in <= 0.02)
        set_tree_hidden(wl["concrete"], c_in <= 0.02)

        # Im Schlussdrittel (ab ~41 s) zeigen schnellere, dichtere 5-GHz-Impulse noch stärkere Dämpfung an der Wand!
        hf_mode = kit.smoothstep(41.0, 43.0, t)
        wave_speed = 0.72 + 0.48 * hf_mode
        is_conc = c_in > 0.5

        # Funkwellen vom Router (-0.48) nach rechts (+0.68)
        for i, (tor, wmat) in enumerate(wl["waves_main"]):
            tor.hide_render = False
            u = ((t * wave_speed + i / len(wl["waves_main"])) % 1.0)
            x = -0.46 + 1.14 * u
            past_wall = x > 0.08
            atten = (0.12 if hf_mode > 0.5 else 0.22) if (is_conc and past_wall) else 1.0
            fade = math.sin(u * math.pi)
            kit.set_emission(wmat, 4.8 * fade * atten, (0.18, 0.88, 0.78))
            kit.set_alpha(wmat, 0.84 * fade * atten)
            tor.location = (x, 0.08, 0.42)
            sc = (0.48 + 0.72 * u) * (1.0 - 0.20 * hf_mode)
            tor.scale = (1.0, sc, sc)

        # Abgeprallte Wellen zurück ab Stahlbetonwand!
        bnc_on = kit.smoothstep(t_conc + 0.3, t_conc + 1.2, t)
        for i, (tor, bmat) in enumerate(wl["waves_bounce"]):
            tor.hide_render = bnc_on <= 0.02
            if bnc_on > 0.02:
                u = ((t * (0.85 + 0.35 * hf_mode) + i / len(wl["waves_bounce"])) % 1.0)
                x = 0.0 - 0.45 * u
                fade = math.sin(u * math.pi)
                kit.set_emission(bmat, 3.8 * fade * bnc_on, (1.0, 0.38, 0.42))
                kit.set_alpha(bmat, 0.75 * fade * bnc_on)
                tor.location = (x, 0.08, 0.42)
                sc = (0.65 + 0.45 * u) * (1.0 - 0.18 * hf_mode)
                tor.scale = (1.0, sc, sc)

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
