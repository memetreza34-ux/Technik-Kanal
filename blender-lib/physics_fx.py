"""Wiederverwendbare 3D-Physik- & Visualisierungs-Bausteine für Wisonaut (Blender 5.2).

Deckt alle unsichtbaren & komplexen Phänomene realistisch und animierbar ab:
- Wasser- & Flüssigkeitsströme (IOR 1.333, Wellen-Normalmap, Tropfen/Blasen, Kalt->Warm)
- Elektro- & Elektronenströme (Gleichstrom DC & Wechselstrom AC mit Drift/Oszillation)
- 3D-Magnetfeldlinien (Dipol-Bögen mit laufenden Feld-Impulsen)
- Atome (Cluster aus Protonen + Neutronen im Kern + 3D-Elektronen-Orbitale)
- Wärme-, Gas- & Luftströmungen mit Farbverlauf (Blau -> Orange/Rot)
"""

from math import acos, cos, pi, sin, sqrt
import bpy
from mathutils import Vector

import kit


# ---------------------------------------------------------------------------
# 1. Wasser- & Flüssigkeitsstrom (Rohr, Tropfen, Blasen, Wellen-Shader)
# ---------------------------------------------------------------------------

def make_water_mat(name: str = "RealWater", color=(0.14, 0.62, 0.96), emission: float = 0.25):
    """Realistisches, leicht leuchtendes Wasser-Material mit animierbarer Wellen-Normalmap."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.85
    bsdf.inputs["Alpha"].default_value = 0.78
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "WaterMapping"
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_water_stream(
    name: str,
    pts: list[tuple[float, float, float]],
    radius: float = 0.045,
    bubble_count: int = 32,
    glass_pipe: bool = True,
    parent=None,
) -> dict:
    """Erstellt einen realistischen Wasserstrom mit Glasrohr-Mantel, Wellen-Kern und 3D-Blasen."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    # Glatte Catmull-Rom-Stützpunkte, damit Glasrohr, Wasserkern und Blasen exakt derselben Kurve folgen
    dense_pts = []
    n_p = len(pts)
    if n_p >= 2:
        for i in range(n_p - 1):
            p0 = Vector(pts[max(0, i - 1)])
            p1 = Vector(pts[i])
            p2 = Vector(pts[i + 1])
            p3 = Vector(pts[min(n_p - 1, i + 2)])
            for s_i in range(8):
                t = s_i / 8.0
                t2, t3 = t * t, t * t * t
                p = 0.5 * (
                    (2.0 * p1)
                    + (-p0 + p2) * t
                    + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                    + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
                )
                dense_pts.append((p.x, p.y, p.z))
        dense_pts.append(pts[-1])
    else:
        dense_pts = list(pts)

    water_mat = make_water_mat(f"{name}_Water")
    bubble_mat = kit.make_mat(f"{name}_Bubble", (0.72, 0.94, 1.0), metallic=0.0, roughness=0.08, emission=1.4, alpha=0.82)
    core = kit.add_curve_tube(f"{name}_Core", dense_pts, radius * 0.82, water_mat, res=12, parent=root)

    pipe = None
    if glass_pipe:
        glass_mat = kit.make_mat(f"{name}_Glass", (0.78, 0.92, 1.0), metallic=0.05, roughness=0.06, alpha=0.22)
        pipe = kit.add_curve_tube(f"{name}_Pipe", dense_pts, radius, glass_mat, res=12, parent=root)

    bubbles = []
    for i in range(bubble_count):
        r_b = radius * (0.12 + (i % 4) * 0.04)
        obj = kit.add_sphere(f"{name}_Bbl_{i:02d}", dense_pts[0], r_b, bubble_mat, segs=12, rings=8, parent=root)
        ang = i * 2.39996
        off_r = radius * 0.28 * ((i % 5) / 4.0)
        bubbles.append((obj, i / max(1, bubble_count), ang, off_r))

    return {"root": root, "core": core, "pipe": pipe, "water_mat": water_mat, "pts": dense_pts, "bubbles": bubbles}


