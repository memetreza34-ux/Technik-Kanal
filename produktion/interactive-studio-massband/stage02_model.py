"""Stage 2 (Interactive Studio – Modeling): Sculpted Tape Measure, Curved Blade & Spiral Recoil Spring.

100 % code-based BMesh modeling (real rounded-D housing with wall thickness, rubber grip bumper,
4 screw bosses, sliding thumb lock, slotted central axle post, rotating spool, multi-turn spiral
recoil spring ribbon, concave curved spring-steel blade + riveted L-hook).
"""

import math
import bmesh
import bpy
from mathutils import Vector

# Clear default factory cube/light/camera cleanly
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Real-world scale in meters (tape measure body ~ 78 mm wide x 72 mm tall x 34 mm thick)
# Centered so bottom rests cleanly at z = 0.0 on the workbench!
CASE_CZ = 0.038
CASE_W = 0.036   # depth along Y (camera faces -Y)


def rounded_d_profile(scale=1.0):
    """Ergonomic rounded-D side silhouette of a real professional tape measure in XZ (centered at 0,0)."""
    pts = []
    # Flat bottom from right mouth (+0.038, -0.036) to left lower corner (-0.034, -0.036)
    pts.append((0.038 * scale, -0.036 * scale))
    pts.append((-0.026 * scale, -0.036 * scale))
    # Smooth lower-left corner arc
    for k in range(1, 7):
        a = -math.pi * 0.5 - (math.pi * 0.5) * (k / 6.0)
        pts.append(((-0.026 + 0.012 * math.cos(a)) * scale, (-0.024 + 0.012 * math.sin(a)) * scale))
    # Big ergonomic curved back & top dome (arc from left around top to front-right slope)
    for k in range(1, 20):
        a = math.pi - (math.pi * 0.88) * (k / 19.0)
        rx = 0.038 + 0.002 * math.sin(a)
        rz = 0.038
        pts.append((rx * math.cos(a) * scale, (0.001 + rz * math.sin(a)) * scale))
    # Front straight slope down to blade exit mouth
    pts.append((0.038 * scale, -0.008 * scale))
    pts.append((0.038 * scale, -0.024 * scale))
    return pts


