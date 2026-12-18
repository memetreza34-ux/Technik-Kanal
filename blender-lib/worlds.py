"""Reale, individuelle Alltagswelten & Räume für Wisonaut (Blender 5.2, 9:16-sicher).

Alle Räume sind einheitlich für die Kamera bei -Y (Blick Richtung +Y) gebaut, mit
hoher Rückwand bis z = +4.8 m (nie ein abgeschnittener schwarzer Balken oben im Hochformat!)
und nutzen echte Poly-Haven CC0 PBR-Texturen + passende HDRI-Ausleuchtung.
"""

import math
import bpy
from mathutils import Vector

import kit

WORLD_HDRIS = {
    "kitchen_modern": "studio_small_09",
    "kitchen_bright": "kloppenheim_02",
    "bathroom": "studio_small_09",
    "workshop": "warm_restaurant_night",
    "livingroom": "kloppenheim_02",
    "garage": "kloppenheim_02",
    "desk": "brown_photostudio_02",
}


def recommended_hdri(world_name: str = "desk") -> str:
    """Liefert das passende CC0-HDRI für die jeweilige Raumwelt."""
    return WORLD_HDRIS.get(world_name, "studio_small_09")


def _procedural_tile_mat(name: str, col1, col2, grout, scale: float = 3.5, roughness: float = 0.22):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.pi / 2.0, 0.0, 0.0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = (*col1, 1.0)
    brick.inputs["Color2"].default_value = (*col2, 1.0)
    brick.inputs["Mortar"].default_value = (*grout, 1.0)
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.024
    brick.inputs["Brick Width"].default_value = 0.65
    brick.inputs["Row Height"].default_value = 0.30
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def add_kitchen_world(z_counter: float = 0.0, style: str = "modern"):
    """Echte Küche: Nussbaum-Arbeitsplatte (PBR), geflieste Rückwand, Oberschränke, LED-Leiste, Requisiten."""
    root = bpy.data.objects.new("World_Kitchen", None)
    bpy.context.collection.objects.link(root)

    wood_mat = kit.make_pbr_mat("World_Walnut", "american_walnut_veneer", scale=1.4, tint=(0.68, 0.52, 0.40), roughness_mul=1.05)
    tile_c1 = (0.14, 0.18, 0.22) if style == "modern" else (0.82, 0.80, 0.76)
    tile_c2 = (0.12, 0.16, 0.20) if style == "modern" else (0.78, 0.76, 0.72)
    grout = (0.06, 0.07, 0.09) if style == "modern" else (0.55, 0.54, 0.52)
    tile_mat = _procedural_tile_mat("World_KitchenTiles", tile_c1, tile_c2, grout, scale=3.8, roughness=0.22)
    cab_mat = kit.make_mat("World_KitchenCab", (0.16, 0.18, 0.21) if style == "modern" else (0.72, 0.74, 0.76), metallic=0.05, roughness=0.36)
    led_strip = kit.make_mat("World_UnderCabLED", (1.0, 0.90, 0.72), metallic=0.0, roughness=0.1, emission=4.2)
    steel = kit.make_mat("World_KitchenSteel", (0.76, 0.79, 0.83), metallic=0.92, roughness=0.24)
    sage = kit.make_mat("World_KitchenSage", (0.18, 0.36, 0.32), metallic=0.02, roughness=0.24)
    cream = kit.make_mat("World_KitchenCream", (0.86, 0.82, 0.75), metallic=0.02, roughness=0.26)

    # Tiefe Arbeitsplatte + hohe geflieste Wand hinten (+Y) bis z=+5.0
    kit.add_box("Kit_Counter", (0.0, 0.45, z_counter - 0.14), (10.0, 3.6, 0.28), wood_mat, bevel=0.02, parent=root)
    kit.add_box("Kit_WallBack", (0.0, 1.95, z_counter + 2.2), (12.0, 0.10, 5.6), tile_mat, parent=root)
    # Seitliche Küchenwände schließen Horizont sauber ab
    kit.add_box("Kit_WallL", (-5.5, 0.0, z_counter + 2.2), (0.12, 8.0, 5.6), cab_mat, parent=root)
    kit.add_box("Kit_WallR", (5.5, 0.0, z_counter + 2.2), (0.12, 8.0, 5.6), cab_mat, parent=root)
    # Oberschrank hinten oben (gibt Tiefe + echte Küche im oberen 9:16-Drittel!)
    kit.add_box("Kit_UpperCab", (0.0, 1.55, z_counter + 2.15), (9.6, 0.75, 1.35), cab_mat, bevel=0.02, parent=root)
    kit.add_box("Kit_UnderLED", (0.0, 1.32, z_counter + 1.46), (8.6, 0.05, 0.03), led_strip, parent=root)

    # Deko-Requisiten links/rechts im Hintergrund (stören nicht im Hero-Zentrum)
    kit.add_cyl("Kit_Jar", (-1.15, 1.15, z_counter + 0.16), 0.11, 0.32, sage, segs=24, parent=root)
    kit.add_cyl("Kit_JarLid", (-1.15, 1.15, z_counter + 0.33), 0.115, 0.04, wood_mat, segs=24, parent=root)
    kit.add_cyl("Kit_Pot", (1.28, 1.10, z_counter + 0.13), 0.12, 0.26, cream, segs=24, parent=root)
    kit.add_cyl("Kit_Canister", (1.58, 1.25, z_counter + 0.18), 0.10, 0.36, steel, segs=24, parent=root)

    # Natürliches Küchenlicht (warmes Arbeitslicht + kühles Fensterlicht links)
    kit.add_light("Kit_Key", "AREA", (1.8, -2.4, 2.8), 190.0, (1.0, 0.92, 0.80), size=2.4, rot=(0.95, 0.0, 0.65))
    kit.add_light("Kit_Window", "AREA", (-2.6, -1.6, 1.9), 110.0, (0.76, 0.88, 1.0), size=2.6, rot=(1.08, 0.0, -0.82))
    return {"root": root}


