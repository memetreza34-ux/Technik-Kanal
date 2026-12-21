"""Wisonaut Parametrische CAD-Mechanik-Bibliothek für Blender 5.2 (0 Credits, 100 % Pure Code).

Ersetzt primitive „Klotz-Würfel“ (`add_box`) durch echte maschinenbauliche Details:
- **Sechskantschrauben mit Fase & Unterlegscheibe** (`add_hex_bolt`)
- **Gabelgelenk-Bolzen mit gebogenem Splint** (`add_clevis_pin_joint`)
- **Echt-trapezförmige, gezahnte Bremskeile** via `bmesh` (`add_serrated_wedge`)
- **Konische Tellerfeder-Pakete (Belleville-Scheiben) auf Führungsstange** (`add_belleville_spring_pack`)
- **Gefaste T-Führungsschiene mit verschraubten Halteklammern** (`add_machined_t_rail`)
- **Verripptes Gussstahl-Fanggehäuse mit Flansch, Schraubenlöchern & 14°-Rampe** (`add_safety_housing`)
- **Nadel-Funkenstreifen** statt runder Kugeln (`add_spark_streak`)
"""

from __future__ import annotations

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector


def _link_mesh(name: str, bm: bmesh.types.BMesh, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, smooth: bool = True) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(loc)
    obj.rotation_euler = tuple(rot)
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _bevel_box_mesh(name: str, size: Sequence[float], bevel: float = 0.002, segs: int = 2, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None) -> bpy.types.Object:
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        b = min(bevel, min(sx, sy, sz) * 0.35)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=segs, affect="EDGES", clamp_overlap=True)
    return _link_mesh(name, bm, loc=loc, rot=rot, mat=mat, parent=parent, smooth=False)


# ---------------------------------------------------------------------------
# 1. Sechskantschraube mit gefastem Kopf, Unterlegscheibe & Schaft
# ---------------------------------------------------------------------------

