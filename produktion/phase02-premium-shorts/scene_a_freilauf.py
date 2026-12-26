"""Phase 02 – Konzept A: Fahrrad-Freilauf (3-Klinken / 36-Zahn-Sperrklinkenfreilauf).

100 % codebasiert (Blender 5.2 LTS, Python BMesh, parametrische Profile, Kurven-Extrusionen,
Lathe-Spin-Felge/Reifen, echte gekrümmte Messing-Sperrklinken & Blattfedern).
Keine KI-Bilder, keine KI-Videos, keine Stock-Assets, keine HUD-Oberfläche.

Aufruf:
  blender --background --python produktion/phase02-premium-shorts/scene_a_freilauf.py -- --keyframes
  blender --background --python produktion/phase02-premium-shorts/scene_a_freilauf.py -- --playblast
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = Path("/Volumes/T7/Technik-Ausgaben/phase02-premium-shorts/konzept_a_freilauf")
KF_DIR = OUT / "keyframes"
PB_DIR = OUT / "playblast"

FPS = 30
DUR_S = 13.5
TOTAL_FRAMES = int(FPS * DUR_S)  # 405 frames

# Realistische Fahrrad-Abmessungen (in Metern, Hinterradachse bei (0, 0, R_WHEEL))
R_WHEEL = 0.340        # 28" Laufrad-Radius inkl. Reifen
R_RIM_OUT = 0.312
R_RIM_IN = 0.286
HUB_Y = 0.0            # Fahrzeug-Mittellinie Y=0; Antriebsseite ist -Y (zur Kamera)
DRIVE_Y = -0.048       # Ebene des Freilaufs (zur Kamera hin bei -Y)

Z_RATCHET = 36         # 36-Zahn-Sägezahnring
R_RAT_ROOT = 0.0255    # Außen-Zahngrund des Sägezahnrings
R_RAT_TIP = 0.0226     # Innen-Zahnspitze des Sägezahnrings
R_DRIVER = 0.0208      # Freilaufkörper-Außenradius
RAT_W = 0.015          # Breite der Klinken-Ebene


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    do_kf = "--keyframes" in argv
    do_pb = "--playblast" in argv
    if not do_kf and not do_pb:
        do_kf = True
    samples = 28
    if "--samples" in argv:
        samples = int(argv[argv.index("--samples") + 1])
    return do_kf, do_pb, samples


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ease(u: float) -> float:
    x = max(0.0, min(1.0, u))
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def lerp_v(a, b, u: float):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u))


def make_pbr(name, color, metallic=0.0, roughness=0.35, coat=0.0, aniso=0.0, bump_scale=40.0, bump_str=0.02, noise_rough=0.0):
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
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso

    if bump_str > 0.0 or noise_rough > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 7.0
        n.inputs["Roughness"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if bump_str > 0.0:
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = bump_str
            bmp.inputs["Distance"].default_value = 0.002
            nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        if noise_rough > 0.0:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.25
            mr.inputs["From Max"].default_value = 0.75
            mr.inputs["To Min"].default_value = max(0.05, roughness - noise_rough)
            mr.inputs["To Max"].default_value = min(0.95, roughness + noise_rough)
            nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def extrude_profile_2d(name: str, pts_xz, width_y: float, mat, loc=(0, 0, 0), bevel_w=0.0005, parent=None):
    """Extrude a 2D (x, z) polygon profile along local Y with clean flat faces & crisp bevel."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc

    bm = bmesh.new()
    hy = width_y * 0.5
    v_front = [bm.verts.new((x, -hy, z)) for x, z in pts_xz]
    v_back = [bm.verts.new((x, hy, z)) for x, z in pts_xz]
    n = len(pts_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_front[i], v_front[j], v_back[j], v_back[i]))
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.use_clamp_overlap = True
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)

    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def extrude_annular_profile_xz(name: str, outer_xz, inner_xz, width_y: float, mat, loc=(0, 0, 0), bevel_w=0.0004, parent=None):
    """Extrude an annular ring (radially matched outer/inner contours in XZ) along Y (zero Z-fighting!)."""
    assert len(outer_xz) == len(inner_xz)
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc

    bm = bmesh.new()
    hy = width_y * 0.5
    n = len(outer_xz)
    vo_f = [bm.verts.new((x, -hy, z)) for x, z in outer_xz]
    vo_b = [bm.verts.new((x, hy, z)) for x, z in outer_xz]
    vi_f = [bm.verts.new((x, -hy, z)) for x, z in inner_xz]
    vi_b = [bm.verts.new((x, hy, z)) for x, z in inner_xz]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo_f[i], vo_f[j], vo_b[j], vo_b[i]))
        bm.faces.new((vi_b[i], vi_b[j], vi_f[j], vi_f[i]))
        bm.faces.new((vo_f[i], vo_f[j], vi_f[j], vi_f[i]))
        bm.faces.new((vi_b[i], vi_b[j], vo_b[j], vo_b[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.use_clamp_overlap = True
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(34.0)

    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def match_circle_xz(radius: float, ref_xz):
    return [(radius * math.cos(math.atan2(z, x)), radius * math.sin(math.atan2(z, x))) for x, z in ref_xz]


def add_tube_curve(name: str, pts, radius: float, mat, bevel_res=10, parent=None):
    """Smooth parametric 3D bicycle frame tube via NURBS/Poly curve with bevel."""
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = bevel_res
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    obj = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_lathe_wheel_ring(name: str, profile_ry, mat, segs=72, parent=None):
    """Lathe-spin a 2D (radius, y_offset) cross-section around the Y axis to build real rim & tire."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    rings = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm.verts.new((r * ca, y, r * sa)) for r, y in profile_ry]
        rings.append(ring)

    m = len(profile_ry)
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new((rings[i][k], rings[j][k], rings[j][kn], rings[i][kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def build_sawtooth_ratchet_ring(name: str, mat, parent=None):
    """Build exact 36-tooth asymmetric sawtooth ratchet ring (steep drive wall + gentle ramp)."""
    pitch = 2.0 * math.pi / Z_RATCHET
    inner_xz = []
    # Strictly monotonic polar angle around the 360° circle!
    for i in range(Z_RATCHET):
        a0 = i * pitch
        # Steep engagement wall at a0 -> tip at a0 + 0.14*pitch -> gentle ramp back to root at a0 + 0.90*pitch
        pts_a = [
            (R_RAT_ROOT, a0 + 0.02 * pitch),
            (R_RAT_TIP, a0 + 0.12 * pitch),
            (R_RAT_TIP + 0.0005, a0 + 0.24 * pitch),
            (R_RAT_ROOT, a0 + 0.92 * pitch),
        ]
        for r, a in pts_a:
            inner_xz.append((r * math.cos(a), r * math.sin(a)))
    outer_xz = match_circle_xz(R_RAT_ROOT + 0.0055, inner_xz)
    return extrude_annular_profile_xz(name, outer_xz, inner_xz, RAT_W, mat, loc=(0, DRIVE_Y, 0), bevel_w=0.00025, parent=parent)


def build_curved_pawl(name: str, mat_brass, mat_spring, parent=None):
    """Build a real curved teardrop ratchet pawl pivoting around local (0, 0, 0) + curved leaf spring."""
    # Local coordinates: pivot center at (0,0), engagement tip extends along +X/+Z curve
    pawl_pts = [
        (-0.0026, -0.0018),
        (-0.0012, -0.0026),
        (0.0018, -0.0021),
        (0.0054, -0.0011),
        (0.0086, 0.0003),
        (0.0096, 0.0017),   # Sharp engagement tip!
        (0.0082, 0.0031),   # Steep contact face
        (0.0044, 0.0028),
        (0.0008, 0.0024),
        (-0.0020, 0.0015),
        (-0.0028, 0.0000),
    ]
    pawl = extrude_profile_2d(name, pawl_pts, RAT_W * 0.78, mat_brass, loc=(0, 0, 0), bevel_w=0.00028, parent=parent)

    # Curved steel leaf spring tucked cleanly beneath the pawl
    spring_pts = [
        (0.0005, -0.0028),
        (0.0042, -0.0024),
        (0.0074, -0.0012),
        (0.0072, -0.0020),
        (0.0038, -0.0032),
        (0.0002, -0.0035),
    ]
    extrude_profile_2d(f"{name}_spring", spring_pts, RAT_W * 0.55, mat_spring, loc=(0, 0, 0), bevel_w=0.0001, parent=pawl)
    return pawl


def build_sprocket_gear(name: str, z: int, r_pitch: float, width_y: float, r_bore: float, mat, loc=(0, 0, 0), parent=None):
    """Build a real machined bicycle cassette sprocket / chainring with curved tooth valleys."""
    pitch = 2.0 * math.pi / z
    r_tip = r_pitch + 0.0028
    r_root = r_pitch - 0.0024
    outer = []
    for i in range(z):
        a = i * pitch
        outer.append((r_root * math.cos(a + 0.05 * pitch), r_root * math.sin(a + 0.05 * pitch)))
        outer.append((r_tip * math.cos(a + 0.30 * pitch), r_tip * math.sin(a + 0.30 * pitch)))
        outer.append((r_tip * math.cos(a + 0.50 * pitch), r_tip * math.sin(a + 0.50 * pitch)))
        outer.append((r_root * math.cos(a + 0.75 * pitch), r_root * math.sin(a + 0.75 * pitch)))
    inner = match_circle_xz(r_bore, outer)
    return extrude_annular_profile_xz(name, outer, inner, width_y, mat, loc=loc, bevel_w=0.0003, parent=parent)


def build_environment(mats):
    """Warm sunlit urban park bike path (asphalt + sandstone curb + warm garden wall + dappled sun)."""
    env = bpy.data.objects.new("ParkEnvironment", None)
    bpy.context.collection.objects.link(env)

    # Fine-grain asphalt bike path (z = 0)
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 1.5, 0.0))
    road = bpy.context.active_object
    road.name = "BikePathAsphalt"
    road.data.materials.append(mats["asphalt"])
    road.parent = env

    # Crisp painted bike-lane edge line
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.72, 0.001))
    stripe = bpy.context.active_object
    stripe.scale = (16.0, 0.065, 1.0)
    stripe.data.materials.append(mats["paint_white"])
    stripe.parent = env

    # Architectural sandstone curb along far side of path
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.12, 0.065))
    curb = bpy.context.active_object
    curb.scale = (16.0, 0.18, 0.13)
    bev = curb.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.015
    bev.segments = 3
    curb.data.materials.append(mats["sandstone"])
    curb.parent = env

    # Warm sunlit sandstone/plaster park wall in soft background bokeh
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.35, 0.95))
    wall = bpy.context.active_object
    wall.scale = (18.0, 0.25, 1.9)
    wall.data.materials.append(mats["warm_wall"])
    wall.parent = env

    # Subtle tree-leaf shadow gobo high up to create warm dappled sunlight on the bike path
    for k, (gx, gy, gz, rx) in enumerate([(-1.2, -1.6, 3.4, 0.65), (0.9, -1.8, 3.8, 0.8), (2.4, -1.5, 3.2, 0.7)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rx, location=(gx, gy, gz))
        gobo = bpy.context.active_object
        gobo.name = f"TreeGobo_{k}"
        gobo.scale = (1.4, 0.4, 0.2)
        gobo.visible_camera = False
        gobo.data.materials.append(mats["asphalt"])
        gobo.parent = env

    # Warm afternoon sky dome
    world = bpy.data.worlds.new("AfternoonWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.76, 0.84, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.72

    # Golden late-afternoon sun
    bpy.ops.object.light_add(type="SUN", location=(-2.5, -3.5, 4.0))
    sun = bpy.context.active_object
    sun.name = "AfternoonSun"
    sun.data.energy = 4.6
    sun.data.angle = math.radians(1.8)
    sun.data.color = (1.0, 0.91, 0.78)
    sun.rotation_euler = (math.radians(52), math.radians(-16), math.radians(-32))

    # Soft studio-grade fill & rim specifically revealing the hub brass pawls in macro!
    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return l

    add_area("HubKey", (0.18, -0.55, R_WHEEL + 0.25), (0, DRIVE_Y, R_WHEEL), 14.0, 0.42, (1.0, 0.96, 0.90))
    add_area("HubRim", (-0.30, -0.20, R_WHEEL + 0.35), (0, DRIVE_Y, R_WHEEL), 9.0, 0.35, (0.84, 0.92, 1.0))
    return env


def build_bicycle(mats):
    bike = bpy.data.objects.new("BicycleRoot", None)
    bpy.context.collection.objects.link(bike)
    bike.location = (0.0, 0.0, R_WHEEL)

    # --- 1. FRAME REAR TRIANGLE (curved tapered tubes in matte British Racing Green) ---
    frame = bpy.data.objects.new("BikeFrame", None)
    bpy.context.collection.objects.link(frame)
    frame.parent = bike

    bb_pos = Vector((-0.43, 0.0, -0.055))   # Bottom bracket (crank center)
    seat_top = Vector((-0.56, 0.0, 0.44))   # Seat cluster

    # Drive-side frame stays & dropout live in a cutaway group so they glide cleanly out of the macro view!
    frame_cutaway = bpy.data.objects.new("DriveSideCutaway", None)
    bpy.context.collection.objects.link(frame_cutaway)
    frame_cutaway.parent = frame

    # Chainstays (left & right curving around rear tire)
    for side in (-1, 1):
        par = frame_cutaway if side == -1 else frame
        add_tube_curve(
            f"Chainstay_{side}",
            [
                (0.0, side * 0.068, 0.0),
                (-0.14, side * 0.062, -0.022),
                (-0.30, side * 0.044, -0.042),
                (bb_pos.x, side * 0.022, bb_pos.z),
            ],
            0.0115,
            mats["frame_green"],
            parent=par,
        )
        add_tube_curve(
            f"Seatstay_{side}",
            [
                (0.0, side * 0.068, 0.014),
                (-0.18, side * 0.055, 0.16),
                (-0.38, side * 0.032, 0.31),
                (seat_top.x, side * 0.016, seat_top.z),
            ],
            0.0088,
            mats["frame_green"],
            parent=par,
        )
    # Seat tube + partial top/down tubes for full bicycle silhouette
    add_tube_curve("SeatTube", [(bb_pos.x, 0.0, bb_pos.z), (seat_top.x, 0.0, seat_top.z), (-0.61, 0.0, 0.58)], 0.0165, mats["frame_green"], parent=frame)
    add_tube_curve("DownTube", [(bb_pos.x, 0.0, bb_pos.z), (-0.82, 0.0, 0.25)], 0.019, mats["frame_green"], parent=frame)
    add_tube_curve("TopTube", [(seat_top.x, 0.0, seat_top.z), (-0.90, 0.0, 0.45)], 0.0155, mats["frame_green"], parent=frame)

    # Rear CNC dropout plates (left fixed, right glides out with cutaway!)
    drop_pts = [(-0.020, -0.014), (0.018, -0.014), (0.022, 0.006), (0.012, 0.022), (-0.014, 0.020)]
    extrude_profile_2d("Dropout_L", drop_pts, 0.007, mats["alu_brushed"], loc=(0.0, 0.068, 0.0), bevel_w=0.001, parent=frame)
    extrude_profile_2d("Dropout_R", drop_pts, 0.007, mats["alu_brushed"], loc=(0.0, -0.068, 0.0), bevel_w=0.001, parent=frame_cutaway)

    # Stationary steel axle through hub center (trimmed to DRIVE_Y so it never pokes into macro!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.006, depth=0.115, location=(0.0, 0.012, 0.0), rotation=(math.pi / 2, 0, 0))
    axle = bpy.context.active_object
    axle.name = "RearAxle"
    axle.data.materials.append(mats["steel_dark"])
    axle.parent = frame

    # --- 2. REAR WHEEL + HUB SHELL + 36-TOOTH RATCHET RING (rotates with wheel!) ---
    wheel = bpy.data.objects.new("RearWheel", None)
    bpy.context.collection.objects.link(wheel)
    wheel.parent = bike

    # Lathe-spun deep-section aero aluminum rim
    rim_prof = [
        (R_RIM_IN, -0.006), (R_RIM_IN + 0.005, -0.011), (R_RIM_OUT, -0.012),
        (R_RIM_OUT, 0.012), (R_RIM_IN + 0.005, 0.011), (R_RIM_IN, 0.006),
    ]
    build_lathe_wheel_ring("AeroRim", rim_prof, mats["rim_dark"], segs=72, parent=wheel)

    # Lathe-spun pneumatic bicycle tire (organic rounded profile!)
    tire_prof = []
    for k in range(16):
        a = -math.pi * 0.65 + (2.30 * math.pi) * (k / 15.0)
        tr = R_RIM_OUT + 0.014 + 0.0155 * math.sin(a)
        ty = 0.0155 * math.cos(a)
        tire_prof.append((tr, ty))
    build_lathe_wheel_ring("RoadTire", tire_prof, mats["rubber"], segs=72, parent=wheel)

    # 24 crossed steel spokes (12 per flange)
    for side in (-1, 1):
        fy = side * 0.032
        for k in range(12):
            a1 = 2.0 * math.pi * k / 12.0 + (0.12 if side > 0 else 0.0)
            a2 = a1 + (0.38 if k % 2 == 0 else -0.38)
            p0 = (0.030 * math.cos(a1), fy, 0.030 * math.sin(a1))
            p1 = (R_RIM_IN * math.cos(a2), side * 0.003, R_RIM_IN * math.sin(a2))
            add_tube_curve(f"Spoke_{side}_{k}", [p0, p1], 0.0012, mats["spoke_steel"], bevel_res=4, parent=wheel)

    # Rear hub body (non-drive side stays solid; drive-side flange reveals the ratchet ring!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.022, depth=0.062, location=(0.0, 0.010, 0.0), rotation=(math.pi / 2, 0, 0))
    hub_core = bpy.context.active_object
    hub_core.name = "HubShellMain"
    hub_core.data.materials.append(mats["hub_anodized"])
    bpy.ops.object.shade_smooth()
    hub_core.parent = wheel

    # Left spoke flange
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.033, depth=0.006, location=(0.0, 0.034, 0.0), rotation=(math.pi / 2, 0, 0))
    fl_l = bpy.context.active_object
    fl_l.data.materials.append(mats["hub_anodized"])
    fl_l.parent = wheel

    # Right spoke flange (open ring surrounding the 36-tooth ratchet ring!)
    fl_r_out = [(0.034 * math.cos(2 * math.pi * i / 48), 0.034 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    fl_r_in = match_circle_xz(R_RAT_ROOT + 0.005, fl_r_out)
    extrude_annular_profile_xz("HubFlangeRight", fl_r_out, fl_r_in, 0.007, mats["hub_anodized"], loc=(0, DRIVE_Y + 0.012, 0), bevel_w=0.0006, parent=wheel)

    # THE HERO 36-TOOTH RATCHET RING (mounted rigidly inside the rear hub shell!)
    build_sawtooth_ratchet_ring("RatchetRing36", mats["ratchet_steel"], parent=wheel)

    # --- 3. FREEHUB DRIVER + 3 CURVED BRASS PAWLS (rotates with pedals/cassette!) ---
    driver = bpy.data.objects.new("FreehubDriver", None)
    bpy.context.collection.objects.link(driver)
    driver.parent = bike

    # Driver core cylinder with machined recesses
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=R_DRIVER - 0.0022, depth=RAT_W * 1.1, location=(0.0, DRIVE_Y, 0.0), rotation=(math.pi / 2, 0, 0))
    drv_core = bpy.context.active_object
    drv_core.name = "DriverCore"
    drv_core.data.materials.append(mats["alu_brushed"])
    bpy.ops.object.shade_smooth()
    drv_core.parent = driver

    # 3 real curved brass pawls spaced at 120° around the driver!
    pawls = []
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0) + 0.35
        pivot_r = R_DRIVER - 0.0038
        piv = bpy.data.objects.new(f"PawlPivot_{k}", None)
        bpy.context.collection.objects.link(piv)
        piv.location = (pivot_r * math.cos(ang), DRIVE_Y, pivot_r * math.sin(ang))
        piv.parent = driver
        pawl_obj = build_curved_pawl(f"BrassPawl_{k}", mats["brass_pawl"], mats["spring_steel"], parent=piv)
        # Pivot pin boss
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.0018, depth=RAT_W * 0.92, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        pin = bpy.context.active_object
        pin.data.materials.append(mats["steel_dark"])
        pin.parent = piv
        pawls.append((piv, ang, pawl_obj))

    # --- 4. REMOVABLE CASSETTE + OUTER END-CAP (slides axially away along -Y to reveal pawls!) ---
    cassette = bpy.data.objects.new("CassetteRevealGroup", None)
    bpy.context.collection.objects.link(cassette)
    cassette.parent = driver

    cog_specs = [(24, 0.050, -0.006), (20, 0.042, -0.012), (17, 0.036, -0.018), (14, 0.030, -0.024)]
    for idx, (zt, rp, dy) in enumerate(cog_specs):
        build_sprocket_gear(f"CassetteCog_{idx}", zt, rp, 0.0026, 0.014, mats["cassette_steel"], loc=(0.0, DRIVE_Y + dy, 0.0), parent=cassette)

    # Lockring cap
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.016, depth=0.005, location=(0.0, DRIVE_Y - 0.028, 0.0), rotation=(math.pi / 2, 0, 0))
    lockring = bpy.context.active_object
    lockring.data.materials.append(mats["hub_anodized"])
    lockring.parent = cassette

    # --- 5. CRANKSET, PEDAL & ARTICULATED ROLLER CHAIN ---
    crank = bpy.data.objects.new("Crankset", None)
    bpy.context.collection.objects.link(crank)
    crank.location = (bb_pos.x, DRIVE_Y - 0.012, bb_pos.z)
    crank.parent = bike

    build_sprocket_gear("FrontChainring", 38, 0.078, 0.0035, 0.026, mats["cassette_steel"], loc=(0, 0, 0), parent=crank)
    # Sculpted curved crank arm
    arm_pts = [(-0.016, -0.014), (0.165, -0.010), (0.172, 0.0), (0.165, 0.010), (-0.016, 0.014)]
    extrude_profile_2d("CrankArm", arm_pts, 0.012, mats["alu_brushed"], loc=(0, -0.012, 0), bevel_w=0.002, parent=crank)
    # Platform pedal
    ped_pts = [(-0.042, -0.009), (0.042, -0.009), (0.046, 0.0), (0.042, 0.009), (-0.042, 0.009), (-0.046, 0.0)]
    extrude_profile_2d("PedalBody", ped_pts, 0.068, mats["steel_dark"], loc=(0.165, -0.052, 0), bevel_w=0.0018, parent=crank)

    # Chain top & bottom runs (stays visually taut between chainring and cassette!)
    add_tube_curve("ChainTop", [(bb_pos.x, DRIVE_Y - 0.012, bb_pos.z + 0.076), (0.0, DRIVE_Y - 0.012, 0.041)], 0.0042, mats["chain_steel"], bevel_res=6, parent=bike)
    add_tube_curve("ChainBot", [(bb_pos.x, DRIVE_Y - 0.012, bb_pos.z - 0.076), (0.0, DRIVE_Y - 0.012, -0.041)], 0.0042, mats["chain_steel"], bevel_res=6, parent=bike)

    return bike, wheel, driver, pawls, cassette, crank, frame_cutaway


def setup_camera(scene):
    cd = bpy.data.cameras.new("MainCam")
    cd.lens = 40.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("MainCam", cd)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return cam, target


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    mats = {
        "asphalt": make_pbr("Asphalt", (0.08, 0.085, 0.095), metallic=0.0, roughness=0.84, bump_scale=180.0, bump_str=0.11, noise_rough=0.10),
        "paint_white": make_pbr("PaintWhite", (0.86, 0.85, 0.82), metallic=0.0, roughness=0.72, bump_scale=90.0, bump_str=0.04),
        "sandstone": make_pbr("Sandstone", (0.64, 0.56, 0.46), metallic=0.0, roughness=0.78, bump_scale=55.0, bump_str=0.06),
        "warm_wall": make_pbr("WarmWall", (0.72, 0.66, 0.58), metallic=0.0, roughness=0.80, bump_scale=28.0, bump_str=0.04),
        "frame_green": make_pbr("FrameGreen", (0.03, 0.16, 0.09), metallic=0.45, roughness=0.22, coat=0.65, bump_str=0.005),
        "rubber": make_pbr("TireRubber", (0.025, 0.028, 0.032), metallic=0.0, roughness=0.75, bump_scale=120.0, bump_str=0.06),
        "rim_dark": make_pbr("RimDark", (0.08, 0.09, 0.11), metallic=0.84, roughness=0.26, bump_str=0.01),
        "spoke_steel": make_pbr("SpokeSteel", (0.78, 0.81, 0.85), metallic=0.98, roughness=0.18, bump_str=0.0),
        "hub_anodized": make_pbr("HubAnodized", (0.10, 0.13, 0.18), metallic=0.88, roughness=0.26, coat=0.25, bump_str=0.012),
        "ratchet_steel": make_pbr("RatchetSteel", (0.22, 0.25, 0.30), metallic=0.96, roughness=0.22, aniso=0.35, bump_str=0.014, noise_rough=0.06),
        "alu_brushed": make_pbr("AluBrushed", (0.70, 0.73, 0.77), metallic=0.94, roughness=0.25, aniso=0.4, bump_str=0.014, noise_rough=0.06),
        "cassette_steel": make_pbr("CassetteSteel", (0.66, 0.69, 0.73), metallic=0.96, roughness=0.24, bump_str=0.012),
        "brass_pawl": make_pbr("BrassPawl", (0.90, 0.62, 0.18), metallic=0.98, roughness=0.16, aniso=0.3, bump_str=0.010, noise_rough=0.05),
        "spring_steel": make_pbr("SpringSteel", (0.16, 0.18, 0.22), metallic=0.95, roughness=0.28, bump_str=0.0),
        "steel_dark": make_pbr("SteelDark", (0.12, 0.13, 0.15), metallic=0.92, roughness=0.32, bump_str=0.01),
        "chain_steel": make_pbr("ChainSteel", (0.36, 0.38, 0.42), metallic=0.94, roughness=0.32, bump_str=0.02),
    }

    build_environment(mats)
    bike, wheel, driver, pawls, cassette, crank, frame_cutaway = build_bicycle(mats)
    cam, target = setup_camera(scene)

    # Integrate wheel & driver angles frame-by-frame + record exact click timestamps!
    theta_wheel = 0.0
    theta_driver = 0.0
    dt = 1.0 / FPS
    click_times = []
    prev_tooth_idx = 0
    lock_time = None

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS

        # Angular speeds (rad/s around +Y = forward clockwise from drive-side -Y!)
        if t < 5.0:
            w_wheel = 4.2   # Crisp coasting speed (~0.67 rev/s => 24 clicks/s!)
            w_driver = 0.0  # Pedals stationary!
        elif t < 9.2:
            # Didactic slow-mo during macro so every single pawl snap is crystal clear (~4 clicks/s)
            u_sl = ease((t - 5.0) / 0.5)
            w_wheel = lerp(4.2, 0.72, u_sl)
            w_driver = 0.0
        else:
            # PEDALING ENGAGEMENT! Driver accelerates to lock and drive the rear wheel!
            u_ped = ease((t - 9.2) / 0.85)
            w_wheel = lerp(0.72, 3.6, u_ped)
            w_driver = w_wheel  # Formschlüssig verriegelt!
            if lock_time is None and t >= 9.25:
                lock_time = round(t, 4)

        theta_wheel += w_wheel * dt
        theta_driver += w_driver * dt

        # Subtle forward ground motion for road feel (keep hub near X=0 in macro!)
        wheel.rotation_euler = (0.0, theta_wheel, 0.0)
        wheel.keyframe_insert("rotation_euler", frame=f)

        driver.rotation_euler = (0.0, theta_driver, 0.0)
        driver.keyframe_insert("rotation_euler", frame=f)

        crank.rotation_euler = (0.0, theta_driver * 0.65 - 0.35, 0.0)
        crank.keyframe_insert("rotation_euler", frame=f)

        # EXACT PAWL KINEMATICS: relative tooth phase between ratchet ring & driver!
        rel_angle = theta_wheel - theta_driver
        tooth_pos = (rel_angle * Z_RATCHET) / (2.0 * math.pi)
        tooth_idx = int(math.floor(tooth_pos))
        frac = tooth_pos - tooth_idx  # 0..1 across each tooth!

        if w_driver == 0.0 and tooth_idx > prev_tooth_idx:
            click_times.append(round(t, 4))
        prev_tooth_idx = tooth_idx

        for piv, base_ang, _ in pawls:
            if t < 9.2:
                # Coasting: pawl rides smoothly down ramp (depressed inward) then snaps outward at frac ~ 0.90!
                if frac < 0.86:
                    depress = ease(frac / 0.86)
                else:
                    # Crisp spring snap outward!
                    depress = 1.0 - ease((frac - 0.86) / 0.14)
                pawl_rot_y = -(base_ang + 0.36) + math.radians(17.0 * depress)
            else:
                # Pedaling: locked firmly outward against the steep radial tooth wall (with 0.12 s tiny settle!)
                settle = math.exp(-(t - 9.2) * 16.0) * math.sin((t - 9.2) * 45.0) * 0.06
                pawl_rot_y = -(base_ang + 0.36) - math.radians(2.0) + settle

            piv.rotation_euler = (0.0, pawl_rot_y, 0.0)
            piv.keyframe_insert("rotation_euler", frame=f)

        # Axial cassette & drive-side stay cutaway reveal (slides cleanly out of macro view at 3.2..4.6 s, returns gently in Beat 5!)
        u_rev = ease((t - 3.2) / 1.4) * (1.0 - ease((t - 11.7) / 1.2))
        cassette.location.y = -0.35 * u_rev
        cassette.keyframe_insert("location", frame=f)
        vis_cut = 1.0 - ease((t - 4.1) / 0.35) + ease((t - 11.8) / 0.5)
        vis_cut = max(0.001, min(1.0, vis_cut))
        cassette.scale = (vis_cut,) * 3
        cassette.keyframe_insert("scale", frame=f)
        frame_cutaway.scale = (vis_cut,) * 3
        frame_cutaway.keyframe_insert("scale", frame=f)

        # 5-Beat Cinema Camera Choreography (no aimless orbiting!)
        hub_c = (0.0, DRIVE_Y, R_WHEEL)
        if t < 3.0:
            # Beat 1: Establishing rear triangle, stationary pedal + spinning spoked wheel
            p = ease(t / 3.0)
            cam.location = lerp_v((-0.34, -1.18, 0.44), (-0.22, -1.04, 0.40), p)
            target.location = lerp_v((-0.20, 0.0, 0.36), (-0.12, 0.0, 0.35), p)
            cam.data.lens = lerp(38.0, 44.0, p)
        elif t < 5.2:
            # Beat 2: Purposeful push-in to the rear hub as cassette slides away
            p = ease((t - 3.0) / 2.2)
            cam.location = lerp_v((-0.22, -1.04, 0.40), (0.015, -0.22, R_WHEEL + 0.018), p)
            target.location = lerp_v((-0.12, 0.0, 0.35), hub_c, p)
            cam.data.lens = lerp(44.0, 74.0, p)
        elif t < 9.2:
            # Beat 3: STEADY MACRO on the 36-tooth ring & 3 snapping brass pawls!
            p = ease((t - 5.2) / 4.0)
            cam.location = lerp_v((0.015, -0.22, R_WHEEL + 0.018), (0.008, -0.175, R_WHEEL + 0.008), p)
            target.location = hub_c
            cam.data.lens = lerp(74.0, 82.0, p)
        elif t < 11.6:
            # Beat 4: Engagement lock contrast — slight shift showing solid tooth lock
            p = ease((t - 9.2) / 2.4)
            cam.location = lerp_v((0.008, -0.175, R_WHEEL + 0.008), (-0.06, -0.26, R_WHEEL + 0.025), p)
            target.location = lerp_v(hub_c, (-0.01, DRIVE_Y, R_WHEEL), p)
            cam.data.lens = lerp(82.0, 68.0, p)
        else:
            # Beat 5: Calm pull-back payoff showing pedals + wheel accelerating in unison
            p = ease((t - 11.6) / 1.9)
            cam.location = lerp_v((-0.06, -0.26, R_WHEEL + 0.025), (-0.28, -1.10, 0.42), p)
            target.location = lerp_v((-0.01, DRIVE_Y, R_WHEEL), (-0.18, 0.0, 0.35), p)
            cam.data.lens = lerp(68.0, 42.0, p)

        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)

    # Save exact click timestamps for frame-accurate procedural audio!
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pawl_clicks.json").write_text(
        json.dumps({"dur_s": DUR_S, "fps": FPS, "lock_time": lock_time, "clicks": click_times}, indent=2),
        encoding="utf-8",
    )
    return scene


def setup_render(scene, mode: str, samples: int):
    scene.render.fps = FPS
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.45
    scene.render.image_settings.color_mode = "RGB"

    if mode == "keyframes":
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
        scene.render.resolution_x = 1080
        scene.render.resolution_y = 1920
        scene.render.image_settings.file_format = "PNG"
    else:
        scene.render.engine = "BLENDER_EEVEE"
        scene.eevee.taa_render_samples = 24
        scene.render.resolution_x = 540
        scene.render.resolution_y = 960
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 90


def main():
    do_kf, do_pb, samples = parse_args()
    scene = build_scene()

    if do_kf:
        KF_DIR.mkdir(parents=True, exist_ok=True)
        setup_render(scene, "keyframes", samples)
        picks = [
            ("kf01_establishing", 25),
            ("kf02_hub_approach", 115),
            ("kf03_cutaway_reveal", 150),
            ("kf04_macro_ratchet", 215),
            ("kf05_macro_lock", 305),
            ("kf06_payoff", 385),
        ]
        for name, fr in picks:
            scene.frame_set(fr)
            scene.render.filepath = str(KF_DIR / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        print(f"FREILAUF_KEYFRAMES_DONE: {KF_DIR}")

    if do_pb:
        PB_DIR.mkdir(parents=True, exist_ok=True)
        setup_render(scene, "playblast", samples)
        scene.frame_start = 1
        scene.frame_end = TOTAL_FRAMES
        scene.render.filepath = str(PB_DIR / "frame_")
        bpy.ops.render.render(animation=True)
        print(f"FREILAUF_PLAYBLAST_DONE: {PB_DIR} ({TOTAL_FRAMES} frames)")


if __name__ == "__main__":
    main()
