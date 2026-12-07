"""3D-Szene für den 30-Sekunden-Short: Wasserkocher (Bimetall-Abschaltung).

Aufruf:
  blender --background --python scene.py -- --draft --test --out /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/test_stills
  blender --background --python scene.py -- --draft --out /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/frames_draft
  blender --background --python scene.py -- --out /Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/frames_final
"""

import json
import os
import sys
from math import cos, pi, radians, sin

import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit  # noqa: E402

FPS = 30
TOTAL_FRAMES = 750  # 25.0 s (Voiceover 23.43 s + 1.57 s Ausklang)
CAPTIONS_PATH = "/Volumes/Mac-Projekte/Home/Technik/produktion/wasserkocher/30-sekunden/audio/captions.json"


def parse_cli():
    argv = sys.argv
    draft = "--draft" in argv
    test = "--test" in argv
    out_dir = "/Volumes/T7/Technik-Ausgaben/wasserkocher-bimetall/frames_draft"
    if "--out" in argv:
        idx = argv.index("--out")
        if idx + 1 < len(argv):
            out_dir = argv[idx + 1]
    return draft, test, out_dir


def load_timings():
    with open(CAPTIONS_PATH, "r", encoding="utf-8") as fh:
        words = json.load(fh)

    def find_word(substr, min_ms=0):
        low = substr.lower()
        for w in words:
            if w["startMs"] >= min_ms and low in w["text"].strip().lower():
                return w["startMs"] / 1000.0
        raise RuntimeError(f"Wort nicht gefunden: {substr}")

    return {
        "s1_start": find_word("warum"),            # 0.19 s
        "s2_start": find_word("sobald"),           # 3.56 s
        "s2_switch": find_word("springt"),         # 4.85 s
        "s3_start": find_word("im", 6000),         # 6.48 s
        "s3_dampf": find_word("dampf", 8000),      # 8.71 s
        "s4_start": find_word("dort"),             # 9.80 s
        "s4_bimetall": find_word("bimetall"),      # 10.91 s
        "s5_start": find_word("bei", 13000),       # 13.48 s
        "s5_dehnt": find_word("dehnt"),            # 14.04 s
        "s6_start": find_word("die", 16200),       # 16.36 s
        "s6_woelbt": find_word("wölbt"),           # 16.95 s
        "s6_schnappt": find_word("schnappt"),      # 17.85 s
        "s6_oeffnet": find_word("öffnet"),         # 18.41 s
        "s7_start": find_word("so", 20000),        # 20.28 s
    }


def set_emission(mat, strength: float, color=None):
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Strength"].default_value = strength
        if color is not None:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)


def set_alpha(mat, alpha: float):
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Alpha"].default_value = alpha


