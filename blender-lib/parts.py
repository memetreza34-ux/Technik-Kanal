"""Detailreiche, wiederverwendbare 3D-Technikbauteile für Blender EEVEE (Technik-Kanal).

Liefert realistische Proportionen, Fasen, echte Stecker/Steckdosen, Küchengeräte,
DIN-LS-Schalter, NYM-Leitungen und animierte Strom-/Wärmepartikel statt grober Klötze.
"""

from math import cos, pi, sin
import bpy
from mathutils import Vector

import kit


def make_wood_mat(name: str = "OakWood", base=(0.18, 0.095, 0.045), dark=(0.09, 0.045, 0.02)):
    """Prozedurale Holz-Arbeitsplatte mit Maserung und leichtem Seidenglanz."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.34

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 10.0, 2.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 1.6

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*base, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_schuko_outlet(name: str, loc, m: dict, with_plug: bool = True, cord_dir=(0.0, 0.12, -0.18), parent=None):
    """Realistische deutsche Schuko-Steckdose mit Vertiefung, Schutzbügeln und optionalem Winkelstecker."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    plate = kit.make_mat(f"{name}_Plate", (0.88, 0.88, 0.86), 0.04, 0.22)
    well = kit.make_mat(f"{name}_Well", (0.78, 0.78, 0.76), 0.04, 0.28)
    rubber = kit.make_mat(f"{name}_Rubber", (0.04, 0.045, 0.055), 0.05, 0.42)

    # Außenrahmen + leicht abgesetzter Inneneinsatz + Topf
    kit.add_box(f"{name}_Frame", (0, 0.012, 0), (0.21, 0.024, 0.21), plate, bevel=0.014, parent=root)
    kit.add_box(f"{name}_Inner", (0, 0.022, 0), (0.14, 0.014, 0.14), well, bevel=0.008, parent=root)
    kit.add_cyl(f"{name}_Pot", (0, 0.026, 0), 0.054, 0.016, well, rot=(pi / 2, 0, 0), segs=32, parent=root)
    # Schutzleiter-Bügel oben & unten
    for sz in (-0.046, 0.046):
        kit.add_box(f"{name}_PE_{sz:+.2f}", (0, 0.032, sz), (0.012, 0.016, 0.008), m["chrome"], parent=root)

    if with_plug:
        kit.add_cyl(f"{name}_PlugBody", (0, 0.052, 0), 0.044, 0.055, rubber, rot=(pi / 2, 0, 0), segs=28, parent=root)
        kit.add_cyl(f"{name}_PlugCap", (0, 0.082, 0), 0.036, 0.025, rubber, rot=(pi / 2, 0, 0), segs=24, parent=root)
        kit.add_cyl(f"{name}_Strain", (cord_dir[0] * 0.25, 0.085, cord_dir[2] * 0.25), 0.016, 0.06, rubber, rot=(0.4, 0, 0), segs=16, parent=root)
    return root


