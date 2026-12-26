"""Stage 3 & 4 (Interactive Studio – Environment, Art Direction, Materials & Lighting).

Runs statefully on top of `tape_measure.blend` (preserves Stage 2 geometry — never rebuilds it!).
Adds:
  - Craftsman's dark charcoal self-healing cutting mat with procedural cm/mm grid + warm oak desk edge
  - Background craft props (hexagonal cedar pencil + brass machinist square) in soft bokeh
  - 100 % code-generated high-res millimeter/centimeter ruler texture on the yellow steel blade
  - Premium PBR materials (amber ABS, obsidian rubber, blued spring steel with animatable tension glow, chrome)
  - Dramatic warm desk-lamp key + cool window rim lighting
"""

import math
from pathlib import Path

import bpy
from mathutils import Vector

OUT_DIR = Path("/Volumes/T7/Technik-Ausgaben/interactive-studio-massband")


def generate_ruler_texture(out_png: Path):
    """100 % pure Python procedural texture: real yellow steel tape measure cm/mm ticks & numbers."""
    from PIL import Image, ImageDraw, ImageFont

    W, H = 3800, 220  # 38 cm x 1.9 cm => 100 px per cm, 10 px per mm!
    im = Image.new("RGB", (W, H), (242, 186, 22))
    d = ImageDraw.Draw(im)

    # Subtle satin clearcoat gradient across curved width
    for y in range(H):
        v = abs((y / H) * 2.0 - 1.0)
        shade = int(14 * (1.0 - v * v))
        d.line([(0, y), (W, y)], fill=(min(255, 236 + shade), min(255, 178 + shade), max(0, 18 + shade // 2)))

    font_path = "/System/Library/Fonts/Avenir Next.ttc"
    try:
        f_cm = ImageFont.truetype(font_path, 62, index=8)
        f_mm = ImageFont.truetype(font_path, 28, index=8)
    except Exception:
        f_cm = ImageFont.load_default()
        f_mm = f_cm

    # Draw crisp mm, 5mm, and 1cm ticks along BOTH top & bottom edges (flipped X so 0 is at end-hook right!)
    for mm in range(1, 380):
        x = W - mm * 10
        if mm % 10 == 0:
            cm = mm // 10
            col = (195, 28, 24) if cm % 10 == 0 else (20, 22, 26)
            d.rectangle((x - 3, 0, x + 3, 54), fill=col)
            d.rectangle((x - 3, H - 54, x + 3, H), fill=col)
            d.text((x - 24, 72), str(cm), font=f_cm, fill=col)
        elif mm % 5 == 0:
            d.rectangle((x - 2, 0, x + 2, 38), fill=(26, 28, 32))
            d.rectangle((x - 2, H - 38, x + 2, H), fill=(26, 28, 32))
        else:
            d.rectangle((x - 1, 0, x + 1, 24), fill=(32, 34, 38))
            d.rectangle((x - 1, H - 24, x + 1, H), fill=(32, 34, 38))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_png)
    return out_png


def make_pbr(name, color, metallic=0.0, roughness=0.35, coat=0.0, aniso=0.0, bump_scale=50.0, bump_str=0.0, emission=None, em_str=0.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Coat Weight"].default_value = coat
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    if bump_str > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale
        n.inputs["Detail"].default_value = 7.0
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_str
        bmp.inputs["Distance"].default_value = 0.0015
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cutting_mat():
    """Dark petrol-charcoal craftsman cutting mat with crisp subtle procedural centimeter grid."""
    mat = bpy.data.materials.new("CuttingMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 20.0  # 5 cm clean grid squares
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.1
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.045, 0.068, 0.078, 1.0)
    brick.inputs["Color2"].default_value = (0.042, 0.065, 0.075, 1.0)
    brick.inputs["Mortar"].default_value = (0.17, 0.25, 0.27, 1.0)
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.62

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 220.0
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.04
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_ruler_blade_mat(png_path: Path):
    mat = bpy.data.materials.new("YellowRulerSteel")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(png_path))
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["Coat Weight"].default_value = 0.55
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_materials(ruler_png: Path):
    mats = {
        "abs_amber": make_pbr("AmberABS", (0.88, 0.44, 0.03), metallic=0.0, roughness=0.28, coat=0.35, bump_scale=180.0, bump_str=0.015),
        "rubber": make_pbr("ObsidianRubber", (0.045, 0.048, 0.055), metallic=0.0, roughness=0.78, bump_scale=240.0, bump_str=0.05),
        "chrome": make_pbr("BrushedChrome", (0.84, 0.86, 0.89), metallic=0.98, roughness=0.16, aniso=0.35, bump_str=0.008),
        "dark_steel": make_pbr("DarkAxleSteel", (0.14, 0.16, 0.19), metallic=0.95, roughness=0.28, bump_str=0.012),
        "spool_dark": make_pbr("SpoolPolymer", (0.07, 0.08, 0.095), metallic=0.0, roughness=0.42, bump_str=0.01),
        "wound_yellow": make_pbr("WoundTapeYellow", (0.88, 0.64, 0.06), metallic=0.35, roughness=0.26, coat=0.4, bump_str=0.01),
        "blued_spring": make_pbr("BluedRecoilSpring", (0.14, 0.26, 0.42), metallic=0.97, roughness=0.18, aniso=0.4, bump_str=0.008, emission=(1.0, 0.42, 0.06), em_str=0.0),
        "ruler": make_ruler_blade_mat(ruler_png),
        "lock_red": make_pbr("LockAccent", (0.68, 0.12, 0.09), metallic=0.0, roughness=0.34, coat=0.25, bump_str=0.015),
        "cutting_mat": make_cutting_mat(),
        "oak": make_pbr("WorkbenchOak", (0.28, 0.16, 0.08), roughness=0.48, coat=0.15, bump_scale=18.0, bump_str=0.03),
        "brass": make_pbr("CraftBrass", (0.82, 0.60, 0.20), metallic=0.96, roughness=0.24, bump_str=0.01),
        "cedar": make_pbr("PencilCedar", (0.72, 0.34, 0.12), roughness=0.45, coat=0.2),
    }

    def set_mat(obj_name, m):
        o = bpy.data.objects.get(obj_name)
        if o and o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(m)

    set_mat("CaseBackShell", mats["abs_amber"])
    set_mat("CaseFrontShell", mats["abs_amber"])
    set_mat("RubberGripBack", mats["rubber"])
    set_mat("RubberGripFront", mats["rubber"])
    for i in range(4):
        set_mat(f"CaseScrew_{i}", mats["chrome"])
        set_mat(f"WoundTapeLayer_{i}", mats["wound_yellow"])
    set_mat("CentralSlottedAxle", mats["chrome"])
    set_mat("AxleAnchorSlot", mats["spool_dark"])
    set_mat("SpoolDrumWall", mats["spool_dark"])
    set_mat("RecoilSpiralSpring", mats["blued_spring"])
    set_mat("ThumbLockButton", mats["lock_red"])
    set_mat("MeasuringBlade", mats["ruler"])
    set_mat("EndHookPlate", mats["chrome"])
    set_mat("EndHookLip", mats["chrome"])
    for o in bpy.data.objects:
        if o.name.startswith("HookRivet_"):
            set_mat(o.name, mats["chrome"])

    return mats


def build_workbench_environment(mats):
    if bpy.data.objects.get("WorkbenchWorld"):
        return
    env = bpy.data.objects.new("WorkbenchWorld", None)
    bpy.context.collection.objects.link(env)

    # Dark petrol-charcoal cutting mat resting at z = 0.0
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.14, 0.04, -0.002))
    mat_pad = bpy.context.active_object
    mat_pad.name = "CuttingMatPad"
    mat_pad.scale = (0.95, 0.56, 0.004)
    bpy.ops.object.transform_apply(scale=True)
    mat_pad.modifiers.new("Bevel", "BEVEL").width = 0.001
    mat_pad.data.materials.append(mats["cutting_mat"])
    mat_pad.parent = env

    # Warm solid oak drafting table underneath the cutting mat
    bpy.ops.mesh.primitive_plane_add(size=2.6, location=(0.12, 0.05, -0.0045))
    desk = bpy.context.active_object
    desk.name = "OakWorkbench"
    desk.data.materials.append(mats["oak"])
    desk.parent = env

    # Subtle dark architectural studio backdrop wall behind desk
    bpy.ops.mesh.primitive_plane_add(size=2.8, location=(0.12, 0.62, 0.55), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    wall.name = "WorkshopWall"
    wall.data.materials.append(make_pbr("WallSlate", (0.06, 0.075, 0.09), roughness=0.85))
    wall.parent = env

    # Craftsman prop 1: Hexagonal cedar carpenter pencil in soft background bokeh
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0042, depth=0.16, location=(-0.10, 0.14, 0.0045), rotation=(0, math.pi / 2, math.radians(-18)))
    pen = bpy.context.active_object
    pen.name = "WorkshopPencil"
    pen.data.materials.append(mats["cedar"])
    pen.parent = env

    # Craftsman prop 2: Brushed brass machinist L-square resting in back-right bokeh
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.30, 0.18, 0.002))
    sq1 = bpy.context.active_object
    sq1.name = "BrassSquareA"
    sq1.scale = (0.18, 0.022, 0.003)
    sq1.rotation_euler = (0, 0, math.radians(12))
    sq1.data.materials.append(mats["brass"])
    sq1.parent = env

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.22, 0.25, 0.002))
    sq2 = bpy.context.active_object
    sq2.name = "BrassSquareB"
    sq2.scale = (0.022, 0.14, 0.003)
    sq2.rotation_euler = (0, 0, math.radians(12))
    sq2.data.materials.append(mats["brass"])
    sq2.parent = env


