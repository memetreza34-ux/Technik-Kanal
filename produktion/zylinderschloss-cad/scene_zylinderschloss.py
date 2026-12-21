"""Wisonaut Wochen-Short (Paket-04 · CAD-Upgrade): Zylinderschloss in echter Wohnungstür.

Bewährter Wisonaut-Wochen-Style (Paket-02/03):
- Start in heller, echter Hausflur-Szene (Eichenholz-Wohnungstür, Zarge, Edelstahl-Klinke)
- Sauberer Live-Cutaway ins Innere der Tür → echtes 13-teiliges Build123d-CAD-Zylinderschloss
- 5 echte 3D-Spiralfedern, exakte Schlüsselzacken-Kinematik, goldene Trennlinie & 90°-Drehung + Türriegel
- 100 % synchronisiert auf cues.json + tracks.json für compose.py (--strict --upscale-1080 --hw)
- Akzentfarbe durchgehend: 'gold'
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
import worlds

CAD_DIR = Path("/Volumes/T7/Technik-Ausgaben/cad-lock-proof")

# CAD-Skala: 1 mm = 0.0085 Blender-Meter (Schloss ~32 cm groß im Makro-Bühnenmaßstab,
# perfekt abgestimmt auf Türblatt, Türgriff & 38mm-Kamera mit Luft rundherum!)
SCALE = 0.0085
PLUG_LEN = 38.0
PLUG_R = 6.5
SHEAR_Z = 6.5
CHAMBER_TOP_Z = 19.6
PIN_XS = [8.0, 14.0, 20.0, 26.0, 32.0]
BITTING_Z = [1.8, 0.2, 2.5, -0.4, 1.4]
DRV_H = 5.0
REST_SPRING_H = CHAMBER_TOP_Z - (SHEAR_Z + 0.06 + DRV_H)  # 8.04 mm

# Schloss-Zentrum im Raum (auf Brusthöhe an der Wohnungstür, leicht links von Mitte)
LOCK_ORIGIN = Vector((-0.14, 0.0, 0.96))


def build_key_top_segments():
    pts = [(-0.2, 2.9), (3.8, 2.9)]
    peak_z = 2.95
    for i, (px, bz) in enumerate(zip(PIN_XS, BITTING_Z)):
        seat_half = 1.05
        ramp = max(0.8, (peak_z - bz) * 0.72)
        pts.append((px - seat_half - ramp, peak_z))
        pts.append((px - seat_half, bz))
        pts.append((px + seat_half, bz))
        if i < len(PIN_XS) - 1:
            mid_x = 0.5 * (px + PIN_XS[i + 1])
            pts.append((min(px + seat_half + ramp, mid_x), peak_z))
        else:
            pts.append((px + seat_half + 1.2, peak_z - 0.35))
    pts.append((36.2, -1.6))
    return pts


KEY_TOP_PTS = build_key_top_segments()


def eval_key_top_z(local_x: float) -> float:
    if local_x < -0.2 or local_x > 36.2:
        return -2.4
    for i in range(len(KEY_TOP_PTS) - 1):
        x0, z0 = KEY_TOP_PTS[i]
        x1, z1 = KEY_TOP_PTS[i + 1]
        if x0 <= local_x <= x1:
            if abs(x1 - x0) < 1e-6:
                return max(z0, z1)
            t = (local_x - x0) / (x1 - x0)
            return z0 + t * (z1 - z0)
    return -2.4


def eval_pin_tip_z(local_x: float) -> float:
    samples = [eval_key_top_z(local_x + off) for off in (-0.55, -0.25, 0.0, 0.25, 0.55)]
    return max(-2.1, max(samples))


def make_metal_pbr(name, base_color, metallic=0.92, roughness=0.22, coat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.08

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 85.0
    noise.inputs["Detail"].default_value = 5.0

    ramp_r = nt.nodes.new("ShaderNodeMapRange")
    ramp_r.inputs["From Min"].default_value = 0.25
    ramp_r.inputs["From Max"].default_value = 0.75
    ramp_r.inputs["To Min"].default_value = max(0.06, roughness - 0.05)
    ramp_r.inputs["To Max"].default_value = min(0.92, roughness + 0.07)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.06
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.52
    mix_ao.inputs[6].default_value = (*base_color, 1.0)

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp_r.inputs["Value"])
    nt.links.new(ramp_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def import_cad_stl(filepath: Path, name: str, material, parent):
    bpy.ops.wm.stl_import(filepath=str(filepath))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (SCALE, SCALE, SCALE)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    es = obj.modifiers.new("CAD_Edges", "EDGE_SPLIT")
    es.split_angle = math.radians(36.0)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    obj.parent = parent
    return obj


def create_helical_spring(name, x_mm, top_z_mm, rest_h_mm, material, parent):
    pts_per_turn = 18
    turns = 7.5
    n_pts = int(turns * pts_per_turn) + 1
    cd = bpy.data.curves.new(name=f"{name}_C", type="CURVE")
    cd.dimensions = "3D"
    cd.resolution_u = 4
    cd.bevel_depth = 0.21 * SCALE
    cd.bevel_resolution = 4
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(n_pts - 1)
    r = 1.18 * SCALE
    h = rest_h_mm * SCALE
    for i in range(n_pts):
        u = i / (n_pts - 1)
        ang = u * turns * 2.0 * math.pi
        sp.points[i].co = (r * math.cos(ang), r * math.sin(ang), -u * h, 1.0)
    obj = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    obj.location = (x_mm * SCALE, 0.0, top_z_mm * SCALE)
    obj.data.materials.append(material)
    return obj


def build_hallway_door_world():
    """Heller, moderner Wohnungsflur mit echter Eichenholz-Eingangstür, weißer Zarge & Edelstahl-Klinke."""
    root = bpy.data.objects.new("HallwayWorld", None)
    bpy.context.collection.objects.link(root)

    wall_mat = kit.make_mat("Hall_PlasterWall", (0.86, 0.85, 0.82), metallic=0.0, roughness=0.78)
    trim_mat = kit.make_mat("Hall_WhiteFrame", (0.93, 0.93, 0.91), metallic=0.0, roughness=0.36)
    floor_mat = kit.make_mat("Hall_OakFloor", (0.42, 0.29, 0.17), metallic=0.0, roughness=0.42)
    oak_door = kit.make_mat("Door_WarmOak", (0.16, 0.088, 0.042), metallic=0.0, roughness=0.46)
    oak_cut = kit.make_mat("Door_CutFace", (0.11, 0.062, 0.030), metallic=0.0, roughness=0.58)
    inox = make_metal_pbr("Door_InoxHandle", (0.68, 0.72, 0.76), metallic=0.92, roughness=0.22)
    dark_cavity = kit.make_mat("Lock_CavityDark", (0.025, 0.032, 0.045), metallic=0.30, roughness=0.55)

    # Flur-Boden & Rückwand
    kit.add_box("Hall_Floor", (0.0, 0.0, -0.02), (6.0, 5.0, 0.04), floor_mat, parent=root)
    kit.add_box("Hall_BackWall", (0.0, 0.62, 1.40), (6.0, 0.08, 3.0), wall_mat, parent=root)
    kit.add_box("Hall_SideWall_R", (0.76, 0.0, 1.40), (0.08, 3.6, 3.0), wall_mat, parent=root)
    kit.add_box("Hall_Skirting", (0.0, 0.56, 0.06), (6.0, 0.03, 0.12), trim_mat, parent=root)

    # Weiße Türzarge rechts (wo der Türriegel einrastet!)
    frame_x = 0.42
    kit.add_box("DoorFrame_Right", (frame_x + 0.08, 0.06, 1.15), (0.16, 0.24, 2.30), trim_mat, bevel=0.008, parent=root)
    kit.add_box("DoorFrame_Top", (-0.15, 0.06, 2.26), (1.42, 0.24, 0.14), trim_mat, bevel=0.008, parent=root)
    # Schließblech in der Zarge
    kit.add_box("StrikePlate", (frame_x + 0.002, 0.0, 0.96), (0.012, 0.14, 0.44), inox, bevel=0.002, parent=root)

    # Massives Eichenholz-Türblatt (hinter & um das CAD-Schloss herum — sauber ausgespart!)
    # Schloss-Tasche: x = -0.22 .. +0.34, z = 0.80 .. 1.24
    kit.add_box("Door_BackSkin", (-0.14, 0.14, 1.05), (1.06, 0.05, 2.10), oak_door, bevel=0.006, parent=root)
    kit.add_box("Door_Lower", (-0.14, 0.03, 0.40), (1.06, 0.18, 0.80), oak_door, bevel=0.006, parent=root)
    kit.add_box("Door_Upper", (-0.14, 0.03, 1.66), (1.06, 0.18, 0.84), oak_door, bevel=0.006, parent=root)
    kit.add_box("Door_Left", (-0.45, 0.03, 1.02), (0.46, 0.18, 0.48), oak_door, bevel=0.006, parent=root)
    # Dunkle Einsteckschloss-Kammer hinter dem CAD-Zylinder (gibt super Kontrast zu den hellen Stiften!)
    kit.add_box("Mortise_PocketBack", (0.06, 0.095, 1.02), (0.58, 0.02, 0.46), dark_cavity, parent=root)
    # Edelstahl-Stulp (Stirnkante der Tür am Riegel)
    kit.add_box("Door_ForendTop", (0.39, 0.02, 1.15), (0.016, 0.14, 0.18), inox, bevel=0.002, parent=root)
    kit.add_box("Door_ForendBot", (0.39, 0.02, 0.84), (0.016, 0.14, 0.14), inox, bevel=0.002, parent=root)

    # Edelstahl-Türgriff (Klinke) oberhalb des Schlosses — gibt sofortige Tür-Erkennbarkeit!
    handle_z = 1.38
    kit.add_cyl("Handle_Rosette", (0.14, -0.075, handle_z), 0.055, 0.018, inox, rot=(math.pi / 2, 0, 0), segs=32, parent=root)
    kit.add_cyl("Handle_Neck", (0.14, -0.125, handle_z), 0.018, 0.09, inox, rot=(math.pi / 2, 0, 0), segs=24, parent=root)
    kit.add_cyl("Handle_Lever", (-0.01, -0.165, handle_z), 0.016, 0.30, inox, rot=(0, math.pi / 2, 0), segs=24, parent=root)
    kit.add_sphere("Handle_Bend", (0.14, -0.165, handle_z), 0.018, inox, segs=18, rings=12, parent=root)

    # ANIMIERBARE FRONT-BLENDE (Deckt das Schloss in den ersten Sekunden ab → gleitet für Live-Cutaway weg!)
    cover_grp = bpy.data.objects.new("Door_CutawayFront", None)
    cover_grp.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(cover_grp)
    cover_grp.parent = root

    # Holz-Deckel vor der Schloss-Kammer + schicke Edelstahl-Schlossblende
    kit.add_box("Cover_OakPanel", (0.08, -0.055, 1.02), (0.60, 0.04, 0.44), oak_door, bevel=0.004, parent=cover_grp)
    kit.add_box("Cover_Escutcheon", (0.05, -0.082, 1.02), (0.44, 0.016, 0.30), inox, bevel=0.005, parent=cover_grp)
    # Kleines Schlüsselloch-Symbol auf der Edelstahl-Blende
    kit.add_cyl("Cover_KeyHoleTop", (-0.11, -0.092, 0.99), 0.032, 0.008, dark_cavity, rot=(math.pi / 2, 0, 0), segs=24, parent=cover_grp)
    kit.add_box("Cover_KeyHoleSlot", (-0.11, -0.092, 0.955), (0.022, 0.010, 0.065), dark_cavity, parent=cover_grp)

    def add_area_light(name, loc, target, energy, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - lo.location).to_track_quat("-Z", "Y").to_euler()
        return lo

    # Sanfte Tageslicht-Fensterleuchte + Rim-Lights (satter Kontrast, kein Überstrahlen!)
    add_area_light("Flur_WindowKey", (-1.4, -2.1, 2.0), (0.0, 0.0, 1.02), energy=145, size=1.8, color=(1.0, 0.95, 0.88))
    add_area_light("Flur_CoolFill", (1.6, -1.8, 1.3), (0.0, 0.0, 1.02), energy=55, size=1.6, color=(0.82, 0.90, 1.0))
    add_area_light("Lock_MacroRim", (0.2, -0.75, 1.55), (0.04, 0.0, 1.00), energy=26, size=0.65, color=(1.0, 0.92, 0.74))

    return {"root": root, "cover_grp": cover_grp}


def build_cad_lock():
    """Importiert unsere 13 Build123d-CAD-Solids + 5 3D-Spiralfedern + Türriegel."""
    lock_root = bpy.data.objects.new("CAD_Lock_Root", None)
    lock_root.location = LOCK_ORIGIN
    bpy.context.collection.objects.link(lock_root)

    mat_housing = make_metal_pbr("CAD_HousingSteel", (0.56, 0.61, 0.68), metallic=0.92, roughness=0.25)
    mat_plug = make_metal_pbr("CAD_PlugGunmetal", (0.14, 0.16, 0.20), metallic=0.90, roughness=0.28)
    mat_key = make_metal_pbr("CAD_KeyBrass", (0.88, 0.64, 0.18), metallic=0.96, roughness=0.20, coat=0.20)
    mat_keypin = make_metal_pbr("CAD_KeyPinGold", (0.96, 0.76, 0.22), metallic=0.95, roughness=0.18)
    mat_drvpin = make_metal_pbr("CAD_DriverPinRed", (0.88, 0.20, 0.13), metallic=0.84, roughness=0.22, coat=0.30)
    mat_spring = make_metal_pbr("CAD_SpringSteel", (0.80, 0.84, 0.90), metallic=0.96, roughness=0.18)
    mat_bolt = make_metal_pbr("CAD_DeadboltSteel", (0.76, 0.80, 0.86), metallic=0.94, roughness=0.20)

    housing = import_cad_stl(CAD_DIR / "lock_cad_solid_0.stl", "CAD_Housing", mat_housing, lock_root)

    plug_pivot = bpy.data.objects.new("CAD_PlugPivot", None)
    plug_pivot.location = (0.0, 0.0, 0.0)
    bpy.context.collection.objects.link(plug_pivot)
    plug_pivot.parent = lock_root

    plug = import_cad_stl(CAD_DIR / "lock_cad_solid_1.stl", "CAD_Plug", mat_plug, plug_pivot)
    key_obj = import_cad_stl(CAD_DIR / "lock_cad_solid_2.stl", "CAD_Key", mat_key, plug_pivot)

    key_pins, driver_pins, springs = [], [], []
    for i in range(5):
        kp = import_cad_stl(CAD_DIR / f"lock_cad_solid_{3 + i}.stl", f"CAD_KeyPin_{i+1}", mat_keypin, plug_pivot)
        dp = import_cad_stl(CAD_DIR / f"lock_cad_solid_{8 + i}.stl", f"CAD_DriverPin_{i+1}", mat_drvpin, lock_root)
        sp = create_helical_spring(f"CAD_Spring_{i+1}", PIN_XS[i], CHAMBER_TOP_Z, REST_SPRING_H, mat_spring, lock_root)
        key_pins.append(kp)
        driver_pins.append(dp)
        springs.append(sp)

    # Goldene Trennlinie (Akzentfarbe 'gold' — leuchtet klar entlang aller 5 Spalte!)
    shear_mat = kit.make_mat("ShearLine_Gold", (1.0, 0.78, 0.16), metallic=0.0, roughness=0.1, emission=0.0, alpha=0.0)
    shear_bar = kit.add_box(
        "ShearLine_Bar",
        (19.0 * SCALE, -0.45 * SCALE, SHEAR_Z * SCALE),
        (37.5 * SCALE, 0.45 * SCALE, 0.46 * SCALE),
        shear_mat,
        parent=lock_root,
    )

    # Massiver Türriegel (Deadbolt) rechts im Türspalt — sichtbar in der Zarge → fährt sauber zurück!
    deadbolt = kit.add_box(
        "Door_Deadbolt",
        (0.57, -0.015, 0.00),
        (0.18, 0.068, 0.095),
        mat_bolt,
        bevel=0.005,
        parent=lock_root,
    )
    # Mitnehmer-Nocken (Cam) am hinteren Ende des Schließkerns
    kit.add_box("Plug_Cam", (39.5 * SCALE, 0.0, 4.5 * SCALE), (4.0 * SCALE, 5.0 * SCALE, 11.0 * SCALE), mat_plug, bevel=0.003, parent=plug_pivot)

    return {
        "root": lock_root,
        "housing": housing,
        "plug_pivot": plug_pivot,
        "key": key_obj,
        "key_pins": key_pins,
        "driver_pins": driver_pins,
        "springs": springs,
        "shear_bar": shear_bar,
        "shear_mat": shear_mat,
        "deadbolt": deadbolt,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cues", required=True)
    ap.add_argument("--out-frames", required=True)
    ap.add_argument("--quality", default="final")
    ap.add_argument("--samples", type=int, default=10)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--frames", default="")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = ap.parse_args(argv)

    cues = json.loads(Path(args.cues).read_text(encoding="utf-8"))
    fps = args.fps
    dur_s = float(cues["duration_s"])
    total_frames = int(math.ceil(dur_s * fps))

    t_cut = float(cues["t_cut"])
    t_insert = float(cues["t_insert"])
    t_shear = float(cues["t_shear"])
    t_turn = float(cues["t_turn"])

    # Wisonaut Standard-Setup (EEVEE + 2K Studio-HDRI + AgX + Bloom)
    res_map = {"draft": (540, 960), "final": (720, 1280), "cover": (1080, 1920)}
    rw, rh = res_map.get(args.quality, (720, 1280))
    scene = kit.setup_scene(
        theme="light",
        hdri="studio_small_09",
        width=rw,
        height=rh,
        fps=fps,
        frames=total_frames,
        samples=args.samples,
        exposure=-0.22,
        bloom=True,
        denoise=False,
        engine="EEVEE",
    )

    hw = build_hallway_door_world()
    lk = build_cad_lock()

    cam, target = kit.setup_camera(scene, lens=38.0, dof=False)

    # 3D-Tracker für mitwandernde Wisonaut-Callouts (tracks.json — exakte Bauteilzentren!)
    tracker = kit.TrackRecorder(scene, cam)
    tracker.add("pins", lk["driver_pins"][2], (20.0 * SCALE, 0.0, 9.0 * SCALE))
    tracker.add("teeth", lk["key"], (20.0 * SCALE, 0.0, 0.5 * SCALE))
    tracker.add("shear", lk["shear_bar"], (0.0, 0.0, 0.0))
    tracker.add("bolt", lk["deadbolt"], (0.0, 0.0, 0.0))

    def set_tree_hidden(obj, hidden: bool):
        obj.hide_render = hidden
        for ch in obj.children:
            set_tree_hidden(ch, hidden)

    def apply_frame(f: int):
        t = (f - 1) / fps

        # 1. Live-Cutaway der Holz-Türblende & Edelstahl-Rosette (gleitet sanft nach links-vorne weg & verschwindet!)
        cut_u = kit.ease_in_out_cubic(t_cut - 0.4, t_cut + 1.0, t)
        hw["cover_grp"].location = (-0.42 * cut_u, -0.18 * cut_u, 0.0)
        set_tree_hidden(hw["cover_grp"], cut_u > 0.72)

        # 2. Schlüssel-Einschub (-38.5 mm → 0.0 mm exakt zwischen t_insert und t_shear - 0.25)
        ins_u = kit.ease_in_out_cubic(t_insert, t_shear - 0.20, t)
        dx_mm = -38.5 * (1.0 - ins_u)
        lk["key"].location = (dx_mm * SCALE, 0.0, 0.0)

        # 3. Exakte physikalische Stift- & 3D-Feder-Kinematik
        for i in range(5):
            local_x = PIN_XS[i] - dx_mm
            tip_z = eval_pin_tip_z(local_x)
            dz_mm = tip_z - BITTING_Z[i]
            lk["key_pins"][i].location = (0.0, 0.0, dz_mm * SCALE)
            lk["driver_pins"][i].location = (0.0, 0.0, dz_mm * SCALE)
            drv_top_z = SHEAR_Z + 0.06 + DRV_H + dz_mm
            curr_h = max(1.6, CHAMBER_TOP_Z - drv_top_z)
            lk["springs"][i].scale = (1.0, 1.0, curr_h / REST_SPRING_H)

        # 4. Goldene Trennlinie (flasht genau ab t_shear bis t_turn + 0.3!)
        sh_in = kit.smoothstep(t_shear - 0.15, t_shear + 0.45, t)
        sh_out = 1.0 - kit.smoothstep(t_turn - 0.15, t_turn + 0.40, t)
        sh_val = sh_in * sh_out
        kit.set_emission(lk["shear_mat"], 14.0 * sh_val, (1.0, 0.78, 0.16))
        kit.set_alpha(lk["shear_mat"], 0.96 * sh_val)
        lk["shear_bar"].hide_render = sh_val <= 0.02

        # 5. 90°-Entriegelung des Kerns + Zurückfahren des massiven Türriegels!
        turn_u = kit.ease_in_out_cubic(t_turn, min(dur_s - 0.5, t_turn + 2.2), t)
        lk["plug_pivot"].rotation_euler = (math.radians(90.0 * turn_u), 0.0, 0.0)
        # Türriegel fährt klar sichtbar von 0.57 (in der Zarge) auf 0.43 (zurück im Schloss)!
        lk["deadbolt"].location = (0.57 - 0.14 * turn_u, -0.015, 0.00)

        # 6. Ruhige, geerdete Wisonaut-Kamerafahrt (Totale im Flur → saubere Cutaway-Halbtotale → 3/4 Entriegelung!)
        cam_kf = [
            (0.0,              Vector((-0.25, -1.65, 1.15)), Vector((0.02, 0.0, 1.04))),
            (t_cut + 0.8,      Vector((-0.02, -1.10, 1.08)), Vector((0.02, 0.0, 1.02))),
            (t_insert + 0.5,   Vector((0.02,  -0.96, 1.04)), Vector((0.01, 0.0, 1.01))),
            (t_shear + 0.4,    Vector((0.05,  -0.90, 1.03)), Vector((0.03, 0.0, 1.01))),
            (t_turn + 0.2,     Vector((-0.34, -1.06, 1.14)), Vector((0.09, 0.0, 1.00))),
            (dur_s + 0.5,      Vector((-0.18, -1.32, 1.16)), Vector((0.12, 0.0, 1.02))),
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
        print(f"✓ Alle {total_frames} Frames & tracks.json gespeichert.")


if __name__ == "__main__":
    main()
