"""Phase 03 – Variante A: Premium Stylized 3D Siphon (Blender 5.2 Cycles Metal GPU).

Radikaler visueller Neuentwurf gegenüber Phase 02:
  - Kontrastreiche, tiefgründige Bad-Farbregie: matte Petrol-Schiefer-Fliesen (tiefes Blaugrün!),
    warme Nussbaum-Waschtischplatte (sauber ohne koplanare Überlappung!), cremefarbenes
    gedrechseltes Keramikbecken, gebürstetes Satin-Messing (Hahn + Röhrensiphon)
  - Dramatische Streiflicht-Beleuchtung mit plastischen Schatten & warmen Kantenreflexen
  - Dynamisch animiertes Wasser: fließt ins Becken, füllt den Bogen, beruhigt sich am exakten
    Überlauf-Niveau — und VERDUNSTET im Kontrastteil (7,8–9,5 s) sichtbar nach unten!
  - Organische, geschwungene 3D-Dampfbänder (statt schwebender gelber Kugeln!): prallen zuerst
    am Wasserverschluss ab und strömen im ausgetrockneten Siphon sofort nach oben ins Becken!

Aufruf:
  blender --background --python produktion/phase03-siphon-redesign/scene_siphon_varA_stylized3d.py -- --keyframes
  blender --background --python produktion/phase03-siphon-redesign/scene_siphon_varA_stylized3d.py -- --motion
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

OUT = Path("/Volumes/T7/Technik-Ausgaben/phase03-siphon-redesign/var_a_stylized3d")
KF_DIR = OUT / "keyframes"
FR_DIR = OUT / "frames"

FPS = 30
DUR_S = 11.5
TOTAL_FRAMES = int(FPS * DUR_S)  # 345 frames

COUNTER_Z = 0.85
SINK_TOP_Z = 0.995
SINK_DRAIN_Z = 0.862
WALL_Y = 0.24
SIPHON_Y = 0.0
PIPE_R_OUT = 0.023
PIPE_R_IN = 0.019
WEIR_Z = 0.625


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    do_kf = "--keyframes" in argv
    do_mo = "--motion" in argv
    if not do_kf and not do_mo:
        do_kf = True
    samples = 32
    if "--samples" in argv:
        samples = int(argv[argv.index("--samples") + 1])
    return do_kf, do_mo, samples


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


def make_petrol_tile_mat():
    """Deep architectural matte petrol-slate ceramic tiles with crisp warm mortar lines."""
    mat = bpy.data.materials.new("PetrolTiles")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 6.5
    brick.inputs["Mortar Size"].default_value = 0.016
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Brick Width"].default_value = 1.4
    brick.inputs["Row Height"].default_value = 0.58
    brick.inputs["Color1"].default_value = (0.075, 0.145, 0.175, 1.0)
    brick.inputs["Color2"].default_value = (0.058, 0.118, 0.148, 1.0)
    brick.inputs["Mortar"].default_value = (0.24, 0.27, 0.28, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.30
    bsdf.inputs["Coat Weight"].default_value = 0.42

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.24
    bmp.inputs["Distance"].default_value = 0.005
    nt.links.new(brick.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_walnut_mat():
    mat = bpy.data.materials.new("SculptedWalnut")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.4, 8.5, 8.5)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4.6
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Distortion"].default_value = 1.3
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.075, 0.035, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.32, 0.175, 0.082, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    bsdf.inputs["Coat Weight"].default_value = 0.28
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.045
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_vapor_ribbon_mat():
    """Stylized translucent organic vapor shader with Fresnel edge softness (NO plastic spheres!)."""
    mat = bpy.data.materials.new("VaporRibbon")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.85, 0.72, 0.14, 1.0)
    emit.inputs["Strength"].default_value = 2.4

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.04, 0.04, 0.04, 1.0)

    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_lathe_basin(name: str, mat_ceramic, parent=None):
    prof = [
        (0.025, SINK_DRAIN_Z),
        (0.118, SINK_DRAIN_Z + 0.005),
        (0.180, SINK_DRAIN_Z + 0.028),
        (0.218, SINK_DRAIN_Z + 0.075),
        (0.232, SINK_TOP_Z - 0.008),
        (0.228, SINK_TOP_Z),
        (0.216, SINK_TOP_Z),
        (0.207, SINK_TOP_Z - 0.010),
        (0.192, SINK_DRAIN_Z + 0.074),
        (0.154, SINK_DRAIN_Z + 0.033),
        (0.088, SINK_DRAIN_Z + 0.015),
        (0.027, SINK_DRAIN_Z + 0.009),
    ]
    segs = 72
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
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
    obj.data.materials.append(mat_ceramic)
    if parent:
        obj.parent = parent
    return obj


def siphon_centerline():
    pts = []
    for k in range(12):
        pts.append(Vector((0.0, SIPHON_Y, lerp(0.865, 0.560, k / 11.0))))
    r_u = 0.068
    for k in range(1, 25):
        a = math.pi + math.pi * (k / 24.0)
        pts.append(Vector((r_u + r_u * math.cos(a), SIPHON_Y, 0.560 + r_u * math.sin(a))))
    pts.append(Vector((2 * r_u, SIPHON_Y, 0.585)))
    r_e = 0.040
    for k in range(1, 15):
        a = math.pi - (math.pi * 0.5) * (k / 14.0)
        pts.append(Vector((2 * r_u + r_e + r_e * math.cos(a), SIPHON_Y, 0.585 + r_e * math.sin(a))))
    for k in range(1, 9):
        pts.append(Vector((lerp(2 * r_u + r_e, 0.36, k / 8.0), SIPHON_Y, WEIR_Z)))
    return pts


def build_split_pipe_shell(name: str, pts, r_out: float, r_in: float, phi_start: float, phi_end: float, mat, arc_segs=20, parent=None):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    n = len(pts)
    outer_rings, inner_rings = [], []
    for idx in range(n):
        tan = (pts[1] - pts[0]).normalized() if idx == 0 else (pts[-1] - pts[-2]).normalized() if idx == n - 1 else (pts[idx + 1] - pts[idx - 1]).normalized()
        b_vec = Vector((0.0, 1.0, 0.0))
        n_vec = b_vec.cross(tan).normalized()
        ro, ri = [], []
        for s in range(arc_segs + 1):
            phi = lerp(phi_start, phi_end, s / arc_segs)
            radial = b_vec * math.cos(phi) + n_vec * math.sin(phi)
            ro.append(bm.verts.new(pts[idx] + radial * r_out))
            ri.append(bm.verts.new(pts[idx] + radial * r_in))
        outer_rings.append(ro)
        inner_rings.append(ri)
    for i in range(n - 1):
        for s in range(arc_segs):
            bm.faces.new((outer_rings[i][s], outer_rings[i + 1][s], outer_rings[i + 1][s + 1], outer_rings[i][s + 1]))
            bm.faces.new((inner_rings[i][s + 1], inner_rings[i + 1][s + 1], inner_rings[i + 1][s], inner_rings[i][s]))
        bm.faces.new((outer_rings[i][0], inner_rings[i][0], inner_rings[i + 1][0], outer_rings[i + 1][0]))
        bm.faces.new((inner_rings[i][arc_segs], outer_rings[i][arc_segs], outer_rings[i + 1][arc_segs], inner_rings[i + 1][arc_segs]))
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


def update_water_mesh_for_level(obj, pts, r_water: float, z_level: float, t: float):
    """Rebuild the REAL 3D water mesh dynamically for exact hydraulic level z_level (NO Boolean hack!)."""
    # Collect centerline segments where p.z <= z_level, with exact interpolated left & right meniscus crossings!
    w_pts = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        in0, in1 = p0.z <= z_level, p1.z <= z_level
        if in0 and not in1:
            u = (z_level - p0.z) / max(1e-6, p1.z - p0.z)
            w_pts.append(p0.copy())
            w_pts.append(p0.lerp(p1, u))
        elif not in0 and in1:
            u = (z_level - p0.z) / max(1e-6, p1.z - p0.z)
            w_pts.append(p0.lerp(p1, u))
        elif in0 and in1:
            w_pts.append(p0.copy())
    if pts[-1].z <= z_level:
        w_pts.append(pts[-1].copy())

    bm = bmesh.new()
    if len(w_pts) >= 2:
        segs = 28
        rings = []
        n = len(w_pts)
        # Subtle living ripple on the two meniscus ends!
        ripple = 0.0014 * math.sin(t * 9.0) * max(0.0, 1.0 - max(0.0, t - 4.5) * 0.12)
        for idx in range(n):
            tan = (w_pts[1] - w_pts[0]).normalized() if idx == 0 else (w_pts[-1] - w_pts[-2]).normalized() if idx == n - 1 else (w_pts[idx + 1] - w_pts[idx - 1]).normalized()
            b_vec = Vector((0.0, 1.0, 0.0))
            n_vec = b_vec.cross(tan).normalized()
            is_end = (idx == 0 or idx == n - 1)
            ring = []
            for s in range(segs):
                phi = 2.0 * math.pi * s / segs
                radial = b_vec * math.cos(phi) + n_vec * math.sin(phi)
                pos = w_pts[idx] + radial * r_water
                # Flatten front face cleanly at cutaway plane
                if pos.y < SIPHON_Y + 0.0006:
                    pos.y = SIPHON_Y + 0.0006
                # Clamp upper surface horizontally at exact hydraulic water level z_level + ripple!
                if is_end:
                    pos.z = min(pos.z, z_level + ripple * (1.0 if idx == 0 else -1.0))
                else:
                    pos.z = min(pos.z, z_level)
                ring.append(bm.verts.new(pos))
            rings.append(ring)

        for i in range(n - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((rings[i][s], rings[i + 1][s], rings[i + 1][sn], rings[i][sn]))
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.update()


def build_trapped_water(name: str, pts, r_water: float, mat_water, parent=None):
    """Create the dynamic water object whose real 3D geometry updates cleanly every frame."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_water)
    if parent:
        obj.parent = parent
    update_water_mesh_for_level(obj, pts, r_water, WEIR_Z - 0.015, 0.0)
    return obj


