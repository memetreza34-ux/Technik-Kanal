"""
build_v3_design_stills.py – Wisonaut Episode 1 V3 (Creative Skill Upgrade).

Rendert 3 echte, hochwertige 1080×1920 Cycles-Metal-GPU-3D-Platten (64 Samples, AgX, GPU OIDN)
OHNE primitive Platzhalter (keine Zylinder-Flammen, keine Kegel-Düsen, keine Torus-Donuts, keine
massiven Vollzylinder als Hohlwelle!):
  1. plate_02_vertical_bypass.jpg   – Vertikal-diagonales 9:16-Schnittmodell auf heller Architektur-Bühne
                                      mit echten Blender GEOMETRY NODES aerodynamischen Strömungskurven
                                      (Curve-to-Mesh + verjüngter Spline-Factor + Krümmung um den Kern!)
  2. plate_03_procedural_combustor.jpg – Isoliertes Brennkammer-/Verdichter-Modul mit echten dünnwandigen
                                      Hohlkörper-Flammrohren & prozeduralem 3D-Noise + Blackbody-Shader
                                      für eine organische, halbtransparente, nicht überstrahlte Dauerflamme!
  3. plate_04_twinspool_rgba.png    – Isoliertes Zweiwellen-System (RGBA transparent für Remotion 2D/3D-Hybrid!)
                                      mit ECHTER GESCHNITTENER HD-HOHLWELLE (Wandstärke + sichtbare goldene
                                      ND-Innenwelle im Inneren!) diagonal im 9:16-Hochformat.

Speichert zusätzlich die bearbeitbare .blend-Datei auf T7.
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v3/plates")
OUT_DIR.mkdir(parents=True, exist_ok=True)
BLEND_PATH = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v3/turbofan_v3_designs.blend")


def setup_cycles(samples: int = 64, transparent_bg: bool = False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoising_use_gpu = True
    except Exception:
        pass
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 12

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent_bg
    if transparent_bg:
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
    else:
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 96

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    return sc


def set_world_color(sc, color_bot, color_top, strength=1.0):
    w = bpy.data.worlds.new("StudioWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (*color_bot, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (*color_top, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_area(name, loc, rot_deg, energy, size, color):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg))
    bpy.context.collection.objects.link(lo)
    return lo


def make_mat(name, color, metallic=0.0, roughness=0.30, coat=0.0, emission=0.0, em_color=None, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*(em_color or color), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def make_procedural_flame_mat(name="ProceduralContinuousFlame"):
    """
    Echter prozeduraler 3D-Noise + Blackbody + Fresnel-Transparenz-Shader für eine
    organische, geschichtete, NICHT überstrahlte kontinuierliche Verbrennungsflamme!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 3.2  # bewusst kontrolliert -> kein weißes Ausbrennen!

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.8, 5.5, 5.5)  # in Strömungsrichtung gestreckt!

    # Zweifach verzerrter 3D-Noise für organische Turbulenz
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = 3.5
    n_warp.inputs["Detail"].default_value = 6.0

    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = "VECTOR"
    mix_vec.inputs["Factor"].default_value = 0.28

    n_main = nt.nodes.new("ShaderNodeTexNoise")
    n_main.inputs["Scale"].default_value = 4.8
    n_main.inputs["Detail"].default_value = 8.0
    n_main.inputs["Roughness"].default_value = 0.62

    # Blackbody-Temperatur-Mapping (950 K tiefes Rot -> 1950 K sattes Bernstein-Orange -> 2800 K Kern!)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 950.0
    mr.inputs["To Max"].default_value = 2650.0

    bb = nt.nodes.new("ShaderNodeBlackbody")

    # Weiche Alpha-Maske (Ränder lösen sich weich auf -> keine harte Geometrie-Kante!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.32
    ramp_a.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_a.color_ramp.elements[1].position = 0.72
    ramp_a.color_ramp.elements[1].color = (0.82, 0.82, 0.82, 1.0)

    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_warp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], mix_vec.inputs["A"])
    nt.links.new(n_warp.outputs["Color"], mix_vec.inputs["B"])
    nt.links.new(mix_vec.outputs["Result"], n_main.inputs["Vector"])

    nt.links.new(n_main.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bb.inputs["Temperature"])
    nt.links.new(bb.outputs["Color"], em.inputs["Color"])

    nt.links.new(n_main.outputs["Fac"], ramp_a.inputs["Fac"])
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(ramp_a.outputs["Color"], mul_a.inputs[0])
    nt.links.new(inv.outputs["Value"], mul_a.inputs[1])

    nt.links.new(mul_a.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_streamline_gradient_mat(name, col_start, col_end, emission=2.6):
    """Aerodynamischer Strömungs-Shader mit weichem Verlauf entlang der Kurve (Spline-Factor-Attribute)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Emission Strength"].default_value = emission
    bsdf.inputs["Alpha"].default_value = 0.88

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "flow_t"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*col_start, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*col_end, 1.0)

    nt.links.new(attr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_revolved_shell(name, profile_xr, phi0_deg, phi1_deg, segs=56, mat=None, cut_mat=None, parent=None):
    """Erzeugt echte dickwandige / hohle Rotationsschalen um die X-Achse (inkl. echter Hohlwellen!)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_p = len(profile_xr)
    p0, p1 = math.radians(phi0_deg), math.radians(phi1_deg)
    full = abs(phi1_deg - phi0_deg) >= 359.5
    steps = segs if full else segs + 1
    rings = []
    for i in range(steps):
        phi = p0 + (p1 - p0) * (i / segs)
        cp, sp = math.cos(phi), math.sin(phi)
        rings.append([bm.verts.new((x, r * cp, r * sp)) for x, r in profile_xr])

    for i in range(segs):
        ra, rb = rings[i], rings[(i + 1) % len(rings)]
        for j in range(n_p):
            j2 = (j + 1) % n_p
            try:
                f = bm.faces.new((ra[j], rb[j], rb[j2], ra[j2]))
                f.smooth = True
                f.material_index = 0
            except ValueError:
                pass
    if not full:
        for cap, flip in [(rings[0], True), (rings[-1], False)]:
            try:
                f = bm.faces.new(list(reversed(cap)) if flip else cap)
                f.smooth = False
                f.material_index = 1 if cut_mat else 0
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    if cut_mat:
        obj.data.materials.append(cut_mat)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def build_bladed_stage(name, x_pos, r_hub, r_tip, n_blades, chord, twist_deg, thickness, mat, parent=None, cutaway=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if not cutaway:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=36,
            radius1=r_hub, radius2=r_hub, depth=chord * 0.90,
            matrix=Matrix.Translation((x_pos, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
    for k in range(n_blades):
        phi = k * (2.0 * math.pi / n_blades)
        if cutaway and (105.0 <= (math.degrees(phi) % 360.0) <= 215.0):
            continue
        rings = []
        for s in range(5):
            u = s / 4.0
            r = r_hub + (r_tip - r_hub) * u
            tw = math.radians(twist_deg * (0.65 + 0.55 * u))
            c = chord * (0.85 + 0.25 * math.sin(math.pi * u))
            th = thickness * (1.0 - 0.35 * u)
            prof = [(-c * 0.5, 0.0), (0.0, th * 0.65), (c * 0.5, 0.0), (0.0, -th * 0.35)]
            ring = []
            for px, py in prof:
                rx = px * math.cos(tw) - py * math.sin(tw)
                rt = px * math.sin(tw) + py * math.cos(tw)
                ring.append(bm.verts.new((
                    x_pos + rx,
                    r * math.cos(phi) - rt * math.sin(phi),
                    r * math.sin(phi) + rt * math.cos(phi)
                )))
            rings.append(ring)
        for s in range(4):
            ra, rb = rings[s], rings[s + 1]
            for j in range(4):
                j2 = (j + 1) % 4
                try:
                    f = bm.faces.new((ra[j], rb[j], rb[j2], ra[j2]))
                    f.smooth = True
                except ValueError:
                    pass
        try:
            bm.faces.new(rings[-1])
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent
    return obj


def add_geonodes_streamline(name, points_xyz, radius_max, mat, parent=None):
    """
    ECHTE BLENDER GEOMETRY NODES STRÖMUNGSKURVE:
    Erzeugt eine geschmeidige NURBS-Kurve, speichert `flow_t` (Spline Parameter Factor)
    als Named Attribute, verjüngt Anfang & Ende dynamisch über FloatCurve + SetCurveRadius
    und wandelt die Kurve per CurveToMesh in ein glattes aerodynamisches Band um!
    """
    cd = bpy.data.curves.new(name + "_Curve", type="CURVE")
    cd.dimensions = "3D"
    sp = cd.splines.new("NURBS")
    sp.points.add(len(points_xyz) - 1)
    for i, (x, y, z) in enumerate(points_xyz):
        sp.points[i].co = (x, y, z, 1.0)
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points_xyz))
    obj = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(obj)
    if parent:
        obj.parent = parent

    mod = obj.modifiers.new("AeroStreamGN", type="NODES")
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    n_res = ng.nodes.new("GeometryNodeResampleCurve")
    n_res.inputs["Count"].default_value = 64

    n_sp = ng.nodes.new("GeometryNodeSplineParameter")
    n_store = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    n_store.data_type = "FLOAT"
    n_store.domain = "POINT"
    n_store.inputs["Name"].default_value = "flow_t"

    # Verjüngung: Spitz am Eintritt (0.0) -> voll in der Mitte -> elegant spitz am Austritt (1.0)
    n_fc = ng.nodes.new("ShaderNodeFloatCurve")
    pts = n_fc.mapping.curves[0].points
    pts[0].location = (0.0, 0.12)
    pts[1].location = (1.0, 0.15)
    pts.new(0.25, 1.0)
    pts.new(0.75, 0.90)
    n_fc.mapping.update()

    n_rad = ng.nodes.new("GeometryNodeSetCurveRadius")
    n_prof = ng.nodes.new("GeometryNodeCurvePrimitiveCircle")
    n_prof.inputs["Resolution"].default_value = 12
    n_prof.inputs["Radius"].default_value = radius_max  # Exakter Profilradius (kein 1.0-m-Blowup!)

    n_c2m = ng.nodes.new("GeometryNodeCurveToMesh")
    n_c2m.inputs["Fill Caps"].default_value = True

    n_mat = ng.nodes.new("GeometryNodeSetMaterial")
    n_mat.inputs["Material"].default_value = mat

    lk = ng.links
    lk.new(n_in.outputs["Geometry"], n_res.inputs["Curve"])
    lk.new(n_res.outputs["Curve"], n_store.inputs["Geometry"])
    lk.new(n_sp.outputs["Factor"], n_store.inputs["Value"])
    lk.new(n_sp.outputs["Factor"], n_fc.inputs["Value"])
    lk.new(n_store.outputs["Geometry"], n_rad.inputs["Curve"])
    lk.new(n_fc.outputs["Value"], n_rad.inputs["Radius"])
    lk.new(n_rad.outputs["Curve"], n_c2m.inputs["Curve"])
    lk.new(n_prof.outputs["Curve"], n_c2m.inputs["Profile Curve"])
    lk.new(n_c2m.outputs["Mesh"], n_mat.inputs["Geometry"])
    lk.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])
    return obj