def build_hollow_shell(name, outer_pts, y_start, y_end, wall_t=0.0032, open_side="front", parent=None):
    """Build a real hollow injection-molded housing half with actual wall thickness & chamfered edges."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    n = len(outer_pts)
    # Compute inward offset for real wall thickness
    cx = sum(p[0] for p in outer_pts) / n
    cz = sum(p[1] for p in outer_pts) / n
    inner_pts = []
    for x, z in outer_pts:
        dx, dz = x - cx, z - cz
        ln = max(1e-5, math.hypot(dx, dz))
        inner_pts.append((x - (dx / ln) * wall_t, z - (dz / ln) * wall_t))

    # Rim vertices at y_start (outer face) and y_end (split face)
    vo_out = [bm.verts.new((x, y_start, z)) for x, z in outer_pts]
    vo_mid = [bm.verts.new((x, y_end, z)) for x, z in outer_pts]
    vi_mid = [bm.verts.new((x, y_end, z)) for x, z in inner_pts]
    y_in_floor = y_start + (wall_t if y_end > y_start else -wall_t)
    vi_in = [bm.verts.new((x, y_in_floor, z)) for x, z in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo_out[i], vo_out[j], vo_mid[j], vo_mid[i]))
        bm.faces.new((vo_mid[i], vo_mid[j], vi_mid[j], vi_mid[i]))
        bm.faces.new((vi_mid[i], vi_mid[j], vi_in[j], vi_in[i]))

    # Outer closed wall + inner recessed cavity floor
    bm.faces.new(vo_out)
    bm.faces.new(list(reversed(vi_in)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0014
    bev.segments = 3
    bev.use_clamp_overlap = True
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(32.0)
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def build_rubber_bumper(name, base_pts, y0, y1, thick=0.0028, parent=None):
    """Molded elastomer grip bumper wrapping around the outer perimeter of the housing."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    n = len(base_pts)
    cx = sum(p[0] for p in base_pts) / n
    cz = sum(p[1] for p in base_pts) / n
    out_pts = []
    for x, z in base_pts:
        dx, dz = x - cx, z - cz
        ln = max(1e-5, math.hypot(dx, dz))
        out_pts.append((x + (dx / ln) * thick, z + (dz / ln) * thick))

    vi0 = [bm.verts.new((x, y0, z)) for x, z in base_pts]
    vi1 = [bm.verts.new((x, y1, z)) for x, z in base_pts]
    vo0 = [bm.verts.new((x, y0, z)) for x, z in out_pts]
    vo1 = [bm.verts.new((x, y1, z)) for x, z in out_pts]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
        bm.faces.new((vo0[i], vi0[i], vi0[j], vo0[j]))
        bm.faces.new((vi1[i], vo1[i], vo1[j], vi1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0009
    bev.segments = 2
    bev.use_clamp_overlap = True
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def build_spiral_spring_mesh(name, turns=5.5, r_in=0.0052, r_out=0.0205, band_w=0.014, band_t=0.00065, parent=None):
    """Build a real continuous tempered-steel Archimedean spiral coil ribbon with thickness!"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()

    steps = int(turns * 44)
    hy = band_w * 0.5
    rings = []
    for s in range(steps + 1):
        u = s / steps
        ang = u * turns * 2.0 * math.pi
        r = r_in + (r_out - r_in) * u
        ca, sa = math.cos(ang), math.sin(ang)
        # 4 corners of thin steel ribbon cross-section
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
    bm.to_mesh(mesh)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def build_curved_blade(name, length=0.38, width=0.019, cup_depth=0.0022, parent=None):
    """Authentic concave-cambered yellow steel measuring blade with clean UV mapping for ruler ticks!"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    nx = 64
    ny = 10
    grid = []
    for ix in range(nx + 1):
        x = (ix / nx) * length
        row = []
        for iy in range(ny + 1):
            v = (iy / ny) * 2.0 - 1.0  # -1..1 across blade width
            y = v * (width * 0.5)
            # Authentic concave parabolic camber so the steel tape stays rigid!
            z = cup_depth * (v * v)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for ix in range(nx):
        for iy in range(ny):
            f = bm.faces.new((grid[ix][iy], grid[ix + 1][iy], grid[ix + 1][iy + 1], grid[ix][iy + 1]))
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (co.x / length, (co.y / width) + 0.5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.00035
    for p in obj.data.polygons:
        p.use_smooth = True
    if parent:
        obj.parent = parent
    return obj


def build_tape_measure():
    root = bpy.data.objects.new("TapeMeasureRoot", None)
    bpy.context.collection.objects.link(root)
    root.location = (0.0, 0.0, CASE_CZ)

    prof = rounded_d_profile(1.0)

    # 1. Fixed back half of housing (+Y side, y = 0.001 .. +0.018)
    back_shell = build_hollow_shell("CaseBackShell", prof, y_start=0.018, y_end=0.001, wall_t=0.0032, parent=root)
    build_rubber_bumper("RubberGripBack", prof, y0=0.002, y1=0.017, thick=0.0026, parent=back_shell)

    # 2. Detachable FRONT cutaway shell (-Y camera side, y = -0.018 .. -0.001) -> lifts cleanly off in Beat 2!
    front_grp = bpy.data.objects.new("CaseFrontRevealGroup", None)
    bpy.context.collection.objects.link(front_grp)
    front_grp.parent = root
    front_shell = build_hollow_shell("CaseFrontShell", prof, y_start=-0.018, y_end=-0.001, wall_t=0.0032, parent=front_grp)
    build_rubber_bumper("RubberGripFront", prof, y0=-0.017, y1=-0.002, thick=0.0026, parent=front_shell)

    # 4 recessed Torx screw heads on the front shell
    for idx, (sx, sz) in enumerate([(-0.022, -0.022), (-0.022, 0.018), (0.018, 0.022), (0.024, -0.024)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.0026, depth=0.003, location=(sx, -0.0182, sz), rotation=(math.pi / 2, 0, 0))
        sc = bpy.context.active_object
        sc.name = f"CaseScrew_{idx}"
        sc.parent = front_grp

    # 3. Stationary slotted central steel axle post (anchored to back housing!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.0046, depth=0.024, location=(-0.002, 0.004, 0.001), rotation=(math.pi / 2, 0, 0))
    axle = bpy.context.active_object
    axle.name = "CentralSlottedAxle"
    bpy.ops.object.shade_smooth()
    axle.parent = root

    # Visible dark center anchor slot cutting across the axle post (where inner spring tab locks!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.002, -0.0078, 0.001))
    slot = bpy.context.active_object
    slot.name = "AxleAnchorSlot"
    slot.scale = (0.0016, 0.003, 0.0085)
    slot.parent = root

    # 4. Rotating internal tape spool/drum (holds outer wound tape coil + outer spring anchor!)
    spool_grp = bpy.data.objects.new("TapeSpoolDrum", None)
    bpy.context.collection.objects.link(spool_grp)
    spool_grp.location = (-0.002, 0.0, 0.001)
    spool_grp.parent = root

    # Outer wound yellow steel tape layers visible around the drum rim!
    for idx, r_ring in enumerate([0.0235, 0.0252, 0.0268, 0.0283]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r_ring, depth=0.0185 - idx * 0.0002, location=(0, 0.001, 0), rotation=(math.pi / 2, 0, 0))
        ring = bpy.context.active_object
        ring.name = f"WoundTapeLayer_{idx}"
        bpy.ops.object.shade_smooth()
        ring.parent = spool_grp

    # Inner dark drum barrel wall separating the tape coil from the recoil spring chamber!
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0222, depth=0.0195, location=(0, 0.0015, 0), rotation=(math.pi / 2, 0, 0))
    drum_wall = bpy.context.active_object
    drum_wall.name = "SpoolDrumWall"
    bpy.ops.object.shade_smooth()
    drum_wall.parent = spool_grp

    # Cut open the front of SpoolDrumWall so the spiral spring chamber is 100 % open to camera!
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0208, depth=0.022, location=(0, -0.003, 0), rotation=(math.pi / 2, 0, 0))
    drum_cut = bpy.context.active_object
    drum_cut.name = "DrumCavityCutter"
    drum_cut.hide_render = True
    drum_cut.hide_viewport = True
    drum_cut.parent = spool_grp
    for m_obj in [drum_wall] + [bpy.data.objects[f"WoundTapeLayer_{i}"] for i in range(4)]:
        bm_mod = m_obj.modifiers.new("HollowCut", "BOOLEAN")
        bm_mod.operation = "DIFFERENCE"
        bm_mod.object = drum_cut

    # 5. THE HERO SPIRAL RECOIL SPRING (real multi-turn blued-steel spiral ribbon inside the open drum!)
    spring_obj = build_spiral_spring_mesh("RecoilSpiralSpring", turns=5.5, r_in=0.0052, r_out=0.0196, band_w=0.014, band_t=0.00075, parent=root)
    spring_obj.location = (-0.002, 0.0, 0.001)

    # 6. Sliding ergonomic thumb lock on front-right slope
    lock_grp = bpy.data.objects.new("ThumbLock", None)
    bpy.context.collection.objects.link(lock_grp)
    lock_grp.location = (0.036, 0.0, 0.004)
    lock_grp.rotation_euler = (0, math.radians(18), 0)
    lock_grp.parent = root
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    lb = bpy.context.active_object
    lb.name = "ThumbLockButton"
    lb.scale = (0.011, 0.016, 0.022)
    bpy.ops.object.transform_apply(scale=True)
    lb.modifiers.new("Bevel", "BEVEL").width = 0.0025
    lb.parent = lock_grp

    # 7. Curved concave yellow steel measuring blade + riveted chrome end-hook!
    blade_grp = bpy.data.objects.new("MeasuringBladeGroup", None)
    bpy.context.collection.objects.link(blade_grp)
    blade_grp.location = (0.036, 0.0, -0.028)
    blade_grp.parent = root

    build_curved_blade("MeasuringBlade", length=0.38, width=0.019, cup_depth=0.0022, parent=blade_grp)

    # Chrome riveted L-shaped end-hook at the right tip of the blade!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.376, 0.0, 0.0018))
    hk_top = bpy.context.active_object
    hk_top.name = "EndHookPlate"
    hk_top.scale = (0.011, 0.0195, 0.0012)
    bpy.ops.object.transform_apply(scale=True)
    hk_top.modifiers.new("Bevel", "BEVEL").width = 0.0003
    hk_top.parent = blade_grp

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.3815, 0.0, -0.0055))
    hk_tip = bpy.context.active_object
    hk_tip.name = "EndHookLip"
    hk_tip.scale = (0.0014, 0.0195, 0.0155)
    bpy.ops.object.transform_apply(scale=True)
    hk_tip.modifiers.new("Bevel", "BEVEL").width = 0.0003
    hk_tip.parent = blade_grp

    # 2 tiny chrome rivets fastening the end hook to the steel blade
    for ry in (-0.0045, 0.0045):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.0014, depth=0.0022, location=(0.373, ry, 0.0016))
        rv = bpy.context.active_object
        rv.name = f"HookRivet_{ry:+.4f}"
        rv.parent = blade_grp

    # Neutral clay preview material for pure geometry inspection in Stage 2
    clay = bpy.data.materials.new("ClayCheck")
    clay.use_nodes = True
    clay.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.72, 0.72, 0.70, 1.0)
    clay.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render:
            o.data.materials.clear()
            o.data.materials.append(clay)

    # Temporarily offset front shell slightly upward for Stage-2 clay inspection so we see BOTH shell & spiral spring!
    front_grp.location = (0.0, -0.045, 0.025)


build_tape_measure()
