"""Wisonaut Volumetrische Felder, Nebel, Unterwasser-Welt & Spiegelböden für Blender 5.2 (0 Credits).

Direkt abgeleitet aus Top-Blender-Tutorials (Lane Wallace, Blender Secrets) und Armans 4 viralen
Instagram-Referenzen (@sparethoughtstudios 531K Likes, @zekoshows, @so.thats.how):
- **Lokalisierter Volumen-Nebel (`add_scene_fog_box`)**: EEVEE/Cycles `ShaderNodeVolumePrincipled`
  mit `Anisotropy = 0.65` + 4D-Noise für echte Lichtkegel & Raumtiefe ohne Hintergrund-Abdunklung!
- **Unsichtbares EM-/Funkfeld sichtbar gemacht (`add_em_field_volume`)**: Weiches leuchtendes
  Volumenfeld zwischen zwei Sensoren (z. B. Supermarkt-Schranke) mit weichem Randabfall (null harte
  Würfelkanten!) und animierten Funkwellen-Ringen!
- **Unterwasser-Atmosphäre & Luftblasen (`setup_underwater_world`, `add_bubble_stream`)**: Tiefsee-Verlauf
  + aufsteigende animierte Luftblasen!
- **Reflektierender Studio-/Ladenboden (`add_reflective_floor`)**: Dunkler gefliester Spiegelboden mit
  Roughness-Varianz, sodass Figuren, weiße Sneaker und rote Felder echte Kino-Spiegelungen werfen!
"""

from __future__ import annotations

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import keyframes as kf


def _add_box_obj(name: str, loc, size, mat, parent=None) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=tuple(size), verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = tuple(loc)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# 1. Lokalisierter EEVEE/Cycles-Volumen-Nebel (Lane Wallace / Blender Secrets)
# ---------------------------------------------------------------------------

def add_scene_fog_box(
    name: str = "Scene_VolumetricFog",
    loc: Sequence[float] = (0.0, 0.0, 1.8),
    size: Sequence[float] = (12.0, 14.0, 5.5),
    density: float = 0.025,
    anisotropy: float = 0.62,
    color=(0.76, 0.84, 1.0),
    noise_scale: float = 1.4,
    f_start: int | None = None,
    f_end: int | None = None,
    parent=None,
) -> bpy.types.Object:
    """Erzeugt einen weichen, lokalisierten Volumen-Nebel-Würfel mit 4D-Noise & echtem Lichtkegel-Effekt."""
    mat = bpy.data.materials.new(f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Anisotropy"].default_value = float(anisotropy)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = float(noise_scale)
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = float(density * 0.35)
    mr.inputs["To Max"].default_value = float(density * 1.45)
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    if f_start is not None and f_end is not None:
        w_in = noise.inputs["W"]
        w_in.default_value = 0.0
        w_in.keyframe_insert("default_value", frame=int(f_start))
        w_in.default_value = 2.5
        w_in.keyframe_insert("default_value", frame=int(f_end))

    return _add_box_obj(name, loc, size, mat, parent=parent)


# ---------------------------------------------------------------------------
# 2. Unsichtbares EM-/Funkfeld sichtbar gemacht (@sparethoughtstudios Look!)
# ---------------------------------------------------------------------------

def add_em_field_volume(
    name: str = "EM_FieldVolume",
    loc: Sequence[float] = (0.0, 0.0, 0.90),
    size: Sequence[float] = (1.18, 0.65, 1.68),
    color=(1.0, 0.12, 0.08),
    strength: float = 2.4,
    density: float = 0.10,
    wave_scale: float = 3.8,
    f_start: int = 1,
    f_end: int = 240,
    parent=None,
) -> tuple[bpy.types.Object, bpy.types.Material]:
    """Weich glühendes, animiertes Volumen-Funkfeld zwischen zwei Schranken (null harte Würfelkanten!).

    Nutzt Sphärischen Gradient-Falloff (0 an allen Rändern) × animierte 3D-Wave-Texture!
    Gibt `(obj, mat)` zurück, damit Emission-Farbe (z. B. Rot -> Grün/Aus) live keyframed werden kann.
    """
    mat = bpy.data.materials.new(f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.55
    vol.inputs["Emission Color"].default_value = (*color, 1.0)

    # 1. Weicher quadratisch-sphärischer Randabfall im Generated-Raum [0..1]^3 -> Mitte = 1, Rand = 0!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_c = nt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Location"].default_value = (-1.0, -1.0, -1.0)
    mp_c.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], mp_c.inputs["Vector"])

    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(mp_c.outputs["Vector"], grad.inputs["Vector"])

    # 2. Animierte Funkwellen entlang X (pulsieren von linker zu rechter Schranke!)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = float(wave_scale)
    wave.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Generated"], wave.inputs["Vector"])

    # Wellen-Phase keyframen -> sichtbare pulsierende Wellen durch das rote Volumen!
    ph = wave.inputs["Phase Offset"]
    ph.default_value = 0.0
    ph.keyframe_insert("default_value", frame=int(f_start))
    ph.default_value = -18.0 * ((f_end - f_start) / 240.0)
    ph.keyframe_insert("default_value", frame=int(f_end))

    # Basis-Nebel (0.55) + Welle (0.45) -> multipliziert mit weichem Randabfall!
    w_remap = nt.nodes.new("ShaderNodeMapRange")
    w_remap.inputs["To Min"].default_value = 0.50
    w_remap.inputs["To Max"].default_value = 1.15
    nt.links.new(wave.outputs["Fac"], w_remap.inputs["Value"])

    mul_shape = nt.nodes.new("ShaderNodeMath")
    mul_shape.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul_shape.inputs[0])
    nt.links.new(w_remap.outputs["Result"], mul_shape.inputs[1])

    # Dichte & Emission Strength steuern (beide sauber skaliert!)
    mul_dens = nt.nodes.new("ShaderNodeMath")
    mul_dens.operation = "MULTIPLY"
    mul_dens.inputs[1].default_value = float(density)
    nt.links.new(mul_shape.outputs["Value"], mul_dens.inputs[0])
    nt.links.new(mul_dens.outputs["Value"], vol.inputs["Density"])

    mul_emit = nt.nodes.new("ShaderNodeMath")
    mul_emit.name = "EM_StrengthScale"
    mul_emit.operation = "MULTIPLY"
    mul_emit.inputs[1].default_value = float(strength)
    nt.links.new(mul_shape.outputs["Value"], mul_emit.inputs[0])
    nt.links.new(mul_emit.outputs["Value"], vol.inputs["Emission Strength"])

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    obj = _add_box_obj(name, loc, size, mat, parent=parent)
    return obj, mat


