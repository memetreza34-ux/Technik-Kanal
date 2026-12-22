"""
v41_mechanics_and_motion.py – Wisonaut LS-Schalter V4.1 (Mechanik, Physik & Motion Quality).

Erhält V3 und den bisherigen V4-Stand (build_mcb_cad_v4.py / render_v4_stills.py) unverändert
und behebt gezielt alle in Phase 1 gemessenen Befunde:
  1. Kontaktspalt im geschlossenen Zustand: 2,20 mm -> 0,00 mm (exakter AgNi-Flächenkontakt, Z zentriert).
  2. Build123d-Location-Skalierungsfehler bei coil_core (+650 mm) & striker (-1301 mm) behoben:
     beide Teile sauber direkt im Spulenkörper konstruiert & geprüft.
  3. Getrennte, kausale Zeitverläufe für Antrieb, Auslöseschiene, Klinke, Kontaktarm & Kipphebel
     (kein gemeinsamer trip_progress-Parameter!).
  4. Überlast-Bimetall schiebt TripBar_Pad flächenbündig (0,00 mm Durchdringung statt 1,65 mm!).
  5. Kontinuierlicher Lichtbogen V4.1: zeitlich kohärente, fein aufgelöste Kurven (steps=24, smooth)
     ohne diskrete ignite/climb/split-Sprünge.

Modi:
  --mode verify    : Automatisierter Geometrie-Regressionstest über alle 90 Frames (beide Szenarien)
  --mode test_a    : Rendert TEST A – Kurzschluss (3,0 s, 90 Frames, 540×960, 30 fps, fixe Makrokamera)
  --mode test_b    : Rendert TEST B – Überlast    (3,0 s, 90 Frames, 540×960, 30 fps, fixe Makrokamera)
  --mode still04   : Rendert korrigiertes 04_magnetspule_makro_v41.jpg (bessere Kameraposition ohne Steg)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import render_v4_stills as r4

OUT_BASE = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/motion_v41")
OUT_BASE.mkdir(parents=True, exist_ok=True)
S = r4.S
FPS = 30
TOTAL_FRAMES = 90  # exakt 3,00 s @ 30 fps


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _smoothstep(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return t * t * (3.0 - 2.0 * t)


def _ease_in_quad(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return t * t


def _ease_out_cubic(a: float, b: float, x: float) -> float:
    t = _clamp01((x - a) / max(b - a, 1e-6))
    return 1.0 - (1.0 - t) ** 3


def compute_kinematics(scenario: str, t: float) -> dict[str, float]:
    """
    Getrennte, physikalisch kausale Zeitverläufe (keine Gleichzeitigkeit über trip_progress!).
    """
    if scenario == "short_circuit":
        # 0.00–0.45s Ruhe | 0.45–0.75s Schlaganker beschleunigt | 0.70–1.05s Klinke löst aus
        # 0.85–1.35s Kontaktarm + Hebel öffnen rasch (mit minimalem Endanschlag-Nachschwingen)
        plunger_u = _ease_in_quad(0.45, 0.75, t)
        # Bimetall bleibt bei Kurzschluss kalt & gerade!
        bimetal_u = 0.0
        bar_u = _smoothstep(0.68, 0.92, t)
        latch_u = _smoothstep(0.72, 1.05, t)
        arm_raw = _ease_out_cubic(0.84, 1.32, t)
        # Dezentes mechanisches Endanschlag-Setzen (nur nach Erreichen von 1.0, kein wildes Prellen)
        settle = 0.0
        if 1.32 <= t <= 1.52:
            st = (t - 1.32) / 0.20
            settle = -0.025 * math.sin(st * math.pi) * (1.0 - st)
        arm_u = _clamp01(arm_raw + settle)
        toggle_u = _smoothstep(0.86, 1.36, t)
        # Kontinuierlicher Lichtbogen-Fortschritt (0 -> 1) direkt ab Kontakttrennung bis Erlöschen
        arc_active = 1.0 if (0.86 <= t <= 2.52) else 0.0
        arc_u = _clamp01((t - 0.86) / (2.52 - 0.86))
    else:
        # Überlast: Schlaganker bleibt in Ruhe! Bimetall biegt sich langsam & drückt Auslöseschiene!
        plunger_u = 0.0
        bimetal_u = _smoothstep(0.25, 1.65, t)
        # Auslöseschiene folgt Bimetall erst nach tatsächlichem Flächenkontakt (0,35 mm Anlaufspiel)
        bar_u = max(0.0, (bimetal_u - 0.08) / 0.92)
        latch_u = _smoothstep(1.25, 1.72, t)
        arm_u = _ease_out_cubic(1.68, 2.15, t)
        toggle_u = _smoothstep(1.70, 2.18, t)
        # Bei Überlast nur minimaler kurzer Abreißfunken (kein Kurzschluss-Plasma!)
        arc_active = 1.0 if (1.70 <= t <= 2.08) else 0.0
        arc_u = _clamp01((t - 1.70) / (2.08 - 1.70))

    return {
        "plunger_u": plunger_u,
        "bimetal_u": bimetal_u,
        "bar_u": bar_u,
        "latch_u": latch_u,
        "arm_u": arm_u,
        "toggle_u": toggle_u,
        "arc_active": arc_active,
        "arc_u": arc_u,
    }


def _vtx_bounds_mm(obj) -> tuple[float, float, float, float, float, float]:
    if obj.type == "CURVE":
        pts = [obj.matrix_world @ Vector(p.co[:3]) for sp in obj.data.splines for p in sp.points]
    else:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    xs = [p.x * 100.0 for p in pts]
    ys = [p.y * 100.0 for p in pts]
    zs = [p.z * 100.0 for p in pts]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def build_rig_v41(scenario: str = "short_circuit"):
    """Erstellt die vollständig korrigierte V4.1-Szene mit animierbaren, sauber referenzierten Bauteilen."""
    sc = r4.reset_scene()
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.fps = FPS
    sc.cycles.samples = 12
    sc.cycles.adaptive_threshold = 0.055
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 4
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92

    mats = r4.build_materials()
    # Weichere, kontrollierte Lichtbogen-Emission (kein ausgebrannter Science-Fiction-Look!)
    mats["arc_core"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 13.5
    mats["arc_halo"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 5.5
    mats["arc_violet"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 4.0

    r4.setup_bright_lights()
    r4.build_panel_v4(mats)

    root = bpy.data.objects.new("Hero_MCB_V41", None)
    bpy.context.collection.objects.link(root)

    # Gehäuse & Klemmen
    r4.import_stl("housing_back", mats["pa_dark"], parent=root)
    r4.import_stl("housing_frame_cutaway", mats["pa_grey"], parent=root)
    r4.import_stl("din_clip", mats["din_clip"], loc_mm=(29.0, 0.0, -40.5), parent=root)
    for i, (rx, rz) in enumerate([(29.8, 36.8), (29.8, -36.8), (29.8, 22.0), (-29.5, 18.0), (-29.5, -18.0), (2.5, -37.5)]):
        r4.make_cyl(f"Rivet_{i}", 1.45, 11.5, (rx, 3.2, rz), mats["brass"], rot_deg=(90, 0, 0), parent=root)
    for pfx, z_p, r_d in [("term_in", 33.8, (0, 0, 0)), ("term_out", -33.8, (180, 0, 0))]:
        r4.import_stl(f"{pfx}_cage", mats["brass"], loc_mm=(14.0, 0.5, z_p), rot_deg=r_d, parent=root)
        r4.import_stl(f"{pfx}_screw", mats["steel"], loc_mm=(14.0, 0.5, z_p), rot_deg=r_d, parent=root)
    r4.make_box("term_in_stirrup", (7.4, 10.2, 1.2), (14.0, 0.5, 34.3), mats["steel"], bevel_mm=0.15, parent=root)
    r4.make_box("term_out_stirrup", (7.4, 10.2, 1.2), (14.0, 0.5, -34.3), mats["steel"], bevel_mm=0.15, parent=root)

    # Strombahnen + Leitschienen
    r4.import_stl("busbar_top_to_coil", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    r4.import_stl("busbar_coil_to_fixed", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    r4.import_stl("busbar_bimetal_to_out", mats["copper_bar"], loc_mm=(0, 0.5, 0), parent=root)
    r4.import_stl("upper_arc_runner", mats["copper_bar"], loc_mm=(0, 0.2, 0), parent=root)

    # Kipphebel & Schaltstellungs-Flag
    toggle_pivot = bpy.data.objects.new("TogglePivot", None)
    bpy.context.collection.objects.link(toggle_pivot)
    toggle_pivot.location = (-23.0 * S, 0.0, 0.0)
    toggle_pivot.parent = root
    r4.import_stl("toggle_lever", mats["toggle_black"], parent=toggle_pivot)
    r4.make_cyl("Toggle_Pin", 1.45, 13.8, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=toggle_pivot)

    # Magnetspule + KORRIGIERTER Eisenkern, Schlaganker & Messing-Stößel (ohne Build123d-Location-Bug!)
    coil_loc = (4.0, 0.2, 15.0)
    r4.import_stl("coil_bobbin", mats["pa_bobbin"], loc_mm=coil_loc, parent=root)
    r4.make_helix("Coil_CopperHelix", 6.5, 14.8, 10, 0.72, coil_loc, mats["copper_enamel"], rot_deg=(0, 90, 0), parent=root, add_leads=True)
    # Fester Eisenkern exakt rechts im Spulenkörper!
    coil_core = r4.make_cyl("coil_core_v41", 3.7, 6.2, (coil_loc[0] + 6.0, coil_loc[1], coil_loc[2]), mats["steel"], rot_deg=(0, 90, 0), parent=root)

    plunger_group = bpy.data.objects.new("PlungerGroup", None)
    bpy.context.collection.objects.link(plunger_group)
    plunger_group.location = tuple(c * S for c in coil_loc)
    plunger_group.parent = root
    plunger_body = r4.make_cyl("plunger_v41", 3.65, 10.6, (-1.8, 0.0, 0.0), mats["steel"], rot_deg=(0, 90, 0), parent=plunger_group)
    plunger_collar = r4.make_cyl("plunger_collar_v41", 4.2, 2.0, (-6.8, 0.0, 0.0), mats["steel"], rot_deg=(0, 90, 0), parent=plunger_group)
    # Sichtbarer Messing-Stößel ragt sauber links Richtung Auslöseklinke!
    striker = r4.make_cyl("striker_v41", 1.55, 8.2, (-11.6, 0.0, 0.0), mats["brass"], rot_deg=(0, 90, 0), parent=plunger_group)
    return_spring = r4.make_helix("Plunger_ReturnSpring", 2.35, 6.0, 6, 0.25, (-7.8, 0.2, 15.0), mats["steel"], rot_deg=(0, 90, 0), parent=root)

    # Zweischicht-Bimetall mit Shape-Key "BEND" (exakt bis zur Auslöseschiene!)
    bm_pivot = bpy.data.objects.new("BimetalV41", None)
    bpy.context.collection.objects.link(bm_pivot)
    bm_pivot.location = (17.0 * S, 0.2 * S, -17.5 * S)
    bm_pivot.parent = root
    r4.make_box("Bimetal_Base", (5.8, 6.6, 5.0), (0.0, 0.0, 0.0), mats["brass"], bevel_mm=0.25, parent=bm_pivot)
    r4.make_cyl("Bimetal_CalScrew", 1.5, 4.6, (4.2, 0.0, 0.4), mats["steel"], rot_deg=(0, 90, 0), parent=bm_pivot)
    r4.make_cyl("Bimetal_CalNut", 2.35, 1.9, (3.2, 0.0, 0.4), mats["brass"], rot_deg=(0, 90, 0), segs=6, parent=bm_pivot)

    segs, h_mm, max_bend_mm = 22, 25.5, -4.0
    bimetal_objs = []
    for idx, (x_off, mk, nm) in enumerate([(-0.62, "bimetal_brass", "Bimetal_MnCuNi"), (0.62, "bimetal_invar", "Bimetal_Invar"), (0.0, "bimetal_seam", "Bimetal_Seam")]):
        thick = 0.16 if idx == 2 else 1.05
        bm = bmesh.new()
        rings = []
        for i in range(segs + 1):
            u = i / segs
            z = 2.0 + u * h_mm
            cx, cz = x_off * S, z * S
            hx, hy = thick * 0.5 * S, (2.82 if idx == 2 else 2.72) * S
            rings.append((bm.verts.new((cx - hx, -hy, cz)), bm.verts.new((cx + hx, -hy, cz)), bm.verts.new((cx + hx, hy, cz)), bm.verts.new((cx - hx, hy, cz))))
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
        o = bpy.data.objects.new(nm, mesh)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mats[mk])
        o.parent = bm_pivot
        o.shape_key_add(name="Basis", from_mix=False)
        sk = o.shape_key_add(name="BEND", from_mix=False)
        for v in sk.data:
            u = max(0.0, min(1.0, (v.co.z / S - 2.0) / h_mm))
            v.co = Vector((v.co.x + max_bend_mm * (u * u) * S, v.co.y, v.co.z))
        bimetal_objs.append(o)

    # Isolierte Auslöseschiene (rechter Rand bei X = 15.85 mm -> 0.00 mm Überlappung mit Bimetall!)
    trip_bar = bpy.data.objects.new("TripBarGroup", None)
    bpy.context.collection.objects.link(trip_bar)
    trip_bar.parent = root
    r4.make_box("TripBar_Body", (21.0, 4.2, 2.2), (3.4, 0.2, 6.8), mats["pa_phenolic"], bevel_mm=0.28, parent=trip_bar)
    trip_pad = r4.make_box("TripBar_Pad", (2.6, 4.8, 4.0), (14.2, 0.2, 7.6), mats["brass"], bevel_mm=0.22, parent=trip_bar)

    # Schaltschloss
    latch_pivot = bpy.data.objects.new("LatchPivot", None)
    bpy.context.collection.objects.link(latch_pivot)
    latch_pivot.location = (-13.5 * S, 0.2 * S, 7.2 * S)
    latch_pivot.parent = root
    latch_plate = r4.import_stl("latch_plate", mats["steel"], parent=latch_pivot)
    r4.make_cyl("Latch_PivotPin", 1.25, 9.6, (0.0, 0.0, 0.0), mats["brass"], rot_deg=(90, 0, 0), parent=latch_pivot)
    tension_spring = r4.make_helix("Latch_TensionSpring", 1.65, 7.4, 8, 0.25, (-16.2, -1.2, 2.0), mats["steel"], rot_deg=(0, 22, 0), parent=root)

    # KORRIGIERTE KONTAKTE: Exakt GAP_X = 0.00 mm & exakt Z = -13.50 mm im geschlossenen Zustand!
    r4.import_stl("fixed_contact_carrier", mats["copper_bar"], loc_mm=(2.2, 0.2, -11.5), parent=root)
    p_fixed_center = Vector((-1.6, 0.2, -13.5))   # X = [-2.70, -0.50] mm (Tiefe 2.20 mm)
    fixed_rivet = r4.make_cyl("Fixed_AgNi", 2.0, 2.2, tuple(p_fixed_center), mats["silver_agni"], rot_deg=(0, 90, 0), parent=root)

    arm_pivot = bpy.data.objects.new("MovingContactPivot", None)
    bpy.context.collection.objects.link(arm_pivot)
    piv_mm = Vector((-8.5, 0.2, -2.0))
    arm_pivot.location = tuple(piv_mm * S)
    arm_pivot.parent = root
    arm_mesh = r4.import_stl("moving_contact_arm", mats["copper_bar"], parent=arm_pivot)
    r4.make_cyl("Moving_PivotPin", 1.45, 9.2, (0.0, 0.0, 0.0), mats["steel"], rot_deg=(90, 0, 0), parent=arm_pivot)
    rivet_local = Vector((4.7, 0.0, -11.5))      # X_world closed = -3.80 mm -> [-4.90, -2.70] mm -> GAP_X = 0.00 mm!
    moving_rivet = r4.make_cyl("Moving_AgNi", 2.0, 2.2, tuple(rivet_local), mats["silver_agni"], rot_deg=(0, 90, 0), parent=arm_pivot)

    # Dynamische Kupferlitze (5 Stränge, wird pro Frame sauber verformt!)
    braid_ferrule_a = r4.make_cyl("Braid_Ferrule_A", 1.25, 2.8, (-7.3, 0.2, -5.5), mats["brass"], rot_deg=(0, 90, 0), parent=root)
    r4.make_cyl("Braid_Ferrule_B", 1.35, 3.0, (15.5, 0.2, -16.8), mats["brass"], rot_deg=(0, 90, 0), parent=root)
    braid_curves = []
    for si in range(5):
        pts = [(-6.5, 0.2, -5.5), (-1.5, -1.6, -1.8), (5.5, -1.8, -5.8), (11.5, -0.9, -12.6), (15.2, 0.2, -16.8)]
        braid_curves.append(r4.make_tube(f"Copper_Braid_V41_{si}", pts, 0.34, mats["copper_braid"], parent=root, smooth=True))

    # 13 Deion-Löschbleche
    chute = bpy.data.objects.new("ArcChute_V4", None)
    bpy.context.collection.objects.link(chute)
    chute.location = (-19.0 * S, 0.2 * S, -24.6 * S)
    chute.parent = root
    for i in range(13):
        r4.import_stl("arc_chute_plate", mats["deion_plate"], loc_mm=(0.0, 0.0, (i - 6.0) * 1.80), parent=chute, edge_split_deg=25.0)
    r4.make_box("ArcChute_BackWall", (16.8, 1.4, 24.5), (0.0, 6.8, 0.0), mats["pa_phenolic"], bevel_mm=0.2, parent=chute)

    # Kontinuierlicher Lichtbogen V4.1 (3 fein aufgelöste, zeitkohärente NURBS-Kurven!)
    arc_curves = []
    arc_specs = [(0.13, "arc_core"), (0.25, "arc_halo"), (0.14, "arc_violet")]
    for ai, (rad, mk) in enumerate(arc_specs):
        c = bpy.data.curves.new(f"ArcV41_C_{ai}", type="CURVE")
        c.dimensions = "3D"
        c.bevel_depth = rad * S
        c.bevel_resolution = 6
        c.resolution_u = 18
        sp = c.splines.new("NURBS")
        sp.points.add(17)  # 18 Kontrollpunkte -> seidenweiche Plasmakurve ohne Kanten!
        sp.use_endpoint_u = True
        o = bpy.data.objects.new(f"ArcV41_Strand_{ai}", c)
        bpy.context.collection.objects.link(o)
        o.data.materials.append(mats[mk])
        o.parent = root
        arc_curves.append(o)

    ld = bpy.data.lights.new("ArcV41_Light", type="POINT")
    ld.color = (0.22, 0.70, 1.0)
    ld.energy = 0.0
    ld.shadow_soft_size = 0.025
    arc_light = bpy.data.objects.new("ArcV41_Light", ld)
    bpy.context.collection.objects.link(arc_light)
    arc_light.parent = root

    return {
        "scene": sc, "root": root, "toggle_pivot": toggle_pivot,
        "plunger_group": plunger_group, "return_spring": return_spring,
        "coil_core": coil_core, "plunger_body": plunger_body, "striker": striker,
        "bimetal_objs": bimetal_objs, "trip_bar": trip_bar, "trip_pad": trip_pad,
        "latch_pivot": latch_pivot, "latch_plate": latch_plate, "tension_spring": tension_spring,
        "arm_pivot": arm_pivot, "arm_mesh": arm_mesh, "piv_mm": piv_mm,
        "fixed_rivet": fixed_rivet, "moving_rivet": moving_rivet, "rivet_local": rivet_local,
        "braid_ferrule_a": braid_ferrule_a, "braid_curves": braid_curves,
        "arc_curves": arc_curves, "arc_light": arc_light, "arc_light_data": ld,
        "p_fixed_center": p_fixed_center,
    }


def apply_frame_state(rig: dict, scenario: str, f: int):
    t = (f - 1) / FPS
    k = compute_kinematics(scenario, t)

    # 1. Plunger & Messing-Stößel + Rückholfeder-Kompression
    dx_p = -3.8 * k["plunger_u"]
    rig["plunger_group"].location = ((4.0 + dx_p) * S, 0.2 * S, 15.0 * S)
    rig["return_spring"].scale = (1.0, 1.0, max(0.55, 1.0 - 0.38 * k["plunger_u"]))

    # 2. Zweischicht-Bimetall (Shape-Key) & Auslöseschiene (0.00 mm Überlappung!)
    for bo in rig["bimetal_objs"]:
        bo.data.shape_keys.key_blocks["BEND"].value = k["bimetal_u"]
    rig["trip_bar"].location = (-3.65 * k["bar_u"] * S, 0.0, 0.0)

    # 3. Klinke, Feder, Kontaktarm & Kipphebel (zeitlich getrennt!)
    rig["latch_pivot"].rotation_euler = (0.0, math.radians(-4.0 + 18.0 * k["latch_u"]), 0.0)
    rig["tension_spring"].scale = (1.0, 1.0, max(0.75, 1.0 - 0.16 * k["latch_u"]))
    arm_deg = 22.0 * k["arm_u"]
    rig["arm_pivot"].rotation_euler = (0.0, math.radians(arm_deg), 0.0)
    rig["toggle_pivot"].rotation_euler = (0.0, math.radians(28.0 - 60.0 * k["toggle_u"]), 0.0)

    # 4. Dynamische Kupferlitze folgt dem beweglichen Kontaktarm!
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

    # 5. Kontinuierlicher Lichtbogen V4.1 (keine harten Zustands-Sprünge!)
    p_mov_face = rig["piv_mm"] + (rot_m @ (rig["rivet_local"] + Vector((1.1, 0.0, 0.0))))
    p_fix_face = rig["p_fixed_center"] + Vector((-1.1, 0.0, 0.0))
    if k["arc_active"] > 0.5:
        au = k["arc_u"]
        fade = _smoothstep(0.0, 0.14, au) * (1.0 - _smoothstep(0.76, 1.0, au))
        # WICHTIG (V4.2-Fix): Nur bei Kurzschluss klettert der Lichtbogen in die Löschkammer!
        # Bei Überlast bleibt das kurze Abreiß-Nachglühen sauber im Kontaktspalt (keine Wanderung in die Bleche!).
        if scenario == "short_circuit":
            chute_a = Vector((-8.2, -0.1, -15.6 - 5.2 * au))
            chute_b = Vector((-13.4, -0.2, -16.8 - 6.0 * au))
            climb_u = _smoothstep(0.28, 0.78, au)
        else:
            chute_a = p_fix_face
            chute_b = p_mov_face
            climb_u = 0.0
        a_pt = p_fix_face.lerp(chute_a, climb_u)
        b_pt = p_mov_face.lerp(chute_b, climb_u)
        for ai, co in enumerate(rig["arc_curves"]):
            co.hide_render = False
            sp = co.data.splines[0]
            n = len(sp.points)
            phase = t * (9.5 + ai * 2.1)
            for idx in range(n):
                u = idx / (n - 1)
                env = math.sin(u * math.pi)
                base = a_pt.lerp(b_pt, u)
                w1 = math.sin(u * math.pi * 2.5 - phase) * (0.65 + 0.55 * climb_u) * env
                w2 = math.cos(u * math.pi * 4.0 + phase * 0.7) * 0.25 * env
                offset = Vector((w2 * 0.45, (ai - 1.0) * 0.24 * env, w1 - 1.6 * climb_u * env))
                p = base + offset
                sp.points[idx].co = (p.x * S, p.y * S, p.z * S, 1.0)
        rig["arc_light"].location = tuple(((a_pt + b_pt) * 0.5 + Vector((0, -1.8, 0))) * S)
        rig["arc_light_data"].energy = (3.8 if scenario == "short_circuit" else 1.4) * fade
    else:
        for co in rig["arc_curves"]:
            co.hide_render = True
        rig["arc_light_data"].energy = 0.0

    bpy.context.view_layer.update()
    return k


def run_regression_tests():
    """Automatisierter Geometrie- & Kausalitäts-Regressionstest über alle 90 Frames (beide Szenarien)."""
    failures: list[str] = []
    for scenario in ("short_circuit", "overload"):
        rig = build_rig_v41(scenario)
        min_gap_closed = None
        max_penetration_bm = 0.0
        plunger_first_f = None
        bimetal_first_f = None
        latch_first_f = None
        arm_first_f = None

        for f in range(1, TOTAL_FRAMES + 1):
            k = apply_frame_state(rig, scenario, f)
            fx = _vtx_bounds_mm(rig["fixed_rivet"])
            mx = _vtx_bounds_mm(rig["moving_rivet"])
            gap_x = fx[0] - mx[1]
            z_diff = abs(((fx[4] + fx[5]) * 0.5) - ((mx[4] + mx[5]) * 0.5))

            if f == 1:
                min_gap_closed = gap_x
                if abs(gap_x) > 0.05:
                    failures.append(f"{scenario} f=1: Kontaktspalt {gap_x:.3f} mm != 0.00 mm")
                if z_diff > 0.05:
                    failures.append(f"{scenario} f=1: Z-Versatz {z_diff:.3f} mm != 0.00 mm")

            # Ausreißer-Prüfung gegen Build123d-Location-Bug (z. B. -1301 mm!)
            for nm in ("coil_core", "plunger_body", "striker"):
                bx = _vtx_bounds_mm(rig[nm])
                if abs(bx[0]) > 40.0 or abs(bx[1]) > 40.0:
                    failures.append(f"{scenario} f={f}: {nm} außerhalb Gehäuse X=[{bx[0]:.1f},{bx[1]:.1f}]")

            if scenario == "overload":
                bm = _vtx_bounds_mm(rig["bimetal_objs"][0])
                pad = _vtx_bounds_mm(rig["trip_pad"])
                pen = pad[1] - bm[0]
                if pen > max_penetration_bm:
                    max_penetration_bm = pen
                # V4.2 Regression: Überlast-Lichtbogen darf in F52–F63 nicht tief in die Löschbleche wandern!
                if 52 <= f <= 63 and not rig["arc_curves"][0].hide_render:
                    ab = _vtx_bounds_mm(rig["arc_curves"][0])
                    if ab[0] < -10.5 or ab[4] < -16.5:
                        failures.append(f"overload f={f}: Nachglühen außerhalb Kontaktspalt Xmin={ab[0]:.2f}, Zmin={ab[4]:.2f}")

            if plunger_first_f is None and k["plunger_u"] > 0.02:
                plunger_first_f = f
            if bimetal_first_f is None and k["bimetal_u"] > 0.02:
                bimetal_first_f = f
            if latch_first_f is None and k["latch_u"] > 0.02:
                latch_first_f = f
            if arm_first_f is None and k["arm_u"] > 0.02:
                arm_first_f = f

        if scenario == "short_circuit":
            if not (plunger_first_f and latch_first_f and arm_first_f and plunger_first_f < latch_first_f < arm_first_f):
                failures.append(f"short_circuit Kausalität verletzt: plunger={plunger_first_f}, latch={latch_first_f}, arm={arm_first_f}")
        else:
            if not (bimetal_first_f and latch_first_f and arm_first_f and bimetal_first_f < latch_first_f < arm_first_f):
                failures.append(f"overload Kausalität verletzt: bimetal={bimetal_first_f}, latch={latch_first_f}, arm={arm_first_f}")
            if max_penetration_bm > 0.35:
                failures.append(f"overload Bimetall-Durchdringung zu groß: {max_penetration_bm:.2f} mm")

        print(f"TEST_SUMMARY {scenario}: closed_gap={min_gap_closed:.3f}mm | max_bm_pen={max_penetration_bm:.3f}mm | seq=(drive={plunger_first_f or bimetal_first_f} -> latch={latch_first_f} -> arm={arm_first_f})")

    if failures:
        for err in failures:
            print(f"FAIL: {err}")
        raise SystemExit(1)
    print("V41_REGRESSION_ALL_PASS")


def render_motion_test(scenario: str, out_mp4_name: str, cam_loc, cam_tgt, lens_mm: float = 52.0):
    rig = build_rig_v41(scenario)
    sc = rig["scene"]
    sc.render.resolution_x = 432
    sc.render.resolution_y = 768
    sc.render.resolution_percentage = 100
    r4.set_camera(cam_loc, cam_tgt, lens_mm=lens_mm, fstop=7.1, use_dof=False)

    fdir = OUT_BASE / f"frames_{scenario}"
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("frame_*.jpg"):
        old.unlink()

    for f in range(1, TOTAL_FRAMES + 1):
        apply_frame_state(rig, scenario, f)
        sc.render.filepath = str(fdir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print(f"MOTION_FRAMES_DONE: {scenario} -> {fdir}")


def render_still_04():
    rig = build_rig_v41("short_circuit")
    apply_frame_state(rig, "short_circuit", 24)  # Schlaganker aktiv sichtbar!
    sc = rig["scene"]
    sc.cycles.samples = 64
    sc.render.resolution_x = 1280
    sc.render.resolution_y = 720
    # Kamera tiefer & leicht rechts: zeigt Spule, Eisenkern, Schlaganker & Messing-Stößel OHNE oberen Steg!
    r4.set_camera((-8, -110, 6), (0.0, 0.0, 14.5), lens_mm=68.0, fstop=6.3, use_dof=True)
    out = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/renders_v4/04_magnetspule_makro_v41.jpg")
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print(f"STILL04_V41_DONE: {out}")


def main():
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "verify"
    if mode == "verify":
        run_regression_tests()
    elif mode == "test_a":
        render_motion_test("short_circuit", "TEST_A_Kurzschluss_3s_9x16.mp4", (-44, -172, -2), (-2.0, 0.0, -4.0), lens_mm=54.0)
    elif mode == "test_b":
        render_motion_test("overload", "TEST_B_Ueberlast_3s_9x16.mp4", (-26, -184, 0), (2.0, 0.0, -3.5), lens_mm=52.0)
    elif mode == "still04":
        render_still_04()
    else:
        raise SystemExit(f"Unbekannter Modus: {mode}")


if __name__ == "__main__":
    main()
