"""Stage 5 (Interactive Studio – Animation & Camera Direction).

Runs statefully on `tape_measure.blend` (preserves Stage 2 model + Stage 3/4 environment & materials!).
Implements:
  - Physically coupled tape extension, spool rotation, thumb-lock release & dynamic spiral coil tightening
  - Real `frame_change_pre` spiral spring geometry deformation (turns 5.5 -> 7.4, anchored to central axle!)
  - Subtle elastic stress glow on the blued-steel spring strictly proportional to wound tension
  - 5-beat cinema camera choreography (9:16, 1080x1920, 30 fps, 16.0 s = 480 frames)
  - Renders 4 immediate inspection stills (`F45`, `F155`, `F285`, `F395`) for independent blind visual critique!
"""

import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/interactive-studio-massband")
STAGES_DIR = OUT_DIR / "stages"

FPS = 30
DUR_S = 16.0
TOTAL_FRAMES = int(FPS * DUR_S)  # 480 frames
CASE_CZ = 0.038


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp_v(a, b, u: float):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


def tape_extension_m(t: float) -> float:
    """Exact physical tape extension (meters out of housing mouth, 0.015 .. 0.35 m)."""
    if t < 3.6:
        return lerp(0.015, 0.23, ease(t / 3.6))
    if t < 6.2:
        return 0.23
    if t < 10.6:
        return lerp(0.23, 0.35, ease((t - 6.2) / 4.2))
    if t < 11.2:
        return 0.35
    if t < 13.6:
        # Dynamic elastic snap retraction with crisp acceleration + tiny impact settle!
        u = (t - 11.2) / 2.2
        if u < 1.0:
            # Accelerating curve (u^1.75) feels like real spring torque!
            return lerp(0.35, 0.015, min(1.0, u ** 1.65))
        # Subtle 0.2 s rubber bumper bounce!
        bt = t - 13.4
        return 0.015 + 0.004 * math.exp(-bt * 18.0) * abs(math.sin(bt * 36.0))
    return 0.015


def update_spiral_spring_mesh(spring_obj, tension_u: float):
    """Rebuild real Archimedean spiral ribbon tighter around stationary axle as tension_u goes 0 -> 1!"""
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