def add_kettle(name: str, loc, m: dict, parent=None):
    """Detailreicher Wasserkocher: Sockel mit Leuchtring, konischer Edelstahl/Mattkörper, Tülle, Griffbogen, Wasser & Blasen."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    body_mat = kit.make_mat(f"{name}_Body", (0.84, 0.86, 0.89), 0.25, 0.20)
    dark = kit.make_mat(f"{name}_Dark", (0.04, 0.045, 0.055), 0.08, 0.34)
    ring_mat = kit.make_mat(f"{name}_Ring", (0.10, 0.80, 1.0), 0.0, 0.2, emission=3.0)
    water_mat = kit.make_mat(f"{name}_Water", (0.12, 0.58, 0.95), 0.0, 0.10, alpha=0.45)
    bubble_mat = kit.make_mat(f"{name}_Bubble", (0.70, 0.92, 1.0), 0.0, 0.15, emission=1.6)

    # Basis + Leuchtring
    kit.add_cyl(f"{name}_Base", (0, 0, 0.025), 0.21, 0.05, dark, segs=40, parent=root)
    kit.add_torus(f"{name}_Ring", (0, 0, 0.052), 0.185, 0.012, ring_mat, parent=root)

    # Konischer Kesselkörper (Kegelstumpf)
    bpy.ops.mesh.primitive_cone_add(vertices=44, radius1=0.185, radius2=0.145, depth=0.46, location=(0, 0, 0.29))
    pot = bpy.context.active_object
    pot.name = f"{name}_Pot"
    bpy.ops.object.shade_smooth()
    pot.data.materials.append(body_mat)
    pot.parent = root

    # Sichtfenster + Wasser innen + aufsteigende Blasen
    kit.add_box(f"{name}_WindowFrame", (0, 0.155, 0.28), (0.075, 0.024, 0.32), dark, bevel=0.008, rot=(-0.085, 0, 0), parent=root)
    kit.add_box(f"{name}_Glass", (0, 0.162, 0.28), (0.052, 0.018, 0.29), m["glass"], rot=(-0.085, 0, 0), parent=root)
    kit.add_box(f"{name}_Water", (0, 0.155, 0.23), (0.046, 0.014, 0.19), water_mat, rot=(-0.085, 0, 0), parent=root)

    bubbles = []
    for i in range(6):
        bx = (-0.014 if i % 2 == 0 else 0.014) + 0.004 * sin(i)
        bz = 0.15 + (i / 6.0) * 0.17
        b = kit.add_sphere(f"{name}_Bbl_{i}", (bx, 0.163, bz), 0.008 + (i % 2) * 0.004, bubble_mat, segs=10, rings=8, parent=root)
        bubbles.append((b, bx, bz, i))

    # Spitze Ausgusstülle (rechts/vorne hin) + Deckel mit Knopf + geschwungener Griff
    kit.add_box(f"{name}_Spout", (-0.155, 0.03, 0.45), (0.11, 0.055, 0.075), m["chrome"], bevel=0.012, rot=(0, -0.45, 0.2), parent=root)
    kit.add_cyl(f"{name}_Collar", (0, 0, 0.525), 0.148, 0.024, m["chrome"], segs=40, parent=root)
    kit.add_cyl(f"{name}_Lid", (0, 0, 0.55), 0.136, 0.032, dark, segs=40, parent=root)
    kit.add_cyl(f"{name}_LidBtn", (0, 0, 0.572), 0.035, 0.014, m["chrome"], segs=24, parent=root)
    kit.add_curve_tube(
        f"{name}_Handle",
        [(0.14, 0, 0.48), (0.27, 0, 0.43), (0.28, 0, 0.24), (0.17, 0, 0.14)],
        0.022,
        dark,
        res=14,
        parent=root,
    )

    return {"root": root, "ring_mat": ring_mat, "bubbles": bubbles}


def animate_kettle_bubbles(kettle: dict, f: int, active: float = 1.0):
    for b, bx, _, i in kettle["bubbles"]:
        phase = ((f * 0.035 + i * 0.17) % 1.0)
        b.location = (bx + 0.004 * sin(f * 0.2 + i), 0.163, 0.14 + phase * 0.18)
        s = active * (0.4 + 0.8 * sin(phase * pi))
        b.scale = (s, s, s)


def add_toaster(name: str, loc, m: dict, parent=None):
    """Detailreicher Toaster: abgerundeter Edelstahlkörper, Chromkragen, vertiefte Schlitze, Toastscheiben, Heizdrähte, Drehregler & Hebel."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    chrome_body = kit.make_mat(f"{name}_Body", (0.72, 0.76, 0.82), 0.90, 0.18)
    dark = kit.make_mat(f"{name}_Dark", (0.04, 0.045, 0.055), 0.10, 0.36)
    toast_mat = kit.make_mat(f"{name}_Toast", (0.64, 0.38, 0.16), 0.0, 0.82, bump_scale=35.0, bump_strength=0.05)
    wire_mat = kit.make_mat(f"{name}_Heater", (0.25, 0.08, 0.04), 0.4, 0.30, emission=0.0)

    # Sockel, abgerundeter Körper & oberes Chromdeck
    kit.add_box(f"{name}_Base", (0, 0, 0.022), (0.42, 0.30, 0.044), dark, bevel=0.015, parent=root)
    kit.add_box(f"{name}_Body", (0, 0, 0.19), (0.38, 0.27, 0.30), chrome_body, bevel=0.055, parent=root)
    kit.add_box(f"{name}_TopTrim", (0, 0, 0.34), (0.33, 0.22, 0.022), m["chrome"], bevel=0.008, parent=root)

    # Zwei tiefe dunkle Schlitze + Toastscheiben + sichtbare glühende Heizwendel-Linien
    toasts = []
    for idx, oy in enumerate((-0.055, 0.055)):
        kit.add_box(f"{name}_Slot_{idx}", (0, oy, 0.345), (0.24, 0.052, 0.03), dark, bevel=0.004, parent=root)
        t_obj = kit.add_box(f"{name}_Toast_{idx}", (0, oy, 0.35), (0.20, 0.026, 0.16), toast_mat, bevel=0.008, parent=root)
        toasts.append(t_obj)
        # Glühdrahtstreifen an den Schlitzrändern
        kit.add_box(f"{name}_Coil_{idx}", (0, oy, 0.352), (0.22, 0.042, 0.008), wire_mat, parent=root)

    # Front: Drehregler + Abbruchknopf + Hebel im Führungsschlitz
    kit.add_cyl(f"{name}_Dial", (-0.10, 0.138, 0.11), 0.036, 0.028, dark, rot=(pi / 2, 0, 0), segs=24, parent=root)
    kit.add_cyl(f"{name}_DialRing", (-0.10, 0.136, 0.11), 0.041, 0.014, m["chrome"], rot=(pi / 2, 0, 0), segs=24, parent=root)
    kit.add_cyl(f"{name}_CancelBtn", (-0.10, 0.140, 0.19), 0.016, 0.022, m["chrome"], rot=(pi / 2, 0, 0), segs=18, parent=root)
    kit.add_box(f"{name}_LeverTrack", (0.11, 0.136, 0.21), (0.024, 0.014, 0.19), dark, parent=root)
    lever = kit.add_box(f"{name}_Lever", (0.11, 0.155, 0.28), (0.075, 0.048, 0.032), dark, bevel=0.01, parent=root)

    return {"root": root, "lever": lever, "toasts": toasts, "wire_mat": wire_mat}


