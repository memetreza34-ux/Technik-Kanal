"""Wisonaut Short: Warum vertippst du dich auf dem Handy eigentlich so selten?
Apple-/MKBHD-Look: Gebürstetes 3D-Titan-iPhone, gestochen scharfe 2K-QWERTZ-Screens unter echtem Glas
und butterweich in 3D animierte dynamische Hitbox-Rahmen + Finger-Tap-Ring.
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, "/Volumes/Mac-Projekte/Home/Technik/blender-lib")
import kit


def add_hollow_frame(name: str, loc, w: float, h: float, border: float, depth: float, mat, fill_mat=None, parent=None):
    """Erstellt einen messerscharfen, hohlen 3D-Hitbox-Rahmen (Buchstabe darunter bleibt 100 % lesbar!)."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    # 4 schmale Rahmenkanten (oben, unten, links, rechts)
    kit.add_box(f"{name}_Top", (0.0, 0.0, h * 0.5 - border * 0.5), (w, depth, border), mat, bevel=border * 0.2, parent=root)
    kit.add_box(f"{name}_Bot", (0.0, 0.0, -h * 0.5 + border * 0.5), (w, depth, border), mat, bevel=border * 0.2, parent=root)
    kit.add_box(f"{name}_L", (-w * 0.5 + border * 0.5, 0.0, 0.0), (border, depth, h - border * 1.5), mat, bevel=border * 0.2, parent=root)
    kit.add_box(f"{name}_R", (w * 0.5 - border * 0.5, 0.0, 0.0), (border, depth, h - border * 1.5), mat, bevel=border * 0.2, parent=root)

    if fill_mat is not None:
        kit.add_box(f"{name}_Fill", (0.0, depth * 0.35, 0.0), (w - border * 1.6, depth * 0.25, h - border * 1.6), fill_mat, parent=root)
    return root


def set_group_visible(obj, visible: bool):
    obj.hide_render = not visible
    for ch in obj.children:
        set_group_visible(ch, visible)


