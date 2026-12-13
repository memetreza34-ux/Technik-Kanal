"""Wisonaut Clip 06 (Paket-02): Einparkhilfe im Auto (Ultraschall & Echo-Laufzeit).
Einheitlicher Akzent: Gold ('gold'). Blender 5.2 EEVEE + 2K Studio-HDRI.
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


def build_parking_sensor_scene():
    root = bpy.data.objects.new("ParkingRoot", None)
    bpy.context.collection.objects.link(root)

    # Materialien
    car_paint = kit.make_mat("Car_PaintMetallic", (0.14, 0.19, 0.28), metallic=0.82, roughness=0.22)
    bumper_trim = kit.make_mat("Bumper_TrimDark", (0.04, 0.045, 0.055), metallic=0.18, roughness=0.45)
    alu_mat = kit.make_mat("Sensor_Alu", (0.80, 0.84, 0.88), metallic=0.95, roughness=0.18)
    piezo_brass = kit.make_mat("Sensor_Brass", (0.94, 0.72, 0.22), metallic=0.95, roughness=0.18)
    ceramic_disc = kit.make_mat("Sensor_Ceramic", (0.90, 0.89, 0.86), metallic=0.0, roughness=0.28)
    wall_concrete = kit.make_mat("Garage_Concrete", (0.42, 0.43, 0.45), metallic=0.0, roughness=0.78)
    wall_stripe = kit.make_mat("Garage_Stripe", (0.94, 0.72, 0.16), metallic=0.0, roughness=0.55)
    pcb_mat = kit.make_mat("Car_PCB", (0.02, 0.18, 0.09), metallic=0.15, roughness=0.30)
    ic_mat = kit.make_mat("Car_IC", (0.03, 0.032, 0.038), metallic=0.2, roughness=0.28)

    # Animierbare Physik-Materialien (Akzent: Gold!)
    tx_wave_mat = kit.make_mat("US_TX_Gold", (1.0, 0.80, 0.24), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    rx_echo_mat = kit.make_mat("US_RX_Echo", (1.0, 0.96, 0.76), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    sig_mat = kit.make_mat("US_Signal", (1.0, 0.80, 0.24), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    piezo_glow = kit.make_mat("Piezo_Glow", (1.0, 0.82, 0.24), metallic=0.2, roughness=0.2, emission=0.0, alpha=0.0)

    # =========================================================================
    # 1. STOSSSTANGE (links bei x = -0.58, zeigt nach +X zur Wand!)
    # =========================================================================
    bumper_grp = bpy.data.objects.new("CarBumper", None)
    bumper_grp.location = (-0.58, 0.0, 0.22)
    bpy.context.collection.objects.link(bumper_grp)
    bumper_grp.parent = root

    # Lackierte Stoßstangen-Blende (vorne offen / Cutaway beim Sensor!)
    kit.add_box("Bumper_Top", (0.0, 0.0, 0.22), (0.14, 0.88, 0.22), car_paint, bevel=0.025, parent=bumper_grp)
    kit.add_box("Bumper_Bottom", (0.0, 0.0, -0.18), (0.14, 0.88, 0.16), bumper_trim, bevel=0.020, parent=bumper_grp)
    kit.add_box("Bumper_BackSide", (0.0, 0.28, 0.02), (0.14, 0.32, 0.24), car_paint, bevel=0.015, parent=bumper_grp)
    kit.add_box("Bumper_FrontSide", (0.0, -0.28, 0.02), (0.14, 0.32, 0.24), car_paint, bevel=0.015, parent=bumper_grp)

    # Aufgeschnittenes Ultraschallsensor-Gehäuse in der Mitte
    sensor_grp = bpy.data.objects.new("USSensor", None)
    sensor_grp.location = (0.0, 0.0, 0.02)
    bpy.context.collection.objects.link(sensor_grp)
    sensor_grp.parent = bumper_grp
    kit.add_cyl("Sensor_OuterRing", (0.068, 0.0, 0.0), 0.062, 0.028, alu_mat, rot=(0, math.pi / 2, 0), segs=36, parent=sensor_grp)
    kit.add_cyl("Sensor_Body", (-0.01, 0.0, 0.0), 0.056, 0.14, bumper_trim, rot=(0, math.pi / 2, 0), segs=36, parent=sensor_grp)
    # Piezo-Membran (vibriert beim Senden & Empfangen!)
    piezo_disc = kit.add_cyl("Piezo_Membrane", (0.072, 0.0, 0.0), 0.044, 0.010, piezo_brass, rot=(0, math.pi / 2, 0), segs=36, parent=sensor_grp)
    kit.add_cyl("Piezo_Core", (0.078, 0.0, 0.0), 0.028, 0.005, ceramic_disc, rot=(0, math.pi / 2, 0), segs=32, parent=sensor_grp)
    piezo_ring = kit.add_torus("Piezo_GlowRing", (0.082, 0.0, 0.0), 0.048, 0.004, piezo_glow, rot=(0, math.pi / 2, 0), parent=sensor_grp)

    # Kleine Bordcomputer-Platine hinter der Stoßstange
    kit.add_box("Car_PCB_Board", (-0.16, 0.0, 0.02), (0.02, 0.22, 0.16), pcb_mat, bevel=0.003, parent=bumper_grp)
    ecu_chip = kit.add_box("Car_ECU_Chip", (-0.14, 0.0, 0.02), (0.02, 0.08, 0.08), ic_mat, bevel=0.002, parent=bumper_grp)
    kit.add_curve_tube("Sensor_Cable", [(-0.07, 0.0, 0.02), (-0.14, 0.0, 0.02)], 0.008, piezo_brass, res=6, parent=bumper_grp)

    # Signal-Puls-Kugel (zwischen Sensor und Bordcomputer)
    sig_pulse = kit.add_sphere("ECU_SigPulse", (0.0, 0.0, 0.0), 0.016, sig_mat, segs=14, rings=10, parent=bumper_grp)
    sig_pulse.hide_render = True

    # =========================================================================
    # 2. GARAGENWAND (rechts, fährt beim Parken näher heran!)
    # =========================================================================
    wall_grp = bpy.data.objects.new("GarageWall", None)
    wall_grp.location = (0.68, 0.0, 0.24)
    bpy.context.collection.objects.link(wall_grp)
    wall_grp.parent = root
    kit.add_box("Wall_Slab", (0.0, 0.0, 0.0), (0.14, 1.05, 0.72), wall_concrete, bevel=0.012, parent=wall_grp)
    # Warnstreifen an der Garagenwand
    kit.add_box("Wall_Stripe1", (-0.072, 0.0, -0.06), (0.008, 1.02, 0.07), wall_stripe, parent=wall_grp)
    kit.add_box("Wall_Stripe2", (-0.072, 0.0, 0.10), (0.008, 1.02, 0.04), wall_stripe, parent=wall_grp)

    # =========================================================================
    # 3. ULTRASCHALL-SENDEWELLEN (Gold) & ECHO-RÜCKWELLEN (Hellgold/Weiß)
    # =========================================================================
    tx_waves = []
    for i in range(4):
        wmat = kit.make_mat(f"US_TX_{i}", (1.0, 0.80, 0.24), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"TXWave_{i}", (0.0, 0.0, 0.24), 0.08, 0.0065, wmat, rot=(0, math.pi / 2, 0), parent=root)
        tor.visible_shadow = False
        tor.hide_render = True
        tx_waves.append((tor, wmat))

    rx_waves = []
    for i in range(4):
        wmat = kit.make_mat(f"US_RX_{i}", (1.0, 0.95, 0.72), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"RXWave_{i}", (0.0, 0.0, 0.24), 0.08, 0.0052, wmat, rot=(0, math.pi / 2, 0), parent=root)
        tor.visible_shadow = False
        tor.hide_render = True
        rx_waves.append((tor, wmat))

    # Messlinie am Boden zwischen Stoßstange und Wand
    dist_bar = kit.add_box("Dist_Bar", (0.0, 0.0, 0.0), (1.0, 0.012, 0.008), tx_wave_mat, parent=root)
    dist_bar.hide_render = True

    return {
        "root": root,
        "bumper_grp": bumper_grp,
        "sensor_grp": sensor_grp,
        "piezo_disc": piezo_disc,
        "piezo_ring": piezo_ring,
        "ecu_chip": ecu_chip,
        "sig_pulse": sig_pulse,
        "wall_grp": wall_grp,
        "tx_waves": tx_waves,
        "rx_waves": rx_waves,
        "dist_bar": dist_bar,
        "mats": {
            "tx": tx_wave_mat,
            "rx": rx_echo_mat,
            "sig": sig_mat,
            "piezo_glow": piezo_glow,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1680)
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

    t_piezo = float(cues.get("piezo", 8.5))
    t_tx = float(cues.get("tx", 14.0))
    t_echo = float(cues.get("echo", 23.0))
    t_sig = float(cues.get("signal", 30.0))
    t_calc = float(cues.get("calc", 35.0))
    t_close = float(cues.get("close", 43.0))
    t_outro = float(cues.get("outro", 49.0))

    scene = kit.setup_scene(
        theme="black",
        width=args.width,
        height=args.height,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=0.06,
        bloom=True,
        denoise=False,
        engine="EEVEE",
    )
    kit.setup_hero_lights()
    kit.add_black_stage(z_floor=-0.095, size=120.0)

    cam, target = kit.setup_camera(scene, lens=35.0, dof=False)
    ps = build_parking_sensor_scene()
    mats = ps["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("sensor", ps["sensor_grp"], (0.06, 0.0, 0.02))
    tracker.add("wall", ps["wall_grp"], (-0.07, 0.0, 0.04))
    tracker.add("ecu", ps["ecu_chip"], (0.0, 0.0, 0.04))

    def apply_frame(f: int):
        t = (f - 1) / fps

        # Wand rückt ab t_close deutlich näher heran!
        wall_move = kit.ease_in_out_cubic(t_close, t_close + 4.0, t) * (1.0 - kit.ease_in_out_cubic(t_outro + 2.0, dur_s + 0.5, t))
        wall_x = 0.68 - 0.34 * wall_move
        ps["wall_grp"].location = (wall_x, 0.0, 0.24)
        sensor_x = -0.50
        gap = wall_x - 0.07 - sensor_x

        cam_kf = [
            (0.0,          Vector((0.05, -3.55, 1.08)), Vector((0.04, 0.0, 0.24))),
            (t_piezo + 1.0,Vector((-0.45, -2.25, 0.86)),Vector((-0.46, 0.0, 0.24))),
            (t_tx + 2.0,   Vector((0.06, -3.45, 1.08)), Vector((0.04, 0.0, 0.24))),
            (t_echo + 2.0, Vector((0.18, -3.35, 1.10)), Vector((0.04, 0.0, 0.24))),
            (t_sig + 1.5,  Vector((-0.72, -2.35, 0.92)),Vector((-0.56, 0.0, 0.24))),
            (t_close + 2.0,Vector((0.02, -3.05, 1.02)), Vector((-0.08, 0.0, 0.24))),
            (dur_s + 1.0,  Vector((0.06, -3.55, 1.10)), Vector((0.04, 0.0, 0.24))),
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

        # Piezo-Membran Vibration & Leuchtring
        pv_on = kit.smoothstep(t_piezo - 0.5, t_piezo + 0.5, t)
        ps["piezo_disc"].location = (0.072 + 0.008 * pv_on * math.sin(t * 60.0), 0.0, 0.0)
        kit.set_emission(mats["piezo_glow"], 6.0 * pv_on * (0.65 + 0.35 * math.sin(t * 16.0)), (1.0, 0.80, 0.24))
        kit.set_alpha(mats["piezo_glow"], 0.90 * pv_on)
        ps["piezo_ring"].hide_render = pv_on <= 0.01

        # Ultraschall-Sendewellen (Sensor -> Wand)
        speed = 0.85 + 0.85 * wall_move
        tx_on = kit.smoothstep(t_tx - 0.3, t_tx + 0.5, t)
        for i, (tor, wmat) in enumerate(ps["tx_waves"]):
            tor.hide_render = tx_on <= 0.01
            if tx_on > 0.01:
                u = ((t * speed + i / 4.0) % 1.0)
                fade = math.sin(u * math.pi)
                kit.set_emission(wmat, 5.5 * tx_on * fade, (1.0, 0.80, 0.24))
                kit.set_alpha(wmat, 0.82 * tx_on * fade)
                tor.location = (sensor_x + gap * u, 0.0, 0.24)
                sc = 0.65 + 1.45 * u
                tor.scale = (1.0, sc, sc)

        # Echo-Rückwellen (Wand -> Sensor)
        rx_on = kit.smoothstep(t_echo - 0.4, t_echo + 0.5, t)
        for i, (tor, wmat) in enumerate(ps["rx_waves"]):
            tor.hide_render = rx_on <= 0.01
            if rx_on > 0.01:
                u = ((t * speed + i / 4.0 + 0.5) % 1.0)
                fade = math.sin(u * math.pi)
                kit.set_emission(wmat, 4.6 * rx_on * fade, (1.0, 0.96, 0.74))
                kit.set_alpha(wmat, 0.72 * rx_on * fade)
                tor.location = (wall_x - 0.07 - gap * u, 0.0, 0.24)
                sc = 1.95 - 1.25 * u
                tor.scale = (1.0, sc, sc)

        # Elektrisches Signal Sensor -> Bordcomputer
        sig_on = kit.smoothstep(t_sig - 0.3, t_sig + 0.4, t)
        kit.set_emission(mats["sig"], 7.5 * sig_on, (1.0, 0.80, 0.24))
        kit.set_alpha(mats["sig"], 0.95 * sig_on)
        ps["sig_pulse"].hide_render = sig_on <= 0.01
        su = (t * 1.4 * speed) % 1.0
        ps["sig_pulse"].location = (-0.07 - 0.07 * su, 0.0, 0.02)

        # Distanz-Messlinie am Boden
        d_on = kit.smoothstep(t_calc - 0.3, t_calc + 0.5, t)
        kit.set_emission(mats["tx"], 4.2 * d_on, (1.0, 0.80, 0.24))
        kit.set_alpha(mats["tx"], 0.78 * d_on)
        ps["dist_bar"].hide_render = d_on <= 0.01
        ps["dist_bar"].location = (sensor_x + gap * 0.5, 0.0, 0.015)
        ps["dist_bar"].scale = (max(0.05, gap), 1.0, 1.0)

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
        print(f"TRACKS_SAVED: {out_dir.parent / 'tracks.json'}")


if __name__ == "__main__":
    main()
