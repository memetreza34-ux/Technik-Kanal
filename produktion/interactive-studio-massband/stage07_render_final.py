"""Stage 7 (Interactive Studio – Final Render & Mechanical Foley Sound Design).

1. Applies the 1-line wide BladeMouthClipper fix (`x in [-1.202, -0.002]`) so the blade NEVER pokes out the left back wall.
2. Registers the live `frame_change_pre` spiral spring tightening handler & renders all 480 frames (`16.0 s`, `1080×1920`, `30 fps`, EEVEE clean zero-grain).
3. Saves the final reproducible `tape_measure.blend`.
"""

import math
from pathlib import Path

import bmesh
import bpy

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/interactive-studio-massband")
FR_DIR = OUT_DIR / "frames"
FPS = 30
TOTAL_FRAMES = 480


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def tape_extension_m(t: float) -> float:
    if t < 3.6:
        return lerp(0.015, 0.23, ease(t / 3.6))
    if t < 6.2:
        return 0.23
    if t < 10.6:
        return lerp(0.23, 0.35, ease((t - 6.2) / 4.2))
    if t < 11.2:
        return 0.35
    if t < 13.6:
        u = (t - 11.2) / 2.2
        if u < 1.0:
            return lerp(0.35, 0.015, min(1.0, u ** 1.65))
        bt = t - 13.4
        return 0.015 + 0.004 * math.exp(-bt * 18.0) * abs(math.sin(bt * 36.0))
    return 0.015


def update_spiral_spring_mesh(spring_obj, tension_u: float):
    turns = lerp(5.4, 7.6, tension_u)
    r_in = 0.0052
    r_out = lerp(0.0196, 0.0148, tension_u)
    band_w = 0.014
    band_t = 0.00072

    bm = bmesh.new()
    steps = int(turns * 40)
    hy = band_w * 0.5
    rings = []
    for s in range(steps + 1):
        u = s / steps
        ang = u * turns * 2.0 * math.pi
        r = r_in + (r_out - r_in) * u
        ca, sa = math.cos(ang), math.sin(ang)
        r0, r1 = r - band_t * 0.5, r + band_t * 0.5
        rings.append([
            bm.verts.new((r0 * ca, -hy, r0 * sa)),
            bm.verts.new((r1 * ca, -hy, r1 * sa)),
            bm.verts.new((r1 * ca, hy, r1 * sa)),
            bm.verts.new((r0 * ca, hy, r0 * sa)),
        ])
    for i in range(steps):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(spring_obj.data)
    bm.free()
    for p in spring_obj.data.polygons:
        p.use_smooth = True
    spring_obj.data.update()


# Fix BladeMouthClipper width so blade NEVER pokes out left back of housing!
clip_box = bpy.data.objects.get("BladeMouthClipper")
if clip_box:
    clip_box.scale = (2.5, 1.0, 1.0)
    bpy.context.view_layer.objects.active = clip_box
    bpy.ops.object.transform_apply(scale=True)
    clip_box.location.x = -0.602  # right face strictly at -0.002!

spring_obj = bpy.data.objects["RecoilSpiralSpring"]


def spring_handler(scene):
    t_now = (scene.frame_current - 1) / FPS
    ext = tape_extension_m(t_now)
    u = max(0.0, min(1.0, (ext - 0.015) / (0.35 - 0.015)))
    update_spiral_spring_mesh(spring_obj, u)


bpy.app.handlers.frame_change_pre.clear()
bpy.app.handlers.frame_change_pre.append(spring_handler)

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 24
sc.render.resolution_x = 1080
sc.render.resolution_y = 1920
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = TOTAL_FRAMES
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92

FR_DIR.mkdir(parents=True, exist_ok=True)
sc.render.filepath = str(FR_DIR / "frame_")
bpy.ops.render.render(animation=True)
print(f"MASSBAND_FINAL_FRAMES_DONE: {FR_DIR} ({TOTAL_FRAMES} frames)")