def add_bathroom_world(z_floor: float = -0.10):
    """Echtes Badezimmer: Helle Naturstein-/Fliesenwand (+Y), Keramik-Waschtisch, leuchtender Spiegelschrank."""
    root = bpy.data.objects.new("World_Bathroom", None)
    bpy.context.collection.objects.link(root)

    floor_mat = kit.make_pbr_mat("Bath_Concrete", "concrete_floor_worn_001", scale=1.8, tint=(0.62, 0.64, 0.66))
    wall_tile = _procedural_tile_mat("Bath_WallTile", (0.76, 0.78, 0.79), (0.72, 0.74, 0.76), (0.48, 0.50, 0.52), scale=4.2, roughness=0.20)
    vanity_oak = kit.make_pbr_mat("Bath_VanityOak", "oak_veneer_01", scale=1.6, tint=(0.76, 0.66, 0.54))
    mirror_glass = kit.make_mat("Bath_Mirror", (0.28, 0.34, 0.40), metallic=0.45, roughness=0.28)
    mirror_led = kit.make_mat("Bath_MirrorLED", (0.94, 0.97, 1.0), metallic=0.0, roughness=0.1, emission=1.2)

    kit.add_box("Bath_Counter", (0.0, 0.45, z_floor - 0.14), (10.0, 4.2, 0.28), floor_mat, bevel=0.02, parent=root)
    kit.add_box("Bath_WallBack", (0.0, 1.95, z_floor + 2.2), (12.0, 0.10, 5.6), wall_tile, parent=root)
    # Spiegel mit warmweißem LED-Rahmen hinten oben
    kit.add_box("Bath_MirrorFrame", (0.0, 1.88, z_floor + 1.55), (2.2, 0.06, 1.65), mirror_led, bevel=0.01, parent=root)
    kit.add_box("Bath_MirrorGlass", (0.0, 1.84, z_floor + 1.55), (2.10, 0.04, 1.55), mirror_glass, parent=root)
    # Holz-Ablage rechts im Hintergrund
    kit.add_box("Bath_Shelf", (1.65, 1.65, z_floor + 0.95), (0.95, 0.45, 0.06), vanity_oak, bevel=0.01, parent=root)

    kit.add_light("Bath_Top", "AREA", (0.4, -2.2, 2.9), 200.0, (0.96, 0.97, 1.0), size=2.4, rot=(0.95, 0.0, 0.2))
    kit.add_light("Bath_Side", "AREA", (-2.4, -1.5, 1.6), 95.0, (0.78, 0.90, 1.0), size=2.0, rot=(1.05, 0.0, -0.75))
    return {"root": root}