def animate_water_stream(stream: dict, f: int, speed: float = 0.016):
    """Bewegt Wasser-Normalmap und 3D-Blasen/Tropfen mit leichter organischer Turbulenz entlang der Bahn."""
    mp = stream["water_mat"].node_tree.nodes.get("WaterMapping")
    if mp:
        mp.inputs["Location"].default_value[0] = -f * speed * 1.8
    pts = stream["pts"]
    for idx, (obj, phase, ang, off_r) in enumerate(stream["bubbles"]):
        u = (phase + f * speed) % 1.0
        pos, _ = kit.eval_curve(pts, u)
        jitter = Vector((
            off_r * cos(ang + f * 0.08),
            off_r * sin(ang + f * 0.08),
            off_r * 0.6 * sin(ang * 1.3 + f * 0.06),
        ))
        obj.location = pos + jitter
        edge = min(u * 8.0, (1.0 - u) * 8.0, 1.0)
        s = max(0.001, edge)
        obj.scale = (s, s, s)


# ---------------------------------------------------------------------------
# 2. Elektro- / Elektronenstrom (DC & AC) + 3D-Magnetfeldlinien
# ---------------------------------------------------------------------------

def add_electron_stream(
    name: str,
    pts: list[tuple[float, float, float]],
    wire_radius: float = 0.032,
    count: int = 24,
    color=(0.12, 0.86, 1.0),
    parent=None,
) -> dict:
    """Halbtransparenter Kupfer-/Glasleiter mit einzeln sichtbaren, leuchtenden 3D-Elektronen."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    copper_shell = kit.make_mat(f"{name}_WireShell", (0.78, 0.38, 0.16), metallic=0.88, roughness=0.22, alpha=0.34)
    electron_mat = kit.make_mat(f"{name}_Electron", color, metallic=0.0, roughness=0.12, emission=4.2)

    kit.add_curve_tube(f"{name}_Wire", pts, wire_radius, copper_shell, res=18, parent=root)
    electrons = []
    for i in range(count):
        obj = kit.add_sphere(f"{name}_e_{i:02d}", pts[0], wire_radius * 0.34, electron_mat, segs=12, rings=8, parent=root)
        ang = i * 2.39996
        electrons.append((obj, i / max(1, count), ang, wire_radius * 0.42))

    return {"root": root, "pts": pts, "electrons": electrons, "mat": electron_mat}


def animate_electron_stream(stream: dict, f: int, speed: float = 0.014, ac: bool = False, ac_freq: float = 0.18, ac_amp: float = 0.04):
    """Animiert Gleichstrom (DC, fließend) oder Wechselstrom (AC, synchrones Hin-und-Her-Schwingen)."""
    pts = stream["pts"]
    for obj, phase, ang, off_r in stream["electrons"]:
        if ac:
            u = (phase + ac_amp * sin(f * ac_freq)) % 1.0
        else:
            u = (phase + f * speed) % 1.0
        pos, _ = kit.eval_curve(pts, u)
        spiral = Vector((
            off_r * cos(ang + f * 0.12),
            off_r * sin(ang + f * 0.12),
            off_r * 0.5 * cos(ang - f * 0.10),
        ))
        obj.location = pos + spiral
        edge = min(u * 10.0, (1.0 - u) * 10.0, 1.0)
        s = max(0.001, edge)
        obj.scale = (s, s, s)


def add_magnetic_field(
    name: str,
    center=(0.0, 0.0, 0.0),
    length: float = 0.45,
    radius: float = 0.24,
    loops: int = 6,
    color=(0.10, 0.85, 1.0),
    parent=None,
) -> dict:
    """Erstellt symmetrische 3D-Dipol-Magnetfeldlinien rund um eine Spule oder einen Magneten."""
    root = bpy.data.objects.new(name, None)
    root.location = center
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    line_mat = kit.make_flow_mat(f"{name}_FieldFlow", (0.04, 0.22, 0.45), color, scale=8.0, emission=3.0)
    curves = []
    for k in range(loops):
        phi = (2.0 * pi * k) / max(1, loops)
        pts = []
        for s_i in range(17):
            t = s_i / 16.0  # 0 -> 1 von Nordpol zu Südpol außen herum
            theta = pi * t
            z = (length * 0.52) * cos(theta)
            r_loop = radius * (sin(theta) ** 1.35) + 0.015
            pts.append((r_loop * cos(phi), r_loop * sin(phi), z))
        c_obj = kit.add_curve_tube(f"{name}_Loop_{k}", pts, 0.006, line_mat, res=16, parent=root)
        curves.append(c_obj)

    return {"root": root, "curves": curves, "mat": line_mat}


# ---------------------------------------------------------------------------
# 3. Atom-Modell (Protonen, Neutronen im Kern + 3D-Elektronen-Orbitale)
# ---------------------------------------------------------------------------

def add_atom(
    name: str,
    loc=(0.0, 0.0, 0.0),
    protons: int = 6,
    neutrons: int = 6,
    electrons: int = 6,
    scale: float = 1.0,
    parent=None,
) -> dict:
    """Detailreiches 3D-Atom: gepackter Kern aus roten Protonen & blaugrauen Neutronen + 3D-Orbitale."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.scale = (scale, scale, scale)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    proton_mat = kit.make_mat(f"{name}_Proton", (0.95, 0.16, 0.14), metallic=0.25, roughness=0.22, emission=0.85)
    neutron_mat = kit.make_mat(f"{name}_Neutron", (0.28, 0.44, 0.68), metallic=0.35, roughness=0.28, emission=0.30)
    electron_mat = kit.make_mat(f"{name}_Electron", (0.12, 0.92, 1.0), metallic=0.0, roughness=0.12, emission=4.5)
    orbit_mat = kit.make_mat(f"{name}_Orbit", (0.32, 0.72, 0.95), metallic=0.0, roughness=0.25, emission=1.2, alpha=0.45)

    nucleus = bpy.data.objects.new(f"{name}_Nucleus", None)
    bpy.context.collection.objects.link(nucleus)
    nucleus.parent = root

    total_nuc = protons + neutrons
    nuc_r = 0.042
    nucleons = []
    # Fibonacci-Kugelpackung für realistischen Atomkern ohne Überlappungs-Chaos
    golden = pi * (3.0 - sqrt(5.0))
    for i in range(total_nuc):
        layer_r = 0.0 if i == 0 else nuc_r * (1.28 if i < 13 else 2.25)
        y_u = 1.0 - (2.0 * (i + 0.5) / max(1, total_nuc))
        rad_u = sqrt(max(0.0, 1.0 - y_u * y_u))
        ang = golden * i
        pos = Vector((rad_u * cos(ang) * layer_r, rad_u * sin(ang) * layer_r, y_u * layer_r))
        is_p = (i % 2 == 0 and (i // 2) < protons) or ((i // 2) >= neutrons)
        mat_n = proton_mat if is_p else neutron_mat
        obj = kit.add_sphere(f"{name}_Nuc_{i:02d}", pos, nuc_r, mat_n, segs=18, rings=12, parent=nucleus)
        nucleons.append((obj, pos, i))

    # 3D-Elektronen-Orbitale (3 geneigte Schalen-Ringe + umlaufende Elektronen)
    orbits = []
    orbit_tilts = [(0.55, 0.25, 0.0), (-0.65, 0.45, 1.05), (0.20, -0.75, 2.10)]
    for e_i in range(electrons):
        shell = 0 if e_i < 2 else 1
        r_orb = 0.22 if shell == 0 else 0.34
        tilt = orbit_tilts[e_i % len(orbit_tilts)]

        o_root = bpy.data.objects.new(f"{name}_Orbit_{e_i}", None)
        o_root.rotation_euler = tilt
        bpy.context.collection.objects.link(o_root)
        o_root.parent = root

        # Sichtbarer feiner Orbital-Ring (nur je eindeutiger Schale+Neigung zeichnen)
        if e_i < len(orbit_tilts) or (shell == 1 and e_i < 2 + len(orbit_tilts)):
            kit.add_torus(f"{name}_Ring_{e_i}", (0, 0, 0), r_orb, 0.004, orbit_mat, parent=o_root)

        e_obj = kit.add_sphere(f"{name}_Elec_{e_i}", (r_orb, 0, 0), 0.022, electron_mat, segs=16, rings=10, parent=o_root)
        orbits.append((e_obj, r_orb, (2.0 * pi * e_i) / max(1, electrons), 0.11 if shell == 0 else 0.075))

    return {"root": root, "nucleus": nucleus, "nucleons": nucleons, "orbits": orbits}


def animate_atom(atom: dict, f: int, speed: float = 1.0):
    """Lässt Protonen/Neutronen im Kern minimal schwingen und Elektronen sauber auf 3D-Orbits kreisen."""
    atom["nucleus"].rotation_euler = (f * 0.008 * speed, f * 0.011 * speed, f * 0.006 * speed)
    for obj, base_p, idx in atom["nucleons"]:
        vib = 0.004 * sin(f * 0.35 * speed + idx * 1.7)
        obj.location = base_p * (1.0 + vib * 4.0)
    for e_obj, r_orb, phase, omega in atom["orbits"]:
        ang = phase + f * omega * speed
        e_obj.location = (r_orb * cos(ang), r_orb * sin(ang), 0.0)


# ---------------------------------------------------------------------------
# 4. Wärme-, Gas- & Luftstrom (Kalt-Blau -> Warm-Orange Farbwechsel)
# ---------------------------------------------------------------------------

def add_thermal_airflow(
    name: str,
    pts: list[tuple[float, float, float]],
    count: int = 28,
    radius: float = 0.018,
    parent=None,
) -> dict:
    """Partikelstrom für Luft/Wärme mit fließendem Farbwechsel von Kalt-Blau zu Warm-Orange."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    particles = []
    for i in range(count):
        mat = kit.make_mat(f"{name}_Air_{i:02d}", (0.15, 0.65, 1.0), metallic=0.0, roughness=0.3, emission=2.6, alpha=0.80)
        obj = kit.add_sphere(f"{name}_P_{i:02d}", pts[0], radius * (0.75 + (i % 3) * 0.25), mat, segs=10, rings=8, parent=root)
        particles.append((obj, mat, i / max(1, count), i * 1.9))
    return {"root": root, "pts": pts, "particles": particles}


def animate_thermal_airflow(flow: dict, f: int, speed: float = 0.015, heat_at: float = 0.5):
    """Bewegt Luftpartikel entlang der Bahn und färbt sie ab `heat_at` (0..1) von Blau auf Orange um."""
    pts = flow["pts"]
    for obj, mat, phase, seed in flow["particles"]:
        u = (phase + f * speed) % 1.0
        pos, _ = kit.eval_curve(pts, u)
        swirl = Vector((0.025 * sin(f * 0.08 + seed), 0.025 * cos(f * 0.07 + seed), 0.0))
        obj.location = pos + swirl
        warm = kit.smoothstep(heat_at - 0.14, heat_at + 0.14, u)
        col = (
            0.12 + (1.0 - 0.12) * warm,
            0.68 + (0.42 - 0.68) * warm,
            1.0 + (0.08 - 1.0) * warm,
        )
        kit.set_emission(mat, 2.4 + 1.0 * warm, col)
        edge = min(u * 7.0, (1.0 - u) * 7.0, 1.0)
        s = max(0.001, edge)
        obj.scale = (s, s, s)
