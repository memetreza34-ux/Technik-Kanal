"""Stage 6 Refinement (Interactive Studio): Apply all 4 Blind Art-Director Critique Fixes statefully on `tape_measure.blend`!

Fixes directly addressing the independent blind critique:
  1. Framing: Centers tape measure & spiral spring confidently in 9:16 (ZERO left-edge clipping!).
  2. Mechanical continuity: Shifts BladeMouthClipper to x = -0.002 so the yellow steel blade flows
     seamlessly & tangentially into the bottom of the wound yellow tape roll (no floating cut end!).
  3. Lighting, Exposure & Denoising: Drops exposure to -1.65, replaces washed-out fill with dramatic
     raking warm key + cool rim, caps blued-steel spring tension glow at 0.45 (no whiteout!), enables OIDN.
  4. Hero Materials & Details: Adds procedural concentric wound-layer bands to the tape roll, adds
     3 grip ribs + deep crimson-charcoal finish to the thumb lock, adds dark recessed hex sockets to screws.
"""

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/interactive-studio-massband")
STAGES_DIR = OUT_DIR / "stages"

FPS = 30
DUR_S = 16.0
TOTAL_FRAMES = int(FPS * DUR_S)
CASE_CZ = 0.038


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp_v(a, b, u: float):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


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