# ---------------------------------------------------------------------------
# 3. Reflektierender Kino-Boden (Supermarkt / Studio mit Roughness-Breakup!)
# ---------------------------------------------------------------------------

def add_reflective_floor(
    name: str = "Reflective_Floor",
    loc: Sequence[float] = (0.0, 0.0, -0.05),
    size: Sequence[float] = (18.0, 22.0, 0.10),
    base_col=(0.032, 0.038, 0.048),
    rough_min: float = 0.06,
    rough_max: float = 0.22,
    tile_scale: float = 1.6,
    parent=None,
) -> bpy.types.Object:
    """Dunkler, edel reflektierender Boden mit subtilen Fliesenfugen & realistischer Roughness-Varianz."""
    mat = bpy.data.materials.new(f"{name}_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.12
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Color1"].default_value = (*base_col, 1.0)
    brick.inputs["Color2"].default_value = (base_col[0] * 0.85, base_col[1] * 0.86, base_col[2] * 0.90, 1.0)
    brick.inputs["Mortar"].default_value = (base_col[0] * 0.35, base_col[1] * 0.35, base_col[2] * 0.40, 1.0)
    brick.inputs["Scale"].default_value = float(tile_scale)
    brick.inputs["Mortar Size"].default_value = 0.012
    brick.inputs["Brick Width"].default_value = 0.85
    brick.inputs["Row Height"].default_value = 0.85
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.8
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    rr = nt.nodes.new("ShaderNodeValToRGB")
    rr.color_ramp.elements[0].position = 0.25
    rr.color_ramp.elements[0].color = (rough_min, rough_min, rough_min, 1.0)
    rr.color_ramp.elements[1].position = 0.80
    rr.color_ramp.elements[1].color = (rough_max, rough_max, rough_max, 1.0)
    nt.links.new(noise.outputs["Fac"], rr.inputs["Fac"])
    nt.links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return _add_box_obj(name, loc, size, mat, parent=parent)


# ---------------------------------------------------------------------------
# 4. Unterwasser-Welt & Luftblasen (@zekoshows Deep-Sea Look!)
# ---------------------------------------------------------------------------

def setup_underwater_world(scene: bpy.types.Scene, surface_col=(0.06, 0.32, 0.44), deep_col=(0.010, 0.028, 0.062)):
    """Tiefsee-Gradienten-Welt für Unterwasser-Erklärvideos."""
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.1
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (*deep_col, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*surface_col, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_bubble_stream(name_prefix: str, origin, count: int = 24, f_start: int = 1, f_end: int = 180, rise_h: float = 1.4, parent=None, seed: int = 12):
    """Aufsteigende glänzende Luftblasen (z. B. Unterseekabel / Wasserkocher / Hydraulik)."""
    rng = random.Random(seed)
    mat = bpy.data.materials.new(f"{name_prefix}_BubbleMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.85, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Alpha"].default_value = 0.42
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.75

    ox, oy, oz = origin
    out_objs = []
    for i in range(count):
        bm = bmesh.new()
        r = rng.uniform(0.008, 0.026)
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
        m = bpy.data.meshes.new(f"{name_prefix}_{i:02d}")
        bm.to_mesh(m)
        bm.free()
        for p in m.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(f"{name_prefix}_{i:02d}", m)
        o.data.materials.append(mat)
        bpy.context.collection.objects.link(o)
        if parent:
            o.parent = parent

        fs = rng.randint(f_start, max(f_start, f_end - 24))
        fe = min(f_end, fs + rng.randint(30, 70))
        x0, y0 = ox + rng.uniform(-0.12, 0.12), oy + rng.uniform(-0.12, 0.12)
        kf.key_scale(o, 1, (0, 0, 0), interp="CONSTANT")
        kf.key_scale(o, fs - 1, (0, 0, 0), interp="CONSTANT")
        kf.key_scale(o, fs + 4, (1, 1, 1), interp="BEZIER")
        kf.key_scale(o, fe, (0, 0, 0), interp="BEZIER")
        kf.key_loc(o, fs, (x0, y0, oz), interp="BEZIER")
        kf.key_loc(o, fe, (x0 + rng.uniform(-0.08, 0.08), y0 + rng.uniform(-0.08, 0.08), oz + rise_h), interp="BEZIER")
        out_objs.append(o)
    return out_objs