def build_core_turbofan_assembly(parent, mats, include_shells=True, include_flame=True):
    """Baut das präzise Turbofan-System mit ECHTER GESCHNITTENER HD-HOHLWELLE (kein Vollzylinder!)."""
    if include_shells:
        nac_prof = [
            (-0.35, 1.36), (-0.18, 1.46), (0.35, 1.52), (1.40, 1.50),
            (2.80, 1.38), (3.65, 1.24), (3.65, 1.15), (2.75, 1.28),
            (1.35, 1.38), (0.25, 1.38), (-0.18, 1.32), (-0.35, 1.36)
        ]
        create_revolved_shell("Nacelle", nac_prof, -140.0, 105.0, 56, mats["nacelle"], mats["cut_cobalt"], parent)
        lip_prof = [(-0.42, 1.35), (-0.34, 1.42), (-0.16, 1.46), (-0.16, 1.32), (-0.34, 1.31)]
        create_revolved_shell("IntakeLip", lip_prof, 0.0, 360.0, 64, mats["chrome"], None, parent)

        core_prof = [
            (0.95, 0.68), (1.40, 0.72), (2.70, 0.56), (3.70, 0.64),
            (4.75, 0.66), (5.55, 0.52), (5.55, 0.46), (4.70, 0.58),
            (3.68, 0.56), (2.68, 0.47), (1.40, 0.62), (0.95, 0.62)
        ]
        create_revolved_shell("CoreCasing", core_prof, -140.0, 105.0, 48, mats["core_dark"], mats["cut_amber"], parent)

    # 22-Blatt-Fan + Spinner
    build_bladed_stage("Fan22", 0.35, 0.36, 1.34, 22, 0.46, 34.0, 0.044, mats["fan_ti"], parent)
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.37, radius2=0.03, depth=0.78, location=(-0.10, 0.0, 0.0), rotation=(0.0, -math.pi / 2, 0.0))
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    sp.data.materials.append(mats["steel_dark"])
    sp.parent = parent

    # 7-stufiger Axialverdichter
    comp_xs = [1.18, 1.40, 1.62, 1.84, 2.06, 2.28, 2.50]
    for i, cx in enumerate(comp_xs):
        u = i / (len(comp_xs) - 1)
        build_bladed_stage(f"CompR_{i}", cx, 0.24 + 0.08 * u, 0.62 - 0.16 * u, 24 + i * 2, 0.11, 28.0, 0.018, mats["titanium"], parent)

    # 4-stufige Turbine
    for i, tx in enumerate([3.80, 4.02, 4.26, 4.50]):
        u = i / 3.0
        build_bladed_stage(f"TurbR_{i}", tx, 0.25 - 0.02 * u, 0.46 + 0.12 * u, 28, 0.12, -32.0, 0.020, mats["turbine_bronze"], parent)

    # ECHTE KONZENTRISCHE WELLEN:
    # 1. Innere goldene ND-Welle (LP Shaft, R = 0.085 m, durchgehend Fan -> ND-Turbine)
    lp_prof = [(0.25, 0.002), (4.65, 0.002), (4.65, 0.085), (0.25, 0.085)]
    create_revolved_shell("LP_InnerShaft_Gold", lp_prof, 0.0, 360.0, 36, mats["shaft_gold"], None, parent)

    # 2. ECHTE GESCHNITTENE HD-HOHLWELLE (HP Hollow Shaft: R_innen = 0.125 m, R_außen = 0.175 m, 220° geschnitten damit die goldene ND-Welle im Inneren klar sichtbar ist!)
    hp_hollow_prof = [(1.55, 0.125), (4.08, 0.125), (4.08, 0.175), (1.55, 0.175)]
    create_revolved_shell("HP_HollowOuterShaft", hp_hollow_prof, -130.0, 100.0, 36, mats["hp_shaft_steel"], mats["cut_cobalt"], parent)

    if include_flame:
        # Echter dünnwandiger Hohl-Flammrohr-Querschnitt (Inconel) + 12 Messingdüsen
        liner_prof = [(2.76, 0.47), (3.15, 0.54), (3.64, 0.49), (3.64, 0.46), (3.15, 0.505), (2.76, 0.44)]
        create_revolved_shell("Combustor_HollowLiner", liner_prof, -140.0, 105.0, 40, mats["inconel"], mats["cut_amber"], parent)
        for k in range(12):
            phi = k * (2.0 * math.pi / 12.0)
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=16, radius=0.025, depth=0.16,
                location=(2.82, 0.39 * math.cos(phi), 0.39 * math.sin(phi)),
                rotation=(0.0, math.pi / 2, 0.0)
            )
            nz = bpy.context.active_object
            nz.data.materials.append(mats["brass"])
            nz.parent = parent

        # ORGANISCHES, PROZEDURALES 3D-NOISE + BLACKBODY-FLAMMENVOLUMEN (geschichtete gekrümmte Schale, KEIN Zylinder!)
        flame_prof = [
            (2.86, 0.34), (3.06, 0.47), (3.34, 0.48), (3.64, 0.44),
            (3.74, 0.37), (3.62, 0.29), (3.28, 0.27), (2.96, 0.30)
        ]
        create_revolved_shell("Combustor_ProceduralFlame", flame_prof, -155.0, 155.0, 48, mats["proc_flame"], None, parent)


