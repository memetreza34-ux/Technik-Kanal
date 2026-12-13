"""Wisonaut Clip 05 (Paket-02): Mikrowelle (Warum Essen heiß wird, der Teller aber kalt bleibt).
Einheitlicher Akzent: Rot ('red'). Blender 5.2 EEVEE + 2K Studio-HDRI.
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


def add_anim_box(name: str, size, mat, bevel: float = 0.0, parent=None):
    """Box mit sauberem Ursprung (0,0,0) für problemlose .location-Animation."""
    return kit.add_box(name, (0.0, 0.0, 0.0), size, mat, bevel=bevel, parent=parent)


def build_water_molecule(name: str, mat_o, mat_h, mat_bond, parent=None):
    """Realistisches H2O-Dipol-Molekül (roter Sauerstoff + 2 weiße Wasserstoffe im 104,5°-Winkel)."""
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    if parent:
        grp.parent = parent
    kit.add_sphere(f"{name}_O", (0.0, 0.0, 0.0), 0.024, mat_o, segs=18, rings=12, parent=grp)
    ang = math.radians(52.25)
    d = 0.036
    h1 = (d * math.sin(ang), 0.0, d * math.cos(ang))
    h2 = (-d * math.sin(ang), 0.0, d * math.cos(ang))
    kit.add_sphere(f"{name}_H1", h1, 0.014, mat_h, segs=14, rings=10, parent=grp)
    kit.add_sphere(f"{name}_H2", h2, 0.014, mat_h, segs=14, rings=10, parent=grp)
    kit.add_curve_tube(f"{name}_B1", [(0.0, 0.0, 0.0), h1], 0.0055, mat_bond, res=4, parent=grp)
    kit.add_curve_tube(f"{name}_B2", [(0.0, 0.0, 0.0), h2], 0.0055, mat_bond, res=4, parent=grp)
    return grp


def build_wave_mesh(name: str, length: float, amp: float, cycles: float, r: float, mat, parent=None, samples: int = 40):
    pts = []
    for i in range(samples):
        u = i / (samples - 1)
        x = (u - 0.5) * length
        z = amp * math.sin(u * cycles * 2.0 * math.pi)
        pts.append((x, 0.0, z))
    return kit.add_curve_tube(name, pts, r, mat, res=4, parent=parent)


def build_microwave():
    root = bpy.data.objects.new("MicrowaveRoot", None)
    bpy.context.collection.objects.link(root)

    # Materialien
    body_dark = kit.make_mat("MW_BodyDark", (0.055, 0.060, 0.072), metallic=0.32, roughness=0.36)
    cavity_metal = kit.make_mat("MW_CavityMetal", (0.48, 0.52, 0.58), metallic=0.88, roughness=0.28)
    chrome_mat = kit.make_mat("MW_Chrome", (0.86, 0.90, 0.94), metallic=0.96, roughness=0.16)
    copper_mat = kit.make_mat("MW_Copper", (0.92, 0.48, 0.20), metallic=0.95, roughness=0.20)
    glass_plate = kit.make_mat("MW_GlassTurn", (0.72, 0.88, 0.94), metallic=0.0, roughness=0.08, alpha=0.40)
    ceramic_mat = kit.make_mat("MW_Ceramic", (0.94, 0.93, 0.90), metallic=0.0, roughness=0.22, emission=0.22)
    ceramic_rim = kit.make_mat("MW_CeramicRim", (0.86, 0.85, 0.82), metallic=0.0, roughness=0.26, emission=0.16)
    food_mat = kit.make_mat("MW_FoodSoup", (0.92, 0.36, 0.14), metallic=0.0, roughness=0.30, emission=0.25)
    bowl_mat = kit.make_mat("MW_Bowl", (0.92, 0.91, 0.88), metallic=0.0, roughness=0.22, emission=0.20)
    lattice_mat = kit.make_mat("MW_Lattice", (0.72, 0.88, 1.0), metallic=0.10, roughness=0.24, emission=0.65)
    bond_mat = kit.make_mat("MW_Bond", (0.84, 0.88, 0.94), metallic=0.15, roughness=0.30, emission=0.25)
    h_white = kit.make_mat("MW_H_White", (0.96, 0.98, 1.0), metallic=0.05, roughness=0.18, emission=0.45)

    # Animierbare Materialien (Akzentfarbe: Rot!)
    wave_mat = kit.make_mat("MW_WaveRed", (1.0, 0.34, 0.42), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    mag_glow_mat = kit.make_mat("MW_MagGlow", (1.0, 0.36, 0.46), metallic=0.1, roughness=0.2, emission=0.0, alpha=0.0)
    o_red_mat = kit.make_mat("MW_O_Red", (0.95, 0.18, 0.28), metallic=0.1, roughness=0.20, emission=0.2)
    heat_ring_mat = kit.make_mat("MW_HeatGlow", (1.0, 0.32, 0.22), metallic=0.0, roughness=0.2, emission=0.0, alpha=0.0)
    steam_mat = kit.make_mat("MW_Steam", (0.92, 0.94, 0.98), metallic=0.0, roughness=0.9, emission=0.12, alpha=0.0)

    # =========================================================================
    # 1. AUFGESCHNITTENE MIKROWELLEN-KAVITÄT (links/hinten/unten/rechts offen vorne!)
    # =========================================================================
    mw_grp = bpy.data.objects.new("MicrowaveBody", None)
    bpy.context.collection.objects.link(mw_grp)
    mw_grp.parent = root

    # Boden, Rückwand, linke Seitenwand, rechte Seitenwand (mit Magnetron-Öffnung)
    kit.add_box("MW_Floor", (0.0, 0.0, -0.02), (0.96, 0.62, 0.04), cavity_metal, bevel=0.008, parent=mw_grp)
    kit.add_box("MW_Back", (0.0, 0.30, 0.26), (0.96, 0.04, 0.56), cavity_metal, bevel=0.008, parent=mw_grp)
    kit.add_box("MW_LeftWall", (-0.46, 0.0, 0.26), (0.04, 0.62, 0.56), cavity_metal, bevel=0.008, parent=mw_grp)
    kit.add_box("MW_RightWall", (0.46, 0.0, 0.26), (0.04, 0.62, 0.56), body_dark, bevel=0.008, parent=mw_grp)
    # Dezenter äußerer Rahmen oben (Cutaway: vorne & Deckel komplett offen!)
    kit.add_box("MW_TopBackRim", (0.0, 0.29, 0.54), (0.98, 0.08, 0.04), body_dark, bevel=0.008, parent=mw_grp)
    kit.add_box("MW_OuterBase", (0.0, 0.0, -0.055), (1.02, 0.68, 0.04), body_dark, bevel=0.012, parent=mw_grp)

    # Magnetron-Modul rechts außen + Wellenleiter in den Garraum
    mag_grp = bpy.data.objects.new("Magnetron_Group", None)
    mag_grp.location = (0.58, 0.0, 0.28)
    bpy.context.collection.objects.link(mag_grp)
    mag_grp.parent = mw_grp
    kit.add_box("Mag_Housing", (0.0, 0.0, 0.0), (0.18, 0.24, 0.24), body_dark, bevel=0.012, parent=mag_grp)
    # Kupfer-Kühlrippen am Magnetron
    for ri in range(5):
        kit.add_box(f"Mag_Fin_{ri}", (0.02, 0.0, -0.075 + ri * 0.038), (0.16, 0.26, 0.012), copper_mat, bevel=0.002, parent=mag_grp)
    kit.add_cyl("Mag_Antenna", (-0.11, 0.0, 0.0), 0.028, 0.09, mag_glow_mat, rot=(0, math.pi / 2, 0), segs=24, parent=mag_grp)
    # Metall-Wellenleiter-Blende innen
    kit.add_box("Waveguide_Slot", (0.438, 0.0, 0.28), (0.016, 0.14, 0.14), chrome_mat, bevel=0.004, parent=mw_grp)

    # Vordere Tür (schwenkt bei cutaway aus dem Bild!)
    door_grp = bpy.data.objects.new("MW_FrontDoor", None)
    door_grp.location = (-0.48, -0.32, 0.26)
    bpy.context.collection.objects.link(door_grp)
    door_grp.parent = mw_grp
    kit.add_box("Door_Bottom", (0.48, 0.0, -0.25), (0.98, 0.03, 0.06), body_dark, bevel=0.006, parent=door_grp)
    kit.add_box("Door_Top", (0.48, 0.0, 0.25), (0.98, 0.03, 0.06), body_dark, bevel=0.006, parent=door_grp)
    kit.add_box("Door_Left", (0.04, 0.0, 0.0), (0.08, 0.03, 0.50), body_dark, bevel=0.006, parent=door_grp)
    kit.add_box("Door_Right", (0.92, 0.0, 0.0), (0.08, 0.03, 0.50), body_dark, bevel=0.006, parent=door_grp)
    kit.add_box("Door_Handle", (0.86, -0.045, 0.0), (0.024, 0.03, 0.34), chrome_mat, bevel=0.006, parent=door_grp)
    kit.add_box("Door_Glass", (0.48, 0.0, 0.0), (0.80, 0.012, 0.44), glass_plate, bevel=0.002, parent=door_grp)

    # =========================================================================
    # 2. DREHTELLER + KERAMIKTELLER + HEISSE SUPPENSCHÜSSEL
    # =========================================================================
    turn_grp = bpy.data.objects.new("Turntable", None)
    turn_grp.location = (-0.04, 0.0, 0.02)
    bpy.context.collection.objects.link(turn_grp)
    turn_grp.parent = root

    kit.add_cyl("Glass_Plate", (0.0, 0.0, 0.0), 0.28, 0.014, glass_plate, segs=48, parent=turn_grp)
    kit.add_torus("Glass_Rim", (0.0, 0.0, 0.0), 0.278, 0.008, glass_plate, parent=turn_grp)

    # Weißer Keramikteller
    plate_grp = bpy.data.objects.new("CeramicPlate", None)
    plate_grp.location = (0.0, 0.0, 0.018)
    bpy.context.collection.objects.link(plate_grp)
    plate_grp.parent = turn_grp
    kit.add_cyl("Plate_Base", (0.0, 0.0, 0.0), 0.225, 0.014, ceramic_mat, segs=48, parent=plate_grp)
    kit.add_torus("Plate_Lip", (0.0, 0.0, 0.014), 0.218, 0.016, ceramic_rim, parent=plate_grp)

    # Suppenschüssel mit warmem Essen (Mitte)
    kit.add_cyl("Bowl_Wall", (0.0, 0.0, 0.068), 0.135, 0.095, bowl_mat, segs=44, parent=plate_grp)
    kit.add_torus("Bowl_Rim", (0.0, 0.0, 0.114), 0.132, 0.009, ceramic_rim, parent=plate_grp)
    food_disc = kit.add_cyl("Food_Liquid", (0.0, 0.0, 0.106), 0.122, 0.022, food_mat, segs=40, parent=plate_grp)

    # Warme Hitze-Ringe im Essen
    heat_rings = []
    for hi in range(3):
        hr = kit.add_torus(f"HeatRing_{hi}", (0.0, 0.0, 0.122), 0.04 + hi * 0.032, 0.004, heat_ring_mat, parent=plate_grp)
        hr.visible_shadow = False
        hr.hide_render = True
        heat_rings.append(hr)

    # Dampfwolken über heißem Essen
    steam_wisps = []
    for si in range(6):
        sp = kit.add_sphere(f"Steam_{si}", (0.0, 0.0, 0.0), 0.038, steam_mat, segs=12, rings=8, parent=root)
        sp.visible_shadow = False
        sp.hide_render = True
        steam_wisps.append(sp)

    # =========================================================================
    # 3. 2,45-GHz-MIKROWELLEN-STRAHLEN (vom Magnetron in den Garraum)
    # =========================================================================
    wave_grp = bpy.data.objects.new("Microwave_Waves", None)
    bpy.context.collection.objects.link(wave_grp)
    wave_grp.parent = root
    waves = []
    for wi in range(3):
        w_obj = build_wave_mesh(f"MW_Wave_{wi}", length=0.68, amp=0.042, cycles=3.0, r=0.0085, mat=wave_mat, parent=wave_grp)
        w_obj.visible_shadow = False
        w_obj.hide_render = True
        waves.append(w_obj)

    # =========================================================================
    # 4. MIKRO-ANSICHT: H2O-WASSERMOLEKÜLE vs. STARRES KERAMIK-GITTER
    # =========================================================================
    h2o_grp = bpy.data.objects.new("H2O_Cluster", None)
    h2o_grp.location = (-0.04, 0.0, 0.25)
    bpy.context.collection.objects.link(h2o_grp)
    h2o_grp.parent = root
    h2o_mols = []
    offsets = [
        (-0.11, -0.02, 0.03), (0.0, 0.03, 0.06), (0.11, -0.02, 0.02),
        (-0.07, 0.02, -0.04), (0.07, -0.03, -0.03), (0.0, -0.05, 0.01),
    ]
    for mi, off in enumerate(offsets):
        mol = build_water_molecule(f"H2O_{mi}", o_red_mat, h_white, bond_mat, parent=h2o_grp)
        mol.location = off
        mol.hide_render = True
        h2o_mols.append((mol, Vector(off), mi))

    # Starres Keramik-Kristallgitter (ruhig, unbewegt!)
    lattice_grp = bpy.data.objects.new("Ceramic_Lattice", None)
    lattice_grp.location = (-0.04, 0.0, 0.05)
    bpy.context.collection.objects.link(lattice_grp)
    lattice_grp.parent = root
    for lx in (-0.12, -0.04, 0.04, 0.12):
        for lz in (-0.02, 0.04):
            kit.add_sphere(f"Lat_{lx:.2f}_{lz:.2f}", (lx, -0.18, lz), 0.014, lattice_mat, segs=12, rings=8, parent=lattice_grp)
    # Gitter-Stäbe waagerecht
    for lz in (-0.02, 0.04):
        kit.add_curve_tube(f"LatBarH_{lz:.2f}", [(-0.12, -0.18, lz), (0.12, -0.18, lz)], 0.004, bond_mat, res=4, parent=lattice_grp)
    for lx in (-0.12, -0.04, 0.04, 0.12):
        kit.add_curve_tube(f"LatBarV_{lx:.2f}", [(lx, -0.18, -0.02), (lx, -0.18, 0.04)], 0.004, bond_mat, res=4, parent=lattice_grp)
    lattice_grp.hide_render = True

    return {
        "root": root,
        "door": door_grp,
        "mag_grp": mag_grp,
        "turn_grp": turn_grp,
        "plate_grp": plate_grp,
        "food_disc": food_disc,
        "waves": waves,
        "h2o_grp": h2o_grp,
        "h2o_mols": h2o_mols,
        "lattice_grp": lattice_grp,
        "heat_rings": heat_rings,
        "steam": steam_wisps,
        "mats": {
            "wave": wave_mat,
            "mag_glow": mag_glow_mat,
            "o_red": o_red_mat,
            "food": food_mat,
            "heat": heat_ring_mat,
            "steam": steam_mat,
        },
    }


def set_tree_hidden(obj, hidden: bool):
    obj.hide_render = hidden
    for ch in obj.children:
        set_tree_hidden(ch, hidden)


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

    t_mag = float(cues.get("magnetron", 6.0))
    t_waves = float(cues.get("waves", 10.0))
    t_h2o = float(cues.get("h2o", 19.0))
    t_flip = float(cues.get("flip", 27.0))
    t_heat = float(cues.get("heat", 33.0))
    t_plate = float(cues.get("plate", 38.0))
    t_outro = float(cues.get("outro", 47.0))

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
    kit.add_black_stage(z_floor=-0.078, size=120.0)

    # Innenbeleuchtung im Garraum (damit weißer Keramikteller sauber strahlt!)
    kit.add_light("MW_CavityLight", "AREA", (-0.04, -0.10, 0.50), energy=12.0, color=(1.0, 0.96, 0.90), size=0.48, rot=(0.18, 0.0, 0.0))

    cam, target = kit.setup_camera(scene, lens=38.0, dof=False)
    mw = build_microwave()
    mats = mw["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("magnetron", mw["mag_grp"], (-0.06, 0.0, 0.02))
    tracker.add("h2o", mw["h2o_grp"], (0.0, 0.0, 0.05))
    tracker.add("food", mw["food_disc"], (0.0, 0.0, 0.02))
    tracker.add("lattice", mw["lattice_grp"], (0.0, -0.18, 0.01))

    def apply_frame(f: int):
        t = (f - 1) / fps

        cam_kf = [
            (0.0,          Vector((0.42, -3.55, 1.18)),  Vector((0.06, 0.0, 0.22))),
            (t_mag + 0.5,  Vector((0.88, -3.15, 1.24)),  Vector((0.14, 0.0, 0.22))),
            (t_waves + 1.5,Vector((0.35, -3.05, 1.22)),  Vector((0.04, 0.0, 0.22))),
            (t_h2o + 1.2,  Vector((-0.25, -1.98, 0.92)), Vector((-0.04, 0.0, 0.24))),
            (t_flip + 1.8, Vector((0.28, -1.94, 0.88)),  Vector((-0.04, 0.0, 0.24))),
            (t_plate + 1.5,Vector((0.18, -2.18, 0.86)),  Vector((-0.04, -0.06, 0.14))),
            (t_outro + 1.5,Vector((0.40, -3.52, 1.18)),  Vector((0.06, 0.0, 0.22))),
            (dur_s + 1.0,  Vector((-0.22, -3.58, 1.20)), Vector((0.06, 0.0, 0.22))),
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

        # Tür öffnet sauber ab t_mag - 0.5 und schließt nicht störend im Mittelteil
        door_open = kit.ease_in_out_cubic(t_mag - 0.6, t_mag + 0.8, t) * (1.0 - kit.ease_in_out_cubic(t_outro + 1.5, t_outro + 3.0, t))
        mw["door"].rotation_euler = (0.0, 0.0, -1.95 * door_open)
        set_tree_hidden(mw["door"], door_open > 0.72)

        # Sanfte Drehteller-Rotation
        mw["turn_grp"].rotation_euler = (0.0, 0.0, t * 0.45)

        # Magnetron + Wellen ab t_waves
        wv_on = kit.smoothstep(t_waves - 0.4, t_waves + 0.5, t) * (1.0 - kit.smoothstep(t_outro, t_outro + 1.2, t))
        kit.set_emission(mats["mag_glow"], 6.8 * wv_on * (0.8 + 0.2 * math.sin(t * 14.0)), (1.0, 0.34, 0.44))
        kit.set_emission(mats["wave"], 5.2 * wv_on, (1.0, 0.34, 0.42))
        kit.set_alpha(mats["wave"], 0.88 * wv_on)
        for wi, w_obj in enumerate(mw["waves"]):
            w_obj.hide_render = wv_on <= 0.01
            u = ((t * 0.85 + wi / 3.0) % 1.0)
            w_obj.location = (0.12 - 0.30 * u, -0.06 + 0.06 * wi, 0.22 + 0.07 * math.sin(wi * 2.1 + t * 2.5))
            w_obj.rotation_euler = (0.0, 0.0, 0.08 * math.sin(t * 3.0 + wi))

        # H2O-Dipol-Moleküle erscheinen ab t_h2o und rotieren wild ab t_flip!
        h2o_on = kit.smoothstep(t_h2o - 0.5, t_h2o + 0.5, t) * (1.0 - kit.smoothstep(t_plate + 2.5, t_plate + 3.5, t))
        flip_amt = kit.smoothstep(t_flip - 0.3, t_flip + 0.8, t)
        for mol, base_p, mi in mw["h2o_mols"]:
            set_tree_hidden(mol, h2o_on <= 0.01)
            if h2o_on > 0.01:
                sc = 1.0 * h2o_on
                mol.scale = (sc, sc, sc)
                vib = 0.012 * flip_amt
                mol.location = base_p + Vector((
                    vib * math.sin(t * 19.0 + mi * 1.7),
                    vib * math.cos(t * 17.0 + mi * 2.1),
                    vib * math.sin(t * 23.0 + mi * 1.3),
                ))
                mol.rotation_euler = (
                    0.35 * math.sin(t * 2.0 + mi) + flip_amt * 2.2 * math.sin(t * 12.0 + mi),
                    flip_amt * 1.6 * math.cos(t * 9.0 + mi * 1.3),
                    mi * 0.8,
                )

        # Hitze & Dampf ab t_heat
        heat_on = kit.smoothstep(t_heat - 0.5, t_heat + 0.8, t)
        kit.set_emission(mats["o_red"], 0.25 + 2.8 * flip_amt * heat_on, (1.0, 0.20, 0.28))
        kit.set_emission(mats["food"], 1.4 * heat_on, (1.0, 0.36, 0.14))
        kit.set_emission(mats["heat"], 4.2 * heat_on, (1.0, 0.32, 0.24))
        kit.set_alpha(mats["heat"], 0.72 * heat_on)
        for hi, hr in enumerate(mw["heat_rings"]):
            hr.hide_render = heat_on <= 0.01
            u = ((t * 0.9 + hi / 3.0) % 1.0)
            hr.location = (0.0, 0.0, 0.12 + 0.08 * u)
            s = 0.85 + 0.45 * u
            hr.scale = (s, s, 1.0)

        kit.set_alpha(mats["steam"], 0.16 * heat_on)
        for si, sp in enumerate(mw["steam"]):
            sp.hide_render = heat_on <= 0.01
            u = ((t * 0.45 + si / 6.0) % 1.0)
            sp.location = (-0.04 + 0.05 * math.sin(t * 1.8 + si), 0.0 + 0.04 * math.cos(t * 1.5 + si), 0.16 + 0.26 * u)
            sc = (0.55 + 0.95 * u) * heat_on
            sp.scale = (sc, sc, sc)

        # Starres Keramik-Gitter ab t_plate (zeigt ruhige Unbeweglichkeit!)
        lat_on = kit.smoothstep(t_plate - 0.3, t_plate + 0.5, t) * (1.0 - kit.smoothstep(t_outro - 0.3, t_outro + 0.6, t))
        set_tree_hidden(mw["lattice_grp"], lat_on <= 0.01)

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
