"""
build_turbofan_pro_scene.py – Wisonaut Premium Episode 1 (Flugzeugtriebwerk).

Baut die vollständig bearbeitbare, persistente Blender-Szene `turbofan_cutaway_pro.blend`
für Shots S3 (F429–1050), S4 (F1051–1485), S5 (F1486–1800) und S6 (F1801–2472).

Features:
  - Geerdeter Luftfahrt-Prüfstand (Stahl-Testgestell + gebürsteter Betonboden + aircraft_workshop_01_2k.hdr)
  - Mehrstufiges High-Bypass-Turbofan-Schnittmodell (100 % codebasiert, keine Kollisionen):
      * Aerodynamische Triebwerksgondel + polierte Anti-Ice-Einlauflippe + animierte Cutaway-Verkleidung
      * 22 geschwungene Titan-/Carbon-Fanblätter + Spinner mit weißer Sicherheits-Spirale
      * Weiter kalter Nebenstromkanal (Bypass) + 28 Austritt-Leitschaufeln (OGVs)
      * 7-stufiger, sich konisch verengender Axialverdichter (rotierende Rotoren + stehende Statoren)
      * Ringbrennkammer mit 12 Kerosin-Einspritzdüsen & glühendem ~2000-°C-Plasma + echtem Cycles-Licht
      * 4-stufige Hoch-/Niederdruckturbine + zwei sichtbare konzentrische Antriebswellen (LP + HP)
      * Animierte goldene Energie-Rückkopplungsringe auf der Welle + 3D-Strömungslinien (kalt Cyan vs. heiß Orange-Rot)

Modi:
  --lookdev   Baut & speichert .blend und rendert 4 Hero-Lookdev-Stills (S3_fan, S3_cutaway, S4_comp, S5_comb, S6_turb)
  --render    Rendert alle Cutaway-Frames (429..2472), resumierbar
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro")
ASSETS_DIR = OUT_DIR / "assets"
FRAMES_DIR = OUT_DIR / "frames"
LOOKDEV_DIR = OUT_DIR / "lookdev"
BLEND_PATH = OUT_DIR / "turbofan_cutaway_pro.blend"

for d in (OUT_DIR, FRAMES_DIR, LOOKDEV_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 2760
CUTAWAY_START = 429
CUTAWAY_END = 2472

CENTER_Z = 2.35  # Triebwerksachse auf realistischer Prüfstand-Höhe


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
    sc.view_settings.exposure = -0.15

    # Filmischer Fog Glow für Brennkammer-Plasma, Strömungen & Kantenreflexe
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 1.35
        gl.size = 7
        gl.mix = -0.48
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    return sc


def setup_workshop_lighting(sc):
    w = bpy.data.worlds.new("AerospaceWorkshopWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.72

    hdri = ASSETS_DIR / "aircraft_workshop_01_2k.hdr"
    if hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(110.0))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.25, 0.30, 0.38, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 3-Punkt-Industrie-Studio-Beleuchtung für plastischen Metallglanz & Schatten
    def add_area(name, loc, rot_deg, energy, size, color):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg))
        bpy.context.collection.objects.link(lo)
        return lo

    add_area("KeyLight", (2.2, -6.5, 6.2), (52, 0, 8), 850.0, 4.5, (1.0, 0.96, 0.90))
    add_area("CoolRimLight", (3.5, 5.5, 5.8), (-48, 0, 175), 620.0, 4.0, (0.72, 0.86, 1.0))
    add_area("FrontFill", (-3.5, -4.5, 2.8), (78, 0, -42), 340.0, 3.2, (0.90, 0.95, 1.0))

    # Echtes warmes Brennkammer-Innenlicht (animierte Intensität für Shot 5 & 6!)
    pl_d = bpy.data.lights.new("CombustorGlowLight", type="POINT")
    pl_d.energy = 260.0
    pl_d.color = (1.0, 0.42, 0.08)
    pl_d.shadow_soft_size = 0.28
    pl = bpy.data.objects.new("CombustorGlowLight", pl_d)
    pl.location = (3.22, -0.32, CENTER_Z + 0.22)
    bpy.context.collection.objects.link(pl)
    for fr, en in [(429, 140.0), (1470, 180.0), (1530, 520.0), (1800, 460.0), (2472, 340.0)]:
        pl_d.energy = en
        pl_d.keyframe_insert(data_path="energy", frame=fr)


def make_mat(name, color, metallic=0.0, roughness=0.35, coat=0.0, emission=0.0, em_color=None, alpha=1.0):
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
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def make_concrete_floor_mat():
    mat = bpy.data.materials.new("WorkshopConcrete")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 0.25, 0.25)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    tdir = ASSETS_DIR / "brushed_concrete_03"
    diff = next(tdir.glob("*Diffuse*"), None)
    rough = next(tdir.glob("*Rough*"), None)
    nor = next(tdir.glob("*nor_gl*"), None)
    if diff:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(diff))
        im.projection = "BOX"
        nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 0.75
        mix.inputs["B"].default_value = (0.55, 0.58, 0.62, 1.0)
        nt.links.new(im.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if rough:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(rough))
        im.image.colorspace_settings.name = "Non-Color"
        im.projection = "BOX"
        nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        nt.links.new(im.outputs["Color"], bsdf.inputs["Roughness"])
    if nor:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(nor))
        im.image.colorspace_settings.name = "Non-Color"
        im.projection = "BOX"
        nt.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.65
        nt.links.new(im.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def create_revolved_shell(name, profile_xr, phi_start_deg, phi_end_deg, segs=48, mat=None, cut_mat=None):
    """
    Erzeugt eine präzise, dickwandige Rotationsschale um die X-Achse (Zentrum Y=0, Z=CENTER_Z).
    profile_xr: geschlossene 2D-Kontur [(x0, r0), (x1, r1), ...] im (X, R)-Querschnitt.
    phi=0 ist +Y, phi=-90° ist -Z, phi=90° ist +Z, phi=180° ist -Y (Kameraseite!).
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_p = len(profile_xr)
    p0 = math.radians(phi_start_deg)
    p1 = math.radians(phi_end_deg)
    full_circle = abs(phi_end_deg - phi_start_deg) >= 359.5

    rings = []
    steps = segs if full_circle else segs + 1
    for i in range(steps):
        t = i / segs
        phi = p0 + (p1 - p0) * t
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for x, r in profile_xr:
            v = bm.verts.new((x, r * cp, CENTER_Z + r * sp))
            ring.append(v)
        rings.append(ring)

    for i in range(segs):
        r_a = rings[i]
        r_b = rings[(i + 1) % len(rings)]
        for j in range(n_p):
            j2 = (j + 1) % n_p
            try:
                f = bm.faces.new((r_a[j], r_b[j], r_b[j2], r_a[j2]))
                f.smooth = True
                f.material_index = 0
            except ValueError:
                pass

    if not full_circle:
        for cap_ring, flip in [(rings[0], True), (rings[-1], False)]:
            verts = list(reversed(cap_ring)) if flip else cap_ring
            try:
                f = bm.faces.new(verts)
                f.smooth = False
                f.material_index = 1 if cut_mat is not None else 0
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    if cut_mat is not None:
        obj.data.materials.append(cut_mat)
    bpy.context.collection.objects.link(obj)
    return obj


