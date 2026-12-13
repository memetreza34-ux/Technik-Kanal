"""Wisonaut Clip 03 (Paket-02): Optischer Rauchmelder (Streulicht-Prinzip).
Realistische 3D-Alltags-Technik in Blender 5.2 (EEVEE + 2K Studio-HDRI + OpenImageDenoise + Cycles-Metal-Cover).
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit
import parts


PCB_TEX = Path("/Volumes/T7/Technik-Ausgaben/rauchmelder-short/textures/pcb_albedo.png")


def make_pcb_textured_mat():
    """Erstellt ein realistisches PCB-Material mit 2K-Leiterbahnen & Silkscreen."""
    mat = bpy.data.materials.new("PCB_Textured")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.14
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.18

    if PCB_TEX.exists():
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        # Map Object coordinates [-0.25, +0.25] -> UV [0.02, 0.98] (exakt wie make_pcb_texture.py: SCALE = 0.48*SIZE / 0.25)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Location"].default_value = (0.5, 0.5, 0.0)
        mapping.inputs["Scale"].default_value = (0.48 / 0.25, 0.48 / 0.25, 1.0)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(PCB_TEX), check_existing=True)
        tex.extension = "EXTEND"
        nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.015, 0.14, 0.065, 1.0)

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_wispy_smoke_mat(name: str, base_col=(0.82, 0.86, 0.92), emit_col=(0.85, 0.90, 0.96), emit_str=0.18, max_alpha=0.45):
    """Weiches Rauchmaterial mit Fresnel-Ausblendung an den Rändern (keine harten Kugeln!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_str

    # Layer Weight -> Facing -> invertieren (Mitte dicht, Ränder 0 Alpha!)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.4
    nt.links.new(inv.outputs["Value"], pw.inputs[0])

    # 3D Noise für wolkenartige Struktur
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Noise auf 0.45..1.0 abbilden
    nmap = nt.nodes.new("ShaderNodeMapRange")
    nmap.inputs["From Min"].default_value = 0.25
    nmap.inputs["From Max"].default_value = 0.78
    nmap.inputs["To Min"].default_value = 0.35
    nmap.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], nmap.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(pw.outputs["Value"], mul1.inputs[0])
    nt.links.new(nmap.outputs["Result"], mul1.inputs[1])

    # Master-Alpha-Regler (animierbar über node 'AlphaGain')
    gain = nt.nodes.new("ShaderNodeMath")
    gain.name = "AlphaGain"
    gain.operation = "MULTIPLY"
    gain.inputs[1].default_value = max_alpha
    nt.links.new(mul1.outputs["Value"], gain.inputs[0])

    nt.links.new(gain.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def set_tree_hidden(obj, hidden: bool):
    """Versteckt ein Objekt samt allen Kindern sauber im Render (keine Geisterschatten!)."""
    obj.hide_render = hidden
    for ch in obj.children:
        set_tree_hidden(ch, hidden)


def crisp_cyl(obj, angle_deg: float = 35.0):
    """Fügt EdgeSplit auf Zylindern/Scheiben hinzu, damit flache Oberseiten 100 % sauber schattieren."""
    mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
    mod.split_angle = math.radians(angle_deg)
    return obj


def set_smoke_gain(mat, alpha_gain: float, emit_str: float = None, emit_col=None):
    nt = mat.node_tree
    if "AlphaGain" in nt.nodes:
        nt.nodes["AlphaGain"].inputs[1].default_value = max(0.0, alpha_gain)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        if emit_str is not None:
            bsdf.inputs["Emission Strength"].default_value = max(0.0, emit_str)
        if emit_col is not None:
            bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)