def add_curve_pipe(name: str, pts, radius: float, mat, parent=None, bevel_res=12):
    cd = bpy.data.curves.new(name, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = bevel_res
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
    room = bpy.data.objects.new("StylizedBathWorld", None)
    bpy.context.collection.objects.link(room)

    # Deep petrol tiled wall
    bpy.ops.mesh.primitive_plane_add(size=3.4, location=(0.0, WALL_Y, 1.15), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    wall.data.materials.append(mats["petrol_tile"])
    wall.parent = room

    # Clean single walnut vanity slab with REAL BOOLEAN drain cutout (ZERO coplanar black overlap!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.02, COUNTER_Z - 0.024))
    slab = bpy.context.active_object
    slab.name = "WalnutCountertop"
    slab.scale = (1.35, 0.46, 0.048)
    bpy.ops.object.transform_apply(scale=True)
    slab.modifiers.new("Bevel", "BEVEL").width = 0.006
    slab.data.materials.append(mats["walnut"])
    slab.parent = room

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.036, depth=0.12, location=(0.0, 0.0, COUNTER_Z - 0.024))
    cutter = bpy.context.active_object
    cutter.name = "DrainHoleCutter"
    cutter.hide_render = True
    cutter.hide_viewport = True
    bool_mod = slab.modifiers.new("DrainCut", "BOOLEAN")
    bool_mod.operation = "DIFFERENCE"
    bool_mod.object = cutter

    # Warm cream ceramic vessel basin + brass drain
    build_lathe_basin("CeramicBasin", mats["ceramic"], parent=room)
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.031, depth=0.008, location=(0.0, 0.0, SINK_DRAIN_Z + 0.009))
    fl = bpy.context.active_object
    fl.data.materials.append(mats["brass"])
    fl.parent = room

    # Satin brass gooseneck faucet
    faucet_pts = [
        (0.0, 0.165, COUNTER_Z),
        (0.0, 0.165, COUNTER_Z + 0.21),
        (0.0, 0.130, COUNTER_Z + 0.285),
        (0.0, 0.055, COUNTER_Z + 0.295),
        (0.0, 0.008, COUNTER_Z + 0.255),
        (0.0, 0.002, COUNTER_Z + 0.220),
    ]
    add_curve_pipe("BrassFaucet", faucet_pts, 0.0115, mats["brass"], parent=room)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.022, depth=0.025, location=(0.0, 0.165, COUNTER_Z + 0.012))
    bpy.context.active_object.data.materials.append(mats["brass"])
    bpy.context.active_object.parent = room
    add_curve_pipe("BrassLever", [(0.015, 0.165, COUNTER_Z + 0.06), (0.068, 0.145, COUNTER_Z + 0.085)], 0.005, mats["brass"], parent=room)

    # Dramatic architectural lighting (raking warm key + crisp cool rim + subtle under-vanity accent!)
    world = bpy.data.worlds.new("StylizedWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.18, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return l

    add_area("WarmRakingKey", (-1.15, -0.65, 1.55), (0.02, 0.0, 0.85), 140.0, 0.85, (1.0, 0.94, 0.84))
    add_area("CoolRim", (1.10, -0.45, 1.20), (0.05, 0.0, 0.72), 65.0, 0.75, (0.76, 0.90, 1.0))
    add_area("UnderVanityKey", (-0.35, -0.62, 0.56), (0.10, 0.0, 0.58), 32.0, 0.48, (1.0, 0.96, 0.90))
    return room


def build_scene():
    clear_scene()
    scene = bpy.context.scene

    mats = {
        "petrol_tile": make_petrol_tile_mat(),
        "walnut": make_walnut_mat(),
        "ceramic": make_pbr("WarmCeramic", (0.95, 0.92, 0.87), roughness=0.10, coat=0.72),
        "brass": make_pbr("SatinBrass", (0.86, 0.65, 0.26), metallic=0.96, roughness=0.22, bump_scale=55.0, bump_str=0.01),
        "water": make_pbr("TurquoiseWater", (0.08, 0.66, 0.88), roughness=0.03, transmission=0.82, ior=1.333, coat=0.5, alpha=0.90),
        "vapor": make_vapor_ribbon_mat(),
    }

    build_bathroom(mats)

    pts = siphon_centerline()
    siphon_grp = bpy.data.objects.new("SiphonGroup", None)
    bpy.context.collection.objects.link(siphon_grp)

    build_split_pipe_shell("SiphonBack", pts, PIPE_R_OUT, PIPE_R_IN, -math.pi * 0.5, math.pi * 0.5, mats["brass"], parent=siphon_grp)
    front_half = build_split_pipe_shell("SiphonFront", pts, PIPE_R_OUT, PIPE_R_IN, math.pi * 0.5, math.pi * 1.5, mats["brass"], parent=siphon_grp)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.042, depth=0.015, location=(0.35, SIPHON_Y, WEIR_Z), rotation=(0, math.pi / 2, 0))
    esc = bpy.context.active_object
    esc.data.materials.append(mats["brass"])
    esc.parent = siphon_grp

    # Dynamic real-geometry water seal (NO Boolean hack — updated geometrically per frame!)
    water_seal = build_trapped_water("WaterSeal", pts, PIPE_R_IN - 0.0012, mats["water"], parent=siphon_grp)

    # Flowing faucet stream
    water_stream = add_curve_pipe("FaucetStream", [(0.0, 0.002, COUNTER_Z + 0.22), (0.0, 0.001, COUNTER_Z + 0.11), (0.0, 0.0, SINK_DRAIN_Z + 0.005)], 0.0055, mats["water"])

    # TWO sculpted organic 3D Vapor Ribbons:
    # 1) Blocked vapor ribbon stays STRICTLY above/right of the water surface (x >= 0.172, z >= 0.618 — NEVER enters water!)
    blocked_pts = [
        (0.35, SIPHON_Y, WEIR_Z + 0.002),
        (0.28, SIPHON_Y + 0.002, WEIR_Z - 0.003),
        (0.22, SIPHON_Y - 0.001, WEIR_Z + 0.004),
        (0.175, SIPHON_Y + 0.001, WEIR_Z - 0.002),
        (0.205, SIPHON_Y + 0.002, WEIR_Z + 0.008),
    ]
    ribbon_blocked = add_curve_pipe("GasRibbonBlocked", blocked_pts, 0.0058, mats["vapor"], bevel_res=8)
    ribbon_blocked.data.bevel_factor_start = 0.0
    ribbon_blocked.data.bevel_factor_end = 0.0

    # 2) Dry-breakthrough vapor ribbon passes STRICTLY through the open air tunnel (z = 0.503, ABOVE dry puddle z = 0.488!)
    dry_pts = [
        (0.35, SIPHON_Y, WEIR_Z),
        (0.22, SIPHON_Y, WEIR_Z),
        (0.136, SIPHON_Y, 0.575),
        (0.068, SIPHON_Y, 0.503),
        (0.0, SIPHON_Y, 0.575),
        (0.0, SIPHON_Y, 0.74),
        (0.0, SIPHON_Y, 0.92),
        (0.015, SIPHON_Y - 0.01, 1.05),
    ]
    ribbon_dry = add_curve_pipe("GasRibbonDry", dry_pts, 0.0064, mats["vapor"], bevel_res=8)
    ribbon_dry.data.bevel_factor_start = 0.0
    ribbon_dry.data.bevel_factor_end = 0.0

    # Camera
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

    for f in range(1, TOTAL_FRAMES + 1):
        t = (f - 1) / FPS

        # Water stream (0.1..3.2 s)
        st_on = ease((t - 0.1) / 0.3) * ease((3.4 - t) / 0.4)
        wob = 1.0 + 0.07 * math.sin(t * 28.0)
        water_stream.scale = (st_on * wob, st_on * wob, 1.0)
        water_stream.keyframe_insert("scale", frame=f)

        # Front cutaway slides open (3.6..5.0 s)
        u_cut = ease((t - 3.6) / 1.4)
        front_half.location.y = -0.22 * u_cut
        front_half.location.z = -0.03 * u_cut
        front_half.keyframe_insert("location", frame=f)
        front_half.scale = (max(0.001, 1.0 - ease((t - 4.7) / 0.3)),) * 3
        front_half.keyframe_insert("scale", frame=f)

        # Blocked gas ribbon curls in (5.4..7.4 s), then retracts cleanly BEFORE evaporation starts!
        b_in = ease((t - 5.4) / 0.9)
        b_out = ease((t - 7.3) / 0.45)
        ribbon_blocked.data.bevel_factor_start = 0.0 + 0.98 * b_out
        ribbon_blocked.data.bevel_factor_end = b_in
        ribbon_blocked.data.keyframe_insert("bevel_factor_start", frame=f)
        ribbon_blocked.data.keyframe_insert("bevel_factor_end", frame=f)

        # Dry breakthrough ribbon starts ONLY AFTER water has evaporated below z = 0.490 (t >= 8.9 s)!
        d_in = ease((t - 8.9) / 1.7)
        ribbon_dry.data.bevel_factor_end = d_in
        ribbon_dry.data.keyframe_insert("bevel_factor_end", frame=f)

        # 4-Beat Sculptural Cinema Camera
        if t < 2.6:
            p = ease(t / 2.6)
            cam.location = lerp_v((-0.26, -0.78, 1.22), (-0.14, -0.70, 1.14), p)
            target.location = lerp_v((0.02, 0.02, 0.96), (0.01, 0.01, 0.92), p)
            cam.data.lens = lerp(42.0, 46.0, p)
        elif t < 5.2:
            p = ease((t - 2.6) / 2.6)
            cam.location = lerp_v((-0.14, -0.70, 1.14), (0.09, -0.48, 0.59), p)
            target.location = lerp_v((0.01, 0.01, 0.92), (0.10, 0.0, 0.59), p)
            cam.data.lens = lerp(46.0, 58.0, p)
        elif t < 8.4:
            # Steady macro on blocked gas ribbon hitting water seal!
            p = ease((t - 5.2) / 3.2)
            cam.location = lerp_v((0.09, -0.48, 0.59), (0.12, -0.43, 0.59), p)
            target.location = lerp_v((0.10, 0.0, 0.59), (0.12, 0.0, 0.59), p)
            cam.data.lens = lerp(58.0, 62.0, p)
        else:
            # Pull back smoothly to show dry U-bend + gas rising all the way up into the sink!
            p = ease((t - 8.4) / 2.4)
            cam.location = lerp_v((0.12, -0.43, 0.59), (0.04, -0.78, 0.72), p)
            target.location = lerp_v((0.12, 0.0, 0.59), (0.06, 0.0, 0.70), p)
            cam.data.lens = lerp(62.0, 44.0, p)

        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
        cam.data.dof.focus_distance = (Vector(cam.location) - Vector(target.location)).length
        cam.data.dof.keyframe_insert("focus_distance", frame=f)

    # Register real-time per-frame hydraulic water geometry updater (runs on frame_set AND animation render!)
    def water_frame_handler(sc):
        t_now = (sc.frame_current - 1) / FPS
        u_ev = ease((t_now - 7.4) / 1.4)
        # Water level drops smoothly from WEIR_Z - 0.015 (0.610) down to 0.486 (leaving a real open air gap!)
        z_lvl = lerp(WEIR_Z - 0.015, 0.486, u_ev)
        update_water_mesh_for_level(water_seal, pts, PIPE_R_IN - 0.0012, z_lvl, t_now)

    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(water_frame_handler)
    return scene


