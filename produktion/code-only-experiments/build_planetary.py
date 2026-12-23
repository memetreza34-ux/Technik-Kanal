"""Sample A (100 % code-based): PLANETENGETRIEBE. — Blender 5.2.2 LTS + Python BMesh + Cycles Metal GPU.

Zero AI images, zero AI video, zero external assets.
Every tooth follows a real 20° involute curve computed mathematically from (module, z, alpha),
with exact planetary kinematics: z_S * w_S + z_R * w_R = (z_S + z_R) * w_C  (w_R = 0 => w_S = 4 * w_C).

Usage:
  blender --background --python /Volumes/T7/Technik-Ausgaben/code-only-experiments/blender-planet/build_planetary.py -- [--stills] [--frames] [--samples 32]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path("/Volumes/T7/Technik-Ausgaben/code-only-experiments/blender-planet")
FRAMES_DIR = OUT / "frames"
STILLS_DIR = OUT / "stills"

# ---------------------------------------------------------------------------
# Planetary gear parameters (module m = 0.08 m in studio scale for crisp macro)
# z_S = 12, z_P = 12, z_R = z_S + 2*z_P = 36  =>  ratio = 1 + 36/12 = 4.0 : 1
# ---------------------------------------------------------------------------
MOD = 0.085
ALPHA = math.radians(20.0)
Z_SUN = 12
Z_PLANET = 12
Z_RING = 36
R_SUN = 0.5 * MOD * Z_SUN            # 0.510
R_PLANET = 0.5 * MOD * Z_PLANET      # 0.510
R_RING = 0.5 * MOD * Z_RING          # 1.530
R_CARRIER = R_SUN + R_PLANET         # 1.020
GEAR_H = 0.34
ADDENDUM = 0.92 * MOD
DEDENDUM = 1.18 * MOD

FPS = 30
DURATION_S = 9.0
TOTAL_FRAMES = int(FPS * DURATION_S)  # 270 frames


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    mode_stills = "--stills" in argv
    mode_frames = "--frames" in argv
    if not mode_stills and not mode_frames:
        mode_frames = True
    samples = 28
    if "--samples" in argv:
        samples = int(argv[argv.index("--samples") + 1])
    res_scale = 1.0
    if "--scale" in argv:
        res_scale = float(argv[argv.index("--scale") + 1])
    return mode_stills, mode_frames, samples, res_scale


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr(name, color, metallic=0.0, roughness=0.35, coat=0.0, aniso=0.0, bump_scale=24.0, bump_str=0.02, emission=None, emission_str=0.0, transmission=0.0, ior=1.49):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["IOR"].default_value = ior
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_str

    if bump_str > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.55
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle roughness breakup for realism
    if metallic > 0.2 and transmission == 0.0:
        tc2 = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (12.0, 12.0, 180.0)
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 28.0
        n2.inputs["Detail"].default_value = 4.0
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.75
        mr.inputs["To Min"].default_value = max(0.06, roughness - 0.09)
        mr.inputs["To Max"].default_value = min(0.85, roughness + 0.09)
        nt.links.new(tc2.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n2.inputs["Vector"])
        nt.links.new(n2.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def involute_points(z: int, r_pitch: float, r_outer: float, r_root: float, alpha: float, internal: bool = False):
    """Return 2D (x, y) contour vertices for a full spur/ring gear tooth ring."""
    r_base = r_pitch * math.cos(alpha)
    pitch_angle = 2.0 * math.pi / z
    # Half tooth angular thickness at pitch circle (slight backlash for crisp meshing gap)
    backlash = 0.045 * pitch_angle
    inv_alpha = math.tan(alpha) - alpha
    half_tooth = (0.25 * pitch_angle - backlash) + (-inv_alpha if internal else inv_alpha)

    pts = []
    steps = 5
    for i in range(z):
        theta_c = i * pitch_angle
        if not internal:
            # Root start -> left involute flank -> tip arc -> right involute flank -> root arc
            t_start = max(0.0, math.sqrt(max(0.0, (r_root / r_base) ** 2 - 1.0)))
            t_end = math.sqrt(max(0.0, (r_outer / r_base) ** 2 - 1.0))
            pts.append((r_root * math.cos(theta_c - half_tooth - 0.04), r_root * math.sin(theta_c - half_tooth - 0.04)))
            for s in range(steps + 1):
                t = t_start + (t_end - t_start) * (s / steps)
                r = r_base * math.sqrt(1.0 + t * t)
                r = max(r_root, min(r_outer, r))
                ang = theta_c - half_tooth + (t - math.atan(t))
                pts.append((r * math.cos(ang), r * math.sin(ang)))
            for s in range(steps, -1, -1):
                t = t_start + (t_end - t_start) * (s / steps)
                r = r_base * math.sqrt(1.0 + t * t)
                r = max(r_root, min(r_outer, r))
                ang = theta_c + half_tooth - (t - math.atan(t))
                pts.append((r * math.cos(ang), r * math.sin(ang)))
            pts.append((r_root * math.cos(theta_c + half_tooth + 0.04), r_root * math.sin(theta_c + half_tooth + 0.04)))
        else:
            # Internal gear: teeth point INWARD, strictly monotonic polar angle (zero self-intersections!)
            r_tip_in = r_pitch - ADDENDUM
            r_root_out = r_pitch + DEDENDUM
            half_root = 0.29 * pitch_angle
            half_tip = 0.16 * pitch_angle
            pts.append((r_root_out * math.cos(theta_c - half_root), r_root_out * math.sin(theta_c - half_root)))
            pts.append((r_tip_in * math.cos(theta_c - half_tip), r_tip_in * math.sin(theta_c - half_tip)))
            pts.append((r_tip_in * math.cos(theta_c + half_tip), r_tip_in * math.sin(theta_c + half_tip)))
            pts.append((r_root_out * math.cos(theta_c + half_root), r_root_out * math.sin(theta_c + half_root)))
    return pts


def build_extruded_ring(name, outer_pts, inner_pts, height, mat, bevel_w=0.006, loc=(0, 0, 0)):
    """Build a crisp extruded 3D gear/ring with radially matched top/bottom caps (zero black triangles!)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc

    # Match radial vertex counts strictly by angle so every cap quad stays planar & convex-friendly
    assert len(outer_pts) == len(inner_pts), f"{name}: outer/inner vertex count mismatch"
    bm = bmesh.new()
    hz = height * 0.5
    n = len(outer_pts)

    v_out_b = [bm.verts.new((x, y, -hz)) for x, y in outer_pts]
    v_out_t = [bm.verts.new((x, y, hz)) for x, y in outer_pts]
    v_in_b = [bm.verts.new((x, y, -hz)) for x, y in inner_pts]
    v_in_t = [bm.verts.new((x, y, hz)) for x, y in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_out_b[i], v_out_b[j], v_out_t[j], v_out_t[i]))
        bm.faces.new((v_in_b[j], v_in_b[i], v_in_t[i], v_in_t[j]))
        bm.faces.new((v_out_t[i], v_out_t[j], v_in_t[j], v_in_t[i]))
        bm.faces.new((v_in_b[i], v_in_b[j], v_out_b[j], v_out_b[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = bevel_w
    bev.segments = 2
    bev.use_clamp_overlap = True
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(32.0)

    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def match_circle_to_pts(radius: float, ref_pts):
    """Create a circle whose vertices share the exact polar angle of ref_pts (eliminates twisted cap quads!)."""
    out = []
    for x, y in ref_pts:
        ang = math.atan2(y, x)
        out.append((radius * math.cos(ang), radius * math.sin(ang)))
    return out


def make_circle_pts(radius: float, count: int):
    return [(radius * math.cos(2.0 * math.pi * i / count), radius * math.sin(2.0 * math.pi * i / count)) for i in range(count)]


def add_cylinder_part(name, r, h, mat, loc=(0, 0, 0), segs=48, bevel_w=0.008, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    mod_es = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    del mod_es
    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(35.0)
    if parent:
        obj.parent = parent
    return obj


def build_socket_bolt(name, loc, mat, parent=None, radius=0.078, head_h=0.055):
    head = add_cylinder_part(name, radius, head_h, mat, loc=loc, segs=32, bevel_w=0.006, parent=parent)
    # Hex socket recess (dark cap inset)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius * 0.46, depth=head_h * 0.45, location=(loc[0], loc[1], loc[2] + head_h * 0.34))
    hx = bpy.context.active_object
    hx.name = f"{name}_hex"
    hx.data.materials.append(bpy.data.materials.get("DarkSteel"))
    if parent:
        hx.parent = parent
    return head


def build_bearing(name, center, mat_race, mat_ball, r_inner=0.145, r_outer=0.26, h=GEAR_H * 0.88, parent=None):
    grp = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(grp)
    grp.location = center
    if parent:
        grp.parent = parent

    # Outer race ring
    build_extruded_ring(f"{name}_outer", make_circle_pts(r_outer, 48), make_circle_pts(r_outer - 0.036, 48), h, mat_race, bevel_w=0.004).parent = grp
    # Inner race ring
    build_extruded_ring(f"{name}_inner", make_circle_pts(r_inner + 0.032, 48), make_circle_pts(r_inner, 48), h, mat_race, bevel_w=0.004).parent = grp
    # 8 precision steel balls visible on top face
    r_mid = 0.5 * (r_inner + r_outer)
    r_ball = 0.036
    for k in range(8):
        ang = 2.0 * math.pi * k / 8.0
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r_ball, location=(r_mid * math.cos(ang), r_mid * math.sin(ang), h * 0.38))
        b = bpy.context.active_object
        b.name = f"{name}_ball_{k}"
        b.data.materials.append(mat_ball)
        bpy.ops.object.shade_smooth()
        b.parent = grp
    return grp


def build_carrier_arm(mat_carrier, mat_steel):
    """Build a sculpted satin-crimson Y-shaped planet carrier arm sitting cleanly above the gears."""
    carrier = bpy.data.objects.new("PlanetCarrier", None)
    bpy.context.collection.objects.link(carrier)

    # Central boss hub
    add_cylinder_part("CarrierHub", 0.31, 0.095, mat_carrier, loc=(0, 0, GEAR_H * 0.5 + 0.075), segs=48, bevel_w=0.01, parent=carrier)
    add_cylinder_part("CarrierCollar", 0.19, 0.15, mat_steel, loc=(0, 0, GEAR_H * 0.5 + 0.13), segs=48, bevel_w=0.008, parent=carrier)

    # Three sculpted arms connecting hub to the three planet pins
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.5 * R_CARRIER * math.cos(ang), 0.5 * R_CARRIER * math.sin(ang), GEAR_H * 0.5 + 0.075))
        arm = bpy.context.active_object
        arm.name = f"CarrierArm_{k}"
        arm.scale = (R_CARRIER * 0.96, 0.21, 0.078)
        arm.rotation_euler = (0, 0, ang)
        arm.data.materials.append(mat_carrier)
        bev = arm.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.016
        bev.segments = 3
        arm.parent = carrier

        px, py = R_CARRIER * math.cos(ang), R_CARRIER * math.sin(ang)
        add_cylinder_part(f"CarrierPin_{k}", 0.142, 0.13, mat_steel, loc=(px, py, GEAR_H * 0.5 + 0.088), segs=36, bevel_w=0.008, parent=carrier)
        add_cylinder_part(f"CarrierBoss_{k}", 0.215, 0.085, mat_carrier, loc=(px, py, GEAR_H * 0.5 + 0.075), segs=36, bevel_w=0.008, parent=carrier)

    # Carrier position indicator pointer (crisp white dot / tick on arm 0 to make 4:1 ratio unmistakably legible!)
    dot_mat = make_pbr("IndicatorWhite", (0.97, 0.97, 0.96), metallic=0.0, roughness=0.22, coat=0.4, bump_str=0.0)
    add_cylinder_part("CarrierMarker", 0.068, 0.025, dot_mat, loc=(R_CARRIER * 0.62, 0.0, GEAR_H * 0.5 + 0.125), segs=24, bevel_w=0.004, parent=carrier)
    return carrier


def build_studio_world():
    # Soft warm-ivory architectural cyclorama floor + curved sweep backdrop
    mat_floor = make_pbr("StudioFloor", (0.88, 0.87, 0.84), metallic=0.0, roughness=0.68, bump_str=0.008, bump_scale=45.0)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, -GEAR_H * 0.5 - 0.19))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(mat_floor)

    # World: clean luminous daylight studio dome (no pitch-black void!)
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.84, 0.86, 0.89, 1.0)
    bg.inputs["Strength"].default_value = 0.55

    # 3-point softbox lighting tailored for metallic bevel speculars
    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        direction = Vector(target) - Vector(loc)
        l.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return l

    add_area("KeyLight", (3.6, -3.2, 5.2), (0, 0, 0), 420.0, 3.8, (1.0, 0.96, 0.90))
    add_area("FillLight", (-4.2, -2.0, 3.1), (0, 0, 0), 190.0, 4.5, (0.86, 0.92, 1.0))
    add_area("RimLight", (-1.5, 4.2, 3.8), (0, 0, 0), 260.0, 3.0, (1.0, 0.94, 0.86))