def build_iphone_scene(screens_dir: Path, key_layout: dict):
    """Baut das 3D-Titan-iPhone + umschaltbare 2K-OLED-Screens + 3D-Hitbox-Layer + Tap-Ring."""
    phone = bpy.data.objects.new("iPhone_Pro", None)
    bpy.context.collection.objects.link(phone)

    titanium = kit.make_mat("BrushedTitanium", (0.56, 0.59, 0.65), metallic=0.95, roughness=0.22, bump_scale=160.0, bump_strength=0.008)
    bezel_black = kit.make_mat("BezelBlack", (0.012, 0.014, 0.018), metallic=0.1, roughness=0.08)

    w_p, h_p, d_p = 0.72, 1.50, 0.082
    scr_w, scr_h = w_p * 0.92, h_p * 0.945
    scr_y = -d_p * 0.535

    # Abgerundetes Titan-Chassis + schwarze Bezel + seitliche Tasten
    kit.add_box("Chassis", (0.0, 0.0, 0.0), (w_p, d_p, h_p), titanium, bevel=0.036, parent=phone)
    bpy.ops.object.shade_smooth()
    kit.add_box("FrontBezel", (0.0, -d_p * 0.48, 0.0), (w_p * 0.965, 0.008, h_p * 0.975), bezel_black, bevel=0.028, parent=phone)
    bpy.ops.object.shade_smooth()

    kit.add_box("Btn_Power", (w_p * 0.505, 0.0, 0.22), (0.012, 0.024, 0.15), titanium, bevel=0.004, parent=phone)
    kit.add_box("Btn_VolUp", (-w_p * 0.505, 0.0, 0.30), (0.012, 0.024, 0.11), titanium, bevel=0.004, parent=phone)
    kit.add_box("Btn_VolDn", (-w_p * 0.505, 0.0, 0.15), (0.012, 0.024, 0.11), titanium, bevel=0.004, parent=phone)

    # 2K OLED-Display-Ebene
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, scr_y, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
    scr = bpy.context.active_object
    scr.name = "OLED_Screen"
    scr.scale = (scr_w, scr_h, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    scr.parent = phone

    ui_mat = bpy.data.materials.new("OLED_UI")
    ui_mat.use_nodes = True
    nt = ui_mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.08
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.25
    scr.data.materials.append(ui_mat)

    # Alle 8 2K-Screen-PNGs vorladen
    state_names = [
        "screen_0_idle", "screen_1_h", "screen_2_ha", "screen_3_hal",
        "screen_4_hall", "screen_5_prob", "screen_6_hallo", "screen_7_sent",
    ]
    images = {}
    for sn in state_names:
        images[sn] = bpy.data.images.load(str(screens_dir / f"{sn}.png"), check_existing=True)
    tex_node.image = images["screen_0_idle"]

    # Feines Deckglas vor dem OLED-Display (kein Hotspot, nur zarter Fresnel-Schimmer)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, scr_y - 0.012, 0.0), rotation=(math.pi / 2, 0.0, 0.0))
    glass = bpy.context.active_object
    glass.name = "CoverGlass"
    glass.scale = (w_p * 0.95, h_p * 0.965, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    glass.parent = phone

    g_mat = kit.make_mat("CoverGlassMat", (0.85, 0.92, 1.0), metallic=0.0, roughness=0.05, alpha=0.04)
    glass.data.materials.append(g_mat)

    # 3D-Hitbox-Layer über den exakten Tasten aus key_layout.json
    hb_cyan = kit.make_mat("HB_Cyan", (0.18, 0.88, 0.96), metallic=0.0, roughness=0.2, emission=2.2, alpha=0.88)
    hb_gold = kit.make_mat("HB_Gold", (1.0, 0.80, 0.18), metallic=0.0, roughness=0.15, emission=3.4, alpha=0.96)
    hb_gold_fill = kit.make_mat("HB_GoldFill", (1.0, 0.78, 0.16), metallic=0.0, roughness=0.2, emission=1.1, alpha=0.16)
    hb_dim = kit.make_mat("HB_Dim", (0.28, 0.42, 0.58), metallic=0.0, roughness=0.25, emission=0.8, alpha=0.55)
    tap_red = kit.make_mat("Tap_Red", (1.0, 0.24, 0.36), metallic=0.0, roughness=0.15, emission=3.8, alpha=0.92)

    hitboxes = {}
    hb_y = scr_y - 0.020
    for ch, info in key_layout.items():
        kx = info["u"] * scr_w
        kz = info["v"] * scr_h
        kw = info["w_rel"] * scr_w * 0.96
        kh = info["h_rel"] * scr_h * 0.96
        if ch == "O":
            # Schlankerer Grundrahmen, damit er bei 2.55x-Skalierung messerscharf bleibt und P nicht verdeckt!
            hb = add_hollow_frame(f"HB_{ch}", (kx, hb_y, kz), kw, kh, 0.0020, 0.003, hb_gold, fill_mat=hb_gold_fill, parent=phone)
        else:
            mat_u = hb_dim if ch in ("I", "P", "K", "L") else hb_cyan
            hb = add_hollow_frame(f"HB_{ch}", (kx, hb_y, kz), kw, kh, 0.0024, 0.003, mat_u, fill_mat=None, parent=phone)
        hitboxes[ch] = (hb, Vector((kx, hb_y, kz)))

    # 3D-Finger-Tap-Ring (feiner Ring, damit der Buchstabe P darunter 100 % lesbar bleibt!)
    tap_ring = kit.add_torus("Tap_Ring", (0.0, hb_y - 0.025, 0.0), 0.020, 0.0026, tap_red, rot=(math.pi / 2, 0, 0), parent=phone)
    tap_core = kit.add_sphere("Tap_Core", (0.0, 0.0, 0.0), 0.0055, tap_red, segs=16, rings=10, parent=tap_ring)

    # Anker-Empties für punktgenaues TrackRecorder-Tracking
    anch_input = bpy.data.objects.new("Anchor_Input", None)
    anch_input.location = (0.0, scr_y - 0.015, (0.5 - 1495 / 2532.0) * scr_h)
    bpy.context.collection.objects.link(anch_input)
    anch_input.parent = phone

    anch_prob = bpy.data.objects.new("Anchor_Prob", None)
    anch_prob.location = (-0.18 * scr_w, scr_y - 0.015, (0.5 - 1650 / 2532.0) * scr_h)
    bpy.context.collection.objects.link(anch_prob)
    anch_prob.parent = phone

    return {
        "phone": phone,
        "tex_node": tex_node,
        "images": images,
        "hitboxes": hitboxes,
        "hb_cyan": hb_cyan,
        "hb_gold": hb_gold,
        "hb_gold_fill": hb_gold_fill,
        "hb_dim": hb_dim,
        "tap_ring": tap_ring,
        "scr_w": scr_w,
        "scr_h": scr_h,
        "hb_y": hb_y,
        "anch_input": anch_input,
        "anch_prob": anch_prob,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cues", required=True)
    ap.add_argument("--screens", required=True)
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--cover-out", default="")
    ap.add_argument("--cover-frame", type=int, default=760)
    ap.add_argument("--frames", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    args = ap.parse_args(argv)

    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))
    screens_dir = Path(args.screens)
    key_layout = json.loads((screens_dir / "key_layout.json").read_text(encoding="utf-8"))

    fps = 30
    total_frames = int(cues["total_frames"])
    w, h = (540, 960) if args.draft else (864, 1536)
    samples = 2 if args.draft else 8

    scene = kit.setup_scene(
        theme="black",
        width=w,
        height=h,
        fps=fps,
        frames=total_frames,
        samples=samples,
        exposure=0.08,
        bloom=not args.draft,
        denoise=False,
        softbox=True,
        engine="EEVEE",
    )

    # Elegante Apple-Studio-Lichter (Rim-Lights hinter dem Gerät -> kein Blendfleck auf dem Screen!)
    strip = kit.add_light("StripTop", "AREA", (1.8, -1.8, 2.2), 34, (1.0, 0.99, 0.97), size=0.5, rot=(0.95, 0.0, 0.72))
    strip.data.shape = "RECTANGLE"
    strip.data.size = 0.35
    strip.data.size_y = 2.8
    kit.add_light("RimLeft", "AREA", (-1.5, 0.45, 0.4), 60, (0.38, 0.86, 1.0), size=0.5, rot=(1.35, 0.0, -1.85))
    kit.add_light("RimRight", "AREA", (1.4, 0.50, -0.3), 50, (1.0, 0.80, 0.50), size=0.6, rot=(1.45, 0.0, 1.95))

    cam, target = kit.setup_camera(scene, lens=65.0, dof=False)
    ui = build_iphone_scene(screens_dir, key_layout)

    def fr(sec: float) -> int:
        return int(round(sec * fps))

    t_grid = cues["grid_start"]         # Alle gleich großen Hitboxen zeigen
    t_type = cues["type_start"]         # Tippen H-a-l-l
    t_prob = cues["prob_start"]         # Sprachmodell berechnet O (94%)
    t_grow = cues["grow_start"]         # O-Hitbox wächst auf +260%
    t_miss = cues["miss_tap"]           # Finger tippt fast auf P -> erkennt O!
    t_outro = cues["outro_start"]       # Zurück in volle 9:16-Totale & senden

    # Kamera-Choreografie:
    # - Totale: Handy leicht tiefer (target.z=+0.15) -> oben massig Platz für Intro-Titel, unten Platz über Untertiteln!
    # - Zoom: O & P sicher aus der rechten Shorts-Icon-Zone heraus gerückt (target.x=+0.10)!
    shots = [
        (0, 1, (0.50, -3.95, 0.24), (0.0, 0.0, 0.15)),                         # Volle 9:16-Totale mit Platz für Titel oben!
        (fr(t_grid), fr(1.0), (0.28, -2.88, -0.22), (0.02, 0.0, -0.30)),       # Ganze Tastatur sauber im Bild
        (fr(t_grow), fr(1.0), (0.40, -2.62, -0.28), (0.10, 0.0, -0.32)),       # O & P weiter mittig (weg vom rechten Icon-Rand!)
        (fr(t_outro), fr(1.2), (0.48, -3.95, 0.22), (0.0, 0.0, 0.14)),         # Rückfahrt in volle 9:16-Totale
    ]

    out_dir = Path(args.out_frames)
    out_dir.mkdir(parents=True, exist_ok=True)
    only_frames = {int(x) for x in args.frames.split(",") if x.strip()} if args.frames else None

    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("o_hitbox", ui["hitboxes"]["O"][0], (0.0, 0.0, 0.0))
    tracker.add("tap_ring", ui["tap_ring"], (0.0, 0.0, 0.0))
    tracker.add("prob_bar", ui["anch_prob"], (0.0, 0.0, 0.0))
    tracker.add("input_bar", ui["anch_input"], (0.0, 0.0, 0.0))

    # Positionen der Tasten zum schnellen Tippen
    def key_pos(ch: str):
        return ui["hitboxes"][ch][1]

    p_o = key_pos("O")
    p_p = key_pos("P")
    # Absichtlicher Fast-Fehltipp: 72 % Richtung P (optisch fast schon auf dem P!)
    p_miss = Vector((p_o.x * 0.28 + p_p.x * 0.72, ui["hb_y"] - 0.015, p_o.z - 0.010))

    def apply_frame(f: int):
        t = (f - 1) / fps

        # Sanftes, edles Schweben des Smartphones (Apple-Keynote-Feeling)
        rot_z = -0.16 + 0.06 * math.sin(t * 0.35)
        rot_x = -0.09 + 0.025 * math.cos(t * 0.42)
        ui["phone"].rotation_euler = (rot_x, 0.05, rot_z)

        # 1) 2K-Screen-State synchron zum Sprechertext
        if t < t_type:
            st = "screen_0_idle"
        elif t < t_type + 0.55:
            st = "screen_1_h"
        elif t < t_type + 1.10:
            st = "screen_2_ha"
        elif t < t_type + 1.65:
            st = "screen_3_hal"
        elif t < t_prob:
            st = "screen_4_hall"
        elif t < t_miss + 0.28:
            st = "screen_5_prob"
        elif t < t_outro + 0.7:
            st = "screen_6_hallo"
        else:
            st = "screen_7_sent"
        ui["tex_node"].image = ui["images"][st]

        # 2) 3D-Hitbox-Layer (erscheinen bei t_grid, O wächst massiv bei t_grow, verschwinden sanft im Outro)
        hb_vis = kit.smoothstep(t_grid, t_grid + 0.5, t) * (1.0 - kit.smoothstep(t_outro + 0.4, t_outro + 1.1, t))
        grow_o = kit.ease_out_back(t_grow, t_grow + 0.95, t) if t >= t_grow else 0.0
        grow_o *= (1.0 - kit.smoothstep(t_outro + 0.3, t_outro + 1.0, t))

        # Blitz-Impuls auf goldener O-Hitbox beim Treffer! Vor t_grow exakt gleiches Cyan wie alle anderen Tasten!
        hit_flash = kit.pulse(t, t_miss + 0.22, 0.55)
        gold_mix = kit.smoothstep(t_grow - 0.15, t_grow + 0.35, t)
        o_col = (
            0.18 + (1.0 - 0.18) * gold_mix,
            0.88 + (0.80 - 0.88) * gold_mix,
            0.96 + (0.18 - 0.96) * gold_mix,
        )
        kit.set_emission(ui["hb_gold"], (2.2 + 1.2 * gold_mix + 2.4 * hit_flash) * max(0.01, hb_vis), o_col)
        kit.set_alpha(ui["hb_gold_fill"], (0.03 + 0.06 * hit_flash) * grow_o)

        # Nachbar-Hitboxen erst ab t_grow abdunkeln, davor exakt gleich helles Cyan!
        dim_mix = kit.smoothstep(t_grow, t_grow + 0.5, t)
        d_col = (
            0.18 + (0.28 - 0.18) * dim_mix,
            0.88 + (0.42 - 0.88) * dim_mix,
            0.96 + (0.58 - 0.96) * dim_mix,
        )
        kit.set_emission(ui["hb_dim"], (2.2 - 1.4 * dim_mix) * max(0.01, hb_vis), d_col)

        for ch, (hb, base_loc) in ui["hitboxes"].items():
            if hb_vis <= 0.02:
                set_group_visible(hb, False)
                continue
            set_group_visible(hb, True)
            if ch == "O":
                # O-Hitbox wächst auf ~255% Breite & ~185% Höhe und hebt sich 1.8 cm aus dem Display!
                sx = (1.0 + 1.55 * grow_o) * hb_vis
                sz = (1.0 + 0.85 * grow_o) * hb_vis
                hb.scale = (sx, 1.0, sz)
                hb.location = Vector((base_loc.x + 0.006 * grow_o, base_loc.y - 0.018 * grow_o, base_loc.z - 0.008 * grow_o))
            elif ch in ("I", "P", "K", "L"):
                # Nachbar-Hitboxen schrumpfen sichtbar weg!
                sh = (1.0 - 0.42 * grow_o) * hb_vis
                hb.scale = (sh, 1.0, sh)
                hb.location = base_loc
            else:
                hb.scale = (hb_vis, 1.0, hb_vis)
                hb.location = base_loc

        # 3) Animierter roter 3D-Finger-Tap-Ring (kurzer Demo-Tap im Einstieg + Tippen H-A-L-L + Beweis-Fehltipp auf P!)
        tap_show = False
        tap_loc = p_miss
        tap_sc = 1.0
        if 1.6 <= t < 3.6:
            # Sanfte Demo-Taps auf der Tastatur im Einstieg -> sofort Bewegung ab Sekunde 1.6!
            step0 = int((t - 1.6) / 0.65)
            lt0 = (t - 1.6) % 0.65
            demo_keys = ["E", "R", "T"]
            if step0 < len(demo_keys) and lt0 < 0.40:
                tap_show = True
                kp = key_pos(demo_keys[step0])
                tap_loc = Vector((kp.x, ui["hb_y"] - 0.012, kp.z))
                tap_sc = 0.70 + 0.30 * kit.pulse(lt0, 0.0, 0.40)
        elif t_type <= t < t_type + 2.2:
            # Kurzes Aufleuchten beim Tippen H -> A -> L -> L
            step = int((t - t_type) / 0.55)
            local_t = (t - t_type) % 0.55
            ch_seq = ["H", "A", "L", "L"]
            if step < len(ch_seq) and local_t < 0.36:
                tap_show = True
                kp = key_pos(ch_seq[step])
                tap_loc = Vector((kp.x, ui["hb_y"] - 0.012, kp.z))
                tap_sc = 0.75 + 0.35 * kit.pulse(local_t, 0.0, 0.36)
        elif t_miss - 0.45 <= t <= t_miss + 2.2:
            # Beweis-Fehltipp fast auf dem P!
            tap_show = True
            approach = kit.ease_out_cubic(t_miss - 0.45, t_miss + 0.20, t)
            y_lift = 0.09 * (1.0 - approach)
            tap_loc = Vector((p_miss.x, p_miss.y - y_lift, p_miss.z))
            tap_sc = 0.95 + 0.45 * kit.pulse(t, t_miss + 0.18, 0.50)

        set_group_visible(ui["tap_ring"], tap_show)
        if tap_show:
            ui["tap_ring"].location = tap_loc
            ui["tap_ring"].scale = (tap_sc, tap_sc, tap_sc)

        # Kamera-Fahrt + Mikro-Impuls beim Treffer
        shake = kit.cam_impact(f, fr(t_miss + 0.22), dur_f=5, strength=0.006)
        kit.cam_shots(cam, target, f, shots, drift=0.008, shake=shake)
        tracker.record(f)

    if args.cover_out:
        apply_frame(args.cover_frame)
        # Cover in voller 9:16-Totale rendern (komplettes iPhone tiefer gesetzt -> oben frei für Titel!)
        cam.location = Vector((0.50, -3.95, 0.24))
        target.location = Vector((0.0, 0.0, 0.15))
        ui["phone"].rotation_euler = (-0.10, 0.06, -0.18)
        kit.render_cycles_cover(scene, args.cover_out, samples=28)
        print("CYCLES_COVER_OK:", args.cover_out)
        return

    for f in range(1, total_frames + 1):
        if only_frames is not None and f not in only_frames:
            continue
        apply_frame(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)

    if only_frames is None:
        tracker.save(str(out_dir.parent / "tracks.json"))


if __name__ == "__main__":
    main()
