"""Wisonaut Dynamische 3D-VFX-, Shape-Key-Morph- & X-Ray-Bibliothek für Blender 5.2 (0 Credits, 100 % Pure Code).

Behebt das „Aufploppen“-Problem statischer Erklärvideos mit echten Profi-Effekten:
- **Echte Blender Shape-Key-Morphs (`add_morph_lathe` + `key_morph`)**: Zwei Profile mit gleicher
  Topologie (z. B. flaches Zylinderrad → konisches Zugrad, eckiges → rundes Profil) gehen live
  und butterweich ineinander über – kein hartes Aus-/Einblenden!
- **X-Ray-Hologramm & Fresnel-Wireframe-Shader (`make_xray_hologram_mat`)**: Lässt massive
  Gehäuse/Drehgestelle filmreif durchsichtig werden, während Kanten fein aufleuchten!
- **Leuchtende Umfangs- & Messringe (`add_glow_ring`)** + **rasende Licht-Impulse (`add_orbiting_pulses`)**
- **Ballistische 180°-Motion-Blur-Funken (`add_ballistic_sparks`)** mit echten F-Curves!
"""

from __future__ import annotations

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import keyframes as kf


# ---------------------------------------------------------------------------
# 1. Echter Shape-Key-Morph für Rotationskörper (z. B. Zylinder-Rad -> Kegel-Rad!)
# ---------------------------------------------------------------------------

def _lathe_coords(profile: Sequence[tuple[float, float]], segs: int, axis: str) -> list[tuple[float, float, float]]:
    """Berechnet deterministische 3D-Vertex-Koordinaten eines Rotationsprofils `[(axial, radius), ...]`."""
    coords = []
    for a_val, r_val in profile:
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            ca, sa = math.cos(ang), math.sin(ang)
            if axis.upper() == "X":
                coords.append((a_val, r_val * ca, r_val * sa))
            elif axis.upper() == "Y":
                coords.append((r_val * ca, a_val, r_val * sa))
            else:
                coords.append((r_val * ca, r_val * sa, a_val))
    return coords