def make_common_mats():
    return {
        "nacelle": make_mat("NacelleAlabaster", (0.88, 0.90, 0.93), metallic=0.12, roughness=0.24, coat=0.65),
        "chrome": make_mat("ChromeLip", (0.90, 0.92, 0.95), metallic=0.98, roughness=0.10),
        "core_dark": make_mat("CoreGraphite", (0.20, 0.24, 0.30), metallic=0.82, roughness=0.30),
        "cut_cobalt": make_mat("CutCobalt", (0.02, 0.50, 0.85), metallic=0.25, roughness=0.28),
        "cut_amber": make_mat("CutAmber", (0.88, 0.42, 0.06), metallic=0.35, roughness=0.28),
        "fan_ti": make_mat("FanTitanium", (0.22, 0.26, 0.32), metallic=0.88, roughness=0.22, coat=0.3),
        "titanium": make_mat("Titanium", (0.62, 0.67, 0.74), metallic=0.92, roughness=0.22),
        "steel_dark": make_mat("SteelDark", (0.14, 0.17, 0.22), metallic=0.86, roughness=0.32),
        "hp_shaft_steel": make_mat("HPShaftSteel", (0.48, 0.56, 0.68), metallic=0.94, roughness=0.18),
        "shaft_gold": make_mat("LPShaftGold", (0.95, 0.72, 0.18), metallic=0.95, roughness=0.18),
        "turbine_bronze": make_mat("TurbineSuperalloy", (0.76, 0.42, 0.22), metallic=0.90, roughness=0.24),
        "inconel": make_mat("Inconel", (0.22, 0.21, 0.22), metallic=0.86, roughness=0.36),
        "brass": make_mat("Brass", (0.88, 0.66, 0.22), metallic=0.95, roughness=0.20),
        "proc_flame": make_procedural_flame_mat(),
        "stream_cold": make_streamline_gradient_mat("AeroCold", (0.02, 0.68, 0.98), (0.00, 0.42, 0.92), emission=2.4),
        "stream_core": make_streamline_gradient_mat("AeroCore", (0.10, 0.78, 0.95), (0.98, 0.38, 0.04), emission=2.8),
    }


