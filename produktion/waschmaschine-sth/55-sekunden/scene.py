"""3D-Technik-Animation im so.thats.how-Stil: Waschmaschine (Fallprinzip, Heizstab, Schleudergang & Betonblock).

Ästhetik exakt nach Analyse von @so.thats.how:
- Tiefdunkler Studio-Hintergrund (#04070E) mit weichen Area-Lights & selektivem Bloom
- Halbtransparentes X-Ray-Gehäuse ab Schnitt (alpha=0.14)
- Gelochte Edelstahltrommel, 3 Mitnehmerrippen, fallende Wäsche, glühender Heizstab
- 4 echte Spiralfedern, Stoßdämpfer und rauer Betonblock oben mit Bolzen
"""

import sys
from math import cos, pi, radians, sin
import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit

CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/waschmaschine-sth/55-sekunden/audio/captions.json"
DEFAULT_OUT = "/Volumes/T7/Technik-Ausgaben/waschmaschine-sth-45s/frames"
FPS = 30
TOTAL_FRAMES = 1365  # 45.5s (Voiceover 43.978s + 1.5s Puffer)


def parse_cli():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = DEFAULT_OUT
    if "--out" in args:
        out_dir = args[args.index("--out") + 1]
    return out_dir


def aim_light(name: str, target_pt=(0.0, 0.0, 0.55)):
    obj = bpy.data.objects[name]
    direction = Vector(target_pt) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_concrete_mat(name: str):
    """Rauer grauer/leicht bräunlicher Betonblock mit Poren-Textur (wie CONCRETE bei so.thats.how)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.32, 0.27, 0.25, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.54, 0.48, 0.45, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def setup_sth_lights():
    """Weiche Studio-Lichter auf dunklem Hintergrund (keine harten Punkt-Spots)."""
    kit.add_light("KeyArea", "AREA", (-1.8, 3.2, 2.1), 240, (0.94, 0.97, 1.0), size=2.8)
    aim_light("KeyArea", (0.0, 0.0, 0.60))

    kit.add_light("RimArea", "AREA", (2.0, -0.6, 1.9), 220, (0.72, 0.86, 1.0), size=2.4)
    aim_light("RimArea", (0.0, 0.0, 0.60))

    kit.add_light("WarmBottom", "AREA", (0.2, 2.4, -0.2), 110, (1.0, 0.85, 0.68), size=2.4)
    aim_light("WarmBottom", (0.0, 0.0, 0.50))


def build_washer(mats):
    objs = {}
    root = bpy.data.objects.new("WasherRoot", None)
    bpy.context.collection.objects.link(root)

    # --- 1. GEHÄUSE (wird ab f_cut halbtransparent X-Ray!) ---
    shell = bpy.data.objects.new("ShellGroup", None)
    bpy.context.collection.objects.link(shell)
    shell.parent = root

    # Weiß-bläuliches Gehäuse (6 Wände als Rahmen/X-Ray)
    kit.add_box("CabBack", (0.0, -0.58, 0.65), (1.24, 0.04, 1.32), mats["shell_xray"], bevel=0.02, parent=shell)
    kit.add_box("CabLeft", (-0.60, 0.0, 0.65), (0.04, 1.16, 1.32), mats["shell_xray"], bevel=0.02, parent=shell)
    kit.add_box("CabRight", (0.60, 0.0, 0.65), (0.04, 1.16, 1.32), mats["shell_xray"], bevel=0.02, parent=shell)
    kit.add_box("CabTop", (0.0, 0.0, 1.30), (1.24, 1.20, 0.04), mats["shell_xray"], bevel=0.02, parent=shell)
    kit.add_box("CabBot", (0.0, 0.0, 0.01), (1.24, 1.20, 0.04), mats["dark_base"], bevel=0.01, parent=root)
    # Vordere Frontplatte + Bedienfeld (fährt ab f_cut weg für freien Blick auf Betonblock & Federn!)
    front_group = bpy.data.objects.new("FrontGroup", None)
    bpy.context.collection.objects.link(front_group)
    front_group.parent = root
    kit.add_box("CabFront", (0.0, 0.58, 0.65), (1.24, 0.04, 1.32), mats["shell_front"], bevel=0.02, parent=front_group)
    kit.add_box("Drawer", (-0.36, 0.60, 1.16), (0.34, 0.05, 0.14), mats["panel_white"], bevel=0.01, parent=front_group)
    kit.add_cyl("DialKnob", (0.0, 0.62, 1.16), 0.07, 0.05, mats["chrome"], rot=(pi / 2, 0, 0), segs=24, parent=front_group)
    kit.add_box("LedScreen", (0.34, 0.61, 1.16), (0.28, 0.03, 0.10), mats["screen_glow"], bevel=0.008, parent=front_group)
    objs["front_group"] = front_group

    # Bullauge & schwarze Gummi-Manschette (vor CabFront bei y=0.61 sichtbar, bleibt als Rahmen stehen!)
    kit.add_torus("DoorChrome", (0.0, 0.61, 0.58), 0.37, 0.032, mats["chrome"], rot=(pi / 2, 0, 0), parent=root)
    kit.add_cyl("DoorGlass", (0.0, 0.605, 0.58), 0.35, 0.015, mats["door_glass"], rot=(pi / 2, 0, 0), segs=32, parent=root)
    objs["door_glass"] = bpy.data.objects["DoorGlass"]
    kit.add_torus("RubberGasket", (0.0, 0.55, 0.58), 0.35, 0.042, mats["rubber_black"], rot=(pi / 2, 0, 0), parent=root)

    # --- 2. SCHWINGUNGS-EINHEIT (Trommel + Betonblock + Federn + Dämpfer) ---
    drum_unit = bpy.data.objects.new("DrumUnit", None)
    drum_unit.location = (0.0, 0.0, 0.58)
    bpy.context.collection.objects.link(drum_unit)
    drum_unit.parent = root
    objs["drum_unit"] = drum_unit

    # Äußerer Laugenbehälter (halbtransparent, damit man Heizstab & gelochte Trommel sieht)
    kit.add_cyl("OuterTub", (0.0, -0.02, 0.0), 0.44, 0.78, mats["tub_glass"], rot=(pi / 2, 0, 0), segs=36, parent=drum_unit)

    # Drehbare innere Edelstahltrommel
    drum_spin = bpy.data.objects.new("DrumSpin", None)
    bpy.context.collection.objects.link(drum_spin)
    drum_spin.parent = drum_unit
    objs["drum_spin"] = drum_spin

    # Trommel-Mantel (leicht transparent-metallisch + Perforations-Ringe für Loch-Optik!)
    kit.add_cyl("InnerDrum", (0.0, 0.0, 0.0), 0.37, 0.70, mats["drum_steel"], rot=(pi / 2, 0, 0), segs=32, parent=drum_spin)
    for row in range(6):
        ry = -0.25 + row * 0.10
        for a_idx in range(12):
            ang = a_idx * (2.0 * pi / 12.0) + (row % 2) * 0.26
            hx = 0.372 * cos(ang)
            hz = 0.372 * sin(ang)
            kit.add_cyl(f"Hole_{row}_{a_idx}", (hx, ry, hz), 0.014, 0.012, mats["dark_hole"], rot=(0, pi / 2 - ang, 0), segs=8, parent=drum_spin)

    # 3 schräge Mitnehmerrippen innen an der Trommelwand!
    for idx in range(3):
        ang = idx * (2.0 * pi / 3.0)
        rx = 0.32 * cos(ang)
        rz = 0.32 * sin(ang)
        kit.add_box(f"Paddle_{idx}", (rx, 0.0, rz), (0.075, 0.64, 0.045), mats["paddle_white"], bevel=0.01, rot=(0, -ang, 0), parent=drum_spin)

    # Bunte Wäschestücke in der Trommel (T-Shirt- & Socken-Bündel, fallen bei jedem Umlauf!)
    laundry = bpy.data.objects.new("LaundryGroup", None)
    bpy.context.collection.objects.link(laundry)
    laundry.parent = drum_unit
    kit.add_box("ClothOrange", (-0.06, 0.06, -0.18), (0.20, 0.24, 0.09), mats["cloth_orange"], bevel=0.035, rot=(0.2, 0.4, 0.3), parent=laundry)
    kit.add_box("ClothBlue", (0.07, -0.04, -0.20), (0.18, 0.22, 0.08), mats["cloth_blue"], bevel=0.035, rot=(-0.3, 0.2, -0.4), parent=laundry)
    kit.add_box("ClothWhite", (0.0, 0.12, -0.15), (0.16, 0.20, 0.07), mats["cloth_white"], bevel=0.03, rot=(0.4, -0.2, 0.5), parent=laundry)
    objs["laundry"] = laundry

    # Massiver Betonblock oben auf dem Laugenbehälter + 4 schwarze Bolzen!
    kit.add_box("ConcreteBlock", (0.0, -0.02, 0.52), (0.68, 0.64, 0.15), mats["concrete"], bevel=0.015, parent=drum_unit)
    for bx, by in ((-0.24, -0.22), (0.24, -0.22), (-0.24, 0.18), (0.24, 0.18)):
        kit.add_cyl(f"Bolt_{bx}_{by}", (bx, by, 0.60), 0.022, 0.05, mats["rubber_black"], segs=12, parent=drum_unit)

    # 4 echte Spiralfedern (zwischen Gehäuse-Ecken oben z=1.26 und Trommel-Aufhängung)
    springs = []
    for sx, sy in ((-0.46, -0.32), (0.46, -0.32), (-0.46, 0.28), (0.46, 0.28)):
        kit.add_cyl(f"SpringAnchor_{sx}_{sy}", (sx, sy, 1.26), 0.035, 0.02, mats["rubber_black"], segs=12, parent=root)
        sp = kit.add_helix_spring(f"WashSpring_{sx}_{sy}", (sx, sy, 0.96), (sx, sy, 1.26), 0.036, 0.008, 7.0, mats["chrome"], parent=root)
        springs.append((sx, sy, sp))
    objs["springs"] = springs

    # 2 Stoßdämpfer unten (zwischen Boden z=0.04 und Laugenbehälter)
    for dx in (-0.36, 0.36):
        kit.add_cyl(f"DamperOuter_{dx}", (dx, 0.0, 0.14), 0.024, 0.18, mats["rubber_black"], segs=12, parent=root)
        kit.add_cyl(f"DamperRod_{dx}", (dx, 0.0, 0.26), 0.014, 0.18, mats["chrome"], segs=12, parent=drum_unit)

    # --- 3. WASSER, HEIZSTAB & LAUGENPUMPE UNTEN ---
    # Warmes Wasser unten in der Trommel
    water = kit.add_cyl("WaterPool", (0.0, 0.0, -0.26), 0.33, 0.64, mats["water_blue"], rot=(pi / 2, 0, 0), segs=24, parent=drum_unit)
    water.scale = (1.0, 0.35, 1.0)
    objs["water"] = water

    # Glühender Heizstab ganz unten im Bottich
    heater = kit.add_cyl("HeaterCoil", (0.0, 0.0, -0.39), 0.022, 0.56, mats["heater_glow"], rot=(pi / 2, 0, 0), segs=14, parent=drum_unit)
    objs["heater"] = heater

    # Laugenpumpe & Abfluss-Leitung mit Flow-Shader unten rechts
    kit.add_cyl("DrainPump", (0.42, 0.34, 0.11), 0.08, 0.14, mats["rubber_black"], rot=(pi / 2, 0, 0), segs=18, parent=root)
    kit.add_box("DrainPipe", (0.20, 0.28, 0.11), (0.42, 0.04, 0.04), mats["water_flow"], bevel=0.01, parent=root)

    # --- 4. SPRITZ-TROPFEN & PARTIKEL (fliegen beim Schleudern radial nach außen!) ---
    drops = []
    for i in range(18):
        ang = i * (2.0 * pi / 18.0)
        dr = kit.add_sphere(f"Drop_{i}", (0.0, 0.0, 0.58), 0.018, mats["drop_glow"], parent=root)
        drops.append((ang, (i % 3 - 1) * 0.18, dr))
    objs["drops"] = drops

    return objs


def main():
    out_dir = parse_cli()
    cues = kit.load_cues(CAPTIONS_PATH, {
        "cut": "schauen",
        "paddles": "mitnehmerrippen",
        "drop": "klatscht",
        "heater": "heizstab",
        "pump": "pumpe",
        "spin": "tausend",
        "centri": "fliehkraft",
        "springs": "spiralfedern",
        "concrete": "betonblock",
    }, fps=FPS)

    scene = kit.setup_scene(
        theme="dark",
        width=1080,
        height=1920,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=12,
        exposure=-0.05,
        bloom=True,
    )
    # Tiefschwarzer Studio-Hintergrund (#04070E)
    world_bg = scene.world.node_tree.nodes.get("Background")
    if world_bg:
        world_bg.inputs["Color"].default_value = (0.012, 0.018, 0.032, 1.0)

    setup_sth_lights()
    cam, target = kit.setup_camera(scene, lens=40.0, dof=True, fstop=4.2)

    mats = {
        "shell_xray": kit.make_mat("ShellXray", (0.72, 0.80, 0.92), 0.05, 0.18, alpha=0.14),
        "shell_front": kit.make_mat("ShellFront", (0.86, 0.89, 0.93), 0.05, 0.22, alpha=1.0),
        "dark_base": kit.make_mat("DarkBase", (0.05, 0.06, 0.08), 0.2, 0.45),
        "panel_white": kit.make_mat("PanelWhite", (0.90, 0.92, 0.95), 0.0, 0.25),
        "screen_glow": kit.make_mat("ScreenGlow", (0.12, 0.78, 1.0), 0.0, 0.2, emission=2.6),
        "chrome": kit.make_mat("Chrome", (0.86, 0.89, 0.94), 0.96, 0.15),
        "rubber_black": kit.make_mat("RubberBlack", (0.035, 0.04, 0.05), 0.0, 0.55),
        "tub_glass": kit.make_mat("TubGlass", (0.65, 0.78, 0.94), 0.0, 0.12, alpha=0.14),
        "door_glass": kit.make_mat("DoorGlassMat", (0.04, 0.06, 0.10), 0.15, 0.08, alpha=0.88),
        "drum_steel": kit.make_mat("DrumSteel", (0.78, 0.82, 0.88), 0.92, 0.22, alpha=0.58),
        "dark_hole": kit.make_mat("DarkHole", (0.02, 0.03, 0.05), 0.0, 0.8),
        "paddle_white": kit.make_mat("PaddleWhite", (0.92, 0.94, 0.96), 0.0, 0.28),
        "cloth_orange": kit.make_mat("ClothOrange", (0.95, 0.46, 0.12), 0.0, 0.82),
        "cloth_blue": kit.make_mat("ClothBlue", (0.20, 0.52, 0.88), 0.0, 0.82),
        "cloth_white": kit.make_mat("ClothWhite", (0.92, 0.92, 0.90), 0.0, 0.80),
        "concrete": make_concrete_mat("ConcreteMat"),
        "water_blue": kit.make_mat("WaterBlue", (0.18, 0.65, 0.95), 0.0, 0.12, alpha=0.38),
        "heater_glow": kit.make_mat("HeaterGlow", (0.45, 0.35, 0.30), 0.6, 0.3, emission=0.0),
        "water_flow": kit.make_flow_mat("WaterFlow", (0.08, 0.55, 0.95), (0.65, 0.92, 1.0), scale=6.0, emission=0.0),
        "drop_glow": kit.make_mat("DropGlow", (0.90, 0.96, 1.0), 0.0, 0.15, emission=3.4),
    }

    objs = build_washer(mats)

    f_cut = cues["cut"]["frame"]          # ~188
    f_pad = cues["paddles"]["frame"]      # ~287
    f_heat = cues["heater"]["frame"]      # ~659
    f_pump = cues["pump"]["frame"]        # ~739
    f_spin = cues["spin"]["frame"]        # ~868
    f_spr = cues["springs"]["frame"]      # ~1127
    f_conc = cues["concrete"]["frame"]    # ~1197

    # Durchgehende weiche Kamerafahrten wie bei so.thats.how (leicht schräg-isometrisch!)
    shots = [
        (0, 1, (-1.05, 3.85, 1.15), (0.0, 0.0, 0.66)),                 # S1: Komplette Waschmaschine auf schwarzem Studio-Grund
        (f_cut, 55, (-0.85, 2.75, 0.92), (0.0, 0.0, 0.60)),             # S2: Front wird X-Ray -> Blick auf Trommel & Mitnehmerrippen
        (f_heat - 20, 60, (-0.55, 2.15, 0.42), (0.08, 0.0, 0.25)),      # S3: Tief auf Heizstab & Laugenpumpe
        (f_spin - 15, 65, (-0.90, 2.65, 0.78), (0.0, 0.0, 0.58)),       # S4: Schleudergang 1000 U/min + Fliehkraft-Tropfen
        (f_spr - 20, 65, (-1.05, 2.95, 1.25), (0.0, 0.0, 0.92)),        # S5: Schwenk hoch auf 4 Spiralfedern & Betonblock!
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
        # Leichte Kamera-Vibration während Hochgeschwindigkeits-Schleudern? Nein, Betonblock dämpft!
        kit.cam_shots(cam, target, f, shots, drift=0.012, shake=0.0)

        # 1. Frontblende + Bedienfeld verschwinden ab f_cut für freien X-Ray-Blick auf Betonblock & Federn
        cut_t = kit.ease_in_out_cubic(f_cut, f_cut + 30, f)
        set_alpha(mats["shell_front"], 1.0 - 0.90 * cut_t)
        hide_fg = cut_t > 0.75
        objs["front_group"].hide_render = hide_fg
        objs["door_glass"].hide_render = hide_fg
        set_alpha(mats["door_glass"], 0.88 * (1.0 - cut_t))
        for ch in objs["front_group"].children:
            ch.hide_render = hide_fg

        # 2. Trommel-Drehung:
        #    - Langsames Waschen (f=0..f_spin): ~0.045 rad/frame (langsam genug zum Verfolgen!)
        #    - Schleudergang (ab f_spin): beschleunigt massiv!
        spin_ramp = kit.smoothstep(f_spin, f_spin + 70, f)
        angle = 0.042 * f + 0.55 * max(0, f - f_spin) * spin_ramp
        objs["drum_spin"].rotation_euler = (0.0, angle, 0.0)

        # 3. Wäsche-Bewegung:
        #    - Beim Waschen (spin_ramp < 0.3): wird von Rippen hochgehoben & fällt alle ~55 Frames wieder runter!
        #    - Beim Schleudern: presst sich rotierend an den Rand
        if spin_ramp < 0.3:
            cyc = (f % 55) / 55.0
            lift = sin(pi * cyc) * 0.24
            objs["laundry"].location = (-0.08 * sin(2 * pi * cyc), 0.0, lift)
            objs["laundry"].rotation_euler = (0.0, cyc * 1.4, 0.0)
        else:
            objs["laundry"].location = (0.14 * cos(angle), 0.0, 0.14 * sin(angle))
            objs["laundry"].rotation_euler = (0.0, angle, 0.0)

        # 4. Unwucht-Schwingung der gesamten DrumUnit + echte Spiralfedern + Betonblock:
        #    Schwingt leicht beim Schleudern, wird aber vom Betonblock im Zaum gehalten
        wobble_amp = 0.028 * spin_ramp
        dz = wobble_amp * sin(f * 0.85)
        dx = wobble_amp * 0.6 * cos(f * 0.85)
        objs["drum_unit"].location = (dx, 0.0, 0.58 + dz)
        for sx, sy, sp in objs["springs"]:
            kit.update_helix_spring(sp, (sx + dx, sy, 0.96 + dz), (sx, sy, 1.26), 0.036, 7.0)

        # 5. Heizstab glüht ab f_heat + Wasserfluss in Pumpe ab f_pump
        heat_on = kit.smoothstep(f_heat - 15, f_heat + 25, f) * (1.0 - kit.smoothstep(f_spin, f_spin + 30, f))
        set_mat_em(mats["heater_glow"], (1.0, 0.32, 0.06), 4.2 * heat_on)

        pump_on = kit.smoothstep(f_pump - 10, f_pump + 20, f)
        kit.update_flow(mats["water_flow"], f, speed=0.07, axis=0)
        wf_bsdf = mats["water_flow"].node_tree.nodes.get("Principled BSDF")
        if wf_bsdf:
            wf_bsdf.inputs["Emission Strength"].default_value = 3.2 * pump_on

        # 6. Fliehkraft-Tropfen beim Schleudern (spritzen radial nach außen!)
        for idx, (ang, py, dr) in enumerate(objs["drops"]):
            if spin_ramp > 0.08:
                phase = ((f * 0.08 + idx * 0.17) % 1.0)
                rad = 0.37 + phase * 0.22
                dr.location = (dx + rad * cos(ang + angle * 0.2), py, 0.58 + dz + rad * sin(ang + angle * 0.2))
                s_d = spin_ramp * (1.0 - phase) * 1.1
                dr.scale = (s_d, s_d, s_d)
                dr.hide_render = False
            else:
                dr.hide_render = True

    kit.render_frames(scene, out_dir, apply_frame, test_frames=(15, 250, 680, 960, 1220))


if __name__ == "__main__":
    main()