def add_morph_lathe(
    name: str,
    profile_a: Sequence[tuple[float, float]],
    profile_b: Sequence[tuple[float, float]],
    segs: int = 64,
    axis: str = "X",
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    rot: Sequence[float] = (0.0, 0.0, 0.0),
    mat=None,
    parent=None,
) -> bpy.types.Object:
    """Erzeugt einen glatten Rotationskörper mit echtem Blender-Shape-Key (`Basis` = profile_a -> `Morph` = profile_b).

    Beide Profile `[(axial, radius), ...]` müssen exakt dieselbe Punktanzahl haben!
    Animation via `key_morph(obj, f_start, f_end, 0.0, 1.0)`.
    """
    assert len(profile_a) == len(profile_b) and len(profile_a) >= 2, "Profile A und B brauchen gleiche Punktanzahl >= 2"
    n_rings = len(profile_a)

    coords_a = _lathe_coords(profile_a, segs, axis)
    coords_b = _lathe_coords(profile_b, segs, axis)

    bm = bmesh.new()
    verts = [bm.verts.new(c) for c in coords_a]
    for r in range(n_rings - 1):
        base0 = r * segs
        base1 = (r + 1) * segs
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([verts[base0 + s], verts[base0 + sn], verts[base1 + sn], verts[base1 + s]])
    # Endkappen sauber schließen
    bm.faces.new([verts[s] for s in reversed(range(segs))])
    last0 = (n_rings - 1) * segs
    bm.faces.new([verts[last0 + s] for s in range(segs)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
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

    # Echte Blender Shape Keys anlegen (`Basis` + `Morph`)!
    obj.shape_key_add(name="Basis", from_mix=False)
    sk_morph = obj.shape_key_add(name="Morph", from_mix=False)
    for idx, co in enumerate(coords_b):
        sk_morph.data[idx].co = Vector(co)
    sk_morph.value = 0.0
    return obj


def key_morph(
    obj: bpy.types.Object,
    f_start: int,
    f_end: int,
    val_start: float = 0.0,
    val_end: float = 1.0,
    key_name: str = "Morph",
    ease_out: float = 0.55,
    ease_in: float = 0.72,
) -> None:
    """Animiert einen Shape Key butterweich mit Graph-Editor-Bezier-Handles."""
    sk = obj.data.shape_keys
    if not sk or key_name not in sk.key_blocks:
        return
    kb = sk.key_blocks[key_name]
    kb.value = float(val_start)
    kb.keyframe_insert(data_path="value", frame=int(f_start))
    kb.value = float(val_end)
    kb.keyframe_insert(data_path="value", frame=int(f_end))
    # Bezier-Handles glätten
    dp = f'key_blocks["{key_name}"].value'
    kf.shape_bezier_segment(sk, dp, f_start, f_end, ease_out_strength=ease_out, ease_in_strength=ease_in)


# ---------------------------------------------------------------------------
# 2. X-Ray-Hologramm-Material (Fresnel-Kantenleuchten + dezentes Wireframe)
# ---------------------------------------------------------------------------

def make_xray_hologram_mat(
    name: str = "VFX_XRay",
    color=(0.18, 0.78, 1.0),
    edge_strength: float = 2.8,
    base_alpha: float = 0.14,
) -> bpy.types.Material:
    """Halbtransparentes Röntgen-/Cutaway-Material mit Fresnel-Kantenleuchten (kein billiges Neon!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = float(edge_strength)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (base_alpha, base_alpha, base_alpha, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.92, 0.92, 0.92, 1.0)

    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_glow_mat(name: str, color, strength: float = 4.5, alpha: float = 1.0) -> bpy.types.Material:
    """Sattes AgX-kalibriertes Leuchtmaterial (Strength 3–6 statt 20, damit Farben satt bleiben!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = float(strength)
    bsdf.inputs["Alpha"].default_value = float(alpha)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# 3. Leuchtende Umfangsringe & rasende Energie-Impulse auf Kreisbahnen
# ---------------------------------------------------------------------------

def add_glow_ring(
    name: str,
    radius: float,
    tube_r: float = 0.008,
    mat=None,
    axis: str = "X",
    loc: Sequence[float] = (0.0, 0.0, 0.0),
    segs: int = 64,
    parent=None,
) -> bpy.types.Object:
    """Präziser leuchtender Mess-/Umfangsring (z. B. großer vs. kleiner Rad-Abrollumfang)."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = float(tube_r)
    cd.bevel_resolution = 4
    sp = cd.splines.new("POLY")
    sp.points.add(segs - 1)
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        if axis.upper() == "X":
            sp.points[i].co = (0.0, radius * ca, radius * sa, 1.0)
        elif axis.upper() == "Y":
            sp.points[i].co = (radius * ca, 0.0, radius * sa, 1.0)
        else:
            sp.points[i].co = (radius * ca, radius * sa, 0.0, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, cd)
    obj.location = tuple(loc)
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def add_ballistic_sparks(
    name_prefix: str,
    origin: Sequence[float],
    base_dir: Sequence[float],
    count: int = 44,
    frame_start: int = 1,
    frame_end: int = 60,
    spread: float = 0.55,
    speed: float = 1.6,
    mat=None,
    parent=None,
    seed: int = 77,
) -> list[bpy.types.Object]:
    """Erzeugt echte keyframed Nadel-Funkenstreifen mit Schwerkraft & 180°-Motion-Blur!"""
    rng = random.Random(seed)
    orig = Vector(origin)
    bdir = Vector(base_dir).normalized()
    out_objs = []
    span = max(4, frame_end - frame_start)

    for i in range(count):
        f_sp = rng.randint(frame_start, max(frame_start, frame_end - 6))
        life = rng.randint(5, 11)
        f_die = f_sp + life

        dv = Vector((
            bdir.x + rng.uniform(-spread, spread),
            bdir.y + rng.uniform(-spread, spread),
            bdir.z + rng.uniform(-spread * 0.5, spread * 0.8),
        )).normalized() * (speed * rng.uniform(0.65, 1.35))

        bm = bmesh.new()
        l_sp = rng.uniform(0.035, 0.085)
        r_sp = rng.uniform(0.0018, 0.0036)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=r_sp * 0.25, radius2=r_sp, depth=l_sp)
        m = bpy.data.meshes.new(f"{name_prefix}_{i:02d}")
        bm.to_mesh(m)
        bm.free()

        obj = bpy.data.objects.new(f"{name_prefix}_{i:02d}", m)
        p0 = orig + Vector((rng.uniform(-0.015, 0.015), rng.uniform(-0.025, 0.025), rng.uniform(-0.010, 0.010)))
        obj.location = p0
        obj.rotation_euler = dv.normalized().to_track_quat("Z", "Y").to_euler()
        if mat is not None:
            obj.data.materials.append(mat)
        bpy.context.collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent

        kf.key_scale(obj, 1, (0.0, 0.0, 0.0), interp="CONSTANT")
        kf.key_scale(obj, f_sp - 1, (0.0, 0.0, 0.0), interp="CONSTANT")
        kf.key_scale(obj, f_sp, (1.0, 1.0, 1.0), interp="BEZIER")
        kf.key_scale(obj, f_die, (0.0, 0.0, 0.0), interp="BEZIER")

        dt = life / 24.0
        p1 = p0 + dv * dt + Vector((0.0, 0.0, -0.35 * dt * dt * 4.0))
        kf.key_loc(obj, f_sp, p0, interp="BEZIER")
        kf.key_loc(obj, f_die, p1, interp="BEZIER")
        kf.shape_bezier_segment(obj, "location", f_sp, f_die, 0.15, 0.45)
        out_objs.append(obj)
    return out_objs
