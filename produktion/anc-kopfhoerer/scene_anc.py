"""Wisonaut Clip 07 (Paket-02): Noise-Cancelling-Kopfhörer (ANC & Gegenschall).
Einheitlicher Akzent: Grün ('green'). Blender 5.2 EEVEE + 2K Studio-HDRI.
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


def build_wave_points(length: float, amp: float, cycles: float, phase: float, y_pos: float, z_pos: float, n: int = 44):
    pts = []
    for i in range(n):
        u = i / (n - 1)
        x = (u - 0.5) * length
        z = z_pos + amp * math.sin(u * cycles * 2.0 * math.pi + phase)
        pts.append((x, y_pos, z))
    return pts


def build_anc_scene():
    root = bpy.data.objects.new("ANCRoot", None)
    bpy.context.collection.objects.link(root)

    # Materialien
    shell_dark = kit.make_mat("ANC_ShellDark", (0.06, 0.068, 0.082), metallic=0.35, roughness=0.28)
    cushion_leather = kit.make_mat("ANC_Leather", (0.04, 0.044, 0.052), metallic=0.05, roughness=0.62)
    chrome_mat = kit.make_mat("ANC_Chrome", (0.86, 0.90, 0.95), metallic=0.96, roughness=0.14)
    copper_mat = kit.make_mat("ANC_Copper", (0.92, 0.50, 0.22), metallic=0.95, roughness=0.20)
    pcb_mat = kit.make_mat("ANC_PCB", (0.02, 0.16, 0.08), metallic=0.14, roughness=0.28)
    ic_mat = kit.make_mat("ANC_IC", (0.03, 0.035, 0.045), metallic=0.25, roughness=0.24)
    ear_model = kit.make_mat("ANC_EarMat", (0.28, 0.31, 0.36), metallic=0.08, roughness=0.45)

    # Animierbare Wellen-Materialien (Noise=Weiss/Rot-Grau, Gegenschall=Grün, Stille=Hellgrün)
    noise_mat = kit.make_mat("ANC_NoiseWave", (1.0, 0.38, 0.42), metallic=0.0, roughness=0.1, emission=4.6, alpha=0.88)
    anti_mat = kit.make_mat("ANC_AntiWave", (0.28, 0.88, 0.46), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    flat_mat = kit.make_mat("ANC_FlatLine", (0.84, 1.0, 0.88), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    mic_glow = kit.make_mat("ANC_MicGlow", (0.28, 0.88, 0.46), metallic=0.1, roughness=0.2, emission=0.0, alpha=0.0)
    chip_glow = kit.make_mat("ANC_ChipGlow", (0.28, 0.88, 0.46), metallic=0.1, roughness=0.2, emission=0.0, alpha=0.0)

    # =========================================================================
    # 1. AUFGESCHNITTENE OVER-EAR-OHRMUSCHEL (Querschnitt zeigt Innenleben!)
    # =========================================================================
    cup_grp = bpy.data.objects.new("HeadphoneCup", None)
    cup_grp.location = (0.0, 0.0, 0.28)
    bpy.context.collection.objects.link(cup_grp)
    cup_grp.parent = root

    # Äußere Schale (hinten) + Cutaway-Rahmen
    kit.add_cyl("Cup_OuterShell", (-0.14, 0.0, 0.0), 0.28, 0.08, shell_dark, rot=(0, math.pi / 2, 0), segs=48, parent=cup_grp)
    kit.add_torus("Cup_RimAccent", (-0.18, 0.0, 0.0), 0.24, 0.012, chrome_mat, rot=(0, math.pi / 2, 0), parent=cup_grp)
    # Bügel-Bogen oben
    kit.add_torus("Headband_Arc", (-0.06, 0.0, 0.34), 0.16, 0.024, shell_dark, rot=(math.pi / 2, 0, 0), parent=cup_grp)
    # Weiches Ohrpolster rechts (Richtung Ohr)
    kit.add_torus("Ear_Cushion", (0.14, 0.0, 0.0), 0.22, 0.055, cushion_leather, rot=(0, math.pi / 2, 0), parent=cup_grp)

    # Außen-Mikrofon (nimmt Lärm auf!)
    mic_obj = kit.add_cyl("Outer_Mic", (-0.185, 0.0, 0.14), 0.032, 0.03, chrome_mat, rot=(0, math.pi / 2, 0), segs=24, parent=cup_grp)
    mic_ring = kit.add_torus("Outer_MicRing", (-0.20, 0.0, 0.14), 0.036, 0.006, mic_glow, rot=(0, math.pi / 2, 0), parent=cup_grp)

    # DSP-Chip & Platine im Inneren
    kit.add_box("ANC_PCB_Board", (-0.04, 0.0, 0.12), (0.04, 0.16, 0.14), pcb_mat, bevel=0.004, parent=cup_grp)
    chip_obj = kit.add_box("ANC_DSP_Chip", (-0.015, 0.0, 0.12), (0.024, 0.075, 0.075), ic_mat, bevel=0.003, parent=cup_grp)
    chip_ring = kit.add_box("ANC_ChipRing", (0.0, 0.0, 0.12), (0.008, 0.085, 0.085), chip_glow, bevel=0.002, parent=cup_grp)

    # Lautsprecher-Treiber (Mitte der Muschel)
    kit.add_cyl("Speaker_Magnet", (-0.03, 0.0, -0.02), 0.09, 0.05, copper_mat, rot=(0, math.pi / 2, 0), segs=36, parent=cup_grp)
    speaker_cone = kit.add_cyl("Speaker_Cone", (0.02, 0.0, -0.02), 0.14, 0.024, shell_dark, rot=(0, math.pi / 2, 0), segs=36, parent=cup_grp)

    # Stilisiertes Ohr-Symbol rechts (Ziel: Stille!)
    ear_obj = kit.add_torus("Ear_Silhouette", (0.62, 0.0, 0.28), 0.12, 0.032, ear_model, rot=(0, math.pi / 2, 0), parent=root)

    # =========================================================================
    # 2. SCHALLWELLEN (ANIMIERTE KURVEN: Lärm vs. Gegenschall -> Flache Linie!)
    # =========================================================================
    def make_dyn_wave(name: str, mat, n: int = 44):
        pts = build_wave_points(0.65, 0.08, 2.5, 0.0, -0.02, 0.28, n=n)
        obj = kit.add_curve_tube(name, pts, 0.012, mat, res=4, parent=root)
        obj.visible_shadow = False
        return obj

    noise_wave = make_dyn_wave("Wave_Noise", noise_mat, 44)
    anti_wave = make_dyn_wave("Wave_Anti", anti_mat, 44)
    flat_wave = make_dyn_wave("Wave_Flat", flat_mat, 44)

    return {
        "root": root,
        "cup_grp": cup_grp,
        "mic_obj": mic_obj,
        "mic_ring": mic_ring,
        "chip_obj": chip_obj,
        "chip_ring": chip_ring,
        "speaker_cone": speaker_cone,
        "ear_obj": ear_obj,
        "noise_wave": noise_wave,
        "anti_wave": anti_wave,
        "flat_wave": flat_wave,
        "mats": {
            "noise": noise_mat,
            "anti": anti_mat,
            "flat": flat_mat,
            "mic_glow": mic_glow,
            "chip_glow": chip_glow,
        },
    }


def update_curve_pts(curve_obj, pts):
    spline = curve_obj.data.splines[0]
    for i, (x, y, z) in enumerate(pts):
        spline.points[i].co = (x, y, z, 1.0)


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

    t_mic = float(cues.get("mic", 9.0))
    t_chip = float(cues.get("chip", 16.0))
    t_anti = float(cues.get("anti", 22.0))
    t_cancel = float(cues.get("cancel", 30.0))
    t_outro = float(cues.get("outro", 45.0))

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
    kit.add_black_stage(z_floor=-0.04, size=120.0)

    cam, target = kit.setup_camera(scene, lens=35.0, dof=False)
    anc = build_anc_scene()
    mats = anc["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("mic", anc["mic_obj"], (-0.02, 0.0, 0.02))
    tracker.add("chip", anc["chip_obj"], (0.0, 0.0, 0.03))
    tracker.add("cancel", anc["root"], (0.34, 0.0, 0.28))

    def apply_frame(f: int):
        t = (f - 1) / fps

        cam_kf = [
            (0.0,          Vector((-0.30, -3.55, 0.80)), Vector((0.02, 0.0, 0.28))),
            (t_mic + 1.0,  Vector((-0.55, -2.95, 0.82)), Vector((-0.06, 0.0, 0.30))),
            (t_chip + 1.2, Vector((-0.32, -2.65, 0.80)), Vector((0.02, 0.0, 0.30))),
            (t_anti + 2.0, Vector((0.28, -3.05, 0.78)),  Vector((0.08, 0.0, 0.28))),
            (t_cancel + 2.0,Vector((0.36, -2.85, 0.74)), Vector((0.16, 0.0, 0.28))),
            (dur_s + 1.0,  Vector((-0.26, -3.55, 0.80)), Vector((0.02, 0.0, 0.28))),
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

        # Mikrofon & Chip Leuchtringe
        mic_on = kit.smoothstep(t_mic - 0.5, t_mic + 0.5, t)
        kit.set_emission(mats["mic_glow"], 6.2 * mic_on * (0.65 + 0.35 * math.sin(t * 10.0)), (0.28, 0.88, 0.46))
        kit.set_alpha(mats["mic_glow"], 0.90 * mic_on)
        anc["mic_ring"].hide_render = mic_on <= 0.01

        chip_on = kit.smoothstep(t_chip - 0.5, t_chip + 0.5, t)
        kit.set_emission(mats["chip_glow"], 6.5 * chip_on * (0.7 + 0.3 * math.sin(t * 12.0)), (0.28, 0.88, 0.46))
        kit.set_alpha(mats["chip_glow"], 0.90 * chip_on)
        anc["chip_ring"].hide_render = chip_on <= 0.01

        # Wellen-Animation!
        ph = -t * 6.0
        # 1) Eingehende Lärmwelle (von links x = -0.86 bis -0.18 immer sichtbar; rechts ab t_cancel abgeschwächt!)
        cancel_amt = kit.smoothstep(t_cancel - 0.5, t_cancel + 1.5, t) * (1.0 - kit.smoothstep(t_outro + 3.0, dur_s + 0.5, t))
        anti_on = kit.smoothstep(t_anti - 0.4, t_anti + 0.6, t)

        # Linke Lärmwelle (x: -0.92 .. +0.58) – blendet rechts durch Auslöschung aus
        n_pts = []
        for i in range(44):
            u = i / 43.0
            x = -0.92 + u * 1.48
            # Dämpfung im Auslöschbereich rechts neben dem Lautsprecher (x > 0.14)
            fade_r = 1.0 - 0.88 * cancel_amt * kit.smoothstep(0.08, 0.32, x)
            z = 0.28 + 0.085 * fade_r * math.sin(u * 4.5 * 2.0 * math.pi + ph)
            n_pts.append((x, -0.02, z))
        update_curve_pts(anc["noise_wave"], n_pts)

        # 2) Invertierte Gegenschall-Welle (exakt +pi phasenverschoben! ab x = 0.02 .. 0.56)
        kit.set_emission(mats["anti"], 5.2 * anti_on, (0.28, 0.88, 0.46))
        kit.set_alpha(mats["anti"], 0.88 * anti_on)
        anc["anti_wave"].hide_render = anti_on <= 0.01
        if anti_on > 0.01:
            a_pts = []
            for i in range(44):
                u = i / 43.0
                x = 0.02 + u * 0.54
                fade_r = 1.0 - 0.88 * cancel_amt * kit.smoothstep(0.08, 0.32, x)
                # Exakt die U-Phase der Lärmwelle berechnen:
                u_n = (x + 0.92) / 1.48
                z = 0.28 + 0.085 * fade_r * math.sin(u_n * 4.5 * 2.0 * math.pi + ph + math.pi)
                a_pts.append((x, 0.02, z))
            update_curve_pts(anc["anti_wave"], a_pts)

        # 3) Resultierende Stille-Linie (flache leuchtende Linie rechts ab t_cancel!)
        kit.set_emission(mats["flat"], 5.8 * cancel_amt, (0.86, 1.0, 0.90))
        kit.set_alpha(mats["flat"], 0.92 * cancel_amt)
        anc["flat_wave"].hide_render = cancel_amt <= 0.02
        if cancel_amt > 0.02:
            f_pts = [(0.14 + (i / 43.0) * 0.42, 0.0, 0.28) for i in range(44)]
            update_curve_pts(anc["flat_wave"], f_pts)

        # Lautsprecher-Membran schwingt leicht im Takt des Gegenschalls
        anc["speaker_cone"].location = (0.02 + 0.009 * anti_on * math.sin(t * 18.0), 0.0, -0.02)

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
