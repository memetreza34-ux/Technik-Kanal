"""P1 (Phase 03): Supermarkt-Diebstahlsicherung (EAS 8,2 MHz).

Helle, realistische Alltagswelt: gefliester Ladenboden, zwei Edelstahl-/Acryl-Antennentore,
Einkaufstasche mit sichtbarem Sicherheits-Tag (LC-Schwingkreis). Unsichtbare Funkkopplung
wird über feine Ringe sichtbar gemacht; beim Resonanz-Echo schaltet die Gate-LED auf Alarm-Rot.

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/phase03-prototypes/p1_supermarket_eas.py -- --out-dir /Volumes/T7/Technik-Ausgaben/phase03-prototypes/p1
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=150)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def make_mat(name, color, metallic=0.0, roughness=0.4, alpha=1.0, emission=None, em_strength=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_tile_floor_mat():
    m = bpy.data.materials.new("StoreTile")
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    checker = nt.nodes.new("ShaderNodeTexChecker")
    checker.inputs["Scale"].default_value = 9.0
    checker.inputs["Color1"].default_value = (0.76, 0.74, 0.70, 1.0)
    checker.inputs["Color2"].default_value = (0.68, 0.66, 0.62, 1.0)
    nt.links.new(tex_coord.outputs["Object"], checker.inputs["Vector"])
    nt.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    return m


def add_box(name, size, loc, mat, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    o.data.materials.append(mat)
    return o


def add_gate(prefix: str, x_pos: float, mat_frame, mat_acrylic, mat_base, mat_led):
    # Sockel
    add_box(f"{prefix}_base", (0.26, 0.92, 0.14), (x_pos, 0.0, 0.07), mat_base, bevel=0.02)
    # Vorder- und Hinterpfosten aus gebürstetem Alu/Edelstahl
    add_box(f"{prefix}_post_f", (0.12, 0.12, 2.30), (x_pos, -0.36, 1.22), mat_frame, bevel=0.02)
    add_box(f"{prefix}_post_b", (0.12, 0.12, 2.30), (x_pos, 0.36, 1.22), mat_frame, bevel=0.02)
    add_box(f"{prefix}_top", (0.14, 0.86, 0.12), (x_pos, 0.0, 2.40), mat_frame, bevel=0.02)
    # Acryl-Scheibe mit sichtbarer Innenspule
    add_box(f"{prefix}_panel", (0.04, 0.62, 2.12), (x_pos, 0.0, 1.22), mat_acrylic, bevel=0.005)
    # Eingebaute Kupfer-Antennenschleife (links/rechts/oben/unten)
    mat_coil = make_mat(f"{prefix}_Coil", (0.76, 0.36, 0.14), metallic=0.9, roughness=0.28)
    add_box(f"{prefix}_coil_t", (0.06, 0.56, 0.03), (x_pos, 0.0, 2.16), mat_coil, bevel=0.005)
    add_box(f"{prefix}_coil_b", (0.06, 0.56, 0.03), (x_pos, 0.0, 0.32), mat_coil, bevel=0.005)
    add_box(f"{prefix}_coil_f", (0.06, 0.03, 1.84), (x_pos, -0.26, 1.24), mat_coil, bevel=0.005)
    add_box(f"{prefix}_coil_k", (0.06, 0.03, 1.84), (x_pos, 0.26, 1.24), mat_coil, bevel=0.005)
    # Status-LED-Leiste oben
    return add_box(f"{prefix}_led", (0.16, 0.66, 0.07), (x_pos, 0.0, 2.50), mat_led, bevel=0.015)


def build_scene(width: int, height: int, total_frames: int):
    clear_scene()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 16
    sc.render.resolution_x = width
    sc.render.resolution_y = height
    sc.render.fps = 30
    sc.frame_start = 1
    sc.frame_end = total_frames
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.view_settings.view_transform = "AgX"

    # Helle, freundliche Laden-Atmosphäre
    world = bpy.data.worlds.new("StoreWorld")
    sc.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bg.inputs["Strength"].default_value = 0.95

    mat_floor = make_tile_floor_mat()
    mat_wall = make_mat("StoreWall", (0.84, 0.83, 0.80), roughness=0.72)
    mat_frame = make_mat("AluFrame", (0.78, 0.80, 0.83), metallic=0.92, roughness=0.26)
    mat_base = make_mat("DarkBase", (0.16, 0.18, 0.22), metallic=0.35, roughness=0.42)
    mat_acrylic = make_mat("Acrylic", (0.82, 0.91, 0.95), roughness=0.08, alpha=0.26, transmission=0.65)
    mat_led = make_mat("GateLED", (0.12, 0.82, 0.38), roughness=0.2, emission=(0.12, 0.90, 0.40), em_strength=2.2)

    # Ladenboden & Rückwand + dezent angedeutete Kassen-Silhouette
    add_box("floor", (14.0, 14.0, 0.1), (0.0, 0.0, -0.05), mat_floor, bevel=0.0)
    add_box("back_wall", (14.0, 0.2, 6.0), (0.0, 4.6, 2.9), mat_wall, bevel=0.0)
    mat_wood = make_mat("ShelfWood", (0.64, 0.49, 0.33), roughness=0.58)
    add_box("checkout_counter", (2.6, 0.85, 0.92), (-2.9, 2.4, 0.46), mat_wood, bevel=0.03)
    add_box("window_pillar", (0.55, 0.55, 4.8), (3.4, 3.2, 2.4), mat_wall, bevel=0.02)

    # Zwei EAS-Tore
    add_gate("gate_l", -1.15, mat_frame, mat_acrylic, mat_base, mat_led)
    add_gate("gate_r", 1.15, mat_frame, mat_acrylic, mat_base, mat_led)

    # Einkaufstasche (bewegt sich auf den Zuschauer durch die Tore zu)
    bag_root = bpy.data.objects.new("bag_root", None)
    bag_root.location = (0.0, 2.55, 0.92)
    sc.collection.objects.link(bag_root)

    mat_bag = make_mat("PaperBag", (0.68, 0.53, 0.37), roughness=0.82)
    mat_strap = make_mat("BagStrap", (0.28, 0.20, 0.14), roughness=0.72)
    mat_tag = make_mat("SecTag", (0.94, 0.95, 0.96), roughness=0.28)
    mat_tag_coil = make_mat("TagCoil", (0.96, 0.54, 0.12), metallic=0.75, roughness=0.26, emission=(1.0, 0.55, 0.10), em_strength=0.6)

    bag_body = add_box("bag_body", (0.76, 0.36, 0.92), (0.0, 0.0, 0.0), mat_bag, bevel=0.03)
    bag_body.parent = bag_root
    # Henkel
    for sx in (-0.18, 0.18):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.022, location=(sx, 0.0, 0.48), rotation=(math.pi / 2, 0.0, 0.0))
        h = bpy.context.active_object
        h.data.materials.append(mat_strap)
        h.parent = bag_root
    # Sichtbares EAS-Sicherheits-Etikett auf der Vorderseite
    tag = add_box("security_tag", (0.28, 0.03, 0.28), (0.12, -0.19, 0.12), mat_tag, bevel=0.008)
    tag.parent = bag_root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.012, location=(0.12, -0.21, 0.12), rotation=(math.pi / 2, 0.0, 0.0))
    tag_coil = bpy.context.active_object
    tag_coil.name = "tag_coil"
    tag_coil.data.materials.append(mat_tag_coil)
    tag_coil.parent = bag_root

    # Unsichtbares 8,2-MHz-Magnetfeld (zarte Ringe zwischen den Toren)
    field_rings = []
    mat_field = make_mat("FieldRing", (0.08, 0.72, 0.82), roughness=0.2, emission=(0.12, 0.82, 0.90), em_strength=2.6)
    for i in range(4):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.016, location=(-1.0 + i * 0.66, 0.0, 1.15), rotation=(0.0, math.pi / 2, 0.0))
        r = bpy.context.active_object
        r.name = f"field_ring_{i}"
        r.data.materials.append(mat_field)
        field_rings.append(r)

    # Echo-Ringe vom Sicherheits-Tag (werden sichtbar, sobald Tag im Feld ist!)
    mat_echo = make_mat("EchoRing", (1.0, 0.42, 0.10), roughness=0.2, emission=(1.0, 0.38, 0.08), em_strength=3.8)
    echo_rings = []
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.018, location=(0.12, -0.22, 1.04), rotation=(0.0, math.pi / 2, 0.0))
        er = bpy.context.active_object
        er.name = f"echo_ring_{i}"
        er.data.materials.append(mat_echo)
        er.parent = bag_root
        er.location = (0.12, -0.22, 0.12)
        echo_rings.append(er)

    # Weiches Laden-Licht
    bpy.ops.object.light_add(type="AREA", location=(-2.5, -3.5, 4.8))
    k = bpy.context.active_object
    k.data.energy = 260.0
    k.data.color = (1.0, 0.97, 0.92)
    k.data.size = 4.5
    k.rotation_euler = (math.radians(52), 0.0, math.radians(-26))

    bpy.ops.object.light_add(type="AREA", location=(3.2, -1.5, 4.2))
    fl = bpy.context.active_object
    fl.data.energy = 120.0
    fl.data.color = (0.86, 0.93, 1.0)
    fl.data.size = 3.8
    fl.rotation_euler = (math.radians(58), 0.0, math.radians(40))

    # Kamera leicht erhöht, klare Tiefe im Gang
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 38.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    led_bsdf = mat_led.node_tree.nodes.get("Principled BSDF")
    tag_bsdf = mat_tag_coil.node_tree.nodes.get("Principled BSDF")

    for f in range(1, total_frames + 1):
        t = (f - 1) / 30.0
        # Einkaufstasche bewegt sich von y=+2.45 nach y=-1.35 durch die Tore
        u_move = smoothstep((f - 10) / 115.0)
        bag_root.location.y = 2.45 - 3.80 * u_move
        # Leichter natürlicher Geh-Schwung
        bag_root.location.z = 0.92 + 0.04 * math.sin(t * 6.5) * (1.0 - 0.5 * abs(u_move - 0.5))
        bag_root.rotation_euler.z = math.radians(3.5 * math.sin(t * 3.8))
        bag_root.keyframe_insert(data_path="location", frame=f)
        bag_root.keyframe_insert(data_path="rotation_euler", index=2, frame=f)

        # Sanfte Kamerafahrt näher an den Resonanz-Moment
        u_cam = smoothstep((f - 30) / 90.0)
        cam.location = (0.35 - 0.15 * u_cam, -7.2 + 1.25 * u_cam, 1.65 - 0.22 * u_cam)
        cam.rotation_euler = (math.radians(85.0 - 2.0 * u_cam), 0.0, math.radians(2.8 - 1.2 * u_cam))
        cam.keyframe_insert(data_path="location", frame=f)
        cam.keyframe_insert(data_path="rotation_euler", frame=f)

        # 8,2-MHz-Feldwellen pulsieren sanft zwischen den Toren
        for i, ring in enumerate(field_rings):
            phase = (t * 2.1 + i * 0.25) % 1.0
            ring.location.x = -1.05 + 2.10 * phase
            s = 0.65 + 0.55 * math.sin(phase * math.pi)
            ring.scale = (s, s, s)
            ring.keyframe_insert(data_path="location", index=0, frame=f)
            ring.keyframe_insert(data_path="scale", frame=f)

        # Resonanz aktiv, sobald Tasche nah an y=0 ist (-0.75 <= y <= 0.75)
        dist_y = abs(bag_root.location.y)
        res = smoothstep(1.0 - dist_y / 0.85)
        for i, er in enumerate(echo_rings):
            ph = (t * 3.2 + i * 0.33) % 1.0
            sc_v = max(0.001, res * (0.55 + 1.85 * ph))
            er.scale = (sc_v, sc_v, sc_v)
            er.keyframe_insert(data_path="scale", frame=f)

        tag_bsdf.inputs["Emission Strength"].default_value = 0.6 + 6.5 * res
        tag_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)

        # Alarm-LED kippt ab Durchgang (f >= 68) auf pulsierendes Rot
        alarm = 1.0 if f >= 68 else 0.0
        pulse = 0.55 + 0.45 * math.sin(t * 16.0)
        if alarm > 0.5:
            col = (1.0, 0.08, 0.08, 1.0)
            st = 2.0 + 4.8 * pulse
        else:
            col = (0.12, 0.90, 0.40, 1.0)
            st = 1.8
        led_bsdf.inputs["Emission Color"].default_value = col
        led_bsdf.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
        led_bsdf.inputs["Base Color"].default_value = col
        led_bsdf.inputs["Base Color"].keyframe_insert("default_value", frame=f)
        led_bsdf.inputs["Emission Strength"].default_value = st
        led_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)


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
    print(f"P1_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
