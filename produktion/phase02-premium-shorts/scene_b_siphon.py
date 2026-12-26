"""Phase 02 – Konzept B: Siphon / Geruchsverschluss im hellen Tageslicht-Bad.

100 % codebasiert (Blender 5.2 LTS, Python BMesh, Lathe-Porzellanbecken,
parametrischer doppelwandiger U-Bogen-Siphon mit animiertem Rohrschnitt,
realistischer Wasserverschluss & Kanalgas-Strömung ohne HUD/Diagramme/Neon).

Aufruf:
  blender --background --python produktion/phase02-premium-shorts/scene_b_siphon.py -- --keyframes
  blender --background --python produktion/phase02-premium-shorts/scene_b_siphon.py -- --playblast
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUT = Path("/Volumes/T7/Technik-Ausgaben/phase02-premium-shorts/konzept_b_siphon")
KF_DIR = OUT / "keyframes"
PB_DIR = OUT / "playblast"

FPS = 30
DUR_S = 13.5
TOTAL_FRAMES = int(FPS * DUR_S)  # 405 frames

# Architektur-Koordinaten (Meter, Wand bei y = 0.24, Kamera bei -Y)
COUNTER_Z = 0.85
SINK_TOP_Z = 0.99
SINK_DRAIN_Z = 0.865
WALL_Y = 0.24
SIPHON_Y = 0.0          # Siphon-Mittelebene parallel zur Wand (in XZ-Ebene sichtbar!)
PIPE_R_OUT = 0.022
PIPE_R_IN = 0.0185
WEIR_Z = 0.625          # Höhe des horizontalen Wandabflusses -> bestimmt exakt den Sperrwasserpegel!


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


def make_pbr(name, color, metallic=0.0, roughness=0.35, coat=0.0, transmission=0.0, ior=1.45, alpha=1.0, bump_scale=30.0, bump_str=0.0, emission=None, em_str=0.0):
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
    bsdf.inputs["Alpha"].default_value = alpha
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and em_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    if bump_str > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 6.0
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.002
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_tile_mat():
    """Architectural matte warm-white bathroom tiles with real procedural mortar grout joints."""
    mat = bpy.data.materials.new("BathroomTile")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 5.2
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = 1.6
    brick.inputs["Row Height"].default_value = 0.72
    brick.inputs["Color1"].default_value = (0.72, 0.70, 0.66, 1.0)
    brick.inputs["Color2"].default_value = (0.67, 0.65, 0.61, 1.0)
    brick.inputs["Mortar"].default_value = (0.42, 0.40, 0.37, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.24
    bsdf.inputs["Coat Weight"].default_value = 0.35

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.18
    bmp.inputs["Distance"].default_value = 0.004
    nt.links.new(brick.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_oak_mat():
    mat = bpy.data.materials.new("OiledOak")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 9.0, 9.0)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4.2
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Distortion"].default_value = 1.2
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.31, 0.19, 0.09, 1.0)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = (0.54, 0.36, 0.19, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.38
    bsdf.inputs["Coat Weight"].default_value = 0.18
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.04
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_lathe_basin(name: str, mat_porcelain, parent=None):
    """Lathe-spun sculpted ceramic vessel sink (organic oval-curved bowl with thin rim!)."""
    # Cross-section (radius, z) from drain hole outward, up outer wall, over smooth lip, down inner bowl!
    prof = [
        (0.024, SINK_DRAIN_Z),
        (0.115, SINK_DRAIN_Z + 0.004),
        (0.175, SINK_DRAIN_Z + 0.026),
        (0.212, SINK_DRAIN_Z + 0.070),
        (0.228, SINK_TOP_Z - 0.008),
        (0.224, SINK_TOP_Z),
        (0.214, SINK_TOP_Z),
        (0.205, SINK_TOP_Z - 0.010),
        (0.190, SINK_DRAIN_Z + 0.072),
        (0.152, SINK_DRAIN_Z + 0.032),
        (0.088, SINK_DRAIN_Z + 0.014),
        (0.026, SINK_DRAIN_Z + 0.009),
    ]
    segs = 72
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        # Subtle oval aspect (wider in X than Y) like a real architectural vessel sink!
        ca, sa = math.cos(a) * 1.18, math.sin(a) * 0.88
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    m = len(prof)
    for i in range(segs):
        j = (i + 1) % segs
        for k in range(m):
            kn = (k + 1) % m
            bm.faces.new((rings[i][k], rings[j][k], rings[j][kn], rings[i][kn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_porcelain)
    if parent:
        obj.parent = parent
    return obj


def siphon_centerline():
    """Smooth parametric 3D centerline points of a real tubular U-bend P-trap siphon in the XZ plane."""
    pts = []
    # 1. Vertical tailpiece down from sink drain (x = 0.0, z = 0.865 -> 0.56)
    for k in range(10):
        z = lerp(0.865, 0.565, k / 9.0)
        pts.append(Vector((0.0, SIPHON_Y, z)))
    # 2. Smooth 180° bottom U-bend (center x = 0.068, z = 0.565, radius = 0.068)
    r_u = 0.068
    for k in range(1, 21):
        a = math.pi + math.pi * (k / 20.0)
        pts.append(Vector((r_u + r_u * math.cos(a), SIPHON_Y, 0.565 + r_u * math.sin(a))))
    # 3. Short rising leg up to 90° elbow (x = 0.136, z = 0.565 -> 0.585)
    pts.append(Vector((2 * r_u, SIPHON_Y, 0.585)))
    # 4. Smooth 90° elbow turning right into horizontal wall drain (center x = 0.176, z = 0.585, r = 0.040)
    r_e = 0.040
    for k in range(1, 13):
        a = math.pi - (math.pi * 0.5) * (k / 12.0)
        pts.append(Vector((2 * r_u + r_e + r_e * math.cos(a), SIPHON_Y, 0.585 + r_e * math.sin(a))))
    # 5. Horizontal wall drain pipe heading right (z = 0.625 = WEIR_Z, x = 0.176 -> 0.34)
    for k in range(1, 8):
        x = lerp(2 * r_u + r_e, 0.35, k / 7.0)
        pts.append(Vector((x, SIPHON_Y, WEIR_Z)))
    return pts


def build_split_pipe_shell(name: str, pts, r_out: float, r_in: float, phi_start: float, phi_end: float, mat, arc_segs=18, parent=None):
    """Build a true double-walled curved cutaway pipe half (with real wall thickness & end-cut faces!)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    n = len(pts)
    outer_rings = []
    inner_rings = []
    for idx in range(n):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
        # Local frame: binormal = +Y (toward wall), normal = in XZ plane perpendicular to tangent
        b_vec = Vector((0.0, 1.0, 0.0))
        n_vec = b_vec.cross(tan).normalized()

        ring_o, ring_i = [], []
        for s in range(arc_segs + 1):
            phi = lerp(phi_start, phi_end, s / arc_segs)
            # phi = 0 => +Y (back), phi = pi => -Y (front camera side)
            radial = b_vec * math.cos(phi) + n_vec * math.sin(phi)
            ring_o.append(bm.verts.new(pts[idx] + radial * r_out))
            ring_i.append(bm.verts.new(pts[idx] + radial * r_in))
        outer_rings.append(ring_o)
        inner_rings.append(ring_i)

    # Outer wall, inner wall, and longitudinal cutaway wall-thickness rims!
    for i in range(n - 1):
        for s in range(arc_segs):
            bm.faces.new((outer_rings[i][s], outer_rings[i + 1][s], outer_rings[i + 1][s + 1], outer_rings[i][s + 1]))
            bm.faces.new((inner_rings[i][s + 1], inner_rings[i + 1][s + 1], inner_rings[i + 1][s], inner_rings[i][s]))
        # Two longitudinal cut-thickness strips (at s=0 and s=arc_segs)
        bm.faces.new((outer_rings[i][0], inner_rings[i][0], inner_rings[i + 1][0], outer_rings[i + 1][0]))
        bm.faces.new((inner_rings[i][arc_segs], outer_rings[i][arc_segs], outer_rings[i + 1][arc_segs], inner_rings[i + 1][arc_segs]))

    # End caps (pipe ends at i=0 and i=n-1)
    for s in range(arc_segs):
        bm.faces.new((outer_rings[0][s], outer_rings[0][s + 1], inner_rings[0][s + 1], inner_rings[0][s]))
        bm.faces.new((inner_rings[-1][s], inner_rings[-1][s + 1], outer_rings[-1][s + 1], outer_rings[-1][s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_trapped_water_volume(name: str, pts, r_water: float, mat_water, parent=None):
    """Build the physically accurate trapped water column filling the U-bend strictly inside pipe walls!"""
    # Filter centerline points strictly inside the lower U-bend up to WEIR_Z - 0.014 (zero poke-through!)
    w_pts = [p.copy() for p in pts if p.z <= WEIR_Z - 0.014 and p.x <= 0.142]

    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    segs = 28
    rings = []
    n = len(w_pts)
    for idx in range(n):
        if idx == 0:
            tan = (w_pts[1] - w_pts[0]).normalized()
        elif idx == n - 1:
            tan = (w_pts[-1] - w_pts[-2]).normalized()
        else:
            tan = (w_pts[idx + 1] - w_pts[idx - 1]).normalized()
        b_vec = Vector((0.0, 1.0, 0.0))
        n_vec = b_vec.cross(tan).normalized()
        ring = []
        for s in range(segs):
            phi = 2.0 * math.pi * s / segs
            # Slightly flattened front face (cutaway plane y = 0.001) so water sits flush with the pipe cut!
            radial = b_vec * math.cos(phi) + n_vec * math.sin(phi)
            pos = w_pts[idx] + radial * r_water
            if pos.y < SIPHON_Y + 0.0005:
                pos.y = SIPHON_Y + 0.0005
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for i in range(n - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat_water)
    if parent:
        obj.parent = parent
    return obj


def add_curve_pipe(name: str, pts, radius: float, mat, parent=None):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 12
    cd.use_fill_caps = True
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def build_bathroom(mats):
    room = bpy.data.objects.new("BathroomWorld", None)
    bpy.context.collection.objects.link(room)

    # Tiled architectural back wall (y = WALL_Y) + side wall + soft floor
    bpy.ops.mesh.primitive_plane_add(size=3.2, location=(0.0, WALL_Y, 1.15), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    wall.name = "TiledWall"
    wall.data.materials.append(mats["tile"])
    wall.parent = room

    bpy.ops.mesh.primitive_plane_add(size=3.2, location=(0.0, -0.4, 0.0))
    fl = bpy.context.active_object
    fl.data.materials.append(mats["floor"])
    fl.parent = room

    # Warm oiled oak vanity countertop (with hole below drain cleanly framing siphon!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.38, 0.02, COUNTER_Z - 0.022))
    c_l = bpy.context.active_object
    c_l.scale = (0.70, 0.46, 0.044)
    c_l.modifiers.new("Bevel", "BEVEL").width = 0.006
    c_l.data.materials.append(mats["oak"])
    c_l.parent = room

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.38, 0.02, COUNTER_Z - 0.022))
    c_r = bpy.context.active_object
    c_r.scale = (0.70, 0.46, 0.044)
    c_r.modifiers.new("Bevel", "BEVEL").width = 0.006
    c_r.data.materials.append(mats["oak"])
    c_r.parent = room

    # Rear & front countertop bridges around drain opening (solid oak slab, zero artificial front slot!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.14, COUNTER_Z - 0.022))
    c_b = bpy.context.active_object
    c_b.scale = (0.14, 0.22, 0.044)
    c_b.data.materials.append(mats["oak"])
    c_b.parent = room

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.11, COUNTER_Z - 0.022))
    c_f = bpy.context.active_object
    c_f.scale = (0.14, 0.20, 0.044)
    c_f.data.materials.append(mats["oak"])
    c_f.parent = room

    # Architectural open-shelf vanity legs (matte sage-grey wood)
    for sx in (-0.64, 0.64):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.02, 0.42))
        leg = bpy.context.active_object
        leg.scale = (0.04, 0.42, 0.84)
        leg.data.materials.append(mats["vanity_sage"])
        leg.parent = room

    # Sculpted lathe-spun porcelain basin!
    build_lathe_basin("PorcelainBasin", mats["porcelain"], parent=room)

    # Chrome drain flange inside basin
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.030, depth=0.008, location=(0.0, 0.0, SINK_DRAIN_Z + 0.009))
    flange = bpy.context.active_object
    flange.data.materials.append(mats["chrome"])
    flange.parent = room

    # Curved gooseneck chrome faucet behind basin!
    faucet_pts = [
        (0.0, 0.165, COUNTER_Z),
        (0.0, 0.165, COUNTER_Z + 0.21),
        (0.0, 0.130, COUNTER_Z + 0.285),
        (0.0, 0.055, COUNTER_Z + 0.295),
        (0.0, 0.008, COUNTER_Z + 0.255),
        (0.0, 0.002, COUNTER_Z + 0.220),
    ]
    add_curve_pipe("GooseneckFaucet", faucet_pts, 0.0115, mats["chrome"], parent=room)
    # Faucet base collar & side lever
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.022, depth=0.025, location=(0.0, 0.165, COUNTER_Z + 0.012))
    fb = bpy.context.active_object
    fb.data.materials.append(mats["chrome"])
    fb.parent = room
    add_curve_pipe("FaucetLever", [(0.015, 0.165, COUNTER_Z + 0.06), (0.068, 0.145, COUNTER_Z + 0.085)], 0.005, mats["chrome"], parent=room)

    # Ceramic soap dispenser on vanity right for warm lived-in bathroom authenticity
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.034, depth=0.115, location=(0.36, 0.06, COUNTER_Z + 0.058))
    soap = bpy.context.active_object
    soap.data.materials.append(mats["vanity_sage"])
    bpy.ops.object.shade_smooth()
    soap.parent = room
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.010, depth=0.030, location=(0.36, 0.06, COUNTER_Z + 0.128))
    spump = bpy.context.active_object
    spump.data.materials.append(mats["chrome"])
    spump.parent = room

    # Natural bright daylight bathroom world
    world = bpy.data.worlds.new("BathWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.90, 0.93, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.78

    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return l

    # Soft morning window light from left + warm mirror bounce + under-vanity soft fill
    add_area("WindowLight", (-1.1, -0.75, 1.55), (0.0, 0.0, 0.85), 110.0, 1.4, (0.98, 0.99, 1.0))
    add_area("WarmBounce", (0.95, -0.85, 1.25), (0.0, 0.0, 0.78), 45.0, 1.2, (1.0, 0.94, 0.86))
    add_area("UnderVanityFill", (-0.15, -0.70, 0.56), (0.08, 0.0, 0.58), 22.0, 0.65, (0.95, 0.97, 1.0))
    return room


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    mats = {
        "tile": make_tile_mat(),
        "oak": make_oak_mat(),
        "floor": make_pbr("BathFloor", (0.76, 0.75, 0.72), roughness=0.58, bump_scale=40.0, bump_str=0.02),
        "vanity_sage": make_pbr("VanitySage", (0.44, 0.50, 0.46), roughness=0.44, coat=0.12, bump_str=0.01),
        "porcelain": make_pbr("Porcelain", (0.96, 0.96, 0.95), roughness=0.08, coat=0.75, bump_str=0.0),
        "chrome": make_pbr("BrushedChrome", (0.86, 0.88, 0.91), metallic=0.98, roughness=0.12, bump_str=0.004),
        "pipe_inside": make_pbr("PipeInside", (0.52, 0.56, 0.60), metallic=0.88, roughness=0.32, bump_str=0.015),
        "water": make_pbr("ClearWater", (0.14, 0.58, 0.86), roughness=0.04, transmission=0.80, ior=1.333, coat=0.45, alpha=0.88),
        "gas": make_pbr("SewerGas", (0.50, 0.58, 0.12), roughness=0.72, alpha=0.52, emission=(0.48, 0.56, 0.12), em_str=1.2),
    }

    build_bathroom(mats)

    # Siphon assembly
    pts = siphon_centerline()
    siphon_grp = bpy.data.objects.new("SiphonAssembly", None)
    bpy.context.collection.objects.link(siphon_grp)

    # Back half stays fixed (phi from -pi/2 through 0 (+Y back) to +pi/2)
    build_split_pipe_shell("SiphonBackHalf", pts, PIPE_R_OUT, PIPE_R_IN, -math.pi * 0.5, math.pi * 0.5, mats["chrome"], parent=siphon_grp)
    # Front cutaway half (slides cleanly forward & vanishes during cutaway reveal!)
    front_half = build_split_pipe_shell("SiphonFrontHalf", pts, PIPE_R_OUT, PIPE_R_IN, math.pi * 0.5, math.pi * 1.5, mats["chrome"], parent=siphon_grp)

    # Wall escutcheon flange where right horizontal waste pipe enters the wall/cabinet side
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.042, depth=0.014, location=(0.34, SIPHON_Y, WEIR_Z), rotation=(0, math.pi / 2, 0))
    esc = bpy.context.active_object
    esc.data.materials.append(mats["chrome"])
    esc.parent = siphon_grp

    # Trapped water seal volume inside the U-bend!
    water_seal = build_trapped_water_volume("WaterSeal", pts, PIPE_R_IN - 0.0012, mats["water"], parent=siphon_grp)

    # Animated faucet water stream (pours from faucet tip down into basin drain during Beat 1!)
    stream_pts = [(0.0, 0.002, COUNTER_Z + 0.22), (0.0, 0.001, COUNTER_Z + 0.11), (0.0, 0.0, SINK_DRAIN_Z + 0.005)]
    water_stream = add_curve_pipe("FaucetStream", stream_pts, 0.0052, mats["water"])

    # Stylized translucent sewer-gas wisps rising from right waste pipe & bouncing off water seal!
    gas_wisps = []
    for k in range(22):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.0046 + (k % 3) * 0.0014, location=(0.32, SIPHON_Y, WEIR_Z))
        g = bpy.context.active_object
        g.name = f"GasWisp_{k}"
        bpy.ops.object.shade_smooth()
        g.data.materials.append(mats["gas"])
        gas_wisps.append(g)

    # Camera + target
    cd = bpy.data.cameras.new("MainCam")
    cd.lens = 42.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("MainCam", cd)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    # Animate all 405 frames!
    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS

        # Beat 1 water stream flows smoothly 0.1..3.8 s then tapers cleanly off
        st_on = ease((t - 0.1) / 0.35) * ease((4.1 - t) / 0.45)
        wob = 1.0 + 0.08 * math.sin(t * 28.0)
        water_stream.scale = (st_on * wob, st_on * wob, 1.0)
        water_stream.keyframe_insert("scale", frame=f)

        # Beat 3 cutaway pipe front half slides smoothly forward & fades out (5.4..7.2 s)
        u_cut = ease((t - 5.4) / 1.7)
        front_half.location.y = -0.22 * u_cut
        front_half.location.z = -0.04 * u_cut
        front_half.keyframe_insert("location", frame=f)
        front_half.scale = (1.0 - ease((t - 6.8) / 0.35),) * 3
        front_half.keyframe_insert("scale", frame=f)

        # Subtle living settle ripple on trapped water seal
        ripple = 0.0018 * math.exp(-max(0.0, t - 4.0) * 0.45) * math.sin(t * 9.0)
        water_seal.location.z = ripple
        water_seal.keyframe_insert("location", frame=f)

        # Beat 4 sewer gas wisps: travel left from x=0.33 along horizontal drain, hit water barrier at x~0.145, swirl & bounce back!
        gas_env = ease((t - 8.1) / 0.55)
        for k, g in enumerate(gas_wisps):
            phase = ((t - 8.0) * 0.55 + k / len(gas_wisps)) % 1.0
            if gas_env < 0.01:
                g.scale = (0.001, 0.001, 0.001)
            else:
                # Forward approach (0..0.55) -> hit water meniscus at x=0.148 -> deflect & curl back (0.55..1.0)!
                if phase < 0.55:
                    u = phase / 0.55
                    gx = lerp(0.32, 0.152, ease(u))
                    gz = WEIR_Z + 0.006 * math.sin(u * math.pi * 2.0 + k)
                else:
                    u = (phase - 0.55) / 0.45
                    gx = lerp(0.152, 0.255, ease(u))
                    gz = WEIR_Z + 0.009 * math.sin(u * math.pi + k) + 0.004 * u
                gy = SIPHON_Y + 0.004 * math.cos(phase * 8.0 + k)
                sc = gas_env * math.sin(phase * math.pi) * (0.85 + 0.25 * math.sin(t * 5.0 + k))
                g.location = (gx, gy, gz)
                g.scale = (max(0.001, sc),) * 3
            g.keyframe_insert("location", frame=f)
            g.keyframe_insert("scale", frame=f)

        # 5-Beat Cinema Camera Choreography
        if t < 3.0:
            # Beat 1: Bright bathroom establishing at sculpted porcelain basin + flowing water
            p = ease(t / 3.0)
            cam.location = lerp_v((-0.26, -0.82, 1.24), (-0.14, -0.74, 1.16), p)
            target.location = lerp_v((0.02, 0.02, 0.96), (0.01, 0.01, 0.92), p)
            cam.data.lens = lerp(40.0, 44.0, p)
        elif t < 5.4:
            # Beat 2: Smooth vertical glide down below the oak vanity to reveal the chrome P-trap!
            p = ease((t - 3.0) / 2.4)
            cam.location = lerp_v((-0.14, -0.74, 1.16), (0.07, -0.68, 0.59), p)
            target.location = lerp_v((0.01, 0.01, 0.92), (0.09, 0.0, 0.60), p)
            cam.data.lens = lerp(44.0, 50.0, p)
        elif t < 8.2:
            # Beat 3: Push-in onto the opening U-bend cutaway & trapped water seal
            p = ease((t - 5.4) / 2.8)
            cam.location = lerp_v((0.07, -0.68, 0.59), (0.09, -0.44, 0.58), p)
            target.location = lerp_v((0.09, 0.0, 0.60), (0.095, 0.0, 0.575), p)
            cam.data.lens = lerp(50.0, 62.0, p)
        elif t < 11.6:
            # Beat 4: STEADY MACRO on right leg + water seal blocking sewer gas!
            p = ease((t - 8.2) / 3.4)
            cam.location = lerp_v((0.09, -0.44, 0.58), (0.14, -0.39, 0.60), p)
            target.location = lerp_v((0.095, 0.0, 0.575), (0.145, 0.0, 0.595), p)
            cam.data.lens = lerp(62.0, 68.0, p)
        else:
            # Beat 5: Calm pull-back payoff showing basin underside + watertight seal
            p = ease((t - 11.6) / 1.9)
            cam.location = lerp_v((0.14, -0.39, 0.60), (0.08, -0.66, 0.64), p)
            target.location = lerp_v((0.145, 0.0, 0.595), (0.08, 0.0, 0.63), p)
            cam.data.lens = lerp(68.0, 48.0, p)

        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)

    return scene


def setup_render(scene, mode: str, samples: int):
    scene.render.fps = FPS
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.65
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
        scene.cycles.max_bounces = 8
        scene.cycles.transmission_bounces = 6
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
            ("kf01_sink_water", 35),
            ("kf02_under_vanity", 140),
            ("kf03_cutaway_open", 195),
            ("kf04_water_seal", 235),
            ("kf05_gas_blocked", 305),
            ("kf06_payoff", 385),
        ]
        for name, fr in picks:
            scene.frame_set(fr)
            scene.render.filepath = str(KF_DIR / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        print(f"SIPHON_KEYFRAMES_DONE: {KF_DIR}")

    if do_pb:
        PB_DIR.mkdir(parents=True, exist_ok=True)
        setup_render(scene, "playblast", samples)
        scene.frame_start = 1
        scene.frame_end = TOTAL_FRAMES
        scene.render.filepath = str(PB_DIR / "frame_")
        bpy.ops.render.render(animation=True)
        print(f"SIPHON_PLAYBLAST_DONE: {PB_DIR} ({TOTAL_FRAMES} frames)")


if __name__ == "__main__":
    main()
