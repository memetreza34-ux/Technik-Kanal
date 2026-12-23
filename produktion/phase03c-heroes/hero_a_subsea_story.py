"""Phase 03c – Hero-Still A: Tiefseekabel im echten Tiefsee-Sediment (Storytelling-Lookdev).

Keine leere Studio-Produktdemo:
  - Detailliertes, fein geriffeltes Meeresboden-Sediment (Multi-Scale-Relief + Voronoi/Noise-Körnung)
  - Das gepanzerte Kabel liegt physikalisch EINGESUNKEN im Sediment (leichte Verdrängungs-Wülste links/rechts)
  - Echte Kies-/Geröll-Streuung um den Kabelsaum für sofortigen Maßstab
  - Subtile Unterwasser-Atmosphäre (begrenztes Depth-Haze-Volumen + feine Marine-Snow-Schwebepartikel)
  - Warmes ROV-Inspektions-Streiflicht über die 18 helikalen Stahldrähte & das gebürstete Kupfer,
    während tiefes Ozean-Blau die Szene umschließt.
  - Klarer Erklärmoment: Massiver Schutzmantel rund um einen haarfeinen, lichtführenden Glasfaserkern!

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03c-heroes/hero_a_subsea_story.py -- --out /Volumes/T7/Technik-Ausgaben/phase03c-heroes/Hero_A_Tiefseekabel_Story.jpg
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
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=96)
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
    sc.cycles.adaptive_threshold = 0.018
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 6
    sc.cycles.volume_bounces = 1
    sc.cycles.sample_clamp_indirect = 8.0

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
    sc.view_settings.exposure = -0.10


def make_pbr_mat(
    name: str,
    base_color,
    metallic: float = 0.0,
    rough_min: float = 0.25,
    rough_max: float = 0.45,
    noise_scale: float = 32.0,
    bump_strength: float = 0.08,
    ao_factor: float = 0.45,
    transmission: float = 0.0,
    ior: float = 1.48,
    coat_weight: float = 0.0,
    emission=None,
    em_strength: float = 0.0,
):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.28
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_factor
    mix_ao.inputs[6].default_value = (*base_color, 1.0)
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.28
    mr.inputs["From Max"].default_value = 0.72
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.01
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs and coat_weight > 0:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_sediment_mat():
    m = bpy.data.materials.new("DeepSiltSediment")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Grobe Sediment-Flecken
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 2.8
    n_macro.inputs["Detail"].default_value = 9.0
    n_macro.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    # Feine Sandkörnung (Voronoi)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 85.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.042, 0.058, 0.072, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.118, 0.145, 0.168, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.45
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.90

    # Zwei-Ebenen-Bump: Sandwellen + feine Körnung
    math_mix = nt.nodes.new("ShaderNodeMath")
    math_mix.operation = "MULTIPLY_ADD"
    math_mix.inputs[1].default_value = 0.35
    nt.links.new(vor.outputs["Distance"], math_mix.inputs[0])
    nt.links.new(n_macro.outputs["Fac"], math_mix.inputs[2])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(math_mix.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_seabed_with_integration():
    # Hochaufgelöstes Relief-Mesh mit echter Kabel-Bettung & seitlichen Verdrängungswülsten
    mesh = bpy.data.meshes.new("Seabed")
    bm = bmesh.new()
    nx, ny = 120, 100
    sx, sy = 22.0, 18.0
    rng = random.Random(101)
    verts = []
    for iy in range(ny + 1):
        row = []
        y = (iy / ny - 0.5) * sy
        for ix in range(nx + 1):
            x = (ix / nx - 0.5) * sx
            ripple = (
                0.085 * math.sin(x * 1.9 + 0.65 * math.sin(y * 1.1))
                + 0.035 * math.sin(x * 5.2 + y * 1.4)
                + 0.16 * math.sin(y * 0.42 + 0.2) * math.cos(x * 0.28)
            )
            # Kabel liegt auf x < -0.35 im Sediment eingesunken (sanfte Wülste links/rechts!)
            blend_in = max(0.0, min(1.0, (-0.15 - x) / 1.1))
            trench = -0.22 * math.exp(-(y * y) / 0.42) * blend_in
            berm = 0.095 * math.exp(-((abs(y) - 0.66) ** 2) / 0.09) * blend_in
            z = -0.58 + ripple + trench + berm
            row.append(bm.verts.new((x, y, z)))
        verts.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    bed = bpy.data.objects.new("Seabed", mesh)
    bpy.context.scene.collection.objects.link(bed)
    for p in bed.data.polygons:
        p.use_smooth = True
    bed.data.materials.append(make_sediment_mat())

    # Geröll & kleine Sediment-Steine entlang der Kabel-Flanke (Maßstabs-Anker!)
    mat_rock = make_pbr_mat("BasaltRock", (0.048, 0.056, 0.066), rough_min=0.72, rough_max=0.94, noise_scale=20.0, bump_strength=0.48, ao_factor=0.65)
    for i in range(65):
        rx = rng.uniform(-5.2, 4.2)
        side = rng.choice([-1.0, 1.0])
        ry = side * rng.uniform(0.58, 3.8)
        rad = rng.uniform(0.032, 0.16)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rad, location=(rx, ry, -0.58))
        rk = bpy.context.active_object
        # Leichte unregelmäßige Verformung
        for v in rk.data.vertices:
            f = rng.uniform(0.76, 1.24)
            v.co.x *= f * rng.uniform(0.95, 1.35)
            v.co.y *= f
            v.co.z *= f * 0.48
        rk.location.z = -0.54 + 0.04 * math.sin(rx * 1.9)
        rk.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 6.28))
        for p in rk.data.polygons:
            p.use_smooth = True
        rk.data.materials.append(mat_rock)

    # Feine Schwebepartikel ("Marine Snow") für echte Unterwassertiefe
    mat_snow = make_pbr_mat("MarineSnow", (0.58, 0.78, 0.88), rough_min=0.6, rough_max=0.9, emission=(0.48, 0.76, 0.90), em_strength=0.85)
    for i in range(95):
        px = rng.uniform(-3.8, 3.4)
        py = rng.uniform(-3.2, 2.8)
        pz = rng.uniform(-0.35, 2.2)
        pr = rng.uniform(0.004, 0.014)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=pr, location=(px, py, pz))
        sp = bpy.context.active_object
        sp.data.materials.append(mat_snow)


def make_tube_layer(name: str, r_outer: float, r_inner: float, x0: float, x1: float, mat, segs: int = 96, bevel_w: float = 0.007):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    o0 = [bm.verts.new((x0, r_outer * math.cos(2 * math.pi * i / segs), r_outer * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    i0 = [bm.verts.new((x0, r_inner * math.cos(2 * math.pi * i / segs), r_inner * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    o1 = [bm.verts.new((x1, r_outer * math.cos(2 * math.pi * i / segs), r_outer * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
    i1 = [bm.verts.new((x1, r_inner * math.cos(2 * math.pi * i / segs), r_inner * math.sin(2 * math.pi * i / segs))) for i in range(segs)]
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


def add_helical_armor_wires(n_wires, helix_r, wire_r, x0, x1, twist_turns, mat, parent):
    steps = 52
    for i in range(n_wires):
        phase = i * (2.0 * math.pi / n_wires)
        cd = bpy.data.curves.new(f"armor_{i}", type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = wire_r
        cd.bevel_resolution = 8
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(steps)
        for s in range(steps + 1):
            u = s / steps
            x = x0 + (x1 - x0) * u
            ang = phase + u * twist_turns * 2.0 * math.pi
            sp.points[s].co = (x, helix_r * math.cos(ang), helix_r * math.sin(ang), 1.0)
        obj = bpy.data.objects.new(f"armor_{i}", cd)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(mat)
        obj.parent = parent


def build_cable():
    root = bpy.data.objects.new("CableRoot", None)
    root.location = (0.0, 0.0, -0.02)
    bpy.context.scene.collection.objects.link(root)

    mat_pe = make_pbr_mat("PE_Outer", (0.032, 0.036, 0.042), rough_min=0.40, rough_max=0.64, noise_scale=75.0, bump_strength=0.18, ao_factor=0.6, coat_weight=0.18)
    mat_yarn = make_pbr_mat("BitumenYarn", (0.12, 0.095, 0.068), rough_min=0.76, rough_max=0.94, noise_scale=120.0, bump_strength=0.38, ao_factor=0.65)
    mat_steel = make_pbr_mat("GalvSteel", (0.70, 0.74, 0.79), metallic=0.97, rough_min=0.18, rough_max=0.36, noise_scale=62.0, bump_strength=0.06, ao_factor=0.50)
    mat_diel = make_pbr_mat("PE_Diel", (0.84, 0.83, 0.78), rough_min=0.28, rough_max=0.44, noise_scale=44.0, bump_strength=0.04, transmission=0.14, coat_weight=0.22)
    mat_cu = make_pbr_mat("CopperTube", (0.88, 0.42, 0.17), metallic=0.98, rough_min=0.16, rough_max=0.30, noise_scale=95.0, bump_strength=0.05, ao_factor=0.42)
    mat_alu = make_pbr_mat("AluBarrier", (0.82, 0.85, 0.89), metallic=0.96, rough_min=0.20, rough_max=0.34, noise_scale=80.0, bump_strength=0.03)
    mat_gel = make_pbr_mat("AmberGel", (0.94, 0.76, 0.22), rough_min=0.14, rough_max=0.26, transmission=0.58, ior=1.46)

    make_tube_layer("PE_Outer", 0.62, 0.50, -8.5, -0.58, mat_pe).parent = root
    make_tube_layer("Bitumen_Yarn", 0.50, 0.455, -2.5, -0.24, mat_yarn).parent = root
    add_helical_armor_wires(18, 0.415, 0.054, -3.0, 0.22, 0.58, mat_steel, root)
    make_tube_layer("PE_Diel", 0.355, 0.265, -1.8, 0.56, mat_diel).parent = root
    make_tube_layer("Copper_Tube", 0.262, 0.205, -1.5, 0.88, mat_cu).parent = root
    make_tube_layer("Alu_Barrier", 0.202, 0.168, -1.2, 1.12, mat_alu).parent = root
    make_tube_layer("Gel_Tube", 0.165, 0.118, -1.0, 1.36, mat_gel).parent = root

    fiber_colors = [
        (0.10, 0.58, 1.0), (1.0, 0.44, 0.08), (0.12, 0.82, 0.36), (0.62, 0.36, 0.18),
        (0.55, 0.58, 0.62), (0.95, 0.96, 1.0), (0.95, 0.20, 0.22), (0.12, 0.90, 0.98),
        (0.95, 0.85, 0.15), (0.68, 0.28, 0.95), (1.0, 0.48, 0.72), (0.28, 0.95, 0.78),
    ]
    for i, fc in enumerate(fiber_colors):
        ring_idx = 0 if i < 4 else 1
        ang = (i if i < 4 else i - 4) * (2.0 * math.pi / (4.0 if ring_idx == 0 else 8.0))
        rad = 0.032 if ring_idx == 0 else 0.078
        fm = make_pbr_mat(f"Fiber_{i}", fc, rough_min=0.05, rough_max=0.10, transmission=0.72, ior=1.52, emission=fc, em_strength=3.6 if i in (0, 7, 11) else 0.55, coat_weight=0.65)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.017, depth=2.65, location=(0.50, rad * math.cos(ang), rad * math.sin(ang)), rotation=(0.0, math.pi / 2, 0.0))
        fo = bpy.context.active_object
        for p in fo.data.polygons:
            p.use_smooth = True
        fo.data.materials.append(fm)
        fo.parent = root

    # Kleiner, gezielter Lichtimpuls am offenen Glasfaser-Kern (Erzählfokus!)
    mat_pulse = make_pbr_mat("FiberPulse", (0.72, 0.98, 1.0), emission=(0.55, 0.95, 1.0), em_strength=22.0, bump_strength=0.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.034, location=(1.83, 0.078, 0.0))
    gp = bpy.context.active_object
    gp.data.materials.append(mat_pulse)
    gp.parent = root


def setup_world_and_lights():
    sc = bpy.context.scene
    world = bpy.data.worlds.new("DeepOceanWorld")
    sc.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")

    # Getrennter Lichtpath: Studio-HDRI für scharfe Metallreflexionen, tiefes Ozeanblau für Kamera!
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.009, 0.038, 0.072, 1.0)
    bg_cam.inputs["Strength"].default_value = 0.85

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    if HDRI_STUDIO.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_STUDIO))
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.45
        hsv.inputs["Value"].default_value = 0.30
        nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bg_refl.inputs["Color"])
    else:
        bg_refl.inputs["Color"].default_value = (0.015, 0.05, 0.09, 1.0)
    bg_refl.inputs["Strength"].default_value = 0.48

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Begrenzte Unterwasser-Streubox (subtil, klares Zentrum, weiche Ferne!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.5, 1.5))
    vol_box = bpy.context.active_object
    vol_box.scale = (26.0, 20.0, 12.0)
    bpy.ops.object.transform_apply(scale=True)
    vm = bpy.data.materials.new("OceanHaze")
    vnt = vm.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vs = vnt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = (0.14, 0.46, 0.68, 1.0)
    vs.inputs["Density"].default_value = 0.028
    vs.inputs["Anisotropy"].default_value = 0.68
    vnt.links.new(vs.outputs["Volume"], vout.inputs["Volume"])
    vol_box.data.materials.append(vm)

    # Kühles Hauptlicht von schräg oben (durchdringendes Rest-Tageslicht)
    bpy.ops.object.light_add(type="SPOT", location=(1.2, -1.8, 5.2))
    spot = bpy.context.active_object
    spot.data.energy = 1150.0
    spot.data.color = (0.68, 0.90, 1.0)
    spot.data.spot_size = math.radians(52)
    spot.data.spot_blend = 0.65
    spot.data.shadow_soft_size = 0.9
    spot.rotation_euler = (math.radians(20), math.radians(10), 0.0)

    # Warmes ROV-Inspektions-Streiflicht auf den aufgeschnittenen Bereich!
    bpy.ops.object.light_add(type="AREA", location=(2.6, -2.8, 1.35))
    rov = bpy.context.active_object
    rov.data.energy = 165.0
    rov.data.color = (1.0, 0.86, 0.66)
    rov.data.size = 1.6
    direction = Vector((0.35, 0.0, 0.0)) - rov.location
    rov.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    # Kühles Gegenlicht über die hintere Kante der helikalen Drähte
    bpy.ops.object.light_add(type="AREA", location=(-2.4, 2.4, 1.85))
    rim = bpy.context.active_object
    rim.data.energy = 180.0
    rim.data.color = (0.42, 0.82, 1.0)
    rim.data.size = 2.0
    d2 = Vector((0.0, 0.0, 0.0)) - rim.location
    rim.rotation_euler = d2.to_track_quat("-Z", "Y").to_euler()


def main():
    args = parse_args()
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    clear_scene()
    configure_cycles(args.width, args.height, args.samples)
    build_seabed_with_integration()
    build_cable()
    setup_world_and_lights()

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Tiefe, filmische 3/4-Heldenperspektive: vom eingesunkenen Kabel zum Glasfaser-Kern
    loc = Vector((3.25, -3.15, 0.62))
    target = Vector((0.30, 0.0, 0.0))
    cam.location = loc
    d = target - loc
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = d.length
    cam.data.dof.aperture_fstop = 3.2

    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"HERO_A_DONE: {out_path}")


if __name__ == "__main__":
    main()
