"""
build_bypass_v4_scene.py – Wisonaut V4 Bewegungsprobe (1080×1920, 30 fps, 20,00 s = 600 Frames).

Thema: „Warum fliegt der größte Teil der Luft außen am Triebwerkskern vorbei?“
Exakt synchronisiert auf die realen Whisper-Wortzeitmarken (produktion/flugzeugtriebwerk-v4-sequenz/audio/captions.json):
  - Szene 1 (F001–F137, 0.00–4.57s): Alltagswelt – A350 (mit VOLLSTÄNDIGEN Original-Texturen!) in heller 3D-Wolkenwelt
  - Szene 2 (F138–F223, 4.60–7.43s): Annäherung – Kamera fährt ans rechte Triebwerk, Fan rotiert, Luft wird ab F138 („saugt“) angesaugt
  - Szene 3 (F205–F247, 6.83–8.23s): Enthüllung – Verkleidung öffnet sich per technischem Schnitt, exakt ab F224 („teilt“) spaltet sich derselbe Luftstrom!
  - Szene 4 (F248–F424, 8.27–14.13s): Aha-Moment – 9 einzigartige Geometry-Nodes-Kurven strömen kalt außen am Kern vorbei (~90 % Luftmasse), 2 schmale Kernkurven biegen in den Verdichter (~10 %)
  - Szene 5 (F433–F600, 14.43–20.00s): Auflösung – Kamera folgt dem beschleunigten Außenstrom nach hinten, dann Pull-back: A350 beschleunigt durch die Wolken nach vorn!

Modi:
  --blocking   Baut & speichert .blend + rendert schnelles bewegtes Blocking (540×960, 10 fps = 200 Frames, EEVEE Next) + 20-Frame-Kontaktbogen
  --render     Rendert alle 600 nativen 1080×1920 Cycles-Metal-GPU-Frames (20 Samples, AgX, GPU OIDN, automatische Cache-Invalidierung!)
"""
from __future__ import annotations

import math
import random
import subprocess
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz")
A350_GLB = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/assets/A350_nologo.glb")
FRAMES_DIR = OUT_DIR / "frames_cycles"
BLOCKING_DIR = OUT_DIR / "frames_blocking"
BLEND_PATH = OUT_DIR / "turbofan_bypass_v4.blend"

