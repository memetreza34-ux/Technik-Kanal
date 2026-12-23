"""Phase 03b – Konzept A: Tiefseekabel-Welt (Blender 5.2 Cycles Metal GPU, 1080×1920 Lookdev).

Echte, mehrschichtige Industrie-Geometrie statt primitiver Zylinder:
  - Modellierter Meeresboden (Displacement-/Noise-Relief-Mesh + verstreute Sediment-Steine)
  - 7 realistische Kabelschichten:
      1. Schwarzer PE-Außenmantel (feine Gummirauheit, Micro-Bump, Fasen)
      2. Bitumen-/Polypropylen-Garn-Zwischenlage (gefurchte Ringtextur)
      3. **Helikal verdrillte** verzinkte Stahldraht-Bewehrung (18 echte 3D-Helix-Kurven!)
      4. Polycarbonat-/PE-Isolationsmantel (transluzent-satinierter Kunststoff)
      5. Gebürstetes Kupfer-Stromleiterrohr (anisotroper Metallglanz + AO)
      6. Dünne Aluminium-Wasserbarriere (satinierter Silberring)
      7. Gel-Kern + 12 farbcodierte Glasfaserbündel (ITU-T-Farben: blau, orange, grün, braun, grau, weiß...)
         mit echter Glas-Transmission und innerer Lichtführung!
  - Drei völlig verschiedene 1080×1920-Kameraperspektiven mit echtem DoF & OpenImageDenoise.

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03b-lookdev/world_a_subsea_cycles.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03b-lookdev/concept_a
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles(width: int, height: int, samples: int):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 6

    # Metal GPU auf Apple Silicon aktivieren
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:
        cprefs = prefs.preferences
        cprefs.compute_device_type = "METAL"
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = True

    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 95
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.15


def make_pbr_mat(
    name: str,
    base_color,
    metallic: float = 0.0,
    rough_min: float = 0.25,
    rough_max: float = 0.45,
    noise_scale: float = 28.0,
    bump_strength: float = 0.06,
    ao_factor: float = 0.35,
    transmission: float = 0.0,
    ior: float = 1.48,
    emission=None,
    em_strength: float = 0.0,
    coat_weight: float = 0.0,
):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # AO crevice darkening
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.18
    ao.inputs["Color"].default_value = (*base_color, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_factor
    mix_ao.inputs[6].default_value = (*base_color, 1.0)
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variation
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.28
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Micro bump
    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    if "Coat Weight" in bsdf.inputs and coat_weight > 0:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_tube_layer(name: str, r_outer: float, r_inner: float, x0: float, x1: float, mat, segs: int = 72, bevel_w: float = 0.006):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for x in (x0, x1):
        outer = [bm.verts.new((x, r_outer * math.cos(2 * math.pi * i / segs), r_outer * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
        inner = [bm.verts.new((x, r_inner * math.cos(2 * math.pi * i / segs), r_inner * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
        rings.append((outer, inner))
    o0, i0 = rings[0]
    o1, i1 = rings[1]
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((o0[k], o0[kn], o1[kn], o1[k]))
        bm.faces.new((i0[kn], i0[k], i1[k], i1[kn]))
        bm.faces.new((i0[k], i0[kn], o0[kn], o0[k]))
        bm.faces.new((o1[k], o1[kn], i1[kn], i1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if bevel_w > 0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(38)
    return obj


def add_helical_armor_wires(
    n_wires: int,
    helix_r: float,
    wire_r: float,
    x0: float,
    x1: float,
    twist_turns: float,
    mat,
    parent,
    name_prefix: str = "armor_helix",
):
    steps = 44
    for i in range(n_wires):
        phase = i * (2.0 * math.pi / n_wires)
        curve_data = bpy.data.curves.new(f"{name_prefix}_{i}", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = wire_r
        curve_data.bevel_resolution = 6
        curve_data.use_fill_caps = True
        spline = curve_data.splines.new("POLY")
        spline.points.add(steps)
        for s in range(steps + 1):
            u = s / steps
            x = x0 + (x1 - x0) * u
            ang = phase + u * twist_turns * 2.0 * math.pi
            spline.points[s].co = (x, helix_r * math.cos(ang), helix_r * math.sin(ang), 1.0)
        obj = bpy.data.objects.new(f"{name_prefix}_{i}", curve_data)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(mat)
        obj.parent = parent


def build_seabed():
    # Relief-Meeresboden mit feinen Sandwellen
    mesh = bpy.data.meshes.new("Seabed")
    bm = bmesh.new()
    nx, ny = 72, 64
    sx, sy = 26.0, 22.0
    verts = []
    for iy in range(ny + 1):
        row = []
        y = (iy / ny - 0.5) * sy
        for ix in range(nx + 1):
            x = (ix / nx - 0.5) * sx
            ripple = 0.09 * math.sin(x * 1.4 + 0.5 * math.sin(y * 0.7)) + 0.14 * math.sin(y * 0.45) * math.cos(x * 0.35)
            # Sanfte Mulde direkt unter dem Kabel
            trench = -0.22 * math.exp(-(y * y) / 0.85)
            z = -0.92 + ripple + trench
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bm.to_mesh(mesh)
    bm.free()
    bed = bpy.data.objects.new("Seabed", mesh)
    bpy.context.scene.collection.objects.link(bed)
    for p in bed.data.polygons:
        p.use_smooth = True
    mat_sand = make_pbr_mat(
        "SeabedSand", (0.11, 0.15, 0.19), metallic=0.0, rough_min=0.78, rough_max=0.96,
        noise_scale=22.0, bump_strength=0.35, ao_factor=0.55
    )
    bed.data.materials.append(mat_sand)

    # Kleine Sediment-Felsen für echten Maßstab
    rng = random.Random(42)
    mat_rock = make_pbr_mat("DeepRock", (0.08, 0.10, 0.12), rough_min=0.70, rough_max=0.92, noise_scale=12.0, bump_strength=0.4)
    for i in range(18):
        rx = rng.uniform(-5.5, 5.5)
        ry = rng.choice([-1, 1]) * rng.uniform(0.95, 4.2)
        rad = rng.uniform(0.08, 0.28)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rad, location=(rx, ry, -0.88))
        rk = bpy.context.active_object
        rk.scale = (rng.uniform(0.8, 1.5), rng.uniform(0.7, 1.3), rng.uniform(0.35, 0.65))
        bpy.ops.object.transform_apply(scale=True)
        for p in rk.data.polygons:
            p.use_smooth = True
        rk.data.materials.append(mat_rock)


def setup_lighting():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("OceanStudio")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    if HDRI_STUDIO.exists():
        # Reflexionen über Studio-HDRI, aber dunkler Tiefsee-Hintergrund für die Kamera!
        lp = nt.nodes.new("ShaderNodeLightPath")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_STUDIO))
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.50
        hsv.inputs["Value"].default_value = 0.30
        nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
        bg_glossy = nt.nodes.new("ShaderNodeBackground")
        nt.links.new(hsv.outputs["Color"], bg_glossy.inputs["Color"])
        bg_glossy.inputs["Strength"].default_value = 0.55

        bg_cam = nt.nodes.new("ShaderNodeBackground")
        bg_cam.inputs["Color"].default_value = (0.012, 0.048, 0.088, 1.0)
        bg_cam.inputs["Strength"].default_value = 0.90

        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix_sh.inputs["Fac"])
        nt.links.new(bg_glossy.outputs["Background"], mix_sh.inputs[1])
        nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    else:
        bg.inputs["Color"].default_value = (0.012, 0.048, 0.088, 1.0)
        bg.inputs["Strength"].default_value = 0.75
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Kühles Oberlicht (Tiefsee-Sonnenlicht durch Wassersäule)
    bpy.ops.object.light_add(type="AREA", location=(1.8, -2.6, 4.4))
    key = bpy.context.active_object
    key.data.energy = 260.0
    key.data.color = (0.78, 0.93, 1.0)
    key.data.size = 2.8
    key.rotation_euler = (math.radians(44), 0.0, math.radians(28))

    # Warmes Studio-Kantenlicht für realistischen Kupfer-/Stahl-Kontrast
    bpy.ops.object.light_add(type="AREA", location=(-3.2, 2.2, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 190.0
    rim.data.color = (1.0, 0.84, 0.62)
    rim.data.size = 2.2
    rim.rotation_euler = (math.radians(66), 0.0, math.radians(-128))

    # Dezentes Cyan-Gegenlicht für den Glasfaserkern
    bpy.ops.object.light_add(type="AREA", location=(3.6, -0.8, 0.8))
    fill = bpy.context.active_object
    fill.data.energy = 65.0
    fill.data.color = (0.40, 0.88, 1.0)
    fill.data.size = 1.8
    fill.rotation_euler = (math.radians(82), 0.0, math.radians(78))


def build_subsea_cable():
    root = bpy.data.objects.new("SubseaCableRoot", None)
    bpy.context.scene.collection.objects.link(root)

    # Hochwertige prozedurale PBR-Materialien
    mat_pe = make_pbr_mat(
        "PE_Jacket", (0.045, 0.050, 0.058), metallic=0.0, rough_min=0.38, rough_max=0.58,
        noise_scale=65.0, bump_strength=0.14, ao_factor=0.55, coat_weight=0.15
    )
    mat_yarn = make_pbr_mat(
        "BitumenYarn", (0.14, 0.11, 0.08), metallic=0.0, rough_min=0.72, rough_max=0.92,
        noise_scale=110.0, bump_strength=0.32, ao_factor=0.6
    )
    mat_steel = make_pbr_mat(
        "GalvanizedSteel", (0.72, 0.75, 0.79), metallic=0.97, rough_min=0.19, rough_max=0.34,
        noise_scale=55.0, bump_strength=0.05, ao_factor=0.45
    )
    mat_dielectric = make_pbr_mat(
        "PE_Dielectric", (0.86, 0.85, 0.80), metallic=0.0, rough_min=0.26, rough_max=0.42,
        noise_scale=40.0, bump_strength=0.04, transmission=0.12, coat_weight=0.2
    )
    mat_copper = make_pbr_mat(
        "BrushedCopper", (0.88, 0.43, 0.19), metallic=0.98, rough_min=0.16, rough_max=0.30,
        noise_scale=95.0, bump_strength=0.05, ao_factor=0.40
    )
    mat_alu = make_pbr_mat(
        "AluBarrier", (0.82, 0.84, 0.88), metallic=0.96, rough_min=0.22, rough_max=0.34,
        noise_scale=75.0, bump_strength=0.03
    )
    mat_gel = make_pbr_mat(
        "GelCore", (0.94, 0.76, 0.22), metallic=0.0, rough_min=0.18, rough_max=0.30,
        transmission=0.55, ior=1.46
    )

    # 1. Äußerer schwarzer PE-Mantel (links massiv aus dem Bild kommend!)
    pe = make_tube_layer("PE_Outer", 0.62, 0.50, -6.2, -0.58, mat_pe, segs=72, bevel_w=0.008)
    pe.parent = root

    # 2. Bitumen-Garn-Schicht
    yarn = make_tube_layer("Bitumen_Yarn", 0.50, 0.455, -2.5, -0.25, mat_yarn, segs=64, bevel_w=0.004)
    yarn.parent = root

    # 3. 18 echte helikal verdrillte verzinkte Stahldrähte (äusserer Mantel!)
    add_helical_armor_wires(
        n_wires=18, helix_r=0.415, wire_r=0.054,
        x0=-3.0, x1=0.22, twist_turns=0.58,
        mat=mat_steel, parent=root, name_prefix="armor_outer"
    )

    # 4. Weiß-transluzente Polyethylen-Hochspannungs-Isolation
    diel = make_tube_layer("PE_Dielectric", 0.355, 0.265, -1.8, 0.58, mat_dielectric, segs=64, bevel_w=0.005)
    diel.parent = root

    # 5. Gebürstetes Kupfer-Stromrohr
    cu = make_tube_layer("Copper_Conductor", 0.262, 0.205, -1.5, 0.92, mat_copper, segs=64, bevel_w=0.004)
    cu.parent = root

    # 6. Silberne Aluminium-Wasserbarriere
    alu = make_tube_layer("Alu_Barrier", 0.202, 0.168, -1.2, 1.15, mat_alu, segs=56, bevel_w=0.003)
    alu.parent = root

    # 7. Gel-Hülle
    gel = make_tube_layer("Gel_Tube", 0.165, 0.118, -1.0, 1.38, mat_gel, segs=48, bevel_w=0.003)
    gel.parent = root

    # 8. 12 farbcodierte Glasfasern (mit innerem Lichtleiter-Kern!)
    fiber_colors = [
        (0.10, 0.55, 1.0), (1.0, 0.45, 0.08), (0.12, 0.80, 0.35), (0.62, 0.36, 0.18),
        (0.55, 0.58, 0.62), (0.94, 0.96, 1.0), (0.95, 0.20, 0.22), (0.15, 0.88, 0.92),
        (0.95, 0.85, 0.15), (0.68, 0.28, 0.95), (1.0, 0.48, 0.72), (0.28, 0.95, 0.78),
    ]
    for i, fc in enumerate(fiber_colors):
        ring_idx = 0 if i < 4 else 1
        ang = (i if i < 4 else i - 4) * (2.0 * math.pi / (4.0 if ring_idx == 0 else 8.0))
        rad = 0.032 if ring_idx == 0 else 0.078
        fm = make_pbr_mat(
            f"Fiber_{i}", fc, rough_min=0.06, rough_max=0.12,
            transmission=0.72, ior=1.52, emission=fc, em_strength=2.8 if i in (0, 7, 11) else 0.65,
            coat_weight=0.6
        )
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=20, radius=0.017, depth=2.6,
            location=(0.45, rad * math.cos(ang), rad * math.sin(ang)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        fo = bpy.context.active_object
        fo.name = f"fiber_{i}"
        for p in fo.data.polygons:
            p.use_smooth = True
        fo.data.materials.append(fm)
        fo.parent = root

    # Kleiner Daten-Lichtimpuls am offenen Glasfaser-Ende
    mat_glow = make_pbr_mat("CorePulse", (0.72, 0.98, 1.0), rough_min=0.04, rough_max=0.08, emission=(0.55, 0.96, 1.0), em_strength=18.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.028, location=(1.76, 0.078, 0.0))
    gp = bpy.context.active_object
    gp.data.materials.append(mat_glow)
    gp.parent = root

    # Kabel liegt rechts weiter auf dem Meeresboden (räumliche Kontinuität!)
    mat_pe_ext = make_pbr_mat("PE_Ext", (0.04, 0.046, 0.052), rough_min=0.45, rough_max=0.68, noise_scale=50.0, bump_strength=0.16)
    curve_ext = bpy.data.curves.new("SeafloorCableExt", type="CURVE")
    curve_ext.dimensions = "3D"
    curve_ext.bevel_depth = 0.28
    curve_ext.bevel_resolution = 12
    sp = curve_ext.splines.new("BEZIER")
    sp.bezier_points.add(2)
    pts = [(-6.0, 0.0, -0.58), (-2.0, 0.25, -0.58), (8.0, 2.2, -0.62)]
    for idx, co in enumerate(pts):
        bp = sp.bezier_points[idx]
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ext = bpy.data.objects.new("SeafloorCableExt", curve_ext)
    bpy.context.scene.collection.objects.link(ext)
    ext.data.materials.append(mat_pe_ext)
    return root, ext


def aim_camera(cam, loc, target, lens: float, fstop: float = 3.2):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = direction.length
    cam.data.dof.aperture_fstop = fstop


def set_hidden_recursive(obj, hidden: bool):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    for ch in obj.children:
        set_hidden_recursive(ch, hidden)


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    configure_cycles(args.width, args.height, args.samples)
    build_seabed()
    setup_lighting()
    root, ext = build_subsea_cable()

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # A1: Weitwinkel Establishing (nur vollständiges Kabel am Tiefseeboden, Schnitt ausgeblendet!)
    set_hidden_recursive(root, True)
    set_hidden_recursive(ext, False)
    aim_camera(cam, loc=(2.8, -5.8, 1.55), target=(-0.6, 0.4, -0.58), lens=30.0, fstop=4.0)
    bpy.context.scene.render.filepath = str(out_dir / "A1_tiefsee_establishing.jpg")
    bpy.ops.render.render(write_still=True)

    # A2: Dramatischer 3/4-Querschnitt-Hero (alle 7 Schichten + volle helikale Bewehrung!)
    set_hidden_recursive(root, False)
    set_hidden_recursive(ext, True)
    aim_camera(cam, loc=(3.25, -3.55, 1.05), target=(0.22, 0.0, 0.0), lens=48.0, fstop=3.5)
    bpy.context.scene.render.filepath = str(out_dir / "A2_querschnitt_hero.jpg")
    bpy.ops.render.render(write_still=True)

    # A3: Extreme Makroaufnahme auf den Glasfaserkern (85mm, f/2.8 Bokeh)
    aim_camera(cam, loc=(2.82, -0.88, 0.34), target=(1.42, 0.0, 0.0), lens=82.0, fstop=2.8)
    bpy.context.scene.render.filepath = str(out_dir / "A3_glasfaser_makro.jpg")
    bpy.ops.render.render(write_still=True)

    print(f"CONCEPT_A_DONE: {out_dir}")


if __name__ == "__main__":
    main()