def add_ls_breaker(name: str, loc, m: dict, parent=None):
    """Detailreicher DIN-Sicherungsautomat (B16): Stufengehäuse, Klemmen, B16-Schild, Statusfenster, Kipphebel."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    case_mat = kit.make_mat(f"{name}_Case", (0.90, 0.91, 0.89), 0.04, 0.24)
    dark = kit.make_mat(f"{name}_Dark", (0.05, 0.06, 0.08), 0.10, 0.38)
    win_mat = kit.make_mat(f"{name}_Win", (0.95, 0.16, 0.10), 0.0, 0.2, emission=1.6)
    lever_mat = kit.make_mat(f"{name}_LeverMat", (0.88, 0.18, 0.12), 0.08, 0.28)

    # Hutschienen-Kasten & gestufte Front (typisches LS-Schalter-Profil)
    kit.add_box(f"{name}_Back", (0, 0.02, 0), (0.24, 0.08, 0.36), case_mat, bevel=0.01, parent=root)
    kit.add_box(f"{name}_FrontStep", (0, 0.075, 0), (0.24, 0.05, 0.20), case_mat, bevel=0.01, parent=root)
    # Klemmschrauben oben & unten
    for sz in (-0.145, 0.145):
        kit.add_cyl(f"{name}_Term_{sz:+.2f}", (0, 0.05, sz), 0.032, 0.04, m["brass"], rot=(pi / 2, 0, 0), segs=18, parent=root)
    # Typenstreifen & Statusfenster (Rot = EIN, Grün = AUS)
    kit.add_box(f"{name}_Stripe", (0, 0.102, 0.068), (0.18, 0.008, 0.022), dark, parent=root)
    kit.add_box(f"{name}_Window", (0, 0.103, 0.025), (0.085, 0.008, 0.032), win_mat, parent=root)

    # Ergonomischer Kipphebel mit Drehpunkt
    pivot = bpy.data.objects.new(f"{name}_Pivot", None)
    pivot.location = (0, 0.095, -0.045)
    bpy.context.collection.objects.link(pivot)
    pivot.parent = root
    kit.add_box(f"{name}_LeverArm", (0, 0.032, 0), (0.14, 0.065, 0.028), lever_mat, bevel=0.006, parent=pivot)
    kit.add_box(f"{name}_LeverTip", (0, 0.066, 0), (0.145, 0.026, 0.040), lever_mat, bevel=0.008, parent=pivot)

    return {"root": root, "pivot": pivot, "win_mat": win_mat}


def add_flow_pulses(name: str, pts: list[tuple[float, float, float]], mat, count: int = 10, radius: float = 0.016, parent=None):
    """Erstellt leuchtende Strom-Kugeln entlang eines 3D-Pfades, die animiert fließen."""
    objs = []
    for i in range(count):
        obj = kit.add_sphere(f"{name}_{i}", pts[0], radius, mat, segs=10, rings=8, parent=parent)
        objs.append(obj)
    return {"pts": pts, "objs": objs}


def animate_flow_pulses(pulses: dict, f: int, speed: float = 0.018, scale: float = 1.0):
    pts = pulses["pts"]
    objs = pulses["objs"]
    n = len(objs)
    for i, obj in enumerate(objs):
        u = (f * speed + i / n) % 1.0
        pos, _ = kit.eval_curve(pts, u)
        obj.location = pos
        edge = min(u * 6.0, (1.0 - u) * 6.0, 1.0)
        s = max(0.001, scale * edge)
        obj.scale = (s, s, s)


def add_curved_pawl(name: str, loc, mat, pin_mat, parent=None):
    """Echte gebogene Haken-Sperrklinke mit Drehlager-Bolzen (extrudiertes 2D-Profil)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    # Gebogene Sperrklinken-Silhouette (Y, Z) relativ zum Drehpunkt (0, 0)
    pts_yz = [
        (0.012, 0.012),
        (-0.024, 0.014),
        (-0.056, 0.004),
        (-0.068, -0.020),  # Haken-Spitze greift ins Zahnrad
        (-0.048, -0.016),
        (-0.042, -0.004),
        (-0.012, -0.010),
        (0.012, -0.008),
    ]
    kit.add_extruded_profile(f"{name}_Body", pts_yz, 0.016, 0.0, mat, bevel=0.0022, smooth_angles=True, parent=root)
    kit.add_cyl(f"{name}_Pin", (0.0, 0.0, 0.0), 0.0085, 0.024, pin_mat, rot=(0, pi / 2, 0), segs=24, parent=root)
    return root