def add_hex_bolt(
    name: str,
    loc: Sequence[float],
    head_r: float = 0.0095,
    head_h: float = 0.0060,
    shank_r: float = 0.0052,
    shank_len: float = 0.018,
    mat=None,
    washer_mat=None,
    rot: Sequence[float] = (0.0, 0.0, 0.0),
    parent=None,
) -> bpy.types.Object:
    """Realistische M-Sechskantschraube (+Z zeigt aus der Oberfläche heraus) mit Fase & Scheibe."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    root.rotation_euler = tuple(rot)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Unterlegscheibe (z = 0..0.002)
    wh = head_h * 0.28
    bm_w = bmesh.new()
    bmesh.ops.create_cone(bm_w, cap_ends=True, cap_tris=False, segments=24, radius1=head_r * 1.28, radius2=head_r * 1.24, depth=wh)
    bmesh.ops.translate(bm_w, vec=(0.0, 0.0, wh * 0.5), verts=bm_w.verts)
    _link_mesh(f"{name}_Washer", bm_w, mat=washer_mat or mat, parent=root, smooth=False)

    # Gefaster Sechskantkopf (z = wh..wh+head_h)
    bm_h = bmesh.new()
    bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=6, radius1=head_r, radius2=head_r, depth=head_h)
    bmesh.ops.bevel(bm_h, geom=list(bm_h.edges), offset=head_r * 0.14, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.translate(bm_h, vec=(0.0, 0.0, wh + head_h * 0.5), verts=bm_h.verts)
    _link_mesh(f"{name}_Head", bm_h, mat=mat, parent=root, smooth=False)

    # Kleine Senk-Mulde auf der Kopfoberfläche (sieht im Makro sofort wie gedrehter Stahl aus!)
    bm_cap = bmesh.new()
    bmesh.ops.create_cone(bm_cap, cap_ends=True, cap_tris=False, segments=18, radius1=head_r * 0.55, radius2=head_r * 0.48, depth=head_h * 0.10)
    bmesh.ops.translate(bm_cap, vec=(0.0, 0.0, wh + head_h + head_h * 0.03), verts=bm_cap.verts)
    _link_mesh(f"{name}_CapMark", bm_cap, mat=mat, parent=root, smooth=True)

    # Schaft nach hinten (-Z)
    if shank_len > 0.0:
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=16, radius1=shank_r, radius2=shank_r, depth=shank_len)
        bmesh.ops.translate(bm_s, vec=(0.0, 0.0, -shank_len * 0.5), verts=bm_s.verts)
        _link_mesh(f"{name}_Shank", bm_s, mat=mat, parent=root, smooth=True)

    return root


# ---------------------------------------------------------------------------
# 2. Gabelgelenk-Bolzen mit Sicherungssplint (Clevis Pin + Cotter Pin)
# ---------------------------------------------------------------------------

def add_clevis_pin_joint(
    name: str,
    loc: Sequence[float],
    radius: float = 0.0075,
    length: float = 0.034,
    mat=None,
    cotter_mat=None,
    rot: Sequence[float] = (math.pi / 2.0, 0.0, 0.0),
    parent=None,
) -> bpy.types.Object:
    """Präzisions-Gelenkbolzen mit gedrehtem Kopf, Fase, Scheibe & gebogenem Sicherungssplint."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    root.rotation_euler = tuple(rot)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Bolzenkörper
    bm_p = bmesh.new()
    bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=24, radius1=radius, radius2=radius, depth=length)
    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=radius * 0.14, segments=2, affect="EDGES", clamp_overlap=True)
    _link_mesh(f"{name}_Pin", bm_p, mat=mat, parent=root, smooth=True)

    # Gedrehter Flanschkopf an +Z
    bm_hd = bmesh.new()
    bmesh.ops.create_cone(bm_hd, cap_ends=True, cap_tris=False, segments=24, radius1=radius * 1.48, radius2=radius * 1.38, depth=radius * 0.65)
    bmesh.ops.translate(bm_hd, vec=(0.0, 0.0, length * 0.5 + radius * 0.28), verts=bm_hd.verts)
    _link_mesh(f"{name}_Head", bm_hd, mat=mat, parent=root, smooth=True)

    # Gebogener Sicherungssplint an -Z (unverwechselbares Maschinenbau-Detail!)
    z_cot = -length * 0.42
    r_wire = radius * 0.22
    bm_eye = bmesh.new()
    bmesh.ops.create_cone(bm_eye, cap_ends=True, cap_tris=False, segments=14, radius1=r_wire * 2.0, radius2=r_wire * 2.0, depth=r_wire * 1.5)
    bmesh.ops.rotate(bm_eye, matrix=Matrix.Rotation(math.pi / 2.0, 3, "X"), verts=bm_eye.verts)
    bmesh.ops.translate(bm_eye, vec=(radius * 1.35, 0.0, z_cot), verts=bm_eye.verts)
    _link_mesh(f"{name}_CotterEye", bm_eye, mat=cotter_mat or mat, parent=root, smooth=True)

    for leg_idx, ang in enumerate((-0.38, 0.44)):
        bm_leg = bmesh.new()
        bmesh.ops.create_cone(bm_leg, cap_ends=True, cap_tris=False, segments=10, radius1=r_wire * 0.85, radius2=r_wire * 0.75, depth=radius * 2.8)
        bmesh.ops.rotate(bm_leg, matrix=Matrix.Rotation(math.pi / 2.0 + ang, 3, "Y"), verts=bm_leg.verts)
        bmesh.ops.translate(bm_leg, vec=(-radius * 0.25, 0.0, z_cot + (0.002 if leg_idx == 0 else -0.002)), verts=bm_leg.verts)
        _link_mesh(f"{name}_CotterLeg_{leg_idx}", bm_leg, mat=cotter_mat or mat, parent=root, smooth=True)

    return root


# ---------------------------------------------------------------------------
# 3. Echter bmesh-Trapez-Bremskeil mit eingefräster Verzahnung & Mitnehmerbolzen
# ---------------------------------------------------------------------------