def setup_render(scene, mode: str, samples: int):
    scene.render.fps = FPS
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.15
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
        scene.render.resolution_x = 1080
        scene.render.resolution_y = 1920
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 91


def main():
    do_kf, do_mo, samples = parse_args()
    scene = build_scene()

    if do_kf:
        KF_DIR.mkdir(parents=True, exist_ok=True)
        setup_render(scene, "keyframes", samples)
        picks = [
            ("kf01_sink_brass", 35),
            ("kf02_water_blocked", 205),
            ("kf03_dry_breakthrough", 315),
        ]
        for name, fr in picks:
            scene.frame_set(fr)
            scene.render.filepath = str(KF_DIR / f"{name}.png")
            bpy.ops.render.render(write_still=True)
        print(f"VARA_KEYFRAMES_DONE: {KF_DIR}")

    if do_mo:
        FR_DIR.mkdir(parents=True, exist_ok=True)
        setup_render(scene, "motion", samples)
        scene.frame_start = 1
        scene.frame_end = TOTAL_FRAMES
        scene.render.filepath = str(FR_DIR / "frame_")
        bpy.ops.render.render(animation=True)
        print(f"VARA_MOTION_DONE: {FR_DIR} ({TOTAL_FRAMES} frames)")


if __name__ == "__main__":
    main()
