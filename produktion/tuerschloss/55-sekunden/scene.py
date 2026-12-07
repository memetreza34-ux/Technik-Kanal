"""3D-Technik-Animation: Mechanisches Türschloss (Profilzylinder & Scherlinie).

Hochdetaillierte CAD-Darstellung in Blender EEVEE (16 Samples, weiche Area-Lights,
prozedurale Holzmaserung & gebürstetes Messing):
- Eichenholz-Tür mit Türklinke, Stulpschiene & ausfahrendem Stahlriegel
- Euro-Profilzylinder im Längsschnitt mit 5 Stiftpaaren & echten Spiralfedern
- Sichtbare Scherlinie, falscher vs. richtiger gezackter Schlüssel & Schließnase
"""

import os
import sys
from math import cos, pi, radians, sin
import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit

CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/tuerschloss/55-sekunden/audio/captions.json"
DEFAULT_OUT = "/Volumes/T7/Technik-Ausgaben/tuerschloss-58s/frames"
FPS = 30
TOTAL_FRAMES = 1785  # 59.5s (Voiceover 57.948s + ~1.5s Puffer)


def parse_cli():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = DEFAULT_OUT
    if "--out" in args:
        out_dir = args[args.index("--out") + 1]
    return out_dir


def make_wood_mat(name: str, col_a=(0.38, 0.22, 0.10), col_b=(0.22, 0.12, 0.05)):
    """Organische Eichenholz-Maserung über gestrecktes Noise (keine gleichmäßigen Rillen)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.50
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14.0, 14.0, 1.2)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.4
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    noise.inputs["Distortion"].default_value = 1.4
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (*col_b, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*col_a, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_brushed_mat(name: str, color=(0.86, 0.66, 0.28), metallic=0.95, roughness=0.24, alpha=1.0):
    """Fein gebürstetes Metall (Messing / Edelstahl) ohne Plastik-Look."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (4.0, 65.0, 65.0)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 12.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = max(0.08, roughness - 0.06)
    map_r.inputs["To Max"].default_value = min(0.70, roughness + 0.07)
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if alpha < 1.0:
        mat.blend_method = "BLEND"
    return mat


def aim_light(name: str, target_pt=(0.0, 0.0, 0.15)):
    obj = bpy.data.objects[name]
    direction = Vector(target_pt) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_studio_lights():
    """Ausgewogene Studio-Area-Lights ohne Überbelichtung."""
    kit.add_light("KeyArea", "AREA", (-1.4, 3.0, 1.5), 160, (1.0, 0.96, 0.90), size=3.0)
    aim_light("KeyArea", (0.0, 0.0, 0.18))

    kit.add_light("RimArea", "AREA", (1.8, 2.2, 1.2), 110, (0.88, 0.94, 1.0), size=2.2)
    aim_light("RimArea", (0.2, 0.0, 0.15))

    kit.add_light("FillArea", "AREA", (0.0, 2.8, -0.5), 85, (0.98, 0.98, 1.0), size=3.2)
    aim_light("FillArea", (0.0, 0.0, 0.15))