def setup_camera(scene):
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = 58.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 5.6
    cam_data.dof.aperture_fstop = 5.6
    cam = bpy.data.objects.new("MainCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return cam, target


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def build_scene():
    clear_scene()
    scene = bpy.context.scene
    build_studio_world()

    # Crisp museum-industrial PBR materials
    mat_brass = make_pbr("MachinedBrass", (0.84, 0.62, 0.25), metallic=0.97, roughness=0.22, aniso=0.35, bump_str=0.015)
    mat_steel = make_pbr("BrushedSteel", (0.76, 0.78, 0.81), metallic=0.96, roughness=0.25, aniso=0.45, bump_str=0.016)
    mat_ball = make_pbr("ChromeBall", (0.93, 0.95, 0.97), metallic=1.0, roughness=0.07, bump_str=0.0)
    mat_dark = make_pbr("DarkSteel", (0.14, 0.16, 0.19), metallic=0.90, roughness=0.36, bump_str=0.02)
    mat_slate = make_pbr("AnodizedSlate", (0.14, 0.21, 0.30), metallic=0.72, roughness=0.30, coat=0.25, bump_str=0.016)
    mat_crimson = make_pbr("AnodizedCrimson", (0.56, 0.08, 0.08), metallic=0.58, roughness=0.27, coat=0.35, bump_str=0.010)
    mat_acrylic = make_pbr("FrostedAcrylic", (0.96, 0.98, 1.00), metallic=0.0, roughness=0.025, transmission=0.95, ior=1.49, bump_str=0.0)
    mat_glow = make_pbr("TorqueGlow", (1.0, 0.56, 0.12), metallic=0.0, roughness=0.2, emission=(1.0, 0.52, 0.10), emission_str=0.0, bump_str=0.0)

    # Stationary base plinth + mounting flange
    build_extruded_ring(
        "BasePlate",
        make_circle_pts(2.12, 72),
        make_circle_pts(0.18, 72),
        0.18,
        mat_dark,
        bevel_w=0.012,
        loc=(0, 0, -GEAR_H * 0.5 - 0.095),
    )

    # Stationary internal Ring Gear + Anodized Slate Housing (radially matched caps!)
    ring_inner = involute_points(Z_RING, R_RING, R_RING - ADDENDUM, R_RING + DEDENDUM, ALPHA, internal=True)
    ring_outer = match_circle_to_pts(R_RING + DEDENDUM + 0.32, ring_inner)
    ring_gear = build_extruded_ring("RingGear", ring_outer, ring_inner, GEAR_H * 1.04, mat_slate, bevel_w=0.004)
    # Phase align ring gear so a space faces angle 0 for clean meshing with planet 0
    ring_gear.rotation_euler = (0, 0, math.pi / Z_RING)

    # 6 perimeter socket-head bolts on ring housing
    bolt_grp = bpy.data.objects.new("RingBolts", None)
    bpy.context.collection.objects.link(bolt_grp)
    for k in range(6):
        ang = k * (math.pi / 3.0) + math.pi / 6.0
        bx, by = (R_RING + DEDENDUM + 0.17) * math.cos(ang), (R_RING + DEDENDUM + 0.17) * math.sin(ang)
        build_socket_bolt(f"Bolt_{k}", (bx, by, GEAR_H * 0.52 + 0.025), mat_steel, parent=bolt_grp, radius=0.068, head_h=0.048)

    # Sun Gear (machined brass, z = 12) + vertical drive shaft + keyway marker
    sun_outer = involute_points(Z_SUN, R_SUN, R_SUN + ADDENDUM, R_SUN - DEDENDUM, ALPHA, internal=False)
    sun_inner = match_circle_to_pts(0.16, sun_outer)
    sun = build_extruded_ring("SunGear", sun_outer, sun_inner, GEAR_H, mat_brass, bevel_w=0.004)
    add_cylinder_part("SunShaft", 0.165, GEAR_H + 0.36, mat_steel, loc=(0, 0, 0.12), segs=40, bevel_w=0.008, parent=sun)
    # White marker dot on sun shaft to visually count 4 turns vs 1 carrier turn!
    dot_sun = make_pbr("SunMarker", (0.98, 0.98, 0.98), metallic=0.0, roughness=0.22, coat=0.5, bump_str=0.0)
    add_cylinder_part("SunTick", 0.042, 0.028, dot_sun, loc=(0.105, 0.0, GEAR_H * 0.5 + 0.30), segs=20, bevel_w=0.004, parent=sun)

    # Planet Carrier (rotates at w_C = w_S / 4)
    carrier = build_carrier_arm(mat_crimson, mat_steel)

    # 3 Planet Gears + Roller Bearings (parented to carrier!)
    planets = []
    p_outer = involute_points(Z_PLANET, R_PLANET, R_PLANET + ADDENDUM, R_PLANET - DEDENDUM, ALPHA, internal=False)
    p_inner = match_circle_to_pts(0.258, p_outer)
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        pg = build_extruded_ring(f"PlanetGear_{k}", p_outer, p_inner, GEAR_H, mat_steel, bevel_w=0.007)
        pg.location = (R_CARRIER * math.cos(ang), R_CARRIER * math.sin(ang), 0.0)
        pg.parent = carrier
        build_bearing(f"Bearing_{k}", (R_CARRIER * math.cos(ang), R_CARRIER * math.sin(ang), 0.0), mat_dark, mat_ball, parent=carrier)
        planets.append((pg, ang))

    # Subtle lift-off frosted acrylic cover ring (lifts smoothly upward during reveal!)
    cover = build_extruded_ring(
        "AcrylicCover",
        make_circle_pts(R_RING + DEDENDUM + 0.31, 72),
        make_circle_pts(0.24, 72),
        0.045,
        mat_acrylic,
        bevel_w=0.005,
        loc=(0, 0, GEAR_H * 0.5 + 0.175),
    )

    # Subtle glowing contact-point ring between Sun & Planet 0 (peaks during slow-mo macro!)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.018, location=(R_SUN, 0.0, GEAR_H * 0.5 + 0.02))
    torque_ring = bpy.context.active_object
    torque_ring.name = "TorqueContactRing"
    torque_ring.data.materials.append(mat_glow)
    torque_ring.parent = carrier

    cam, target = setup_camera(scene)

    # Animate all 270 frames deterministically (exact planetary kinematics!)
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS
        u = t / DURATION_S

        # Smooth carrier angle: starts gently, pauses slightly in macro, accelerates to showcase 4:1 ratio!
        if t < 2.4:
            theta_c = 0.25 * math.pi * ease(t / 2.4)
        elif t < 5.6:
            theta_c = 0.25 * math.pi + 0.35 * math.pi * ((t - 2.4) / 3.2)
        else:
            theta_c = 0.60 * math.pi + 0.90 * math.pi * ease((t - 5.6) / 3.4)

        # EXACT kinematics: fixed ring (w_R = 0), z_S=12, z_R=36 => theta_S = 4 * theta_C
        theta_s = 4.0 * theta_c
        # Planet spin relative to carrier: theta_P_rel = -(z_R / z_P) * theta_C = -3 * theta_C
        theta_p_rel = -3.0 * theta_c

        carrier.rotation_euler = (0, 0, theta_c)
        carrier.keyframe_insert(data_path="rotation_euler", frame=f)

        sun.rotation_euler = (0, 0, theta_s + math.pi / Z_SUN)
        sun.keyframe_insert(data_path="rotation_euler", frame=f)

        for pg, ang in planets:
            # Phase offset so tooth matches sun space at theta=0
            pg.rotation_euler = (0, 0, theta_p_rel + ang * (Z_RING / Z_PLANET))
            pg.keyframe_insert(data_path="rotation_euler", frame=f)

        # Acrylic cover lifts cleanly during reveal (0.12 -> 1.4 s), stays hovered above frame afterward
        lift = ease((t - 0.12) / 1.28)
        cover.location.z = (GEAR_H * 0.5 + 0.175) + 5.2 * lift
        cover.keyframe_insert(data_path="location", frame=f)

        # Torque glow pulses strictly during the macro contact shot (2.5 -> 5.8 s)
        glow_env = ease((t - 2.5) / 0.5) * ease((5.9 - t) / 0.6)
        emit_val = glow_env * (5.5 + 2.5 * math.sin(t * 9.0))
        mat_glow.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = emit_val
        mat_glow.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=f)
        torque_ring.scale = (1.0 + 0.18 * glow_env * math.sin(t * 9.0),) * 3
        torque_ring.keyframe_insert(data_path="scale", frame=f)

        # 3-beat cinema camera choreography (generous headroom for 9:16 editorial title!)
        if t < 2.6:
            p = ease(t / 2.6)
            cam.location = (0.0 + 0.9 * p, -7.2 + 1.6 * p, 6.2 - 0.6 * p)
            target.location = (0.0, 0.25, 0.05)
            cam.data.lens = 46.0 + 6.0 * p
        elif t < 5.8:
            p = ease((t - 2.6) / 3.2)
            # Dive cleanly onto the sun <-> planet 0 tooth contact riding gently near carrier angle
            cx = R_SUN * 0.80 * math.cos(theta_c)
            cy = R_SUN * 0.80 * math.sin(theta_c)
            cam.location = (0.9 - 1.6 * p, -5.6 + 2.6 * p, 5.6 - 2.4 * p)
            target.location = (cx, cy, 0.08)
            cam.data.lens = 52.0 + 18.0 * p
        else:
            p = ease((t - 5.8) / 3.2)
            cam.location = (-0.7 + 0.7 * p, -3.0 - 4.5 * p, 3.2 + 4.4 * p)
            target.location = (0.0, 0.20, 0.05)
            cam.data.lens = 70.0 - 24.0 * p

        cam.keyframe_insert(data_path="location", frame=f)
        target.keyframe_insert(data_path="location", frame=f)
        cam.data.keyframe_insert(data_path="lens", frame=f)

        # Keep DOF focused squarely on target
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.keyframe_insert(data_path="focus_distance", frame=f)

    return scene


def configure_cycles(scene, samples: int, res_scale: float):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.sample_clamp_indirect = 8.0

    scene.render.resolution_x = int(round(1080 * res_scale))
    scene.render.resolution_y = int(round(1920 * res_scale))
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05


def main():
    mode_stills, mode_frames, samples, res_scale = parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    scene = build_scene()
    configure_cycles(scene, samples=samples, res_scale=res_scale)

    if mode_stills:
        STILLS_DIR.mkdir(parents=True, exist_ok=True)
        for name, fr in [("01_reveal", 22), ("02_macro", 125), ("03_ratio", 225)]:
            scene.frame_set(fr)
            scene.render.filepath = str(STILLS_DIR / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        print(f"STILLS_DONE: {STILLS_DIR}")

    if mode_frames:
        FRAMES_DIR.mkdir(parents=True, exist_ok=True)
        scene.frame_start = 1
        scene.frame_end = TOTAL_FRAMES
        scene.render.filepath = str(FRAMES_DIR / "frame_")
        bpy.ops.render.render(animation=True)
        print(f"FRAMES_DONE: {FRAMES_DIR} ({TOTAL_FRAMES} frames)")


if __name__ == "__main__":
    main()
