"""
electro_parts.py – Wiederverwendbare elektromechanische CAD-Baugruppen für Wisonaut (Blender 5.2).

Bietet physikalisch plausible, wiederverwendbare Komponenten für 9:16-Shorts und 16:9-Langvideos:
  - add_din_rail():       genormte 35-mm-Hutschiene (EN 60715)
  - add_copper_coil():    schraubenförmige Magnetspule aus Kupferdraht
  - add_bimetal_strip():  zweilagiger Bimetallstreifen mit Shape-Key "BEND" für thermische Biegung
  - add_arc_chute():      Deion-Löschkammer mit gestapelten Löschblechen
  - add_screw_terminal(): Käfigzugklemme mit Anschluss-Schraube
  - build_mcb_assembly(): komplette wiederverwendbare Leitungsschutzschalter-Baugruppe (LS-Schalter)
                          für Short (9:16) und Langvideo (16:9)
"""
from __future__ import annotations

import math
import bpy
import bmesh
from mathutils import Vector

import pro_materials as pm


def _link_obj(name: str, mesh: bpy.types.Mesh, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(name: str, size=(1.0, 1.0, 1.0), bevel: float = 0.0015, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0 and min(size) > bevel * 3:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return _link_obj(name, mesh, loc=loc, rot=rot, mat=mat, parent=parent)


def _make_cyl(name: str, radius: float, depth: float, segs: int = 24, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return _link_obj(name, mesh, loc=loc, rot=rot, mat=mat, parent=parent)


def _make_matte_plastic(name: str, color=(0.82, 0.84, 0.86, 1.0), roughness: float = 0.38) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _make_copper_mat(name: str = "Wisonaut_Copper") -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.78, 0.36, 0.16, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.96
        bsdf.inputs["Roughness"].default_value = 0.24
    return mat


def _make_glow_mat(name: str, color=(0.18, 0.88, 0.95, 1.0), strength: float = 6.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def add_din_rail(name: str = "DIN_Rail", length: float = 0.22, loc=(0, 0, 0), parent=None) -> bpy.types.Object:
    """Genormte 35-mm-Hutschiene (EN 60715) aus verzinktem Stahl."""
    mat = pm.make_brushed_steel_mat(f"{name}_Steel", base_col=(0.55, 0.57, 0.60), rough_min=0.22, rough_max=0.36)
    # 2D-Hutprofil im YZ-Querschnitt, extrudiert entlang X
    pts = [
        (0.0, -0.0175), (0.0012, -0.0175), (0.0012, -0.0125),
        (0.0075, -0.0125), (0.0075, 0.0125), (0.0012, 0.0125),
        (0.0012, 0.0175), (0.0, 0.0175), (0.0, 0.0112),
        (0.0062, 0.0112), (0.0062, -0.0112), (0.0, -0.0112),
    ]
    bm = bmesh.new()
    v_front = [bm.verts.new((-length * 0.5, y, z)) for (y, z) in pts]
    v_back = [bm.verts.new((length * 0.5, y, z)) for (y, z) in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_front[i], v_front[j], v_back[j], v_back[i]))
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return _link_obj(name, mesh, loc=loc, mat=mat, parent=parent)


def add_copper_coil(
    name: str = "Magnetspule",
    radius: float = 0.0085,
    height: float = 0.022,
    turns: int = 8,
    wire_radius: float = 0.0011,
    loc=(0, 0, 0),
    rot=(0, 0, 0),
    parent=None,
) -> bpy.types.Object:
    """Echte schraubenförmige Kupfer-Magnetspule (3D-Helix-Kurve mit Bevel)."""
    curve = bpy.data.curves.new(f"{name}_Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = wire_radius
    curve.bevel_resolution = 4
    spline = curve.splines.new("POLY")
    steps = turns * 18
    spline.points.add(steps)
    for i in range(steps + 1):
        u = i / steps
        ang = u * turns * 2.0 * math.pi
        x = radius * math.cos(ang)
        y = radius * math.sin(ang)
        z = (u - 0.5) * height
        spline.points[i].co = (x, y, z, 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(_make_copper_mat(f"{name}_CopperMat"))
    if parent is not None:
        obj.parent = parent
    return obj


def add_bimetal_strip(
    name: str = "Bimetallstreifen",
    length: float = 0.028,
    width: float = 0.006,
    thickness: float = 0.0014,
    bend_dx: float = 0.0075,
    segments: int = 16,
    loc=(0, 0, 0),
    parent=None,
) -> bpy.types.Object:
    """
    Zweilagiger Bimetallstreifen (unten fixiert bei z=0, ragt bis z=length).
    Enthält Shape-Key "BEND" (Wert 0.0 = gerade, 1.0 = thermisch gebogen um +bend_dx in X).
    """
    bm = bmesh.new()
    rings = []
    hx, hy = thickness * 0.5, width * 0.5
    for i in range(segments + 1):
        z = (i / segments) * length
        v0 = bm.verts.new((-hx, -hy, z))
        v1 = bm.verts.new((hx, -hy, z))
        v2 = bm.verts.new((hx, hy, z))
        v3 = bm.verts.new((-hx, hy, z))
        rings.append((v0, v1, v2, v3))
    for i in range(segments):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((a[k], a[kn], b[kn], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    mat = pm.make_brushed_steel_mat(f"{name}_Mat", base_col=(0.68, 0.52, 0.34), rough_min=0.20, rough_max=0.34)
    obj = _link_obj(name, mesh, loc=loc, mat=mat, parent=parent)

    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="BEND", from_mix=False)
    for v in sk.data:
        u = max(0.0, min(1.0, v.co.z / max(length, 1e-6)))
        # Quadratische Biegelinie eines einseitig eingespannten Bimetalls
        dx = bend_dx * (u * u)
        dz = -0.35 * (bend_dx * bend_dx / max(length, 1e-6)) * (u ** 3)
        v.co = Vector((v.co.x + dx, v.co.y, v.co.z + dz))
    return obj


def add_arc_chute(
    name: str = "Loeschkammer",
    plate_count: int = 9,
    plate_w: float = 0.015,
    plate_d: float = 0.009,
    plate_t: float = 0.0009,
    spacing: float = 0.0022,
    loc=(0, 0, 0),
    parent=None,
) -> bpy.types.Object:
    """Deion-Lichtbogen-Löschkammer aus gestapelten ferromagnetischen Löschblechen."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    if parent is not None:
        root.parent = parent

    plate_mat = pm.make_cast_steel_mat(f"{name}_PlateMat", base_col=(0.30, 0.32, 0.36), rough_min=0.28, rough_max=0.44)
    total_h = (plate_count - 1) * spacing
    for i in range(plate_count):
        z = -total_h * 0.5 + i * spacing
        _make_box(f"{name}_Blech_{i:02d}", size=(plate_w, plate_d, plate_t), bevel=0.0002, loc=(0, 0, z), mat=plate_mat, parent=root)

    # Nur hintere Isolier-Wange, damit die gestapelten Löschbleche im Querschnitt von vorn klar sichtbar bleiben
    ins_mat = _make_matte_plastic(f"{name}_Insul", color=(0.14, 0.15, 0.18, 1.0), roughness=0.55)
    _make_box(f"{name}_Wange_R", size=(plate_w * 0.96, 0.0012, total_h + 0.004), bevel=0.0003, loc=(0, plate_d * 0.52, 0), mat=ins_mat, parent=root)
    return root


def add_screw_terminal(name: str = "Anschlussklemme", loc=(0, 0, 0), parent=None) -> bpy.types.Object:
    """Käfigzugklemme aus Messing mit Anschluss-Schraube."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    if parent is not None:
        root.parent = parent
    brass = pm.make_machined_brass_mat(f"{name}_Brass")
    steel = pm.make_brushed_steel_mat(f"{name}_Screw", base_col=(0.68, 0.70, 0.74), rough_min=0.18, rough_max=0.32)
    _make_box(f"{name}_Cage", size=(0.011, 0.010, 0.011), bevel=0.0008, loc=(0, 0, 0), mat=brass, parent=root)
    _make_cyl(f"{name}_Head", radius=0.0036, depth=0.0032, loc=(0, 0, 0.0068), mat=steel, parent=root)
    return root


def build_mcb_assembly(name: str = "LS_Schalter", loc=(0, 0, 0)) -> dict[str, bpy.types.Object]:
    """
    Baut eine vollständige, physikalisch plausible Leitungsschutzschalter-Baugruppe (1 TE = 18 mm Breite,
    85 mm Höhe, 68 mm Tiefe – skaliert 1:1 in Metern) mit einzeln animierbaren Funktionsgruppen.

    Rückgabe-Dict für direkte Animation und TrackRecorder-Anbindung:
      root, housing_back, housing_front (zum Aufschieben/Cutaway), toggle_pivot,
      bimetal (Shape-Key "BEND"), coil, plunger (Schlaganker), latch_arm (Klinke),
      moving_contact_pivot, fixed_contact, arc_chute, arc_glow, terminal_in, terminal_out, din_rail.
    """
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc

    body_mat = _make_matte_plastic(f"{name}_Body", color=(0.14, 0.16, 0.19, 1.0), roughness=0.45)
    front_mat = _make_matte_plastic(f"{name}_Front", color=(0.74, 0.77, 0.80, 1.0), roughness=0.34)
    accent_bar_mat = _make_matte_plastic(f"{name}_Stripe", color=(0.12, 0.56, 0.54, 1.0), roughness=0.30)
    toggle_mat = _make_matte_plastic(f"{name}_Toggle", color=(0.10, 0.12, 0.15, 1.0), roughness=0.26)
    copper_mat = _make_copper_mat(f"{name}_Copper")
    steel_mat = pm.make_brushed_steel_mat(f"{name}_Steel", base_col=(0.56, 0.59, 0.64), rough_min=0.18, rough_max=0.32)
    brass_mat = pm.make_machined_brass_mat(f"{name}_Brass")
    arc_mat = _make_glow_mat(f"{name}_ArcGlow", color=(0.25, 0.92, 1.0, 1.0), strength=16.0)

    # Hutschiene hinter dem Gerät (Y = +0.012)
    din_rail = add_din_rail(f"{name}_DIN", length=0.14, loc=(0.0, 0.013, 0.0), parent=root)

    # Rückwand-Gehäuse (dunkle technische Innenkammer für hohen Kontrast zu Kupfer, Messing & Stahl)
    housing_back = _make_box(f"{name}_Back", size=(0.068, 0.011, 0.085), bevel=0.002, loc=(0.0, 0.0055, 0.0), mat=body_mat, parent=root)

    # Vorderer Gehäusedeckel mit plastischem Bedienrahmen & Statusstreifen
    housing_front = _make_box(f"{name}_FrontCover", size=(0.068, 0.007, 0.085), bevel=0.002, loc=(0.0, -0.0075, 0.0), mat=front_mat, parent=root)
    _make_box(f"{name}_FrontBezel", size=(0.022, 0.003, 0.046), bevel=0.001, loc=(-0.020, -0.0045, 0.004), mat=body_mat, parent=housing_front)
    _make_box(f"{name}_FrontStripe", size=(0.006, 0.0025, 0.072), bevel=0.0005, loc=(0.024, -0.0042, 0.0), mat=accent_bar_mat, parent=housing_front)

    # Kipphebel (vorne links bei X = -0.035, Z = +0.008)
    toggle_pivot = bpy.data.objects.new(f"{name}_TogglePivot", None)
    bpy.context.collection.objects.link(toggle_pivot)
    toggle_pivot.location = (-0.032, -0.001, 0.008)
    toggle_pivot.parent = root
    _make_box(f"{name}_ToggleLever", size=(0.016, 0.012, 0.009), bevel=0.0015, loc=(-0.008, 0.0, 0.0), mat=toggle_mat, parent=toggle_pivot)

    # Obere & untere Schraubklemme
    terminal_in = add_screw_terminal(f"{name}_Klemme_Oben", loc=(0.014, -0.001, 0.036), parent=root)
    terminal_out = add_screw_terminal(f"{name}_Klemme_Unten", loc=(0.014, -0.001, -0.036), parent=root)

    # Thermischer Auslöser: Bimetallstreifen (rechts oben)
    bimetal = add_bimetal_strip(f"{name}_Bimetall", length=0.028, width=0.006, thickness=0.0016, bend_dx=-0.008, loc=(0.022, -0.001, -0.002), parent=root)

    # Elektromagnetischer Schnellauslöser: Kupfer-Magnetspule + beweglicher Schlaganker (Mitte oben)
    coil = add_copper_coil(f"{name}_Magnetspule", radius=0.0078, height=0.020, turns=7, wire_radius=0.0010, loc=(0.001, -0.001, 0.014), rot=(0.0, math.pi * 0.5, 0.0), parent=root)
    plunger = _make_cyl(f"{name}_Schlaganker", radius=0.0038, depth=0.022, loc=(0.002, -0.001, 0.014), rot=(0.0, math.pi * 0.5, 0.0), mat=steel_mat, parent=root)

    # Schaltschloss / Auslöseklinke (Mitte links)
    latch_arm = _make_box(f"{name}_Schaltschloss", size=(0.016, 0.005, 0.004), bevel=0.0005, loc=(-0.015, -0.001, 0.010), mat=brass_mat, parent=root)

    # Festkontakt & beweglicher Schaltkontakt (Mitte unten)
    fixed_contact = _make_box(f"{name}_Festkontakt", size=(0.005, 0.006, 0.014), bevel=0.0005, loc=(0.006, -0.001, -0.012), mat=copper_mat, parent=root)
    moving_contact_pivot = bpy.data.objects.new(f"{name}_BewegkontaktPivot", None)
    bpy.context.collection.objects.link(moving_contact_pivot)
    moving_contact_pivot.location = (-0.010, -0.001, -0.004)
    moving_contact_pivot.parent = root
    _make_box(f"{name}_BewegkontaktArm", size=(0.016, 0.005, 0.0035), bevel=0.0004, loc=(0.007, 0.0, -0.005), mat=copper_mat, parent=moving_contact_pivot)

    # Deion-Löschkammer (unten links)
    arc_chute = add_arc_chute(f"{name}_Loeschkammer", plate_count=8, plate_w=0.018, plate_d=0.009, spacing=0.0023, loc=(-0.014, -0.001, -0.024), parent=root)

    # Kontrollierter Lichtbogen-Kern (startet unsichtbar mit scale=0, erscheint nur kurz bei Kontakttrennung!)
    arc_glow = _make_cyl(f"{name}_Lichtbogen", radius=0.0018, depth=0.013, segs=12, loc=(0.001, -0.0015, -0.015), rot=(0.0, math.pi * 0.35, 0.0), mat=arc_mat, parent=root)
    arc_glow.scale = (0.0, 0.0, 0.0)

    return {
        "root": root,
        "din_rail": din_rail,
        "housing_back": housing_back,
        "housing_front": housing_front,
        "toggle_pivot": toggle_pivot,
        "bimetal": bimetal,
        "coil": coil,
        "plunger": plunger,
        "latch_arm": latch_arm,
        "fixed_contact": fixed_contact,
        "moving_contact_pivot": moving_contact_pivot,
        "arc_chute": arc_chute,
        "arc_glow": arc_glow,
        "terminal_in": terminal_in,
        "terminal_out": terminal_out,
    }
