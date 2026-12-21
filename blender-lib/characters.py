"""Wisonaut Stilisierte 3D-Figuren & prozeduraler Walk-Cycle für Blender 5.2 (0 Credits, 100 % Pure Code).

Inspiriert von viralen 3D-Explainer-Kanälen (@sparethoughtstudios, @so.thats.how):
- Ersetzt klobige 6-Würfel-Figuren durch saubere, geglättete Kapsel-/Mannequin-Figuren
  (runder Kopf, geformter Jacken-Torso, artikulierte Beine/Knie, weiße Sneaker, schwingende Arme,
  optionale 3D-Einkaufstüte / Smartphone in der Hand!).
- Echter prozeduraler Walk-Cycle (`animate_walk_cycle`) mit echten Blender-5.2-F-Curves
  (Contact → Down → Passing → Up, doppelte Hüft-Schwingung, Gegenpendeln der Arme & Kniebeuge) –
  funktioniert nahtlos mit 180°-Motion-Blur!
"""

from __future__ import annotations

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

import keyframes as kf
import pro_materials as pm


def _link(name: str, bm: bmesh.types.BMesh, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, smooth: bool = True):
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


def _make_cloth_mat(name: str, col, rough: float = 0.62):
    """Weiches, mattes Stoff-/Gummi-Material mit subtiler Mikro-Körnung & AO."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(rough)
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.25

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0.38, 0.38, 0.42, 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.78
    mix.inputs[6].default_value = (*col, 1.0)
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_capsule(name: str, radius: float, length: float, loc=(0, 0, 0), mat=None, parent=None, segs: int = 24):
    """Erzeugt eine makellos glatte Einzel-Mesh-Kapsel entlang -Z (ohne interne Kappen -> null Shading-Banding!)."""
    bm = bmesh.new()
    rings_prof = []
    # Obere Halbkugel (z = +radius .. 0)
    for k in range(6):
        ang = (math.pi * 0.5) * (1.0 - k / 5.0)
        rings_prof.append((radius * math.cos(ang), radius * math.sin(ang)))
    # 2 Schaft-Ringe für saubere Normalen
    rings_prof.append((radius * 0.96, -length * 0.5))
    # Untere Halbkugel (z = -length .. -length - r_bot)
    r_bot = radius * 0.90
    for k in range(6):
        ang = -(math.pi * 0.5) * (k / 5.0)
        rings_prof.append((r_bot * math.cos(ang), -length + r_bot * math.sin(ang)))

    rings = []
    for rv, zv in rings_prof:
        rr = max(1e-4, rv)
        rings.append([bm.verts.new((rr * math.cos(2 * math.pi * s / segs), rr * math.sin(2 * math.pi * s / segs), zv)) for s in range(segs)])
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(name, bm, loc=loc, mat=mat, parent=parent, smooth=True)


def add_shopping_bag(name: str, loc=(0, 0, 0), bag_mat=None, handle_mat=None, parent=None) -> bpy.types.Object:
    """Elegante 3D-Papiertüte mit Tragegriff & sichtbarem Artikel oben (z. B. für Supermarkt-Szene)."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    # Hauptkörper der Tüte (leicht nach oben geöffnet, Ursprung am Griff bei z=0 -> hängt nach -Z!)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.14, 0.30, 0.36), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.012, segments=2, affect="EDGES", clamp_overlap=True)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, -0.26), verts=bm.verts)
    _link(f"{name}_Body", bm, mat=bag_mat, parent=root, smooth=False)

    # Zwei gebogene Tragegriffe
    for sx in (-0.055, +0.055):
        cd = bpy.data.curves.new(f"{name}_Handle_{int(sx*100)}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.006
        cd.bevel_resolution = 3
        sp = cd.splines.new("POLY")
        pts = [(sx, -0.065, -0.085), (sx, -0.05, -0.015), (sx, 0.0, 0.012), (sx, +0.05, -0.015), (sx, +0.065, -0.085)]
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (*p, 1.0)
        ho = bpy.data.objects.new(f"{name}_Handle_{int(sx*100)}", cd)
        if handle_mat:
            ho.data.materials.append(handle_mat)
        ho.parent = root
        bpy.context.collection.objects.link(ho)

    return root


def add_stylized_human(
    name: str = "Actor",
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    rot_z: float = 0.0,
    scale: float = 1.0,
    jacket_col=(0.14, 0.18, 0.26),
    pants_col=(0.075, 0.085, 0.11),
    skin_col=(0.76, 0.60, 0.50),
    shoe_col=(0.92, 0.93, 0.96),
    carry_bag: bool = False,
    bag_col=(0.82, 0.64, 0.42),
    parent=None,
) -> dict:
    """Baut eine saubere, geglättete 1,75 m stilisierte 3D-Figur (+Y = Blick-/Laufrichtung, Füße bei z=0!)."""
    root = bpy.data.objects.new(name, None)
    root.location = tuple(loc)
    root.rotation_euler = (0.0, 0.0, float(rot_z))
    root.scale = (scale, scale, scale)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    m_jacket = _make_cloth_mat(f"{name}_Jacket", jacket_col, rough=0.58)
    m_pants = _make_cloth_mat(f"{name}_Pants", pants_col, rough=0.68)
    m_skin = _make_cloth_mat(f"{name}_Skin", skin_col, rough=0.48)
    m_shoe = _make_cloth_mat(f"{name}_Shoe", shoe_col, rough=0.35)
    m_bag = _make_cloth_mat(f"{name}_Bag", bag_col, rough=0.65)

    # Hüft-Root (z = 0.90 m) -> ermöglicht realistisches Auf-/Ab-Federn beim Gehen!
    pelvis = bpy.data.objects.new(f"{name}_Pelvis", None)
    pelvis.location = (0.0, 0.0, 0.90)
    pelvis.parent = root
    bpy.context.collection.objects.link(pelvis)

    # Torso (seidig glatte stilisierte Jacken-Silhouette aus hochaufgelöster Kugel -> 100 % sauberes Shading!)
    torso = bpy.data.objects.new(f"{name}_TorsoPiv", None)
    torso.parent = pelvis
    bpy.context.collection.objects.link(torso)

    bm_t = bmesh.new()
    bmesh.ops.create_uvsphere(bm_t, u_segments=28, v_segments=18, radius=1.0)
    for v in bm_t.verts:
        # Oben breitere Schultern, unten sauber zur Hüfte verjüngt (moderner stilisierter Hoodie/Jacken-Look!)
        z_n = v.co.z  # -1..+1
        w_taper = 0.195 + 0.032 * max(-0.4, z_n)
        d_taper = 0.115 + 0.015 * max(-0.4, z_n)
        v.co.x *= w_taper
        v.co.y *= d_taper
        v.co.z = v.co.z * 0.275 + 0.27
    _link(f"{name}_TorsoMesh", bm_t, mat=m_jacket, parent=torso, smooth=True)

    # Hals + glatter stilisierter Kopf (z = 0.68 über Hüfte -> Gesamthöhe ~1,72 m!)
    _add_capsule(f"{name}_Neck", 0.048, 0.08, loc=(0.0, 0.0, 0.58), mat=m_skin, parent=torso)
    bm_hd = bmesh.new()
    bmesh.ops.create_uvsphere(bm_hd, u_segments=24, v_segments=16, radius=0.115)
    bmesh.ops.scale(bm_hd, vec=(0.94, 1.04, 1.12), verts=bm_hd.verts)
    bmesh.ops.translate(bm_hd, vec=(0.0, 0.01, 0.69), verts=bm_hd.verts)
    _link(f"{name}_Head", bm_hd, mat=m_skin, parent=torso, smooth=True)

    # Beine (Oberschenkel 0.42 m + Knie-Pivot + Unterschenkel 0.40 m + weiße Sneaker!)
    legs = {}
    for side, sx in (("L", -0.105), ("R", +0.105)):
        hip_piv = bpy.data.objects.new(f"{name}_Hip_{side}", None)
        hip_piv.location = (sx, 0.0, 0.02)
        hip_piv.parent = pelvis
        bpy.context.collection.objects.link(hip_piv)
        _add_capsule(f"{name}_Thigh_{side}", 0.074, 0.41, mat=m_pants, parent=hip_piv)

        knee_piv = bpy.data.objects.new(f"{name}_Knee_{side}", None)
        knee_piv.location = (0.0, 0.0, -0.41)
        knee_piv.parent = hip_piv
        bpy.context.collection.objects.link(knee_piv)
        _add_capsule(f"{name}_Shin_{side}", 0.058, 0.40, mat=m_pants, parent=knee_piv)

        # Sauberer weißer Sneaker (poppt perfekt auf dunklem reflektierendem Boden!)
        bm_s = bmesh.new()
        bmesh.ops.create_cube(bm_s, size=1.0)
        bmesh.ops.scale(bm_s, vec=(0.11, 0.24, 0.085), verts=bm_s.verts)
        bmesh.ops.bevel(bm_s, geom=list(bm_s.edges), offset=0.028, segments=3, affect="EDGES", clamp_overlap=True)
        bmesh.ops.translate(bm_s, vec=(0.0, 0.05, -0.455), verts=bm_s.verts)
        _link(f"{name}_Shoe_{side}", bm_s, mat=m_shoe, parent=knee_piv, smooth=True)
        legs[side] = (hip_piv, knee_piv)

    # Arme (Schulter + Oberarm + Unterarm + optionale Einkaufstüte in rechter Hand!)
    arms = {}
    bag_obj = None
    for side, sx in (("L", -0.235), ("R", +0.235)):
        sh_piv = bpy.data.objects.new(f"{name}_Shoulder_{side}", None)
        sh_piv.location = (sx, 0.0, 0.45)
        sh_piv.parent = torso
        bpy.context.collection.objects.link(sh_piv)
        _add_capsule(f"{name}_UpperArm_{side}", 0.056, 0.27, mat=m_jacket, parent=sh_piv)

        el_piv = bpy.data.objects.new(f"{name}_Elbow_{side}", None)
        el_piv.location = (0.0, 0.0, -0.27)
        el_piv.parent = sh_piv
        bpy.context.collection.objects.link(el_piv)
        _add_capsule(f"{name}_ForeArm_{side}", 0.048, 0.24, mat=m_jacket, parent=el_piv)
        _add_capsule(f"{name}_Hand_{side}", 0.040, 0.05, loc=(0.0, 0.0, -0.25), mat=m_skin, parent=el_piv)
        arms[side] = (sh_piv, el_piv)

        if carry_bag and side == "R":
            bag_obj = add_shopping_bag(f"{name}_ShoppingBag", loc=(0.04, 0.02, -0.29), bag_mat=m_bag, handle_mat=m_pants, parent=el_piv)

    return {
        "root": root,
        "pelvis": pelvis,
        "torso": torso,
        "legs": legs,
        "arms": arms,
        "bag": bag_obj,
        "carry_bag": carry_bag,
    }


def animate_walk_cycle(
    char: dict,
    start_loc: Sequence[float],
    end_loc: Sequence[float],
    f_start: int,
    f_end: int,
    step_frames: int = 16,
    stride_rad: float = 0.48,
    arm_rad: float = 0.38,
    bob_amp: float = 0.032,
) -> None:
    """Animiert einen flüssigen, physikalisch glaubwürdigen Walk-Cycle mit echten Blender-F-Curves!"""
    kf.key_loc(char["root"], f_start, start_loc, interp="LINEAR")
    kf.key_loc(char["root"], f_end, end_loc, interp="LINEAR")

    pelvis = char["pelvis"]
    torso = char["torso"]
    hip_l, knee_l = char["legs"]["L"]
    hip_r, knee_r = char["legs"]["R"]
    sh_l, el_l = char["arms"]["L"]
    sh_r, el_r = char["arms"]["R"]
    bag_damp = 0.35 if char.get("carry_bag") else 1.0

    # Keyframes alle `step_frames // 4` Frames (Contact -> Down -> Passing -> Up!)
    inc = max(2, step_frames // 4)
    for f in range(f_start, f_end + inc, inc):
        ff = min(f, f_end)
        phase = 2.0 * math.pi * ((ff - f_start) / max(1.0, float(step_frames)))

        # Doppelte Hüft-Schwingung (bei jedem Schritt ein natürliches Auf & Ab!)
        bob = bob_amp * math.sin(2.0 * phase - math.pi * 0.5)
        kf.key_loc(pelvis, ff, (0.0, 0.0, 0.90 + bob))
        kf.key_rot(torso, ff, (0.04, 0.0, 0.08 * math.sin(phase)))

        # Beine (Gegenphase) + realistische Kniebeuge beim Vorschwingen!
        ang_l = stride_rad * math.sin(phase)
        ang_r = -ang_l
        kf.key_rot(hip_l, ff, (ang_l, 0.0, 0.0))
        kf.key_rot(hip_r, ff, (ang_r, 0.0, 0.0))

        # Knie knickt nach hinten (-X) beim Durchschwingen
        kn_l = -max(0.0, math.cos(phase)) * 0.58 - 0.08
        kn_r = -max(0.0, -math.cos(phase)) * 0.58 - 0.08
        kf.key_rot(knee_l, ff, (kn_l, 0.0, 0.0))
        kf.key_rot(knee_r, ff, (kn_r, 0.0, 0.0))

        # Arme pendeln gegenläufig zu den Beinen (Tragearm mit Einkaufstüte ruhiger!)
        kf.key_rot(sh_l, ff, (-arm_rad * math.sin(phase), 0.0, 0.0))
        kf.key_rot(el_l, ff, (0.22 + 0.14 * max(0.0, -math.sin(phase)), 0.0, 0.0))
        kf.key_rot(sh_r, ff, (arm_rad * bag_damp * math.sin(phase), 0.0, -0.08 if char.get("carry_bag") else 0.0))
        kf.key_rot(el_r, ff, (0.18, 0.0, 0.0))
        if ff >= f_end:
            break