for d in (OUT_DIR, FRAMES_DIR, BLOCKING_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 600  # 20.00 s


def iter_fcurves(act):
    if hasattr(act, "fcurves"):
        yield from act.fcurves
    else:
        for layer in getattr(act, "layers", []):
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    yield from getattr(bag, "fcurves", [])


def enable_cycles_gpu(sc, samples: int = 20):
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
    sc.cycles.adaptive_threshold = 0.04
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.render.use_persistent_data = True


def setup_scene_base():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    enable_cycles_gpu(sc, samples=20)

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.05

    # Dezenter filmischer Fog Glow für Sonnenlicht auf Wolken, Strömungen & Brennkammer
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 1.5
        gl.size = 7
        gl.mix = -0.55
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    return sc


def setup_sunlit_sky_and_lights(sc):
    # Heller, frischer, stilisierter Tageshimmel (kein dunkles Marineblau mehr!)
    w = bpy.data.worlds.new("SunlitSkyWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.48, 0.72, 0.96, 1.0)  # sattes Horizont-Himmelblau
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (0.34, 0.62, 0.94, 1.0)  # leuchtendes Tagesblau (starker Kontrast zu weißen Wolken!)
    ramp.color_ramp.elements[2].position = 0.90
    ramp.color_ramp.elements[2].color = (0.09, 0.28, 0.72, 1.0)  # tiefes Azurblau oben

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warmes Sonnenlicht schräg von vorne-oben-rechts (modelliert Wolken, Flügel & Triebwerk plastisch!)
    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.94, 0.84)
    sun_d.angle = math.radians(1.6)
    sun = bpy.data.objects.new("SunKey", sun_d)
    sun.rotation_euler = Euler((math.radians(52.0), math.radians(-16.0), math.radians(-32.0)))
    bpy.context.collection.objects.link(sun)

    # Kühles Himmels-Aufhelllicht für Schatten im geöffneten Triebwerk
    fill_d = bpy.data.lights.new("EngineFill", type="AREA")
    fill_d.energy = 650.0
    fill_d.size = 6.0
    fill_d.color = (0.82, 0.92, 1.0)
    fill = bpy.data.objects.new("EngineFill", fill_d)
    fill.location = (18.5, 4.0, 2.5)
    fill.rotation_euler = Euler((math.radians(78.0), 0.0, math.radians(90.0)))
    bpy.context.collection.objects.link(fill)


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


def make_cloud_mat():
    """Weiches, stilisiertes, sonnendurchflutetes Wolkenmaterial mit Subsurface-Anmutung."""
    mat = bpy.data.materials.new("StylizedCloudMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.97, 0.98, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.45
    return mat


def make_procedural_flame_mat():
    """Organischer 3D-Noise + Blackbody-Shader für die heiße Kern-Brennkammer (kein weißes Ausbrennen!)."""
    mat = bpy.data.materials.new("CoreProceduralFlame")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 3.8

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 5.2, 5.2)

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 4.6
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.6

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 1000.0
    mr.inputs["To Max"].default_value = 2500.0

    bb = nt.nodes.new("ShaderNodeBlackbody")

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.34
    ramp_a.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_a.color_ramp.elements[1].position = 0.72
    ramp_a.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1.0)

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bb.inputs["Temperature"])
    nt.links.new(bb.outputs["Color"], em.inputs["Color"])
    nt.links.new(n1.outputs["Fac"], ramp_a.inputs["Fac"])
    nt.links.new(ramp_a.outputs["Color"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_stream_mat(name, col_a, col_b, emission=2.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Emission Strength"].default_value = emission
    bsdf.inputs["Alpha"].default_value = 0.90

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "flow_t"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)

    nt.links.new(attr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_animated_cloud_world(cloud_mat):
    """
    Räumliche, mehrschichtige 3D-Wolkenwelt (Vorder-, Mittel- & Hintergrund), die kontinuierlich
    an dem fliegenden A350 vorbeizieht und ab F480 (Szene 5b) spürbar schneller vorbeischießt -> echte Flugbewegung!
    """
    cloud_root = bpy.data.objects.new("CloudWorld_Rig", None)
    bpy.context.collection.objects.link(cloud_root)

    rng = random.Random(42)
    # 44 geschichtete stilisierte Kumulus-Wolkengruppen (NIEMALS im Kamerakorridor X in [-20..38] bei Z > -8!)
    cloud_specs = []
    for i in range(44):
        cy = rng.uniform(-70.0, 280.0)
        layer = i % 3
        if layer == 0:
            # Nahe Wolkendecke unter dem Flugzeug (Z < -11 -> kein Kamera-Clipping!)
            cx = rng.uniform(-65.0, 45.0)
            cz = rng.uniform(-22.0, -11.5)
            sc = rng.uniform(4.2, 8.2)
        elif layer == 1:
            # Sichtbare Hintergrund-Wolken links vom Rumpf (X < -24)
            cx = rng.uniform(-95.0, -26.0)
            cz = rng.uniform(-6.0, 20.0)
            sc = rng.uniform(5.5, 11.0)
        else:
            # Hohe Wolkenbänke im Himmel (Z > 15)
            cx = rng.uniform(-95.0, 40.0)
            cz = rng.uniform(16.0, 36.0)
            sc = rng.uniform(6.5, 12.0)
        cloud_specs.append((cx, cy, cz, sc))

    # Kombiniere alle Wolken-Puffs in einem einzigen sauberen Mesh -> superschnell im Render!
    mesh = bpy.data.meshes.new("StylizedCloudsMesh")
    bm = bmesh.new()
    for cx, cy, cz, sc in cloud_specs:
        # Jede Wolke besteht aus 4–6 weich überlappenden Ellipsoiden
        n_puffs = rng.randint(4, 6)
        for p in range(n_puffs):
            ox = rng.uniform(-sc * 0.9, sc * 0.9)
            oy = rng.uniform(-sc * 1.1, sc * 1.1)
            oz = rng.uniform(-sc * 0.25, sc * 0.35)
            pr = sc * rng.uniform(0.55, 0.95)
            mat_t = Matrix.Translation((cx + ox, cy + oy, cz + oz)) @ Matrix.Diagonal((pr * 1.25, pr * 1.45, pr * 0.62, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mat_t)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    clouds = bpy.data.objects.new("StylizedClouds", mesh)
    clouds.data.materials.append(cloud_mat)
    clouds.parent = cloud_root
    bpy.context.collection.objects.link(clouds)

    # Kontinuierliche Rückwärtsbewegung der Wolken (-Y) -> in Szene 5b (F480..600) spürbare Beschleunigung!
    for fr, y_pos in [(1, 0.0), (138, -46.0), (430, -142.0), (495, -166.0), (600, -238.0)]:
        cloud_root.location = (0.0, y_pos, 0.0)
        cloud_root.keyframe_insert(data_path="location", frame=fr)
    if cloud_root.animation_data and cloud_root.animation_data.action:
        for fc in iter_fcurves(cloud_root.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    return cloud_root


def create_revolved_shell(name, profile_xr, phi0_deg, phi1_deg, segs=56, mat=None, cut_mat=None, parent=None):
    """Rotationsschale um lokale X-Achse."""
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
            bm, cap_ends=True, cap_tris=False, segments=32,
            radius1=r_hub, radius2=r_hub, depth=chord * 0.90,
            matrix=Matrix.Translation((x_pos, 0.0, 0.0)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
    for k in range(n_blades):
        phi = k * (2.0 * math.pi / n_blades)
        phi_d = ((math.degrees(phi) + 180.0) % 360.0) - 180.0
        if cutaway and (-72.0 <= phi_d <= 72.0):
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


def add_animated_geonodes_stream(name, points_xyz, radius_max, mat, parent, trim_start_keys, trim_end_keys):
    """
    ECHTE KONTINUIERLICHE GEOMETRY-NODES-STRÖMUNGSBAHN MIT ANIMIERTEM `Trim Curve`!
    Der Zuschauer verfolgt EXAKT DENSELBEN Luftstrom beim Ansaugen -> Teilen -> Vorbeiströmen -> Beschleunigen!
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
    obj.parent = parent

    mod = obj.modifiers.new("AeroTrimGN", type="NODES")
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput")
    n_out = ng.nodes.new("NodeGroupOutput")
    n_res = ng.nodes.new("GeometryNodeResampleCurve")
    n_res.inputs["Count"].default_value = 72

    # Trim Curve animiert kontinuierlich Start & End (0.0 -> 1.0) exakt nach Whisper-Wortzeitmarken!
    n_trim = ng.nodes.new("GeometryNodeTrimCurve")
    n_trim.mode = "FACTOR"
    for fr, v in trim_start_keys:
        n_trim.inputs["Start"].default_value = v
        n_trim.inputs["Start"].keyframe_insert(data_path="default_value", frame=fr)
    for fr, v in trim_end_keys:
        n_trim.inputs["End"].default_value = v
        n_trim.inputs["End"].keyframe_insert(data_path="default_value", frame=fr)

    n_sp = ng.nodes.new("GeometryNodeSplineParameter")
    n_store = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    n_store.data_type = "FLOAT"
    n_store.domain = "POINT"
    n_store.inputs["Name"].default_value = "flow_t"

    n_fc = ng.nodes.new("ShaderNodeFloatCurve")
    pts = n_fc.mapping.curves[0].points
    pts[0].location = (0.0, 0.14)
    pts[1].location = (1.0, 0.18)
    pts.new(0.22, 1.0)
    pts.new(0.78, 0.92)
    n_fc.mapping.update()

    n_rad = ng.nodes.new("GeometryNodeSetCurveRadius")
    n_prof = ng.nodes.new("GeometryNodeCurvePrimitiveCircle")
    n_prof.inputs["Resolution"].default_value = 10
    n_prof.inputs["Radius"].default_value = radius_max

    n_c2m = ng.nodes.new("GeometryNodeCurveToMesh")
    n_c2m.inputs["Fill Caps"].default_value = True
    n_mat = ng.nodes.new("GeometryNodeSetMaterial")
    n_mat.inputs["Material"].default_value = mat

    lk = ng.links
    lk.new(n_in.outputs["Geometry"], n_res.inputs["Curve"])
    lk.new(n_res.outputs["Curve"], n_trim.inputs["Curve"])
    lk.new(n_trim.outputs["Curve"], n_store.inputs["Geometry"])
    lk.new(n_sp.outputs["Factor"], n_store.inputs["Value"])
    lk.new(n_sp.outputs["Factor"], n_fc.inputs["Value"])
    lk.new(n_store.outputs["Geometry"], n_rad.inputs["Curve"])
    lk.new(n_fc.outputs["Value"], n_rad.inputs["Radius"])
    lk.new(n_rad.outputs["Curve"], n_c2m.inputs["Curve"])
    lk.new(n_prof.outputs["Curve"], n_c2m.inputs["Profile Curve"])
    lk.new(n_c2m.outputs["Mesh"], n_mat.inputs["Geometry"])
    lk.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])
    return obj


def build_a350_and_hero_engine(mats):
    """
    Importiert A350_nologo.glb unter VOLLSTÄNDIGEM ERHALT aller Original-Texturen & Materialien!
    Entfernt sauber die schlichte rechte Triebwerksgondel des A350 und setzt exakt dort
    unser animiertes Hero-Cutaway-Triebwerk mit 11 einzigartigen Geometry-Nodes-Strömungskurven ein!
    """
    a350_rig = bpy.data.objects.new("A350_HeroRig", None)
    bpy.context.collection.objects.link(a350_rig)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(A350_GLB))
    for o in [x for x in bpy.data.objects if x not in before]:
        if o.parent is None:
            o.parent = a350_rig
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = True
            # ORIGINAL-MATERIAL & TEXTUR BEHALTEN! Nur dezenten Luftfahrt-Klarlack ergänzen!
            for slot in o.material_slots:
                if slot.material and slot.material.use_nodes:
                    bsdf = slot.material.node_tree.nodes.get("Principled BSDF")
                    if bsdf:
                        bsdf.inputs["Roughness"].default_value = 0.24
                        if "Coat Weight" in bsdf.inputs:
                            bsdf.inputs["Coat Weight"].default_value = 0.55
            # Rechte schlichte Gondel-Polygone vollständig entfernen (inkl. Einlauflippe bis Y=13.2!)
            bm = bmesh.new()
            bm.from_mesh(o.data)
            del_faces = []
            for f in bm.faces:
                c = f.calc_center_median()
                if 7.35 < c.x < 12.30 and -1.5 < c.y < 13.5 and c.z < -0.10:
                    del_faces.append(f)
            if del_faces:
                bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(o.data)
            bm.free()

    # Subtile, lebendige Flugbewegung des A350 (leichtes aerodynamisches Gleiten + Vorwärts-Schub ab F500!)
    for fr, loc, rot in [
        (1,   (0.0,  0.0, 0.0),  (math.radians(1.2), math.radians(-2.2), 0.0)),
        (135, (0.0,  0.0, 0.35), (math.radians(0.8), math.radians(-0.8), 0.0)),
        (220, (0.0,  0.0, 0.0),  (0.0, 0.0, 0.0)),
        (495, (0.0,  0.0, 0.0),  (0.0, 0.0, 0.0)),
        (600, (0.0, 14.0, 2.2),  (math.radians(4.5), math.radians(1.5), 0.0)),
    ]:
        a350_rig.location = loc
        a350_rig.rotation_euler = Euler(rot)
        a350_rig.keyframe_insert(data_path="location", frame=fr)
        a350_rig.keyframe_insert(data_path="rotation_euler", frame=fr)

    # HERO CUTAWAY TURBOFAN exakt unter dem rechten Flügel (lokales +X = nach hinten -Y, Einlauf zeigt nach +Y vorn!)
    # Rotation Z = -90°: lokales +X -> Welt -Y (nach hinten!), lokales -Y -> Welt +X (zur Kamera rechts vom Flügel!)
    eng = bpy.data.objects.new("HeroTurbofan_Mount", None)
    eng.location = (9.75, 8.95, -1.78)
    eng.rotation_euler = Euler((0.0, 0.0, -math.pi / 2.0))
    eng.scale = (1.12, 1.12, 1.12)
    eng.parent = a350_rig
    bpy.context.collection.objects.link(eng)

    # Zwei konzentrische Wellen-Rigs (LP innen golden -> Fan; HP außen geschnittene Hohlwelle -> Verdichter)
    lp_rig = bpy.data.objects.new("LP_Rig", None)
    lp_rig.parent = eng
    bpy.context.collection.objects.link(lp_rig)

    hp_rig = bpy.data.objects.new("HP_Rig", None)
    hp_rig.parent = eng
    bpy.context.collection.objects.link(hp_rig)

    # Glaubwürdige Rotation (beschleunigt spürbar bei „beschleunigt“ F460..600!)
    for rig, r_mid, r_end in [(lp_rig, 78.0, 118.0), (hp_rig, -125.0, -195.0)]:
        for fr, turns in [(1, 0.0), (450, r_mid), (600, r_end)]:
            rig.rotation_euler = Euler((turns * math.pi, 0.0, 0.0))
            rig.keyframe_insert(data_path="rotation_euler", frame=fr)

    # Aerodynamischer weiß-grauer Flügel-Pylon (verbindet Triebwerk sauber mit der Tragfläche -> kein schwarzer Klotz!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.85, 0.0, 1.55))
    pyl = bpy.context.active_object
    pyl.name = "Engine_AeroPylon"
    pyl.scale = (3.4, 0.42, 0.95)
    for p in pyl.data.polygons:
        p.use_smooth = True
    pyl.data.materials.append(mats["pylon_white"])
    pyl.parent = eng

    # 1. Äußere Triebwerksgondel: Cutaway-Fenster auf lokal +Y (-68°..+68°) -> zeigt EXAKT zur Kamera (+X)!
    nac_prof = [
        (-0.35, 1.36), (-0.18, 1.46), (0.35, 1.52), (1.40, 1.50),
        (2.80, 1.38), (3.65, 1.24), (3.65, 1.15), (2.75, 1.28),
        (1.35, 1.38), (0.25, 1.38), (-0.18, 1.32), (-0.35, 1.36)
    ]
    create_revolved_shell("Nacelle_Fixed", nac_prof, 68.0, 292.0, 72, mats["nacelle_blue"], mats["cut_cobalt"], eng)
    lip_prof = [(-0.44, 1.34), (-0.36, 1.42), (-0.16, 1.47), (-0.16, 1.31), (-0.36, 1.30)]
    create_revolved_shell("Intake_Lip", lip_prof, 0.0, 360.0, 96, mats["chrome"], None, eng)

    # Animierte Verkleidungs-Klappe (-68°..+68°): ZU in S1 & S2 (F1..204), öffnet sauber ab F205..238, schließt sanft ab F530..560!
    cover = create_revolved_shell("Nacelle_CutawayDoor", nac_prof, -68.0, 68.0, 24, mats["nacelle_blue"], mats["cut_cobalt"], eng)
    for fr, loc, rot, scv in [
        (1,   (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0), 1.0),
        (204, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0), 1.0),
        (238, (0.0, 3.8, 3.2),   (math.radians(32.0), 0.0, 0.0), 0.02),
        (525, (0.0, 3.8, 3.2),   (math.radians(32.0), 0.0, 0.0), 0.02),
        (560, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0), 1.0),
        (600, (0.0, 0.0, 0.0),   (0.0, 0.0, 0.0), 1.0),
    ]:
        cover.location = loc
        cover.rotation_euler = Euler(rot)
        cover.scale = (scv, scv, scv)
        cover.keyframe_insert(data_path="location", frame=fr)
        cover.keyframe_insert(data_path="rotation_euler", frame=fr)
        cover.keyframe_insert(data_path="scale", frame=fr)

    # 2. Inneres Kerngehäuse (ebenfalls auf +Y Kamera-Seite -65°..+65° offen geschnitten!)
    core_prof = [
        (0.95, 0.68), (1.40, 0.72), (2.70, 0.56), (3.70, 0.64),
        (4.75, 0.66), (5.55, 0.52), (5.55, 0.46), (4.70, 0.58),
        (3.68, 0.56), (2.68, 0.47), (1.40, 0.62), (0.95, 0.62)
    ]
    create_revolved_shell("Core_Casing", core_prof, 65.0, 295.0, 48, mats["core_dark"], mats["cut_amber"], eng)

    # 3. 22-Blatt-Titan-Fan + Spinner mit weißer Spirale
    build_bladed_stage("HeroFan22", 0.35, 0.36, 1.34, 22, 0.46, 34.0, 0.044, mats["fan_ti"], lp_rig)
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.37, radius2=0.03, depth=0.78, location=(-0.10, 0.0, 0.0), rotation=(0.0, -math.pi / 2, 0.0))
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    sp.data.materials.append(mats["steel_dark"])
    sp.parent = lp_rig
    for k in range(9):
        u = k / 8.0
        ang = u * 2.3 * math.pi
        r = 0.32 * (1.0 - 0.78 * u)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.034, location=(0.22 - 0.58 * u, r * math.cos(ang), r * math.sin(ang)))
        d = bpy.context.active_object
        d.data.materials.append(mats["white_spiral"])
        d.parent = lp_rig

    build_bladed_stage("Bypass_OGVs", 0.92, 0.68, 1.34, 28, 0.20, -12.0, 0.022, mats["titanium"], eng, cutaway=True)

    # 4. 7-stufiger Axialverdichter, prozedurale Brennkammer, 4-stufige Turbine & ECHTE HOHLWELLE
    for i, cx in enumerate([1.18, 1.40, 1.62, 1.84, 2.06, 2.28, 2.50]):
        u = i / 6.0
        build_bladed_stage(f"Comp_{i}", cx, 0.24 + 0.08 * u, 0.62 - 0.16 * u, 24 + i * 2, 0.11, 28.0, 0.018, mats["titanium"], lp_rig if i < 2 else hp_rig)
    for i, tx in enumerate([3.80, 4.02, 4.26, 4.50]):
        u = i / 3.0
        build_bladed_stage(f"Turb_{i}", tx, 0.25 - 0.02 * u, 0.46 + 0.12 * u, 28, 0.12, -32.0, 0.020, mats["turbine_bronze"], hp_rig if i < 2 else lp_rig)

    # Echte konzentrische Wellen (innere goldene ND-Welle + ECHTE geschnittene HD-Hohlwelle!)
    create_revolved_shell("LP_InnerShaft", [(0.25, 0.002), (4.65, 0.002), (4.65, 0.085), (0.25, 0.085)], 0.0, 360.0, 32, mats["shaft_gold"], None, lp_rig)
    create_revolved_shell("HP_HollowShaft", [(1.55, 0.125), (4.08, 0.125), (4.08, 0.175), (1.55, 0.175)], 65.0, 295.0, 32, mats["hp_steel"], mats["cut_cobalt"], hp_rig)

    # Prozedurale kontinuierliche Brennkammerflamme
    flame_prof = [(2.86, 0.34), (3.06, 0.47), (3.34, 0.48), (3.64, 0.44), (3.74, 0.37), (3.62, 0.29), (3.28, 0.27), (2.96, 0.30)]
    create_revolved_shell("Combustor_Flame", flame_prof, -150.0, 150.0, 44, mats["proc_flame"], None, eng)

    # Schubdüsen-Konus
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.34, radius2=0.04, depth=1.25, location=(5.25, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    pc = bpy.context.active_object
    pc.data.materials.append(mats["steel_dark"])
    pc.parent = eng

    # 5. EINHEITLICHES, KONTINUIERLICHES GEOMETRY-NODES-STRÖMUNGSSYSTEM (11 EINZIGARTIGE KURVEN – NULL ÜBERLAPPUNG!):
    # Exakt synchron zu:
    #   F138 (4.60s „saugt“): Trim End startet 0.0 -> 0.36 (Luft strömt in den Fan!)
    #   F224 (7.48s „teilt“): Trim End überschreitet Splitter-Lippe 0.36 -> 0.85 (9 kalte Kurven außen, 2 warme innen!)
    #   F433 (14.43s „beschleunigt“): Trim End schießt auf 1.0 + Trim Start folgt sanft -> sichtbare Beschleunigung hinten!
    bypass_specs = [
        # 9 einzigartige Bahnen OBEN (+46°..+96°) & UNTEN (-96°..-46°) -> Kern 100 % unverdeckt, NULL Gondel-Clipping!
        (0.84,  48.0), (0.96,  58.0), (1.04,  70.0), (0.88,  82.0), (1.00,  94.0),
        (0.84, -48.0), (0.96, -60.0), (1.04, -74.0), (0.88, -88.0),
    ]
    for idx, (rb, phi_d) in enumerate(bypass_specs):
        phi = math.radians(phi_d)
        cp, sp_v = math.cos(phi), math.sin(phi)
        dt = (idx % 3) * 3
        # Streng INNERHALB der Einlauflippe (r*0.72 -> r*0.78 -> Spreizung um den Kern auf r*0.98 < 1.15 m Innenwand!)
        pts = [
            (-4.2, (rb * 0.80) * cp, (rb * 0.80) * sp_v),  # u=0.0: weit VOR dem Einlauf sichtbar!
            (-1.6, (rb * 0.72) * cp, (rb * 0.72) * sp_v),  # u=0.22: klares Ansaugen vor dem Fan!
            ( 0.30, (rb * 0.80) * cp, (rb * 0.80) * sp_v), # u=0.38: Fan-Ebene (null Gondel-Clipping!)
            ( 1.15, (rb * 0.98) * cp, (rb * 0.98) * sp_v), # u=0.46: Splitter-Aufteilung nach AUSSEN!
            ( 2.60, (rb * 0.96) * cp, (rb * 0.96) * sp_v), # u=0.62: Außen am Kern vorbei
            ( 4.40, (rb * 0.86) * cp, (rb * 0.86) * sp_v), # u=0.80: Austrittsdüse
            ( 8.60, (rb * 0.76) * cp, (rb * 0.76) * sp_v), # u=1.00: Beschleunigter Strahl weit nach hinten!
        ]
        t_start = [(1, 0.0), (130 + dt, 0.0), (430 + dt, 0.05), (510 + dt, 0.25), (600, 0.38)]
        t_end   = [(1, 0.0), (129 + dt, 0.0), (218 + dt, 0.38), (345 + dt, 0.82), (435 + dt, 0.88), (505 + dt, 1.0), (600, 1.0)]
        add_animated_geonodes_stream(f"BypassFlowGN_{idx}", pts, 0.048, mats["stream_cold"], eng, t_start, t_end)

    # 2 schmale Kern-Kurven (~10 % Luftmasse – starten aus DEMSELBEN Ansaugstrom & biegen bei F224 sauber in den Verdichter!)
    for idx, phi_d in enumerate([-18.0, 18.0]):
        phi = math.radians(phi_d)
        cp, sp_v = math.cos(phi), math.sin(phi)
        dt = idx * 5
        pts = [
            (-3.0, 0.65 * cp, 0.65 * sp_v),  # derselbe Ansaugbereich vor dem Fan!
            (-1.0, 0.52 * cp, 0.52 * sp_v),
            ( 0.35, 0.48 * cp, 0.48 * sp_v), # Fan-Ebene
            ( 1.05, 0.44 * cp, 0.44 * sp_v), # Splitter-Aufteilung nach INNEN!
            ( 2.25, 0.37 * cp, 0.37 * sp_v), # Verdichter (eng!)
            ( 3.45, 0.39 * cp, 0.39 * sp_v), # Brennkammer
            ( 6.60, 0.32 * cp, 0.32 * sp_v), # Heißer Kernstrahl hinten
        ]
        t_start = [(1, 0.0), (140 + dt, 0.0), (450 + dt, 0.10), (600, 0.38)]
        t_end   = [(1, 0.0), (139 + dt, 0.0), (224 + dt, 0.38), (370 + dt, 0.60), (425 + dt, 0.84), (510 + dt, 1.0), (600, 1.0)]
        add_animated_geonodes_stream(f"CoreFlowGN_{idx}", pts, 0.024, mats["stream_core"], eng, t_start, t_end)

    return a350_rig, eng


def setup_cinematic_camera(sc):
    """
    Durchgehend motivierte, flüssige 5-Szenen-Kameraregie (KEINE statischen 18-s-Phasen, KEINE unmotivierten Sprünge!):
      - S1 (F001–F137): 3/4-Frontflug in der hellen Wolkenwelt – A350 & rechtes Triebwerk im Bild
      - S2 (F138–F223): Motivierter Bogen ans rechte Triebwerk – Fan & Ansaugen groß im Bild
      - S3 (F224–F265): Fließender Schwenk auf schräg-seitliche Enthüllung während Verkleidung öffnet & Strom sich teilt
      - S4a (F266–F368): Klarer 3/4-Schnittblick auf 9 kalte Nebenstrom-Kurven außen am Kern
      - S4b (F369–F430): Fokus-Push auf Splitter & engen Verdichter-Kern („Nur etwa zehn Prozent gehen hinein“)
      - S5a (F431–F505): Dynamische Verfolgung des breiten Außenstroms zur Austrittsdüse („nach hinten beschleunigt“)
      - S5b (F506–F600): Pull-Back & elegante Perspektive auf den vorwärts beschleunigenden A350 in der Wolkenwelt!
    """
    target = bpy.data.objects.new("V4CamTarget", None)
    bpy.context.collection.objects.link(target)

    cd = bpy.data.cameras.new("V4HeroCam")
    cd.lens = 38.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.1
    cd.clip_end = 1000.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("V4HeroCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Hero-Triebwerk sitzt bei (9.75, 8.95, -1.78), Einlauf bei Y=+9.4, Mitte bei Y=+6.2, Austritt bei Y=+2.5!
    keys = [
        # S1 (Alltagswelt): A350 gleitet majestätisch durch helle sonnige 3D-Wolken (Triebwerk bereits Hero-Anker!)
        (1,   (29.0, 35.0,  2.2), ( 6.5,  6.5, -0.8), 34.0),
        (137, (20.5, 22.5, -0.4), ( 9.6,  8.8, -1.7), 42.0),
        # S2 (Annäherung & „saugt“): Weiter vorne am Einlauf -> klare Sicht in den Fan, Luftkurven strömen von vorn hinein!
        (185, (14.5, 20.5, -1.0), ( 9.7,  9.0, -1.8), 46.0),
        (223, (17.5, 13.0, -0.8), ( 9.7,  7.5, -1.8), 42.0),
        # S3 (Enthüllung & „teilt“): Weiter 3/4-Schnittblick -> gesamtes geöffnetes Triebwerk + Teilung sauber im 9:16-Bild!
        (260, (21.2,  7.5, -0.2), ( 9.7,  6.2, -1.8), 36.0),
        # S4a (90 % kalt außen vorbei): Ruhige, übersichtliche Fahrt am geöffneten Bypass-Kanal entlang!
        (368, (21.8,  5.0, -0.4), ( 9.7,  5.6, -1.8), 36.0),
        # S4b (10 % in den Kern): Gezielter Fokus-Push auf Splitter-Lippe & engen Verdichter!
        (425, (17.2,  6.8, -0.8), ( 9.7,  6.8, -1.8), 46.0),
        # S5a (Außenstrom nach hinten beschleunigt): Bleibt SAUBER AUSSEN & UNTERHALB des Flügels (KEIN Flügel-Crash!)
        (495, (20.8, -1.8, -2.4), ( 9.7,  2.6, -1.8), 38.0),
        # S5b (80 % Schub -> eleganter 3/4-Heck-Pull-back, A350 beschleunigt frei nach vorn in die Wolken!)
        (545, (26.5, -7.5, -2.6), ( 8.0,  6.5, -0.8), 34.0),
        (600, (35.0, -14.5, -1.2), ( 4.5, 16.0,  1.2), 32.0),
    ]
    for fr, cloc, tloc, lens in keys:
        cam.location = cloc
        cam.keyframe_insert(data_path="location", frame=fr)
        target.location = tloc
        target.keyframe_insert(data_path="location", frame=fr)
        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=fr)


def build_and_save():
    sc = setup_scene_base()
    setup_sunlit_sky_and_lights(sc)
    mats = {
        "cloud": make_cloud_mat(),
        "pylon_white": make_mat("PylonWhite", (0.86, 0.88, 0.91), metallic=0.15, roughness=0.26, coat=0.55),
        "nacelle_blue": make_mat("NacelleNavy", (0.14, 0.22, 0.34), metallic=0.45, roughness=0.22, coat=0.75),
        "chrome": make_mat("ChromeLip", (0.90, 0.92, 0.95), metallic=0.98, roughness=0.10),
        "core_dark": make_mat("CoreGraphite", (0.16, 0.19, 0.24), metallic=0.85, roughness=0.28),
        "cut_cobalt": make_mat("CutCobalt", (0.04, 0.56, 0.92), metallic=0.25, roughness=0.26),
        "cut_amber": make_mat("CutAmber", (0.92, 0.44, 0.06), metallic=0.35, roughness=0.26),
        "fan_ti": make_mat("FanTitanium", (0.20, 0.24, 0.30), metallic=0.90, roughness=0.22, coat=0.35),
        "titanium": make_mat("Titanium", (0.64, 0.68, 0.74), metallic=0.92, roughness=0.22),
        "steel_dark": make_mat("SteelDark", (0.12, 0.14, 0.18), metallic=0.86, roughness=0.32),
        "hp_steel": make_mat("HPHollowSteel", (0.48, 0.58, 0.70), metallic=0.94, roughness=0.18),
        "shaft_gold": make_mat("LPShaftGold", (0.95, 0.72, 0.18), metallic=0.95, roughness=0.18),
        "turbine_bronze": make_mat("TurbineBronze", (0.78, 0.42, 0.20), metallic=0.90, roughness=0.24),
        "white_spiral": make_mat("WhiteSpiral", (0.98, 0.98, 0.98), roughness=0.22, emission=0.4),
        "proc_flame": make_procedural_flame_mat(),
        "stream_cold": make_stream_mat("StreamCold", (0.04, 0.76, 1.0), (0.00, 0.48, 0.96), emission=2.6),
        "stream_core": make_stream_mat("StreamCore", (0.18, 0.80, 0.98), (1.0, 0.40, 0.04), emission=3.0),
    }
    build_animated_cloud_world(mats["cloud"])
    build_a350_and_hero_engine(mats)
    setup_cinematic_camera(sc)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print("SAVED V4 UNIFIED BLEND:", BLEND_PATH, flush=True)
    return sc


def main():
    if "--blocking" in sys.argv:
        sc = build_and_save()
        # Schnelles bewegtes Blocking (540×960, EEVEE Next, jeder 3. Frame = 10 fps -> ~35 s gesamt!)
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 12
        sc.render.resolution_x = 540
        sc.render.resolution_y = 960
        for idx, fr in enumerate(range(1, TOTAL_FRAMES + 1, 3), start=1):
            sc.frame_set(fr)
            out_p = BLOCKING_DIR / f"blk_{idx:04d}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
        # Blocking-MP4 mit echter Stimme + 20-Frame-Kontaktbogen (1 Frame pro Sekunde!)
        voice = "/Volumes/Mac-Projekte/Home/Technik/produktion/flugzeugtriebwerk-v4-sequenz/audio/voiceover.wav"
        blk_mp4 = OUT_DIR / "V4_Blocking_540x960_10fps.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-framerate", "10", "-i", str(BLOCKING_DIR / "blk_%04d.jpg"),
            "-i", voice, "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-t", "20.0", str(blk_mp4)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        sheet = OUT_DIR / "V4_Blocking_20Frames_1fps.jpg"
        subprocess.run([
            "ffmpeg", "-y", "-i", str(blk_mp4),
            "-vf", "fps=1,scale=270:480,tile=5x4", "-frames:v", "1", "-update", "1", "-q:v", "2", str(sheet)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("BLOCKING COMPLETE:", blk_mp4, sheet, flush=True)
        return

    if "--verify3" in sys.argv:
        sc = build_and_save()
        enable_cycles_gpu(sc, samples=14)
        sc.cycles.adaptive_threshold = 0.045
        for label, fr in [("F175_intake", 175), ("F500_rear", 500), ("F570_finale", 570)]:
            sc.frame_set(fr)
            out_p = OUT_DIR / f"verify_{label}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print("VERIFY SAVED:", out_p, flush=True)
        return

    if "--render" in sys.argv:
        if not BLEND_PATH.exists() or "--rebuild" in sys.argv:
            build_and_save()
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        sc = bpy.context.scene
        enable_cycles_gpu(sc, samples=14)
        sc.cycles.adaptive_threshold = 0.045
        sc.render.resolution_x = 1080
        sc.render.resolution_y = 1920
        blend_mtime = BLEND_PATH.stat().st_mtime
        clean_all = "--clean" in sys.argv

        for fr in range(1, TOTAL_FRAMES + 1):
            out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
            # Automatische Cache-Invalidierung (Bug G behoben!): veraltete Frames werden NIE wiederverwendet!
            if (not clean_all) and out_p.exists() and out_p.stat().st_size > 12_000 and out_p.stat().st_mtime >= blend_mtime:
                continue
            sc.frame_set(fr)
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            if fr % 30 == 0 or fr == TOTAL_FRAMES:
                print(f"V4 CYCLES PROGRESS: {fr}/{TOTAL_FRAMES} ({100.0 * fr / TOTAL_FRAMES:.1f}%)", flush=True)
        print("ALL 600 NATIVE 1080x1920 CYCLES FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
