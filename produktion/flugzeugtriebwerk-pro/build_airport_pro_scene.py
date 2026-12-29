"""
build_airport_pro_scene.py – Wisonaut Premium Episode 1 (Flugzeugtriebwerk).

Baut die vollständig bearbeitbare, persistente Blender-Szene `airport_runway_pro.blend`
für Shots S1 (0.0–6.2s, F1–186), S2 (6.2–14.25s, F187–428) und S7 (82.4–92.0s, F2473–2760).

Assets (100 % lizenzgeprüft):
  - A350_nologo.glb (amvlab, CC BY 4.0)
  - alkantstrand_sunrise_2k.hdr (Poly Haven, CC0)
  - asphalt_04 & brushed_concrete_03 2K PBR (Poly Haven, CC0)
  - flood_lights_2k.gltf (Poly Haven, CC0)

Modi:
  --lookdev   Baut & speichert .blend und rendert 4 Hero-Lookdev-Stills (S1, S2, S7a, S7b)
  --render    Rendert alle Airport-Frames (S1: 1..186, S2: 187..428, S7: 2473..2760), resumierbar
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro")
ASSETS_DIR = OUT_DIR / "assets"
FRAMES_DIR = OUT_DIR / "frames"
LOOKDEV_DIR = OUT_DIR / "lookdev"
BLEND_PATH = OUT_DIR / "airport_runway_pro.blend"

for d in (OUT_DIR, FRAMES_DIR, LOOKDEV_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 2760

# Frame ranges handled by this .blend
AIRPORT_RANGES = [
    (1, 186),       # S1: Golden-Hour Runway Acceleration
    (187, 428),     # S2: Dynamic Push-in to Underwing Turbofan
    (2473, 2760),   # S7: Liftoff & Climb into Sunrise Sky
]


def enable_metal_gpu(sc, samples: int = 16):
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
    sc.cycles.adaptive_threshold = 0.045
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.render.use_persistent_data = True


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    enable_metal_gpu(sc, samples=20)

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
    sc.view_settings.exposure = -0.10

    # Compositor Fog Glow für Sonnenreflexe, Landescheinwerfer & Bahnlichter
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 1.4
        gl.size = 7
        gl.mix = -0.50
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    return sc


def setup_sunrise_world(sc):
    w = bpy.data.worlds.new("AirportSunriseWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.10

    hdri = ASSETS_DIR / "alkantstrand_sunrise_2k.hdr"
    if hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        # Offener Morgenhimmel / Horizont ohne braunen Hügel im Blickfeld
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(15.0))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.65, 0.78, 0.95, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warmes Golden-Hour-Hauptlicht (Sonne tief am Horizont)
    sun_d = bpy.data.lights.new("SunriseSun", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.84, 0.64)
    sun_d.angle = math.radians(1.4)
    sun = bpy.data.objects.new("SunriseSun", sun_d)
    sun.rotation_euler = Euler((math.radians(74.0), math.radians(-18.0), math.radians(38.0)))
    bpy.context.collection.objects.link(sun)


def make_pbr_mat(name: str, folder: str, scale: float = 1.0, roughness_mult: float = 1.0, tint=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tdir = ASSETS_DIR / folder
    diff = next(tdir.glob("*Diffuse*"), None)
    rough = next(tdir.glob("*Rough*"), None)
    nor = next(tdir.glob("*nor_gl*"), None)

    if diff:
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(diff))
        img.projection = "BOX"
        img.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.85
            mix.inputs["B"].default_value = tint
            nt.links.new(img.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])

    if rough:
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(rough))
        img.image.colorspace_settings.name = "Non-Color"
        img.projection = "BOX"
        img.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = roughness_mult
        nt.links.new(img.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])

    if nor:
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(str(nor))
        img.image.colorspace_settings.name = "Non-Color"
        img.projection = "BOX"
        img.projection_blend = 0.2
        nt.links.new(mp.outputs["Vector"], img.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.85
        nt.links.new(img.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_simple_mat(name, color, metallic=0.0, roughness=0.35, coat=0.0, emission=0.0, em_color=None):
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
    return mat


def add_box(name, loc, size, mat, rot=(0, 0, 0), apply_scale=False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    if apply_scale:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o


def build_airport_environment(mats):
    # Große Startbahn (Asphalt 2K PBR mit angewandter Skalierung -> gestochen scharfe Körnung!)
    add_box("Runway_Asphalt", (0.0, 120.0, -0.25), (48.0, 900.0, 0.5), mats["asphalt"], apply_scale=True)
    add_box("Apron_Concrete_L", (-52.0, 120.0, -0.28), (58.0, 900.0, 0.5), mats["concrete"], apply_scale=True)
    add_box("Apron_Concrete_R", (52.0, 120.0, -0.28), (58.0, 900.0, 0.5), mats["concrete"], apply_scale=True)
    add_box("Airport_Grass_L", (-180.0, 120.0, -0.35), (210.0, 1000.0, 0.5), mats["grass"])
    add_box("Airport_Grass_R", (180.0, 120.0, -0.35), (210.0, 1000.0, 0.5), mats["grass"])

    # Weiße Startbahn-Mittellinie, Randlinien & Threshold-Balken
    for y in range(-120, 480, 26):
        add_box(f"Centerline_{y}", (0.0, float(y), 0.015), (0.85, 14.0, 0.03), mats["paint_white"])
    for sx in (-21.0, 21.0):
        add_box(f"EdgeLine_{sx}", (sx, 120.0, 0.015), (0.65, 860.0, 0.03), mats["paint_white"])
    # Gelbe Rollweg-Markierung auf dem Vorfeld
    add_box("TaxiLine_R", (32.0, 60.0, 0.015), (0.45, 500.0, 0.03), mats["paint_yellow"])

    # Leuchtende Startbahn-Randfeuer (warmweiß/bernstein) für echte Nacht-/Morgenstimmung & Tempo-Gefühl!
    for y in range(-100, 440, 22):
        for sx in (-22.6, 22.6):
            add_box(f"RwyLightPost_{sx}_{y}", (sx, float(y), 0.25), (0.18, 0.18, 0.50), mats["steel_dark"])
            add_box(f"RwyLightBulb_{sx}_{y}", (sx, float(y), 0.56), (0.28, 0.28, 0.22), mats["light_amber"])

    # Hintergrund-Terminal & moderner Kontrollturm (räumliche Tiefe!)
    add_box("Terminal_Main", (-78.0, 110.0, 7.5), (24.0, 160.0, 15.0), mats["terminal_wall"])
    add_box("Terminal_Glass", (-65.8, 110.0, 8.2), (0.6, 152.0, 7.2), mats["terminal_glass"])
    add_box("Terminal_Roof", (-75.0, 110.0, 15.4), (32.0, 166.0, 1.1), mats["steel_dark"])
    # Tower
    add_box("Tower_Shaft", (-86.0, 220.0, 22.0), (7.5, 7.5, 44.0), mats["concrete"])
    add_box("Tower_Cab", (-86.0, 220.0, 46.5), (12.5, 12.5, 5.2), mats["terminal_glass"])
    add_box("Tower_Cap", (-86.0, 220.0, 49.8), (14.0, 14.0, 1.4), mats["steel_dark"])
    add_box("Tower_Beacon", (-86.0, 220.0, 51.2), (0.9, 0.9, 1.0), mats["light_red"])

    # Poly Haven CC0 3D-Flutlichtmasten im Vordergrund (Parallax & Realismus!)
    fl_path = ASSETS_DIR / "flood_lights" / "flood_lights_2k.gltf"
    if fl_path.exists():
        for idx, (fx, fy, rotz) in enumerate([(26.5, -24.0, 2.3), (26.5, 14.0, 2.1), (-26.5, 45.0, -0.9)]):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(fl_path))
            new_objs = [o for o in bpy.data.objects if o not in before]
            piv = bpy.data.objects.new(f"FloodLightRig_{idx}", None)
            piv.location = (fx, fy, 0.0)
            piv.rotation_euler = Euler((0.0, 0.0, rotz))
            piv.scale = (2.6, 2.6, 2.6)
            bpy.context.collection.objects.link(piv)
            for o in new_objs:
                if o.parent is None:
                    o.parent = piv


def import_and_rig_a350(mats):
    rig = bpy.data.objects.new("A350_Rig", None)
    bpy.context.collection.objects.link(rig)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS_DIR / "A350_nologo.glb"))
    imported = [o for o in bpy.data.objects if o not in before]
    for o in imported:
        if o.parent is None:
            o.parent = rig
        if o.type == "MESH":
            # Smooth shading & edler Luftfahrt-Klarlack auf dem A350!
            for p in o.data.polygons:
                p.use_smooth = True
            for slot in o.material_slots:
                if slot.material and slot.material.use_nodes:
                    bsdf = slot.material.node_tree.nodes.get("Principled BSDF")
                    if bsdf:
                        bsdf.inputs["Roughness"].default_value = 0.22
                        if "Coat Weight" in bsdf.inputs:
                            bsdf.inputs["Coat Weight"].default_value = 0.65

    # Leuchtende Landescheinwerfer & Positionslichter (sauber an A350-Rumpf & Flügelspitzen, keine groben Zusatz-Klötze!)
    for lx, ly, lz, mat in [
        (0.0, 24.5, -1.8, mats["light_white"]),
        (-33.5, -12.5, 4.2, mats["light_red"]),
        (33.5, -12.5, 4.2, mats["light_green"]),
    ]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.28, location=(lx, ly, lz))
        lb = bpy.context.active_object
        lb.data.materials.append(mat)
        lb.parent = rig

    # A350-Bewegung:
    # S1 (F1..186): Startlauf auf der Bahn (Y = -65 -> +20)
    # S2 (F187..428): Weiterer Startlauf (Y = +20 -> +115)
    # S7 (F2473..2760): Rotation & epischer Steigflug in den Morgenhimmel!
    base_z = 4.25
    keys = [
        (1,    (0.0, -65.0, base_z), (0.0, 0.0, 0.0)),
        (186,  (0.0,  20.0, base_z), (0.0, 0.0, 0.0)),
        (428,  (0.0, 115.0, base_z), (0.0, 0.0, 0.0)),
        (2473, (0.0,  55.0, base_z), (0.0, 0.0, 0.0)),
        (2545, (0.0, 108.0, base_z + 3.0), (math.radians(9.0), 0.0, 0.0)),
        (2640, (0.0, 180.0, base_z + 22.0), (math.radians(14.0), 0.0, 0.0)),
        (2760, (0.0, 275.0, base_z + 56.0), (math.radians(14.5), 0.0, 0.0)),
    ]
    for fr, loc, rot in keys:
        rig.location = loc
        rig.rotation_euler = Euler(rot)
        rig.keyframe_insert(data_path="location", frame=fr)
        rig.keyframe_insert(data_path="rotation_euler", frame=fr)

    return rig


def setup_camera(sc, rig):
    target = bpy.data.objects.new("AirportCamTarget", None)
    bpy.context.collection.objects.link(target)

    cd = bpy.data.cameras.new("AirportHeroCam")
    cd.lens = 40.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.2
    cd.clip_end = 1500.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 4.5
    cam = bpy.data.objects.new("AirportHeroCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Filmische Multi-Shot-Kameraregie (harte Schnitte zwischen S1, S2 und S7, absolut kollisionsfrei!)
    cam_keys = [
        # S1 (F1..186): Epischer 3/4-Front-Shot auf den ganzen A350 beim Startlauf über die beleuchtete Bahn!
        (1,    (34.0, -18.0, 4.5),  (0.0, -58.0, 5.2), 34.0),
        (186,  (38.0,  62.0, 7.2),  (0.0,  22.0, 5.5), 38.0),
        # S2 (F187..428): Schräg von VORNE-RECHTS auf Tragfläche & mächtiges Triebwerk (kein Flügel-Clipping!)
        (187,  (24.0,  64.0, 4.2),  (9.5,  28.0, 3.2), 45.0),
        (330,  (19.0, 114.0, 3.8),  (9.5,  84.0, 3.0), 54.0),
        (428,  (15.5, 148.0, 3.6),  (9.5, 124.0, 2.9), 64.0),
        # S7 (F2473..2760): Epischer Abhebe-Shot an den Bahnlichtern vorbei -> A350 steigt majestätisch auf!
        (2473, (40.0, 110.0, 3.5),  (0.0,  58.0, 5.2), 32.0),
        (2590, (44.0, 172.0, 6.0),  (0.0, 140.0, 15.0), 36.0),
        (2760, (36.0, 220.0, 12.0), (0.0, 270.0, 56.0), 42.0),
    ]
    for fr, cloc, tloc, lens in cam_keys:
        cam.location = cloc
        cam.keyframe_insert(data_path="location", frame=fr)
        target.location = tloc
        target.keyframe_insert(data_path="location", frame=fr)
        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=fr)

    # Konstante Interpolation exakt an den Schnittgrenzen (F186->187 und F428->2473)
    def iter_fcurves(act):
        if hasattr(act, "fcurves"):
            yield from act.fcurves
        else:
            for layer in getattr(act, "layers", []):
                for strip in getattr(layer, "strips", []):
                    for bag in getattr(strip, "channelbags", []):
                        yield from getattr(bag, "fcurves", [])

    for obj in (cam, target, cd):
        ad = obj.animation_data
        if ad and ad.action:
            for fc in iter_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in (186, 428):
                        kp.interpolation = "CONSTANT"


def build_and_save():
    sc = setup_scene()
    setup_sunrise_world(sc)
    mats = {
        "asphalt": make_pbr_mat("AsphaltPBR", "asphalt_04", scale=0.14, roughness_mult=0.95),
        "concrete": make_pbr_mat("ConcretePBR", "brushed_concrete_03", scale=0.12, roughness_mult=1.0),
        "grass": make_simple_mat("AirportGrass", (0.14, 0.20, 0.11), roughness=0.92),
        "paint_white": make_simple_mat("PaintWhite", (0.88, 0.88, 0.86), roughness=0.55),
        "paint_yellow": make_simple_mat("PaintYellow", (0.85, 0.62, 0.08), roughness=0.50),
        "steel_dark": make_simple_mat("SteelDark", (0.16, 0.18, 0.21), metallic=0.85, roughness=0.35),
        "titanium": make_simple_mat("Titanium", (0.48, 0.51, 0.55), metallic=0.92, roughness=0.26),
        "tire": make_simple_mat("TireRubber", (0.04, 0.04, 0.045), roughness=0.85),
        "terminal_wall": make_simple_mat("TerminalWall", (0.68, 0.70, 0.73), metallic=0.2, roughness=0.45),
        "terminal_glass": make_simple_mat("TerminalGlass", (0.12, 0.20, 0.28), metallic=0.35, roughness=0.08, coat=1.0),
        "light_amber": make_simple_mat("LightAmber", (1.0, 0.72, 0.22), emission=12.0, em_color=(1.0, 0.72, 0.22)),
        "light_white": make_simple_mat("LightWhite", (1.0, 0.96, 0.88), emission=24.0, em_color=(1.0, 0.96, 0.88)),
        "light_red": make_simple_mat("LightRed", (1.0, 0.12, 0.08), emission=16.0, em_color=(1.0, 0.12, 0.08)),
        "light_green": make_simple_mat("LightGreen", (0.10, 1.0, 0.30), emission=16.0, em_color=(0.10, 1.0, 0.30)),
    }
    build_airport_environment(mats)
    rig = import_and_rig_a350(mats)
    setup_camera(sc, rig)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print("SAVED AIRPORT BLEND:", BLEND_PATH, flush=True)
    return sc


def main():
    if "--lookdev" in sys.argv:
        sc = build_and_save()
        for label, fr in [("S1_f045", 45), ("S2_f390", 390), ("S7_f2560", 2560), ("S7_f2720", 2720)]:
            sc.frame_set(fr)
            out_p = LOOKDEV_DIR / f"airport_{label}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print("LOOKDEV SAVED:", out_p, flush=True)
        return

    if "--render" in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        sc = bpy.context.scene
        enable_metal_gpu(sc, samples=12)
        sc.cycles.adaptive_threshold = 0.06
        total = sum(b - a + 1 for a, b in AIRPORT_RANGES)
        done = 0
        for a, b in AIRPORT_RANGES:
            for fr in range(a, b + 1):
                done += 1
                out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
                if out_p.exists() and out_p.stat().st_size > 12_000:
                    continue
                sc.frame_set(fr)
                sc.render.filepath = str(out_p)
                bpy.ops.render.render(write_still=True)
                if done % 30 == 0 or done == total:
                    print(f"AIRPORT PROGRESS: {done}/{total} ({100.0 * done / total:.1f}%)", flush=True)
        print("ALL AIRPORT FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