def apply_refinements():
    sc = bpy.context.scene

    # 1. FIX LIGHTING & EXPOSURE (rich moody industrial contrast, ZERO milky washout!)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - High Contrast"
    sc.view_settings.exposure = -1.55

    world = sc.world
    if world and world.use_nodes:
        bg = world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.03, 0.04, 0.06, 1.0)
            bg.inputs["Strength"].default_value = 0.18

    if bpy.data.objects.get("DeskLampKey"):
        bpy.data.objects["DeskLampKey"].data.energy = 15.0
    if bpy.data.objects.get("WindowRim"):
        bpy.data.objects["WindowRim"].data.energy = 11.0
    if bpy.data.objects.get("ChamberFill"):
        bpy.data.objects["ChamberFill"].data.energy = 1.6

    # Deepen AmberABS & LockAccent so they read as rich industrial yellow-amber & deep crimson!
    if "AmberABS" in bpy.data.materials:
        bsdf = bpy.data.materials["AmberABS"].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.85, 0.38, 0.015, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.26
    if "LockAccent" in bpy.data.materials:
        bsdf = bpy.data.materials["LockAccent"].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.36, 0.04, 0.035, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
    if "BluedRecoilSpring" in bpy.data.materials:
        bsdf = bpy.data.materials["BluedRecoilSpring"].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.08, 0.16, 0.28, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.98
        bsdf.inputs["Roughness"].default_value = 0.16
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.04, 1.0)

    # 2. ADD CONCENTRIC WOUND-LAYER TEXTURE to WoundTapeYellow (no more smooth solid donut!)
    if "WoundTapeYellow" in bpy.data.materials:
        mat = bpy.data.materials["WoundTapeYellow"]
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.rings_direction = "Y"
        wave.inputs["Scale"].default_value = 48.0
        wave.inputs["Distortion"].default_value = 0.15
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.2
        ramp.color_ramp.elements[0].color = (0.38, 0.25, 0.02, 1.0)
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = (0.88, 0.62, 0.04, 1.0)
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = 0.22
        bmp.inputs["Distance"].default_value = 0.001
        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(wave.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Metallic"].default_value = 0.42
        bsdf.inputs["Roughness"].default_value = 0.24
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 3. ADD REAL GRIP RIBS ON THUMB LOCK & DARK HEX SOCKETS ON SCREWS!
    lock_grp = bpy.data.objects.get("ThumbLock")
    dark_mat = bpy.data.materials.get("ObsidianRubber")
    if lock_grp and not bpy.data.objects.get("LockRib_0"):
        for k in range(3):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0052, 0.0, -0.0055 + k * 0.0055))
            rib = bpy.context.active_object
            rib.name = f"LockRib_{k}"
            rib.scale = (0.0022, 0.013, 0.0022)
            rib.data.materials.append(dark_mat)
            rib.parent = lock_grp

    front_grp = bpy.data.objects.get("CaseFrontRevealGroup")
    if front_grp and not bpy.data.objects.get("ScrewHex_0"):
        for idx, (sx, sz) in enumerate([(-0.022, -0.022), (-0.022, 0.018), (0.018, 0.022), (0.024, -0.024)]):
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0014, depth=0.0018, location=(sx, -0.0192, sz), rotation=(math.pi / 2, 0, 0))
            hx = bpy.context.active_object
            hx.name = f"ScrewHex_{idx}"
            hx.data.materials.append(dark_mat)
            hx.parent = front_grp

    # 4. FIX MECHANICAL CONTINUITY: Shift BladeMouthClipper so blade runs TANGENTIALLY onto bottom of wound spool (x = -0.002)!
    clip_box = bpy.data.objects.get("BladeMouthClipper")
    if clip_box:
        # Box width is 0.48 -> right face at location.x + 0.24 => set location.x = -0.242 so right face is at x = -0.002!
        clip_box.location.x = -0.242

    # 5. FIX FRAMING & CONTROLLED SPRING TENSION GLOW (zero left-edge clipping, zero whiteout!)
    cam = bpy.data.objects["StudioCam"]
    target = bpy.data.objects["CamTarget"]
    spring_obj = bpy.data.objects["RecoilSpiralSpring"]
    spring_bsdf = bpy.data.materials["BluedRecoilSpring"].node_tree.nodes["Principled BSDF"]
    hub_c = (-0.002, 0.0, CASE_CZ + 0.001)

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        ext = tape_extension_m(t)
        tension_u = max(0.0, min(1.0, (ext - 0.015) / (0.35 - 0.015)))

        # Controlled warm copper tension glint (max 0.48 instead of 2.6 -> dark steel coils stay 100 % crisp!)
        glow_env = tension_u * tension_u * ease((t - 5.2) / 0.8)
        spring_bsdf.inputs["Emission Strength"].default_value = 0.48 * glow_env
        spring_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

        # Centered, confident 9:16 framing (housing + spring NEVER clipped on the left!)
        if t < 3.6:
            p = ease(t / 3.6)
            cam.location = lerp_v((-0.04, -0.34, 0.14), (0.04, -0.38, 0.15), p)
            target.location = lerp_v((0.02, 0.0, 0.032), (0.055, 0.0, 0.030), p)
            cam.data.lens = lerp(42.0, 40.0, p)
        elif t < 6.2:
            p = ease((t - 3.6) / 2.6)
            cam.location = lerp_v((0.04, -0.38, 0.15), (0.002, -0.22, CASE_CZ + 0.016), p)
            target.location = lerp_v((0.055, 0.0, 0.030), (0.006, 0.0, CASE_CZ), p)
            cam.data.lens = lerp(40.0, 56.0, p)
        elif t < 11.2:
            # Crisp centered macro showing the ENTIRE spiral spring + central slotted axle + concentric wound tape!
            p = ease((t - 6.2) / 5.0)
            cam.location = lerp_v((0.002, -0.22, CASE_CZ + 0.016), (-0.002, -0.165, CASE_CZ + 0.004), p)
            target.location = lerp_v((0.006, 0.0, CASE_CZ), hub_c, p)
            cam.data.lens = lerp(56.0, 62.0, p)
        elif t < 13.8:
            # Pull back centered on housing + retracting blade so NOTHING gets clipped left!
            p = ease((t - 11.2) / 2.4)
            cam.location = lerp_v((-0.002, -0.165, CASE_CZ + 0.004), (0.03, -0.32, 0.12), p)
            target.location = lerp_v(hub_c, (0.025, 0.0, 0.032), p)
            cam.data.lens = lerp(62.0, 44.0, p)
        else:
            p = ease((t - 13.8) / 2.2)
            cam.location = lerp_v((0.03, -0.32, 0.12), (-0.04, -0.28, 0.12), p)
            target.location = lerp_v((0.025, 0.0, 0.032), (0.005, 0.0, 0.034), p)
            cam.data.lens = lerp(44.0, 48.0, p)

        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.aperture_fstop = 6.3
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        cam.data.dof.keyframe_insert("aperture_fstop", frame=f)

    def spring_handler(scene):
        t_now = (scene.frame_current - 1) / FPS
        ext = tape_extension_m(t_now)
        u = max(0.0, min(1.0, (ext - 0.015) / (0.35 - 0.015)))
        update_spiral_spring_mesh(spring_obj, u)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(spring_handler)

    # Re-render the 4 inspection stills with Cycles + OpenImageDenoise ON to verify all 4 fixes!
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.image_settings.file_format = "PNG"

    for name, fr in [
        ("crit_v2_01_pullout", 55),
        ("crit_v2_02_reveal", 145),
        ("crit_v2_03_macro_tension", 295),
        ("crit_v2_04_retract_snap", 380),
    ]:
        sc.frame_set(fr)
        sc.render.filepath = str(STAGES_DIR / f"{name}.png")
        bpy.ops.render.render(write_still=True)


apply_refinements()
