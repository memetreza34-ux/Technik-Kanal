"""Wisonaut Paket-03 Clip 05: Auto-Airbag (30 ms Aufblasen + kontrollierte Auslasslöcher).
Welt: Garage mit Betonboden & Warnstreifen (worlds.add_garage_world). Akzent: Gold ('gold').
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


def build_airbag_scene():
    root = bpy.data.objects.new("AirbagRoot", None)
    bpy.context.collection.objects.link(root)

    leather_dark = kit.make_mat("Wheel_Leather", (0.07, 0.075, 0.085), metallic=0.05, roughness=0.45)
    alu_trim = kit.make_mat("Wheel_Alu", (0.42, 0.45, 0.50), metallic=0.72, roughness=0.38)
    steel_shaft = kit.make_mat("Steel_Shaft", (0.58, 0.62, 0.68), metallic=0.88, roughness=0.30)
    fabric_mat = kit.make_mat("Airbag_Fabric", (0.88, 0.86, 0.82), metallic=0.0, roughness=0.68)
    igniter_gold = kit.make_mat("Igniter_Gold", (0.94, 0.72, 0.22), metallic=0.95, roughness=0.18)
    sensor_red = kit.make_mat("Crash_SensorRed", (0.94, 0.22, 0.26), metallic=0.1, roughness=0.28)
    sensor_glass = kit.make_mat("Crash_SensorGlass", (0.76, 0.88, 0.96), metallic=0.04, roughness=0.08, alpha=0.28)
    vent_dark = kit.make_mat("Vent_Port", (0.14, 0.16, 0.19), metallic=0.1, roughness=0.55)
    spark_mat = kit.make_mat("Spark_Gold", (1.0, 0.82, 0.28), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    gas_mat = kit.make_mat("Gas_Nitrogen", (1.0, 0.90, 0.58), metallic=0.0, roughness=0.2, emission=0.0, alpha=0.0)

    # Lenksäule + Prüfstand-Konsole in der Garage
    kit.add_box("Rig_Stand", (0.0, 0.28, 0.18), (0.54, 0.38, 0.36), leather_dark, bevel=0.02, parent=root)
    kit.add_cyl("Steering_Column", (0.0, 0.14, 0.42), 0.075, 0.46, steel_shaft, rot=(1.22, 0, 0), segs=28, parent=root)

    # Lenkrad-Gruppe (leicht geneigt Richtung Kamera)
    wheel_grp = bpy.data.objects.new("SteeringWheel", None)
    wheel_grp.location = (0.0, -0.06, 0.50)
    wheel_grp.rotation_euler = (-0.36, 0.0, 0.0)
    bpy.context.collection.objects.link(wheel_grp)
    wheel_grp.parent = root

    kit.add_torus("Wheel_Rim", (0.0, 0.0, 0.0), 0.34, 0.034, leather_dark, rot=(math.pi / 2, 0, 0), parent=wheel_grp)
    kit.add_box("Spoke_L", (-0.18, 0.0, -0.02), (0.26, 0.028, 0.052), alu_trim, bevel=0.008, parent=wheel_grp)
    kit.add_box("Spoke_R", (0.18, 0.0, -0.02), (0.26, 0.028, 0.052), alu_trim, bevel=0.008, parent=wheel_grp)
    kit.add_box("Spoke_B", (0.0, 0.0, -0.18), (0.060, 0.028, 0.26), alu_trim, bevel=0.008, parent=wheel_grp)

    # Naben-Gehäuse + Zündpille + Treibsatz (Sichtfenster in der Mitte statt Clipping-Durchdringung!)
    kit.add_cyl("Hub_Cup", (0.0, 0.04, 0.0), 0.14, 0.11, leather_dark, rot=(math.pi / 2, 0, 0), segs=32, parent=wheel_grp)
    igniter = kit.add_cyl("Igniter_Pill", (0.0, 0.015, 0.0), 0.042, 0.055, igniter_gold, rot=(math.pi / 2, 0, 0), segs=24, parent=wheel_grp)
    spark_core = kit.add_sphere("Igniter_Spark", (0.0, 0.01, 0.0), 0.048, spark_mat, segs=18, rings=12, parent=wheel_grp)
    spark_core.hide_render = True

    # Halbdurchsichtiges Cutaway-Sichtfenster auf den Klappen / Nabenrahmen, damit Zündpille innen sauber sichtbar ist!
    flap_top = bpy.data.objects.new("Hub_FlapTop", None)
    flap_top.location = (0.0, -0.045, 0.06)
    bpy.context.collection.objects.link(flap_top)
    flap_top.parent = wheel_grp
    kit.add_box("FlapTop_Mesh", (0.0, 0.0, -0.028), (0.19, 0.014, 0.068), sensor_glass, bevel=0.004, parent=flap_top)

    flap_bot = bpy.data.objects.new("Hub_FlapBot", None)
    flap_bot.location = (0.0, -0.045, -0.06)
    bpy.context.collection.objects.link(flap_bot)
    flap_bot.parent = wheel_grp
    kit.add_box("FlapBot_Mesh", (0.0, 0.0, 0.028), (0.19, 0.014, 0.068), sensor_glass, bevel=0.004, parent=flap_bot)

    # Crash-Beschleunigungssensor frei sichtbar links außen mit Glashaube für rote Trägheitsmasse!
    sensor_grp = bpy.data.objects.new("CrashSensor", None)
    sensor_grp.location = (-0.42, -0.14, 0.22)
    bpy.context.collection.objects.link(sensor_grp)
    sensor_grp.parent = root
    kit.add_box("Sensor_Base", (0.0, 0.0, -0.045), (0.16, 0.16, 0.02), alu_trim, bevel=0.005, parent=sensor_grp)
    kit.add_box("Sensor_GlassCap", (0.0, 0.0, 0.01), (0.14, 0.14, 0.09), sensor_glass, bevel=0.008, parent=sensor_grp)
    sensor_ball = kit.add_sphere("Sensor_Mass", (0.0, 0.02, 0.01), 0.034, sensor_red, segs=18, rings=12, parent=sensor_grp)
    sig_dot = kit.add_sphere("Trigger_Sig", (0.0, 0.0, 0.0), 0.022, spark_mat, segs=12, rings=8, parent=root)
    sig_dot.hide_render = True

    # Aufblasbares Gewebekissen KOMPLETT VOR dem Lenkradkranz (Pivot an y=-0.06, Kissen-Zentrum noch weiter vorne -> 0 Clipping!)
    bag_pivot = bpy.data.objects.new("Airbag_Pivot", None)
    bag_pivot.location = (0.0, -0.065, 0.0)
    bpy.context.collection.objects.link(bag_pivot)
    bag_pivot.parent = wheel_grp

    bag_obj = kit.add_sphere("Airbag_Cushion", (0.0, -0.195, 0.0), 0.25, fabric_mat, segs=30, rings=20, parent=bag_pivot)
    bag_pivot.scale = (0.05, 0.05, 0.05)
    bag_pivot.hide_render = True

    # Sichtbare dunkle Auslassloch-Ringe seitlich-hinten am Kissen (klar vor dem Lenkradkranz sichtbar!)
    kit.add_cyl("Vent_Port_R", (0.21, -0.14, 0.02), 0.038, 0.02, vent_dark, rot=(0, math.pi / 2, 0), segs=20, parent=bag_pivot)
    kit.add_cyl("Vent_Port_L", (-0.21, -0.14, 0.02), 0.038, 0.02, vent_dark, rot=(0, math.pi / 2, 0), segs=20, parent=bag_pivot)

    vents_l = [kit.add_torus(f"VentGasL_{i}", (-0.23, -0.14, 0.02), 0.035, 0.008, gas_mat, rot=(0, math.pi / 2, 0), parent=wheel_grp) for i in range(3)]
    vents_r = [kit.add_torus(f"VentGasR_{i}", (0.23, -0.14, 0.02), 0.035, 0.008, gas_mat, rot=(0, math.pi / 2, 0), parent=wheel_grp) for i in range(3)]

    vent_anchor = bpy.data.objects.new("Anchor_Vent", None)
    vent_anchor.location = (0.22, -0.20, 0.02)
    bpy.context.collection.objects.link(vent_anchor)
    vent_anchor.parent = wheel_grp

    return {
        "root": root,
        "wheel": wheel_grp,
        "igniter": igniter,
        "spark": spark_core,
        "flap_top": flap_top,
        "flap_bot": flap_bot,
        "sensor_grp": sensor_grp,
        "sensor_ball": sensor_ball,
        "sig_dot": sig_dot,
        "bag": bag_pivot,
        "vent_anchor": vent_anchor,
        "vents_l": vents_l,
        "vents_r": vents_r,
        "mats": {"spark": spark_mat, "gas": gas_mat},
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

    t_sensor = float(cues.get("sensor", 8.5))
    t_impact = float(cues.get("impact", 15.5))
    t_ignite = float(cues.get("ignite", 22.0))
    t_inflate = float(cues.get("inflate", 29.0))
    t_vent = float(cues.get("vent", 38.0))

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
    worlds.add_garage_world(z_floor=-0.02)

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    ab = build_airbag_scene()
    mats = ab["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("sensor", ab["sensor_grp"], (0.0, 0.0, 0.04))
    tracker.add("igniter", ab["igniter"], (0.0, 0.0, 0.0))
    tracker.add("bag", ab["vent_anchor"], (0.0, 0.0, 0.0))

    def apply_frame(f: int):
        t = (f - 1) / fps
        cam_kf = [
            (0.0,            Vector((0.45, -2.50, 0.90)),  Vector((0.0, 0.0, 0.44))),
            (t_sensor + 1.0, Vector((-0.68, -1.78, 0.54)), Vector((-0.36, -0.10, 0.24))),
            (t_impact + 2.5, Vector((-0.42, -1.82, 0.64)), Vector((-0.20, -0.08, 0.34))),
            (t_ignite + 1.5, Vector((0.36, -1.68, 0.80)),  Vector((0.0, -0.05, 0.50))),
            (t_inflate + 1.5,Vector((0.88, -1.88, 0.88)),  Vector((0.0, -0.18, 0.52))),
            (t_vent + 1.0,   Vector((1.35, -1.25, 0.78)),  Vector((0.05, -0.22, 0.50))),
            (dur_s + 1.0,    Vector((0.95, -2.05, 0.86)),  Vector((0.0, -0.15, 0.46))),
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

        # Sensor-Masse ruckt bei Aufprall ab t_impact nach vorne!
        imp = kit.ease_out_back(t_impact, t_impact + 0.35, t)
        ab["sensor_ball"].location = (0.0, 0.02 - 0.06 * imp, 0.01)

        sig_on = kit.smoothstep(t_impact + 0.2, t_impact + 1.5, t) * (1.0 - kit.smoothstep(t_ignite + 0.2, t_ignite + 0.6, t))
        kit.set_emission(mats["spark"], 7.2 * max(sig_on, kit.smoothstep(t_ignite - 0.1, t_ignite + 0.3, t)), (1.0, 0.82, 0.28))
        kit.set_alpha(mats["spark"], 0.95)
        ab["sig_dot"].hide_render = sig_on <= 0.02
        su = kit.smoothstep(t_impact + 0.2, t_ignite, t)
        ab["sig_dot"].location = (-0.42 + 0.42 * su, -0.14 + 0.08 * su, 0.22 + 0.28 * su)

        # Funke + Abdeckklappen springen auf!
        ign_p = kit.smoothstep(t_ignite, t_ignite + 0.25, t) * (1.0 - kit.smoothstep(t_inflate + 0.6, t_inflate + 1.5, t))
        ab["spark"].hide_render = ign_p <= 0.02
        ab["spark"].scale = (ign_p * 1.15, ign_p * 1.15, ign_p * 1.15)

        burst = kit.ease_out_cubic(t_inflate - 0.4, t_inflate + 0.35, t)
        ab["flap_top"].rotation_euler = (-1.45 * burst, 0.0, 0.0)
        ab["flap_bot"].rotation_euler = (1.45 * burst, 0.0, 0.0)

        # Airbag schießt komplett VOR den Kranz raus & bläst sich auf, ab t_vent sichtbar sanft eingedrückt
        if burst <= 0.02:
            ab["bag"].hide_render = True
        else:
            ab["bag"].hide_render = False
            soft = 1.0 - 0.24 * kit.smoothstep(t_vent + 0.3, t_vent + 2.2, t)
            sc = max(0.05, burst)
            ab["bag"].scale = (1.05 * sc, 0.72 * sc * soft, 1.0 * sc)

        # Auslasslöcher blasen Gaswolken seitlich-hinten frei sichtbar raus!
        v_on = kit.smoothstep(t_vent - 0.3, t_vent + 0.5, t)
        kit.set_emission(mats["gas"], 4.2 * v_on, (1.0, 0.90, 0.58))
        kit.set_alpha(mats["gas"], 0.78 * v_on)
        for idx, ring in enumerate(ab["vents_l"]):
            ring.hide_render = v_on <= 0.02
            u = ((t * 1.3 + idx / 3.0) % 1.0)
            ring.location = (-0.23 - 0.24 * u, -0.14 + 0.06 * u, 0.02)
            sc_r = 0.85 + 1.6 * u
            ring.scale = (sc_r, sc_r, 1.0)
        for idx, ring in enumerate(ab["vents_r"]):
            ring.hide_render = v_on <= 0.02
            u = ((t * 1.3 + idx / 3.0) % 1.0)
            ring.location = (0.23 + 0.24 * u, -0.14 + 0.06 * u, 0.02)
            sc_r = 0.85 + 1.6 * u
            ring.scale = (sc_r, sc_r, 1.0)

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