def build_bladed_stage(name, x_pos, r_hub, r_tip, n_blades, chord, twist_deg, thickness, mat, parent=None, cutaway_arc=False):
    """Baut eine präzise beschaufelte Rotor- oder Statorstufe (verdrehte Profilblätter + Nabe)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    # Nabe (nur bei Rotoren oder voll/teilweise bei Statoren)
    if not cutaway_arc:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=32,
            radius1=r_hub, radius2=r_hub, depth=chord * 0.95,
            matrix=Matrix.Translation((x_pos, 0.0, CENTER_Z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )

    for k in range(n_blades):
        phi = k * (2.0 * math.pi / n_blades)
        phi_deg = math.degrees(phi) % 360.0
        # Bei Statoren optional die vordere Cutaway-Öffnung (100°..215°) frei lassen
        if cutaway_arc and (105.0 <= phi_deg <= 215.0):
            continue

        # Schaufelblatt mit 4 radialen Stationen (Verwindung + Profilwölbung!)
        stations = 4
        rings = []
        for s in range(stations + 1):
            u = s / stations
            r = r_hub + (r_tip - r_hub) * u
            tw = math.radians(twist_deg * (0.65 + 0.55 * u))
            c = chord * (0.85 + 0.25 * math.sin(math.pi * u))
            th = thickness * (1.0 - 0.35 * u)
            # 4-Punkt-Profilquerschnitt (Vorderkante, Oberseite, Hinterkante, Unterseite)
            prof = [
                (-c * 0.5, 0.0),
                (0.0, th * 0.65),
                (c * 0.5, 0.0),
                (0.0, -th * 0.35),
            ]
            ring = []
            for px, py in prof:
                # Verwindung um die radiale Achse
                rx = px * math.cos(tw) - py * math.sin(tw)
                rt = px * math.sin(tw) + py * math.cos(tw)
                # In Weltkoordinaten bei Winkel phi (0=+Y, 90=+Z, 180=-Y)
                wx = x_pos + rx
                wy = r * math.cos(phi) - rt * math.sin(phi)
                wz = CENTER_Z + r * math.sin(phi) + rt * math.cos(phi)
                ring.append(bm.verts.new((wx, wy, wz)))
            rings.append(ring)

        for s in range(stations):
            ra, rb = rings[s], rings[s + 1]
            for j in range(4):
                j2 = (j + 1) % 4
                try:
                    f = bm.faces.new((ra[j], rb[j], rb[j2], ra[j2]))
                    f.smooth = True
                except ValueError:
                    pass
        try:
            bm.faces.new(rings[-1])
        except ValueError:
            pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    bpy.context.collection.objects.link(obj)
    if parent is not None:
        # Koordinaten lokal zum Parent-Drehpunkt (0, 0, CENTER_Z) verschieben!
        obj.data.transform(Matrix.Translation((0.0, 0.0, -CENTER_Z)))
        obj.parent = parent
    return obj


def build_test_stand_and_workshop(mats):
    # Gebürsteter Betonboden + dezente Prüfstand-Rückwand
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.5, 0.0, -0.25))
    fl = bpy.context.active_object
    fl.name = "WorkshopFloor"
    fl.scale = (36.0, 36.0, 0.5)
    fl.data.materials.append(mats["concrete"])

    # Stahl-Prüfstand-Gestell unter dem Triebwerk (geerdet, realistisch!)
    def box(name, loc, sz, mat):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        o = bpy.context.active_object
        o.name = name
        o.scale = sz
        o.data.materials.append(mat)
        return o

    # Bodenrahmen (Gelb-Schwarz Industrie-Prüfstand)
    box("Stand_BaseL", (2.2, -1.35, 0.14), (4.8, 0.24, 0.28), mats["stand_yellow"])
    box("Stand_BaseR", (2.2,  1.35, 0.14), (4.8, 0.24, 0.28), mats["stand_yellow"])
    box("Stand_CrossF", (0.2, 0.0, 0.14), (0.26, 2.9, 0.26), mats["steel_dark"])
    box("Stand_CrossR", (4.2, 0.0, 0.14), (0.26, 2.9, 0.26), mats["steel_dark"])
    # Stützstreben sauber bis zur unteren Gondel-Außenwand (kein Durchdringen nach innen!)
    for sx in (0.75, 3.55):
        for sy in (-0.98, 0.98):
            o = box(f"Stand_Pillar_{sx}_{sy}", (sx, sy * 0.92, 0.62), (0.16, 0.16, 0.88), mats["steel_dark"])
            o.rotation_euler = Euler((math.radians(-16 if sy < 0 else 16), 0.0, 0.0))


def iter_fcurves(act):
    if hasattr(act, "fcurves"):
        yield from act.fcurves
    else:
        for layer in getattr(act, "layers", []):
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    yield from getattr(bag, "fcurves", [])


def build_turbofan_engine(mats):
    # Zwei konzentrische rotierende Wellen-Rigs (LP = Fan + LP-Turbine, HP = HD-Verdichter + HD-Turbine!)
    lp_rig = bpy.data.objects.new("LP_Shaft_Rig", None)
    lp_rig.location = (0.0, 0.0, CENTER_Z)
    bpy.context.collection.objects.link(lp_rig)

    hp_rig = bpy.data.objects.new("HP_Shaft_Rig", None)
    hp_rig.location = (0.0, 0.0, CENTER_Z)
    bpy.context.collection.objects.link(hp_rig)

    # Kontinuierliche Rotation über F429..F2472 (HP dreht ~1.7x schneller als LP!)
    lp_rig.rotation_euler = Euler((0.0, 0.0, 0.0))
    lp_rig.keyframe_insert(data_path="rotation_euler", frame=CUTAWAY_START)
    lp_rig.rotation_euler = Euler((240.0 * math.pi, 0.0, 0.0))
    lp_rig.keyframe_insert(data_path="rotation_euler", frame=CUTAWAY_END)

    hp_rig.rotation_euler = Euler((0.0, 0.0, 0.0))
    hp_rig.keyframe_insert(data_path="rotation_euler", frame=CUTAWAY_START)
    hp_rig.rotation_euler = Euler((-390.0 * math.pi, 0.0, 0.0))
    hp_rig.keyframe_insert(data_path="rotation_euler", frame=CUTAWAY_END)

    # Lineare Rotation (kein Anfahren/Abbremsen mitten im Shot!)
    for rig in (lp_rig, hp_rig):
        if rig.animation_data and rig.animation_data.action:
            for fc in iter_fcurves(rig.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    # 1. Äußere Triebwerksgondel (245° fest, Cutaway-Fenster von 105° bis 220° Richtung Kamera -Y/+Z!)
    nacelle_prof = [
        (-0.35, 1.36), (-0.18, 1.46), (0.35, 1.52), (1.40, 1.50),
        (2.80, 1.38), (3.65, 1.24), (3.65, 1.15), (2.75, 1.28),
        (1.35, 1.38), (0.25, 1.38), (-0.18, 1.32), (-0.35, 1.36)
    ]
    create_revolved_shell("Nacelle_FixedShell", nacelle_prof, -140.0, 105.0, segs=56, mat=mats["nacelle_paint"], cut_mat=mats["cut_red"])

    # Polierte Anti-Ice-Einlauflippe ganz vorne (vollständig 360° am Rand, edler Metallglanz!)
    lip_prof = [
        (-0.42, 1.35), (-0.34, 1.42), (-0.16, 1.46), (-0.16, 1.32), (-0.34, 1.31)
    ]
    create_revolved_shell("Intake_AntiIce_Lip", lip_prof, 0.0, 360.0, segs=64, mat=mats["chrome_lip"])

    # Animierte obere Cutaway-Verkleidung (startet geschlossen bei F429, hebt sich ab F495 elegant weg!)
    cover = create_revolved_shell("Nacelle_AnimCover", nacelle_prof, 105.0, 220.0, segs=24, mat=mats["nacelle_paint"], cut_mat=mats["cut_red"])
    for fr, loc, rot in [
        (429, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (500, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (585, (0.0, -1.8, 3.6), (math.radians(-28.0), 0.0, 0.0)),
        (2472, (0.0, -1.8, 3.6), (math.radians(-28.0), 0.0, 0.0)),
    ]:
        cover.location = loc
        cover.rotation_euler = Euler(rot)
        cover.keyframe_insert(data_path="location", frame=fr)
        cover.keyframe_insert(data_path="rotation_euler", frame=fr)

    # 2. Inneres Kerngehäuse (trennt kalten Bypass-Kanal sauber vom heißen Kern, ebenfalls geschnitten!)
    core_prof = [
        (0.95, 0.68), (1.40, 0.72), (2.70, 0.56), (3.70, 0.64),
        (4.75, 0.66), (5.55, 0.52), (5.55, 0.46), (4.70, 0.58),
        (3.68, 0.56), (2.68, 0.47), (1.40, 0.62), (0.95, 0.62)
    ]
    create_revolved_shell("Core_Casing_Cutaway", core_prof, -140.0, 105.0, segs=48, mat=mats["titanium_dark"], cut_mat=mats["cut_amber"])

    # 3. Großer Front-Fan (22 geschwungene Titan-/Carbon-Blätter + Spinner-Konus mit weißer Spirale)
    build_bladed_stage(
        "FrontFan_22Blades", x_pos=0.35, r_hub=0.36, r_tip=1.34,
        n_blades=22, chord=0.46, twist_deg=34.0, thickness=0.045,
        mat=mats["fan_carbon"], parent=lp_rig
    )
    # Spinner-Konus auf LP-Welle
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.37, radius2=0.03, depth=0.78, location=(-0.10, 0.0, 0.0), rotation=(0.0, -math.pi / 2, 0.0))
    sp = bpy.context.active_object
    sp.name = "Fan_Spinner"
    for p in sp.data.polygons:
        p.use_smooth = True
    sp.data.materials.append(mats["steel_dark"])
    sp.parent = lp_rig
    # Weiße Sicherheits-Spirale auf Spinner
    for k in range(10):
        u = k / 9.0
        ang = u * 2.4 * math.pi
        r = 0.33 * (1.0 - 0.80 * u)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, location=(0.24 - 0.62 * u, r * math.cos(ang), r * math.sin(ang)))
        dot = bpy.context.active_object
        dot.data.materials.append(mats["paint_white"])
        dot.parent = lp_rig

    # 28 stehende Fan-Austritt-Leitschaufeln (OGVs) im Bypass-Kanal
    build_bladed_stage(
        "Bypass_OGVs", x_pos=0.92, r_hub=0.68, r_tip=1.34,
        n_blades=28, chord=0.20, twist_deg=-12.0, thickness=0.022,
        mat=mats["titanium"], parent=None, cutaway_arc=True
    )

    # 4. 7-stufiger sich konisch verengender Axialverdichter (wechselnde Rotoren & Statoren!)
    comp_xs = [1.18, 1.40, 1.62, 1.84, 2.06, 2.28, 2.50]
    for i, cx in enumerate(comp_xs):
        u = i / (len(comp_xs) - 1)
        r_tip = 0.62 - 0.16 * u
        r_hub = 0.24 + 0.08 * u
        parent_rig = lp_rig if i < 2 else hp_rig
        build_bladed_stage(
            f"Compressor_Rotor_{i+1}", x_pos=cx, r_hub=r_hub, r_tip=r_tip,
            n_blades=24 + i * 2, chord=0.11, twist_deg=28.0, thickness=0.018,
            mat=mats["titanium"] if i < 4 else mats["steel_warm"], parent=parent_rig
        )
        if i < len(comp_xs) - 1:
            build_bladed_stage(
                f"Compressor_Stator_{i+1}", x_pos=cx + 0.11, r_hub=r_hub + 0.02, r_tip=r_tip + 0.01,
                n_blades=26, chord=0.085, twist_deg=-24.0, thickness=0.014,
                mat=mats["steel_dark"], parent=None, cutaway_arc=True
            )

    # 5. Ringbrennkammer (Inconel-Flammrohr, 12 Einspritzdüsen, glühendes ~2000-°C-Plasma!)
    liner_prof = [
        (2.78, 0.48), (3.15, 0.54), (3.62, 0.50), (3.62, 0.46), (3.15, 0.50), (2.78, 0.44)
    ]
    create_revolved_shell("Combustor_OuterLiner", liner_prof, -140.0, 105.0, segs=36, mat=mats["inconel"], cut_mat=mats["cut_amber"])

    # 12 Kerosin-Einspritzdüsen
    for k in range(12):
        phi = k * (2.0 * math.pi / 12.0)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=0.028, depth=0.16,
            location=(2.82, 0.39 * math.cos(phi), CENTER_Z + 0.39 * math.sin(phi)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        nz = bpy.context.active_object
        nz.name = f"FuelInjector_{k}"
        nz.data.materials.append(mats["brass"])

    # Glühendes Brennkammer-Plasma (3 geschichtete leuchtende Ringe, animierte Helligkeit für Shot 5!)
    plasma_objs = []
    for idx, (px, pr, pr_min, mat) in enumerate([
        (3.04, 0.40, 0.095, mats["plasma_core"]),
        (3.26, 0.41, 0.115, mats["plasma_hot"]),
        (3.48, 0.40, 0.085, mats["plasma_orange"]),
    ]):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=16,
            major_radius=pr, minor_radius=pr_min,
            location=(px, 0.0, CENTER_Z),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        po = bpy.context.active_object
        po.name = f"Combustion_Plasma_{idx}"
        for p in po.data.polygons:
            p.use_smooth = True
        po.data.materials.append(mat)
        plasma_objs.append(po)
        # Pulsierendes Wachstum bei Zündung in Shot 5 (F1486..1580)
        for fr, sc_v in [(429, 0.72), (1485, 0.75), (1560, 1.08), (1680, 1.00), (1800, 1.06), (2472, 0.96)]:
            po.scale = (sc_v, sc_v, sc_v)
            po.keyframe_insert(data_path="scale", frame=fr)

    # 6. 4-stufige Hoch- & Niederdruckturbine (glühend hitzegetöntes Nickel-Superalloy!)
    turb_xs = [3.80, 4.02, 4.26, 4.50]
    for i, tx in enumerate(turb_xs):
        u = i / (len(turb_xs) - 1)
        r_tip = 0.46 + 0.12 * u
        r_hub = 0.25 - 0.02 * u
        parent_rig = hp_rig if i < 2 else lp_rig
        build_bladed_stage(
            f"Turbine_Rotor_{i+1}", x_pos=tx, r_hub=r_hub, r_tip=r_tip,
            n_blades=28, chord=0.12, twist_deg=-32.0, thickness=0.020,
            mat=mats["turbine_hot"] if i < 2 else mats["steel_warm"], parent=parent_rig
        )

    # 7. Zwei sichtbare KONZENTRISCHE ANTRIEBSWELLEN (LP innen goldfarben -> Fan; HP außen Stahl -> Verdichter!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.085, depth=4.45, location=(2.42, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    lp_shaft = bpy.context.active_object
    lp_shaft.name = "LP_InnerDriveShaft"
    for p in lp_shaft.data.polygons:
        p.use_smooth = True
    lp_shaft.data.materials.append(mats["shaft_gold"])
    lp_shaft.parent = lp_rig

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.155, depth=2.45, location=(2.82, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    hp_shaft = bpy.context.active_object
    hp_shaft.name = "HP_OuterDriveShaft"
    for p in hp_shaft.data.polygons:
        p.use_smooth = True
    hp_shaft.data.materials.append(mats["titanium"])
    hp_shaft.parent = hp_rig

    # 6 animierte goldene Energie-Rückkopplungsringe, die in Shot 6 von der Turbine VORWÄRTS zum Verdichter & Fan laufen!
    for k in range(6):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=32, minor_segments=12,
            major_radius=0.19, minor_radius=0.032,
            location=(4.35, 0.0, CENTER_Z), rotation=(0.0, math.pi / 2, 0.0)
        )
        ring = bpy.context.active_object
        ring.name = f"ShaftEnergyPulse_{k}"
        ring.data.materials.append(mats["energy_gold"])
        # Versteckt vor Shot 6, dann in Shot 6 (F1820..2310) rhythmisch von X=4.40 -> X=0.40!
        ring.scale = (0.001, 0.001, 0.001)
        ring.keyframe_insert(data_path="scale", frame=1800)
        t_start = 1830 + k * 70
        for cycle in range(2):
            f0 = t_start + cycle * 240
            f1 = f0 + 105
            if f1 > 2360:
                continue
            ring.location = (4.40, 0.0, CENTER_Z)
            ring.scale = (1.0, 1.0, 1.0)
            ring.keyframe_insert(data_path="location", frame=f0)
            ring.keyframe_insert(data_path="scale", frame=f0)
            ring.location = (0.42, 0.0, CENTER_Z)
            ring.scale = (1.25, 1.25, 1.25)
            ring.keyframe_insert(data_path="location", frame=f1)
            ring.scale = (0.001, 0.001, 0.001)
            ring.keyframe_insert(data_path="scale", frame=f1 + 4)

    # 8. Schubdüsen-Konus hinten (X = 4.65..5.85)
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.34, radius2=0.04, depth=1.25, location=(5.25, 0.0, CENTER_Z), rotation=(0.0, math.pi / 2, 0.0))
    plug = bpy.context.active_object
    plug.name = "Exhaust_PlugCone"
    for p in plug.data.polygons:
        p.use_smooth = True
    plug.data.materials.append(mats["inconel"])

    # 9. Animierte 3D-Luftströmungen (schlank, elegant, erst ab F560 sichtbar wenn Verkleidung offen ist!)
    # 10 Bypass-Strömungsstreifen (kalt Cyan, rasen außen am Kern vorbei -> 80% Schub!)
    for k in range(10):
        phi = math.radians(118.0 + (k % 5) * 20.0)
        r_byp = 0.86 + (k % 3) * 0.14
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=0.015, depth=0.42,
            location=(-0.8, r_byp * math.cos(phi), CENTER_Z + r_byp * math.sin(phi)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        sb = bpy.context.active_object
        sb.name = f"BypassFlow_{k}"
        sb.data.materials.append(mats["flow_cyan"])
        # Unsichtbar während Fan-Hero-Intro (F429..F555), dann sauber eingeblendet!
        sb.scale = (0.001, 0.001, 0.001)
        sb.keyframe_insert(data_path="scale", frame=555)
        sb.scale = (1.0, 1.0, 1.0)
        sb.keyframe_insert(data_path="scale", frame=575)
        period = 48
        phase = (k * 13) % period
        for f_cyc in range(560 - phase, CUTAWAY_END + period, period):
            f0 = max(560, f_cyc)
            f1 = f0 + period - 2
            sb.location = (0.25, r_byp * math.cos(phi), CENTER_Z + r_byp * math.sin(phi))
            sb.keyframe_insert(data_path="location", frame=f0)
            sb.location = (5.4, (r_byp * 0.90) * math.cos(phi), CENTER_Z + (r_byp * 0.90) * math.sin(phi))
            sb.keyframe_insert(data_path="location", frame=f1)
            if sb.animation_data and sb.animation_data.action:
                for fc in iter_fcurves(sb.animation_data.action):
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) == f1:
                            kp.interpolation = "CONSTANT"

    # 8 Kern-Strömungskapseln (Heißes Orange-Rot aus Brennkammer -> Turbine -> Schubdüse!)
    for k in range(8):
        phi = math.radians(125.0 + (k % 4) * 22.0)
        r_core = 0.38
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=0.026, depth=0.45,
            location=(3.1, r_core * math.cos(phi), CENTER_Z + r_core * math.sin(phi)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        sc_o = bpy.context.active_object
        sc_o.name = f"CoreExhaustFlow_{k}"
        sc_o.data.materials.append(mats["flow_hot"])
        period = 36
        phase = (k * 9) % period
        for f_cyc in range(1480 - phase, CUTAWAY_END + period, period):
            f0 = max(429, f_cyc)
            f1 = f0 + period - 2
            sc_o.location = (3.15, r_core * math.cos(phi), CENTER_Z + r_core * math.sin(phi))
            sc_o.keyframe_insert(data_path="location", frame=f0)
            sc_o.location = (6.60, (r_core * 0.85) * math.cos(phi), CENTER_Z + (r_core * 0.85) * math.sin(phi))
            sc_o.keyframe_insert(data_path="location", frame=f1)
            if sc_o.animation_data and sc_o.animation_data.action:
                for fc in iter_fcurves(sc_o.animation_data.action):
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) == f1:
                            kp.interpolation = "CONSTANT"


def setup_camera(sc):
    target = bpy.data.objects.new("CutawayCamTarget", None)
    bpy.context.collection.objects.link(target)

    cd = bpy.data.cameras.new("CutawayHeroCam")
    cd.lens = 42.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.08
    cd.clip_end = 250.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("CutawayHeroCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Filmische Multi-Shot-Kameraregie (S3 -> S4 -> S5 -> S6, perfekt komponiert für 9:16!)
    cam_keys = [
        # S3 (F429..1050): Reines Titan-Fan-Hero-Intro -> schwenkt zur Seite während Verkleidung aufgeht -> volles Schnittmodell!
        (429,  (-3.3, -1.6, CENTER_Z + 0.30), (0.35, 0.0, CENTER_Z),        46.0),
        (545,  (-1.8, -5.2, CENTER_Z + 1.10), (1.50, 0.0, CENTER_Z + 0.05), 36.0),
        (780,  ( 1.6, -7.2, CENTER_Z + 1.35), (2.25, 0.0, CENTER_Z),        34.0),
        (1050, ( 2.0, -6.8, CENTER_Z + 1.15), (2.35, 0.0, CENTER_Z),        36.0),
        # S4 (F1051..1485): Präzise Makro-Fahrt durch den sich verengenden 7-stufigen Axialverdichter!
        (1051, ( 1.4, -2.7, CENTER_Z + 0.60), (1.90, 0.0, CENTER_Z + 0.08), 50.0),
        (1485, ( 2.4, -2.4, CENTER_Z + 0.55), (2.45, 0.0, CENTER_Z + 0.10), 54.0),
        # S5 (F1486..1800): Brennkammer-Makro mit Einspritzdüsen, Flammen & Turbinen-Übergang (kein Überstrahlen!)
        (1486, ( 2.9, -3.5, CENTER_Z + 0.72), (3.25, 0.0, CENTER_Z + 0.08), 48.0),
        (1800, ( 3.6, -3.7, CENTER_Z + 0.75), (3.45, 0.0, CENTER_Z + 0.06), 46.0),
        # S6 (F1801..2472): Glühende Turbine -> Pull-Back über komplette konzentrische Wellen + Energiepulse -> Doppelschub!
        (1801, ( 4.4, -3.6, CENTER_Z + 0.78), (4.05, 0.0, CENTER_Z + 0.06), 46.0),
        (2120, ( 2.4, -7.4, CENTER_Z + 1.30), (2.45, 0.0, CENTER_Z + 0.04), 34.0),
        (2472, ( 5.2, -7.2, CENTER_Z + 1.15), (3.65, 0.0, CENTER_Z),        36.0),
    ]
    for fr, cloc, tloc, lens in cam_keys:
        cam.location = cloc
        cam.keyframe_insert(data_path="location", frame=fr)
        target.location = tloc
        target.keyframe_insert(data_path="location", frame=fr)
        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=fr)

    # Harte Schnitte an den Akt-Grenzen (F1050->1051, F1485->1486, F1800->1801)
    for obj in (cam, target, cd):
        ad = obj.animation_data
        if ad and ad.action:
            for fc in iter_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in (1050, 1485, 1800):
                        kp.interpolation = "CONSTANT"


def build_and_save():
    sc = setup_scene()
    setup_workshop_lighting(sc)
    mats = {
        "concrete": make_concrete_floor_mat(),
        "nacelle_paint": make_mat("NacellePaint", (0.86, 0.89, 0.92), metallic=0.18, roughness=0.22, coat=0.75),
        "chrome_lip": make_mat("AntiIceLip", (0.82, 0.85, 0.88), metallic=0.98, roughness=0.12),
        "cut_red": make_mat("CutEdgeRed", (0.68, 0.09, 0.08), metallic=0.35, roughness=0.32),
        "cut_amber": make_mat("CutEdgeAmber", (0.78, 0.42, 0.06), metallic=0.45, roughness=0.30),
        "fan_carbon": make_mat("FanCarbonTi", (0.14, 0.16, 0.19), metallic=0.78, roughness=0.26, coat=0.35),
        "titanium": make_mat("TitaniumAlloy", (0.58, 0.62, 0.66), metallic=0.92, roughness=0.25),
        "titanium_dark": make_mat("TitaniumDark", (0.28, 0.31, 0.35), metallic=0.88, roughness=0.32),
        "steel_dark": make_mat("SteelDark", (0.15, 0.17, 0.20), metallic=0.85, roughness=0.36),
        "steel_warm": make_mat("SteelHeatTint", (0.52, 0.42, 0.34), metallic=0.90, roughness=0.28),
        "inconel": make_mat("InconelDark", (0.22, 0.20, 0.19), metallic=0.86, roughness=0.38),
        "brass": make_mat("FuelNozzleBrass", (0.78, 0.58, 0.20), metallic=0.94, roughness=0.24),
        "shaft_gold": make_mat("LPShaftGold", (0.84, 0.66, 0.24), metallic=0.92, roughness=0.22),
        "turbine_hot": make_mat("TurbineSuperalloy", (0.72, 0.30, 0.12), metallic=0.85, roughness=0.28, emission=1.4, em_color=(1.0, 0.34, 0.05)),
        "plasma_core": make_mat("PlasmaCore", (1.0, 0.72, 0.20), emission=6.5, em_color=(1.0, 0.68, 0.18)),
        "plasma_hot": make_mat("PlasmaHot", (1.0, 0.36, 0.04), emission=5.2, em_color=(1.0, 0.34, 0.03)),
        "plasma_orange": make_mat("PlasmaOrange", (0.95, 0.18, 0.02), emission=4.0, em_color=(0.95, 0.16, 0.02)),
        "energy_gold": make_mat("ShaftEnergyGold", (1.0, 0.76, 0.16), emission=9.5, em_color=(1.0, 0.74, 0.14)),
        "flow_cyan": make_mat("FlowCyan", (0.08, 0.76, 1.0), emission=5.5, em_color=(0.10, 0.80, 1.0)),
        "flow_hot": make_mat("FlowHot", (1.0, 0.32, 0.04), emission=7.0, em_color=(1.0, 0.34, 0.04)),
        "paint_white": make_mat("SpiralWhite", (0.96, 0.96, 0.96), roughness=0.30, emission=0.4),
        "stand_yellow": make_mat("StandYellow", (0.82, 0.58, 0.06), metallic=0.25, roughness=0.40),
    }
    build_test_stand_and_workshop(mats)
    build_turbofan_engine(mats)
    setup_camera(sc)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print("SAVED TURBOFAN BLEND:", BLEND_PATH, flush=True)
    return sc


def main():
    if "--lookdev" in sys.argv:
        sc = build_and_save()
        for label, fr in [
            ("S3_fan_f445", 445),
            ("S3_cutaway_f780", 780),
            ("S4_comp_f1280", 1280),
            ("S5_comb_f1620", 1620),
            ("S6_shaft_f2080", 2080),
        ]:
            sc.frame_set(fr)
            out_p = LOOKDEV_DIR / f"turbofan_{label}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print("LOOKDEV SAVED:", out_p, flush=True)
        return

    if "--render" in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        sc = bpy.context.scene
        enable_metal_gpu(sc, samples=12)
        sc.cycles.adaptive_threshold = 0.06
        total = CUTAWAY_END - CUTAWAY_START + 1
        done = 0
        for fr in range(CUTAWAY_START, CUTAWAY_END + 1):
            done += 1
            out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
            if out_p.exists() and out_p.stat().st_size > 12_000:
                continue
            sc.frame_set(fr)
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            if done % 40 == 0 or done == total:
                print(f"TURBOFAN PROGRESS: {done}/{total} ({100.0 * done / total:.1f}%)", flush=True)
        print("ALL TURBOFAN FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
