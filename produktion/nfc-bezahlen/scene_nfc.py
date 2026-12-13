"""Wisonaut Clip 04 (Paket-02): Kontaktloses Bezahlen (NFC · 13,56 MHz).
Realistische 3D-Alltags-Technik in Blender 5.2 (EEVEE + 2K Studio-HDRI + OpenImageDenoise + Cyan-Akzent).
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


TEX_DIR = Path("/Volumes/T7/Technik-Ausgaben/nfc-short/textures")


def make_image_mat(name: str, img_path: Path, roughness: float = 0.24, metallic: float = 0.08, emit_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.12

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(img_path), check_existing=True)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_uv_plane(name: str, loc, size_x: float, size_y: float, mat, rot=(0, 0, 0), parent=None):
    """Erstellt eine saubere UV-gemappte Fläche (0..1) für scharfe 2K-Karten- und Display-Texturen."""
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_x, size_y, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_rounded_rect_coil(name_prefix: str, cx: float, cy: float, cz: float, w: float, h: float, r: float, turns: int, pitch: float, wire_r: float, mat, parent=None):
    """Baut eine realistische, mehrlagige flache Kupfer-Antennenspule (gerundetes Rechteck)."""
    objs = []
    segs_corner = 7
    outer_pts = []
    for t_i in range(turns):
        inset = t_i * pitch
        hw = max(0.01, w * 0.5 - inset)
        hh = max(0.01, h * 0.5 - inset)
        cr = max(0.005, r - inset)
        pts = []
        corners = [
            (hw - cr, hh - cr, 0.0, math.pi * 0.5),
            (-hw + cr, hh - cr, math.pi * 0.5, math.pi),
            (-hw + cr, -hh + cr, math.pi, math.pi * 1.5),
            (hw - cr, -hh + cr, math.pi * 1.5, math.pi * 2.0),
        ]
        for ccx, ccy, a0, a1 in corners:
            for k in range(segs_corner):
                ang = a0 + (a1 - a0) * (k / (segs_corner - 1))
                pts.append((cx + ccx + cr * math.cos(ang), cy + ccy + cr * math.sin(ang), cz))
        pts.append(pts[0])
        if t_i == 0:
            outer_pts = list(pts)
        curve = kit.add_curve_tube(f"{name_prefix}_{t_i}", pts, wire_r, mat, res=6, parent=parent)
        objs.append(curve)
    return objs, outer_pts


def crisp_box(name: str, loc, size, mat, bevel: float = 0.006, parent=None, rot=(0, 0, 0)):
    obj = kit.add_box(name, loc, size, mat, bevel=bevel, parent=parent, rot=rot)
    return obj


def build_nfc_scene():
    root = bpy.data.objects.new("NFCRoot", None)
    bpy.context.collection.objects.link(root)

    # Materialien
    term_body = kit.make_mat("Term_MatteDark", (0.045, 0.052, 0.064), metallic=0.18, roughness=0.34)
    term_rim = kit.make_mat("Term_AnodizedRim", (0.14, 0.16, 0.20), metallic=0.82, roughness=0.24)
    term_top_glass = kit.make_mat("Term_TopGlass", (0.035, 0.052, 0.08), metallic=0.08, roughness=0.18, alpha=0.86)
    card_core_mat = kit.make_mat("Card_PVC_Core", (0.11, 0.16, 0.22), metallic=0.05, roughness=0.52)
    card_shell_mat = kit.make_mat("Card_TopShell", (0.08, 0.13, 0.22), metallic=0.10, roughness=0.26, alpha=1.0)
    copper_mat = kit.make_mat("Copper_Coil", (0.92, 0.50, 0.22), metallic=0.96, roughness=0.20)
    gold_mat = kit.make_mat("EMV_Gold", (0.95, 0.76, 0.24), metallic=0.96, roughness=0.16)
    chip_dark = kit.make_mat("Chip_Silicon", (0.025, 0.032, 0.042), metallic=0.45, roughness=0.22)
    cut_cyan = kit.make_mat("Cut_CyanAccent", (0.18, 0.88, 0.76), metallic=0.2, roughness=0.26)
    chrome_mat = kit.make_mat("Chrome", (0.88, 0.92, 0.96), metallic=0.98, roughness=0.12)

    card_front_mat = make_image_mat("Card_FrontTex", TEX_DIR / "card_front.png", roughness=0.24, metallic=0.12, emit_strength=0.18)
    screen_idle_mat = make_image_mat("Screen_Idle", TEX_DIR / "screen_idle.png", roughness=0.10, metallic=0.0, emit_strength=1.45)
    screen_done_mat = make_image_mat("Screen_Done", TEX_DIR / "screen_done.png", roughness=0.10, metallic=0.0, emit_strength=1.65)

    # Animierbare Physik-Materialien (einheitlicher Cyan-Akzent!)
    field_mat = kit.make_mat("NFC_FieldWave", (0.18, 0.88, 0.76), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    term_elec_mat = kit.make_mat("Term_Electrons", (0.28, 0.96, 0.84), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    card_elec_mat = kit.make_mat("Card_Electrons", (0.35, 1.0, 0.88), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    chip_glow_mat = kit.make_mat("Chip_WakeGlow", (0.20, 0.94, 0.80), metallic=0.1, roughness=0.18, emission=0.0, alpha=0.0)
    data_pulse_mat = kit.make_mat("Data_Response", (0.78, 1.0, 0.96), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    led_green_mat = kit.make_mat("Term_LED", (0.18, 0.88, 0.76), metallic=0.0, roughness=0.1, emission=2.4)

    # =========================================================================
    # 1. REALISTISCHES KARTENLESEGERÄT (TERMINAL) – leicht geneigt auf Boden
    # =========================================================================
    term_grp = bpy.data.objects.new("PaymentTerminal", None)
    term_grp.location = (0.0, -0.02, -0.02)
    bpy.context.collection.objects.link(term_grp)
    term_grp.parent = root

    # Unterbau / Gehäuse (dunkler Boden für Spule + PCB bei z = 0.010)
    crisp_box("Term_Base", (0.0, 0.0, -0.048), (0.64, 0.82, 0.11), term_body, bevel=0.022, parent=term_grp)
    crisp_box("Term_Rim", (0.0, 0.0, 0.002), (0.625, 0.805, 0.014), term_rim, bevel=0.008, parent=term_grp)
    crisp_box("Term_InnerTray", (0.0, 0.0, 0.008), (0.57, 0.74, 0.008), term_body, bevel=0.004, parent=term_grp)

    # Obere Glas-Leseplatte (wird halbtransparent / hebt ab, damit Lesespule klar sichtbar ist!)
    term_cover = bpy.data.objects.new("Term_TopCover", None)
    term_cover.location = (0.0, 0.0, 0.026)
    bpy.context.collection.objects.link(term_cover)
    term_cover.parent = term_grp

    # Rahmen + Display-Glas
    screen_idle = add_uv_plane("Term_ScreenIdle", (0.0, 0.02, 0.004), 0.54, 0.68, screen_idle_mat, parent=term_cover)
    screen_done = add_uv_plane("Term_ScreenDone", (0.0, 0.02, 0.0045), 0.54, 0.68, screen_done_mat, parent=term_cover)
    screen_done.hide_render = True
    crisp_box("Term_GlassFrame", (0.0, 0.0, 0.0), (0.61, 0.79, 0.006), term_top_glass, bevel=0.006, parent=term_cover)

    # Status-LED-Leiste ganz vorne am Terminal
    term_led = crisp_box("Term_StatusBar", (0.0, -0.375, 0.018), (0.28, 0.018, 0.012), led_green_mat, bevel=0.004, parent=term_grp)

    # Innere Kupfer-Lesespule im Terminal (4 Windungen, klar sichtbar auf dunklem Träger!)
    term_coil_grp = bpy.data.objects.new("Term_CoilGrp", None)
    term_coil_grp.location = (0.0, 0.04, 0.017)
    bpy.context.collection.objects.link(term_coil_grp)
    term_coil_grp.parent = term_grp
    _, term_coil_path = add_rounded_rect_coil(
        "TermCoil", 0.0, 0.0, 0.0,
        w=0.40, h=0.44, r=0.06, turns=4, pitch=0.015, wire_r=0.0062,
        mat=copper_mat, parent=term_coil_grp,
    )
    # Zuleitungen zur kleinen Terminal-Platine hinten
    kit.add_box("Term_PCB", (0.0, -0.24, 0.016), (0.42, 0.14, 0.010), kit.make_mat("TermPCB", (0.02, 0.16, 0.08), 0.15, 0.30), bevel=0.002, parent=term_grp)
    kit.add_box("Term_IC", (0.0, -0.24, 0.024), (0.09, 0.07, 0.010), chip_dark, bevel=0.002, parent=term_grp)
    kit.add_curve_tube("Term_LeadL", [(-0.08, -0.17, 0.018), (-0.08, -0.13, 0.018)], 0.004, copper_mat, res=6, parent=term_grp)
    kit.add_curve_tube("Term_LeadR", [(0.08, -0.17, 0.018), (0.08, -0.13, 0.018)], 0.004, copper_mat, res=6, parent=term_grp)

    # Elektronen-Impulse in der Terminal-Spule
    term_electrons = [kit.add_sphere(f"TermElec_{k}", (0, 0, 0.008), 0.0095, term_elec_mat, segs=12, rings=8, parent=term_coil_grp) for k in range(10)]

    # =========================================================================
    # 2. BANKKARTE (ISO 85.6 × 54 mm skaliert auf 0.56 × 0.354 m)
    # =========================================================================
    card_grp = bpy.data.objects.new("BankCard", None)
    card_grp.location = (0.0, 0.04, 0.34)
    bpy.context.collection.objects.link(card_grp)
    card_grp.parent = root

    # Unterer PVC-Kern (bleibt als Träger für Spule + Mikrochip sichtbar!)
    card_core = crisp_box("Card_Core", (0.0, 0.0, -0.004), (0.56, 0.354, 0.008), card_core_mat, bevel=0.012, parent=card_grp)
    # Feine Cyan-Schnittkante exakt entlang des abgerundeten Kartenrands
    card_edge_objs, _ = add_rounded_rect_coil(
        "Card_CutRim", 0.0, 0.0, 0.002,
        w=0.556, h=0.350, r=0.022, turns=1, pitch=0.0, wire_r=0.0024,
        mat=cut_cyan, parent=card_grp,
    )
    card_edge = card_edge_objs[0]

    # Obere bedruckte Deckschicht der Bankkarte (hebt ab bei t_cutaway!)
    card_top_grp = bpy.data.objects.new("Card_TopLayer", None)
    card_top_grp.location = (0.0, 0.0, 0.004)
    bpy.context.collection.objects.link(card_top_grp)
    card_top_grp.parent = card_grp
    crisp_box("Card_TopPlastic", (0.0, 0.0, 0.003), (0.56, 0.354, 0.006), card_shell_mat, bevel=0.012, parent=card_top_grp)
    add_uv_plane("Card_FrontPlane", (0.0, 0.0, 0.0068), 0.548, 0.342, card_front_mat, parent=card_top_grp)
    # Goldenes EMV-Kontaktpad auch auf der Oberseite sichtbar
    crisp_box("Card_TopGoldPad", (-0.175, 0.015, 0.0078), (0.088, 0.068, 0.0022), gold_mat, bevel=0.003, parent=card_top_grp)

    # Innere hauchdünne Kupfer-Antennenspule (3 Windungen ganz außen am Kartenrand!)
    _, card_coil_path = add_rounded_rect_coil(
        "CardCoil", 0.0, 0.0, 0.004,
        w=0.515, h=0.308, r=0.036, turns=3, pitch=0.011, wire_r=0.0038,
        mat=copper_mat, parent=card_grp,
    )

    # Zuleitungen von der Spule zum Mikrochip
    kit.add_curve_tube("Card_Lead1", [(-0.245, 0.025, 0.004), (-0.195, 0.025, 0.005)], 0.0028, copper_mat, res=6, parent=card_grp)
    kit.add_curve_tube("Card_Lead2", [(-0.245, 0.005, 0.004), (-0.195, 0.005, 0.005)], 0.0028, copper_mat, res=6, parent=card_grp)

    # Winziger NFC-Mikrochip (mit goldenem Rahmen & animierbarem Aufwach-Leuchten!)
    chip_grp = bpy.data.objects.new("Card_Chip", None)
    chip_grp.location = (-0.172, 0.015, 0.006)
    bpy.context.collection.objects.link(chip_grp)
    chip_grp.parent = card_grp
    crisp_box("Chip_GoldBase", (0.0, 0.0, 0.0), (0.064, 0.052, 0.008), gold_mat, bevel=0.002, parent=chip_grp)
    crisp_box("Chip_Die", (0.0, 0.0, 0.005), (0.036, 0.030, 0.006), chip_dark, bevel=0.001, parent=chip_grp)
    chip_glow_ring = kit.add_box("Chip_GlowRing", (0.0, 0.0, 0.009), (0.046, 0.038, 0.0025), chip_glow_mat, bevel=0.001, parent=chip_grp)

    # Elektronen-Impulse in der Kartenspule
    card_electrons = [kit.add_sphere(f"CardElec_{k}", (0, 0, 0.009), 0.0072, card_elec_mat, segs=12, rings=8, parent=card_grp) for k in range(10)]

    # =========================================================================
    # 3. 13,56-MHz-WECHSELFELD-WELLEN & VERSCHLÜSSELTE ANTWORT-PAKETE
    # =========================================================================
    field_waves = []
    for wi in range(5):
        wmat = kit.make_mat(f"FieldWave_{wi}", (0.18, 0.88, 0.76), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
        tor = kit.add_torus(f"EMWave_{wi}", (0.0, 0.04, 0.12), 0.18, 0.0038, wmat, parent=root)
        tor.visible_shadow = False
        tor.hide_render = True
        field_waves.append((tor, wmat))

    # Feine Antwort-Datenpakete (Lastmodulation: wandern von der Kartenspule -> Terminal-Spule!)
    data_packets = []
    for di in range(6):
        pkt = kit.add_box(f"DataPkt_{di}", (0.0, 0.0, 0.0), (0.024, 0.012, 0.010), data_pulse_mat, bevel=0.002, parent=root)
        pkt.visible_shadow = False
        pkt.hide_render = True
        data_packets.append(pkt)

    return {
        "root": root,
        "term_grp": term_grp,
        "term_cover": term_cover,
        "term_coil_grp": term_coil_grp,
        "term_coil_path": term_coil_path,
        "term_electrons": term_electrons,
        "screen_idle": screen_idle,
        "screen_done": screen_done,
        "term_led": term_led,
        "card_grp": card_grp,
        "card_top_grp": card_top_grp,
        "card_edge": card_edge,
        "card_coil_path": card_coil_path,
        "card_electrons": card_electrons,
        "chip_grp": chip_grp,
        "chip_glow_ring": chip_glow_ring,
        "field_waves": field_waves,
        "data_packets": data_packets,
        "mats": {
            "field": field_mat,
            "term_elec": term_elec_mat,
            "card_elec": card_elec_mat,
            "chip_glow": chip_glow_mat,
            "data_pulse": data_pulse_mat,
            "led_green": led_green_mat,
            "cut_cyan": cut_cyan,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--total-frames", type=int, default=1740)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--samples", type=int, default=12)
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
    t_termcoil = float(cues.get("termcoil", 14.5))
    t_field = float(cues.get("field", 19.5))
    t_induce = float(cues.get("induce", 26.0))
    t_wake = float(cues.get("wake", 31.0))
    t_reply = float(cues.get("reply", 39.0))
    t_approved = float(cues.get("approved", 47.0))
    t_outro = float(cues.get("outro", 50.0))

    scene = kit.setup_scene(
        theme="black",
        width=args.width,
        height=args.height,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=0.04,
        bloom=True,
        denoise=args.denoise,
        engine=args.engine,
    )
    kit.setup_hero_lights()
    kit.add_black_stage(z_floor=-0.105, size=48.0)

    cam, target = kit.setup_camera(scene, lens=50.0, dof=False)
    nfc = build_nfc_scene()
    mats = nfc["mats"]

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("card_coil", nfc["card_grp"], (0.24, 0.08, 0.01))
    tracker.add("card_chip", nfc["chip_grp"], (0.0, 0.0, 0.01))
    tracker.add("term_coil", nfc["term_coil_grp"], (0.18, 0.08, 0.01))
    tracker.add("field", nfc["root"], (0.0, 0.04, 0.14))

    def set_tree_hidden(obj, hidden: bool):
        obj.hide_render = hidden
        for ch in obj.children:
            set_tree_hidden(ch, hidden)

    def apply_frame(f: int):
        t = (f - 1) / fps

        # =====================================================================
        # A. KAMERA-CHOREOGRAPHIE (Totale mit Luft an Start & Ende!)
        # =====================================================================
        cam_kf = [
            (0.0,               Vector((0.72, -2.55, 1.38)),  Vector((0.0, 0.02, 0.16))),
            (t_cutaway - 0.6,   Vector((-0.55, -2.42, 1.44)), Vector((0.0, 0.02, 0.16))),
            (t_cutaway + 2.0,   Vector((0.35, -2.05, 1.56)),  Vector((0.0, 0.04, 0.24))),
            (t_termcoil + 1.2,  Vector((-0.78, -2.08, 1.24)), Vector((0.0, 0.04, 0.16))),
            (t_field + 2.0,     Vector((0.88, -1.98, 1.12)),  Vector((0.0, 0.04, 0.16))),
            (t_induce + 1.8,    Vector((0.38, -1.86, 1.42)),  Vector((-0.02, 0.04, 0.22))),
            (t_wake + 1.8,      Vector((-0.58, -1.62, 1.05)), Vector((-0.08, 0.04, 0.22))),
            (t_reply + 2.2,     Vector((0.88, -1.78, 0.88)),  Vector((0.0, 0.04, 0.14))),
            (t_approved + 1.2,  Vector((0.46, -2.28, 1.36)),  Vector((0.0, 0.02, 0.12))),
            (dur_s + 1.0,       Vector((0.68, -2.58, 1.40)),  Vector((0.0, 0.02, 0.15))),
        ]
        c_pos, t_pos = cam_kf[-1][1], cam_kf[-1][2]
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
        # B. KARTEN-BEWEGUNG (schwebt im Hook heran, senkt sich bei Feld & Zahlung)
        # =====================================================================
        hover = 0.014 * math.sin(t * 2.0)
        card_z = 0.44 - 0.15 * kit.ease_in_out_cubic(t_termcoil, t_field + 1.2, t)
        card_z += 0.14 * kit.ease_in_out_cubic(t_approved - 0.2, t_outro + 1.2, t)
        # Leichter Tilt im Hook, dann plan über dem Leser
        tilt_x = 0.26 * (1.0 - kit.ease_in_out_cubic(0.0, t_cutaway + 1.0, t))
        tilt_y = -0.10 * math.sin(t * 0.8) * (1.0 - kit.smoothstep(t_field - 1.0, t_field + 0.5, t))
        nfc["card_grp"].location = (0.0, 0.04, card_z + hover)
        nfc["card_grp"].rotation_euler = (tilt_x, tilt_y, 0.0)

        # =====================================================================
        # C. KARTEN-DECKEL & TERMINAL-GLAS ÖFFNEN (Cutaway!)
        # =====================================================================
        card_open = kit.ease_in_out_cubic(t_cutaway, t_cutaway + 1.5, t) * (1.0 - kit.ease_in_out_cubic(t_outro, t_outro + 1.5, t))
        nfc["card_top_grp"].location = (0.0, 0.0, 0.004 + 0.95 * card_open)
        set_tree_hidden(nfc["card_top_grp"], card_open > 0.82)
        kit.set_emission(mats["cut_cyan"], 2.4 * card_open, (0.18, 0.88, 0.76))
        nfc["card_edge"].hide_render = card_open <= 0.02

        term_open = kit.ease_in_out_cubic(t_termcoil - 0.4, t_termcoil + 1.0, t) * (1.0 - kit.ease_in_out_cubic(t_approved - 0.8, t_approved + 0.4, t))
        nfc["term_cover"].location = (0.0, 0.0, 0.026 + 0.095 * term_open)
        # Während Terminal offen ist, Glasschicht ausblenden damit Lesespule 100 % scharf lesbar ist
        set_tree_hidden(nfc["term_cover"], term_open > 0.45)

        # Display-Wechsel: Idle -> Bezahlt (grüner Haken!)
        is_paid = t >= t_approved
        nfc["screen_idle"].hide_render = is_paid or (term_open > 0.45)
        nfc["screen_done"].hide_render = (not is_paid) or (term_open > 0.45)

        # =====================================================================
        # D. 13,56-MHz-WECHSELFELD (Terminal-Spule -> nach oben durch Karte)
        # =====================================================================
        fld_on = kit.smoothstep(t_field - 0.4, t_field + 0.6, t) * (1.0 - kit.smoothstep(t_approved - 0.4, t_approved + 0.5, t))
        # Terminal-Elektronen schwingen (Wechselstrom!)
        kit.set_emission(mats["term_elec"], 6.8 * fld_on, (0.28, 0.96, 0.84))
        kit.set_alpha(mats["term_elec"], 0.92 * fld_on)
        for idx, el in enumerate(nfc["term_electrons"]):
            el.hide_render = fld_on <= 0.01
            # AC-Oszillation hin und her entlang der Spule
            u = ((idx / len(nfc["term_electrons"])) + 0.08 * math.sin(t * 14.0)) % 1.0
            pos, _ = kit.eval_curve(nfc["term_coil_path"], u)
            el.location = pos + Vector((0, 0, 0.008))

        # Expandierende Feldwellen-Ringe vom Terminal zur Karte (mit Lastmodulations-Puls bei reply!)
        rep_pulse_active = kit.smoothstep(t_reply - 0.2, t_reply + 0.4, t) * (1.0 - kit.smoothstep(t_approved - 0.1, t_approved + 0.4, t))
        for wi, (tor, wmat) in enumerate(nfc["field_waves"]):
            if fld_on <= 0.01:
                tor.hide_render = True
            else:
                tor.hide_render = False
                u = ((t * 1.15 + wi / len(nfc["field_waves"])) % 1.0)
                fade = math.sin(u * math.pi)
                mod = 1.0 + 0.28 * rep_pulse_active * math.sin(t * 24.0 + wi * 1.6)
                kit.set_emission(wmat, 4.8 * fld_on * fade * mod, (0.18, 0.88, 0.76))
                kit.set_alpha(wmat, 0.72 * fld_on * fade)
                z_lo, z_hi = 0.018, card_z - 0.01
                tor.location = (0.0, 0.04, z_lo + (z_hi - z_lo) * u)
                sc = (0.78 + 0.46 * u) * (1.0 + 0.05 * rep_pulse_active * math.sin(t * 22.0 + wi))
                tor.scale = (sc, sc, 1.0)

        # =====================================================================
        # E. INDUKTION IN DER KARTE + MIKROCHIP WACHT AUF
        # =====================================================================
        ind_on = kit.smoothstep(t_induce - 0.3, t_induce + 0.6, t) * (1.0 - kit.smoothstep(t_approved - 0.2, t_approved + 0.6, t))
        kit.set_emission(mats["card_elec"], 7.5 * ind_on, (0.35, 1.0, 0.88))
        kit.set_alpha(mats["card_elec"], 0.95 * ind_on)
        for idx, el in enumerate(nfc["card_electrons"]):
            el.hide_render = ind_on <= 0.01
            u = ((t * 0.85 + idx / len(nfc["card_electrons"])) % 1.0)
            pos, _ = kit.eval_curve(nfc["card_coil_path"], u)
            el.location = pos + Vector((0, 0, 0.008))

        wake_on = kit.smoothstep(t_wake - 0.3, t_wake + 0.5, t) * (1.0 - kit.smoothstep(t_outro + 0.2, t_outro + 1.2, t))
        pulse_w = 0.75 + 0.25 * math.sin(t * 10.0)
        kit.set_emission(mats["chip_glow"], 7.8 * wake_on * pulse_w, (0.20, 0.94, 0.80))
        kit.set_alpha(mats["chip_glow"], 0.92 * wake_on)
        nfc["chip_glow_ring"].hide_render = wake_on <= 0.01

        # =====================================================================
        # F. VERSCHLÜSSELTE ANTWORT-PAKETE (strikt IM Feldspalt von Karte -> Terminal!)
        # =====================================================================
        rep_on = kit.smoothstep(t_reply - 0.2, t_reply + 0.4, t) * (1.0 - kit.smoothstep(t_approved - 0.1, t_approved + 0.4, t))
        kit.set_emission(mats["data_pulse"], 8.0 * rep_on, (0.78, 1.0, 0.96))
        kit.set_alpha(mats["data_pulse"], 0.95 * rep_on)
        for di, pkt in enumerate(nfc["data_packets"]):
            if rep_on <= 0.01:
                pkt.hide_render = True
            else:
                pkt.hide_render = False
                u = ((t * 1.35 + di / len(nfc["data_packets"])) % 1.0)
                ang = di * 1.05
                rx = 0.085 * math.cos(ang) * (1.0 - 0.25 * u)
                ry = 0.04 + 0.045 * math.sin(ang) * (1.0 - 0.25 * u)
                pz = (card_z - 0.035) * (1.0 - u) + 0.025 * u
                pkt.location = (rx, ry, pz)
                pkt.rotation_euler = (0, 0, t * 2.5 + di)

        # Terminal-LED-Leiste: Cyan pulsierend -> sattes Grün bei Bezahlt
        if is_paid:
            kit.set_emission(mats["led_green"], 6.5, (0.18, 0.96, 0.48))
        else:
            idle_p = 0.65 + 0.35 * math.sin(t * 3.0)
            kit.set_emission(mats["led_green"], 2.2 * idle_p, (0.18, 0.88, 0.76))

    if args.cover_frame > 0 and args.cover_out:
        apply_frame(args.cover_frame)
        bpy.context.view_layer.update()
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