def create_strip_mesh(name: str, mat, n_x: int = 24, width: float = 0.28, depth: float = 0.11, thickness: float = 0.018):
    """Erstellt ein glattes, zusammenhängendes 3D-Metallband (direkt über Vertices biegbar)."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    verts = []
    faces = []
    for i in range(n_x + 1):
        u = i / n_x - 0.5  # -0.5 .. +0.5
        x = u * width
        # 4 Eckpunkte pro Querschnitt: (bottom-front, bottom-back, top-back, top-front)
        verts.append((x, -depth * 0.5, 0.0))
        verts.append((x, depth * 0.5, 0.0))
        verts.append((x, depth * 0.5, thickness))
        verts.append((x, -depth * 0.5, thickness))
    for i in range(n_x):
        a = i * 4
        b = (i + 1) * 4
        faces.append((a + 0, b + 0, b + 1, a + 1))  # unten
        faces.append((a + 2, b + 2, b + 3, a + 3))  # oben
        faces.append((a + 0, a + 3, b + 3, b + 0))  # hinten (-Y)
        faces.append((a + 1, b + 1, b + 2, a + 2))  # vorne (+Y)
    # Endkappen
    faces.append((0, 1, 2, 3))
    last = n_x * 4
    faces.append((last + 0, last + 3, last + 2, last + 1))

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def update_bimetal_mesh(obj, n_x: int, center_x: float, center_z: float, width: float, depth: float, z_lo: float, z_hi: float, arch: float):
    """Verformt das zusammenhängende Metallband physikalisch sauber entlang einer Parabel."""
    verts = obj.data.vertices
    for i in range(n_x + 1):
        u = i / n_x - 0.5  # -0.5 .. +0.5
        x = center_x + u * width
        dz = arch * (1.0 - 4.0 * u * u)
        # Normale zur Kurve (leicht geneigt) für saubere Dicke ohne Quetschung
        slope = -8.0 * arch * u / max(1e-4, width)
        inv_len = 1.0 / (1.0 + slope * slope) ** 0.5
        nx, nz = -slope * inv_len, inv_len

        base = i * 4
        verts[base + 0].co = (x + nx * z_lo, -depth * 0.5, center_z + dz + nz * z_lo)
        verts[base + 1].co = (x + nx * z_lo, depth * 0.5, center_z + dz + nz * z_lo)
        verts[base + 2].co = (x + nx * z_hi, depth * 0.5, center_z + dz + nz * z_hi)
        verts[base + 3].co = (x + nx * z_hi, -depth * 0.5, center_z + dz + nz * z_hi)
    obj.data.update()


def build_kitchen(mats):
    root = bpy.data.objects.new("Kitchen", None)
    bpy.context.collection.objects.link(root)

    # Warme dunkle Nussbaum-Arbeitsplatte (z = 0 ist Oberfläche)
    kit.add_box("Countertop", (0.0, 0.0, -0.14), (10.0, 4.6, 0.28), mats["walnut"], bevel=0.025, parent=root)
    kit.add_box("CabinetFront", (0.0, 2.15, -0.85), (10.0, 0.2, 1.2), mats["cabinet"], parent=root)

    # Stimmungsvolle dunkle Schiefer-Küchenfliesen (hoher Kontrast zu Glas, Dampf & Cyan-Strom!)
    kit.add_box("BacksplashBase", (0.0, -1.72, 2.2), (10.0, 0.08, 4.8), mats["grout"], parent=root)
    tile_w, tile_h = 0.76, 0.36
    for row in range(11):
        z = 0.20 + row * (tile_h + 0.022)
        offset = (tile_w * 0.5) if (row % 2 == 1) else 0.0
        for col in range(-6, 7):
            x = col * (tile_w + 0.022) + offset
            kit.add_box(
                f"Tile_{row}_{col}",
                (x, -1.67, z),
                (tile_w, 0.03, tile_h),
                mats["tile"],
                bevel=0.008,
                parent=root,
            )

    # Warm beleuchtete Unterbau-Lichtleiste + Holzregal im Hintergrund
    kit.add_box("WallShelf", (-0.4, -1.36, 3.05), (5.4, 0.52, 0.09), mats["walnut"], bevel=0.015, parent=root)
    kit.add_box("UnderShelfLED", (-0.4, -1.32, 2.99), (4.6, 0.05, 0.02), mats["warm_strip"], parent=root)
    kit.add_cyl("Jar1", (-1.55, -1.32, 3.34), 0.16, 0.48, mats["ceramic_sage"], segs=24, parent=root)
    kit.add_cyl("Jar1Lid", (-1.55, -1.32, 3.60), 0.17, 0.06, mats["walnut"], segs=24, parent=root)
    kit.add_cyl("Jar2", (-1.05, -1.32, 3.28), 0.13, 0.36, mats["ceramic_cream"], segs=24, parent=root)
    kit.add_cyl("Jar2Lid", (-1.05, -1.32, 3.48), 0.14, 0.05, mats["walnut"], segs=24, parent=root)

    # Keramiktasse rechts im Bild (-X, da Kamera bei +Y Richtung -Y blickt)
    mug = bpy.data.objects.new("TeaMug", None)
    mug.location = (-1.38, -0.35, 0.0)
    bpy.context.collection.objects.link(mug)
    mug.parent = root
    kit.add_cyl("MugBody", (0, 0, 0.26), 0.23, 0.52, mats["ceramic_sage"], segs=32, parent=mug)
    kit.add_cyl("MugRim", (0, 0, 0.52), 0.23, 0.028, mats["ceramic_cream"], segs=32, parent=mug)
    kit.add_cyl("MugTea", (0, 0, 0.47), 0.20, 0.02, mats["tea"], segs=24, parent=mug)
    kit.add_torus("MugHandle", (-0.23, 0, 0.27), 0.125, 0.030, mats["ceramic_sage"], rot=(pi / 2, 0, 0), parent=mug)

    return root


def build_kettle(mats):
    objs = {}
    root = bpy.data.objects.new("Kettle", None)
    bpy.context.collection.objects.link(root)

    # --- Sockel (Base) z = 0.0 .. 0.30 ---
    kit.add_cyl("BaseLower", (0, 0, 0.08), 0.80, 0.16, mats["anthracite"], segs=48, parent=root)
    kit.add_cyl("BaseRing", (0, 0, 0.18), 0.78, 0.035, mats["chrome"], segs=48, parent=root)
    kit.add_cyl("BaseUpper", (0, 0, 0.25), 0.76, 0.12, mats["anthracite"], segs=48, parent=root)

    # Netzkabel hinten raus
    for i in range(6):
        kit.add_cyl(
            f"CableSeg_{i}",
            (-0.55 - i * 0.22, -0.62 - i * 0.14, 0.045),
            0.030,
            0.27,
            mats["dark_rubber"],
            rot=(0, pi / 2, 0.55),
            segs=16,
            parent=root,
        )

    # --- Kanne: Edelstahl-Unterteil, Glas-Zylinder, Edelstahl-Oberteil, Deckel ---
    kit.add_cyl("BodySteelBottom", (0, 0, 0.43), 0.72, 0.24, mats["brushed_steel"], segs=48, parent=root)
    kit.add_cyl("BodyGlass", (0, 0, 1.24), 0.69, 1.38, mats["glass"], segs=48, parent=root)
    kit.add_cyl("BodySteelTop", (0, 0, 1.98), 0.68, 0.14, mats["brushed_steel"], segs=48, parent=root)
    kit.add_cyl("Lid", (0, 0, 2.09), 0.65, 0.10, mats["anthracite"], segs=48, parent=root)
    kit.add_cyl("LidButton", (0, 0, 2.16), 0.16, 0.05, mats["chrome"], segs=32, parent=root)
    kit.add_box("Spout", (-0.70, 0.0, 1.92), (0.24, 0.18, 0.22), mats["brushed_steel"], bevel=0.02, rot=(0, -0.35, 0), parent=root)

    # --- Wasser & Heizspirale ---
    objs["water"] = kit.add_cyl("Water", (0, 0, 1.12), 0.64, 1.08, mats["water"], segs=40, parent=root)
    objs["water_surface"] = kit.add_cyl("WaterSurface", (0, 0, 1.66), 0.64, 0.018, mats["water_foam"], segs=40, parent=root)
    objs["heater"] = kit.add_torus("HeaterCoil", (0, 0, 0.56), 0.44, 0.048, mats["heater"], parent=root)
    objs["heater_inner"] = kit.add_torus("HeaterCoilInner", (0, 0, 0.56), 0.24, 0.038, mats["heater"], parent=root)

    # 34 animierte Kochblasen im Wasser
    bubbles = []
    for i in range(34):
        ang = i * 2.39996
        rad = 0.08 + (i % 7) * 0.075
        bx = cos(ang) * rad
        by = sin(ang) * rad
        br = 0.020 + (i % 4) * 0.010
        b = kit.add_sphere(f"Bubble_{i}", (bx, by, 0.62), br, mats["bubble"], segs=12, rings=8, parent=root)
        bubbles.append((b, bx, by, br, i))
    objs["bubbles"] = bubbles

    # --- Griff + Dampfkanal (+X Seite = links im Bild) ---
    kit.add_box("HandleTopBridge", (0.86, -0.04, 1.90), (0.50, 0.16, 0.16), mats["anthracite"], bevel=0.025, parent=root)
    kit.add_box("HandleSpineBack", (1.10, -0.10, 1.16), (0.24, 0.08, 1.56), mats["anthracite"], bevel=0.02, parent=root)
    kit.add_box("HandleSideOuter", (1.22, 0.0, 1.24), (0.05, 0.22, 1.38), mats["anthracite"], bevel=0.012, parent=root)

    # Abnehmbare vordere Griff- & Schaltfach-Abdeckung (gleitet ab Szene 3 sauber weg)
    cover_root = bpy.data.objects.new("HandleCoverRoot", None)
    cover_root.location = (0, 0, 0)
    bpy.context.collection.objects.link(cover_root)
    cover_root.parent = root
    kit.add_box("HandleFrontCover", (1.06, 0.09, 1.22), (0.34, 0.06, 1.50), mats["anthracite_cover"], bevel=0.02, parent=cover_root)
    kit.add_box("ChamberFrontCover", (0.94, 0.15, 0.36), (0.62, 0.06, 0.48), mats["anthracite_cover"], bevel=0.02, parent=cover_root)
    objs["cover_root"] = cover_root

    # Innerer Dampfkanal (halb-offenes Rohr)
    kit.add_cyl("SteamPipeTop", (0.82, -0.02, 1.88), 0.052, 0.42, mats["channel_glass"], rot=(0, pi / 2, 0), segs=20, parent=root)
    kit.add_cyl("SteamPipeVert", (0.98, -0.02, 1.24), 0.052, 1.30, mats["channel_glass"], segs=20, parent=root)
    kit.add_torus("SteamIntakeRing", (0.66, -0.02, 1.88), 0.064, 0.015, mats["orange_glow"], rot=(0, pi / 2, 0), parent=root)

    # 36 feine, glühende Dampfpartikel entlang des Kanals
    steam_particles = []
    for i in range(36):
        r = 0.016 + (i % 3) * 0.006
        sp = kit.add_sphere(f"Steam_{i}", (0.98, 0.0, 1.88), r, mats["steam"], segs=12, rings=8, parent=root)
        steam_particles.append((sp, i))
    objs["steam_particles"] = steam_particles

    # 3D-Richtungspfeil im Dampfkanal (zeigt nach unten)
    objs["steam_arrow"] = kit.add_arrow("SteamArrow", (0.98, 0.09, 1.55), 0.28, 0.015, mats["orange_glow"], rot=(pi, 0, 0), parent=root)

    # --- Schaltfach im unteren Griff / Sockel ---
    kit.add_box("ChamberBack", (0.94, -0.14, 0.37), (0.60, 0.04, 0.48), mats["chamber_dark"], bevel=0.01, parent=root)
    kit.add_box("ChamberFloor", (0.94, 0.0, 0.14), (0.60, 0.28, 0.04), mats["chamber_dark"], bevel=0.01, parent=root)
    kit.add_box("ChamberTopWall", (0.82, 0.0, 0.60), (0.28, 0.24, 0.03), mats["chamber_dark"], bevel=0.008, parent=root)

    # --- Bimetall-Scheibe als ZUSAMMENHÄNGENDES 2-Schichten-Metallband! ---
    # Zentriert bei x = 0.98, z = 0.48 direkt unter dem Dampfkanal, passt komplett ins Schaltfach!
    kit.add_box("BimetalMountL", (0.81, 0.0, 0.465), (0.038, 0.13, 0.065), mats["dark_rubber"], bevel=0.006, parent=root)
    kit.add_box("BimetalMountR", (1.15, 0.0, 0.465), (0.038, 0.13, 0.065), mats["dark_rubber"], bevel=0.006, parent=root)

    objs["bimetal_brass"] = create_strip_mesh("BimetalBrass", mats["brass_heat"], n_x=24, width=0.31, depth=0.10, thickness=0.022)
    objs["bimetal_steel"] = create_strip_mesh("BimetalSteel", mats["steel_cool"], n_x=24, width=0.31, depth=0.10, thickness=0.022)
    objs["bimetal_brass"].parent = root
    objs["bimetal_steel"].parent = root

    # Ausdehnungs-Pfeile an den Enden der oberen Messing-Schicht (Szene 5)
    objs["expand_arrow_l"] = kit.add_arrow("ExpandArrowL", (0.83, 0.08, 0.545), 0.12, 0.008, mats["orange_glow"], rot=(0, -pi / 2, 0), parent=root)
    objs["expand_arrow_r"] = kit.add_arrow("ExpandArrowR", (1.13, 0.08, 0.545), 0.12, 0.008, mats["orange_glow"], rot=(0, pi / 2, 0), parent=root)

    # --- Mechanischer Stößel (direkt zwischen Bimetall-Mitte und Kontaktarm!) ---
    objs["pin"] = kit.add_cyl("ActuatorPin", (0.94, 0.0, 0.37), 0.017, 0.17, mats["ceramic_cream"], segs=16, parent=root)

    # --- Kippschalter (außen links im Bild, +X = 1.24) ---
    switch_pivot = bpy.data.objects.new("SwitchPivot", None)
    switch_pivot.location = (1.20, 0.0, 0.50)
    bpy.context.collection.objects.link(switch_pivot)
    switch_pivot.parent = root
    kit.add_box("SwitchLever", (0.12, 0.0, 0.0), (0.24, 0.12, 0.058), mats["anthracite"], bevel=0.014, parent=switch_pivot)
    objs["switch_led"] = kit.add_box("SwitchLED", (0.19, 0.0, 0.027), (0.075, 0.08, 0.018), mats["switch_led"], bevel=0.004, parent=switch_pivot)
    objs["switch_pivot"] = switch_pivot

    # --- Elektrischer Schaltkontakt & Cyan-Strompfad ---
    # Fester unterer Kontakt (links im Schaltfach, x = 0.94)
    kit.add_box("FixedContactBase", (0.94, 0.0, 0.20), (0.12, 0.09, 0.042), mats["copper"], bevel=0.006, parent=root)
    kit.add_cyl("FixedContactPad", (0.94, 0.0, 0.23), 0.028, 0.022, mats["chrome"], segs=18, parent=root)

    # Beweglicher federnder Kontaktarm (Scharnier bei x = 0.72, z = 0.26)
    contact_pivot = bpy.data.objects.new("ContactPivot", None)
    contact_pivot.location = (0.72, 0.0, 0.26)
    bpy.context.collection.objects.link(contact_pivot)
    contact_pivot.parent = root
    kit.add_box("ContactArm", (0.12, 0.0, 0.0), (0.26, 0.068, 0.024), mats["copper"], bevel=0.004, parent=contact_pivot)
    kit.add_cyl("MovingContactPad", (0.22, 0.0, -0.014), 0.026, 0.022, mats["chrome"], segs=18, parent=contact_pivot)
    objs["contact_pivot"] = contact_pivot

    # Zuleitung (bleibt schwach cyan) + geschaltete Leitung zur Heizspirale (erlischt komplett beim Öffnen!)
    objs["wire_in"] = kit.add_box("WireIn", (1.10, 0.0, 0.20), (0.22, 0.026, 0.026), mats["current_supply"], bevel=0.004, parent=root)
    objs["wire_out_h"] = kit.add_box("WireOutH", (0.58, 0.0, 0.26), (0.28, 0.026, 0.026), mats["current_switched"], bevel=0.004, parent=root)
    objs["wire_out_v"] = kit.add_box("WireOutV", (0.44, 0.0, 0.40), (0.026, 0.026, 0.30), mats["current_switched"], bevel=0.004, parent=root)

    # Kurzer Schaltfunke beim Öffnen des Kontakts
    objs["sparks"] = kit.add_spark_burst("ContactSpark", (0.94, 0.04, 0.25), mats["spark"], count=12, radius=0.012, parent=root)

    return objs


def main():
    draft, test, out_dir = parse_cli()
    t_map = load_timings()

    width, height = (540, 960) if draft else (1080, 1920)
    samples = 4 if draft else 8
    scene = kit.setup_scene(
        theme="warm_workshop",
        width=width,
        height=height,
        fps=FPS,
        frames=TOTAL_FRAMES,
        samples=samples,
        exposure=-0.12,
        bloom=True,
    )

    # Stimmungsvolles, plastisches Küchenlicht: warmes Key + kühles Fenster-Fill + warmer Rim
    kit.add_light("KitchenKey", "AREA", (1.6, 2.9, 3.0), 210, (1.0, 0.86, 0.68), size=2.2, rot=(0.95, 0.15, 2.6))
    kit.add_light("WindowFill", "AREA", (-2.6, 2.1, 2.0), 115, (0.68, 0.84, 1.0), size=2.6, rot=(1.1, 0.0, -2.3))
    kit.add_light("BackRim", "AREA", (0.3, -1.1, 2.8), 110, (1.0, 0.76, 0.45), size=1.8, rot=(-0.85, 0.0, 0.2))
    kit.add_light("ChamberSpot", "POINT", (1.02, 0.65, 0.50), 14, (1.0, 0.94, 0.86))

    cam, target = kit.setup_camera(scene, lens=42.0, dof=True, fstop=3.4)

    mats = {
        "walnut": kit.make_mat("WalnutCounter", (0.17, 0.095, 0.048), 0.0, 0.38, bump_scale=24.0, bump_strength=0.04),
        "cabinet": kit.make_mat("Cabinet", (0.07, 0.085, 0.10), 0.05, 0.45),
        "tile": kit.make_mat("SlateTile", (0.14, 0.16, 0.19), 0.08, 0.28),
        "grout": kit.make_mat("TileGrout", (0.06, 0.07, 0.085), 0.0, 0.88),
        "warm_strip": kit.make_mat("WarmStrip", (1.0, 0.78, 0.48), 0.0, 0.2, emission=3.5),
        "ceramic_sage": kit.make_mat("CeramicSage", (0.16, 0.34, 0.30), 0.04, 0.20),
        "ceramic_cream": kit.make_mat("CeramicCream", (0.86, 0.82, 0.74), 0.02, 0.24),
        "tea": kit.make_mat("Tea", (0.28, 0.09, 0.02), 0.0, 0.08),
        "anthracite": kit.make_mat("Anthracite", (0.045, 0.052, 0.065), 0.18, 0.32),
        "anthracite_cover": kit.make_mat("AnthraciteCover", (0.055, 0.062, 0.075), 0.18, 0.30, alpha=1.0),
        "chamber_dark": kit.make_mat("ChamberDark", (0.028, 0.034, 0.045), 0.12, 0.48),
        "dark_rubber": kit.make_mat("DarkRubber", (0.02, 0.025, 0.03), 0.0, 0.72),
        "brushed_steel": kit.make_mat("BrushedSteel", (0.62, 0.67, 0.72), 0.92, 0.22, bump_scale=80.0, bump_strength=0.02),
        "chrome": kit.make_mat("Chrome", (0.88, 0.91, 0.94), 0.96, 0.14),
        "copper": kit.make_mat("Copper", (0.84, 0.38, 0.14), 0.92, 0.20),
        "glass": kit.make_mat("KettleGlass", (0.68, 0.86, 0.98), 0.04, 0.05, alpha=0.20),
        "channel_glass": kit.make_mat("ChannelGlass", (0.72, 0.82, 0.92), 0.08, 0.14, alpha=0.20),
        "water": kit.make_mat("Water", (0.14, 0.48, 0.78), 0.0, 0.06, alpha=0.34),
        "water_foam": kit.make_mat("WaterFoam", (0.84, 0.94, 1.0), 0.0, 0.16, alpha=0.42),
        "bubble": kit.make_mat("Bubble", (0.90, 0.97, 1.0), 0.0, 0.05, emission=0.45, alpha=0.72),
        "heater": kit.make_mat("HeaterGlow", (1.0, 0.32, 0.03), 0.15, 0.28, emission=5.2),
        "steam": kit.make_mat("SteamOrange", (1.0, 0.48, 0.10), 0.0, 0.25, emission=3.4, alpha=0.62),
        "orange_glow": kit.make_mat("OrangeGlow", (1.0, 0.44, 0.06), 0.0, 0.20, emission=4.5),
        "brass_heat": kit.make_mat("BrassHeat", (0.94, 0.68, 0.14), 0.86, 0.20, emission=0.0),
        "steel_cool": kit.make_mat("SteelCool", (0.58, 0.70, 0.82), 0.90, 0.22),
        "switch_led": kit.make_mat("SwitchLED", (1.0, 0.42, 0.05), 0.0, 0.2, emission=5.5),
        "current_supply": kit.make_flow_mat("CurrentSupply", (0.03, 0.46, 0.86), (0.14, 0.94, 1.0), scale=7.0, emission=5.2),
        "current_switched": kit.make_flow_mat("CurrentSwitched", (0.03, 0.46, 0.86), (0.14, 0.94, 1.0), scale=7.0, emission=5.2),
        "spark": kit.make_mat("Spark", (0.45, 0.96, 1.0), 0.0, 0.1, emission=10.0),
    }

    build_kitchen(mats)
    objs = build_kettle(mats)

    f_s2 = int(round(t_map["s2_start"] * FPS))       # ~107
    f_s2_sw = int(round(t_map["s2_switch"] * FPS))   # ~146
    f_s3 = int(round(t_map["s3_start"] * FPS))       # ~194
    f_s3_dm = int(round(t_map["s3_dampf"] * FPS))    # ~261
    f_s4 = int(round(t_map["s4_start"] * FPS))       # ~294
    f_s4_bi = int(round(t_map["s4_bimetall"] * FPS)) # ~327
    f_s5 = int(round(t_map["s5_start"] * FPS))       # ~404
    f_s6_wb = int(round(t_map["s6_woelbt"] * FPS))   # ~509
    f_s6_sn = int(round(t_map["s6_schnappt"] * FPS)) # ~536
    f_s6_op = int(round(t_map["s6_oeffnet"] * FPS))  # ~552
    f_s7 = int(round(t_map["s7_start"] * FPS))       # ~608

    # Durchgehende, fließende Kamerafahrt (kein einziger harter Schnitt!)
    shots = [
        (0, 1, (0.20, 5.45, 1.60), (-0.08, 0.0, 0.96)),           # S1: Echte Küche mit Tasse & kochendem Wasserkocher
        (28, 76, (0.50, 4.15, 1.48), (0.26, 0.0, 1.00)),          # S1->S2: Sanft näher ans sprudelnde Wasser
        (f_s2, 55, (1.28, 2.75, 0.82), (1.02, 0.0, 0.46)),        # S2: Schwenk runter zum schnappenden Kippschalter
        (f_s3 - 6, 48, (1.14, 2.85, 1.60), (0.88, 0.0, 1.32)),    # S3: Hoch zum Griff-Eingang (Dampfkanal öffnet)
        (f_s3_dm - 12, 52, (1.16, 2.20, 0.92), (0.94, 0.0, 0.72)),# S3->S4: Folgt dem Dampf den Kanal hinab
        (f_s4, 48, (1.02, 1.38, 0.52), (0.96, 0.0, 0.40)),        # S4: Makro auf die Bimetall-Scheibe
        (f_s5, 78, (1.24, 1.24, 0.54), (0.97, 0.0, 0.44)),        # S5: Profil-Umkreisung (2 Metallschichten glasklar)
        (f_s6_wb - 10, 42, (0.96, 1.68, 0.46), (0.90, 0.0, 0.33)),# S6: Öffnet leicht: Bimetall + Stößel + Kontakt + Strom!
        (f_s7, 88, (0.30, 5.35, 1.56), (-0.02, 0.0, 0.94)),       # S7: Fließender Rückzug in die 3/4-Küchentotale
    ]

    def apply_frame(f: int):
        # 1. Fließende Kamera
        kit.cam_shots(cam, target, f, shots, drift=0.010)

        # 2. Griff- & Schaltfach-Abdeckung gleitet ab S3 weich weg
        open_t = kit.ease_in_out_cubic(f_s3, f_s3 + 30, f)
        objs["cover_root"].location = (0.0, 0.85 * open_t, 0.0)
        cover_alpha = 1.0 - kit.smoothstep(f_s3 + 6, f_s3 + 26, f)
        set_alpha(mats["anthracite_cover"], cover_alpha)
        objs["cover_root"].hide_render = cover_alpha < 0.02

        # 3. Kippschalter-Position
        demo_flip = kit.ease_out_back(f_s2_sw + 6, f_s2_sw + 22, f)
        reset_for_explain = kit.ease_in_out_cubic(f_s3 - 10, f_s3 + 10, f)
        final_snap = kit.ease_out_back(f_s6_sn, f_s6_sn + 14, f)
        switch_up = max(demo_flip * (1.0 - reset_for_explain), final_snap)

        objs["switch_pivot"].rotation_euler = (0.0, radians(-22.0 + 44.0 * switch_up), 0.0)

        # 4. Strom- & Heizungsstatus
        power_on = 1.0 - switch_up
        set_emission(mats["switch_led"], 5.5 * power_on)
        heater_em = 5.2 * (0.25 + 0.75 * power_on) if f < f_s6_op else 5.2 * (1.0 - kit.smoothstep(f_s6_op, f_s6_op + 55, f))
        set_emission(mats["heater"], heater_em)

        kit.update_flow(mats["current_supply"], f, speed=0.05, axis=0)
        kit.update_flow(mats["current_switched"], f, speed=0.06, axis=0)
        sup_bsdf = mats["current_supply"].node_tree.nodes.get("Principled BSDF")
        sw_bsdf = mats["current_switched"].node_tree.nodes.get("Principled BSDF")
        if sup_bsdf:
            sup_bsdf.inputs["Emission Strength"].default_value = 5.2 if f < f_s6_sn + 4 else 1.4
        if sw_bsdf:
            sw_bsdf.inputs["Emission Strength"].default_value = 5.2 * (1.0 - kit.smoothstep(f_s6_sn + 3, f_s6_sn + 10, f))

        # 5. Kochblasen im Wasser
        boil_intensity = 1.0 + 0.55 * kit.smoothstep(f_s2, f_s2 + 30, f)
        boil_intensity *= 1.0 - 0.80 * kit.smoothstep(f_s6_op, f_s7 + 60, f)
        for b, bx, by, br, idx in objs["bubbles"]:
            speed = (0.022 + (idx % 5) * 0.005) * max(0.25, boil_intensity)
            phase = ((f * speed) + idx * 0.137) % 1.0
            bz = 0.58 + phase * 1.04
            wob = 0.025 * sin(f * 0.18 + idx)
            b.location = (bx + wob, by + 0.02 * cos(f * 0.15 + idx), bz)
            sc = (0.4 + 0.85 * phase) * max(0.15, min(1.2, boil_intensity))
            b.scale = (sc, sc, sc)

        # 6. Feine, leuchtende Dampfpartikel im Kanal
        steam_vis = kit.smoothstep(f_s2 + 12, f_s3 + 15, f) * (1.0 - 0.55 * kit.smoothstep(f_s7 + 20, TOTAL_FRAMES, f))
        for sp, idx in objs["steam_particles"]:
            u = ((f * 0.020) + idx / len(objs["steam_particles"])) % 1.0
            if u < 0.24:
                k = u / 0.24
                sx = 0.58 + 0.40 * k
                sz = 1.88 + 0.018 * sin(k * pi)
                sy = 0.018 * sin(f * 0.15 + idx)
            elif u < 0.82:
                k = (u - 0.24) / 0.58
                sx = 0.98 + 0.018 * sin(k * 12.0 + idx)
                sz = 1.88 - 1.34 * k
                sy = 0.016 * cos(k * 9.0 + idx)
            else:
                k = (u - 0.82) / 0.18
                side = -1.0 if (idx % 2 == 0) else 1.0
                sx = 0.98 + side * 0.14 * k
                sz = 0.54 - 0.02 * k + 0.015 * sin(k * pi)
                sy = 0.025 * sin(idx + k * 4.0)
            sp.location = (sx, sy, sz)
            edge_fade = sin(pi * u) ** 0.5
            s_val = steam_vis * edge_fade * (0.85 + 0.35 * sin(f * 0.12 + idx))
            sp.scale = (s_val, s_val, s_val)

        # 3D-Dampfpfeil im Kanal (S3)
        arrow_vis = kit.smoothstep(f_s3 + 8, f_s3 + 22, f) * (1.0 - kit.smoothstep(f_s4 + 10, f_s4 + 28, f))
        arrow_z = 1.72 - 0.95 * kit.ease_in_out_cubic(f_s3 + 10, f_s4 + 12, f)
        objs["steam_arrow"].location = (0.98, 0.10, arrow_z)
        objs["steam_arrow"].scale = (arrow_vis, arrow_vis, arrow_vis)

        # 7. Zusammenhängende 2-Schichten-Bimetall-Scheibe (Null Spalt zwischen Messing & Stahl!)
        heat_t = kit.smoothstep(f_s4_bi, f_s5 + 55, f)
        brass_col = (
            0.96 + 0.04 * heat_t,
            0.68 - 0.24 * heat_t,
            0.14 - 0.08 * heat_t,
        )
        set_emission(mats["brass_heat"], 2.1 * heat_t, brass_col)

        exp_vis = kit.smoothstep(f_s5 + 6, f_s5 + 22, f) * (1.0 - kit.smoothstep(f_s6_sn - 4, f_s6_sn + 8, f))
        objs["expand_arrow_l"].scale = (exp_vis, exp_vis, exp_vis)
        objs["expand_arrow_r"].scale = (exp_vis, exp_vis, exp_vis)

        # Wölbung: vorgewölbt nach unten (-0.018), spannt sich vor (+0.012), schnappt bei f_s6_sn ruckartig nach oben (+0.070)!
        pre_bow = kit.smoothstep(f_s5 + 15, f_s6_sn - 2, f)
        snap_bow = kit.ease_out_back(f_s6_sn, f_s6_sn + 10, f)
        arch = -0.018 + 0.030 * pre_bow + 0.068 * snap_bow

        # Obere Messing-Schicht dehnt sich sichtbar leicht breiter als die untere Stahl-Schicht!
        brass_w = 0.31 * (1.0 + 0.09 * heat_t)
        steel_w = 0.31
        update_bimetal_mesh(objs["bimetal_brass"], 24, 0.98, 0.48, brass_w, 0.10, 0.0, 0.022, arch)
        update_bimetal_mesh(objs["bimetal_steel"], 24, 0.98, 0.48, steel_w, 0.10, -0.022, 0.0, arch)

        # 8. Stößel & Schaltkontakt-Arm (öffnen synchron zum Umschnappen!)
        pin_lift = 0.068 * snap_bow
        objs["pin"].location = (0.94, 0.0, 0.37 + pin_lift)
        objs["contact_pivot"].rotation_euler = (0.0, radians(-28.0 * snap_bow), 0.0)

        # 9. Schaltfunke am Kontaktspalt
        kit.animate_sparks(objs["sparks"], f, f_s6_sn + 3, 14, spread=0.22, gravity=0.18)

    test_frames = (30, f_s2_sw + 18, f_s3 + 38, f_s4_bi + 25, f_s5 + 45, f_s6_sn + 18, f_s7 + 65)
    kit.render_frames(scene, out_dir, apply_frame, test_frames=test_frames)


if __name__ == "__main__":
    main()