def add_contoured_lever(name: str, loc, mat, tooth_mat, pin_mat, parent=None):
    """Konturierter Kipphebel mit Lager-Auge und keilförmiger Sperrnase."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    pts_yz = [
        (-0.010, -0.009),
        (0.026, -0.008),
        (0.058, -0.004),
        (0.064, 0.010),
        (0.042, 0.012),
        (0.014, 0.008),
        (-0.010, 0.009),
    ]
    kit.add_extruded_profile(f"{name}_Arm", pts_yz, 0.015, 0.0, mat, bevel=0.002, smooth_angles=True, parent=root)
    # Eingriffsnase (keilförmig)
    nose_yz = [(0.042, 0.008), (0.058, 0.008), (0.055, 0.030), (0.044, 0.028)]
    kit.add_extruded_profile(f"{name}_Tooth", nose_yz, 0.014, 0.0, tooth_mat, bevel=0.0015, smooth_angles=False, parent=root)
    kit.add_cyl(f"{name}_Pivot", (0.0, 0.0, 0.0), 0.008, 0.024, pin_mat, rot=(0, pi / 2, 0), segs=22, parent=root)
    return root


def add_hex_bolt(name: str, loc, radius: float, mat, rot=(0, pi / 2, 0), parent=None):
    """Präzise Zylinderkopfschraube mit Innensechskant für Gehäuse & Halter."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent
    dark = kit.make_mat(f"{name}_Hex", (0.03, 0.035, 0.045), 0.7, 0.5)
    kit.add_cyl(f"{name}_Head", (0, 0, 0), radius, radius * 0.85, mat, segs=24, parent=root)
    kit.add_cyl(f"{name}_Socket", (0, 0, radius * 0.30), radius * 0.52, radius * 0.35, dark, segs=6, parent=root)
    return root


def add_ergo_buckle(name: str, loc, rot, m: dict, parent=None):
    """Konturiertes Auto-Gurtschloss mit rotem PRESS-Taster und Metall-Steckzunge."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    red = kit.make_mat(f"{name}_RedBtn", (0.86, 0.11, 0.10), 0.08, 0.22)
    pts_yz = [(-0.022, -0.055), (0.022, -0.055), (0.024, 0.042), (0.016, 0.052), (-0.016, 0.052), (-0.024, 0.042)]
    kit.add_extruded_profile(f"{name}_Body", pts_yz, 0.072, 0.0, m["dark"], bevel=0.006, smooth_angles=True, parent=root)
    kit.add_box(f"{name}_Btn", (0.0, 0.014, 0.038), (0.046, 0.022, 0.028), red, bevel=0.004, parent=root)
    kit.add_box(f"{name}_SlotRim", (0.0, 0.0, 0.053), (0.056, 0.014, 0.008), m["steel"], bevel=0.002, parent=root)
    # Steckzunge mit Gurtöse
    kit.add_box(f"{name}_Tongue", (0.0, 0.002, 0.078), (0.044, 0.006, 0.048), m["chrome"], bevel=0.002, parent=root)
    kit.add_box(f"{name}_TongueGrip", (0.0, 0.002, 0.106), (0.068, 0.014, 0.028), m["dark"], bevel=0.005, parent=root)
    return root
