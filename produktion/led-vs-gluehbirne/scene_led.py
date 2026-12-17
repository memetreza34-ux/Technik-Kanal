"""Wisonaut Paket-03 Clip 07: LED vs. alte Glühbirne (95 % Hitze vs. direkter Bandlücken-Sprung).
Welt: Echte Technik-Werkstatt (worlds.add_workshop_world). Akzent: Grün ('green').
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


def build_led_vs_bulb_scene():
    root = bpy.data.objects.new("LEDvsBulbRoot", None)
    bpy.context.collection.objects.link(root)

    alu_mat = kit.make_mat("Sockel_Alu", (0.76, 0.80, 0.85), metallic=0.92, roughness=0.22)
    ceramic_base = kit.make_mat("LED_Ceramic", (0.88, 0.89, 0.91), metallic=0.0, roughness=0.28)
    glass_bulb = kit.make_mat("Glass_Dome", (0.84, 0.92, 0.98), metallic=0.04, roughness=0.05, alpha=0.28)
    glass_led = kit.make_mat("Glass_LEDDome", (0.84, 0.92, 0.98), metallic=0.04, roughness=0.05, alpha=0.28)
    pcb_green = kit.make_mat("LED_PCB", (0.03, 0.22, 0.10), metallic=0.14, roughness=0.28)
    semi_upper = kit.make_mat("Semi_Upper", (0.20, 0.65, 0.96), metallic=0.15, roughness=0.24)
    semi_lower = kit.make_mat("Semi_Lower", (0.24, 0.84, 0.46), metallic=0.15, roughness=0.24)

    # Animierbare Materialien
    filament_mat = kit.make_mat("Tungsten_Heat", (1.0, 0.42, 0.12), metallic=0.5, roughness=0.25, emission=3.8)
    heat_ring_mat = kit.make_mat("Bulb_HeatWave", (1.0, 0.30, 0.16), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    led_chip_mat = kit.make_mat("LED_ChipCore", (0.35, 1.0, 0.58), metallic=0.1, roughness=0.15, emission=5.2)
    electron_mat = kit.make_mat("Electron_Cyan", (0.24, 0.86, 1.0), metallic=0.0, roughness=0.1, emission=5.6, alpha=0.95)
    photon_mat = kit.make_mat("Photon_Green", (0.45, 1.0, 0.62), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)

    # =========================================================================
    # LINKS (x = -0.44): ALTE GLÜHBIRNE MIT WOLFRAMDRAHT + WÄRMEABSTRAHLUNG
    # =========================================================================
    bulb_grp = bpy.data.objects.new("OldBulb", None)
    bulb_grp.location = (-0.44, 0.0, 0.0)
    bpy.context.collection.objects.link(bulb_grp)
    bulb_grp.parent = root

    kit.add_cyl("B_Socket", (0.0, 0.0, 0.08), 0.12, 0.16, alu_mat, segs=32, parent=bulb_grp)
    kit.add_sphere("B_Glass", (0.0, 0.0, 0.36), 0.22, glass_bulb, segs=28, rings=18, parent=bulb_grp)
    # Wendel-Wolframdraht
    fil_pts = []
    for k in range(25):
        u = k / 24.0
        x = -0.09 + 0.18 * u
        z = 0.36 + 0.035 * math.sin(u * 5.0 * 2.0 * math.pi)
        fil_pts.append((x, 0.0, z))
    kit.add_curve_tube("B_Filament", fil_pts, 0.0085, filament_mat, res=6, parent=bulb_grp)
    kit.add_curve_tube("B_LeadL", [(-0.04, 0.0, 0.14), (-0.09, 0.0, 0.36)], 0.006, alu_mat, res=4, parent=bulb_grp)
    kit.add_curve_tube("B_LeadR", [(0.04, 0.0, 0.14), (0.09, 0.0, 0.36)], 0.006, alu_mat, res=4, parent=bulb_grp)

    # Wärmeringe steigen stark von der Glühbirne nach oben auf!
    bulb_heat = [kit.add_torus(f"BulbHeat_{i}", (0.0, 0.0, 0.42), 0.18, 0.008, heat_ring_mat, parent=bulb_grp) for i in range(4)]

    # =========================================================================
    # RECHTS (x = +0.44): MODERNE LED + HALBLEITER-BANDLÜCKEN-SCHICHTEN
    # =========================================================================
    led_grp = bpy.data.objects.new("ModernLED", None)
    led_grp.location = (0.44, 0.0, 0.0)
    bpy.context.collection.objects.link(led_grp)
    led_grp.parent = root

    kit.add_cyl("L_Socket", (0.0, 0.0, 0.06), 0.11, 0.12, alu_mat, segs=32, parent=led_grp)
    kit.add_cyl("L_HeatSink", (0.0, 0.0, 0.18), 0.16, 0.14, ceramic_base, segs=32, parent=led_grp)
    kit.add_cyl("L_PCB", (0.0, 0.0, 0.255), 0.15, 0.015, pcb_green, segs=32, parent=led_grp)

    # Sichtbare Energiestufen-Architektur (Elektronen springen von oben-links über die Bandlücke nach unten-rechts -> Lichtteilchen!)
    kit.add_box("L_SemiLower", (0.04, 0.0, 0.285), (0.14, 0.14, 0.032), semi_lower, bevel=0.003, parent=led_grp)
    kit.add_box("L_BandGap", (0.04, 0.0, 0.308), (0.138, 0.138, 0.014), led_chip_mat, bevel=0.002, parent=led_grp)
    kit.add_box("L_SemiUpper", (-0.045, 0.0, 0.375), (0.12, 0.14, 0.026), semi_upper, bevel=0.003, parent=led_grp)
    # Leuchtende Kuppel (blendet weich per Alpha aus/ein statt hart wegzupoppen!)
    led_dome = kit.add_sphere("L_Dome", (0.0, 0.0, 0.36), 0.19, glass_led, segs=24, rings=16, parent=led_grp)

    # Blaue Elektronen springen über die Stufe abwärts (-0.08 -> +0.03) und lösen grüne Photonen aus!
    electrons = [kit.add_sphere(f"Electron_{i}", (0, 0, 0), 0.013, electron_mat, segs=12, rings=8, parent=led_grp) for i in range(4)]
    photons = [kit.add_sphere(f"Photon_{i}", (0, 0, 0), 0.017, photon_mat, segs=12, rings=8, parent=led_grp) for i in range(6)]

    return {
        "root": root,
        "bulb_grp": bulb_grp,
        "led_grp": led_grp,
        "led_dome": led_dome,
        "bulb_heat": bulb_heat,
        "electrons": electrons,
        "photons": photons,
        "mats": {"heat": heat_ring_mat, "photon": photon_mat, "electron": electron_mat, "glass_led": glass_led, "filament": filament_mat},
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

    t_bulb = float(cues.get("bulb", 7.0))
    t_led = float(cues.get("led", 18.0))
    t_gap = float(cues.get("gap", 26.0))
    t_outro = float(cues.get("outro", 41.0))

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
    worlds.add_workshop_world(z_bench=0.0)

    cam, target = kit.setup_camera(scene, lens=36.0, dof=False)
    lb = build_led_vs_bulb_scene()
    mats = lb["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("bulb", lb["bulb_grp"], (0.0, 0.0, 0.36))
    tracker.add("led_gap", lb["led_grp"], (-0.02, 0.0, 0.32))

    def apply_frame(f: int):
        t = (f - 1) / fps
        # Beide Lampen bleiben während der gesamten Eingangsfrage (0..5.6s) voll im Bild!
        cam_kf = [
            (0.0,          Vector((0.0, -2.70, 0.86)),  Vector((0.0, 0.0, 0.32))),
            (5.6,          Vector((0.0, -2.70, 0.86)),  Vector((0.0, 0.0, 0.32))),
            (t_bulb + 1.5, Vector((-0.38, -2.05, 0.76)),Vector((-0.44, 0.0, 0.36))),
            (t_led + 1.2,  Vector((0.38, -2.05, 0.72)), Vector((0.44, 0.0, 0.32))),
            (t_gap + 2.0,  Vector((0.24, -1.62, 0.60)), Vector((0.44, 0.0, 0.32))),
            (t_outro - 0.5,Vector((0.0, -2.70, 0.86)),  Vector((0.0, 0.0, 0.32))),
            (dur_s + 1.0,  Vector((0.0, -2.72, 0.88)),  Vector((0.0, 0.0, 0.32))),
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

        # LED-Kuppel blendet weich über Transparenz aus (kein schwebendes Wegpoppen!), bleibt im offenen Cutaway bis Ende!
        d_up = kit.smoothstep(t_led - 0.8, t_led + 0.6, t)
        dome_alpha = 0.28 * (1.0 - 0.82 * d_up)
        kit.set_alpha(mats["glass_led"], dome_alpha)
        lb["led_dome"].location = (0.0, 0.0, 0.36)
        lb["led_dome"].hide_render = dome_alpha <= 0.05

        # Glühbirne strahlt stark rote Hitze nach oben ab!
        h_on = kit.smoothstep(t_bulb - 0.4, t_bulb + 0.6, t)
        kit.set_emission(mats["heat"], 4.8 * h_on, (1.0, 0.30, 0.14))
        kit.set_alpha(mats["heat"], 0.82 * h_on)
        for i, hr in enumerate(lb["bulb_heat"]):
            hr.hide_render = h_on <= 0.02
            u = ((t * 0.75 + i / 4.0) % 1.0)
            hr.location = (0.0, 0.0, 0.36 + 0.45 * u)
            sc = 0.85 + 0.75 * u
            hr.scale = (sc, sc, 1.0)

        # Sichtbarer Elektronen-Sprung (oben links -> Stufe runter nach unten rechts) -> löst grünes Lichtteilchen aus!
        gap_on = kit.smoothstep(t_gap - 2.0, t_gap, t)
        kit.set_emission(mats["electron"], 5.6 * gap_on, (0.24, 0.86, 1.0))
        kit.set_alpha(mats["electron"], 0.95 * gap_on)
        for i, el in enumerate(lb["electrons"]):
            el.hide_render = gap_on <= 0.02
            u = ((t * 0.85 + i / len(lb["electrons"])) % 1.0)
            if u < 0.45:
                # Gleitet auf oberer Energiestufe entlang nach rechts
                v = u / 0.45
                el.location = (-0.09 + 0.09 * v, 0.0, 0.392)
            elif u < 0.70:
                # Sichtbarer Sprung die Stufe hinunter in die Bandlücke!
                v = (u - 0.45) / 0.25
                el.location = (0.0 + 0.035 * v, 0.0, 0.392 - 0.082 * (v * v))
            else:
                # Weiter in die untere Schicht abgeleitet
                v = (u - 0.70) / 0.30
                el.location = (0.035 + 0.06 * v, 0.0, 0.308)

        ph_on = kit.smoothstep(t_gap - 0.4, t_gap + 0.6, t)
        kit.set_emission(mats["photon"], 7.2 * ph_on, (0.45, 1.0, 0.62))
        kit.set_alpha(mats["photon"], 0.94 * ph_on)
        for i, ph in enumerate(lb["photons"]):
            ph.hide_render = ph_on <= 0.02
            # Lichtteilchen startet exakt am Aufschlagpunkt (0.035, 0, 0.31) rechts neben dem Callout!
            u = ((t * 0.85 + 0.70 + i / len(lb["photons"])) % 1.0)
            ph.location = (0.035 + 0.04 * math.sin(i * 1.9 + u * 2.0), 0.03 * math.cos(i * 2.1), 0.315 + 0.42 * u)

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