def add_workshop_world(z_bench: float = 0.0):
    """Echte Technik-Werkstatt: Eichen-Werkbank (PBR), Putz-/Lochwand (+Y), Werkzeug-Regal, warmes Arbeitslicht."""
    root = bpy.data.objects.new("World_Workshop", None)
    bpy.context.collection.objects.link(root)

    bench_oak = kit.make_pbr_mat("Work_BenchOak", "oak_veneer_01", scale=1.5, tint=(0.66, 0.50, 0.34), roughness_mul=1.08)
    wall_plaster = kit.make_pbr_mat("Work_WallPlaster", "plastered_wall_02", scale=1.8, tint=(0.24, 0.26, 0.30))
    peg_metal = kit.make_pbr_mat("Work_PegMetal", "metal_plate", scale=2.2, tint=(0.26, 0.29, 0.34), metallic=0.85)
    lamp_amber = kit.make_mat("Work_LampEmit", (1.0, 0.82, 0.52), metallic=0.0, roughness=0.1, emission=4.5)
    tool_red = kit.make_mat("Work_ToolRed", (0.72, 0.16, 0.14), metallic=0.25, roughness=0.36)

    kit.add_box("Work_Bench", (0.0, 0.45, z_bench - 0.14), (10.0, 3.8, 0.28), bench_oak, bevel=0.02, parent=root)
    kit.add_box("Work_WallBack", (0.0, 2.05, z_bench + 2.2), (12.0, 0.10, 5.6), wall_plaster, parent=root)
    kit.add_box("Work_Pegboard", (0.0, 1.94, z_bench + 1.15), (4.2, 0.05, 1.65), peg_metal, bevel=0.01, parent=root)
    kit.add_box("Work_Shelf", (-1.45, 1.68, z_bench + 1.52), (1.3, 0.48, 0.06), bench_oak, bevel=0.01, parent=root)
    kit.add_box("Work_ToolBox", (-1.45, 1.62, z_bench + 1.72), (0.62, 0.32, 0.34), tool_red, bevel=0.02, parent=root)
    kit.add_box("Work_LightBar", (0.0, 1.65, z_bench + 2.15), (2.4, 0.08, 0.05), lamp_amber, parent=root)

    kit.add_light("Work_Key", "AREA", (1.6, -2.5, 2.7), 210.0, (1.0, 0.88, 0.72), size=2.2, rot=(0.95, 0.0, 0.55))
    kit.add_light("Work_CoolRim", "AREA", (-2.6, -1.2, 1.8), 115.0, (0.68, 0.86, 1.0), size=2.2, rot=(1.05, 0.0, -0.85))
    return {"root": root}


def add_livingroom_world(z_floor: float = -0.10):
    """Echtes Wohnzimmer / Flur: Holzboden, weiße Putzwand (+Y), Fußleiste, Bilderrahmen, warmes Fensterlicht."""
    root = bpy.data.objects.new("World_LivingRoom", None)
    bpy.context.collection.objects.link(root)

    floor_oak = kit.make_pbr_mat("Liv_FloorOak", "oak_veneer_01", scale=1.4, tint=(0.62, 0.48, 0.34))
    wall_plaster = kit.make_pbr_mat("Liv_WallPlaster", "plastered_wall_02", scale=2.0, tint=(0.76, 0.74, 0.70))
    skirting = kit.make_mat("Liv_SkirtWhite", (0.86, 0.85, 0.82), metallic=0.0, roughness=0.35)
    frame_dark = kit.make_mat("Liv_FrameDark", (0.12, 0.12, 0.14), metallic=0.1, roughness=0.35)

    kit.add_box("Liv_Floor", (0.0, 0.4, z_floor - 0.14), (12.0, 8.0, 0.28), floor_oak, parent=root)
    kit.add_box("Liv_WallBack", (0.0, 2.1, z_floor + 2.2), (12.0, 0.10, 5.6), wall_plaster, parent=root)
    kit.add_box("Liv_Skirt", (0.0, 2.02, z_floor + 0.10), (12.0, 0.05, 0.20), skirting, parent=root)
    # Dekorativer Bilderrahmen mit minimalistischem geometrischem Motiv (kein leerer grauer Platzhalter)
    art_teal = kit.make_mat("Liv_ArtTeal", (0.14, 0.42, 0.46), metallic=0.0, roughness=0.45)
    art_gold = kit.make_mat("Liv_ArtGold", (0.86, 0.64, 0.24), metallic=0.1, roughness=0.38)
    kit.add_box("Liv_ArtFrame", (1.25, 2.02, z_floor + 1.55), (0.95, 0.04, 1.20), frame_dark, bevel=0.01, parent=root)
    kit.add_box("Liv_ArtMat", (1.25, 2.00, z_floor + 1.55), (0.85, 0.03, 1.10), skirting, parent=root)
    kit.add_box("Liv_ArtBlock", (1.16, 1.985, z_floor + 1.42), (0.42, 0.01, 0.56), art_teal, parent=root)
    kit.add_cyl("Liv_ArtCircle", (1.36, 1.982, z_floor + 1.72), 0.14, 0.01, art_gold, rot=(math.pi / 2, 0, 0), segs=24, parent=root)

    kit.add_light("Liv_Sun", "AREA", (-2.2, -2.4, 2.6), 195.0, (1.0, 0.94, 0.82), size=2.6, rot=(0.95, 0.0, -0.65))
    kit.add_light("Liv_Fill", "AREA", (2.4, -1.8, 1.8), 95.0, (0.78, 0.88, 1.0), size=2.2, rot=(1.05, 0.0, 0.72))
    return {"root": root}


