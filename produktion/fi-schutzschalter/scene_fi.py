"""Wisonaut Paket-03 Clip 03: FI-Schutzschalter (Summenstromwandler im Bad-Verteiler).
Welt: Badezimmer mit Fliesen & Spiegel (worlds.add_bathroom_world). Akzent: Rot ('red').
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


def set_tree_hidden(obj, hidden: bool):
    obj.hide_render = hidden
    for ch in obj.children:
        set_tree_hidden(ch, hidden)


def _bezier_quad(p0, p1, p2, n: int = 18):
    pts = []
    for i in range(n):
        u = i / (n - 1)
        inv = 1.0 - u
        x = inv * inv * p0[0] + 2 * inv * u * p1[0] + u * u * p2[0]
        y = inv * inv * p0[1] + 2 * inv * u * p1[1] + u * u * p2[1]
        z = inv * inv * p0[2] + 2 * inv * u * p1[2] + u * u * p2[2]
        pts.append((x, y, z))
    return pts


def build_fi_scene():
    root = bpy.data.objects.new("FI_Root", None)
    bpy.context.collection.objects.link(root)

    case_grey = kit.make_mat("FI_Case", (0.84, 0.86, 0.89), metallic=0.04, roughness=0.34)
    inner_slate = kit.make_mat("FI_InnerSlate", (0.14, 0.16, 0.20), metallic=0.08, roughness=0.48)
    rail_metal = kit.make_mat("FI_DIN", (0.72, 0.76, 0.80), metallic=0.88, roughness=0.28)
    iron_core = kit.make_mat("FI_IronCore", (0.24, 0.27, 0.32), metallic=0.85, roughness=0.28)
    copper_mat = kit.make_mat("FI_Copper", (0.94, 0.48, 0.18), metallic=0.95, roughness=0.20)
    wire_brown = kit.make_mat("Wire_Phase", (0.48, 0.24, 0.12), metallic=0.1, roughness=0.45)
    wire_blue = kit.make_mat("Wire_Neutral", (0.12, 0.38, 0.78), metallic=0.1, roughness=0.45)
    lever_red = kit.make_mat("Lever_Red", (0.72, 0.08, 0.12), metallic=0.05, roughness=0.28)
    test_btn_mat = kit.make_mat("Test_Btn", (0.92, 0.93, 0.95), metallic=0.0, roughness=0.30)

    # Animierbare Strom- & Magnetfeld-Materialien (Akzent Rot!)
    elec_in_mat = kit.make_mat("Elec_Hin", (0.24, 0.86, 1.0), metallic=0.0, roughness=0.1, emission=4.6)
    elec_ret_mat = kit.make_mat("Elec_Rueck", (0.24, 0.86, 1.0), metallic=0.0, roughness=0.1, emission=4.6)
    fault_mat = kit.make_mat("Fault_Red", (1.0, 0.22, 0.28), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    core_mag_mat = kit.make_mat("Core_MagRed", (1.0, 0.24, 0.30), metallic=0.1, roughness=0.2, emission=0.0, alpha=0.0)

    # DIN-Hutschiene + dunkle Innen-Trägerplatte + heller Außenrahmen
    kit.add_box("DIN_Rail", (0.0, 0.18, 0.38), (1.35, 0.04, 0.16), rail_metal, bevel=0.005, parent=root)
    kit.add_box("FI_BackRim", (0.0, 0.11, 0.38), (0.74, 0.08, 0.80), case_grey, bevel=0.015, parent=root)
    kit.add_box("FI_InnerSlate", (0.0, 0.06, 0.38), (0.64, 0.04, 0.72), inner_slate, bevel=0.008, parent=root)

    # Realistische vordere Schutzschalter-Haube (deckt die gesamte Tiefe sauber ab!)
    cover_grp = bpy.data.objects.new("FI_Cover", None)
    cover_grp.location = (0.0, -0.14, 0.38)
    bpy.context.collection.objects.link(cover_grp)
    cover_grp.parent = root
    kit.add_box("FI_FrontBody", (0.0, 0.02, 0.0), (0.74, 0.20, 0.80), case_grey, bevel=0.015, parent=cover_grp)
    kit.add_box("FI_FaceMask", (0.0, -0.09, 0.02), (0.74, 0.04, 0.32), case_grey, bevel=0.012, parent=cover_grp)
    kit.add_box("FI_TestBtn", (0.20, -0.12, 0.18), (0.10, 0.04, 0.08), test_btn_mat, bevel=0.006, parent=cover_grp)
    kit.add_box("FI_LabelStrip", (-0.08, -0.115, 0.18), (0.34, 0.01, 0.06), inner_slate, parent=cover_grp)

    # Kipp-Hebel mittig (z=0.50), Schaltkontakte frei sichtbar darüber (z=0.60..0.70)!
    lever_grp = bpy.data.objects.new("FI_Lever", None)
    lever_grp.location = (0.0, -0.12, 0.50)
    bpy.context.collection.objects.link(lever_grp)
    lever_grp.parent = root
    kit.add_box("Lever_Knob", (0.0, -0.06, 0.02), (0.20, 0.11, 0.06), lever_red, bevel=0.010, parent=lever_grp)

    # Schaltkontakt-Brücken OBEN frei sichtbar (schwingen beim Auslösen mit klarem Luftspalt auf!)
    brk_hin_grp = bpy.data.objects.new("Breaker_Hin", None)
    brk_hin_grp.location = (-0.06, 0.0, 0.60)
    bpy.context.collection.objects.link(brk_hin_grp)
    brk_hin_grp.parent = root
    kit.add_box("BrkBar_Hin", (0.0, 0.0, 0.055), (0.018, 0.018, 0.12), copper_mat, bevel=0.003, parent=brk_hin_grp)

    brk_ret_grp = bpy.data.objects.new("Breaker_Ret", None)
    brk_ret_grp.location = (0.06, 0.0, 0.60)
    bpy.context.collection.objects.link(brk_ret_grp)
    brk_ret_grp.parent = root
    kit.add_box("BrkBar_Ret", (0.0, 0.0, 0.055), (0.018, 0.018, 0.12), copper_mat, bevel=0.003, parent=brk_ret_grp)

    # Summenstromwandler-Ringkern (Mitte, leicht schräg geneigt damit man Ring + Drähte sofort sieht!)
    core_tor = kit.add_torus("FI_ToroidCore", (0.0, 0.0, 0.28), 0.150, 0.036, iron_core, rot=(math.radians(26), 0, 0), parent=root)
    core_glow_tor = kit.add_torus("FI_CoreGlow", (0.0, 0.0, 0.28), 0.150, 0.042, core_mag_mat, rot=(math.radians(26), 0, 0), parent=root)

    # Hinleiter (unten durch Ring bis z=0.60 + Kontaktstück ab z=0.71 hoch) & Rückleiter
    hin_lower_pts = [(-0.06, -0.01, -0.02), (-0.06, 0.0, 0.28), (-0.06, 0.0, 0.60)]
    hin_upper_pts = [(-0.06, 0.0, 0.71), (-0.06, 0.0, 0.80)]
    ret_lower_pts = [(0.06, 0.0, 0.60), (0.06, 0.0, 0.28), (0.06, -0.01, -0.02)]
    ret_upper_pts = [(0.06, 0.0, 0.80), (0.06, 0.0, 0.71)]
    kit.add_curve_tube("Wire_Hin_Lo", hin_lower_pts, 0.011, wire_brown, res=6, parent=root)
    kit.add_curve_tube("Wire_Hin_Hi", hin_upper_pts, 0.011, wire_brown, res=6, parent=root)
    kit.add_curve_tube("Wire_Ret_Lo", ret_lower_pts, 0.011, wire_blue, res=6, parent=root)
    kit.add_curve_tube("Wire_Ret_Hi", ret_upper_pts, 0.011, wire_blue, res=6, parent=root)

    # Durchgehende Pfad-Listen für fließende Stromkugeln
    hin_pts = [(-0.06, -0.01, -0.02), (-0.06, 0.0, 0.28), (-0.06, 0.0, 0.78)]
    ret_pts = [(0.06, 0.0, 0.78), (0.06, 0.0, 0.28), (0.06, -0.01, -0.02)]

    # Klar erkennbare 3. Auslöse-Kupferspule (8 volle Windungen um den rechten Schenkel des Eisenrings!)
    coil_pts = []
    tilt_x = math.radians(26)
    ct, st = math.cos(tilt_x), math.sin(tilt_x)
    for k in range(36):
        u = k / 35.0
        ang = -0.35 + u * 0.70
        phi = u * 7.5 * 2.0 * math.pi
        r_w = 0.044
        lx = (0.150 + r_w * math.cos(phi)) * math.cos(ang)
        ly = (0.150 + r_w * math.cos(phi)) * math.sin(ang)
        lz = r_w * math.sin(phi)
        # Rotation um X wie core_tor
        wx = lx
        wy = ly * ct - lz * st
        wz = 0.28 + ly * st + lz * ct
        coil_pts.append((wx, wy, wz))
    kit.add_curve_tube("Trip_Coil", coil_pts, 0.0085, copper_mat, res=4, parent=root)
    # Auslöse-Magnetanker + mechanisches Gestänge hoch zum Schaltkontakt
    trip_latch = kit.add_box("Trip_Solenoid", (0.20, -0.01, 0.48), (0.06, 0.06, 0.11), copper_mat, bevel=0.006, parent=root)
    kit.add_curve_tube("Trip_Leads", [(0.16, -0.01, 0.34), (0.20, -0.01, 0.43)], 0.006, copper_mat, res=4, parent=root)
    kit.add_box("Trip_LinkRod", (0.06, 0.0, 0.61), (0.26, 0.012, 0.012), rail_metal, parent=root)

    # Fehlerstrom-Pfad dicht gesampelt (damit Kugeln exakt 100% auf dem Bogen liegen!)
    fault_pts = _bezier_quad((-0.06, 0.0, 0.68), (0.25, -0.04, 0.54), (0.34, -0.06, 0.02), n=18)
    fault_tube = kit.add_curve_tube("Fault_Path", fault_pts, 0.009, fault_mat, res=4, parent=root)

    # Exakte Ankerpunkte für saubere Zeigelinien
    core_anchor = bpy.data.objects.new("Anchor_Core", None)
    core_anchor.location = (-0.11, -0.08, 0.25)
    bpy.context.collection.objects.link(core_anchor)
    core_anchor.parent = root

    fault_anchor = bpy.data.objects.new("Anchor_Fault", None)
    fault_anchor.location = fault_pts[9]
    bpy.context.collection.objects.link(fault_anchor)
    fault_anchor.parent = root

    trip_anchor = bpy.data.objects.new("Anchor_Trip", None)
    trip_anchor.location = (0.16, -0.04, 0.29)
    bpy.context.collection.objects.link(trip_anchor)
    trip_anchor.parent = root

    hin_dots = [kit.add_sphere(f"HinDot_{i}", (0, 0, 0), 0.022, elec_in_mat, segs=12, rings=8, parent=root) for i in range(5)]
    ret_dots = [kit.add_sphere(f"RetDot_{i}", (0, 0, 0), 0.022, elec_ret_mat, segs=12, rings=8, parent=root) for i in range(5)]
    fault_dots = [kit.add_sphere(f"FltDot_{i}", (0, 0, 0), 0.021, fault_mat, segs=12, rings=8, parent=root) for i in range(4)]

    return {
        "root": root,
        "cover": cover_grp,
        "lever": lever_grp,
        "brk_hin": brk_hin_grp,
        "brk_ret": brk_ret_grp,
        "core_tor": core_tor,
        "core_glow": core_glow_tor,
        "trip": trip_latch,
        "core_anchor": core_anchor,
        "fault_anchor": fault_anchor,
        "trip_anchor": trip_anchor,
        "hin_pts": hin_pts,
        "ret_pts": ret_pts,
        "fault_pts": fault_pts,
        "fault_tube": fault_tube,
        "hin_dots": hin_dots,
        "ret_dots": ret_dots,
        "fault_dots": fault_dots,
        "mats": {"ret": elec_ret_mat, "fault": fault_mat, "core_mag": core_mag_mat},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1560)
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

    t_open = float(cues.get("open", 5.5))
    t_bal = float(cues.get("balanced", 11.5))
    t_fault = float(cues.get("fault", 22.0))
    t_mag = float(cues.get("mag", 30.0))
    t_trip = float(cues.get("trip", 40.0))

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
    worlds.add_bathroom_world(z_floor=-0.08)

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    fi = build_fi_scene()
    mats = fi["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("core", fi["core_anchor"], (0.0, 0.0, 0.0))
    tracker.add("fault", fi["fault_anchor"], (0.0, 0.0, 0.0))
    tracker.add("trip", fi["trip_anchor"], (0.0, 0.0, 0.0))

    def apply_frame(f: int):
        t = (f - 1) / fps

        cam_kf = [
            (0.0,          Vector((0.35, -2.55, 0.72)), Vector((0.0, 0.0, 0.38))),
            (t_open + 1.5, Vector((-0.25, -2.05, 0.70)), Vector((0.0, 0.0, 0.38))),
            (t_bal + 2.0,  Vector((0.20, -1.85, 0.68)), Vector((0.0, 0.0, 0.38))),
            (t_fault + 2.0,Vector((0.32, -2.05, 0.66)), Vector((0.08, 0.0, 0.34))),
            (t_trip + 1.5, Vector((-0.28, -2.25, 0.74)), Vector((0.0, 0.0, 0.38))),
            (dur_s + 1.0,  Vector((0.32, -2.55, 0.74)), Vector((0.0, 0.0, 0.38))),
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

        # Abdeckung abheben
        op = kit.ease_in_out_cubic(t_open - 0.3, t_open + 1.0, t)
        fi["cover"].location = (0.0, -0.14 - 0.55 * op, 0.38 + 0.35 * op)
        set_tree_hidden(fi["cover"], op > 0.65)

        # Schalter + BEIDE Schaltkontakte schnappen ab t_trip mit klarem Luftspalt auf!
        tripped = kit.ease_out_back(t_trip, t_trip + 0.35, t)
        fi["lever"].rotation_euler = (-0.35 + 0.95 * tripped, 0.0, 0.0)
        fi["brk_hin"].rotation_euler = (0.0, -0.82 * tripped, 0.0)
        fi["brk_ret"].rotation_euler = (0.0, 0.82 * tripped, 0.0)

        # Stromfluss stoppt schlagartig nach trip!
        power_on = 1.0 - kit.smoothstep(t_trip + 0.15, t_trip + 0.45, t)
        for i, d in enumerate(fi["hin_dots"]):
            d.hide_render = power_on <= 0.05
            u = ((t * 0.9 + i / 5.0) % 1.0)
            pos, _ = kit.eval_curve(fi["hin_pts"], u)
            d.location = pos

        fault_on = kit.smoothstep(t_fault - 0.2, t_fault + 0.4, t) * power_on
        # Bei Fehlerstrom sichtbar etwas dünnerer Rücklauf (bleibt aber größer als Wire-Radius 0.011!)
        ret_sc = 1.0 - 0.22 * fault_on
        for i, d in enumerate(fi["ret_dots"]):
            d.hide_render = power_on <= 0.05
            u = ((t * 0.9 + i / 5.0) % 1.0)
            pos, _ = kit.eval_curve(fi["ret_pts"], u)
            d.location = pos
            d.scale = (ret_sc, ret_sc, ret_sc)

        kit.set_emission(mats["fault"], 5.8 * fault_on, (1.0, 0.22, 0.28))
        kit.set_alpha(mats["fault"], 0.88 * fault_on)
        fi["fault_tube"].hide_render = fault_on <= 0.02
        for i, d in enumerate(fi["fault_dots"]):
            d.hide_render = fault_on <= 0.05
            u = ((t * 1.1 + i / 4.0) % 1.0)
            pos, _ = kit.eval_curve(fi["fault_pts"], u)
            d.location = pos

        # Restmagnetfeld im Eisenring ab t_mag!
        mag_on = kit.smoothstep(t_mag - 0.3, t_mag + 0.5, t) * power_on
        kit.set_emission(mats["core_mag"], 5.2 * mag_on * (0.7 + 0.3 * math.sin(t * 14.0)), (1.0, 0.26, 0.32))
        kit.set_alpha(mats["core_mag"], 0.85 * mag_on)
        fi["core_glow"].hide_render = mag_on <= 0.02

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
