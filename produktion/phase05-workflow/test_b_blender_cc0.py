"""Phase 05 – Test B: Echte Poly-Haven-CC0-3D-Assets in Blender 5.2 (9,0 s, 270 Frames, 30 fps).

Importiert die echten fotorealistischen CC0-Modelle:
  - `lightbulb_01.gltf` (klassische Glühbirne mit Wolfram-Wendel & Glaskolben)
  - `lightbulb_led.gltf` (moderne LED-Lampe mit Diffusor & Kühlkörper)
in eine voll gestaltete dunkle Studio-/Werkstatt-Umgebung (Sockel, Schiefer-Platte,
realistische Reflexionen über Studio-HDRI, gezielte Temperatur- & Licht-Dramaturgie).

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase05-workflow/test_b_blender_cc0.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase05-workflow/test_b
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ASSETS = Path("/Volumes/T7/Technik-Ausgaben/cc0-models")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=270)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def make_mat(name, color, metallic=0.0, roughness=0.45, alpha=1.0, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def import_gltf_centered(gltf_path: Path, target_pos: Vector, target_height: float = 0.16, name_prefix: str = "asset"):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(gltf_path))
    new_objs = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(f"{name_prefix}_root", None)
    bpy.context.scene.collection.objects.link(root)

    meshes = [o for o in new_objs if o.type == "MESH"]
    # Nur Top-Level-Objekte unter root hängen
    for o in new_objs:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()

    # Exakte Welt-Bounding-Box messen -> einheitliche Skalierung & Boden-Aufsetzen!
    min_z, max_z = 1e9, -1e9
    xs, ys = [], []
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            xs.append(wc.x)
            ys.append(wc.y)
            min_z = min(min_z, wc.z)
            max_z = max(max_z, wc.z)
    h = max(1e-5, max_z - min_z)
    sc = target_height / h
    root.scale = (sc, sc, sc)
    bpy.context.view_layer.update()

    # Nach Skalierung erneut messen & exakt auf target_pos setzen
    min_z2, max_z2 = 1e9, -1e9
    xs2, ys2 = [], []
    for m in meshes:
        for c in m.bound_box:
            wc = m.matrix_world @ Vector(c)
            xs2.append(wc.x)
            ys2.append(wc.y)
            min_z2 = min(min_z2, wc.z)
            max_z2 = max(max_z2, wc.z)
    cx = 0.5 * (min(xs2) + max(xs2))
    cy = 0.5 * (min(ys2) + max(ys2))
    root.location += Vector((target_pos.x - cx, target_pos.y - cy, target_pos.z - min_z2))
    bpy.context.view_layer.update()
    print(f"IMPORTED {name_prefix}: height={max_z2 - min_z2:.3f}m, meshes={len(meshes)}")
    return root, meshes


def build_scene(width: int, height: int, total_frames: int):
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = total_frames
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0

    # Studio-HDRI für scharfe Glas- & Metallreflexionen, ruhiger tiefer Schiefer-Hintergrund!
    world = bpy.data.worlds.new("BulbWorld")
    sc.world = world
    nt = world.node_tree
    out = nt.nodes.get("World Output")
    if HDRI_STUDIO.exists():
        lp = nt.nodes.new("ShaderNodeLightPath")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_STUDIO))
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Value"].default_value = 0.45
        nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
        bg_r = nt.nodes.new("ShaderNodeBackground")
        nt.links.new(hsv.outputs["Color"], bg_r.inputs["Color"])
        bg_r.inputs["Strength"].default_value = 0.85

        bg_c = nt.nodes.new("ShaderNodeBackground")
        bg_c.inputs["Color"].default_value = (0.025, 0.035, 0.052, 1.0)
        bg_c.inputs["Strength"].default_value = 0.85

        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(bg_r.outputs["Background"], mix.inputs[1])
        nt.links.new(bg_c.outputs["Background"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Dunkle Schiefer-Tischplatte & dezente Keramik-Sockel für beide Birnen
    mat_table = make_mat("SlateTable", (0.08, 0.09, 0.11), roughness=0.42)
    mat_socket = make_mat("CeramicSocket", (0.16, 0.17, 0.19), metallic=0.2, roughness=0.35)
    mat_brass_ring = make_mat("BrassRing", (0.85, 0.66, 0.28), metallic=0.95, roughness=0.26)
    mat_heat = make_mat("HeatSpark", (1.0, 0.34, 0.06), emission=(1.0, 0.30, 0.05), em_strength=4.5, alpha=0.85)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -0.04))
    table = bpy.context.active_object
    table.scale = (1.6, 1.0, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    table.data.materials.append(mat_table)

    for sx in (-0.115, 0.115):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.046, depth=0.034, location=(sx, 0.0, 0.017))
        sock = bpy.context.active_object
        for p in sock.data.polygons:
            p.use_smooth = True
        sock.data.materials.append(mat_socket)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.047, minor_radius=0.003, location=(sx, 0.0, 0.033))
        ring = bpy.context.active_object
        ring.data.materials.append(mat_brass_ring)

    # Echte CC0-Modelle exakt auf den Sockeln platzieren!
    import_gltf_centered(ASSETS / "lightbulb_01" / "lightbulb_01.gltf", Vector((-0.115, 0.0, 0.032)), target_height=0.165, name_prefix="incandescent")
    import_gltf_centered(ASSETS / "lightbulb_led" / "lightbulb_led.gltf", Vector((0.115, 0.0, 0.032)), target_height=0.165, name_prefix="led")

    # Dynamische Lichtquellen IN beiden Birnen (Glühbirne warm-orange vs. LED sauber-kaltweiß!)
    bpy.ops.object.light_add(type="POINT", location=(-0.115, 0.0, 0.145))
    l_inc = bpy.context.active_object
    l_inc.data.color = (1.0, 0.56, 0.18)
    l_inc.data.shadow_soft_size = 0.025
    l_inc.data.energy = 0.0

    bpy.ops.object.light_add(type="POINT", location=(0.115, 0.0, 0.145))
    l_led = bpy.context.active_object
    l_led.data.color = (0.86, 0.96, 1.0)
    l_led.data.shadow_soft_size = 0.045
    l_led.data.energy = 0.0

    # Dezentes Studio-Key + Rim-Light (damit beide Glaskolben auch ausgeschaltet brillant wirken!)
    bpy.ops.object.light_add(type="AREA", location=(-0.38, -0.52, 0.42))
    key = bpy.context.active_object
    key.data.energy = 2.6
    key.data.color = (1.0, 0.96, 0.90)
    key.data.size = 0.45
    key.rotation_euler = (Vector((0, 0, 0.11)) - key.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.light_add(type="AREA", location=(0.42, 0.36, 0.34))
    rim = bpy.context.active_object
    rim.data.energy = 2.0
    rim.data.color = (0.72, 0.88, 1.0)
    rim.data.size = 0.38
    rim.rotation_euler = (Vector((0, 0, 0.12)) - rim.location).to_track_quat("-Z", "Y").to_euler()

    # Feine aufsteigende Wärmepartikel NUR über der heißen Glühbirne!
    rng = random.Random(21)
    heat_dots = []
    for i in range(20):
        dx = rng.uniform(-0.048, 0.048)
        dy = rng.uniform(-0.042, 0.042)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.003, 0.007), location=(-0.115 + dx, dy, 0.19))
        sp = bpy.context.active_object
        sp.data.materials.append(mat_heat)
        heat_dots.append((sp, -0.115 + dx, dy, rng.uniform(0.0, 1.0)))

    cam_d = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        # Einschaltmoment ab F38 (mit kleinem warm-up bei Glühbirne vs. sofort-an bei LED!)
        on_led = smoothstep((f - 38) / 8.0)
        on_inc = smoothstep((f - 40) / 28.0)

        l_led.data.energy = 4.2 * on_led
        l_inc.data.energy = 4.8 * on_inc
        l_led.data.keyframe_insert("energy", frame=f)
        l_inc.data.keyframe_insert("energy", frame=f)

        # Aufsteigende Wärme-Strahlung über der Glühbirne
        for sp, bx, by, off in heat_dots:
            if on_inc < 0.15:
                sp.scale = (0.001, 0.001, 0.001)
            else:
                ph = (t * 0.72 + off) % 1.0
                sp.location = (bx + 0.012 * math.sin(t * 4.5 + off * 6.28), by, 0.18 + 0.19 * ph)
                sv = on_inc * math.sin(ph * math.pi)
                sp.scale = (max(0.001, sv), max(0.001, sv), max(0.001, sv))
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)

        # Filmische 3-Phasen-Kamera (Totale -> leichte Nähe auf Glühbirne & LED -> ruhiger Vergleich!)
        u1 = smoothstep((f - 1) / 95.0)
        u2 = smoothstep((f - 135) / 85.0)
        cx = 0.04 * (1.0 - u1) - 0.03 * u1 + 0.03 * u2
        cy = -0.78 + 0.14 * u1 - 0.09 * u2
        cz = 0.21 - 0.03 * u1 + 0.02 * u2
        target = Vector((0.0, 0.0, 0.125))
        cam.location = Vector((cx, cy, cz))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 48.0 + 4.0 * u1 - 3.0 * u2
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    build_scene(args.width, args.height, args.frames)
    sc = bpy.context.scene
    for f in range(1, args.frames + 1):
        sc.frame_set(f)
        sc.render.filepath = str(frames_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
    print(f"TEST_B_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
