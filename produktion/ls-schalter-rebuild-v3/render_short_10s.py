"""
render_short_10s.py – Kurzer 10-Sekunden-Vorschau-Short (9:16, ohne Stimme, 30 fps = 300 Frames)
auf Basis des neuen Build123d + Blender 5.2 Cycles Metal GPU Schnittmodells (LS-Schalter B16 v3).

Ablauf (300 Frames @ 30 fps = 10,0 s):
  0,0–1,8 s (F   1– 54): Geschlossener B16 auf Hutschiene (3/4 Hero, Dark-Tech Cyan-Rim)
  1,8–3,4 s (F  55–102): Vordere Gehäuseschale gleitet sauber weg -> freier Blick ins Innenleben
  3,4–5,6 s (F 103–168): Zweilagiges Bimetall biegt sich sichtbar & schiebt die Auslöseschiene
  5,6–7,4 s (F 169–222): Schlaganker schießt raus, Klinke löst aus, Kipphebel & Kontaktarm öffnen
  7,4–9,2 s (F 223–276): Verzweigter Plasma-Lichtbogen zündet, springt in Löschkammer & erlischt
  9,2–10,0 s (F 277–300): Kurzes Ausklingen auf dem sicher getrennten Schnittmodell

Nutzung:
  Testframes: --mode test
  Vollrender: --mode full
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import render_prototypes as rp

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-rebuild-v3/short_10s")
FRAMES_DIR = OUT_DIR / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
S = rp.S


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-6)))
    return t * t * (3.0 - 2.0 * t)


def build_animated_scene():
    sc = rp.reset_scene()
    sc.frame_start = 1
    sc.frame_end = 300
    sc.render.fps = 30
    sc.cycles.samples = 28
    sc.cycles.adaptive_threshold = 0.035
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 4
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    mats = rp.build_materials()
    # Heller, realistischer Technikraum-Sicherungskasten (wie 01_sicherungskasten_varB_hell.jpg!)
    rp.set_world_hdri(rp.HDRI_PHOTO, strength=0.72, rot_z=1.1)
    rp.add_area_light("Key_Day", (-220, -110, 150), (0, 12, 0), 34.0, 220, (1.0, 0.98, 0.95))
    rp.add_area_light("Fill_Day", (-200, 160, 30), (0, 12, 0), 12.0, 260, (0.90, 0.95, 1.0))
    rp.add_area_light("Rim_Crisp", (80, -80, 140), (0, 0, 0), 14.0, 130, (1.0, 0.97, 0.92))

    # Realistische Unterverteilung hinter & rechts neben dem Hero-LS (linke Schnittseite -Y bleibt 100 % frei!)
    env = bpy.data.objects.new("Sicherungskasten_Env", None)
    bpy.context.collection.objects.link(env)
    rp.import_stl("din_rail", mats["steel"], loc_mm=(27.0, 0.0, 0.0), parent=env)
    rp.make_box("Cabinet_BackPanel", (4.0, 420.0, 260.0), (39.0, 40.0, 0.0), mats["cabinet_white"], bevel_mm=0.8, parent=env)
    rp.make_box("Cabinet_TopRailFrame", (76.0, 420.0, 8.0), (6.0, 40.0, 126.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    rp.make_box("Cabinet_BotRailFrame", (76.0, 420.0, 8.0), (6.0, 40.0, -126.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    rp.make_box("Cabinet_RightWall", (76.0, 8.0, 260.0), (6.0, 246.0, 0.0), mats["cabinet_white"], bevel_mm=1.0, parent=env)
    rp.make_box("Bus_N", (8.0, 90.0, 8.0), (33.0, 128.0, 88.0), mats["brass"], bevel_mm=0.4, parent=env)
    rp.make_box("PhaseComb_Ins", (7.5, 118.0, 8.5), (14.0, 38.0, -45.5), mats["pa_dark"], bevel_mm=0.5, parent=env)
    rp.make_box("PhaseComb_Cu", (2.0, 110.0, 7.0), (14.0, 38.0, -40.5), mats["copper_bar"], bevel_mm=0.2, parent=env)

    # Nachbar-Automaten rechts (+Y) neben dem Hero-LS
    for idx, y_off in enumerate((18.2, 36.4, 54.6)):
        nb = bpy.data.objects.new(f"Neighbor_MCB_{idx}", None)
        bpy.context.collection.objects.link(nb)
        nb.location = (0.0, y_off * S, 0.0)
        nb.parent = env
        rp.import_stl("housing_back", mats["pa_grey"], parent=nb)
        rp.import_stl("housing_front_closed", mats["pa_grey"], parent=nb)
        rp.import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=nb)
        rp.make_label_plane(f"NB_Label_{idx}", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=nb)
        rp.make_box(f"NB_Flag_{idx}", (1.0, 4.2, 2.8), (-33.85, 0.0, -14.8), mats["flag_green"], bevel_mm=0.18, parent=nb)

    # FI-Schutzschalter rechts daneben
    rcd = bpy.data.objects.new("Neighbor_RCD", None)
    bpy.context.collection.objects.link(rcd)
    rcd.location = (0.0, 84.0 * S, 0.0)
    rcd.scale = (1.0, 2.0, 1.0)
    rcd.parent = env
    rp.import_stl("housing_back", mats["pa_grey"], parent=rcd)
    rp.import_stl("housing_front_closed", mats["pa_grey"], parent=rcd)
    rp.import_stl("toggle_lever", mats["toggle_black"], loc_mm=(-23.0, 0.0, 0.0), rot_deg=(0, 28.0, 0), parent=rcd)
    rp.make_label_plane("RCD_Label", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["rcd_label"], rot_deg=(90, 0, -90), parent=rcd)

    # Realistisch verlegte Adern (braun L, blau N, gelb-grün PE)
    for nm, pts, mk in [
        ("Wire_L_Hero", [(14.0, 0.5, 36.0), (16.0, 4.0, 66.0), (22.0, 28.0, 88.0), (26.0, 60.0, 118.0)], "wire_brown"),
        ("Wire_L_1", [(14.0, 18.2, 36.0), (17.0, 22.0, 68.0), (23.0, 48.0, 92.0), (26.0, 78.0, 118.0)], "wire_brown"),
        ("Wire_L_2", [(14.0, 36.4, 36.0), (18.0, 40.0, 70.0), (24.0, 68.0, 94.0), (26.0, 96.0, 118.0)], "wire_brown"),
        ("Wire_L_3", [(14.0, 54.6, 36.0), (19.0, 58.0, 72.0), (25.0, 84.0, 96.0), (26.0, 114.0, 118.0)], "wire_brown"),
        ("Wire_N_1", [(14.0, 84.0, 36.0), (18.0, 80.0, 68.0), (25.0, 95.0, 92.0)], "wire_blue"),
        ("Wire_Supply_L", [(14.0, 84.0, -36.0), (16.0, 76.0, -72.0), (22.0, 52.0, -98.0), (26.0, 38.0, -120.0)], "wire_brown"),
        ("Wire_Supply_N", [(14.0, 70.0, -36.0), (17.0, 62.0, -76.0), (24.0, 40.0, -100.0), (26.0, 22.0, -120.0)], "wire_blue"),
    ]:
        rp.make_curve_tube(nm, pts, 1.55, mats[mk], parent=env, smooth=True)

    root = bpy.data.objects.new("Hero_MCB_Anim", None)
    bpy.context.collection.objects.link(root)

    # 1. Rückschale + Rahmen + abnehmbare Frontschale
    rp.import_stl("housing_back", mats["pa_dark"], parent=root)
    rp.import_stl("housing_frame_cutaway", mats["pa_grey"], parent=root)
    rp.import_stl("din_clip", mats["din_clip_blue"], loc_mm=(29.0, 0.0, -40.5), parent=root)

    front_cover_pivot = bpy.data.objects.new("FrontCoverPivot", None)
    bpy.context.collection.objects.link(front_cover_pivot)
    front_cover_pivot.parent = root
    rp.import_stl("housing_front_closed", mats["pa_grey"], parent=front_cover_pivot)
    # Sauber positioniertes Frontlabel & Schaltstellungsflag (ohne Überlappung!)
    rp.make_label_plane("MCB_Label_Front", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=front_cover_pivot)
    flag_obj = rp.make_box("Flag_Window", (1.0, 4.2, 2.8), (-33.85, 0.0, -14.8), mats["flag_green"], bevel_mm=0.18, parent=front_cover_pivot)

    # 6 Nietdome
    for i, (rx, rz) in enumerate([(29.5, 36.5), (29.5, -36.5), (29.5, 22.0), (-29.0, 18.0), (-29.0, -18.0), (6.0, -37.5)]):
        rp.make_cyl(f"Case_Rivet_{i}", 1.45, 11.5, (rx, 3.2, rz), mats["brass"], rot_deg=(90, 0, 0), parent=root)

    # 1b. Innenleben-Gruppe (wird im geschlossenen Intro ausgeblendet, damit nichts durch die Außenwand ragt!)
    interior_group = bpy.data.objects.new("InteriorGroup", None)
    bpy.context.collection.objects.link(interior_group)
    interior_group.parent = root

    # 2. Klemmen & Kupferschienen
    for prefix, z_pos, rot in [("term_in", 33.8, (0, 0, 0)), ("term_out", -33.8, (180, 0, 0))]:
        rp.import_stl(f"{prefix}_cage", mats["brass"], loc_mm=(14.0, 0.5, z_pos), rot_deg=rot, parent=root)
        rp.import_stl(f"{prefix}_screw", mats["steel"], loc_mm=(14.0, 0.5, z_pos), rot_deg=rot, parent=root)
    # Klemmbügel direkt als präzise Stahlplatte in der Klemme (verhindert STL-Doppeloffset)
    rp.make_box("term_in_stirrup", (7.2, 10.2, 1.2), (14.0, 0.5, 34.3), mats["steel"], bevel_mm=0.15, parent=root)
    rp.make_box("term_out_stirrup", (7.2, 10.2, 1.2), (14.0, 0.5, -34.3), mats["steel"], bevel_mm=0.15, parent=root)
    rp.import_stl("busbar_top_to_coil", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=interior_group)
    rp.import_stl("busbar_coil_to_fixed", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=interior_group)
    rp.import_stl("busbar_bimetal_to_out", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=interior_group)

    # 3. Kipphebel (animiert)
    toggle_pivot = bpy.data.objects.new("TogglePivot", None)
    bpy.context.collection.objects.link(toggle_pivot)
    toggle_pivot.location = (-23.0 * S, 0.0, 0.0)
    toggle_pivot.parent = root
    rp.import_stl("toggle_lever", mats["toggle_black"], parent=toggle_pivot)
    rp.make_cyl("Toggle_Pin", 1.45, 13.8, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=toggle_pivot)

    # 4. Magnetspule, Rückholfeder & animierter Schlaganker
    coil_loc = (4.0, 0.2, 15.0)
    rp.import_stl("coil_bobbin", mats["pa_bobbin"], loc_mm=coil_loc, parent=interior_group)
    rp.make_helix("Magnetspule_Helix", 6.5, 14.8, 10, 0.72, coil_loc, mats["copper_enamel"], rot_deg=(0, 90, 0), parent=interior_group, add_leads=True)
    rp.make_helix("Plunger_ReturnSpring", 2.3, 6.2, 6, 0.28, (-6.0, 0.2, 15.0), mats["steel"], rot_deg=(0, 90, 0), parent=interior_group)
    rp.import_stl("coil_core", mats["steel_dark"], loc_mm=coil_loc, parent=interior_group)

    plunger_group = bpy.data.objects.new("PlungerGroup", None)
    bpy.context.collection.objects.link(plunger_group)
    plunger_group.location = tuple(c * S for c in coil_loc)
    plunger_group.parent = interior_group
    rp.import_stl("plunger", mats["steel"], parent=plunger_group)
    rp.import_stl("striker", mats["brass"], parent=plunger_group)

    # 5. Zweischicht-Bimetall mit Shape-Key "BEND" für echte flüssige Biegung!
    bm_pivot = bpy.data.objects.new("BimetalGroup", None)
    bpy.context.collection.objects.link(bm_pivot)
    bm_pivot.location = (18.5 * S, 0.2 * S, -17.5 * S)
    bm_pivot.parent = interior_group
    rp.make_box("Bimetal_ClampBase", (6.2, 6.8, 5.2), (0.0, 0.0, 0.0), mats["brass"], bevel_mm=0.3, parent=bm_pivot)
    rp.make_cyl("Bimetal_CalScrew", 1.7, 7.5, (4.8, 0.0, 0.5), mats["steel"], rot_deg=(0, 90, 0), parent=bm_pivot)
    rp.make_cyl("Bimetal_CalNut", 2.7, 2.2, (3.2, 0.0, 0.5), mats["brass"], rot_deg=(0, 90, 0), segs=6, parent=bm_pivot)

    bimetal_objs = []
    segs = 22
    h_mm = 26.5
    max_bend_mm = -4.2
    for layer_idx, (x_off, mat_key, nm) in enumerate([
        (-0.62, "bimetal_brass", "Bimetal_Layer_HighExp"),
        (0.62, "bimetal_invar", "Bimetal_Layer_Invar"),
        (0.0, "bimetal_seam", "Bimetal_BondSeam"),
    ]):
        thick = 0.16 if layer_idx == 2 else 1.05
        bm = bmesh.new()
        rings = []
        for i in range(segs + 1):
            u = i / segs
            z = 2.0 + u * h_mm
            hx = thick * 0.5 * S
            hy = (2.85 if layer_idx == 2 else 2.75) * S
            cx = x_off * S
            cz = z * S
            rings.append((
                bm.verts.new((cx - hx, -hy, cz)),
                bm.verts.new((cx + hx, -hy, cz)),
                bm.verts.new((cx + hx, hy, cz)),
                bm.verts.new((cx - hx, hy, cz)),
            ))
        for i in range(segs):
            a, b = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new((a[k], a[kn], b[kn], b[k]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(nm)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(nm, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mats[mat_key])
        obj.parent = bm_pivot
        obj.shape_key_add(name="Basis", from_mix=False)
        sk = obj.shape_key_add(name="BEND", from_mix=False)
        for v in sk.data:
            u = max(0.0, min(1.0, (v.co.z / S - 2.0) / h_mm))
            v.co = Vector((v.co.x + max_bend_mm * (u * u) * S, v.co.y, v.co.z))
        bimetal_objs.append(obj)

    # 6. Isolierte Auslöseschiene (Trip Bar)
    trip_bar = bpy.data.objects.new("TripBarGroup", None)
    bpy.context.collection.objects.link(trip_bar)
    trip_bar.parent = interior_group
    rp.make_box("TripBar_Insulated", (21.5, 4.4, 2.2), (3.8, 0.2, 6.8), mats["pa_phenolic"], bevel_mm=0.3, parent=trip_bar)
    rp.make_box("TripBar_ContactPad", (2.6, 5.0, 4.2), (14.6, 0.2, 7.6), mats["brass"], bevel_mm=0.25, parent=trip_bar)

    # 7. Schaltschloss (Klinke + Feder)
    latch_pivot = bpy.data.objects.new("LatchPivot", None)
    bpy.context.collection.objects.link(latch_pivot)
    latch_pivot.location = (-13.5 * S, 0.2 * S, 7.2 * S)
    latch_pivot.parent = interior_group
    rp.import_stl("latch_plate", mats["steel"], parent=latch_pivot)
    rp.make_cyl("Latch_Pin", 1.25, 9.5, (0.0, 0.0, 0.0), mats["brass"], rot_deg=(90, 0, 0), parent=latch_pivot)
    rp.make_curve_tube("Toggle_LinkRod", [(-21.0, 0.2, 3.0), (-15.0, 0.2, 4.5), (-9.0, 0.2, -1.5)], 0.9, mats["steel"], parent=interior_group, smooth=False)
    rp.make_helix("Latch_TensionSpring", 1.7, 7.8, 8, 0.26, (-16.5, -1.2, 2.0), mats["steel"], rot_deg=(0, 22, 0), parent=interior_group)

    # 8. Festkontakt + Beweglicher Kontaktarm + Kupferlitze
    rp.import_stl("fixed_contact_carrier", mats["copper_bar"], loc_mm=(2.2, 0.2, -11.5), parent=interior_group)
    rp.make_cyl("Fixed_AgNi_Rivet", 2.0, 2.2, (-0.5, 0.2, -13.5), mats["silver_agni"], rot_deg=(0, 90, 0), parent=interior_group)

    arm_pivot = bpy.data.objects.new("MovingContactPivot", None)
    bpy.context.collection.objects.link(arm_pivot)
    arm_pivot.location = (-8.5 * S, 0.2 * S, -2.0 * S)
    arm_pivot.parent = interior_group
    rp.import_stl("moving_contact_arm", mats["copper_bar"], parent=arm_pivot)
    rp.make_cyl("Moving_PivotPin", 1.45, 9.2, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=arm_pivot)
    rp.make_cyl("Moving_AgNi_Rivet", 2.0, 2.2, (3.6, 0.0, -11.2), mats["silver_agni"], rot_deg=(0, 90, 0), parent=arm_pivot)

    for strand_i, dy in enumerate((-0.7, 0.0, 0.7)):
        pts = [(-7.0, 0.2 + dy, -5.5), (-2.0, -1.6 + dy * 0.6, -2.0), (6.0, -2.0 + dy * 0.5, -5.5), (12.5, -1.0 + dy * 0.5, -12.5), (17.5, 0.2 + dy * 0.4, -16.5)]
        rp.make_curve_tube(f"Copper_Braid_{strand_i}", pts, 0.62, mats["copper_enamel"], parent=interior_group, smooth=True)

    # 9. Deion-Löschkammer (11 V-Kerben-Bleche)
    chute_root = bpy.data.objects.new("ArcChute", None)
    bpy.context.collection.objects.link(chute_root)
    chute_root.location = (-22.5 * S, 0.2 * S, -22.5 * S)
    chute_root.parent = interior_group
    for i in range(11):
        rp.import_stl("arc_chute_plate", mats["steel_dark"], loc_mm=(0.0, 0.0, (i - 5.0) * 2.45), parent=chute_root, edge_split_deg=25.0)
    rp.make_box("ArcChute_BackWall", (20.0, 1.5, 29.0), (0.0, 7.6, 0.0), mats["pa_phenolic"], bevel_mm=0.3, parent=chute_root)
    rp.make_box("ArcChute_LeftRail", (1.8, 15.0, 29.0), (-9.8, 0.0, 0.0), mats["pa_phenolic"], bevel_mm=0.3, parent=chute_root)

    # 10. Mehrsträngiger Plasma-Lichtbogen + Funken + Licht (skaliert über Keyframes!)
    arc_group = bpy.data.objects.new("PlasmaArcGroup", None)
    bpy.context.collection.objects.link(arc_group)
    arc_group.parent = root
    rng = random.Random(42)
    p_start = Vector((-1.4, -0.3, -13.6))
    p_end = Vector((-13.4, -0.6, -17.6))
    for s_idx in range(6):
        pts = []
        steps = 12
        spread = 0.55 if s_idx < 2 else 1.45
        for k in range(steps + 1):
            u = k / steps
            base = p_start.lerp(p_end, u)
            env = math.sin(u * math.pi)
            jitter = Vector((rng.uniform(-spread, spread), rng.uniform(-0.5, 0.5), rng.uniform(-spread * 1.2, spread * 1.2))) * env
            pts.append(tuple(base + Vector((0, 0, -1.8 * env + (s_idx - 2.5) * 0.55 * env)) + jitter))
        mat_k = "arc_core" if s_idx < 2 else ("arc_halo" if s_idx < 4 else "arc_violet")
        rad = 0.14 if s_idx < 2 else (0.28 if s_idx < 4 else 0.15)
        rp.make_curve_tube(f"PlasmaArc_Filament_{s_idx}", pts, rad, mats[mat_k], parent=arc_group, smooth=False)

    for sp_i in range(18):
        bm_s = bmesh.new()
        bmesh.ops.create_uvsphere(bm_s, u_segments=8, v_segments=6, radius=rng.uniform(0.14, 0.28) * S)
        ms = bpy.data.meshes.new(f"ArcSpark_{sp_i}")
        bm_s.to_mesh(ms)
        bm_s.free()
        so = bpy.data.objects.new(f"ArcSpark_{sp_i}", ms)
        bpy.context.collection.objects.link(so)
        so.location = (rng.uniform(-15.0, -0.5) * S, rng.uniform(-2.2, 1.0) * S, rng.uniform(-23.0, -11.8) * S)
        so.data.materials.append(mats["spark_hot"])
        so.parent = arc_group

    ld = bpy.data.lights.new("Plasma_Arc_Light", type="POINT")
    ld.color = (0.18, 0.68, 1.0)
    ld.energy = 0.0
    ld.shadow_soft_size = 0.03
    arc_light = bpy.data.objects.new("Plasma_Arc_Light", ld)
    bpy.context.collection.objects.link(arc_light)
    arc_light.location = (-6.2 * S, -2.0 * S, -15.5 * S)
    arc_light.parent = root

    # Kamera (9:16 vertikal, sanfte filmische Bewegungen)
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 50.0
    cam_d.clip_start = 0.005
    cam_d.clip_end = 50.0
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    # Keyframes setzen (Frame 1..300)
    for f in range(1, 301, 2):
        sc.frame_set(f)
        t = (f - 1) / 30.0

        # Frontschale gleitet sauber NACH OBEN & leicht nach links aus dem Bild (nie vor die Kamera!)
        open_u = _smoothstep(1.8, 3.2, t)
        front_cover_pivot.location = (0.0, -open_u * 8.0 * S, open_u * 135.0 * S)
        hide_fc = open_u >= 0.99
        front_cover_pivot.hide_render = hide_fc
        front_cover_pivot.keyframe_insert("location", frame=f)
        front_cover_pivot.keyframe_insert("hide_render", frame=f)
        for fc in front_cover_pivot.children_recursive:
            fc.hide_render = hide_fc
            fc.keyframe_insert("hide_render", frame=f)

        # Innenbauteile nur sichtbar, sobald die Schale beginnt sich zu öffnen (sauberes geschlossenes Intro!)
        hide_int = t < 1.82
        for ch in interior_group.children_recursive:
            if ch.name != "PlasmaArcGroup" and not ch.name.startswith("PlasmaArc_") and not ch.name.startswith("ArcSpark_") and ch.name != "Plasma_Arc_Light":
                ch.hide_render = hide_int
                ch.keyframe_insert("hide_render", frame=f)

        # Bimetall biegt sich (3.4s -> 5.6s)
        bend_u = _smoothstep(3.4, 5.6, t)
        for bo in bimetal_objs:
            sk = bo.data.shape_keys.key_blocks["BEND"]
            sk.value = 0.08 + 0.92 * bend_u
            sk.keyframe_insert("value", frame=f)

        # Auslöseschiene wird vom Bimetall geschoben
        trip_bar.location = (-2.2 * bend_u * S, 0.0, 0.0)
        trip_bar.keyframe_insert("location", frame=f)

        # Schlaganker schießt schnell raus (5.6s -> 6.05s)
        snap_u = _smoothstep(5.6, 6.05, t)
        plunger_group.location = ((coil_loc[0] - 3.8 * snap_u) * S, coil_loc[1] * S, coil_loc[2] * S)
        plunger_group.keyframe_insert("location", frame=f)

        # Klinke, Kipphebel & beweglicher Kontaktarm öffnen (5.8s -> 6.6s)
        trip_u = _smoothstep(5.8, 6.6, t)
        latch_pivot.rotation_euler = (0.0, math.radians(-4.0 + 18.0 * trip_u), 0.0)
        latch_pivot.keyframe_insert("rotation_euler", frame=f)
        toggle_pivot.rotation_euler = (0.0, math.radians(28.0 - 60.0 * trip_u), 0.0)
        toggle_pivot.keyframe_insert("rotation_euler", frame=f)
        arm_pivot.rotation_euler = (0.0, math.radians(16.0 * trip_u), 0.0)
        arm_pivot.keyframe_insert("rotation_euler", frame=f)

        # Plasma-Lichtbogen zündet bei Kontakttrennung (6.15s -> 8.65s) mit leichtem Flackern
        if 6.15 <= t <= 8.65:
            arc_env = _smoothstep(6.15, 6.45, t) * (1.0 - _smoothstep(8.15, 8.65, t))
            flicker = 0.85 + 0.15 * math.sin(t * 58.0)
            arc_group.scale = (arc_env * flicker, arc_env, arc_env * flicker)
            arc_group.hide_render = False
            for ac in arc_group.children_recursive:
                if ac.type != "LIGHT":
                    ac.hide_render = False
                    ac.keyframe_insert("hide_render", frame=f)
            ld.energy = 4.2 * arc_env * flicker
        else:
            arc_group.scale = (0.001, 0.001, 0.001)
            arc_group.hide_render = True
            for ac in arc_group.children_recursive:
                if ac.type != "LIGHT":
                    ac.hide_render = True
                    ac.keyframe_insert("hide_render", frame=f)
            ld.energy = 0.0
        arc_group.keyframe_insert("scale", frame=f)
        arc_group.keyframe_insert("hide_render", frame=f)
        ld.keyframe_insert("energy", frame=f)

        # Filmische Kamerafahrt im hellen Sicherungskasten (von Gesamt-Verteilung -> Hero-Cutaway -> Auslösen!)
        u_reveal = _smoothstep(1.5, 3.5, t)
        u_mid = _smoothstep(4.2, 6.4, t)
        u_end = _smoothstep(8.4, 9.8, t)

        p0 = Vector((-255, -145, 32))   # Heller Sicherungskasten (FI, 3x B16, Kabel!)
        p1 = Vector((-82, -220, 18))    # Cutaway 3/4 Übersicht (ganzer Schalter inkl. Nachbar-Automaten dahinter!)
        p2 = Vector((-54, -200, -4))    # Fokus Spule / Kontakt / Lichtbogen
        p3 = Vector((-92, -234, 18))    # Sauberes Finale

        cam_pos = p0.lerp(p1, u_reveal).lerp(p2, u_mid).lerp(p3, u_end)
        tgt_pos = Vector((0, 32, 0)).lerp(Vector((-2, 6, -1)), u_reveal).lerp(Vector((-4, 2, -6)), u_mid).lerp(Vector((-1, 8, -2)), u_end)

        cam.location = cam_pos * S
        direction = tgt_pos * S - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

    return sc


def main():
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "test"
    sc = build_animated_scene()

    if mode == "test":
        sc.render.resolution_x = 720
        sc.render.resolution_y = 1280
        sc.render.resolution_percentage = 100
        for f in (25, 125, 215):
            sc.frame_set(f)
            out = OUT_DIR / f"test_f{f:03d}.jpg"
            sc.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
            print(f"TEST_FRAME_DONE: {out}")
    else:
        sc.render.resolution_x = 720
        sc.render.resolution_y = 1280
        sc.render.resolution_percentage = 100
        sc.render.filepath = str(FRAMES_DIR / "frame_####.jpg")
        bpy.ops.render.render(animation=True)
        print("ANIMATION_DONE")


if __name__ == "__main__":
    main()