def setup_lighting():
    # Remove any old lights
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    world = bpy.data.worlds.get("CraftWorld") or bpy.data.worlds.new("CraftWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.07, 0.09, 0.12, 1.0)
    bg.inputs["Strength"].default_value = 0.35

    def add_area(name, loc, target, energy, size, color):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        l.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return l

    # Warm directional craftsman desk lamp from upper-left
    add_area("DeskLampKey", (-0.28, -0.32, 0.42), (0.06, 0.0, 0.03), 26.0, 0.28, (1.0, 0.90, 0.74))
    # Crisp cool window rim light catching the blued spiral steel spring & chrome hook!
    add_area("WindowRim", (0.36, 0.24, 0.34), (0.02, 0.0, 0.03), 18.0, 0.36, (0.76, 0.88, 1.0))
    # Subtle soft front fill revealing the internal spring chamber clearly
    add_area("ChamberFill", (0.02, -0.36, 0.12), (0.0, 0.0, 0.038), 5.5, 0.25, (0.95, 0.97, 1.0))

    # Color management
    sc = bpy.context.scene
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0


ruler_png = OUT_DIR / "ruler_tex.png"
mats = assign_materials(ruler_png)
build_workbench_environment(mats)
setup_lighting()
bpy.ops.file.pack_all()