def animate_scene():
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    front_grp = bpy.data.objects["CaseFrontRevealGroup"]
    spool_grp = bpy.data.objects["TapeSpoolDrum"]
    blade_grp = bpy.data.objects["MeasuringBladeGroup"]
    lock_grp = bpy.data.objects["ThumbLock"]
    spring_obj = bpy.data.objects["RecoilSpiralSpring"]
    spring_mat = bpy.data.materials["BluedRecoilSpring"]
    spring_bsdf = spring_mat.node_tree.nodes["Principled BSDF"]

    # Clean dedicated 9:16 cinema camera
    for o in list(bpy.data.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("StudioCam")
    cd.lens = 50.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("StudioCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    target = bpy.data.objects.get("CamTarget") or bpy.data.objects.new("CamTarget", None)
    if target.name not in bpy.context.collection.objects:
        bpy.context.collection.objects.link(target)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    # Trim blade length cleanly via X position relative to mouth (0.036)
    # At ext = 0.015 m: blade tip (at local x = 0.38) sits at x = 0.036 + 0.015 => blade_grp.x = 0.036 + ext - 0.38!
    # Also clip blade cleanly inside housing via Boolean or simple X-mask? Even cleaner: keep rear of blade inside back shell!
    # Wait: if blade_grp.x = 0.036 + ext - 0.38, at ext=0.015 local x=0 would poke out the left (-0.33m) of the case!
    # FIX: Scale MeasuringBlade cleanly along X from mouth (x=0.036) AND slide EndHook + UV offset?
    # Better yet: use a clean Boolean clip box on the left of the case (x < 0.025) so ONLY the extended blade outside the mouth is visible!
    blade_mesh = bpy.data.objects["MeasuringBlade"]
    clip_box = bpy.data.objects.get("BladeMouthClipper")
    if not clip_box:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.22, 0.0, CASE_CZ - 0.025))
        clip_box = bpy.context.active_object
        clip_box.name = "BladeMouthClipper"
        clip_box.scale = (0.48, 0.12, 0.12)
        bpy.ops.object.transform_apply(scale=True)
        clip_box.hide_render = True
        clip_box.hide_viewport = True
        bm = blade_mesh.modifiers.new("MouthClip", "BOOLEAN")
        bm.operation = "DIFFERENCE"
        bm.object = clip_box

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        ext = tape_extension_m(t)
        tension_u = max(0.0, min(1.0, (ext - 0.015) / (0.35 - 0.015)))

        # Blade slides cleanly out of mouth (real ruler numbers glide past mouth!)
        blade_grp.location.x = 0.036 + ext - 0.38
        blade_grp.keyframe_insert("location", frame=f)

        # Spool rotates proportionally to pulled length (r_spool ~ 0.025 m)
        spool_grp.rotation_euler = (0.0, ext / 0.025, 0.0)
        spool_grp.keyframe_insert("rotation_euler", frame=f)

        # Front shell reveal (opens 3.8..5.5 s, closes cleanly 14.0..15.3 s!)
        u_open = ease((t - 3.8) / 1.5) * (1.0 - ease((t - 14.0) / 1.25))
        front_grp.location = (-0.025 * u_open, -0.095 * u_open, 0.055 * u_open)
        front_grp.rotation_euler = (math.radians(-18 * u_open), 0.0, math.radians(-22 * u_open))
        front_grp.keyframe_insert("location", frame=f)
        front_grp.keyframe_insert("rotation_euler", frame=f)
        # Hide front shell smoothly once lifted out of macro view so it never blocks camera
        vis = 1.0 - ease((t - 5.1) / 0.35) + ease((t - 13.8) / 0.4)
        vis = max(0.001, min(1.0, vis))
        front_grp.scale = (vis, vis, vis)
        front_grp.keyframe_insert("scale", frame=f)

        # Thumb lock slides down when holding (4.0..10.6 s), snaps UP at 10.6..11.0 s!
        lock_down = ease((t - 3.4) / 0.35) * (1.0 - ease((t - 10.65) / 0.18))
        lock_grp.location.z = 0.004 - 0.008 * lock_down
        lock_grp.keyframe_insert("location", frame=f)

        # Subtle warm elastic tension glow on blued recoil spring (peaks strictly during macro coiling!)
        glow_env = tension_u * tension_u * ease((t - 5.2) / 0.8)
        spring_bsdf.inputs["Emission Strength"].default_value = 2.6 * glow_env
        spring_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

        # 5-Beat Cinema Camera Choreography (tight, crisp 9:16 composition — NO aimless zooming!)
        hub_c = (-0.002, 0.0, CASE_CZ + 0.001)
        if t < 3.6:
            # Beat 1: Stylish 3/4 workbench establishing watching yellow steel blade pull smoothly out!
            p = ease(t / 3.6)
            cam.location = lerp_v((-0.08, -0.26, 0.14), (0.08, -0.32, 0.16), p)
            target.location = lerp_v((0.02, 0.0, 0.032), (0.10, 0.0, 0.028), p)
            cam.data.lens = lerp(46.0, 42.0, p)
        elif t < 6.2:
            # Beat 2: Purposeful glide back to the housing as front shell lifts off!
            p = ease((t - 3.6) / 2.6)
            cam.location = lerp_v((0.08, -0.32, 0.16), (-0.015, -0.145, CASE_CZ + 0.018), p)
            target.location = lerp_v((0.10, 0.0, 0.028), hub_c, p)
            cam.data.lens = lerp(42.0, 68.0, p)
        elif t < 11.2:
            # Beat 3: STEADY MACRO on the winding blued-steel recoil spring & slotted central axle!
            p = ease((t - 6.2) / 5.0)
            cam.location = lerp_v((-0.015, -0.145, CASE_CZ + 0.018), (0.004, -0.115, CASE_CZ + 0.006), p)
            target.location = hub_c
            cam.data.lens = lerp(68.0, 74.0, p)
        elif t < 13.8:
            # Beat 4: Pull out dynamically to capture BOTH the unwinding spring AND the whipping blade snapping home!
            p = ease((t - 11.2) / 2.4)
            cam.location = lerp_v((0.004, -0.115, CASE_CZ + 0.006), (0.05, -0.28, 0.12), p)
            target.location = lerp_v(hub_c, (0.04, 0.0, 0.032), p)
            cam.data.lens = lerp(74.0, 48.0, p)
        else:
            # Beat 5: Calm hero closing shot on resting workbench tape measure
            p = ease((t - 13.8) / 2.2)
            cam.location = lerp_v((0.05, -0.28, 0.12), (-0.06, -0.23, 0.12), p)
            target.location = lerp_v((0.04, 0.0, 0.032), (0.01, 0.0, 0.034), p)
            cam.data.lens = lerp(48.0, 52.0, p)

        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)

    # Register live spiral coil tightening handler!
    def spring_handler(scene):
        t_now = (scene.frame_current - 1) / FPS
        ext = tape_extension_m(t_now)
        u = max(0.0, min(1.0, (ext - 0.015) / (0.35 - 0.015)))
        update_spiral_spring_mesh(spring_obj, u)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(spring_handler)

    # Render 4 crisp 1080x1920 Cycles Metal GPU inspection stills for independent blind visual critique!
    STAGES_DIR.mkdir(parents=True, exist_ok=True)
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 28
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.image_settings.file_format = "PNG"

    for name, fr in [
        ("crit_01_pullout", 55),
        ("crit_02_reveal", 145),
        ("crit_03_macro_tension", 295),
        ("crit_04_retract_snap", 380),
    ]:
        sc.frame_set(fr)
        sc.render.filepath = str(STAGES_DIR / f"{name}.png")
        bpy.ops.render.render(write_still=True)


animate_scene()