def add_serrated_wedge(
    name: str,
    loc: Sequence[float],
    width_top: float = 0.022,
    width_bot: float = 0.044,
    depth: float = 0.056,
    height: float = 0.112,
    teeth: int = 10,
    side: int = -1,
    mat=None,
    teeth_mat=None,
    pin_mat=None,
    parent=None,
) -> bpy.types.Object:
    """Echter gefräster Trapez-Fangkeil: vertikale gezahnte Reibfläche innen, exakte Schräge außen!

    `side = -1` (linker Keil, Reibfläche bei +X), `side = +1` (rechter Keil, Reibfläche bei -X).
    """
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Trapez-Querschnitt in XZ (extrudiert entlang Y um `depth`)
    # Innenkante (zur Schiene) exakt vertikal bei x = -side * 0.0
    # Außenkante schräg: oben schmaler (`width_top`), unten breiter (`width_bot`) -> perfekter 12°-14° Selbstverstärkungs-Keil!
    hz = height * 0.5
    hy = depth * 0.5
    x_in = 0.0
    x_out_top = side * width_top
    x_out_bot = side * width_bot

    profile = [
        (x_in, -hz),
        (x_out_bot, -hz),
        (x_out_top, +hz),
        (x_in, +hz),
    ]
    if side < 0:
        profile.reverse()

    bm = bmesh.new()
    v_front = [bm.verts.new((px, -hy, pz)) for px, pz in profile]
    v_back = [bm.verts.new((px, +hy, pz)) for px, pz in profile]
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_front[j], v_back[j], v_back[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0028, segments=2, affect="EDGES", clamp_overlap=True)
    _link_mesh(f"{name}_Body", bm, mat=mat, parent=root, smooth=False)

    # Eingefräste dreieckige / sägezahnförmige gehärtete Stahl-Greifzähne an der Schienen-Kontaktfläche!
    tooth_pitch = (height * 0.82) / max(1, teeth)
    z0 = -height * 0.41 + tooth_pitch * 0.5
    for k in range(teeth):
        tz = z0 + k * tooth_pitch
        bm_t = bmesh.new()
        th = tooth_pitch * 0.42
        td = 0.0042
        t_prof = [
            (0.0, -th),
            (-side * td, 0.0),
            (0.0, +th),
        ]
        if side > 0:
            t_prof.reverse()
        ty = depth * 0.44
        vf = [bm_t.verts.new((px, -ty, pz)) for px, pz in t_prof]
        vb = [bm_t.verts.new((px, +ty, pz)) for px, pz in t_prof]
        bm_t.faces.new(vf)
        bm_t.faces.new(list(reversed(vb)))
        for i in range(3):
            j = (i + 1) % 3
            bm_t.faces.new([vf[i], vf[j], vb[j], vb[i]])
        bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
        _link_mesh(f"{name}_Tooth_{k:02d}", bm_t, loc=(0.0, 0.0, tz), mat=teeth_mat or mat, parent=root, smooth=False)

    # Eingelassene seitliche Führungs-Ausfräsung + Mitnehmer-Gelenkbolzen für das Auslösegestänge
    pin_x = side * (width_top * 0.55)
    add_clevis_pin_joint(
        f"{name}_LiftPin",
        loc=(pin_x, -hy - 0.004, hz * 0.52),
        radius=0.0058,
        length=0.022,
        mat=pin_mat or teeth_mat or mat,
        cotter_mat=pin_mat or mat,
        rot=(math.pi / 2.0, 0.0, 0.0),
        parent=root,
    )
    return root


# ---------------------------------------------------------------------------
# 4. Konisches Belleville-Tellerfeder-Paket auf zentraler Stahl-Führungsstange
# ---------------------------------------------------------------------------

