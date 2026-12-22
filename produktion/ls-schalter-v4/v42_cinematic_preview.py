"""
v42_cinematic_preview.py – Wisonaut LS-Schalter V4.2 (Cinematic Camera & Editing).

Zusammenhängende, stumme 10-Sekunden-Kameravorschau (300 Frames @ 30 FPS, 9:16)
ausschließlich für das KURZSCHLUSS-Szenario mit DURCHGEHENDER globaler Mechanikzeit
über alle 7 bewusst komponierten Einstellungen (keine zurückgesetzte Mechanik an Schnitten!):

  Shot 1 (0,0–1,3 s | F  1– 39): Sicherungskasten Establishing (38 mm, dezenter Dolly-In)
  Shot 2 (1,3–2,6 s | F 40– 78): Annäherung an B16 & elegante Freilegung des Innenlebens (50 mm)
  Shot 3 (2,6–4,0 s | F 79–120): Extreme Makro Magnetspule -> Focus Pull auf Schlaganker (82 mm, f/3.2)
  Shot 4 (4,0–5,3 s | F121–159): Makro Entriegelung / Klinke folgt Schlagimpuls (Match Cut, 76 mm, f/4.0)
  Shot 5 (5,3–7,0 s | F160–210): Extreme Nahaufnahme Kontakttrennung & Lichtbogen-Zündung (88 mm, f/4.5)
  Shot 6 (7,0–8,8 s | F211–264): Verfolgung des Lichtbogens in die Deion-Löschkammer (78 mm, f/5.0)
  Shot 7 (8,8–10,0s | F265–300): Erlöschen & ruhige Abschlussaufnahme offener Kontakte (54 mm, f/8.0)

Modi:
  --mode keyframes : Rendert nur die 7 Schlüsselbilder (schnelle Framing-/Fokus-Prüfung)
  --mode full      : Rendert alle 300 Vorschau-Frames (432×768, 10 Samples + OIDN) -> MP4
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import render_v4_stills as r4
import v41_mechanics_and_motion as v41

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/v42_cinematic")
KEY_DIR = OUT_DIR / "keyframes"
FRAMES_DIR = OUT_DIR / "frames"
KEY_DIR.mkdir(parents=True, exist_ok=True)
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

S = r4.S
FPS = 30
TOTAL_FRAMES = 300  # exakt 10,00 s @ 30 FPS

# Schnitt-Grenzen (für QA-Skript & exakte Frame-Auswertung)
SHOT_CUTS = [
    (1, 39, "S1_Sicherungskasten"),
    (40, 78, "S2_Freilegung"),
    (79, 120, "S3_Magnetspule_FocusPull"),
    (121, 159, "S4_Entriegelung"),
    (160, 210, "S5_Kontakttrennung"),
    (211, 264, "S6_Loeschkammer"),
    (265, 300, "S7_Abschluss_Offen"),
]


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _ss(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return t * t * (3.0 - 2.0 * t)


def _ease_in(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return t * t


def _ease_out(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return 1.0 - (1.0 - t) ** 3


def compute_global_short_circuit(t: float) -> dict[str, float]:
    """
    Durchgehende globale Kurzschluss-Mechanikzeit (0..10 s) ohne Reset an Kameraschnitten!
    """
    cover_u = _ss(1.45, 2.48, t)
    plunger_u = _ease_in(2.92, 3.82, t)
    bar_u = _ss(3.75, 4.35, t)
    latch_u = _ss(3.92, 4.98, t)
    arm_raw = _ease_out(5.22, 6.45, t)
    settle = 0.0
    if 6.45 <= t <= 6.80:
        st = (t - 6.45) / 0.35
        settle = -0.02 * math.sin(st * math.pi) * (1.0 - st)
    arm_u = _clamp01(arm_raw + settle)
    toggle_u = _ss(5.28, 6.52, t)
    arc_active = 1.0 if (5.32 <= t <= 8.95) else 0.0
    arc_u = _clamp01((t - 5.32) / (8.95 - 5.32))
    return {
        "cover_u": cover_u,
        "plunger_u": plunger_u,
        "bimetal_u": 0.0,  # Bei Kurzschluss bleibt Bimetall kalt & gerade!
        "bar_u": bar_u,
        "latch_u": latch_u,
        "arm_u": arm_u,
        "toggle_u": toggle_u,
        "arc_active": arc_active,
        "arc_u": arc_u,
    }


def compute_camera_shot(t: float) -> tuple[Vector, Vector, float, float, float]:
    """
    Gibt (cam_loc_mm, cam_tgt_mm, lens_mm, fstop, focus_dist_mm) für alle 7 Einstellungen zurück.
    Bewusst harte Match Cuts an Shot-Grenzen, sanfte kontrollierte Bewegung innerhalb jeder Einstellung.
    """
    if t < 1.30:
        # Shot 1: Sicherungskasten Establishing (dezenter Dolly-In, 38 mm)
        u = _ss(0.0, 1.30, t)
        loc = Vector((-290, -142, 26)).lerp(Vector((-248, -128, 22)), u)
        tgt = Vector((0, 46, -2)).lerp(Vector((0, 26, 0)), u)
        return loc, tgt, 38.0, 6.3, (tgt - loc).length
    if t < 2.60:
        # Shot 2: Annäherung & Freilegung des Innenlebens (50 mm)
        u = _ss(1.30, 2.60, t)
        loc = Vector((-165, -145, 18)).lerp(Vector((-68, -182, 8)), u)
        tgt = Vector((-2, 6, 0)).lerp(Vector((1, 0, -2)), u)
        return loc, tgt, 50.0, 6.3, (tgt - loc).length
    if t < 4.00:
        # Shot 3: Extreme Makro Magnetspule -> ECHTER FOCUS PULL auf Schlaganker/Stößel!
        u = _ss(2.60, 4.00, t)
        loc = Vector((0, -108, 6)).lerp(Vector((-12, -102, 7)), u)
        tgt = Vector((3.0, 0.2, 15.0)).lerp(Vector((-4.5, 0.2, 15.0)), u)
        # Focus Pull von vorderer Kupferwicklung (nah) zum Schlaganker/Stößel (leicht tiefer & links)
        f_pt = Vector((4.5, -5.8, 15.0)).lerp(Vector((-7.0, 0.2, 15.0)), _ss(2.90, 3.70, t))
        return loc, tgt, 80.0, 3.2, (f_pt - loc).length
    if t < 5.30:
        # Shot 4: Mechanische Entriegelung – Kamera folgt Klinke & Feder (Match Cut aus Schlagimpuls)
        u = _ss(4.00, 5.30, t)
        loc = Vector((-28, -94, 8)).lerp(Vector((-24, -88, 2)), u)
        tgt = Vector((-10.5, 0.2, 6.0)).lerp(Vector((-11.5, 0.2, 1.5)), u)
        return loc, tgt, 76.0, 4.0, (tgt - loc).length
    if t < 7.00:
        # Shot 5: Kontakttrennung in Zeitlupe & Lichtbogen-Entstehung
        u = _ss(5.30, 7.00, t)
        loc = Vector((-14, -84, -11)).lerp(Vector((-20, -86, -13)), u)
        tgt = Vector((-3.5, 0.2, -13.2)).lerp(Vector((-6.2, 0.2, -14.8)), u)
        return loc, tgt, 88.0, 4.5, (tgt - loc).length
    if t < 8.80:
        # Shot 6: Verfolgung des Lichtbogens in die V-Kerben der Deion-Löschkammer
        u = _ss(7.00, 8.80, t)
        loc = Vector((-22, -88, -14)).lerp(Vector((-32, -96, -19)), u)
        tgt = Vector((-8.5, 0.2, -16.0)).lerp(Vector((-15.0, 0.2, -22.0)), u)
        return loc, tgt, 78.0, 5.0, (tgt - loc).length
    # Shot 7: Erlöschen & ruhige Abschlussaufnahme der sichtbar geöffneten Kontakte
    u = _ss(8.80, 10.00, t)
    loc = Vector((-64, -205, 10)).lerp(Vector((-74, -218, 12)), u)
    tgt = Vector((-1, 0, -2))
    return loc, tgt, 54.0, 8.0, (tgt - loc).length


def build_v42_scene():
    rig = v41.build_rig_v41("short_circuit")
    sc = rig["scene"]
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.fps = FPS
    sc.cycles.samples = 10
    sc.cycles.adaptive_threshold = 0.05
    sc.render.use_motion_blur = False  # Saubere Schnitte ohne Blur-Ghosting über Kameracuts!

    mats = r4.build_materials()
    # Abnehmbare Frontschale für Shot 1 & Shot 2 Reveal
    fc_pivot = bpy.data.objects.new("FrontCoverV42", None)
    bpy.context.collection.objects.link(fc_pivot)
    fc_pivot.parent = rig["root"]
    r4.import_stl("housing_front_closed", mats["pa_grey"], parent=fc_pivot)
    r4.make_label_plane("MCB_Label_V42", 15.8, 32.0, (-34.25, 0.0, 0.0), mats["mcb_label"], rot_deg=(90, 0, -90), parent=fc_pivot)
    flag_green = r4.make_box("Flag_Green_V42", (1.0, 4.2, 2.8), (-33.85, 0.0, -14.8), mats["flag_green"], bevel_mm=0.18, parent=fc_pivot)

    cam_d = bpy.data.cameras.new("CamV42")
    cam_d.clip_start = 0.005
    cam_d.clip_end = 50.0
    cam_d.dof.use_dof = True
    cam_o = bpy.data.objects.new("CamV42", cam_d)
    bpy.context.collection.objects.link(cam_o)
    sc.camera = cam_o

    rig["fc_pivot"] = fc_pivot
    rig["cam"] = cam_o
    rig["cam_data"] = cam_d
    return rig


def apply_v42_frame(rig: dict, f: int):
    t = (f - 1) / FPS
    k = compute_global_short_circuit(t)

    # Frontschale gleitet in Shot 2 elegant nach oben aus dem Bild
    cu = k["cover_u"]
    hide_fc = cu >= 0.99
    rig["fc_pivot"].location = (0.0, -cu * 8.0 * S, cu * 135.0 * S)
    rig["fc_pivot"].hide_render = hide_fc
    for ch in rig["fc_pivot"].children_recursive:
        ch.hide_render = hide_fc

    # Globale Kurzschluss-Kinematik (direkt auf V4.1-Rig angewendet!)
    dx_p = -3.8 * k["plunger_u"]
    rig["plunger_group"].location = ((4.0 + dx_p) * S, 0.2 * S, 15.0 * S)
    rig["return_spring"].scale = (1.0, 1.0, max(0.55, 1.0 - 0.38 * k["plunger_u"]))
    for bo in rig["bimetal_objs"]:
        bo.data.shape_keys.key_blocks["BEND"].value = 0.0
    rig["trip_bar"].location = (-3.65 * k["bar_u"] * S, 0.0, 0.0)
    rig["latch_pivot"].rotation_euler = (0.0, math.radians(-4.0 + 18.0 * k["latch_u"]), 0.0)
    rig["tension_spring"].scale = (1.0, 1.0, max(0.75, 1.0 - 0.16 * k["latch_u"]))
    arm_deg = 18.0 * k["arm_u"]
    rig["arm_pivot"].rotation_euler = (0.0, math.radians(arm_deg), 0.0)
    rig["toggle_pivot"].rotation_euler = (0.0, math.radians(28.0 - 60.0 * k["toggle_u"]), 0.0)

    # Dynamische Kupferlitze
    rot_m = Matrix.Rotation(math.radians(arm_deg), 3, "Y")
    p_braid = rig["piv_mm"] + (rot_m @ Vector((1.2, 0.0, -3.5)))
    rig["braid_ferrule_a"].location = tuple(p_braid * S)
    for si, co in enumerate(rig["braid_curves"]):
        dy = (si - 2.0) * 0.36
        dz = math.sin(si * 1.3) * 0.28
        pts = [
            p_braid + Vector((0.8, dy, dz)),
            Vector((-1.5, -1.6 + dy * 0.5, -1.8 + dz)),
            Vector((5.5, -1.8 + dy * 0.4, -5.8 - dz)),
            Vector((11.5, -0.9 + dy * 0.4, -12.6 + dz)),
            Vector((15.2, 0.2 + dy * 0.3, -16.8)),
        ]
        sp = co.data.splines[0]
        for pi, p in enumerate(pts):
            sp.points[pi].co = (p.x * S, p.y * S, p.z * S, 1.0)

    # Kontinuierlicher Kurzschluss-Lichtbogen V4.1
    p_mov_face = rig["piv_mm"] + (rot_m @ (rig["rivet_local"] + Vector((1.1, 0.0, 0.0))))
    p_fix_face = rig["p_fixed_center"] + Vector((-1.1, 0.0, 0.0))
    if k["arc_active"] > 0.5:
        au = k["arc_u"]
        fade = _ss(0.0, 0.14, au) * (1.0 - _ss(0.72, 1.0, au))
        climb_u = _ss(0.32, 0.80, au)
        chute_a = Vector((-8.2, -0.1, -15.6 - 5.2 * au))
        chute_b = Vector((-13.4, -0.2, -16.8 - 6.0 * au))
        a_pt = p_fix_face.lerp(chute_a, climb_u)
        b_pt = p_mov_face.lerp(chute_b, climb_u)
        base_strengths = (13.5, 5.5, 4.0)
        base_radii = (0.13, 0.25, 0.14)
        for ai, co in enumerate(rig["arc_curves"]):
            co.hide_render = fade <= 0.01
            # V4.3-Fix: Echte kontinuierliche Ausblendung von Emission & Dicke (kein Pop-Off!)
            em_node = co.data.materials[0].node_tree.nodes.get("Emission")
            if em_node is not None:
                em_node.inputs["Strength"].default_value = base_strengths[ai] * fade
            co.data.bevel_depth = base_radii[ai] * (0.25 + 0.75 * fade) * S
            sp = co.data.splines[0]
            n = len(sp.points)
            phase = t * (8.5 + ai * 1.9)
            for idx in range(n):
                u = idx / (n - 1)
                env = math.sin(u * math.pi)
                base = a_pt.lerp(b_pt, u)
                w1 = math.sin(u * math.pi * 2.5 - phase) * (0.60 + 0.50 * climb_u) * env
                w2 = math.cos(u * math.pi * 4.0 + phase * 0.7) * 0.22 * env
                p = base + Vector((w2 * 0.42, (ai - 1.0) * 0.22 * env, w1 - 1.4 * climb_u * env))
                sp.points[idx].co = (p.x * S, p.y * S, p.z * S, 1.0)
        rig["arc_light"].location = tuple(((a_pt + b_pt) * 0.5 + Vector((0, -1.8, 0))) * S)
        rig["arc_light_data"].energy = 3.8 * fade
    else:
        for co in rig["arc_curves"]:
            co.hide_render = True
        rig["arc_light_data"].energy = 0.0

    # 7-Shot-Kameraregie inkl. Focus Pull
    loc, tgt, lens, fstop, fdist = compute_camera_shot(t)
    cam = rig["cam"]
    cd = rig["cam_data"]
    cam.location = loc * S
    cam.rotation_euler = ((tgt - loc) * S).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    cd.dof.aperture_fstop = fstop
    cd.dof.focus_distance = fdist * S

    bpy.context.view_layer.update()


def main():
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "keyframes"
    rig = build_v42_scene()
    sc = rig["scene"]

    if mode == "keyframes":
        sc.render.resolution_x = 540
        sc.render.resolution_y = 960
        sc.cycles.samples = 20
        picks = [
            (18, "shot01_sicherungskasten.jpg"),
            (62, "shot02_freilegung.jpg"),
            (105, "shot03_magnetspule_focuspull.jpg"),
            (138, "shot04_entriegelung.jpg"),
            (182, "shot05_kontakttrennung.jpg"),
            (238, "shot06_loeschkammer.jpg"),
            (288, "shot07_abschluss_offen.jpg"),
        ]
        for f, nm in picks:
            apply_v42_frame(rig, f)
            out = KEY_DIR / nm
            sc.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
            print(f"V42_KEYFRAME: {out}")
    elif mode == "full":
        sc.render.resolution_x = 432
        sc.render.resolution_y = 768
        sc.cycles.samples = 10
        for old in FRAMES_DIR.glob("frame_*.jpg"):
            old.unlink()
        for f in range(1, TOTAL_FRAMES + 1):
            apply_v42_frame(rig, f)
            sc.render.filepath = str(FRAMES_DIR / f"frame_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("V42_FULL_FRAMES_DONE")
    else:
        raise SystemExit(f"Unbekannter Modus: {mode}")


if __name__ == "__main__":
    main()