def add_organic_wisp(name: str, loc, r: float, mat, seed: int, parent=None):
    """Organisch verformte Rauchwolken-Geometrie (kein perfekter Ball)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    mesh = obj.data
    for v in mesh.vertices:
        p = v.co
        ang1 = p.x * 28.0 + seed * 1.7
        ang2 = p.y * 31.0 + seed * 2.3
        ang3 = p.z * 25.0 + seed * 3.1
        disp = 1.0 + 0.24 * math.sin(ang1) * math.cos(ang2) + 0.16 * math.sin(ang3 + ang1 * 0.5)
        v.co = Vector((p.x * disp * 1.18, p.y * disp * 0.92, p.z * disp * 0.85))
    mesh.update()
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_curved_trace(name: str, pts, radius: float, mat, parent=None):
    """Erzeugt eine plastische 3D-Leiterbahn-Röhre auf der Platine."""
    return kit.add_curve_tube(name, pts, radius, mat, res=10, parent=parent)


def build_smoke_detector():
    """Vollständiger, hochdetaillierter optischer Rauchmelder mit Gehäuse, 9V-Batterie,
    2K-Platine, Zickzack-Labyrinth, Infrarot-LED, Fotodiode, Streulicht & Piezo-Summer."""
    root = bpy.data.objects.new("SmokeDetectorRoot", None)
    bpy.context.collection.objects.link(root)

    # Materialien (realistische Produktfotografie)
    shell_white = kit.make_mat("Shell_White", (0.86, 0.87, 0.89), metallic=0.0, roughness=0.30)
    shell_inner = kit.make_mat("Shell_Inner", (0.76, 0.77, 0.80), metallic=0.0, roughness=0.45)
    vent_dark = kit.make_mat("Vent_Dark", (0.04, 0.045, 0.055), metallic=0.1, roughness=0.72)
    base_grey = kit.make_mat("Base_Grey", (0.68, 0.70, 0.73), metallic=0.0, roughness=0.38)
    pcb_mat = make_pcb_textured_mat()
    solder_gold = kit.make_mat("PCB_Gold", (0.94, 0.73, 0.20), metallic=0.96, roughness=0.18)
    copper_mat = kit.make_mat("Battery_Copper", (0.88, 0.50, 0.22), metallic=0.94, roughness=0.22)
    bat_black = kit.make_mat("Battery_Black", (0.035, 0.038, 0.044), metallic=0.25, roughness=0.28)
    chamber_black = kit.make_mat("Chamber_MatteBlack", (0.018, 0.020, 0.024), metallic=0.12, roughness=0.62)
    alu_mat = kit.make_mat("BrushedAlu", (0.78, 0.82, 0.88), metallic=0.96, roughness=0.20)
    chrome_mat = kit.make_mat("PolishedChrome", (0.92, 0.94, 0.98), metallic=0.98, roughness=0.10)
    lens_glass = kit.make_mat("LensGlass", (0.76, 0.92, 1.0), metallic=0.0, roughness=0.04, alpha=0.36)
    sensor_glass = kit.make_mat("SensorGlass", (0.12, 0.20, 0.30), metallic=0.1, roughness=0.06, emission=0.0, alpha=0.55)
    ic_mat = kit.make_mat("IC_Mat", (0.025, 0.028, 0.034), metallic=0.12, roughness=0.30)
    cap_blue = kit.make_mat("CapBlue", (0.04, 0.22, 0.62), metallic=0.25, roughness=0.22)
    ceramic_white = kit.make_mat("Piezo_Ceramic", (0.90, 0.89, 0.85), metallic=0.0, roughness=0.34)
    cut_accent = kit.make_mat("Cut_Accent", (1.0, 0.56, 0.16), metallic=0.2, roughness=0.28)

    # Animierbare Licht-, Strahl- und Signal-Materialien
    daylight_mat = kit.make_mat("Daylight_Ray", (1.0, 0.94, 0.76), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    daylight_bounce_mat = kit.make_mat("Daylight_Bounce", (1.0, 0.86, 0.56), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    beam_mat = kit.make_mat("IR_Beam", (0.14, 0.88, 1.0), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    beam_pulse_mat = kit.make_mat("IR_Pulse", (0.55, 0.98, 1.0), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    angle_mat = kit.make_mat("Angle_90_Mat", (1.0, 0.60, 0.18), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    scatter_mat = kit.make_mat("Scatter_Beam", (1.0, 0.60, 0.16), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    signal_mat = kit.make_mat("Signal_Pulse", (1.0, 0.62, 0.18), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    wave_mat = kit.make_mat("Sound_Wave", (1.0, 0.58, 0.18), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    led_status = kit.make_mat("Status_LED", (0.10, 0.92, 0.45), metallic=0.0, roughness=0.12, emission=2.8)

    smoke_hook_mat = make_wispy_smoke_mat("Smoke_Hook", (0.82, 0.86, 0.92), (0.78, 0.82, 0.88), emit_str=0.15, max_alpha=0.0)
    smoke_drift_mat = make_wispy_smoke_mat("Smoke_Drift", (0.80, 0.84, 0.90), (0.75, 0.80, 0.86), emit_str=0.12, max_alpha=0.0)
    smoke_lit_mat = make_wispy_smoke_mat("Smoke_Lit", (1.0, 0.78, 0.46), (1.0, 0.62, 0.18), emit_str=0.0, max_alpha=0.0)
    mote_mat = kit.make_mat("Smoke_Mote", (1.0, 0.78, 0.42), metallic=0.0, roughness=0.2, emission=0.0, alpha=0.0)

    # =========================================================================
    # 1. MONTAGESOCKEL & 2K-LEITERPLATTE (PCB)
    # =========================================================================
    crisp_cyl(kit.add_cyl("Mount_Base", (0.0, 0.0, -0.044), 0.278, 0.018, base_grey, segs=72, parent=root))
    crisp_cyl(kit.add_cyl("Mount_Step", (0.0, 0.0, -0.032), 0.262, 0.008, shell_inner, segs=72, parent=root))
    crisp_cyl(kit.add_cyl("PCB_Disc", (0.0, 0.0, -0.025), 0.250, 0.014, pcb_mat, segs=72, parent=root))
    kit.add_torus("PCB_GoldRing", (0.0, 0.0, -0.0175), 0.242, 0.0032, solder_gold, parent=root)

    for ang in (0.55, 2.35, 3.85, 5.55):
        bx, by = 0.222 * math.cos(ang), 0.222 * math.sin(ang)
        parts.add_hex_bolt(f"PCB_Bolt_{ang:.1f}", (bx, by, -0.014), 0.010, chrome_mat, rot=(0, 0, 0), parent=root)

    # =========================================================================
    # 2. REALISTISCHE 9V-BLOCKBATTERIE (links-hinten auf der Platine!)
    # =========================================================================
    bat_grp = bpy.data.objects.new("Battery_9V", None)
    bat_grp.location = (-0.176, 0.080, 0.008)
    bat_grp.rotation_euler = (0, 0, 0.52)
    bpy.context.collection.objects.link(bat_grp)
    bat_grp.parent = root
    kit.add_box("Bat_Body", (0.0, -0.008, 0.0), (0.050, 0.068, 0.038), bat_black, bevel=0.004, parent=bat_grp)
    kit.add_box("Bat_CopperTop", (0.0, 0.032, 0.0), (0.050, 0.018, 0.038), copper_mat, bevel=0.003, parent=bat_grp)
    # 9V-Druckknopf-Pole
    kit.add_cyl("Bat_Term_Pos", (-0.011, 0.044, 0.0), 0.006, 0.008, chrome_mat, rot=(math.pi / 2, 0, 0), segs=18, parent=bat_grp)
    kit.add_cyl("Bat_Term_Neg", (0.011, 0.044, 0.0), 0.008, 0.008, chrome_mat, rot=(math.pi / 2, 0, 0), segs=6, parent=bat_grp)
    # Batterie-Clip
    kit.add_box("Bat_Clip", (0.0, 0.049, 0.0), (0.044, 0.007, 0.022), chamber_black, bevel=0.001, parent=bat_grp)

    # =========================================================================
    # 3. MIKROCHIP (IC1), KONDENSATOREN, PIEZO-SUMMER & ALARM-LED
    # =========================================================================
    ic_obj = kit.add_box("PCB_Chip", (0.145, -0.102, -0.009), (0.048, 0.048, 0.013), ic_mat, bevel=0.002, rot=(0, 0, 0.25), parent=root)
    ic_glow_mat = kit.make_mat("IC_Status_Glow", (1.0, 0.62, 0.18), metallic=0.1, roughness=0.2, emission=0.0, alpha=0.0)
    kit.add_box("IC_TopRing", (0.145, -0.102, -0.002), (0.034, 0.034, 0.002), ic_glow_mat, bevel=0.001, rot=(0, 0, 0.25), parent=root)
    for k in range(-3, 4):
        off = k * 0.0065
        kit.add_box(f"IC_PinL_{k}", (0.118, -0.102 + off, -0.014), (0.012, 0.0026, 0.003), solder_gold, parent=root)
        kit.add_box(f"IC_PinR_{k}", (0.172, -0.102 + off, -0.014), (0.012, 0.0026, 0.003), solder_gold, parent=root)

    # Kondensatoren vorne-links
    kit.add_cyl("PCB_Cap1", (-0.158, -0.112, 0.006), 0.018, 0.044, cap_blue, segs=24, parent=root)
    kit.add_cyl("PCB_Cap1Top", (-0.158, -0.112, 0.029), 0.016, 0.003, alu_mat, segs=24, parent=root)
    kit.add_cyl("PCB_Cap2", (-0.115, -0.152, 0.002), 0.014, 0.036, cap_blue, segs=24, parent=root)
    kit.add_cyl("PCB_Cap2Top", (-0.115, -0.152, 0.021), 0.012, 0.003, alu_mat, segs=24, parent=root)

    # SMD-Widerstandsreihe
    for ri in range(4):
        kit.add_box(f"SMD_{ri}", (0.062 + ri * 0.013, -0.162, -0.015), (0.007, 0.004, 0.004), ic_mat, parent=root)

    # Piezo-Alarmsummer hinten-rechts
    piezo_grp = bpy.data.objects.new("Piezo_Group", None)
    piezo_grp.location = (0.155, 0.112, -0.009)
    bpy.context.collection.objects.link(piezo_grp)
    piezo_grp.parent = root
    crisp_cyl(kit.add_cyl("Piezo_RingWall", (0.0, 0.0, 0.008), 0.050, 0.022, chamber_black, segs=36, parent=piezo_grp))
    piezo_disc = crisp_cyl(kit.add_cyl("Piezo_Brass", (0.0, 0.0, 0.016), 0.044, 0.006, solder_gold, segs=36, parent=piezo_grp))
    crisp_cyl(kit.add_cyl("Piezo_CeramicCore", (0.0, 0.0, 0.020), 0.028, 0.004, ceramic_white, segs=32, parent=piezo_grp))

    # 3D Schallwellen-Ringe über dem Piezo-Summer (eigene Materialien für sanften Höhen-Fade!)
    sound_waves = []
    for wi in range(4):
        wmat = kit.make_mat(f"Sound_Wave_{wi}", (1.0, 0.58, 0.18), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"SoundWave_{wi}", (0.155, 0.112, 0.035), 0.036, 0.0019, wmat, parent=root)
        tor.hide_render = True
        sound_waves.append((tor, wmat))

    # Status-/Alarm-LED vorne
    alarm_ring = kit.add_torus("Alarm_Ring", (0.0, -0.198, -0.011), 0.018, 0.005, chrome_mat, parent=root)
    alarm_dome = kit.add_sphere("Alarm_Dome", (0.0, -0.198, -0.006), 0.015, led_status, segs=22, rings=14, parent=root)

    # Animierte 3D-Signalbahnen auf der Platine (Fotodiode -> IC1 -> Piezo & Alarm-LED)
    trace_pts_1 = [(0.005, -0.082, -0.014), (0.005, -0.140, -0.014), (0.080, -0.140, -0.014), (0.125, -0.105, -0.014)]
    trace_pts_2a = [(0.155, -0.075, -0.014), (0.188, -0.042, -0.014), (0.188, 0.058, -0.014), (0.155, 0.095, -0.014)]
    trace_pts_2b = [(0.125, -0.122, -0.014), (0.082, -0.172, -0.014), (0.012, -0.198, -0.014)]
    add_curved_trace("Trace_S1", trace_pts_1, 0.0024, solder_gold, parent=root)
    add_curved_trace("Trace_S2a", trace_pts_2a, 0.0024, solder_gold, parent=root)
    add_curved_trace("Trace_S2b", trace_pts_2b, 0.0024, solder_gold, parent=root)

    sig_pulses_1 = [kit.add_sphere(f"Sig1_{k}", (0, 0, -0.014), 0.0075, signal_mat, segs=14, rings=10, parent=root) for k in range(4)]
    sig_pulses_2a = [kit.add_sphere(f"Sig2a_{k}", (0, 0, -0.014), 0.0070, signal_mat, segs=14, rings=10, parent=root) for k in range(3)]
    sig_pulses_2b = [kit.add_sphere(f"Sig2b_{k}", (0, 0, -0.014), 0.0070, signal_mat, segs=14, rings=10, parent=root) for k in range(3)]

    # =========================================================================
    # 4. OPTISCHE MESSKAMMER + ZICKZACK-LABYRINTH (Mitte!)
    # =========================================================================
    crisp_cyl(kit.add_cyl("Chamber_Base", (0.0, 0.015, -0.012), 0.134, 0.012, chamber_black, segs=64, parent=root))

    # 18 Zickzack-Labyrinth-Lamellen (360° komplett – die vorderen 5 fahren beim Kamera-Einblick nach unten weg!)
    labyrinth_fins_front = []
    n_fins = 18
    for i in range(n_fins):
        ang = (i / n_fins) * 2.0 * math.pi
        lx = 0.122 * math.cos(ang)
        ly = 0.015 + 0.122 * math.sin(ang)
        # Chevron-Winkel: abwechselnd schräg wie echtes Lichtlabyrinth
        fin_grp = bpy.data.objects.new(f"LabFinGrp_{i}", None)
        fin_grp.location = (lx, ly, 0.028)
        bpy.context.collection.objects.link(fin_grp)
        fin_grp.parent = root
        kit.add_box(f"LabFinA_{i}", (0.0, 0.0, 0.0), (0.009, 0.032, 0.064), chamber_black, bevel=0.0015, rot=(0, 0, ang + 0.62), parent=fin_grp)
        # Zweiter Winkel-Schenkel (echte L- / V-Form!)
        bx_off = -0.012 * math.cos(ang + 0.35)
        by_off = -0.012 * math.sin(ang + 0.35)
        kit.add_box(f"LabFinB_{i}", (bx_off, by_off, 0.0), (0.008, 0.022, 0.064), chamber_black, bevel=0.0015, rot=(0, 0, ang - 0.55), parent=fin_grp)
        # Vordere Lamellen (Süd-Sektor, -2.55 .. -0.65 rad) werden ab t_chamber weggeklappt für glasklaren Einblick!
        norm_ang = ((ang + math.pi) % (2 * math.pi)) - math.pi
        if -2.45 <= norm_ang <= -0.65:
            labyrinth_fins_front.append((fin_grp, Vector((lx, ly, 0.028))))

    # Schwarzer Deckel der optischen Kammer (hebt ab t_labyrinth ab, sodass Zickzack-Labyrinth voll lesbar ist!)
    chamber_cap = bpy.data.objects.new("Chamber_Cap", None)
    chamber_cap.location = (0.0, 0.015, 0.064)
    bpy.context.collection.objects.link(chamber_cap)
    chamber_cap.parent = root
    crisp_cyl(kit.add_cyl("Chamber_CapDisc", (0.0, 0.0, 0.0), 0.136, 0.010, chamber_black, segs=64, parent=chamber_cap))
    kit.add_torus("Chamber_CapRim", (0.0, 0.0, 0.004), 0.131, 0.004, chamber_black, parent=chamber_cap)

    # Licht-Trennblende zwischen IR-LED und Fotodiode (mit feiner Graphit-Oberkante für Kontrast!)
    baffle = kit.add_box("Optical_Baffle", (-0.044, -0.024, 0.022), (0.012, 0.066, 0.056), chamber_black, bevel=0.002, rot=(0, 0, -0.58), parent=root)
    baffle_rim_mat = kit.make_mat("Baffle_Rim", (0.20, 0.22, 0.26), metallic=0.45, roughness=0.35)
    kit.add_box("Optical_Baffle_Rim", (-0.044, -0.024, 0.051), (0.013, 0.066, 0.003), baffle_rim_mat, bevel=0.001, rot=(0, 0, -0.58), parent=root)

    # Gezackte Lichtfalle rechts gegenüber der IR-LED
    for ti in range(4):
        kit.add_box(f"LightTrap_{ti}", (0.104, 0.006 + ti * 0.014, 0.028), (0.012, 0.008, 0.042), chamber_black, bevel=0.001, rot=(0, 0, 0.78), parent=root)

    # Infrarot-LED links (zeigt geradeaus nach +X)
    led_mod = bpy.data.objects.new("IR_LED_Module", None)
    led_mod.location = (-0.098, 0.028, 0.028)
    bpy.context.collection.objects.link(led_mod)
    led_mod.parent = root
    kit.add_cyl("LED_Housing", (0.0, 0.0, 0.0), 0.021, 0.040, alu_mat, rot=(0, math.pi / 2, 0), segs=28, parent=led_mod)
    kit.add_cyl("LED_Ring", (0.020, 0.0, 0.0), 0.018, 0.007, chrome_mat, rot=(0, math.pi / 2, 0), segs=28, parent=led_mod)
    kit.add_sphere("LED_Lens", (0.023, 0.0, 0.0), 0.014, lens_glass, segs=22, rings=14, parent=led_mod)
    kit.add_sphere("LED_Core", (0.018, 0.0, 0.0), 0.0075, beam_mat, segs=16, rings=10, parent=led_mod)

    # Haupt-Infrarot-Lichtstrahl (schießt geradeaus an der Fotodiode vorbei in die Lichtfalle!)
    main_beam = kit.add_cyl("IR_MainBeam", (0.016, 0.028, 0.028), 0.0068, 0.178, beam_mat, rot=(0, math.pi / 2, 0), segs=24, parent=root)
    ir_pulses = [kit.add_cyl(f"IR_Pulse_{k}", (-0.06, 0.028, 0.028), 0.0095, 0.024, beam_pulse_mat, rot=(0, math.pi / 2, 0), segs=18, parent=root) for k in range(3)]

    # Fotodiode / Lichtsensor vorne (exakter 90°-Winkel zum Hauptstrahl!)
    sensor_mod = bpy.data.objects.new("Photodiode_Module", None)
    sensor_mod.location = (0.005, -0.082, 0.028)
    bpy.context.collection.objects.link(sensor_mod)
    sensor_mod.parent = root
    kit.add_cyl("Sensor_Housing", (0.0, 0.0, 0.0), 0.021, 0.036, chrome_mat, rot=(math.pi / 2, 0, 0), segs=28, parent=sensor_mod)
    kit.add_cyl("Sensor_Rim", (0.0, 0.018, 0.0), 0.019, 0.007, solder_gold, rot=(math.pi / 2, 0, 0), segs=28, parent=sensor_mod)
    sensor_lens = kit.add_sphere("Sensor_Lens", (0.0, 0.021, 0.0), 0.0145, sensor_glass, segs=22, rings=14, parent=sensor_mod)

    # Klare 3D-90°-Winkelmarkierung (exakte gerade 90°-Schenkel + Bogen + Punkt)
    angle_pts = []
    for k in range(13):
        a = -math.pi / 2 + (k / 12.0) * (math.pi / 2)
        angle_pts.append((0.005 + 0.044 * math.cos(a), 0.028 + 0.044 * math.sin(a), -0.002))
    angle_arc = kit.add_curve_tube("Angle_90_Arc", angle_pts, 0.0026, angle_mat, res=10, parent=root)
    angle_leg_x = kit.add_box("Angle_90_LegX", (0.045, 0.028, -0.002), (0.080, 0.0036, 0.0022), angle_mat, parent=root)
    angle_leg_y = kit.add_box("Angle_90_LegY", (0.005, -0.015, -0.002), (0.0036, 0.086, 0.0022), angle_mat, parent=root)
    angle_dot = kit.add_sphere("Angle_90_Dot", (0.005 + 0.022, 0.028 - 0.022, -0.001), 0.0044, angle_mat, segs=14, rings=10, parent=root)

    # Hook-Sonnenlicht-Strahlen (Beat 1 ab t=3.2s: grelles Sonnenlicht trifft weißes Gehäuse -> LED bleibt grün!)
    hook_sun_mat = kit.make_mat("Hook_SunRay", (1.0, 0.92, 0.62), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    hook_sun_rays = []
    for si, (sx0, sy0, sx1, sy1) in enumerate([
        (0.46, -0.14, 0.16, -0.04),
        (0.42, -0.22, 0.10, -0.10),
        (0.49, -0.06, 0.21, 0.02),
    ]):
        sr = kit.add_curve_tube(f"HookSunRay_{si}", [(sx0, sy0, 0.34), (sx1, sy1, 0.082)], 0.0065, hook_sun_mat, res=8, parent=root)
        sr.visible_shadow = False
        sr.hide_render = True
        hook_sun_rays.append(sr)

    # Tageslicht-Strahlen von außen (Beat 3: schießen weit von außen rein, prallen sichtbar im Zickzack ab & sterben!)
    daylight_rays = []
    daylight_bounces = []
    ray_specs = [
        ((-0.340, 0.072, 0.036), (-0.128, 0.042, 0.032), (-0.105, 0.066, 0.032), (-0.120, 0.082, 0.032)),
        ((0.330, 0.055, 0.036), (0.128, 0.032, 0.032), (0.104, 0.058, 0.032), (0.122, 0.074, 0.032)),
        ((0.035, 0.335, 0.036), (0.015, 0.142, 0.032), (0.040, 0.118, 0.032), (0.025, 0.108, 0.032)),
    ]
    for ri, (p0, p1, p2, p3) in enumerate(ray_specs):
        r_in = kit.add_curve_tube(f"DayRayIn_{ri}", [p0, p1], 0.0046, daylight_mat, res=8, parent=root)
        r_bnc = kit.add_curve_tube(f"DayRayBnc_{ri}", [p1, p2, p3], 0.0032, daylight_bounce_mat, res=8, parent=root)
        r_hit = kit.add_sphere(f"DayRayHit_{ri}", p1, 0.011, daylight_bounce_mat, segs=14, rings=10, parent=root)
        for obj_r in (r_in, r_bnc, r_hit):
            obj_r.visible_shadow = False
        daylight_rays.append(r_in)
        daylight_bounces.extend([r_bnc, r_hit])

    # Streulicht-Strahlen (Tyndall-Streuung im 90°-Winkel auf die Fotodiode + Nebenstrahlen!)
    scatter_grp = bpy.data.objects.new("Scatter_Rays", None)
    bpy.context.collection.objects.link(scatter_grp)
    scatter_grp.parent = root
    scatter_main = kit.add_cyl("Scatter_Main", (0.005, -0.018, 0.028), 0.0062, 0.092, scatter_mat, rot=(math.pi / 2, 0, 0), segs=20, parent=scatter_grp)
    kit.add_cyl("Scatter_Side1", (0.032, -0.002, 0.044), 0.0028, 0.070, scatter_mat, rot=(1.15, 0.45, 0.65), segs=14, parent=scatter_grp)
    kit.add_cyl("Scatter_Side2", (-0.018, 0.004, 0.048), 0.0028, 0.065, scatter_mat, rot=(1.10, -0.45, -0.55), segs=14, parent=scatter_grp)
    kit.add_cyl("Scatter_Side3", (0.024, 0.052, 0.045), 0.0024, 0.058, scatter_mat, rot=(0.65, 0.35, -0.40), segs=14, parent=scatter_grp)
    scatter_core = kit.add_sphere("Scatter_Core", (0.005, 0.028, 0.028), 0.011, scatter_mat, segs=20, rings=14, parent=scatter_grp)

    # =========================================================================
    # 5. REALISTISCHER RAUCH (Organische Fresnel-Wolken + feine Licht-Staubpartikel)
    # =========================================================================
    # 5a) Hook-Rauch außen am geschlossenen Gehäuse (Beat 1)
    hook_smoke = []
    for i in range(10):
        ang = -0.7 + i * 0.16
        wisp = add_organic_wisp(f"HookSmoke_{i}", (-0.30, -0.10, 0.04), 0.042 + (i % 3) * 0.014, smoke_hook_mat, i + 5, parent=root)
        wisp.hide_render = True
        hook_smoke.append((wisp, i))

    # 5b) Kammer-Rauch, der sichtbar von AUSSEN um die Zickzack-Lamellen einströmt & in den Strahl zieht!
    smoke_path = [
        (0.245, 0.165, 0.046),
        (0.185, 0.128, 0.042),
        (0.138, 0.088, 0.036),
        (0.095, 0.068, 0.033),
        (0.048, 0.044, 0.030),
        (0.005, 0.028, 0.028),
        (-0.020, 0.018, 0.031),
    ]
    chamber_wisps = []
    for i in range(20):
        mat_use = smoke_lit_mat if i < 6 else smoke_drift_mat
        rad = 0.022 + (i % 4) * 0.0085
        wisp = add_organic_wisp(f"ChamberWisp_{i:02d}", (0.005, 0.028, 0.028), rad, mat_use, i + 21, parent=root)
        wisp.hide_render = True
        chamber_wisps.append((wisp, i))

    # Feine aufleuchtende Rauchpartikel / Staubmotes direkt im Streu-Zentrum
    smoke_motes = []
    for i in range(24):
        ang = i * 2.39996
        rad = 0.006 + (i % 6) * 0.0075
        ox = 0.005 + rad * math.cos(ang) * 1.3
        oy = 0.028 + rad * math.sin(ang) * 0.9
        oz = 0.028 + ((i % 5) - 2) * 0.008
        mote = kit.add_sphere(f"Mote_{i:02d}", (ox, oy, oz), 0.0022 + (i % 3) * 0.0007, mote_mat, segs=10, rings=8, parent=root)
        mote.hide_render = True
        smoke_motes.append((mote, Vector((ox, oy, oz)), i))

    # =========================================================================
    # 6. MATTE-WEISSES AUSSENGEHÄUSE (Alltags-Rauchmelder DIN EN 14604)
    # =========================================================================
    housing_grp = bpy.data.objects.new("Outer_Housing", None)
    housing_grp.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(housing_grp)
    housing_grp.parent = root

    # Unterer Mantelring
    crisp_cyl(kit.add_cyl("Shell_LowerRim", (0.0, 0.0, -0.008), 0.274, 0.032, shell_white, segs=72, parent=housing_grp))
    # Dunkler Einlass-Kern hinter den Lüftungsschlitzen
    crisp_cyl(kit.add_cyl("Shell_VentCore", (0.0, 0.0, 0.026), 0.256, 0.036, vent_dark, segs=72, parent=housing_grp))
    # 36 saubere weiße Lüftungslamellen rundherum
    for vi in range(36):
        ang = (vi / 36.0) * 2.0 * math.pi
        vx = 0.264 * math.cos(ang)
        vy = 0.264 * math.sin(ang)
        kit.add_box(f"Vent_Pillar_{vi}", (vx, vy, 0.026), (0.018, 0.015, 0.036), shell_white, bevel=0.002, rot=(0, 0, ang), parent=housing_grp)
    # Obere abgerundete Haube
    crisp_cyl(kit.add_cyl("Shell_UpperBody", (0.0, 0.0, 0.056), 0.268, 0.028, shell_white, segs=72, parent=housing_grp))
    kit.add_torus("Shell_TopBevel", (0.0, 0.0, 0.069), 0.258, 0.010, shell_white, parent=housing_grp)
    crisp_cyl(kit.add_cyl("Shell_TopCap", (0.0, 0.0, 0.075), 0.258, 0.008, shell_white, segs=72, parent=housing_grp))

    # Zentraler Test-Knopf + LED-Sichtfenster
    kit.add_torus("TestBtn_Groove", (0.0, 0.0, 0.080), 0.058, 0.003, base_grey, parent=housing_grp)
    crisp_cyl(kit.add_cyl("TestBtn_Cap", (0.0, 0.0, 0.081), 0.054, 0.006, shell_white, segs=48, parent=housing_grp))
    # Dezente LED-Linse vorne auf dem Gehäuse (leuchtet mit der Status-LED mit!)
    kit.add_torus("Shell_LEDRim", (0.0, -0.198, 0.079), 0.013, 0.0025, base_grey, parent=housing_grp)
    kit.add_sphere("Shell_LEDDome", (0.0, -0.198, 0.080), 0.010, led_status, segs=18, rings=12, parent=housing_grp)
    # Dezenter orangefarbener Schnittkanten-Akzent unten am Deckel (beim Abheben elegant sichtbar)
    kit.add_torus("Shell_CutEdge", (0.0, 0.0, -0.024), 0.273, 0.0022, cut_accent, parent=housing_grp)

    return {
        "root": root,
        "housing": housing_grp,
        "chamber_cap": chamber_cap,
        "labyrinth_fins_front": labyrinth_fins_front,
        "battery": bat_grp,
        "led": led_mod,
        "sensor": sensor_mod,
        "baffle": baffle,
        "ic": ic_obj,
        "piezo_grp": piezo_grp,
        "piezo_disc": piezo_disc,
        "alarm": alarm_dome,
        "scatter_core": scatter_core,
        "scatter_grp": scatter_grp,
        "main_beam": main_beam,
        "ir_pulses": ir_pulses,
        "angle_arc": angle_arc,
        "angle_legs": [angle_leg_x, angle_leg_y],
        "angle_dot": angle_dot,
        "hook_sun_rays": hook_sun_rays,
        "daylight_rays": daylight_rays,
        "daylight_bounces": daylight_bounces,
        "sound_waves": sound_waves,
        "hook_smoke": hook_smoke,
        "chamber_wisps": chamber_wisps,
        "smoke_path": smoke_path,
        "smoke_motes": smoke_motes,
        "sig_pulses_1": sig_pulses_1,
        "sig_pulses_2a": sig_pulses_2a,
        "sig_pulses_2b": sig_pulses_2b,
        "trace_pts_1": trace_pts_1,
        "trace_pts_2a": trace_pts_2a,
        "trace_pts_2b": trace_pts_2b,
        "mats": {
            "hook_sun": hook_sun_mat,
            "daylight": daylight_mat,
            "daylight_bounce": daylight_bounce_mat,
            "beam": beam_mat,
            "beam_pulse": beam_pulse_mat,
            "angle": angle_mat,
            "scatter": scatter_mat,
            "sensor_glass": sensor_glass,
            "signal": signal_mat,
            "ic_glow": ic_glow_mat,
            "wave": wave_mat,
            "led_status": led_status,
            "smoke_hook": smoke_hook_mat,
            "smoke_drift": smoke_drift_mat,
            "smoke_lit": smoke_lit_mat,
            "mote": mote_mat,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1680)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--samples", type=int, default=14)
    ap.add_argument("--engine", default="EEVEE", choices=["EEVEE", "CYCLES"])
    ap.add_argument("--denoise", action="store_true")
    ap.add_argument("--frames", default="")
    ap.add_argument("--cover-frame", type=int, default=0)
    ap.add_argument("--cover-out", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)

    fps = 30
    total_frames = args.total_frames
    dur_s = total_frames / fps
    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))

    t_cutaway = float(cues.get("cutaway", 6.2))
    t_labyrinth = float(cues.get("labyrinth", 13.8))
    t_chamber = float(cues.get("chamber", 21.8))
    t_angle = float(cues.get("angle", 27.2))
    t_smoke = float(cues.get("smoke", 34.0))
    t_scatter = float(cues.get("scatter", 39.2))
    t_signal = float(cues.get("signal", 45.2))
    t_alarm = float(cues.get("alarm", 48.2))
    t_outro = float(cues.get("outro", 52.5))

    scene = kit.setup_scene(
        theme="black",
        width=args.width,
        height=args.height,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=0.14,
        bloom=True,
        denoise=args.denoise,
        engine=args.engine,
    )
    kit.setup_hero_lights()
    # Clean Studio Floor mit weicher Reflexion für Produkt-Gravitas
    kit.add_black_stage(z_floor=-0.062, size=14.0)

    # 50mm-Linse mit sauberer Schärfentiefe (alles lesbar, null unscharfe Matsche)
    cam, target = kit.setup_camera(scene, lens=50.0, dof=False)
    det = build_smoke_detector()
    mats = det["mats"]

    # TrackRecorder für pixelgenau mitwandernde Magazin-Callouts (fest auf Kammer & rechten Lamellen!)
    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("chamber", det["root"], (0.0, 0.015, 0.035))
    tracker.add("labyrinth", det["root"], (0.125, 0.038, 0.038))
    tracker.add("ir_led", det["led"], (0.015, 0.0, 0.0))
    tracker.add("sensor", det["sensor"], (0.0, 0.015, 0.0))
    tracker.add("baffle", det["baffle"], (0.0, 0.0, 0.02))
    tracker.add("scatter", det["scatter_core"], (0.0, 0.0, 0.0))
    tracker.add("ic", det["ic"], (0.0, 0.0, 0.01))
    tracker.add("piezo", det["piezo_grp"], (0.0, 0.0, 0.02))
    tracker.add("alarm", det["alarm"], (0.0, 0.0, 0.0))

    def apply_frame(f: int):
        t = (f - 1) / fps

        # =====================================================================
        # A. KAMERA-CHOREOGRAPHIE (Start & Ende: saubere Totale mit viel Luft!)
        # =====================================================================
        # Keyframes: (time, cam_loc, target_loc)
        cam_kf = [
            (0.0,              Vector((0.28, -1.92, 1.18)),  Vector((0.00, 0.00, 0.01))),   # Saubere Totale (viel Luft!)
            (t_cutaway - 0.5,  Vector((-0.26, -1.88, 1.22)), Vector((0.00, 0.00, 0.01))),   # Sanfter Orbit um Gehäuse
            (t_cutaway + 2.2,  Vector((0.18, -1.72, 1.38)),  Vector((0.00, 0.00, 0.01))),   # Offen: Platine, 9V, Kammer
            (t_labyrinth,      Vector((-0.38, -1.48, 1.22)), Vector((-0.02, 0.02, 0.02))),  # Fokus Labyrinth + Tageslicht
            (t_chamber - 0.6,  Vector((-0.18, -1.52, 1.26)), Vector((0.00, 0.02, 0.02))),
            (t_chamber + 1.8,  Vector((-0.22, -1.16, 1.06)), Vector((0.00, -0.01, 0.02))),  # Klarer Blick in offene Kammer
            (t_angle + 1.5,    Vector((0.18, -1.12, 1.12)),  Vector((0.00, -0.01, 0.02))),  # 90°-Winkel + Trennwand
            (t_smoke + 1.5,    Vector((0.36, -1.18, 1.04)),  Vector((0.02, 0.01, 0.02))),   # Rauch windet sich ums Labyrinth
            (t_scatter + 1.4,  Vector((0.16, -1.12, 1.00)),  Vector((0.00, -0.02, 0.02))),  # Hero-Shot: Streulicht -> Sensor
            (t_signal + 1.2,   Vector((0.26, -1.48, 1.28)),  Vector((0.05, -0.04, 0.01))),  # Signalkette: Sensor->IC->Piezo/LED
            (t_alarm + 1.2,    Vector((0.32, -1.58, 1.24)),  Vector((0.04, -0.03, 0.02))),  # Piezo-Schallwellen + Alarm
            (t_outro + 1.6,    Vector((0.24, -1.94, 1.20)),  Vector((0.00, 0.00, 0.01))),   # Saubere Schluss-Totale mit Luft!
            (dur_s + 1.0,      Vector((-0.18, -1.96, 1.22)), Vector((0.00, 0.00, 0.01))),
        ]
        # Segment-Interpolation mit ease_in_out_cubic
        c_pos = cam_kf[-1][1]
        t_pos = cam_kf[-1][2]
        for idx in range(len(cam_kf) - 1):
            t0, p0, g0 = cam_kf[idx]
            t1, p1, g1 = cam_kf[idx + 1]
            if t0 <= t <= t1:
                u = kit.ease_in_out_cubic(t0, t1, t)
                c_pos = p0.lerp(p1, u)
                t_pos = g0.lerp(g1, u)
                break
        cam.location = c_pos
        target.location = t_pos

        # =====================================================================
        # B. AUSSENGEHÄUSE ABHEBEN (t_cutaway) & AM ENDE WIEDER SCHLIESSEN (t_outro)
        # =====================================================================
        lift_open = kit.ease_in_out_cubic(t_cutaway, t_cutaway + 1.5, t)
        close_back = kit.ease_in_out_cubic(t_outro, t_outro + 1.8, t)
        housing_lift = lift_open * (1.0 - close_back)
        det["housing"].location = (0.0, 0.0, 1.55 * housing_lift)
        det["housing"].rotation_euler = (-0.25 * housing_lift, 0.0, 0.20 * housing_lift)
        set_tree_hidden(det["housing"], housing_lift > 0.90)

        # =====================================================================
        # C. HOOK-RAUCH (0.15..3.3s) -> SONNENLICHT-KONTRAST (3.3..5.9s)
        # =====================================================================
        hk_vis = kit.smoothstep(0.15, 0.9, t) * (1.0 - kit.smoothstep(2.9, 3.5, t))
        set_smoke_gain(mats["smoke_hook"], 0.36 * hk_vis, emit_str=0.14 * hk_vis)
        for wisp, idx in det["hook_smoke"]:
            if hk_vis <= 0.01:
                wisp.hide_render = True
            else:
                wisp.hide_render = False
                u = ((t * 0.24 + idx * 0.11) % 1.0)
                wisp.location = (
                    -0.36 + 0.12 * u + 0.018 * math.sin(t * 2.0 + idx),
                    -0.14 + 0.06 * math.cos(t * 1.4 + idx) + 0.05 * u,
                    -0.01 + 0.11 * u,
                )
                sc = (0.65 + 0.55 * u) * hk_vis
                wisp.scale = (sc, sc, sc)
                wisp.rotation_euler = (t * 0.4 + idx, t * 0.3, idx * 0.8)

        # Warmes grelles Sonnenlicht trifft Gehäuse (3.3..5.9s), LED bleibt ruhig GRÜN!
        sun_vis = kit.smoothstep(3.2, 3.9, t) * (1.0 - kit.smoothstep(5.4, 6.0, t))
        kit.set_emission(mats["hook_sun"], 6.2 * sun_vis, (1.0, 0.92, 0.62))
        kit.set_alpha(mats["hook_sun"], 0.68 * sun_vis)
        for sr in det["hook_sun_rays"]:
            sr.hide_render = sun_vis <= 0.01

        # =====================================================================
        # D. TAGESLICHT-STRAHLEN PRALLEN AM LABYRINTH AB (Beat 3)
        # =====================================================================
        day_vis = kit.smoothstep(t_labyrinth + 1.4, t_labyrinth + 2.2, t) * (1.0 - kit.smoothstep(t_chamber - 1.0, t_chamber - 0.2, t))
        pulse_day = 0.78 + 0.22 * math.sin(t * 8.0)
        kit.set_emission(mats["daylight"], 5.8 * day_vis * pulse_day, (1.0, 0.94, 0.76))
        kit.set_alpha(mats["daylight"], 0.88 * day_vis)
        kit.set_emission(mats["daylight_bounce"], 2.4 * day_vis * pulse_day, (1.0, 0.78, 0.42))
        kit.set_alpha(mats["daylight_bounce"], 0.50 * day_vis)
        for r in det["daylight_rays"] + det["daylight_bounces"]:
            r.hide_render = day_vis <= 0.01

        # =====================================================================
        # E. KAMMER-DECKEL HEBT BEI t_labyrinth AB (Zickzack sichtbar!), VORDERE LAMELLEN BEI t_chamber!
        # =====================================================================
        cap_open = kit.ease_in_out_cubic(t_labyrinth - 0.4, t_labyrinth + 0.8, t) * (1.0 - kit.ease_in_out_cubic(t_outro - 0.5, t_outro + 0.7, t))
        det["chamber_cap"].location = (0.0, 0.015, 0.064 + 1.35 * cap_open)
        set_tree_hidden(det["chamber_cap"], cap_open > 0.88)

        front_open = kit.ease_in_out_cubic(t_chamber - 0.4, t_chamber + 0.9, t) * (1.0 - kit.ease_in_out_cubic(t_outro - 0.5, t_outro + 0.7, t))
        for fin_grp, base_loc in det["labyrinth_fins_front"]:
            fin_grp.location = (base_loc.x, base_loc.y, base_loc.z - 0.072 * front_open)
            fin_grp.scale = (1.0, 1.0, max(0.02, 1.0 - 0.96 * front_open))
            set_tree_hidden(fin_grp, front_open > 0.92)

        # =====================================================================
        # F. INFRAROT-STRAHL + 90°-WINKELMARKIERUNG (ab t_chamber)
        # =====================================================================
        ir_vis = kit.smoothstep(t_chamber + 0.5, t_chamber + 1.4, t) * (1.0 - kit.smoothstep(t_outro + 0.2, t_outro + 1.0, t))
        ir_flicker = 0.88 + 0.12 * math.sin(t * 7.0)
        kit.set_emission(mats["beam"], 4.8 * ir_vis * ir_flicker, (0.14, 0.88, 1.0))
        kit.set_alpha(mats["beam"], 0.76 * ir_vis)
        det["main_beam"].hide_render = ir_vis <= 0.01

        # Laufende Lichtimpulse auf dem IR-Strahl
        kit.set_emission(mats["beam_pulse"], 8.5 * ir_vis, (0.65, 0.98, 1.0))
        kit.set_alpha(mats["beam_pulse"], 0.90 * ir_vis)
        for idx, p_obj in enumerate(det["ir_pulses"]):
            p_obj.hide_render = ir_vis <= 0.01
            u = ((t * 1.15 + idx / 3.0) % 1.0)
            p_obj.location = (-0.068 + u * 0.172, 0.028, 0.028)

        # 90°-Winkel-Bogen + rechteckige Winkel-Schenkel auf dem Kammerboden (während Beat 4)
        ang_vis = kit.smoothstep(t_angle - 0.3, t_angle + 0.4, t) * (1.0 - kit.smoothstep(t_scatter + 1.2, t_scatter + 2.2, t))
        kit.set_emission(mats["angle"], 5.8 * ang_vis, (1.0, 0.60, 0.18))
        kit.set_alpha(mats["angle"], 0.94 * ang_vis)
        det["angle_arc"].hide_render = ang_vis <= 0.01
        for leg in det["angle_legs"]:
            leg.hide_render = ang_vis <= 0.01
        det["angle_dot"].hide_render = ang_vis <= 0.01

        # =====================================================================
        # G. RAUCH ZIEHT DURCH LABYRINTH -> STREULICHT AUF FOTODIODE (t_smoke .. t_scatter)
        # =====================================================================
        smoke_in = kit.ease_out_cubic(t_smoke, t_scatter + 0.8, t)
        smoke_fade_out = 1.0 - kit.smoothstep(t_outro + 0.3, t_outro + 1.3, t)
        sm_vis = smoke_in * smoke_fade_out

        scat = kit.ease_out_back(t_scatter, t_scatter + 0.9, t) * smoke_fade_out
        scat_clamped = max(0.0, min(1.0, scat))

        set_smoke_gain(mats["smoke_drift"], 0.38 * sm_vis, emit_str=0.14 * sm_vis)
        set_smoke_gain(
            mats["smoke_lit"],
            0.38 * sm_vis,
            emit_str=0.14 * sm_vis + 2.2 * scat_clamped,
            emit_col=(1.0, 0.62, 0.18) if scat_clamped > 0.1 else (0.76, 0.84, 0.92),
        )

        pts = det["smoke_path"]
        for wisp, idx in det["chamber_wisps"]:
            if sm_vis <= 0.01:
                wisp.hide_render = True
            else:
                wisp.hide_render = False
                # Kontinuierlicher Rauchstrom von außen DURCH die Zickzack-Lamellen bis ins Zentrum!
                u_max = min(0.95, smoke_in * 1.15)
                u_base = max(0.02, u_max - (idx / 20.0) * 0.85)
                if smoke_in < (idx / 24.0) * 0.55:
                    wisp.hide_render = True
                    continue
                pos, _ = kit.eval_curve(pts, u_base)
                ang_g = idx * 2.39996 + t * 0.7
                spread = 0.012 + 0.016 * u_base
                wisp.location = pos + Vector((
                    spread * math.cos(ang_g) + 0.008 * math.sin(t * 2.1 + idx),
                    spread * math.sin(ang_g) * 0.75,
                    0.010 * math.cos(t * 1.9 + idx * 0.9),
                ))
                sc = (0.58 + 0.48 * min(1.0, u_base * 1.3)) * (0.90 + 0.12 * math.sin(t * 2.5 + idx))
                wisp.scale = (sc, sc, sc)
                wisp.rotation_euler = (t * 0.35 + idx, t * 0.25, idx * 0.7)

        # Feine aufleuchtende Staub-/Rauch-Motes im Strahlzentrum
        kit.set_emission(mats["mote"], 4.8 * scat_clamped, (1.0, 0.74, 0.32))
        kit.set_alpha(mats["mote"], 0.85 * sm_vis)
        for mote, base_p, idx in det["smoke_motes"]:
            if sm_vis <= 0.15:
                mote.hide_render = True
            else:
                mote.hide_render = False
                mote.location = base_p + Vector((
                    0.007 * math.sin(t * 2.8 + idx),
                    0.006 * math.cos(t * 2.3 + idx * 1.3),
                    0.006 * math.sin(t * 3.1 + idx * 0.7),
                ))

        # Streulicht-Strahlen (90° auf die Fotodiode!)
        kit.set_emission(mats["scatter"], 7.2 * max(0.0, scat), (1.0, 0.60, 0.16))
        kit.set_alpha(mats["scatter"], 0.86 * scat_clamped)
        set_tree_hidden(det["scatter_grp"], scat_clamped <= 0.01)
        det["scatter_core"].scale = (max(0.01, scat_clamped), max(0.01, scat_clamped), max(0.01, scat_clamped))

        # Fotodioden-Linse leuchtet auf, sobald Streulicht eintrifft!
        kit.set_emission(mats["sensor_glass"], 6.2 * scat_clamped, (1.0, 0.60, 0.16))

        # =====================================================================
        # H. SIGNALKETTE (FOTODIODE -> IC1 -> PIEZO-SCHALLWELLEN & ALARM-LED)
        # =====================================================================
        sig_on = kit.smoothstep(t_signal - 0.2, t_signal + 0.4, t) * (1.0 - kit.smoothstep(t_outro + 0.3, t_outro + 1.0, t))
        kit.set_emission(mats["signal"], 9.0 * sig_on, (1.0, 0.62, 0.18))
        kit.set_alpha(mats["signal"], 0.95 * sig_on)
        kit.set_emission(mats["ic_glow"], 6.5 * kit.smoothstep(t_signal + 0.6, t_signal + 1.2, t) * sig_on, (1.0, 0.62, 0.18))
        kit.set_alpha(mats["ic_glow"], 0.88 * sig_on)

        for idx, p_obj in enumerate(det["sig_pulses_1"]):
            p_obj.hide_render = sig_on <= 0.01
            u = ((t * 1.35 + idx / 4.0) % 1.0)
            pos, _ = kit.eval_curve(det["trace_pts_1"], u)
            p_obj.location = pos + Vector((0, 0, 0.004))

        sig2_on = kit.smoothstep(t_signal + 0.7, t_signal + 1.2, t) * sig_on
        for idx, p_obj in enumerate(det["sig_pulses_2a"]):
            p_obj.hide_render = sig2_on <= 0.01
            u = ((t * 1.35 + idx / 3.0) % 1.0)
            pos, _ = kit.eval_curve(det["trace_pts_2a"], u)
            p_obj.location = pos + Vector((0, 0, 0.004))
        for idx, p_obj in enumerate(det["sig_pulses_2b"]):
            p_obj.hide_render = sig2_on <= 0.01
            u = ((t * 1.35 + idx / 3.0) % 1.0)
            pos, _ = kit.eval_curve(det["trace_pts_2b"], u)
            p_obj.location = pos + Vector((0, 0, 0.004))

        # Piezo-Summer-Vibration & 3D-Schallwellen-Ringe ab t_alarm!
        alarm_on = kit.smoothstep(t_alarm - 0.15, t_alarm + 0.35, t)
        wave_vis = alarm_on * (1.0 - kit.smoothstep(t_outro + 0.4, t_outro + 1.2, t))
        if alarm_on > 0.05:
            det["piezo_disc"].location.z = 0.016 + 0.003 * math.sin(t * 95.0)
        else:
            det["piezo_disc"].location.z = 0.016

        for wi, (tor, wmat) in enumerate(det["sound_waves"]):
            if wave_vis <= 0.01:
                tor.hide_render = True
            else:
                tor.hide_render = False
                u = ((t * 1.45 + wi / 4.0) % 1.0)
                fade = math.sin(u * math.pi) * (1.0 - 0.55 * u)
                kit.set_emission(wmat, 5.2 * wave_vis * fade, (1.0, 0.58, 0.18))
                kit.set_alpha(wmat, 0.78 * wave_vis * fade)
                tor.location = (0.155, 0.112, 0.030 + 0.155 * u)
                sc = 0.65 + 2.15 * u
                tor.scale = (sc, sc, 1.0)

        # Status- / Alarm-LED (Hook: roter Blinker bei Rauch 0.8..3.1s -> ruhig grün bei Sonnenlicht -> ab t_alarm pulsierend rot!)
        if 0.8 <= t <= 3.1:
            hb = 0.5 + 0.5 * math.sin((t - 0.8) * 14.0)
            kit.set_emission(mats["led_status"], 2.5 + 8.5 * hb, (1.0, 0.12, 0.08))
        elif t >= t_alarm - 0.1:
            ab = 0.5 + 0.5 * math.sin((t - t_alarm) * 16.0)
            kit.set_emission(mats["led_status"], 3.0 + 9.5 * ab, (1.0, 0.10, 0.08))
        else:
            # Ruhiger Normalzustand: sanfter grüner Standby-Puls
            idle = 0.55 + 0.45 * math.sin(t * 2.4)
            kit.set_emission(mats["led_status"], 1.4 + 1.6 * idle, (0.10, 0.90, 0.45))

    # Optional: Cycles-Metal-Cover rendern (mit hohen Transparent-Bounces für makellosen Rauch!)
    if args.cover_frame > 0 and args.cover_out:
        apply_frame(args.cover_frame)
        bpy.context.view_layer.update()
        scene.cycles.transparent_max_bounces = 48
        kit.render_cycles_cover(scene, args.cover_out, samples=32)
        return

    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None

    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        apply_frame(f)
        bpy.context.view_layer.update()
        tracker.record(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))
        print(f"TRACKS_SAVED: {out_dir.parent / 'tracks.json'}")


if __name__ == "__main__":
    main()
