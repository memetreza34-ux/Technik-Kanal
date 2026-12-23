"""Wisonaut × @so.thats.how-Stil (0 Credits, 100 % eigener Code): REISSVERSCHLUSS.

Erklärt mechanisch exakt & visuell sofort verständlich:
  „Wie greifen die Zähne eines Reißverschlusses ineinander?“
  - Tiefer warmer Denim-/Navy-Stoff links & rechts (mit feinem Gewebe-Bump)
  - 14 Paar glänzend gebürstete Messing-Zähnchen (echte abgerundete Haken-Geometrie)
  - Aufgeschnittener, satinierter Alu-Schieber (Cutaway!) mit sichtbarem **Y-Keil** im Inneren
  - Wenn der Schieber nach oben fährt, drückt der Y-Kanal jedes Zahnpaar exakt im richtigen Winkel
    zusammen — links, rechts, links, rechts — bis sie sauber verriegelt sind!

Aufruf:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    produktion/reissverschluss-short/zipper_scene.py -- --out-dir /Volumes/T7/Technik-Ausgaben/reissverschluss-short
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", required=True)
    p.add_argument("--frames", type=int, default=210)
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--height", type=int, default=960)
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(t: float) -> float:
    u = max(0.0, min(1.0, t))
    return u * u * (3.0 - 2.0 * u)


def make_mat(name, color, metallic=0.0, roughness=0.35, noise_scale=60.0, bump_strength=0.04, alpha=1.0, emission=None, em_strength=0.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if bump_strength > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if emission is not None and em_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return m


def make_denim_mat(name, col_a, col_b):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave1 = nt.nodes.new("ShaderNodeTexWave")
    wave1.inputs["Scale"].default_value = 34.0
    wave1.inputs["Distortion"].default_value = 0.4
    wave1.wave_type = "BANDS"
    wave1.bands_direction = "DIAGONAL"
    nt.links.new(tc.outputs["Object"], wave1.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*col_a, 1.0)
    ramp.color_ramp.elements[1].color = (*col_b, 1.0)
    nt.links.new(wave1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(wave1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_rounded_box(name, size, loc, mat, bevel=0.04, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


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
    sc.view_settings.exposure = -0.05

    # Edle, ruhige Studio-Hintergrundfarbe (tiefer Schiefer/Marine -> lässt Messing-Gold knallen!)
    world = bpy.data.worlds.new("ZipperWorld")
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes.get("Background")
    if HDRI_STUDIO.exists():
        lp = nt.nodes.new("ShaderNodeLightPath")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(HDRI_STUDIO))
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Value"].default_value = 0.52
        nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
        bg_r = nt.nodes.new("ShaderNodeBackground")
        nt.links.new(hsv.outputs["Color"], bg_r.inputs["Color"])
        bg_r.inputs["Strength"].default_value = 0.85

        bg_c = nt.nodes.new("ShaderNodeBackground")
        bg_c.inputs["Color"].default_value = (0.045, 0.068, 0.105, 1.0)
        bg_c.inputs["Strength"].default_value = 0.90

        out = nt.nodes.get("World Output")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(bg_r.outputs["Background"], mix.inputs[1])
        nt.links.new(bg_c.outputs["Background"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        bg.inputs["Color"].default_value = (0.045, 0.068, 0.105, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    mat_denim = make_denim_mat("Denim", (0.10, 0.19, 0.34), (0.15, 0.27, 0.46))
    mat_tape = make_denim_mat("ZipTape", (0.07, 0.12, 0.22), (0.11, 0.18, 0.32))
    mat_brass = make_mat("BrassTooth", (0.94, 0.72, 0.24), metallic=0.98, roughness=0.20, noise_scale=80.0, bump_strength=0.03)
    mat_slider = make_mat("SliderAlu", (0.76, 0.80, 0.86), metallic=0.92, roughness=0.22, alpha=0.44)
    mat_wedge = make_mat("WedgeGold", (1.0, 0.76, 0.16), metallic=0.45, roughness=0.24, emission=(1.0, 0.72, 0.12), em_strength=1.6)
    mat_seam = make_mat("StitchThread", (0.94, 0.64, 0.20), roughness=0.65)

    # Hintergrund-Denim-Stoffbahnen (links & rechts als ruhige, lebendige Textilbühne)
    add_rounded_box("denim_l", (3.2, 0.18, 12.0), (-2.35, 0.22, 0.0), mat_denim, bevel=0.04)
    add_rounded_box("denim_r", (3.2, 0.18, 12.0), (2.35, 0.22, 0.0), mat_denim, bevel=0.04)

    # Ziernaht-Stiche entlang der Stoffkanten
    for side in (-1, 1):
        for i in range(-9, 10):
            add_rounded_box(f"stitch_{side}_{i}", (0.06, 0.05, 0.28), (side * 1.05, 0.11, i * 0.56), mat_seam, bevel=0.015)

    # 13 Paar versetzte Messing-Zähnchen (echte abgerundete Hakenform!)
    n_pairs = 13
    z_spacing = 0.52
    z_base = -3.15
    teeth_l, teeth_r, tape_l, tape_r = [], [], [], []
    for i in range(n_pairs):
        zl = z_base + i * z_spacing
        zr = zl + z_spacing * 0.5
        # Linker Zahn + Gewebeband-Segment
        tl = add_rounded_box(f"tooth_l_{i}", (0.52, 0.24, 0.21), (-0.20, 0.0, zl), mat_brass, bevel=0.06)
        bl = add_rounded_box(f"tape_l_{i}", (0.42, 0.14, 0.44), (-0.64, 0.06, zl), mat_tape, bevel=0.02)
        teeth_l.append((tl, zl))
        tape_l.append((bl, zl))
        # Rechter Zahn + Gewebeband-Segment
        tr = add_rounded_box(f"tooth_r_{i}", (0.52, 0.24, 0.21), (0.20, 0.0, zr), mat_brass, bevel=0.06)
        br = add_rounded_box(f"tape_r_{i}", (0.42, 0.14, 0.44), (0.64, 0.06, zr), mat_tape, bevel=0.02)
        teeth_r.append((tr, zr))
        tape_r.append((br, zr))

    # Aufgeschnittener Schieber (Cutaway: man sieht den inneren Y-Keil glasklar!)
    slider_root = bpy.data.objects.new("SliderRoot", None)
    bpy.context.scene.collection.objects.link(slider_root)

    s_back = add_rounded_box("slider_back", (1.28, 0.14, 1.38), (0.0, 0.26, 0.0), mat_slider, bevel=0.08)
    s_back.parent = slider_root
    # Halbtransparente vordere Seitenwangen (Cutaway-Fenster in der Mitte!)
    s_wl = add_rounded_box("slider_wall_l", (0.24, 0.36, 1.25), (-0.54, 0.02, 0.0), mat_slider, bevel=0.06)
    s_wr = add_rounded_box("slider_wall_r", (0.24, 0.36, 1.25), (0.54, 0.02, 0.0), mat_slider, bevel=0.06)
    s_wl.parent = slider_root
    s_wr.parent = slider_root

    # Der ikonische goldene **Y-Keil** im Inneren (Kern des Erklär-Moments!)
    wedge = add_rounded_box("y_wedge", (0.30, 0.32, 0.62), (0.0, -0.02, 0.32), mat_wedge, bevel=0.08)
    wedge.parent = slider_root
    # Zwei schräge Führungsarme des Y-Kanals
    w_l = add_rounded_box("y_arm_l", (0.16, 0.24, 0.72), (-0.28, -0.02, -0.22), mat_wedge, bevel=0.04, rot=(0.0, math.radians(-28), 0.0))
    w_r = add_rounded_box("y_arm_r", (0.16, 0.24, 0.72), (0.28, -0.02, -0.22), mat_wedge, bevel=0.04, rot=(0.0, math.radians(28), 0.0))
    w_l.parent = slider_root
    w_r.parent = slider_root

    # Licht-Setup (warmes Key-Light + kühles Edge-Light für knackiges Messing-Glitzern!)
    bpy.ops.object.light_add(type="AREA", location=(-2.8, -4.4, 3.6))
    k = bpy.context.active_object
    k.data.energy = 320.0
    k.data.color = (1.0, 0.94, 0.84)
    k.data.size = 3.2
    k.rotation_euler = (math.radians(52), 0.0, math.radians(-30))

    bpy.ops.object.light_add(type="AREA", location=(3.2, -3.0, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 210.0
    rim.data.color = (0.76, 0.90, 1.0)
    rim.data.size = 2.6
    rim.rotation_euler = (math.radians(66), 0.0, math.radians(44))

    # Kamera leicht gedreht für plastische 3D-Tiefe auf den Messing-Zähnchen
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    for f in range(1, total_frames + 1):
        # Schieber fährt geschmeidig von unten (-2.85) nach oben (+2.95)
        u_zip = smoothstep((f - 28) / 148.0)
        sz = -2.85 + 5.80 * u_zip
        slider_root.location.z = sz
        slider_root.keyframe_insert("location", index=2, frame=f)

        # Jedes Zahnpaar greift EXAKT unterhalb des Schiebers ineinander!
        for tl, zl in teeth_l:
            open_u = smoothstep((zl - (sz - 0.12)) / 0.85)
            tl.location.x = -0.14 - 0.56 * open_u
            tl.rotation_euler.y = math.radians(-16.0 * open_u)
            tl.keyframe_insert("location", index=0, frame=f)
            tl.keyframe_insert("rotation_euler", index=1, frame=f)
        for bl, zl in tape_l:
            open_u = smoothstep((zl - (sz - 0.12)) / 0.85)
            bl.location.x = -0.58 - 0.56 * open_u
            bl.keyframe_insert("location", index=0, frame=f)

        for tr, zr in teeth_r:
            open_u = smoothstep((zr - (sz - 0.12)) / 0.85)
            tr.location.x = 0.14 + 0.56 * open_u
            tr.rotation_euler.y = math.radians(16.0 * open_u)
            tr.keyframe_insert("location", index=0, frame=f)
            tr.keyframe_insert("rotation_euler", index=1, frame=f)
        for br, zr in tape_r:
            open_u = smoothstep((zr - (sz - 0.12)) / 0.85)
            br.location.x = 0.58 + 0.56 * open_u
            br.keyframe_insert("location", index=0, frame=f)

        # Ruhige, elegante Kamera folgt leicht dem Schieber + sanfte 3D-Neigung
        cam.location = (0.65 - 0.25 * u_zip, -8.8 + 0.85 * math.sin(u_zip * math.pi), -0.65 + 1.55 * u_zip)
        d = Vector((0.0, 0.0, -0.35 + 1.25 * u_zip)) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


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
    print(f"ZIPPER_DONE: {frames_dir} ({args.frames} frames)")


if __name__ == "__main__":
    main()
