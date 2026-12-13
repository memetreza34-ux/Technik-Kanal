"""5-Sekunden Cycles-Metal-Showcase: Optischer Rauchmelder (Streulicht-Prinzip).
Demonstriert Apple M4 Cycles Metal GPU + 85mm Makrolinse + 2K Studio-HDRI + TrackRecorder.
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


def build_smoke_detector(m: dict):
    """Hochdetaillierte aufgeschnittene Rauchmelder-Messkammer auf grüner Leiterplatte."""
    root = bpy.data.objects.new("SmokeDetector", None)
    bpy.context.collection.objects.link(root)

    pcb_mat = kit.make_mat("PCB_Green", (0.015, 0.14, 0.065), metallic=0.12, roughness=0.28)
    solder_gold = kit.make_mat("PCB_Gold", (0.94, 0.72, 0.18), metallic=0.96, roughness=0.18)
    chamber_dark = kit.make_mat("ChamberAnodized", (0.025, 0.028, 0.035), metallic=0.35, roughness=0.36)
    alu_mat = kit.make_mat("BrushedAlu", (0.78, 0.82, 0.88), metallic=0.96, roughness=0.20)
    chrome_mat = kit.make_mat("PolishedChrome", (0.90, 0.93, 0.97), metallic=0.98, roughness=0.12)
    lens_glass = kit.make_mat("LensGlass", (0.75, 0.92, 1.0), metallic=0.0, roughness=0.05, alpha=0.32)
    ic_mat = kit.make_mat("IC_Mat", (0.03, 0.032, 0.038), metallic=0.1, roughness=0.32)
    cap_blue = kit.make_mat("CapBlue", (0.04, 0.18, 0.55), metallic=0.25, roughness=0.24)

    # Leuchtmaterialien (animierbar!)
    beam_mat = kit.make_mat("IR_Beam", (0.08, 0.88, 1.0), metallic=0.0, roughness=0.1, emission=5.5, alpha=0.78)
    scatter_mat = kit.make_mat("Scatter_Beam", (1.0, 0.78, 0.18), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    led_status = kit.make_mat("Status_LED", (0.08, 0.92, 0.45), metallic=0.0, roughness=0.15, emission=4.0)
    smoke_mat = kit.make_mat("SmokePuff", (0.72, 0.80, 0.88), metallic=0.0, roughness=0.75, emission=0.20, alpha=0.18)
    smoke_lit_mat = kit.make_mat("SmokeLit", (0.65, 0.96, 1.0), metallic=0.0, roughness=0.55, emission=1.8, alpha=0.28)

    # 1. Runde Haupt-Platine (PCB) mit Goldrand & Befestigungsschrauben
    kit.add_cyl("PCB_Disc", (0.0, 0.0, -0.025), 0.245, 0.014, pcb_mat, segs=64, parent=root)
    kit.add_torus("PCB_GoldRing", (0.0, 0.0, -0.018), 0.236, 0.004, solder_gold, parent=root)

    for ang in (0.6, 2.5, 3.8, 5.6):
        bx, by = 0.215 * math.cos(ang), 0.215 * math.sin(ang)
        parts.add_hex_bolt(f"PCB_Bolt_{ang:.1f}", (bx, by, -0.014), 0.011, chrome_mat, rot=(0, 0, 0), parent=root)

    # Kleine Elektronik-Details vorne auf der Platine (Mikrocontroller + Kondensatoren + Leiterbahnen)
    kit.add_box("PCB_Chip", (0.145, -0.095, -0.010), (0.046, 0.046, 0.012), ic_mat, bevel=0.002, rot=(0, 0, 0.35), parent=root)
    for k in range(-2, 3):
        kit.add_box(f"IC_PinL_{k}", (0.120, -0.095 + k * 0.008, -0.014), (0.014, 0.003, 0.004), solder_gold, parent=root)
        kit.add_box(f"IC_PinR_{k}", (0.170, -0.095 + k * 0.008, -0.014), (0.014, 0.003, 0.004), solder_gold, parent=root)
    kit.add_cyl("PCB_Cap1", (-0.155, -0.115, 0.006), 0.018, 0.044, cap_blue, segs=24, parent=root)
    kit.add_cyl("PCB_Cap1Top", (-0.155, -0.115, 0.029), 0.016, 0.003, alu_mat, segs=24, parent=root)
    kit.add_cyl("PCB_Cap2", (-0.115, -0.148, 0.002), 0.014, 0.036, cap_blue, segs=24, parent=root)
    kit.add_cyl("PCB_Cap2Top", (-0.115, -0.148, 0.021), 0.012, 0.003, alu_mat, segs=24, parent=root)

    # Piezo-Alarmsummer-Scheibe hinten rechts auf der Platine
    piezo = kit.add_cyl("Piezo_Brass", (0.135, 0.115, -0.012), 0.046, 0.008, solder_gold, segs=36, parent=root)
    kit.add_cyl("Piezo_Core", (0.135, 0.115, -0.007), 0.028, 0.005, alu_mat, segs=32, parent=root)

    # Status-/Alarm-LED-Ring ganz vorne an der Kante
    alarm_ring = kit.add_torus("Alarm_Ring", (0.0, -0.188, -0.010), 0.018, 0.006, led_status, parent=root)
    kit.add_sphere("Alarm_Dome", (0.0, -0.188, -0.006), 0.014, led_status, segs=20, rings=12, parent=root)

    # 2. Aufgeschnittene optische Messkammer (Labyrinth-Lamellen auf der Rück-/Seitenhälfte)
    kit.add_cyl("Chamber_Base", (0.0, 0.015, -0.012), 0.135, 0.012, chamber_dark, segs=48, parent=root)
    for i in range(11):
        ang = -0.35 + (i / 10.0) * (math.pi + 0.70)  # Bogen hinten & seitlich, vorne komplett offen für Blick!
        lx = 0.125 * math.cos(ang)
        ly = 0.015 + 0.125 * math.sin(ang)
        kit.add_box(f"Labyrinth_Fin_{i}", (lx, ly, 0.028), (0.010, 0.036, 0.068), chamber_dark, bevel=0.002, rot=(0, 0, ang + 0.55), parent=root)

    # Licht-Trennblende zwischen LED und Fotodiode (verhindert direkten Lichteinfall!)
    kit.add_box("Optical_Baffle", (-0.042, -0.022, 0.022), (0.012, 0.068, 0.056), chamber_dark, bevel=0.002, rot=(0, 0, -0.55), parent=root)

    # 3. Infrarot-LED links (zeigt waagerecht nach rechts durch die Kammer)
    led_mod = bpy.data.objects.new("IR_LED_Module", None)
    led_mod.location = (-0.115, 0.025, 0.032)
    bpy.context.collection.objects.link(led_mod)
    led_mod.parent = root
    kit.add_cyl("LED_Housing", (0.0, 0.0, 0.0), 0.024, 0.044, alu_mat, rot=(0, math.pi / 2, 0), segs=28, parent=led_mod)
    kit.add_cyl("LED_Ring", (0.022, 0.0, 0.0), 0.020, 0.008, chrome_mat, rot=(0, math.pi / 2, 0), segs=28, parent=led_mod)
    kit.add_sphere("LED_Lens", (0.026, 0.0, 0.0), 0.016, lens_glass, segs=22, rings=14, parent=led_mod)
    kit.add_sphere("LED_Core", (0.020, 0.0, 0.0), 0.008, beam_mat, segs=16, rings=10, parent=led_mod)

    # Haupt-Infrarot-Lichtstrahl (schießt geradeaus an der Fotodiode vorbei!)
    main_beam = kit.add_cyl("IR_MainBeam", (0.005, 0.025, 0.032), 0.0075, 0.215, beam_mat, rot=(0, math.pi / 2, 0), segs=24, parent=root)

    # 4. Fotodiode / Lichtsensor vorne-unten (90°-Winkel zum Hauptstrahl!)
    sensor_mod = bpy.data.objects.new("Photodiode_Module", None)
    sensor_mod.location = (0.005, -0.095, 0.032)
    bpy.context.collection.objects.link(sensor_mod)
    sensor_mod.parent = root
    kit.add_cyl("Sensor_Housing", (0.0, 0.0, 0.0), 0.024, 0.040, chrome_mat, rot=(math.pi / 2, 0, 0), segs=28, parent=sensor_mod)
    kit.add_cyl("Sensor_Rim", (0.0, 0.020, 0.0), 0.021, 0.008, solder_gold, rot=(math.pi / 2, 0, 0), segs=28, parent=sensor_mod)
    kit.add_sphere("Sensor_Lens", (0.0, 0.024, 0.0), 0.017, lens_glass, segs=22, rings=14, parent=sensor_mod)

    # 5. Streulicht-Strahlen (vom Rauch-Zentrum (0.005, 0.025, 0.032) im 90°-Winkel auf die Fotodiode!)
    scatter_grp = bpy.data.objects.new("Scatter_Rays", None)
    bpy.context.collection.objects.link(scatter_grp)
    scatter_grp.parent = root
    # Haupt-Streustrahl direkt in die Fotodiode
    kit.add_cyl("Scatter_Main", (0.005, -0.024, 0.032), 0.0065, 0.096, scatter_mat, rot=(math.pi / 2, 0, 0), segs=18, parent=scatter_grp)
    # Zwei feine Neben-Streustrahlen zur Visualisierung der 360°-Streuung
    kit.add_cyl("Scatter_Side1", (0.035, -0.012, 0.048), 0.0035, 0.082, scatter_mat, rot=(1.15, 0.45, 0.65), segs=14, parent=scatter_grp)
    kit.add_cyl("Scatter_Side2", (-0.022, -0.010, 0.052), 0.0035, 0.075, scatter_mat, rot=(1.10, -0.45, -0.55), segs=14, parent=scatter_grp)
    scatter_core = kit.add_sphere("Scatter_Core", (0.005, 0.025, 0.032), 0.016, scatter_mat, segs=18, rings=12, parent=scatter_grp)

    # 6. Feine Rauchpartikel (18 zarte Partikel, die von oben-hinten in den Strahl treiben)
    smoke_particles = []
    for i in range(18):
        ang = i * 2.39996  # Goldener Winkel für organische Verteilung
        rad = 0.010 + (i % 6) * 0.011
        sx = 0.005 + rad * math.cos(ang) * 1.25
        sy = 0.025 + rad * math.sin(ang) * 0.85
        sz = 0.032 + ((i % 5) - 2) * 0.011
        size = 0.0065 + (i % 4) * 0.0032
        mat_use = smoke_lit_mat if i < 7 else smoke_mat
        sp = kit.add_sphere(f"Smoke_{i:02d}", (sx, sy, sz), size, mat_use, segs=12, rings=8, parent=root)
        smoke_particles.append((sp, Vector((sx, sy, sz)), i))

    return {
        "root": root,
        "led": led_mod,
        "sensor": sensor_mod,
        "alarm": alarm_ring,
        "piezo": piezo,
        "scatter_core": scatter_core,
        "scatter_mat": scatter_mat,
        "led_status": led_status,
        "smoke": smoke_particles,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--total-frames", type=int, default=150)
    ap.add_argument("--samples", type=int, default=18)
    ap.add_argument("--frames", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)

    fps = 30
    total_frames = args.total_frames
    scene = kit.setup_scene(
        theme="black",
        width=540,
        height=960,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=0.18,
        bloom=True,
        denoise=False,
        engine="CYCLES",
    )
    kit.setup_hero_lights()
    cam, target = kit.setup_camera(scene, lens=85.0, dof=True, fstop=2.4)
    m = kit.palette()
    det = build_smoke_detector(m)

    # Elegante 85mm-Makro-Kamerafahrt (leicht von schräg-oben, rotiert sanft um die Kammer)
    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("led", det["led"], (0.01, 0.0, 0.0))
    tracker.add("smoke", det["scatter_core"], (0.0, 0.0, 0.0))
    tracker.add("sensor", det["sensor"], (0.0, 0.01, 0.0))
    tracker.add("alarm", det["alarm"], (0.0, 0.0, 0.0))

    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        t = (f - 1) / fps  # 0.0 .. ~5.0s

        # Kamera umkreist weich die Messkammer (85mm Tele-Makro)
        ang = -0.32 + 0.62 * kit.ease_in_out_cubic(0.0, total_frames / fps, t)
        dist = 1.18 - 0.14 * kit.smoothstep(1.4, 3.8, t)
        cam.location = (dist * math.sin(ang), -dist * math.cos(ang), 0.72 - 0.10 * kit.smoothstep(0.0, 4.5, t))
        target.location = (0.0, -0.01, 0.01)

        # 1) Rauchpartikel schweben ab t=2.15s (genau vor "Erst Rauch") in den Cyan-Lichtstrahl
        smoke_in = kit.ease_out_cubic(2.15, 3.15, t)
        for sp, base_p, idx in det["smoke"]:
            if smoke_in <= 0.01:
                sp.hide_render = True
            else:
                sp.hide_render = False
                drift = Vector((
                    0.012 * math.sin(t * 2.2 + idx),
                    0.09 * (1.0 - smoke_in),
                    0.12 * (1.0 - smoke_in) + 0.008 * math.cos(t * 2.6 + idx * 0.7),
                ))
                sp.location = base_p + drift
                s_val = smoke_in * (0.85 + 0.18 * math.sin(t * 3.0 + idx))
                sp.scale = (s_val, s_val, s_val)

        # 2) Streulicht zündet ab t=3.00s ("lenkt ihn um") auf die Fotodiode!
        scat = kit.ease_out_back(3.00, 3.55, t)
        kit.set_emission(det["scatter_mat"], 6.5 * scat, (1.0, 0.78, 0.18))
        kit.set_alpha(det["scatter_mat"], 0.85 * min(1.0, scat))
        det["scatter_core"].scale = (max(0.001, scat), max(0.001, scat), max(0.001, scat))

        # 3) Alarm-LED & Piezo-Vibration ab t=4.00s ("löst Alarm aus")!
        if t < 4.00:
            kit.set_emission(det["led_status"], 3.5, (0.08, 0.92, 0.45))  # Grün = OK
            det["piezo"].location.z = -0.012
        else:
            blink = 0.55 + 0.45 * math.sin((t - 4.00) * 20.0)
            kit.set_emission(det["led_status"], 3.5 + 7.5 * blink, (1.0, 0.10, 0.08))  # Rot = ALARM!
            det["piezo"].location.z = -0.012 + 0.0025 * math.sin((t - 4.00) * 75.0)

        tracker.record(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))


if __name__ == "__main__":
    main()