def render_plate_02_vertical_bypass():
    """Designbild 2: Vertikal-diagonales 9:16-Triebwerk auf heller Architektur-Bühne + Geometry Nodes Strömungskurven."""
    sc = setup_cycles(samples=64, transparent_bg=False)
    set_world_color(sc, (0.84, 0.88, 0.93), (0.95, 0.96, 0.98), strength=1.15)
    add_area("KeySoft", (-5.5, -7.0, 5.5), (52, 0, -35), 950.0, 6.0, (1.0, 0.98, 0.95))
    add_area("FillCool", (6.5, -4.5, 2.0), (75, 0, 48), 550.0, 5.0, (0.82, 0.92, 1.0))
    add_area("RimBack", (0.0, 6.5, 4.5), (-58, 0, 180), 700.0, 5.0, (1.0, 1.0, 1.0))

    mats = make_common_mats()
    # VERTIKAL-DIAGONALE 9:16-AUSRICHTUNG (Einlauf OBEN, Austritt UNTEN -> nutzt 100 % des Hochformats!)
    root = bpy.data.objects.new("VerticalEngineRoot", None)
    root.location = (-0.55, 0.0, 2.35)
    root.rotation_euler = Euler((0.0, math.radians(80.0), math.radians(-10.0)))
    bpy.context.collection.objects.link(root)

    build_core_turbofan_assembly(root, mats, include_shells=True, include_flame=True)

    # ECHTE GEOMETRY NODES AERODYNAMISCHE STRÖMUNGSKURVEN (schmiegen sich organisch um den Kern herum!)
    # 8 breite kalte Nebenstrom-Kurven (90 % kalt außen vorbei!)
    for sign in (-1.0, 1.0):
        for layer_i, r_off in enumerate([0.86, 1.02, 1.16, 0.94]):
            y_off = -0.35 - layer_i * 0.10
            pts = [
                (-1.65, y_off * 0.6, sign * (r_off * 0.85)),
                (-0.45, y_off * 0.8, sign * (r_off * 0.95)),
                ( 0.55, y_off,       sign * (r_off * 1.08)),
                ( 1.85, y_off,       sign * (r_off * 1.05)),
                ( 3.25, y_off,       sign * (r_off * 0.96)),
                ( 4.65, y_off * 0.9, sign * (r_off * 0.84)),
                ( 5.95, y_off * 0.8, sign * (r_off * 0.78)),
            ]
            add_geonodes_streamline(f"BypassGN_{sign}_{layer_i}", pts, 0.048, mats["stream_cold"], root)

    # 2 schmale Kern-Strömungskurven (10 % biegen innen in den Verdichter -> verfärben sich Cyan -> Orange!)
    for sign in (-1.0, 1.0):
        pts = [
            (-1.40, -0.20, sign * 0.42),
            ( 0.25, -0.24, sign * 0.46),
            ( 1.35, -0.24, sign * 0.44),
            ( 2.55, -0.22, sign * 0.36),
            ( 3.55, -0.22, sign * 0.38),
            ( 5.25, -0.20, sign * 0.32),
        ]
        add_geonodes_streamline(f"CoreGN_{sign}", pts, 0.028, mats["stream_core"], root)

    cd = bpy.data.cameras.new("VertCam")
    cd.lens = 48.0
    cam = bpy.data.objects.new("VertCam", cd)
    cam.location = (0.25, -10.4, 0.05)
    cam.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    out_p = OUT_DIR / "plate_02_vertical_bypass.jpg"
    sc.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    print("PLATE 02 SAVED:", out_p, flush=True)


