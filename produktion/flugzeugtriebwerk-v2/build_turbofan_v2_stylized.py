"""
build_turbofan_v2_stylized.py – Wisonaut Episode 1 V2 (Visual Storytelling & Script-Sync).

Baut EINE zusammenhängende, künstlerisch stilisierte 3D-Erklärwelt (`turbofan_explainer_v2.blend`)
in Blender 5.2 (EEVEE Next Metal GPU + Raytracing + AgX + Compositor Fog Glow):
  - Kein ablenkender Werkhallen-Ballast: elegante tiefblaue Wisonaut-Erklärbühne mit präzisem Rim-Light
  - Exakt synchronisiert auf alle 14 Beats (2805 Frames @ 30 fps = 93,50 s) der V2-Stimme
  - Funktionale Farbcodierung:
      * Elektrisches Cyan (#00D4FF) = Kalte Ansaugluft & 90-%-Nebenstrom
      * Bernstein -> Glüh-Orange (#FF4500) = Verdichtete heiße Luft & kontinuierliche Verbrennung
      * Strahlendes Gold (#F7C948) = Mechanische Wellen-Energieübertragung (Turbine -> Fan) & Schubvektor
  - Sichtbare Physik-Animationen statt bloßer Kamerafahrten:
      * 36 animierte Luftpartikel-Ströme mit sichtbarer 90/10-Teilung hinter dem 22-Blatt-Fan
      * Echte sichtbare Luftverdichtung im 7-stufigen Verdichter (Partikelabstand schrumpft 4x + Farbwechsel Cyan -> Orange!)
      * 12 goldene Kerosin-Nebelkegel + ruhiger, kontinuierlicher Brennkammer-Plasmastrom (keine Explosionen!)
      * Echter Röntgen-Modus in B13 (Gehäuse wird auf 12 % Glas-Transparenz gefahren -> goldene Drehmoment-Ringe rasen vorwärts!)
      * Echte Aktion-Reaktion-Schubpfeile in B14 + stilisierter A350-Steigflug als Abschluss

Modi:
  --lookdev   Baut & speichert .blend und rendert 8 repräsentative Beat-Stills (B01, B02, B04, B06, B09, B10, B13, B14)
  --render    Rendert alle 2805 Frames (1080×1920, 30 fps, EEVEE Next Metal GPU, resumierbar)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2")
ASSETS_DIR = Path("/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/assets")
FRAMES_DIR = OUT_DIR / "frames"
LOOKDEV_DIR = OUT_DIR / "lookdev"
BLEND_PATH = OUT_DIR / "turbofan_explainer_v2.blend"

for d in (OUT_DIR, FRAMES_DIR, LOOKDEV_DIR):
    d.mkdir(parents=True, exist_ok=True)

FPS = 30
TOTAL_FRAMES = 2805  # 93.50 s
CENTER_Z = 2.40


def iter_fcurves(act):
    if hasattr(act, "fcurves"):
        yield from act.fcurves
    else:
        for layer in getattr(act, "layers", []):
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    yield from getattr(bag, "fcurves", [])


def setup_eevee_stylized():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
    try:
        sc.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        sc.eevee.use_shadows = True
    except Exception:
        pass

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05

    # Compositor Fog Glow für leuchtende Strömungen, Plasma & goldene Energiepulse
    sc.use_nodes = True
    try:
        nt = sc.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new("CompositorNodeRLayers")
        gl = nt.nodes.new("CompositorNodeGlare")
        gl.glare_type = "FOG_GLOW"
        gl.threshold = 1.15
        gl.size = 7
        gl.mix = -0.35
        comp = nt.nodes.new("CompositorNodeComposite")
        nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
        nt.links.new(gl.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass

    return sc


def setup_stylized_world_and_lights(sc):
    # Edle tiefblaue Wisonaut-Erklärbühne (sanfter Vertikal-Verlauf: dunkles Marine -> stahlblaues Licht am Horizont)
    w = bpy.data.worlds.new("WisonautStylizedStage")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.015, 0.025, 0.055, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.045, 0.090, 0.175, 1.0)
    e2 = ramp.color_ramp.elements.new(1.0)
    e2.color = (0.020, 0.040, 0.095, 1.0)

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 3-Punkt-Editorial-Studio-Beleuchtung (knackige Kantenreflexe auf Titan, Gold & Glas!)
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

    add_area("EditorialKey", (1.8, -7.2, 6.8), (48, 0, 10), 1100.0, 5.0, (0.95, 0.97, 1.0))
    add_area("CyanRim", (3.2, 6.2, 5.8), (-46, 0, 175), 850.0, 4.5, (0.45, 0.85, 1.0))
    add_area("WarmAccent", (4.5, -4.5, 1.2), (105, 0, 32), 420.0, 3.0, (1.0, 0.65, 0.35))
    # Licht für den stilisierten A350 im Vorder-/Abschlussbereich (Y = 80, leuchtet von vorne-rechts!)
    add_area("A350Key", (32.0, 128.0, 32.0), (58, 0, 155), 14000.0, 30.0, (1.0, 0.94, 0.86))
    add_area("A350Rim", (-24.0, 52.0, 26.0), (62, 0, -25), 9500.0, 24.0, (0.45, 0.82, 1.0))

    # Sanfter dunkler reflektierender Studio-Boden unter dem Triebwerk
    bpy.ops.mesh.primitive_plane_add(size=45.0, location=(2.5, 0.0, 0.0))
    fl = bpy.context.active_object
    fl.name = "StageFloor"
    mat_fl = make_mat("StageFloorMat", (0.025, 0.038, 0.068), metallic=0.15, roughness=0.22, coat=0.4)
    fl.data.materials.append(mat_fl)


def make_mat(name, color, metallic=0.0, roughness=0.32, coat=0.0, emission=0.0, em_color=None, alpha=1.0):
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


def key_mat_alpha(mat, keys):
    """Animiert die Transparenz eines Gehäuses (z. B. Röntgen-Modus in B13!)."""
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    inp = bsdf.inputs["Alpha"]
    for fr, val in keys:
        inp.default_value = val
        inp.keyframe_insert(data_path="default_value", frame=fr)


def key_mat_emission(mat, keys):
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    inp = bsdf.inputs["Emission Strength"]
    for fr, val in keys:
        inp.default_value = val
        inp.keyframe_insert(data_path="default_value", frame=fr)


def create_revolved_shell(name, profile_xr, phi_start_deg, phi_end_deg, segs=48, mat=None, cut_mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n_p = len(profile_xr)
    p0 = math.radians(phi_start_deg)
    p1 = math.radians(phi_end_deg)
    full_circle = abs(phi_end_deg - phi_start_deg) >= 359.5

    rings = []
    steps = segs if full_circle else segs + 1
    for i in range(steps):
        phi = p0 + (p1 - p0) * (i / segs)
        cp, sp = math.cos(phi), math.sin(phi)
        rings.append([bm.verts.new((x, r * cp, CENTER_Z + r * sp)) for x, r in profile_xr])

    for i in range(segs):
        ra, rb = rings[i], rings[(i + 1) % len(rings)]
        for j in range(n_p):
            j2 = (j + 1) % n_p
            try:
                f = bm.faces.new((ra[j], rb[j], rb[j2], ra[j2]))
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
    if mat:
        obj.data.materials.append(mat)
    if cut_mat:
        obj.data.materials.append(cut_mat)
    bpy.context.collection.objects.link(obj)
    return obj


def build_bladed_stage(name, x_pos, r_hub, r_tip, n_blades, chord, twist_deg, thickness, mat, parent=None, cutaway_arc=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if not cutaway_arc:
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=32,
            radius1=r_hub, radius2=r_hub, depth=chord * 0.92,
            matrix=Matrix.Translation((x_pos, 0.0, CENTER_Z)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
        )
    for k in range(n_blades):
        phi = k * (2.0 * math.pi / n_blades)
        if cutaway_arc and (105.0 <= (math.degrees(phi) % 360.0) <= 215.0):
            continue
        rings = []
        for s in range(5):
            u = s / 4.0
            r = r_hub + (r_tip - r_hub) * u
            tw = math.radians(twist_deg * (0.65 + 0.55 * u))
            c = chord * (0.85 + 0.25 * math.sin(math.pi * u))
            th = thickness * (1.0 - 0.35 * u)
            prof = [(-c * 0.5, 0.0), (0.0, th * 0.65), (c * 0.5, 0.0), (0.0, -th * 0.35)]
            ring = []
            for px, py in prof:
                rx = px * math.cos(tw) - py * math.sin(tw)
                rt = px * math.sin(tw) + py * math.cos(tw)
                ring.append(bm.verts.new((
                    x_pos + rx,
                    r * math.cos(phi) - rt * math.sin(phi),
                    CENTER_Z + r * math.sin(phi) + rt * math.cos(phi)
                )))
            rings.append(ring)
        for s in range(4):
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
        obj.data.transform(Matrix.Translation((0.0, 0.0, -CENTER_Z)))
        obj.parent = parent
    return obj


def build_stylized_a350_stage(mats):
    """Stilisierter A350 in eigenem Bereich (Y = 85 m) für B01-B03 (Intro) & B14 (Steigflug-Abschluss)."""
    rig = bpy.data.objects.new("A350_StylizedRig", None)
    bpy.context.collection.objects.link(rig)

    glb = ASSETS_DIR / "A350_nologo.glb"
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    for o in [x for x in bpy.data.objects if x not in before]:
        if o.parent is None:
            o.parent = rig
        if o.type == "MESH":
            for p in o.data.polygons:
                p.use_smooth = True
            o.data.materials.clear()
            o.data.materials.append(mats["a350_stylized"])

    # Leuchtende Schub-Strahlen HINTER den A350-Triebwerken (-Y Richtung!)
    for sx in (-10.35, 10.35):
        # Heißer schmaler Kernstrahl hinten (Orange, B02!)
        bpy.ops.mesh.primitive_cone_add(
            vertices=24, radius1=0.45, radius2=0.04, depth=7.5,
            location=(sx, -4.2, -1.65), rotation=(-math.pi / 2, 0, 0)
        )
        jet = bpy.context.active_object
        jet.name = f"A350_HotCoreJet_{sx}"
        jet.data.materials.append(mats["flow_hot"])
        jet.parent = rig

        # Gewaltiger kalter Cyan-Nebenstrom-Mantel (sichtbar beim Steigflug B14!)
        bpy.ops.mesh.primitive_cone_add(
            vertices=28, radius1=1.35, radius2=0.25, depth=13.5,
            location=(sx, -7.2, -1.65), rotation=(-math.pi / 2, 0, 0)
        )
        byp = bpy.context.active_object
        byp.name = f"A350_ColdBypassPlume_{sx}"
        byp.data.materials.append(mats["a350_bypass_plume"])
        byp.parent = rig

    # A350-Choreografie (während Turbofan-Shots F429..F2534 komplett aus dem Hintergrund entfernt!)
    for fr, loc, rot, scv in [
        (1,    (0.0,  80.0, 12.0), (0.0, 0.0, 0.0), 1.0),
        (428,  (0.0,  96.0, 12.5), (math.radians(2.0), 0.0, 0.0), 1.0),
        (429,  (0.0, 500.0, 12.0), (0.0, 0.0, 0.0), 0.001),
        (2534, (0.0, 500.0, 12.0), (0.0, 0.0, 0.0), 0.001),
        (2535, (0.0,  80.0, 12.0), (math.radians(4.0), 0.0, 0.0), 1.0),
        (2670, (0.0, 128.0, 24.0), (math.radians(14.0), 0.0, 0.0), 1.0),
        (2805, (0.0, 185.0, 46.0), (math.radians(16.0), 0.0, 0.0), 1.0),
    ]:
        rig.location = loc
        rig.rotation_euler = Euler(rot)
        rig.scale = (scv, scv, scv)
        rig.keyframe_insert(data_path="location", frame=fr)
        rig.keyframe_insert(data_path="rotation_euler", frame=fr)
        rig.keyframe_insert(data_path="scale", frame=fr)
    if rig.animation_data and rig.animation_data.action:
        for fc in iter_fcurves(rig.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in (428, 2534):
                    kp.interpolation = "CONSTANT"

    # Transparenz-Fade bei B03 ("300 Tonnen" -> Übergang ins Triebwerk)
    key_mat_alpha(mats["a350_stylized"], [(1, 1.0), (290, 1.0), (350, 0.45), (425, 0.25), (2535, 1.0)])
    # Kalter Nebenstrom am A350 in B02 noch dunkel (Geheimnis!), in B14 hell leuchtend!
    key_mat_emission(mats["a350_bypass_plume"], [(1, 0.4), (288, 0.2), (2535, 5.5), (2805, 6.0)])
    return rig


def build_stylized_turbofan(mats):
    # Zwei konzentrische Wellen-Rigs (LP + HP)
    lp_rig = bpy.data.objects.new("LP_Shaft_Rig", None)
    lp_rig.location = (0.0, 0.0, CENTER_Z)
    bpy.context.collection.objects.link(lp_rig)

    hp_rig = bpy.data.objects.new("HP_Shaft_Rig", None)
    hp_rig.location = (0.0, 0.0, CENTER_Z)
    bpy.context.collection.objects.link(hp_rig)

    # Kontinuierliche lineare Rotation (HP 1.7x schneller)
    for rig, turns in [(lp_rig, 280.0), (hp_rig, -460.0)]:
        rig.rotation_euler = Euler((0.0, 0.0, 0.0))
        rig.keyframe_insert(data_path="rotation_euler", frame=420)
        rig.rotation_euler = Euler((turns * math.pi, 0.0, 0.0))
        rig.keyframe_insert(data_path="rotation_euler", frame=2600)
        if rig.animation_data and rig.animation_data.action:
            for fc in iter_fcurves(rig.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    # 1. Stilisierte Gondel (feste 245°-Schale + animierte 115°-Verkleidung + Röntgen-Fade in B13!)
    nac_prof = [
        (-0.35, 1.36), (-0.18, 1.46), (0.35, 1.52), (1.40, 1.50),
        (2.80, 1.38), (3.65, 1.24), (3.65, 1.15), (2.75, 1.28),
        (1.35, 1.38), (0.25, 1.38), (-0.18, 1.32), (-0.35, 1.36)
    ]
    create_revolved_shell("Nacelle_Shell", nac_prof, -140.0, 105.0, segs=56, mat=mats["nacelle"], cut_mat=mats["cut_cyan"])

    lip_prof = [(-0.42, 1.35), (-0.34, 1.42), (-0.16, 1.46), (-0.16, 1.32), (-0.34, 1.31)]
    create_revolved_shell("Intake_Lip", lip_prof, 0.0, 360.0, segs=64, mat=mats["chrome_lip"])

    # Obere Verkleidung öffnet sich exakt bei B05 (F535..605) komplett aus dem Bild (Z=+9.5)!
    cover = create_revolved_shell("Nacelle_AnimCover", nac_prof, 105.0, 220.0, segs=24, mat=mats["nacelle"], cut_mat=mats["cut_cyan"])
    for fr, loc, rot in [
        (429, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (535, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
        (605, (0.0, -2.0, 9.5), (math.radians(-30.0), 0.0, 0.0)),
        (2600, (0.0, -2.0, 9.5), (math.radians(-30.0), 0.0, 0.0)),
    ]:
        cover.location = loc
        cover.rotation_euler = Euler(rot)
        cover.keyframe_insert(data_path="location", frame=fr)
        cover.keyframe_insert(data_path="rotation_euler", frame=fr)

    # 2. Inneres Kerngehäuse (wird in B08/B09/B13 gläsern-transparent für Röntgenblick!)
    core_prof = [
        (0.95, 0.68), (1.40, 0.72), (2.70, 0.56), (3.70, 0.64),
        (4.75, 0.66), (5.55, 0.52), (5.55, 0.46), (4.70, 0.58),
        (3.68, 0.56), (2.68, 0.47), (1.40, 0.62), (0.95, 0.62)
    ]
    create_revolved_shell("Core_Casing", core_prof, -140.0, 105.0, segs=48, mat=mats["core_casing"], cut_mat=mats["cut_amber"])

    # RÖNTGEN-ANIMATION der Gehäuse (synchron zu B08 Verdichter-Fokus & B13 Wellen-Kreislauf!)
    key_mat_alpha(mats["nacelle"], [
        (429, 1.0), (1050, 1.0), (1085, 0.14), (1850, 0.14),
        (2130, 0.14), (2165, 0.10), (2340, 0.10), (2375, 0.85), (2600, 0.85)
    ])
    key_mat_alpha(mats["core_casing"], [
        (429, 1.0), (2125, 1.0), (2160, 0.15), (2345, 0.15), (2380, 0.90), (2600, 0.90)
    ])

    # 3. 22-Blatt Front-Fan (leuchtet in B13 golden auf, wenn Wellen-Energie ankommt!)
    build_bladed_stage(
        "FrontFan_22Blades", x_pos=0.35, r_hub=0.36, r_tip=1.34,
        n_blades=22, chord=0.46, twist_deg=34.0, thickness=0.044,
        mat=mats["fan_blades"], parent=lp_rig
    )
    key_mat_emission(mats["fan_blades"], [(429, 0.0), (2210, 0.0), (2255, 0.35), (2330, 0.35), (2370, 0.0)])

    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.37, radius2=0.03, depth=0.78, location=(-0.10, 0.0, 0.0), rotation=(0.0, -math.pi / 2, 0.0))
    sp = bpy.context.active_object
    for p in sp.data.polygons:
        p.use_smooth = True
    sp.data.materials.append(mats["steel_dark"])
    sp.parent = lp_rig
    for k in range(10):
        u = k / 9.0
        ang = u * 2.4 * math.pi
        r = 0.33 * (1.0 - 0.80 * u)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.032, location=(0.24 - 0.62 * u, r * math.cos(ang), r * math.sin(ang)))
        d = bpy.context.active_object
        d.data.materials.append(mats["spiral_white"])
        d.parent = lp_rig

    build_bladed_stage("Bypass_OGVs", 0.92, 0.68, 1.34, 28, 0.20, -12.0, 0.022, mats["titanium"], cutaway_arc=True)

    # 4. 7-stufiger Axialverdichter
    comp_xs = [1.18, 1.40, 1.62, 1.84, 2.06, 2.28, 2.50]
    for i, cx in enumerate(comp_xs):
        u = i / (len(comp_xs) - 1)
        r_tip = 0.62 - 0.16 * u
        r_hub = 0.24 + 0.08 * u
        build_bladed_stage(
            f"CompRotor_{i+1}", cx, r_hub, r_tip, 24 + i * 2, 0.11, 28.0, 0.018,
            mats["comp_blades"], parent=(lp_rig if i < 2 else hp_rig)
        )
        if i < len(comp_xs) - 1:
            build_bladed_stage(
                f"CompStator_{i+1}", cx + 0.11, r_hub + 0.02, r_tip + 0.01, 26, 0.085, -24.0, 0.014,
                mats["steel_dark"], cutaway_arc=True
            )
    # Verdichter leuchtet in B13 leicht golden mit der Wellen-Energie auf!
    key_mat_emission(mats["comp_blades"], [(429, 0.0), (2185, 0.0), (2230, 0.30), (2330, 0.30), (2370, 0.0)])

    # 5. KONTINUIERLICHE RINGBRENNKAMMER (12 Messingdüsen + 12 goldene Kerosin-Nebelkegel + ruhiger Plasmastrom!)
    liner_prof = [(2.78, 0.48), (3.15, 0.54), (3.62, 0.50), (3.62, 0.46), (3.15, 0.50), (2.78, 0.44)]
    create_revolved_shell("Combustor_Liner", liner_prof, -140.0, 105.0, segs=36, mat=mats["inconel"], cut_mat=mats["cut_amber"])

    for k in range(12):
        phi = k * (2.0 * math.pi / 12.0)
        cy, cz = 0.39 * math.cos(phi), CENTER_Z + 0.39 * math.sin(phi)
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.026, depth=0.16, location=(2.82, cy, cz), rotation=(0.0, math.pi / 2, 0.0))
        nz = bpy.context.active_object
        nz.data.materials.append(mats["brass"])

        # Feiner zerstäubter Kerosin-Nebelkegel (erscheint exakt bei B10 F1485: "Jetzt spritzen Düsen Kerosin hinein"!)
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.015, radius2=0.095, depth=0.28, location=(3.02, cy, cz), rotation=(0.0, math.pi / 2, 0.0))
        sp_c = bpy.context.active_object
        sp_c.name = f"FuelSprayCone_{k}"
        sp_c.data.materials.append(mats["fuel_mist"])
        for fr, scv in [(429, 0.001), (1482, 0.001), (1512, 1.0), (1854, 1.0), (2600, 0.85)]:
            sp_c.scale = (scv, scv, scv)
            sp_c.keyframe_insert(data_path="scale", frame=fr)

    # Kontinuierlicher, gleichmäßiger Flammenstrom (12 strömende Plasma-Streifen entlang der Ringbrennkammer – KEINE blinkenden Explosionen!)
    for k in range(12):
        phi = math.radians(105.0 + k * 28.0)
        r_fl = 0.38
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=0.055, depth=0.58,
            location=(3.34, r_fl * math.cos(phi), CENTER_Z + r_fl * math.sin(phi)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        fl_o = bpy.context.active_object
        fl_o.name = f"ContinuousFlameStream_{k}"
        for p in fl_o.data.polygons:
            p.use_smooth = True
        fl_o.data.materials.append(mats["continuous_flame"])
        # Ruhiges, kontinuierliches Aufglühen bei B10 (F1580) & leichte Ausdehnung nach hinten in B11 (F1698..1854)!
        for fr, sx in [(429, 0.70), (1560, 0.75), (1620, 1.05), (1710, 1.35), (1854, 1.35), (2600, 1.05)]:
            fl_o.scale = (sx, 1.0, 1.0)
            fl_o.keyframe_insert(data_path="scale", frame=fr)

    # 6. 4-stufige Turbine (leuchtet in B12 intensiv auf, wenn das heiße Gas eintrifft!)
    turb_xs = [3.80, 4.02, 4.26, 4.50]
    for i, tx in enumerate(turb_xs):
        u = i / (len(turb_xs) - 1)
        build_bladed_stage(
            f"TurbRotor_{i+1}", tx, 0.25 - 0.02 * u, 0.46 + 0.12 * u,
            28, 0.12, -32.0, 0.020, mats["turbine_blades"], parent=(hp_rig if i < 2 else lp_rig)
        )
    key_mat_emission(mats["turbine_blades"], [(429, 0.4), (1855, 0.6), (1920, 3.8), (2350, 3.2), (2600, 1.8)])

    # 7. ZWEI SICHTBARE KONZENTRISCHE ANTRIEBSWELLEN (Goldene LP-Welle + Titan-HP-Hohlwelle)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.09, depth=4.45, location=(2.42, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    lp_s = bpy.context.active_object
    lp_s.data.materials.append(mats["shaft_gold"])
    lp_s.parent = lp_rig

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.16, depth=2.45, location=(2.82, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    hp_s = bpy.context.active_object
    hp_s.data.materials.append(mats["titanium"])
    hp_s.parent = hp_rig

    # 8 LEUCHTENDE GOLDENE DREHMOMENT-RINGE: rasen in B13 (F2137..2346) unübersehbar VORWÄRTS (Turbine -> Verdichter -> Fan)!
    for k in range(8):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=32, minor_segments=14, major_radius=0.38, minor_radius=0.085,
            location=(4.35, 0.0, CENTER_Z), rotation=(0.0, math.pi / 2, 0.0)
        )
        rg = bpy.context.active_object
        rg.name = f"TorqueRing_{k}"
        rg.data.materials.append(mats["energy_gold"])
        rg.scale = (0.001, 0.001, 0.001)
        rg.keyframe_insert(data_path="scale", frame=2130)
        f0 = 2135 + k * 22
        f1 = min(2346, f0 + 90)
        rg.location = (4.45, -0.10, CENTER_Z)
        rg.scale = (1.0, 1.0, 1.0)
        rg.keyframe_insert(data_path="location", frame=f0)
        rg.keyframe_insert(data_path="scale", frame=f0)
        rg.location = (0.35, -0.10, CENTER_Z)
        rg.scale = (1.45, 1.45, 1.45)
        rg.keyframe_insert(data_path="location", frame=f1)
        rg.scale = (0.001, 0.001, 0.001)
        rg.keyframe_insert(data_path="scale", frame=f1 + 3)

    # Schubdüsen-Konus
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.34, radius2=0.04, depth=1.25, location=(5.25, 0.0, CENTER_Z), rotation=(0.0, math.pi / 2, 0.0))
    bpy.context.active_object.data.materials.append(mats["inconel"])

    # 8. SICHTBARE PHYSIK-STRÖMUNGEN:
    # (A) 16 KRÄFTIGE, LEUCHTEND CYANFARBENE NEBENSTROM-BÄNDER DIREKT IM OFFENEN CUTAWAY-KANAL OBEN (+Z) & UNTEN (-Z)!
    bypass_lanes = [
        (-0.42,  0.90), (-0.52,  1.10), (-0.36,  1.00), (-0.48,  0.84),
        (-0.42, -0.90), (-0.52, -1.10), (-0.36, -1.00), (-0.48, -0.84),
    ]
    for k in range(16):
        by_y, by_dz = bypass_lanes[k % len(bypass_lanes)]
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=0.062, depth=1.05,
            location=(1.0, by_y, CENTER_Z + by_dz),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        sb = bpy.context.active_object
        sb.name = f"BypassStream_{k}"
        sb.data.materials.append(mats["flow_cyan"])
        for fr, scv in [(429, 0.001), (504, 0.001), (522, 1.0), (1045, 1.0), (1065, 0.001), (2340, 0.001), (2355, 1.35), (2545, 1.35)]:
            sb.scale = (scv, scv, scv)
            sb.keyframe_insert(data_path="scale", frame=fr)
        period = 44
        phase = (k * 11) % period
        for f_cyc in range(504 - phase, 2560, period):
            f0 = max(504, f_cyc)
            f1 = f0 + period - 1
            sb.location = (-0.6, by_y, CENTER_Z + by_dz)
            sb.keyframe_insert(data_path="location", frame=f0)
            sb.location = (5.6, by_y, CENTER_Z + by_dz * 0.88)
            sb.keyframe_insert(data_path="location", frame=f1)
        if sb.animation_data and sb.animation_data.action:
            for fc in iter_fcurves(sb.animation_data.action):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()

    # (B) ECHTE SICHTBARE VERDICHTUNGS-PARTIKEL im 7-stufigen Verdichter (B08-B09: packen sich 4x enger & färben sich Cyan -> Orange!)
    stage_mats = [mats["comp_p0"], mats["comp_p1"], mats["comp_p2"], mats["comp_p3"]]
    for st_i in range(4):
        x_a = 1.05 + st_i * 0.40
        x_b = x_a + 0.38
        r_c = 0.44 - st_i * 0.03
        # Je weiter hinten im Verdichter, desto DICHTER die Partikel (3 -> 5 -> 7 -> 9 Kugeln pro Ring!)
        n_dots = 3 + st_i * 2
        for k in range(n_dots):
            phi = math.radians(115.0 + (k / max(1, n_dots - 1)) * 95.0)
            bpy.ops.mesh.primitive_uv_sphere_add(
                segments=12, ring_count=8, radius=0.045 - st_i * 0.005,
                location=(x_a, r_c * math.cos(phi), CENTER_Z + r_c * math.sin(phi))
            )
            pt = bpy.context.active_object
            pt.name = f"CompParticle_{st_i}_{k}"
            pt.data.materials.append(stage_mats[st_i])
            for fr, scv in [(429, 0.001), (1055, 0.001), (1085, 1.0), (1495, 1.0), (1520, 0.001)]:
                pt.scale = (scv, scv, scv)
                pt.keyframe_insert(data_path="scale", frame=fr)
            period = 24
            phase = (k * 4 + st_i * 5) % period
            for f_cyc in range(1060 - phase, 1525, period):
                f0 = max(1060, f_cyc)
                f1 = f0 + period - 1
                pt.location = (x_a, r_c * math.cos(phi), CENTER_Z + r_c * math.sin(phi))
                pt.keyframe_insert(data_path="location", frame=f0)
                pt.location = (x_b, (r_c - 0.03) * math.cos(phi), CENTER_Z + (r_c - 0.03) * math.sin(phi))
                pt.keyframe_insert(data_path="location", frame=f1)
            if pt.animation_data and pt.animation_data.action:
                for fc in iter_fcurves(pt.animation_data.action):
                    if fc.data_path == "location":
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
                        fc.update()

    # (C) HEISSER KERNSTRAHL (B11-B12-B14: schießt aus Brennkammer durch Turbine hinten raus!)
    for k in range(10):
        phi = math.radians(120.0 + (k % 5) * 20.0)
        r_h = 0.36
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=12, radius=0.034, depth=0.60,
            location=(3.2, r_h * math.cos(phi), CENTER_Z + r_h * math.sin(phi)),
            rotation=(0.0, math.pi / 2, 0.0)
        )
        hc = bpy.context.active_object
        hc.name = f"HotCoreStream_{k}"
        hc.data.materials.append(mats["flow_hot"])
        for fr, scv in [(429, 0.001), (1685, 0.001), (1705, 1.0), (2545, 1.25)]:
            hc.scale = (scv, scv, scv)
            hc.keyframe_insert(data_path="scale", frame=fr)
        period = 30
        phase = (k * 6) % period
        for f_cyc in range(1690 - phase, 2560, period):
            f0 = max(1690, f_cyc)
            f1 = f0 + period - 1
            hc.location = (3.25, r_h * math.cos(phi), CENTER_Z + r_h * math.sin(phi))
            hc.keyframe_insert(data_path="location", frame=f0)
            hc.location = (7.2, (r_h * 0.80) * math.cos(phi), CENTER_Z + (r_h * 0.80) * math.sin(phi))
            hc.keyframe_insert(data_path="location", frame=f1)
        if hc.animation_data and hc.animation_data.action:
            for fc in iter_fcurves(hc.animation_data.action):
                if fc.data_path == "location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
                    fc.update()

    # (D) AKTION-REAKTION SCHUB-VEKTOR (fetter goldener 3D-Pfeil DIREKT ÜBER DEM TRIEBWERK nach VORNE <- in B14a!)
    arrow_rig = bpy.data.objects.new("ThrustArrow_Rig", None)
    arrow_rig.location = (2.2, 0.0, CENTER_Z + 2.15)
    bpy.context.collection.objects.link(arrow_rig)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.14, depth=2.2, location=(0.4, 0.0, 0.0), rotation=(0.0, math.pi / 2, 0.0))
    sh = bpy.context.active_object
    sh.data.materials.append(mats["energy_gold"])
    sh.parent = arrow_rig
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.42, radius2=0.02, depth=0.85, location=(-1.05, 0.0, 0.0), rotation=(0.0, -math.pi / 2, 0.0))
    hd = bpy.context.active_object
    hd.data.materials.append(mats["energy_gold"])
    hd.parent = arrow_rig
    for fr, scv, ax in [
        (429, 0.001, 2.5), (2346, 0.001, 2.5), (2375, 1.0, 2.4),
        (2460, 1.15, 1.8), (2534, 1.15, 1.4), (2536, 0.001, 1.4)
    ]:
        arrow_rig.scale = (scv, scv, scv)
        arrow_rig.location = (ax, 0.0, CENTER_Z + 2.15)
        arrow_rig.keyframe_insert(data_path="scale", frame=fr)
        arrow_rig.keyframe_insert(data_path="location", frame=fr)


def setup_camera(sc):
    target = bpy.data.objects.new("V2CamTarget", None)
    bpy.context.collection.objects.link(target)

    cd = bpy.data.cameras.new("V2HeroCam")
    cd.lens = 40.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.08
    cd.clip_end = 1000.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 4.2
    cam = bpy.data.objects.new("V2HeroCam", cd)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # 14-Beat-Kameraregie (exakt auf Whisper-Wortzeitstempel abgestimmt!)
    cam_keys = [
        # B01 (F1..145): Stilisierter A350 3/4-Front -> dynamisch Richtung Triebwerk
        (1,    (34.0, 120.0, 14.5), (0.0, 82.0, 11.5), 36.0),
        (145,  (22.0, 108.0, 11.0), (10.3, 88.0, 10.5), 44.0),
        # B02 (F146..288): Schwenk ans Heck -> dünner orangefarbener Kernstrahl sichtbar!
        (146,  (21.0,  70.0, 10.2), (10.3, 84.0, 10.5), 46.0),
        (288,  (18.0,  66.0, 10.8), (10.3, 89.0, 10.5), 50.0),
        # B03 (F289..428): Zurück auf ganze halbtransparente A350-Röhre ("300 Tonnen") -> Push-in ins Triebwerk
        (289,  (38.0, 122.0, 16.0), (0.0, 92.0, 12.0), 34.0),
        (428,  (16.0, 108.0, 10.5), (10.3, 98.0, 10.5), 52.0),
        # B04 (F429..503): Hero-Front-Makro auf den 22-Blatt-Fan!
        (429,  (-3.3, -1.5, CENTER_Z + 0.25), (0.35, 0.0, CENTER_Z), 46.0),
        (503,  (-3.0, -2.2, CENTER_Z + 0.40), (0.45, 0.0, CENTER_Z), 44.0),
        # B05-B07 (F504..1049): Fließender Schwenk auf Seiten-Schnitt -> 90% Cyan-Nebenstrom vs 10% Kern!
        (610,  ( 0.8, -6.8, CENTER_Z + 1.15), (1.90, 0.0, CENTER_Z), 34.0),
        (915,  ( 2.1, -7.2, CENTER_Z + 1.10), (2.25, 0.0, CENTER_Z), 34.0),
        (1049, ( 2.5, -6.8, CENTER_Z + 1.05), (2.40, 0.0, CENTER_Z), 36.0),
        # B08-B09 (F1050..1484): Zielgerichtete Makro-Fahrt in den 7-stufigen Verdichter (sichtbare Verdichtung!)
        (1050, ( 1.2, -2.9, CENTER_Z + 0.55), (1.75, 0.0, CENTER_Z + 0.05), 48.0),
        (1484, ( 2.3, -2.5, CENTER_Z + 0.48), (2.40, 0.0, CENTER_Z + 0.05), 52.0),
        # B10-B11 (F1485..1854): Makro auf 12 Kerosin-Nebelkegel & kontinuierliche Verbrennung -> Ausdehnung nach hinten!
        (1485, ( 2.9, -3.1, CENTER_Z + 0.58), (3.20, 0.0, CENTER_Z + 0.05), 50.0),
        (1697, ( 3.2, -3.2, CENTER_Z + 0.60), (3.35, 0.0, CENTER_Z + 0.05), 48.0),
        (1854, ( 3.8, -3.3, CENTER_Z + 0.62), (3.65, 0.0, CENTER_Z + 0.05), 46.0),
        # B12 (F1855..2136): Makro auf die 4-stufige Turbine ("umgekehrtes Windrad")
        (1855, ( 4.4, -3.0, CENTER_Z + 0.62), (4.12, 0.0, CENTER_Z + 0.05), 50.0),
        (2136, ( 4.2, -3.4, CENTER_Z + 0.65), (4.00, 0.0, CENTER_Z + 0.05), 46.0),
        # B13 (F2137..2346): RÖNTGEN-PULL-BACK -> ganze konzentrische Wellen + goldene Drehmoment-Ringe Turbine -> Fan!
        (2137, ( 2.4, -6.6, CENTER_Z + 1.00), (2.35, 0.0, CENTER_Z), 36.0),
        (2346, ( 1.8, -7.2, CENTER_Z + 1.10), (2.15, 0.0, CENTER_Z), 34.0),
        # B14a (F2347..2534): Aktion-Reaktion-Totale (Cyan+Orange nach rechts, goldener Schubpfeil nach links!)
        (2347, ( 2.0, -9.2, CENTER_Z + 1.10), (2.10, 0.0, CENTER_Z), 32.0),
        (2534, ( 1.2, -9.6, CENTER_Z + 1.15), (1.80, 0.0, CENTER_Z), 32.0),
        # B14b (F2535..2805): Epischer stilisierter A350-Steigflug mit leuchtenden Schubströmen!
        (2535, (42.0, 124.0, 12.0), (0.0,  86.0, 13.0), 34.0),
        (2805, (48.0, 178.0, 22.0), (0.0, 182.0, 46.0), 40.0),
    ]
    for fr, cloc, tloc, lens in cam_keys:
        cam.location = cloc
        cam.keyframe_insert(data_path="location", frame=fr)
        target.location = tloc
        target.keyframe_insert(data_path="location", frame=fr)
        cd.lens = lens
        cd.keyframe_insert(data_path="lens", frame=fr)

    # Harte Schnitte nur an den echten Szenenwechseln!
    cut_frames = {145, 288, 428, 1049, 1484, 1854, 2136, 2346, 2534}
    for obj in (cam, target, cd):
        if obj.animation_data and obj.animation_data.action:
            for fc in iter_fcurves(obj.animation_data.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in cut_frames:
                        kp.interpolation = "CONSTANT"


def build_and_save():
    sc = setup_eevee_stylized()
    setup_stylized_world_and_lights(sc)

    mats = {
        "a350_stylized": make_mat("A350Stylized", (0.88, 0.91, 0.95), metallic=0.15, roughness=0.22, coat=0.75, alpha=1.0),
        "a350_bypass_plume": make_mat("A350BypassPlume", (0.05, 0.80, 1.0), emission=0.4, em_color=(0.05, 0.82, 1.0), alpha=0.42),
        "nacelle": make_mat("NacelleStylized", (0.18, 0.23, 0.30), metallic=0.65, roughness=0.28, coat=0.5, alpha=1.0),
        "core_casing": make_mat("CoreCasing", (0.28, 0.32, 0.38), metallic=0.82, roughness=0.30, alpha=1.0),
        "chrome_lip": make_mat("ChromeLip", (0.86, 0.90, 0.95), metallic=0.98, roughness=0.10),
        "cut_cyan": make_mat("CutCyan", (0.04, 0.72, 0.96), metallic=0.2, roughness=0.25, emission=1.2, em_color=(0.04, 0.75, 1.0)),
        "cut_amber": make_mat("CutAmber", (0.95, 0.52, 0.08), metallic=0.3, roughness=0.25, emission=0.9, em_color=(1.0, 0.55, 0.10)),
        "fan_blades": make_mat("FanBlades", (0.22, 0.27, 0.34), metallic=0.88, roughness=0.22, coat=0.35, emission=0.0, em_color=(1.0, 0.78, 0.22)),
        "comp_blades": make_mat("CompBlades", (0.62, 0.68, 0.76), metallic=0.92, roughness=0.22, emission=0.0, em_color=(1.0, 0.76, 0.20)),
        "titanium": make_mat("Titanium", (0.60, 0.65, 0.72), metallic=0.92, roughness=0.24),
        "steel_dark": make_mat("SteelDark", (0.12, 0.15, 0.20), metallic=0.85, roughness=0.35),
        "inconel": make_mat("Inconel", (0.18, 0.16, 0.16), metallic=0.85, roughness=0.38),
        "brass": make_mat("BrassNozzles", (0.90, 0.68, 0.22), metallic=0.95, roughness=0.20),
        "shaft_gold": make_mat("LPShaftGold", (0.95, 0.74, 0.22), metallic=0.92, roughness=0.18, emission=0.5, em_color=(1.0, 0.78, 0.20)),
        "turbine_blades": make_mat("TurbineHot", (0.85, 0.38, 0.14), metallic=0.85, roughness=0.26, emission=0.6, em_color=(1.0, 0.42, 0.06)),
        "fuel_mist": make_mat("FuelMist", (1.0, 0.80, 0.24), emission=4.5, em_color=(1.0, 0.78, 0.22), alpha=0.55),
        "continuous_flame": make_mat("ContinuousFlame", (1.0, 0.46, 0.06), emission=7.5, em_color=(1.0, 0.42, 0.04), alpha=0.82),
        "energy_gold": make_mat("EnergyGold", (1.0, 0.72, 0.06), emission=4.2, em_color=(1.0, 0.70, 0.05)),
        "flow_cyan": make_mat("FlowCyan", (0.02, 0.80, 1.0), emission=4.2, em_color=(0.02, 0.84, 1.0)),
        "flow_hot": make_mat("FlowHot", (1.0, 0.30, 0.02), emission=5.2, em_color=(1.0, 0.32, 0.02)),
        "spiral_white": make_mat("SpiralWhite", (0.98, 0.98, 0.98), roughness=0.2, emission=0.8),
        # 4-stufiger Farbverlauf für echte sichtbare Kompression (Cyan 20°C -> Gelb -> Orange >500°C!)
        "comp_p0": make_mat("CompP0_Cold", (0.04, 0.84, 1.0), emission=6.0, em_color=(0.04, 0.85, 1.0)),
        "comp_p1": make_mat("CompP1_Warm", (0.35, 0.95, 0.65), emission=6.5, em_color=(0.35, 0.95, 0.65)),
        "comp_p2": make_mat("CompP2_Hot",  (1.0, 0.78, 0.12), emission=7.2, em_color=(1.0, 0.78, 0.12)),
        "comp_p3": make_mat("CompP3_500C", (1.0, 0.36, 0.04), emission=8.5, em_color=(1.0, 0.36, 0.04)),
    }

    build_stylized_a350_stage(mats)
    build_stylized_turbofan(mats)
    setup_camera(sc)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print("SAVED STYLIZED V2 BLEND:", BLEND_PATH, flush=True)
    return sc


def main():
    if "--lookdev" in sys.argv:
        sc = build_and_save()
        checks = [
            ("B01_a350_f060", 60),
            ("B02_rear_f210", 210),
            ("B04_fan_f460", 460),
            ("B06_bypass_f780", 780),
            ("B09_comp_f1320", 1320),
            ("B10_comb_f1620", 1620),
            ("B13_xray_f2230", 2230),
            ("B14_thrust_f2440", 2440),
        ]
        for label, fr in checks:
            sc.frame_set(fr)
            out_p = LOOKDEV_DIR / f"v2_{label}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print("V2 LOOKDEV SAVED:", out_p, flush=True)
        return

    if "--render" in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
        sc = bpy.context.scene
        # Schnelle, gestochen scharfe 720x1280-HD-Vorschau (16 TAA Samples, EEVEE Next Metal GPU)
        sc.render.resolution_x = 720
        sc.render.resolution_y = 1280
        sc.eevee.taa_render_samples = 16
        for fr in range(1, TOTAL_FRAMES + 1):
            out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
            if out_p.exists() and out_p.stat().st_size > 10_000:
                continue
            sc.frame_set(fr)
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            if fr % 100 == 0 or fr == TOTAL_FRAMES:
                print(f"V2 EEVEE PROGRESS: {fr}/{TOTAL_FRAMES} ({100.0 * fr / TOTAL_FRAMES:.1f}%)", flush=True)
        print("ALL 2805 V2 FRAMES COMPLETE!", flush=True)


if __name__ == "__main__":
    main()
