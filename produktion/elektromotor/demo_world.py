import math
import os
import sys
import bpy

sys.path.append("/Volumes/T7/Technik-Ausgaben/blender-lib")
import kit

OUT_DIR = "/Volumes/T7/Technik-Ausgaben/elektromotor_demo/frames"
TOTAL_FRAMES = 180


def build_scene():
    scene = kit.setup_scene(theme="night_industry", frames=TOTAL_FRAMES, samples=8, bloom=True)
    m = kit.palette()
    kit.setup_lights("night_industry")
    cam, tgt = kit.setup_camera(scene, lens=38.0, dof=True, fstop=2.8)

    stage = kit.add_studio_stage(theme="night_industry", z_floor=-0.65, size=14.0, add_pillars=True)

    # Sockel auf der Bühne
    kit.add_box("Base_Plinth", (0, 0, -0.57), (1.35, 0.95, 0.16), m["dark"], bevel=0.02)

    # Motor-Root
    motor_root = bpy.data.objects.new("MotorRoot", None)
    bpy.context.collection.objects.link(motor_root)
    motor_root.location = (0, 0, 0.05)

    # Äußeres Gehäuse (fährt in Explosionsansicht auseinander)
    shell_front = kit.add_cyl("Shell_Front", (0, 0.28, 0), 0.44, 0.36, m["steel"], rot=(math.pi / 2, 0, 0), parent=motor_root)
    shell_back = kit.add_cyl("Shell_Back", (0, -0.28, 0), 0.44, 0.36, m["steel"], rot=(math.pi / 2, 0, 0), parent=motor_root)
    glass_ring = kit.add_cyl("Shell_Glass", (0, 0, 0), 0.45, 0.22, m["glass"], rot=(math.pi / 2, 0, 0), parent=motor_root)

    # 3 Stator-Spulen (zeitversetzte Phasen: Cyan, Gold, Koralle/Rot)
    coil_mats = [
        kit.make_mat("Coil_U", (0.05, 0.72, 1.0), metallic=0.2, roughness=0.25, emission=2.6),
        kit.make_mat("Coil_V", (1.0, 0.72, 0.10), metallic=0.2, roughness=0.25, emission=2.6),
        kit.make_mat("Coil_W", (1.0, 0.22, 0.08), metallic=0.2, roughness=0.25, emission=2.6),
    ]
    coils = []
    for idx in range(6):
        ang = idx * (math.pi / 3.0)
        cx = math.cos(ang) * 0.31
        cz = math.sin(ang) * 0.31
        coil = kit.add_box(
            f"StatorCoil_{idx}",
            (cx, 0, cz),
            (0.11, 0.28, 0.14),
            coil_mats[idx % 3],
            bevel=0.015,
            rot=(0, -ang, 0),
            parent=motor_root,
        )
        coils.append((coil, idx % 3))

    # Rotor + Welle (dreht sich synchron zum Drehfeld)
    rotor_root = bpy.data.objects.new("RotorRoot", None)
    bpy.context.collection.objects.link(rotor_root)
    rotor_root.parent = motor_root

    kit.add_cyl("Rotor_Core", (0, 0, 0), 0.18, 0.34, m["copper"], rot=(math.pi / 2, 0, 0), parent=rotor_root)
    kit.add_cyl("Rotor_Shaft", (0, 0.12, 0), 0.045, 0.96, m["chrome"], rot=(math.pi / 2, 0, 0), parent=rotor_root)
    # Sichtbare Magnet-Pole (Nord/Süd) am Rotor für klare Drehbewegung
    kit.add_box("Pole_N", (0, 0, 0.17), (0.09, 0.30, 0.04), m["red"], bevel=0.008, parent=rotor_root)
    kit.add_box("Pole_S", (0, 0, -0.17), (0.09, 0.30, 0.04), m["cyan"], bevel=0.008, parent=rotor_root)

    # Drehfeld-Pfeil-Ring vor dem Motor
    field_ring = bpy.data.objects.new("FieldRing", None)
    bpy.context.collection.objects.link(field_ring)
    field_ring.parent = motor_root
    flow_mat = kit.make_flow_mat("FieldFlow", (0.08, 0.82, 1.0), (1.0, 0.78, 0.12), emission=3.0)
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0)
        ax = math.cos(ang) * 0.27
        az = math.sin(ang) * 0.27
        kit.add_arrow(
            f"FieldArrow_{k}",
            (ax, 0.24, az),
            length=0.14,
            r=0.014,
            mat=flow_mat,
            rot=(0, -ang + math.pi / 2, 0),
            parent=field_ring,
        )

    explode_parts = [
        (shell_front, (0, 0.28, 0), (0, 0.95, 0)),
        (shell_back, (0, -0.28, 0), (0, -0.92, 0)),
        (glass_ring, (0, 0, 0), (0, 0, 0.85)),
    ]

    def apply_frame(f: int):
        kit.animate_stage(stage, f)
        kit.update_flow(flow_mat, f, speed=0.05)

        # Explosion ab Frame 45..90
        kit.animate_explode(explode_parts, f, start_f=45, dur_f=45, use_back=True)

        # 3-Phasen-Puls auf den Spulen
        for idx, mat in enumerate(coil_mats):
            phase = f * 0.16 - idx * (2.0 * math.pi / 3.0)
            strength = 1.2 + 2.8 * (0.5 + 0.5 * math.sin(phase))
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Emission Strength"].default_value = strength

        # Rotor & Drehfeld drehen kontinuierlich mit weichem Anlauf
        spin_speed = kit.smoothstep(20, 75, f) * 0.12
        rotor_root.rotation_euler = (0, f * spin_speed, 0)
        field_ring.rotation_euler = (0, f * spin_speed, 0)

        # Sanfte Kamera-Fahrt: erst Totale, dann näher ans Innenleben
        cam_p = kit.ease_in_out_cubic(1, 140, f)
        cam.location = kit.lerp_v3((1.65, 2.35, 0.65), (1.10, 1.55, 0.42), cam_p)
        tgt.location = kit.lerp_v3((0.0, 0.0, 0.05), (0.0, 0.05, 0.05), cam_p)

    return scene, apply_frame


if __name__ == "__main__":
    scene, apply_fn = build_scene()
    kit.render_frames(scene, OUT_DIR, apply_fn, test_frames=(25, 115))