def render_plate_03_procedural_combustor():
    """Designbild 3: Isoliertes Verdichter-/Brennkammer-Modul mit prozeduralem Noise+Blackbody-Flammenshader."""
    sc = setup_cycles(samples=64, transparent_bg=False)
    set_world_color(sc, (0.04, 0.055, 0.085), (0.08, 0.11, 0.16), strength=0.75)
    add_area("KeyTop", (2.6, -5.0, 4.5), (52, 0, 8), 650.0, 4.0, (0.95, 0.97, 1.0))
    add_area("RimCool", (3.2, 4.5, 3.8), (-48, 0, 175), 480.0, 3.5, (0.65, 0.85, 1.0))

    # Warmes internes Brennkammer-Licht (kontrolliert, nicht überstrahlt!)
    pl_d = bpy.data.lights.new("CombustorLight", type="POINT")
    pl_d.energy = 110.0
    pl_d.color = (1.0, 0.45, 0.10)
    pl_d.shadow_soft_size = 0.22
    pl = bpy.data.objects.new("CombustorLight", pl_d)
    pl.location = (3.22, -0.35, 0.15)
    bpy.context.collection.objects.link(pl)

    mats = make_common_mats()
    root = bpy.data.objects.new("CombustorRoot", None)
    bpy.context.collection.objects.link(root)
    build_core_turbofan_assembly(root, mats, include_shells=True, include_flame=True)

    # Feine Geometry-Nodes-Strömungskurven, die aus dem Verdichter in die Brennkammer & Turbine laufen
    for sign in (-1.0, 1.0):
        pts = [
            (1.65, -0.22, sign * 0.44),
            (2.35, -0.24, sign * 0.36),
            (2.95, -0.26, sign * 0.39),
            (3.55, -0.24, sign * 0.40),
            (4.35, -0.22, sign * 0.46),
        ]
        add_geonodes_streamline(f"CombFlowGN_{sign}", pts, 0.022, mats["stream_core"], root)

    cd = bpy.data.cameras.new("CombCam")
    cd.lens = 58.0
    cam = bpy.data.objects.new("CombCam", cd)
    cam.location = (3.05, -4.25, 0.32)
    cam.rotation_euler = Euler((math.radians(86.0), 0.0, math.radians(-2.0)))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    out_p = OUT_DIR / "plate_03_procedural_combustor.jpg"
    sc.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    print("PLATE 03 SAVED:", out_p, flush=True)


