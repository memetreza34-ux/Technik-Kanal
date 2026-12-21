"""Wisonaut Keyframe-, F-Curve- & Multi-Kamera-Engine für Blender 5.2 LTS (100 % Pure Code).

Behebt das Kernproblem klassischer Python-Render-Schleifen (`for f in range(...): apply(f)`):
- Schreibt echte Blender-Timeline-Keyframes (`keyframe_insert`) inkl. Graph-Editor-Bezier-Handles!
- Aktiviert echtes physikalisches Motion Blur (`use_motion_blur = True`), weil Blender echte
  Sub-Frame-Geschwindigkeitsvektoren zwischen Keyframes sieht!
- Ermöglicht rasiermesserscharfe Kamera-Schnitte per Timeline-Marker (`bind_camera_cut`)
  ohne Motion-Blur-Schlieren beim Schnitt – in einem einzigen `bpy.ops.render.render(animation=True)`!
- Bietet wiederverwendbare Graph-Editor-Kurven-Presets (Derek-Elliott-Stil):
  `cinema_ease`, `mechanical_snap`, `heavy_decel`, `continuous_orbit`, plus subtilen
  F-Curve-Noise-Handheld (`add_micro_handheld`).
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# Blender 5.2 Layered-Action F-Curve Zugriff
# ---------------------------------------------------------------------------

def iter_fcurves(id_block) -> list:
    """Liefert alle F-Curves eines Objekts/Datenblocks (Blender 5.0+ Layered Actions & Legacy)."""
    ad = getattr(id_block, "animation_data", None)
    if not ad or not ad.action:
        return []
    act = ad.action
    curves = []
    if hasattr(act, "layers"):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", ()):
                    curves.extend(cb.fcurves)
    elif hasattr(act, "fcurves"):
        curves.extend(act.fcurves)
    return curves


def get_fcurves(id_block, data_path: str) -> list:
    """Liefert alle F-Curves eines Objekts für einen exakten `data_path` (z. B. 'location')."""
    return [fc for fc in iter_fcurves(id_block) if fc.data_path == data_path]


# ---------------------------------------------------------------------------
# Motion Blur & Timeline-Konfiguration
# ---------------------------------------------------------------------------

def enable_cinema_motion_blur(
    scene: bpy.types.Scene,
    shutter: float = 0.50,
    position: str = "CENTER",
    eevee_steps: int = 2,
) -> None:
    """Aktiviert echtes 180°-Shutter-Motion-Blur für Cycles & EEVEE (setzt echte Keyframes voraus!)."""
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = float(shutter)
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = position
    if hasattr(scene.eevee, "motion_blur_steps"):
        scene.eevee.motion_blur_steps = int(eevee_steps)


# ---------------------------------------------------------------------------
# Keyframe-Helfer & Graph-Editor-Bezier-Formung
# ---------------------------------------------------------------------------

def key_prop(
    id_block,
    data_path: str,
    frame: float,
    value,
    interp: str = "BEZIER",
    handle_type: str = "AUTO_CLAMPED",
) -> None:
    """Setzt eine Property (Skalar oder Vektor/Tupel) und schreibt einen echten Keyframe."""
    setattr(id_block, data_path, value)
    id_block.keyframe_insert(data_path=data_path, frame=frame)
    for fc in get_fcurves(id_block, data_path):
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 1e-3:
                kp.interpolation = interp
                if interp == "BEZIER":
                    kp.handle_left_type = handle_type
                    kp.handle_right_type = handle_type
        fc.update()


def key_loc(obj: bpy.types.Object, frame: float, loc: Sequence[float], interp: str = "BEZIER") -> None:
    key_prop(obj, "location", frame, tuple(loc), interp=interp)


def key_rot(obj: bpy.types.Object, frame: float, rot_rad: Sequence[float], interp: str = "BEZIER") -> None:
    key_prop(obj, "rotation_euler", frame, tuple(rot_rad), interp=interp)


def key_scale(obj: bpy.types.Object, frame: float, scale: Sequence[float], interp: str = "BEZIER") -> None:
    key_prop(obj, "scale", frame, tuple(scale), interp=interp)


def key_lens(cam_obj: bpy.types.Object, frame: float, lens_mm: float, interp: str = "BEZIER") -> None:
    key_prop(cam_obj.data, "lens", frame, float(lens_mm), interp=interp)


def key_focus_dist(cam_obj: bpy.types.Object, frame: float, dist: float, interp: str = "BEZIER") -> None:
    cam_obj.data.dof.use_dof = True
    key_prop(cam_obj.data.dof, "focus_distance", frame, float(dist), interp=interp)


def shape_bezier_segment(
    id_block,
    data_path: str,
    f0: float,
    f1: float,
    ease_out_strength: float = 0.65,
    ease_in_strength: float = 0.65,
) -> None:
    """Formt die Graph-Editor-Bezier-Handles zwischen f0 und f1 (steiler Peak, seidiges Auslaufen).

    `ease_out_strength` / `ease_in_strength` in [0.15..0.92]:
      - 0.33 = Standard-Auto-Bezier
      - 0.72 = seidiges Produkt-/Technik-Easing (Derek-Elliott-Stil)
      - 0.88 = extrem knackiger Whip-Start mit langem ruhigem Ausgleiten
    """
    span = max(1.0, float(f1) - float(f0))
    for fc in get_fcurves(id_block, data_path):
        kp0 = next((k for k in fc.keyframe_points if abs(k.co.x - f0) < 1e-3), None)
        kp1 = next((k for k in fc.keyframe_points if abs(k.co.x - f1) < 1e-3), None)
        if not kp0 or not kp1:
            continue
        kp0.interpolation = "BEZIER"
        kp1.interpolation = "BEZIER"
        kp0.handle_right_type = "FREE"
        kp1.handle_left_type = "FREE"
        kp0.handle_right = (kp0.co.x + span * ease_out_strength, kp0.co.y)
        kp1.handle_left = (kp1.co.x - span * ease_in_strength, kp1.co.y)
        fc.update()


def animate_mechanical_snap(
    obj: bpy.types.Object,
    data_path: str,
    val_start: Sequence[float] | float,
    val_end: Sequence[float] | float,
    frame_start: float,
    frame_hit: float,
    anticipation: float = 0.08,
    overshoot: float = 0.06,
    settle_frames: float = 5.0,
) -> None:
    """Physikalischer Mechanik-Rastschlag: Mini-Antizipation → rasiermesserscharfer Schlag → winziger Überschwinger → Einrasten.

    Erzeugt echtes Sub-Frame-Motion-Blur am Einschlagpunkt!
    """
    is_vec = isinstance(val_start, (tuple, list, Vector))
    if is_vec:
        v0 = Vector(val_start)
        v1 = Vector(val_end)
        dv = v1 - v0
        v_ant = tuple(v0 - dv * anticipation)
        v_ovr = tuple(v1 + dv * overshoot)
        v_s = tuple(v0)
        v_e = tuple(v1)
    else:
        dv = float(val_end) - float(val_start)
        v_ant = float(val_start) - dv * anticipation
        v_ovr = float(val_end) + dv * overshoot
        v_s = float(val_start)
        v_e = float(val_end)

    dur = max(2.0, float(frame_hit) - float(frame_start))
    f_ant = frame_start + max(1.0, dur * 0.25)
    f_ovr = frame_hit + max(1.5, settle_frames * 0.45)
    f_end = frame_hit + settle_frames

    key_prop(obj, data_path, frame_start, v_s)
    if anticipation > 0.0:
        key_prop(obj, data_path, f_ant, v_ant)
    key_prop(obj, data_path, frame_hit, v_e)
    if overshoot > 0.0:
        key_prop(obj, data_path, f_ovr, v_ovr)
    key_prop(obj, data_path, f_end, v_e)
    shape_bezier_segment(obj, data_path, f_ant if anticipation > 0 else frame_start, frame_hit, 0.20, 0.15)
    if overshoot > 0.0:
        shape_bezier_segment(obj, data_path, frame_hit, f_ovr, 0.35, 0.55)
        shape_bezier_segment(obj, data_path, f_ovr, f_end, 0.45, 0.65)


def animate_camera_impact(
    cam_obj: bpy.types.Object,
    base_loc: Sequence[float],
    frame_hit: float,
    strength: float = 0.008,
    duration_frames: int = 8,
) -> None:
    """Setzt gedämpfte Mikrovibrations-Keyframes auf die Kamera beim mechanischen Einschlag."""
    b = Vector(base_loc)
    key_loc(cam_obj, frame_hit - 1, b)
    for step in range(duration_frames + 1):
        decay = math.exp(-0.42 * step)
        sign = 1.0 if step % 2 == 0 else -1.0
        off = Vector((sign * strength * 0.45 * decay, 0.0, sign * strength * decay))
        if step == duration_frames:
            off = Vector((0.0, 0.0, 0.0))
        key_loc(cam_obj, frame_hit + step, b + off, interp="BEZIER")


def add_micro_handheld(
    obj: bpy.types.Object,
    data_path: str = "location",
    strength: float = 0.0022,
    scale: float = 18.0,
    phase_offset: float = 0.0,
) -> None:
    """Fügt allen F-Curves eines Pfades einen subtilen F-Curve-Noise-Modifier hinzu (organisches Kamera-Atmen)."""
    for idx, fc in enumerate(get_fcurves(obj, data_path)):
        mod = fc.modifiers.new(type="NOISE")
        mod.scale = float(scale)
        mod.strength = float(strength)
        mod.phase = float(phase_offset + idx * 7.3)
        mod.depth = 1


# ---------------------------------------------------------------------------
# Multi-Kamera-Rigs & Timeline-Marker-Schnitte (kein Motion-Blur-Schmieren!)
# ---------------------------------------------------------------------------

def add_camera_rig(
    name: str,
    cam_loc: Sequence[float],
    target_loc: Sequence[float],
    lens: float = 50.0,
    fstop: float = 2.8,
    use_dof: bool = True,
    sensor_width: float = 36.0,
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Erzeugt eine Kamera mit eigenem Track-To-Empty und automatischem Autofokus auf das Ziel."""
    target = bpy.data.objects.new(f"{name}_Target", None)
    target.location = tuple(target_loc)
    bpy.context.collection.objects.link(target)

    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = float(lens)
    cam_data.sensor_width = float(sensor_width)
    cam_data.clip_start = 0.005
    cam_data.clip_end = 200.0
    if use_dof:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = target
        cam_data.dof.aperture_fstop = float(fstop)

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = tuple(cam_loc)
    bpy.context.collection.objects.link(cam_obj)

    c = cam_obj.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return cam_obj, target


def bind_camera_cut(
    scene: bpy.types.Scene,
    cam_obj: bpy.types.Object,
    frame: int,
    label: str | None = None,
) -> bpy.types.TimelineMarker:
    """Bindet `cam_obj` per Timeline-Marker ab `frame` an die Szene (harter Schnitt ohne Motion-Blur-Schmierer)."""
    marker = scene.timeline_markers.new(label or f"Cut_{cam_obj.name}_{frame}", frame=int(frame))
    marker.camera = cam_obj
    if int(frame) <= scene.frame_start:
        scene.camera = cam_obj
    return marker