def add_garage_world(z_floor: float = -0.10):
    """Echte Garage / Straße: Abgenutzter Betonboden (PBR), verputzte Garagenwand, Sicherheitsstreifen, Werkstattleuchte."""
    root = bpy.data.objects.new("World_Garage", None)
    bpy.context.collection.objects.link(root)

    conc_floor = kit.make_pbr_mat("Gar_ConcreteFloor", "concrete_floor_worn_001", scale=1.5, tint=(0.36, 0.38, 0.40))
    wall_mat = kit.make_pbr_mat("Gar_WallPlaster", "plastered_wall_02", scale=1.6, tint=(0.48, 0.50, 0.52))
    stripe_yel = kit.make_mat("Gar_SafetyStripe", (0.92, 0.68, 0.14), metallic=0.0, roughness=0.45)
    tube_led = kit.make_mat("Gar_CeilingTube", (0.95, 0.98, 1.0), metallic=0.0, roughness=0.1, emission=4.2)

    kit.add_box("Gar_Floor", (0.0, 0.2, z_floor - 0.14), (14.0, 10.0, 0.28), conc_floor, parent=root)
    kit.add_box("Gar_WallBack", (0.0, 2.35, z_floor + 2.2), (14.0, 0.12, 5.8), wall_mat, parent=root)
    kit.add_box("Gar_Stripe1", (0.0, 2.28, z_floor + 0.55), (12.0, 0.02, 0.14), stripe_yel, parent=root)
    kit.add_box("Gar_Stripe2", (0.0, 2.28, z_floor + 0.34), (12.0, 0.02, 0.06), stripe_yel, parent=root)
    kit.add_box("Gar_TubeLight", (0.0, 1.85, z_floor + 2.45), (3.2, 0.10, 0.06), tube_led, parent=root)

    kit.add_light("Gar_Key", "AREA", (1.6, -2.5, 2.9), 220.0, (0.98, 0.95, 0.88), size=2.6, rot=(0.95, 0.0, 0.50))
    kit.add_light("Gar_Daylight", "AREA", (-2.8, -1.4, 2.0), 120.0, (0.74, 0.88, 1.0), size=2.4, rot=(1.05, 0.0, -0.85))
    return {"root": root}


def add_room_desk_world(z_desk: float = 0.0):
    """Moderner Technik-Schreibtisch: Eichenplatte (PBR), weiche Wand (+Y), Monitor-Silhouette / Regalboden."""
    root = bpy.data.objects.new("World_Desk", None)
    bpy.context.collection.objects.link(root)

    desk_oak = kit.make_pbr_mat("Desk_Oak", "oak_veneer_01", scale=1.5, tint=(0.64, 0.48, 0.34))
    wall_mat = kit.make_pbr_mat("Desk_Wall", "plastered_wall_02", scale=1.8, tint=(0.28, 0.32, 0.38))
    desk_pad = kit.make_pbr_mat("Desk_Felt", "bi_stretch", scale=2.8, tint=(0.14, 0.16, 0.20))
    led_warm = kit.make_mat("Desk_BackLED", (1.0, 0.84, 0.58), metallic=0.0, roughness=0.1, emission=3.5)

    kit.add_box("Desk_Top", (0.0, 0.45, z_desk - 0.14), (10.0, 3.8, 0.28), desk_oak, bevel=0.02, parent=root)
    kit.add_box("Desk_Mat", (0.0, 0.0, z_desk + 0.004), (1.8, 0.95, 0.008), desk_pad, bevel=0.004, parent=root)
    kit.add_box("Desk_WallBack", (0.0, 2.05, z_desk + 2.2), (12.0, 0.10, 5.6), wall_mat, parent=root)
    kit.add_box("Desk_Shelf", (0.0, 1.82, z_desk + 1.38), (3.8, 0.38, 0.05), desk_oak, bevel=0.01, parent=root)
    kit.add_box("Desk_LED", (0.0, 1.98, z_desk + 1.34), (3.6, 0.03, 0.03), led_warm, parent=root)

    kit.add_light("Desk_Key", "AREA", (1.7, -2.5, 2.6), 195.0, (1.0, 0.91, 0.80), size=2.4, rot=(0.95, 0.0, 0.58))
    kit.add_light("Desk_Fill", "AREA", (-2.5, -1.6, 1.8), 105.0, (0.74, 0.88, 1.0), size=2.4, rot=(1.05, 0.0, -0.78))
    return {"root": root}