def render_plate_04_twinspool_rgba():
    """Designbild 4: Isoliertes Zweiwellen-System mit ECHTER GESCHNITTENER HD-HOHLWELLE (RGBA transparent für Remotion!)."""
    sc = setup_cycles(samples=64, transparent_bg=True)
    set_world_color(sc, (0.88, 0.91, 0.95), (0.98, 0.99, 1.0), strength=1.10)
    add_area("KeySoft", (-4.5, -6.5, 5.5), (50, 0, -28), 950.0, 5.5, (1.0, 0.98, 0.95))
    add_area("FillCool", (6.0, -5.0, 1.5), (78, 0, 42), 550.0, 5.0, (0.82, 0.92, 1.0))
    add_area("RimBack", (0.5, 6.0, 4.0), (-55, 0, 180), 650.0, 4.5, (1.0, 1.0, 1.0))

    mats = make_common_mats()
    # Diagonale 9:16-Komposition (Fan oben-links -> Verdichter Mitte -> Turbine unten-rechts, OHNE Gehäuse!)
    root = bpy.data.objects.new("TwinSpoolRoot", None)
    root.location = (-1.15, 0.0, 1.65)
    root.rotation_euler = Euler((math.radians(10.0), math.radians(52.0), math.radians(-14.0)))
    bpy.context.collection.objects.link(root)

    build_core_turbofan_assembly(root, mats, include_shells=False, include_flame=False)

    cd = bpy.data.cameras.new("TwinCam")
    cd.lens = 50.0
    cam = bpy.data.objects.new("TwinCam", cd)
    cam.location = (0.05, -8.6, 0.0)
    cam.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0))
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    out_p = OUT_DIR / "plate_04_twinspool_rgba.png"
    sc.render.filepath = str(out_p)
    bpy.ops.render.render(write_still=True)
    print("PLATE 04 RGBA SAVED:", out_p, flush=True)


if __name__ == "__main__":
    render_plate_02_vertical_bypass()
    render_plate_03_procedural_combustor()
    render_plate_04_twinspool_rgba()
    print("ALL 3 V3 CYCLES DESIGN PLATES COMPLETE!", flush=True)