def add_belleville_spring_pack(
    name: str,
    loc: Sequence[float],
    outer_r: float = 0.027,
    inner_r: float = 0.011,
    cone_h: float = 0.0062,
    thickness: float = 0.0028,
    count: int = 8,
    mat=None,
    rod_mat=None,
    parent=None,
) -> dict:
    """Echte konische Tellerfedern (abwechselnd `)(` geschichtet!) auf zentraler Führungsstange (+X Achse).

    Gibt `{"root", "discs", "base_xs", "rod"}` zurück – per `compress_belleville_pack(pack, u)`
    realistisch zusammendrückbar!
    """
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    discs = []
    base_xs = []
    step_x = cone_h * 1.15
    total_len = step_x * count

    for i in range(count):
        flip = 1.0 if i % 2 == 0 else -1.0
        cx = i * step_x
        base_xs.append(cx)

        # Konisches Tellerfeder-Profil (Rotationskörper um X-Achse)
        bm = bmesh.new()
        segs = 32
        x_in_a = -flip * cone_h * 0.45
        x_out_a = +flip * cone_h * 0.45
        x_in_b = x_in_a + thickness
        x_out_b = x_out_a + thickness
        ring_pts = [
            (x_in_a, inner_r),
            (x_out_a, outer_r),
            (x_out_b, outer_r),
            (x_in_b, inner_r),
        ]
        rings = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ca, sa = math.cos(ang), math.sin(ang)
            rings.append([bm.verts.new((px, pr * ca, pr * sa)) for px, pr in ring_pts])
        for s in range(segs):
            sn = (s + 1) % segs
            for k in range(4):
                kn = (k + 1) % 4
                bm.faces.new([rings[s][k], rings[s][kn], rings[sn][kn], rings[sn][k]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = _link_mesh(f"{name}_Disc_{i:02d}", bm, loc=(cx, 0.0, 0.0), mat=mat, parent=root, smooth=True)
        discs.append(obj)

    # Zentrale geschliffene Stahl-Führungsstange + Druckscheibe + End-Sechskantmutter
    rod_len = total_len + 0.055
    bm_rod = bmesh.new()
    bmesh.ops.create_cone(bm_rod, cap_ends=True, cap_tris=False, segments=24, radius1=inner_r * 0.88, radius2=inner_r * 0.88, depth=rod_len)
    bmesh.ops.rotate(bm_rod, matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"), verts=bm_rod.verts)
    bmesh.ops.translate(bm_rod, vec=(total_len * 0.5, 0.0, 0.0), verts=bm_rod.verts)
    rod = _link_mesh(f"{name}_GuideRod", bm_rod, mat=rod_mat or mat, parent=root, smooth=True)

    # Äußere Sechskant-Vorspannmutter rechts
    add_hex_bolt(
        f"{name}_PreloadNut",
        loc=(total_len + 0.014, 0.0, 0.0),
        head_r=inner_r * 1.55,
        head_h=0.011,
        shank_len=0.0,
        mat=rod_mat or mat,
        washer_mat=rod_mat or mat,
        rot=(0.0, math.pi / 2.0, 0.0),
        parent=root,
    )
    return {"root": root, "discs": discs, "base_xs": base_xs, "rod": rod, "total_len": total_len}


# ---------------------------------------------------------------------------
# 5. Gefaste T-Führungsschiene mit verschraubten Halteklammern
# ---------------------------------------------------------------------------

def add_machined_t_rail(
    name: str,
    loc: Sequence[float],
    height: float = 1.60,
    web_w: float = 0.026,
    web_d: float = 0.070,
    flange_w: float = 0.124,
    flange_d: float = 0.020,
    rail_mat=None,
    bracket_mat=None,
    bolt_mat=None,
    bracket_step: float = 0.145,
    parent=None,
) -> bpy.types.Object:
    """Präzise gefaste Aufzug-T-Stahlschiene (mit gefasten Übergängen & verschraubten Schienenklammern)."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Führungssteg (Lauffläche der Bremskeile) + Übergangs-Schulter + breiter Rückenflansch
    _bevel_box_mesh(f"{name}_Web", (web_w, web_d, height), bevel=0.0028, segs=3, loc=(0.0, 0.0, 0.0), mat=rail_mat, parent=root)
    _bevel_box_mesh(f"{name}_Fillet", (web_w * 1.55, flange_d * 0.85, height), bevel=0.0030, segs=2, loc=(0.0, web_d * 0.5 + 0.002, 0.0), mat=rail_mat, parent=root)
    _bevel_box_mesh(f"{name}_Flange", (flange_w, flange_d, height), bevel=0.0024, segs=2, loc=(0.0, web_d * 0.5 + flange_d * 0.5 + 0.004, 0.0), mat=rail_mat, parent=root)

    # Verschraubte Stahl-Halteklammern alle `bracket_step` m (gibt rasantes Geschwindigkeitsgefühl!)
    n_half = int((height * 0.48) / bracket_step)
    fl_y = web_d * 0.5 + flange_d + 0.012
    for idx in range(-n_half, n_half + 1):
        zb = idx * bracket_step
        _bevel_box_mesh(
            f"{name}_Bracket_{idx:+d}",
            (flange_w + 0.068, 0.020, 0.032),
            bevel=0.0022,
            segs=2,
            loc=(0.0, fl_y, zb),
            mat=bracket_mat or rail_mat,
            parent=root,
        )
        # Links & rechts je eine verschraubte Klemmpratze mit echter Sechskantschraube!
        for side_s, sx in (("L", -(flange_w * 0.5 + 0.015)), ("R", +(flange_w * 0.5 + 0.015))):
            _bevel_box_mesh(
                f"{name}_Clip_{idx:+d}_{side_s}",
                (0.026, 0.026, 0.026),
                bevel=0.0020,
                segs=2,
                loc=(sx, fl_y - 0.016, zb),
                mat=bracket_mat or rail_mat,
                parent=root,
            )
            add_hex_bolt(
                f"{name}_ClipBolt_{idx:+d}_{side_s}",
                loc=(sx, fl_y - 0.029, zb),
                head_r=0.0068,
                head_h=0.0048,
                shank_len=0.010,
                mat=bolt_mat or rail_mat,
                rot=(math.pi / 2.0, 0.0, 0.0),
                parent=root,
            )
    return root


# ---------------------------------------------------------------------------
# 6. Verripptes Gussstahl-Fanggehäuse (Cutaway) mit Flanschen & 8 Schrauben
# ---------------------------------------------------------------------------

def add_safety_housing(
    name: str,
    loc: Sequence[float],
    cast_mat,
    steel_mat,
    bolt_mat,
    parent=None,
) -> bpy.types.Object:
    """Massives, im Querschnitt geöffnetes Gussstahl-Keilfanggehäuse mit Versteifungsrippen & Verschraubung."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    bpy.context.collection.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Hintere massive Grundplatte (mit abgefasten Ecken)
    _bevel_box_mesh(f"{name}_BackPlate", (0.295, 0.022, 0.215), bevel=0.0045, segs=3, loc=(0.018, 0.032, 0.0), mat=cast_mat, parent=root)

    # Oberer & unterer massiver Guss-Rahmenflansch (mit Durchgangs-Ausschnitt für die T-Schiene!)
    for z_tag, z_pos in (("Top", +0.098), ("Bot", -0.098)):
        _bevel_box_mesh(f"{name}_Flange_{z_tag}_L", (0.112, 0.072, 0.022), bevel=0.0032, segs=2, loc=(-0.088, 0.002, z_pos), mat=cast_mat, parent=root)
        _bevel_box_mesh(f"{name}_Flange_{z_tag}_R", (0.148, 0.072, 0.022), bevel=0.0032, segs=2, loc=(+0.106, 0.002, z_pos), mat=cast_mat, parent=root)

    # Linke & rechte massive 11°-Keilrampen-Blöcke (exakt bündig zu den hochgezogenen Trapezkeilen!)
    _bevel_box_mesh(
        f"{name}_RampBlockL",
        (0.044, 0.068, 0.178),
        bevel=0.0036,
        segs=3,
        loc=(-0.083, 0.002, 0.0),
        rot=(0.0, math.radians(-11.5), 0.0),
        mat=cast_mat,
        parent=root,
    )
    # Gehärtete blanke Stahleinlage auf der linken Rampengleitfläche
    _bevel_box_mesh(
        f"{name}_SlideL",
        (0.006, 0.060, 0.158),
        bevel=0.0012,
        segs=2,
        loc=(-0.060, 0.002, 0.0),
        rot=(0.0, math.radians(-11.5), 0.0),
        mat=steel_mat,
        parent=root,
    )

    _bevel_box_mesh(
        f"{name}_RampBlockR",
        (0.044, 0.068, 0.178),
        bevel=0.0036,
        segs=3,
        loc=(+0.083, 0.002, 0.0),
        rot=(0.0, math.radians(+11.5), 0.0),
        mat=cast_mat,
        parent=root,
    )
    _bevel_box_mesh(
        f"{name}_SlideR",
        (0.006, 0.060, 0.158),
        bevel=0.0012,
        segs=2,
        loc=(+0.060, 0.002, 0.0),
        rot=(0.0, math.radians(+11.5), 0.0),
        mat=steel_mat,
        parent=root,
    )

    # Äußerer Federkäfig-Stützbock rechts (hält das Belleville-Tellerfederpaket!)
    _bevel_box_mesh(f"{name}_SpringCageBack", (0.115, 0.020, 0.155), bevel=0.0030, segs=2, loc=(0.185, 0.028, -0.005), mat=cast_mat, parent=root)
    _bevel_box_mesh(f"{name}_SpringEndWall", (0.024, 0.068, 0.168), bevel=0.0035, segs=3, loc=(0.228, 0.002, -0.005), mat=cast_mat, parent=root)
    # 3 horizontale Guss-Versteifungsrippen links & rechts (sofortiger Maschinenbau-Look!)
    for r_idx, rz in enumerate((-0.056, 0.0, +0.056)):
        _bevel_box_mesh(f"{name}_RibL_{r_idx}", (0.032, 0.052, 0.012), bevel=0.0018, segs=2, loc=(-0.126, 0.008, rz), mat=cast_mat, parent=root)
        _bevel_box_mesh(f"{name}_RibR_{r_idx}", (0.028, 0.050, 0.012), bevel=0.0018, segs=2, loc=(+0.248, 0.008, rz), mat=cast_mat, parent=root)

    # 8 echte Sechskantschrauben mit Unterlegscheiben auf der offenen Front-Flanschfläche!
    bolt_coords = [
        (-0.126, -0.034, +0.098),
        (-0.056, -0.034, +0.098),
        (+0.062, -0.034, +0.098),
        (+0.162, -0.034, +0.098),
        (-0.126, -0.034, -0.098),
        (-0.056, -0.034, -0.098),
        (+0.062, -0.034, -0.098),
        (+0.162, -0.034, -0.098),
    ]
    for b_idx, (bx, by, bz) in enumerate(bolt_coords):
        add_hex_bolt(
            f"{name}_FlangeBolt_{b_idx:02d}",
            loc=(bx, by, bz),
            head_r=0.0082,
            head_h=0.0055,
            shank_len=0.012,
            mat=bolt_mat,
            washer_mat=steel_mat,
            rot=(math.pi / 2.0, 0.0, 0.0),
            parent=root,
        )

    # Linke & rechte geschliffene Ausfräs-Bohrungen / Montage-Ohren am Kabinenrahmen
    for side_tag, mx in (("L", -0.155), ("R", +0.258)):
        _bevel_box_mesh(f"{name}_MountEar_{side_tag}", (0.032, 0.032, 0.185), bevel=0.0035, segs=2, loc=(mx, 0.020, 0.0), mat=cast_mat, parent=root)
        for z_m in (-0.065, +0.065):
            add_hex_bolt(
                f"{name}_MountBolt_{side_tag}_{int(z_m*1000)}",
                loc=(mx, 0.004, z_m),
                head_r=0.0095,
                head_h=0.0065,
                shank_len=0.015,
                mat=bolt_mat,
                washer_mat=steel_mat,
                rot=(math.pi / 2.0, 0.0, 0.0),
                parent=root,
            )

    return root


# ---------------------------------------------------------------------------
# 7. Realistische Nadel-Funkenstreifen (kein Kugel-Spielzeug!)
# ---------------------------------------------------------------------------

def add_spark_streak(
    name: str,
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    length: float = 0.038,
    radius: float = 0.0012,
    mat=None,
    rot: Sequence[float] = (0.0, 0.0, 0.0),
    parent=None,
) -> bpy.types.Object:
    """Feiner zugespitzter Funkenstreifen entlang +Z (wird durch echtes Motion Blur zur glühenden Bahn!)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=radius * 0.25, radius2=radius * 1.15, depth=length)
    return _link_mesh(name, bm, loc=loc, rot=rot, mat=mat, parent=parent, smooth=True)