def build_key(name: str, cuts, mat, parent):
    """Baut einen realistischen gezackten Profilschlüssel entlang +X (von links einsteckbar)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.parent = parent

    # Schaft-Profil (X-Z Ebene, Dicke entlang Y): Spitze bei x=0.42, Rücken unten bei z=-0.06
    # cuts = 5 Zacken-Höhen (z_top bei jedem Stift)
    xs = [-0.46, -0.36, -0.22, -0.08, 0.06, 0.20]
    pts = [(-0.48, -0.06), (0.38, -0.06), (0.44, -0.02), (0.44, 0.02), (0.35, 0.04)]
    # Zacken von rechts (+0.20) nach links (-0.36)
    for px, cz in reversed(list(zip(xs[1:], cuts))):
        pts.append((px + 0.045, 0.035))
        pts.append((px + 0.015, cz))
        pts.append((px - 0.015, cz))
        pts.append((px - 0.045, 0.035))
    pts.append((-0.48, 0.045))

    blade = kit.add_extruded_profile(f"{name}_Blade", pts, 0.024, 0.0, mat, bevel=0.002, parent=root)
    blade.rotation_euler = (pi / 2.0, 0.0, 0.0)
    blade.location = (0.0, 0.012, 0.0)

    # Schlüsselreide (Griff) links bei x = -0.64
    kit.add_box(f"{name}_Bow", (-0.64, 0.0, -0.01), (0.30, 0.034, 0.24), mat, bevel=0.045, parent=root)
    kit.add_cyl(f"{name}_BowHole", (-0.70, 0.0, -0.01), 0.042, 0.040, mat, rot=(pi / 2, 0, 0), segs=18, parent=root)
    return root


def build_lock(mats):
    objs = {}
    root = bpy.data.objects.new("LockAssembly", None)
    bpy.context.collection.objects.link(root)

    # --- 1. HINTERGRUND & HOLZTÜR (mit Falz, Stulpschiene & Türklinke) ---
    # Dezenter dunkler Atelier-Hintergrund hinter der Tür
    kit.add_box("BackStudioWall", (0.0, -1.8, 0.2), (9.0, 0.1, 7.0), mats["bg_wall"], parent=root)

    # Hintere Türhälfte (bleibt im Schnitt stehen, rechts ab x=-0.38, damit links der Zylinder & Schlüssel sichtbar rausschauen!)
    kit.add_box("DoorBack", (0.48, -0.15, 0.10), (1.76, 0.22, 3.40), mats["wood_door"], bevel=0.015, parent=root)
    # Dunkler Schlosskasten NUR HINTER dem Zylinder (y = -0.075, blockiert nicht!)
    kit.add_box("MortisePocket", (0.35, -0.085, 0.15), (1.35, 0.02, 1.35), mats["dark_metal"], parent=root)

    # Stulpschiene rechts an der Türkante (x = +1.36)
    kit.add_box("Faceplate", (1.37, 0.0, 0.15), (0.04, 0.28, 1.50), mats["steel_plate"], bevel=0.005, parent=root)

    # Ausfahrender massiver Stahlriegel (bei x = +1.15 .. +1.57, z = +0.02)
    bolt = kit.add_box("Deadbolt", (1.15, 0.0, 0.02), (0.44, 0.10, 0.24), mats["steel_bolt"], bevel=0.012, parent=root)
    objs["bolt"] = bolt

    # Türklinke oben auf der Hinterseite (für Realität & Proportion)
    kit.add_cyl("HandleBackRosette", (0.12, -0.27, 0.72), 0.15, 0.02, mats["steel_plate"], rot=(pi / 2, 0, 0), segs=28, parent=root)
    kit.add_cyl("HandleBackNeck", (0.12, -0.33, 0.72), 0.04, 0.12, mats["steel_plate"], rot=(pi / 2, 0, 0), segs=20, parent=root)
    kit.add_box("HandleBackLever", (0.44, -0.40, 0.72), (0.68, 0.045, 0.055), mats["steel_plate"], bevel=0.015, parent=root)

    # Vordere Türhälfte + Rosette + Klinke (fährt beim Schnitt weg!)
    door_front = bpy.data.objects.new("DoorFrontGroup", None)
    bpy.context.collection.objects.link(door_front)
    door_front.parent = root
    kit.add_box("DoorFront", (0.48, 0.14, 0.10), (1.76, 0.18, 3.40), mats["wood_door"], bevel=0.015, parent=door_front)
    kit.add_cyl("HandleFrontRosette", (0.12, 0.24, 0.72), 0.15, 0.022, mats["steel_plate"], rot=(pi / 2, 0, 0), segs=28, parent=door_front)
    kit.add_cyl("HandleFrontNeck", (0.12, 0.30, 0.72), 0.04, 0.12, mats["steel_plate"], rot=(pi / 2, 0, 0), segs=20, parent=door_front)
    kit.add_box("HandleFrontLever", (0.44, 0.37, 0.72), (0.68, 0.045, 0.055), mats["steel_plate"], bevel=0.015, parent=door_front)
    kit.add_cyl("CylinderRosetteFront", (-0.38, 0.0, 0.08), 0.16, 0.024, mats["brass_brushed"], rot=(0, pi / 2, 0), segs=32, parent=door_front)
    objs["door_front"] = door_front

    # --- 2. EURO-PROFILZYLINDER (Messing, Längsschnitt!) ---
    # Hintere Hälfte des Messing-Zylinders (bleibt im Schnitt stehen, Y = -0.10..-0.015)
    kit.add_box("CylUpperBack", (-0.08, -0.06, 0.27), (0.98, 0.08, 0.30), mats["brass_brushed"], bevel=0.008, parent=root)
    kit.add_box("CylLowerBack", (-0.08, -0.06, 0.03), (0.98, 0.09, 0.18), mats["brass_brushed"], bevel=0.008, parent=root)
    # Dunkle Schnitt-Rückwand direkt hinter den Stiften (y = -0.018) für maximalen Kontrast
    kit.add_box("CylCutPocket", (-0.08, -0.018, 0.22), (0.86, 0.01, 0.36), mats["dark_metal"], parent=root)

    # Vordere Gehäusehälfte (fährt beim Schnitt weg!)
    cyl_front = bpy.data.objects.new("CylFrontGroup", None)
    bpy.context.collection.objects.link(cyl_front)
    cyl_front.parent = root
    kit.add_box("CylUpperFront", (-0.08, 0.06, 0.27), (0.98, 0.08, 0.30), mats["brass_cover"], bevel=0.008, parent=cyl_front)
    kit.add_box("CylLowerFront", (-0.08, 0.06, 0.03), (0.98, 0.09, 0.18), mats["brass_cover"], bevel=0.008, parent=cyl_front)
    objs["cyl_front"] = cyl_front

    # --- 3. DREHBARER ZYLINDERKERN & SCHLIESSNASE ---
    # Zentrum des Zylinderkerns liegt bei z = 0.04, y = -0.085 (damit Schlüsselzacken & Kernstifte komplett frei davor liegen!)
    core_rot = bpy.data.objects.new("CorePivot", None)
    core_rot.location = (0.0, 0.0, 0.04)
    bpy.context.collection.objects.link(core_rot)
    core_rot.parent = root
    kit.add_cyl("CylinderCore", (-0.12, -0.085, 0.0), 0.105, 0.88, mats["brass_core"], rot=(0, pi / 2, 0), segs=32, parent=core_rot)
    # Schließnase (Cam) rechts am Kern (bei x = +0.44) – greift beim Drehen in den Riegel!
    kit.add_box("LockCam", (0.44, 0.0, -0.06), (0.09, 0.08, 0.22), mats["dark_metal"], bevel=0.008, parent=core_rot)
    objs["core_rot"] = core_rot

    # --- 4. SCHERLINIE (exakt bei z = 0.04 + 0.105 = 0.145) ---
    z_shear = 0.145
    shear_line = kit.add_box("ShearLineGlow", (-0.08, 0.032, z_shear), (0.78, 0.012, 0.009), mats["shear_glow"], parent=root)
    objs["shear_line"] = shear_line

    # --- 5. FÜNF STIFTPAARE + ECHTE SPIRALFEDERN ---
    pin_xs = [-0.36, -0.22, -0.08, 0.06, 0.20]
    # Jede Position hat eine individuelle Trennfuge (Kernstift-Länge), damit das Profil echt aussieht!
    # Passende Zacken-Höhe (z_tip, bei der Trennfuge exakt auf z_shear = 0.145 liegt):
    good_cuts = [0.055, 0.032, 0.068, 0.040, 0.060]
    # Kernstift-Höhe = z_shear - (0.04 + cut_z), so dass bei z_tip = 0.04 + cut_z das obere Ende exakt z_shear erreicht!
    key_pin_heights = [z_shear - (0.04 + cz) for cz in good_cuts]
    driver_h = 0.135
    z_spring_top = 0.405

    pins = []
    for idx, px in enumerate(pin_xs):
        kp_h = key_pin_heights[idx]
        # Kernstift (Silberstahl, mit konischer Spitze unten)
        kp = kit.add_cyl(f"KeyPin_{idx}", (px, 0.025, 0.0), 0.024, kp_h, mats["steel_pin"], segs=20, parent=root)
        # Gehäusestift (Messing, oben)
        dp = kit.add_cyl(f"DriverPin_{idx}", (px, 0.025, 0.0), 0.024, driver_h, mats["brass_brushed"], segs=20, parent=root)
        # Echte Spiralfeder darüber
        sp = kit.add_helix_spring(f"PinSpring_{idx}", (px, 0.025, 0.24), (px, 0.025, z_spring_top), 0.022, 0.0048, 6.5, mats["steel_spring"], parent=root)
        pins.append({
            "x": px,
            "kp": kp,
            "kp_h": kp_h,
            "dp": dp,
            "driver_h": driver_h,
            "sp": sp,
            "good_cut": good_cuts[idx],
        })
    objs["pins"] = pins
    objs["z_shear"] = z_shear
    objs["z_spring_top"] = z_spring_top

    # --- 6. FALSCHER & RICHTIGER SCHLÜSSEL ---
    bad_cuts = [0.075, 0.015, 0.042, 0.072, 0.025]
    objs["bad_cuts"] = bad_cuts
    objs["good_cuts"] = good_cuts

    bad_key = build_key("BadKey", bad_cuts, mats["bad_key"], core_rot)
    good_key = build_key("GoodKey", good_cuts, mats["good_key"], core_rot)
    objs["bad_key"] = bad_key
    objs["good_key"] = good_key

    return objs


def main():
    out_dir = parse_cli()
    cues = kit.load_cues(CAPTIONS_PATH, {
        "cut": "schauen",
        "springs": "spiralfedern",
        "driver": "gehäusestift",
        "keypin": "kernstift",
        "shear": "scherlinie",
        "bad_in": "zacke",
        "jam": "verkeilt",
        "good_in": "gleitest",
        "aligned": "trennfugen",
        "cam": "schließnase",
        "bolt": "stahlriegel",
    }, fps=FPS)

    scene = kit.setup_scene(
        theme="dark",
        width=1080,
        height=1920,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=16,
        exposure=-0.05,
        bloom=True,
    )
    setup_studio_lights()

    cam, target = kit.setup_camera(scene, lens=44.0, dof=True, fstop=4.5)

    mats = {
        "bg_wall": kit.make_mat("BgWall", (0.05, 0.06, 0.08), 0.0, 0.85),
        "wood_door": make_wood_mat("OakDoor"),
        "dark_metal": make_brushed_mat("DarkMetal", (0.07, 0.08, 0.10), metallic=0.80, roughness=0.40),
        "brass_brushed": make_brushed_mat("BrassBrushed", (0.86, 0.66, 0.28), metallic=0.95, roughness=0.22),
        "brass_cover": make_brushed_mat("BrassCover", (0.86, 0.66, 0.28), metallic=0.95, roughness=0.22, alpha=1.0),
        "brass_core": make_brushed_mat("BrassCore", (0.92, 0.72, 0.34), metallic=0.96, roughness=0.18),
        "steel_plate": make_brushed_mat("SteelPlate", (0.76, 0.79, 0.83), metallic=0.94, roughness=0.22),
        "steel_bolt": make_brushed_mat("SteelBolt", (0.82, 0.85, 0.89), metallic=0.96, roughness=0.16),
        "steel_pin": make_brushed_mat("SteelPin", (0.88, 0.90, 0.93), metallic=0.95, roughness=0.16),
        "steel_spring": make_brushed_mat("SteelSpring", (0.72, 0.75, 0.80), metallic=0.92, roughness=0.20),
        "bad_key": make_brushed_mat("BadKeyMat", (0.64, 0.28, 0.20), metallic=0.90, roughness=0.26),
        "good_key": make_brushed_mat("GoodKeyMat", (0.68, 0.72, 0.78), metallic=0.92, roughness=0.24),
        "shear_glow": kit.make_mat("ShearGlow", (0.10, 0.85, 1.0), 0.0, 0.2, emission=0.0),
    }

    objs = build_lock(mats)

    f_cut = cues["cut"]["frame"]          # ~154
    f_spr = cues["springs"]["frame"]      # ~239
    f_drv = cues["driver"]["frame"]       # ~443
    f_sh = cues["shear"]["frame"]         # ~660
    f_bad = cues["bad_in"]["frame"] - 60  # ~780
    f_jam = cues["jam"]["frame"]          # ~1021
    f_good = cues["good_in"]["frame"]     # ~1052
    f_aln = cues["aligned"]["frame"]      # ~1297
    f_turn = cues["cam"]["frame"] - 68    # ~1432
    f_bolt = cues["bolt"]["frame"]        # ~1566

    shots = [
        (0, 1, (-0.15, 3.65, 0.35), (0.02, 0.0, 0.22)),              # S1: Eichen-Tür + Türklinke + Messing-Zylinder + Schlüssel
        (f_cut, 65, (-0.08, 2.25, 0.20), (-0.08, 0.0, 0.16)),          # S2: Schnitt öffnet -> Blick auf alle 5 Federn & Stifte
        (f_drv - 15, 65, (-0.08, 1.65, 0.20), (-0.08, 0.0, 0.18)),     # S3: Nah auf Gehäusestift, Kernstift & Scherlinie
        (f_bad - 15, 70, (-0.18, 2.65, 0.18), (-0.18, 0.0, 0.14)),     # S4: Falscher Schlüssel komplett sichtbar & verkeilt
        (f_good - 10, 70, (-0.18, 2.65, 0.18), (-0.18, 0.0, 0.14)),    # S5: Richtiger Schlüssel gleitet rein -> Scherlinie grün!
        (f_turn - 20, 75, (0.98, 3.65, 0.16), (0.98, 0.0, 0.08)),      # S6: Kern + Schließnase drehen -> Stahlriegel fährt aus!
    ]

    def set_alpha(mat, alpha: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Alpha"].default_value = alpha

    def set_mat_em(mat, col, em: float):
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = em

    def apply_frame(f: int):
        # Leichte Erschütterung beim Verkeilen (f=55..110 und f_jam-15..f_jam)
        jam_shake = max(
            kit.cam_impact(f, 70, dur_f=8, strength=0.012),
            kit.cam_impact(f, f_jam - 12, dur_f=10, strength=0.014),
        )
        kit.cam_shots(cam, target, f, shots, drift=0.006, shake=jam_shake)

        # 1. Vordere Türhälfte & vorderes Messinggehäuse fahren ab f_cut sauber weg
        cut_open = kit.ease_in_out_cubic(f_cut, f_cut + 34, f)
        objs["door_front"].location = (0.0, 0.85 * cut_open, 0.0)
        objs["cyl_front"].location = (0.0, 0.45 * cut_open, 0.0)
        set_alpha(mats["brass_cover"], 1.0 - kit.smoothstep(0.15, 0.65, cut_open))
        hide_cov = cut_open > 0.72
        for grp in (objs["door_front"], objs["cyl_front"]):
            grp.hide_render = hide_cov
            for ch in grp.children:
                ch.hide_render = hide_cov

        # 2. Schlüssel-Einschub & Wechsel:
        #    - Intro + Bad-Test: bad_key steckt bis f_good-45, zieht dann nach links (-X) raus
        #    - Good-Test: good_key fährt ab f_good+10 von links (-X) rein!
        bad_in_amount = 1.0 - kit.ease_in_out_cubic(f_good - 48, f_good - 12, f)
        good_in_amount = kit.ease_in_out_cubic(f_good + 5, f_good + 75, f)

        objs["bad_key"].location = (-1.15 * (1.0 - bad_in_amount), 0.025, 0.0)
        objs["bad_key"].hide_render = bad_in_amount < 0.02
        for ch in objs["bad_key"].children:
            ch.hide_render = bad_in_amount < 0.02

        objs["good_key"].location = (-1.15 * (1.0 - good_in_amount), 0.025, 0.0)
        objs["good_key"].hide_render = good_in_amount < 0.02
        for ch in objs["good_key"].children:
            ch.hide_render = good_in_amount < 0.02

        # 3. Dynamische Stift-Positionen (reagieren physikalisch auf Key-Einschub!)
        #    Key-Zacken sitzen bei x = pin_x wenn key_in_amount == 1.0
        #    Sobald der Schlüsselkopf über x_pin gleitet, drückt er den Stift hoch.
        z_shear = objs["z_shear"]
        z_spring_top = objs["z_spring_top"]
        for idx, p in enumerate(objs["pins"]):
            # Lokales X der Schlüsselspitze im Welt-Koordinatensystem
            bad_tip_x = 0.44 - 1.15 * (1.0 - bad_in_amount)
            good_tip_x = 0.44 - 1.15 * (1.0 - good_in_amount)

            # Standard-Ruhelage (ohne Schlüssel): Kernstift fällt tief in den Kern
            z_rest = -0.022
            z_bot = z_rest

            if bad_in_amount > 0.05 and bad_tip_x > p["x"] - 0.04:
                # Falscher Schlüssel erreicht Stift idx -> drückt auf bad_cut
                eng = kit.smoothstep(p["x"] - 0.04, p["x"] + 0.04, bad_tip_x)
                z_bot = z_rest + eng * (objs["bad_cuts"][idx] - z_rest)
            elif good_in_amount > 0.05 and good_tip_x > p["x"] - 0.04:
                # Richtiger Schlüssel erreicht Stift idx -> drückt exakt auf good_cut!
                eng = kit.smoothstep(p["x"] - 0.04, p["x"] + 0.04, good_tip_x)
                z_bot = z_rest + eng * (objs["good_cuts"][idx] - z_rest)

            kp_center = z_bot + p["kp_h"] * 0.5
            dp_center = z_bot + p["kp_h"] + p["driver_h"] * 0.5
            dp_top = z_bot + p["kp_h"] + p["driver_h"]

            p["kp"].location = (p["x"], 0.025, kp_center)
            p["dp"].location = (p["x"], 0.025, dp_center)
            kit.update_helix_spring(p["sp"], (p["x"], 0.025, dp_top), (p["x"], 0.025, z_spring_top), 0.022, 6.5)

        # 4. Scherlinie-Farbe: Cyan beim Erklären/Falsch-Test, Grün sobald alle 5 Stifte exakt ausgerichtet!
        aligned = kit.smoothstep(f_good + 70, f_good + 95, f)
        shear_vis = kit.smoothstep(f_sh - 25, f_sh + 10, f)
        if aligned > 0.5:
            set_mat_em(mats["shear_glow"], (0.15, 0.95, 0.42), 3.6 * shear_vis)
        else:
            set_mat_em(mats["shear_glow"], (0.10, 0.85, 1.0), 2.8 * shear_vis)

        # 5. Zylinderkern-Drehung & Stahlriegel:
        #    - Ruckelt blockiert bei Intro (f=55..100) und bei Bad-Test (f_jam-25..f_jam+5)
        #    - Dreht sich ab f_turn um 360° frei -> schiebt Stahlriegel nach +X aus der Tür!
        jam_rot = 5.0 * (kit.pulse(f, 55, 36) + kit.pulse(f, f_jam - 24, 30))
        full_turn = 360.0 * kit.ease_in_out_cubic(f_turn, f_bolt + 35, f)
        objs["core_rot"].rotation_euler = (radians(jam_rot + full_turn), 0.0, 0.0)

        # Stahlriegel fährt ab f_turn + 18 synchron um +0.42m aus (Origin liegt bei 0,0,0!)
        bolt_ext = kit.ease_in_out_cubic(f_turn + 18, f_bolt + 35, f)
        objs["bolt"].location = (0.42 * bolt_ext, 0.0, 0.0)

    kit.render_frames(scene, out_dir, apply_frame, test_frames=(25, 250, 500, 900, 1340, 1600))


if __name__ == "__main__":
    main()
