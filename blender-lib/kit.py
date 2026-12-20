"""Wiederverwendbare Blender-EEVEE-Bibliothek für Technik-Kanal Shorts (9:16).
Spart Tokens und Renderzeit bei gleichbleibender Studio-Qualität.
"""

import json
import os
import sys
from math import cos, exp, pi, sin
import bpy
from mathutils import Vector


# ---------------------------------------------------------------------------
# Easing & Motion-Kurven
# ---------------------------------------------------------------------------

def _norm(a: float, b: float, x: float) -> float:
    return max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))


def smoothstep(a: float, b: float, x: float) -> float:
    t = _norm(a, b, x)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(a: float, b: float, x: float) -> float:
    t = _norm(a, b, x)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(a: float, b: float, x: float) -> float:
    t = _norm(a, b, x)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(a: float, b: float, x: float, overshoot: float = 1.70158) -> float:
    """Einrast-Kurve mit leichtem Überschwinger (ideal für Bauteile)."""
    t = _norm(a, b, x)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


def ease_spring(a: float, b: float, x: float, damping: float = 6.0, freq: float = 18.0) -> float:
    """Physikalische Feder-Dämpfungskurve."""
    t = _norm(a, b, x)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return 1.0 - exp(-damping * t) * cos(freq * t)


def pulse(f: float, start_f: float, dur_f: float) -> float:
    """Glockenkurve 0 -> 1 -> 0 für Impulse, Funken oder Schläge."""
    t = _norm(start_f, start_f + max(1.0, dur_f), f)
    return sin(pi * t) ** 2 if 0.0 < t < 1.0 else 0.0


def lerp_v3(a, b, t: float) -> Vector:
    return Vector(a).lerp(Vector(b), t)


# ---------------------------------------------------------------------------
# Szene, Welt & Compositor-Bloom
# ---------------------------------------------------------------------------

_WORLD_MOODS = {
    "light": ((0.60, 0.65, 0.72), 0.40, -0.20),
    "black": ((0.006, 0.008, 0.012), 0.22, 0.05),
    "dark": ((0.012, 0.016, 0.026), 0.30, 0.05),
    "night_industry": ((0.012, 0.018, 0.032), 0.32, 0.06),
    "clean_lab": ((0.72, 0.80, 0.88), 0.55, -0.15),
    "warm_workshop": ((0.16, 0.11, 0.07), 0.45, 0.05),
    "cyber_neon": ((0.02, 0.015, 0.06), 0.35, 0.10),
    "daylight": ((0.55, 0.72, 0.92), 0.65, -0.25),
}


ASSETS_DIR = "/Volumes/T7/Technik-Ausgaben/blender-lib/assets"


def setup_studio_world(world, bg_col, bg_str: float, softbox: bool = True, hdri: str = "studio_small_09"):
    """Konfiguriert die Welt mit sauberer Kamera-Hintergrundfarbe + echtem CC0-Studio-HDRI für Metallglanz."""
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.name = "CameraBackground"
    bg_cam.inputs["Color"].default_value = (*bg_col, 1.0)
    bg_cam.inputs["Strength"].default_value = bg_str

    if not softbox:
        nt.links.new(bg_cam.outputs["Background"], out.inputs["Surface"])
        return

    lp = nt.nodes.new("ShaderNodeLightPath")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    bg_refl = nt.nodes.new("ShaderNodeBackground")

    hdri_path = os.path.join(ASSETS_DIR, "hdri", f"{hdri}_2k.hdr") if hdri else ""
    if hdri_path and os.path.exists(hdri_path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path, check_existing=True)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, 0.8)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg_refl.inputs["Color"])
        bg_refl.inputs["Strength"].default_value = max(0.85, bg_str * 1.9)
    else:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "B_SPLINE"
        ramp.color_ramp.elements[0].position = 0.05
        ramp.color_ramp.elements[0].color = (bg_col[0] * 1.1 + 0.015, bg_col[1] * 1.1 + 0.018, bg_col[2] * 1.2 + 0.025, 1.0)
        el_mid = ramp.color_ramp.elements.new(0.55)
        el_mid.color = (0.14, 0.17, 0.22, 1.0)
        ramp.color_ramp.elements[-1].position = 0.88
        ramp.color_ramp.elements[-1].color = (0.92, 0.95, 1.0, 1.0)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg_refl.inputs["Color"])
        bg_refl.inputs["Strength"].default_value = max(0.75, bg_str * 1.6)

    # Nur Glossy-Reflexionen sehen das Studio-HDRI -> echter Studio-Glanz auf Metall/Glas,
    # während Kamera und matter schwarzer Studio-Boden sauber tiefschwarz bleiben!
    nt.links.new(lp.outputs["Is Glossy Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bg_cam.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_refl.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def set_world_bg(scene, color, strength: float):
    """Aktualisiert sicher die Kamera-Hintergrundfarbe im World-Shader (auch bei Softbox-Setup)."""
    nt = scene.world.node_tree
    bg = nt.nodes.get("CameraBackground") or nt.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*color, 1.0)
        bg.inputs["Strength"].default_value = strength


def enable_cycles_metal(
    scene,
    samples: int = 20,
    adaptive_threshold: float = 0.025,
    max_bounces: int = 6,
    hdri: str = "studio_small_09",
    bg_col=(0.003, 0.004, 0.007),
    bg_str: float = 0.15,
    env_strength: float = 0.85,
):
    """Schaltet die Szene auf Apple Silicon Cycles Metal GPU mit OpenImageDenoise + echtem Studio-HDRI."""
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type == "METAL")
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = min(max_bounces, 4)
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 2

    # In Cycles: Kamera sieht tiefes Schwarz, alle Bounces & Reflexionen das echte 2K-Studio-HDRI
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, 1.1)
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.name = "CameraBackground"
    bg_cam.inputs["Color"].default_value = (*bg_col, 1.0)
    bg_cam.inputs["Strength"].default_value = bg_str

    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Strength"].default_value = env_strength
    hdri_path = os.path.join(ASSETS_DIR, "hdri", f"{hdri}_2k.hdr") if hdri else ""
    if hdri_path and os.path.exists(hdri_path):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path, check_existing=True)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg_env.inputs["Color"])
    else:
        bg_env.inputs["Color"].default_value = (0.25, 0.30, 0.38, 1.0)

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def setup_hero_lights():
    """Produktfotografie-Lichtregie für Cycles/EEVEE: weiches Key + Cyan-Rim + warmes Top-Rim."""
    add_light("KeySoft", "AREA", (0.95, 1.15, 0.85), 45, (1.0, 0.98, 0.96), size=0.8, rot=(1.05, 0.0, 2.45))
    add_light("RimCyan", "AREA", (-0.65, -0.75, 0.55), 35, (0.35, 0.88, 1.0), size=0.5, rot=(-1.1, 0.0, -0.75))
    add_light("RimWarm", "AREA", (0.55, -0.85, 0.95), 40, (1.0, 0.78, 0.45), size=0.6, rot=(-0.95, 0.0, 0.55))


RENDER_PRESETS = {
    "draft": {"width": 540, "height": 960, "samples": 8, "denoise": False},
    "final": {"width": 864, "height": 1536, "samples": 14, "denoise": True},
    "cover": {"width": 1080, "height": 1920, "samples": 28, "denoise": True},
}


def setup_scene(
    theme: str = "light",
    width: int = 864,
    height: int = 1536,
    fps: int = 30,
    frames: int = 450,
    samples: int = 14,
    exposure: float | None = None,
    bloom: bool = False,
    denoise: bool = True,
    softbox: bool = True,
    engine: str = "EEVEE",
    hdri: str = "studio_small_09",
    quality: str | None = None,
):
    """Initialisiert eine saubere EEVEE- oder Cycles-Metal-Szene (Presets: draft, final, cover)."""
    if quality and quality in RENDER_PRESETS:
        p = RENDER_PRESETS[quality]
        width, height, samples, denoise = p["width"], p["height"], p["samples"], p["denoise"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.render.use_compositing = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 6
    scene.eevee.taa_render_samples = samples
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    bg_col, bg_str, def_exp = _WORLD_MOODS.get(theme, _WORLD_MOODS["dark"])
    scene.view_settings.exposure = def_exp if exposure is None else exposure

    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    scene.world = world

    if engine.upper() == "CYCLES":
        enable_cycles_metal(scene, samples=max(16, samples), hdri=hdri, bg_col=bg_col, bg_str=bg_str)
        if bloom:
            enable_bloom(scene, bloom=True, denoise=False)
    else:
        setup_studio_world(world, bg_col, bg_str, softbox=softbox, hdri=hdri)
        if bloom or denoise:
            enable_bloom(scene, bloom=bloom, denoise=denoise)
    return scene


def enable_bloom(scene, threshold: float = 1.05, strength: float = 0.32, size: float = 0.6, bloom: bool = True, denoise: bool = True):
    """Aktiviert OpenImageDenoise + optionalen EEVEE-Bloom über den Blender 5.x Compositor."""
    nt = bpy.data.node_groups.new("StudioComp", "CompositorNodeTree")
    scene.compositing_node_group = nt
    scene.render.use_compositing = True
    nt.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = nt.nodes.new("CompositorNodeRLayers")
    out = nt.nodes.new("NodeGroupOutput")
    cur_sock = rl.outputs["Image"]

    if denoise:
        dn = nt.nodes.new("CompositorNodeDenoise")
        dn.inputs["HDR"].default_value = True
        dn.inputs["Prefilter"].default_value = "Accurate"
        nt.links.new(cur_sock, dn.inputs["Image"])
        cur_sock = dn.outputs["Image"]

    if bloom:
        glare = nt.nodes.new("CompositorNodeGlare")
        glare.inputs["Type"].default_value = "Bloom"
        glare.inputs["Quality"].default_value = "High"
        glare.inputs["Threshold"].default_value = threshold
        glare.inputs["Strength"].default_value = strength
        glare.inputs["Size"].default_value = size
        nt.links.new(cur_sock, glare.inputs["Image"])
        cur_sock = glare.outputs["Image"]

    nt.links.new(cur_sock, out.inputs["Image"])
    return nt


# ---------------------------------------------------------------------------
# Materialien & Animierbare Energie-Shader
# ---------------------------------------------------------------------------

def make_mat(
    name: str,
    color,
    metallic: float = 0.0,
    roughness: float = 0.4,
    emission: float = 0.0,
    alpha: float = 1.0,
    bump_scale: float = 0.0,
    bump_strength: float = 0.06,
):
    """Erstellt ein PBR-Material (optional mit Noise-Bump, Emission und Transparenz)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if bump_scale > 0:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = bump_scale
        tex.inputs["Detail"].default_value = 5.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_pbr_mat(
    name: str,
    asset_id: str,
    scale: float = 2.0,
    tint=None,
    metallic: float = 0.0,
    roughness_mul: float = 1.0,
    normal_strength: float = 0.55,
):
    """Lädt ein kostenloses CC0-PBR-Material (Diffuse/Roughness/Normal) mit Box-Projektion ohne UV-Zwang."""
    tdir = os.path.join(ASSETS_DIR, "pbr", asset_id)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def add_img(fname: str, non_color: bool = False):
        p = os.path.join(tdir, fname)
        if not os.path.exists(p):
            return None
        node = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(p, check_existing=True)
        if non_color:
            img.colorspace_settings.name = "Non-Color"
        node.image = img
        node.projection = "BOX"
        node.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    diff = add_img("diff.jpg", False)
    if diff:
        if tint is not None:
            # Vor dem Einfärben entsättigen, damit z. B. farbige CC0-Stoffe exakt den Wunschton annehmen
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(diff.outputs["Color"], bw.inputs["Color"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (*tint, 1.0)
            nt.links.new(bw.outputs["Val"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(diff.outputs["Color"], bsdf.inputs["Base Color"])

    rough = add_img("rough.jpg", True)
    if rough:
        if abs(roughness_mul - 1.0) > 1e-3:
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.use_clamp = True
            mul.inputs[1].default_value = roughness_mul
            nt.links.new(rough.outputs["Color"], mul.inputs[0])
            nt.links.new(mul.outputs["Value"], bsdf.inputs["Roughness"])
        else:
            nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])

    nor = add_img("nor.jpg", True)
    if nor:
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def import_glb(path: str, name: str = "ImportedGLB", loc=(0, 0, 0), scale: float = 1.0, rot=(0, 0, 0), parent=None):
    """Importiert ein kostenloses CC0-GLB/GLTF-Modell sauber unter einem gemeinsamen Root-Empty."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    root.scale = (scale, scale, scale)
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent
    for o in added:
        if o.parent is None:
            o.parent = root
    return root


def make_flow_mat(
    name: str,
    color_a,
    color_b,
    scale: float = 6.0,
    emission: float = 3.5,
):
    """Erstellt einen laufenden Energie-/Strom-Shader (über update_flow animierbar)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.25

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.name = "FlowMapping"
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Distortion"].default_value = 0.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*color_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*color_b, 1.0)

    nt.links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def update_flow(mat, f: float, speed: float = 0.04, axis: int = 2):
    """Verschiebt die Energie-Wellen eines Flow-Materials pro Frame."""
    mapping = mat.node_tree.nodes.get("FlowMapping")
    if mapping:
        mapping.inputs["Location"].default_value[axis] = -f * speed


def set_emission(mat, strength: float, color=None):
    """Aktualisiert Emissionsstärke und optional die Leuchtfarbe eines Materials."""
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Emission Strength"].default_value = strength
        if color is not None:
            bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
            bsdf.inputs["Base Color"].default_value = (*color, 1.0)


def set_alpha(mat, alpha: float):
    """Aktualisiert die Transparenz eines Materials (z. B. Gehäuseschnitt)."""
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Alpha"].default_value = alpha


def palette() -> dict:
    """Erweiterte Materialpalette für Technik-Kanal Shorts."""
    return {
        "wall": make_mat("Wall", (0.62, 0.60, 0.56), 0.0, 0.84, bump_scale=40.0),
        "oak": make_mat("Oak", (0.34, 0.19, 0.09), 0.0, 0.48, bump_scale=18.0),
        "white": make_mat("PlasticWhite", (0.86, 0.86, 0.84), 0.05, 0.28),
        "dark": make_mat("PlasticDark", (0.03, 0.035, 0.045), 0.08, 0.35),
        "chrome": make_mat("Chrome", (0.80, 0.84, 0.88), 0.95, 0.18),
        "steel": make_mat("Steel", (0.45, 0.50, 0.56), 0.85, 0.28, bump_scale=55.0),
        "brass": make_mat("Brass", (0.82, 0.56, 0.14), 0.92, 0.22),
        "copper": make_mat("Copper", (0.74, 0.34, 0.14), 0.92, 0.24),
        "glass": make_mat("Glass", (0.50, 0.76, 0.96), 0.05, 0.08, alpha=0.22),
        "cee_blue": make_mat("CEEBlue", (0.02, 0.18, 0.72), 0.12, 0.28),
        "cyan": make_mat("CyanGlow", (0.05, 0.72, 1.0), 0.0, 0.25, emission=3.4),
        "orange": make_mat("OrangeGlow", (1.0, 0.45, 0.06), 0.0, 0.25, emission=3.4),
        "red": make_mat("RedGlow", (1.0, 0.16, 0.03), 0.0, 0.25, emission=3.8),
        "gold": make_mat("GoldGlow", (1.0, 0.78, 0.10), 0.2, 0.25, emission=3.2),
        "violet": make_mat("VioletGlow", (0.68, 0.22, 1.0), 0.0, 0.25, emission=3.4),
        "emerald": make_mat("EmeraldGlow", (0.08, 0.88, 0.45), 0.0, 0.25, emission=3.0),
    }


# ---------------------------------------------------------------------------
# 3D-Bausteine
# ---------------------------------------------------------------------------

def add_box(name: str, loc, size, mat, bevel: float = 0.0, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_cyl(name: str, loc, r: float, h: float, mat, rot=(0, 0, 0), segs: int = 36, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_sphere(name: str, loc, r: float, mat, segs: int = 20, rings: int = 12, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segs, ring_count=rings)
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_torus(name: str, loc, major_r: float, minor_r: float, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=36,
        minor_segments=14,
        location=loc,
        rotation=rot,
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_arrow(name: str, loc, length: float, r: float, mat, rot=(0, 0, 0), parent=None):
    """Erstellt einen 3D-Kraft-/Fluss-Pfeil entlang der lokalen Z-Achse."""
    root = bpy.data.objects.new(name, None)
    root.location = loc
    root.rotation_euler = rot
    bpy.context.collection.objects.link(root)
    if parent:
        root.parent = parent

    shaft_len = length * 0.72
    head_len = length * 0.28
    add_cyl(f"{name}_Shaft", (0, 0, shaft_len * 0.5), r, shaft_len, mat, segs=18, parent=root)
    bpy.ops.mesh.primitive_cone_add(
        vertices=18,
        radius1=r * 2.3,
        radius2=0.0,
        depth=head_len,
        location=(0, 0, shaft_len + head_len * 0.5),
    )
    head = bpy.context.active_object
    head.name = f"{name}_Head"
    bpy.ops.object.shade_smooth()
    head.data.materials.append(mat)
    head.parent = root
    return root


def add_extruded_profile(
    name: str,
    pts_yz: list[tuple[float, float]],
    thickness_x: float,
    x_center: float,
    mat,
    bevel: float = 0.004,
    smooth_angles: bool = False,
    parent=None,
):
    """Extrudiert ein geschlossenes 2D-Schnittprofil (Y, Z) entlang X mit Fase."""
    curve_data = bpy.data.curves.new(name + "_Prof", type="CURVE")
    curve_data.dimensions = "2D"
    curve_data.fill_mode = "BOTH"
    curve_data.extrude = thickness_x * 0.5
    curve_data.bevel_depth = bevel
    curve_data.bevel_resolution = 2
    curve_data.resolution_u = 8

    spline = curve_data.splines.new("NURBS" if smooth_angles else "POLY")
    spline.points.add(len(pts_yz) - 1)
    for i, (y, z) in enumerate(pts_yz):
        spline.points[i].co = (y, z, 0.0, 1.0)
    spline.use_cyclic_u = True

    obj = bpy.data.objects.new(name, curve_data)
    obj.rotation_euler = (pi / 2.0, 0.0, pi / 2.0)
    obj.location = (x_center, 0.0, 0.0)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def sample_smooth_path(pts: list[tuple[float, float, float]], subdivisions: int = 10) -> list[tuple[float, float, float]]:
    """Erzeugt eine dichte Catmull-Rom-Punktfolge exakt durch alle Kontrollpunkte (0 mm Partikel-Abdrift)."""
    if len(pts) <= 2 or subdivisions <= 1:
        return [tuple(p) for p in pts]
    vecs = [Vector(p) for p in pts]
    padded = [vecs[0]] + vecs + [vecs[-1]]
    out: list[tuple[float, float, float]] = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for s in range(subdivisions):
            t = s / subdivisions
            t2, t3 = t * t, t * t * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((float(pos.x), float(pos.y), float(pos.z)))
    out.append((float(vecs[-1].x), float(vecs[-1].y), float(vecs[-1].z)))
    return out


def add_synced_tube(
    name: str,
    pts: list[tuple[float, float, float]],
    radius: float,
    mat,
    subdivisions: int = 10,
    parent=None,
):
    """Baut ein glattes Rohr und liefert `(obj, dense_pts)` zurück, sodass Partikel via `eval_curve(dense_pts, u)` exakt mittig laufen."""
    dense = sample_smooth_path(pts, subdivisions=subdivisions)
    curve_data = bpy.data.curves.new(name + "_Tube", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 4

    spline = curve_data.splines.new("POLY")
    spline.points.add(len(dense) - 1)
    for i, (x, y, z) in enumerate(dense):
        spline.points[i].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj, dense


def add_curve_tube(name: str, pts: list[tuple[float, float, float]], radius: float, mat, res: int = 12, parent=None):
    """Erstellt ein glatt gebogenes Kabel, Rohr oder Leithorn aus 3D-Punkten."""
    curve_data = bpy.data.curves.new(name + "_Tube", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = res
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 4

    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        spline.points[i].co = (x, y, z, 1.0)
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(pts))

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def add_helix_spring(name: str, p0, p1, coil_r: float, wire_r: float, turns: float, mat, parent=None):
    """Erstellt eine echte gewickelte 3D-Spiralfeder zwischen zwei Punkten."""
    curve_data = bpy.data.curves.new(name + "_Tube", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 4
    curve_data.bevel_depth = wire_r
    curve_data.bevel_resolution = 4

    steps = int(turns * 16)
    spline = curve_data.splines.new("NURBS")
    spline.points.add(steps)
    spline.use_endpoint_u = True
    spline.order_u = 4

    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    update_helix_spring(obj, p0, p1, coil_r, turns)
    return obj


def update_helix_spring(obj, p0, p1, coil_r: float, turns: float):
    """Staucht/dehnt eine 3D-Spiralfeder physikalisch ohne Draht-Verformung."""
    v0, v1 = Vector(p0), Vector(p1)
    axis = v1 - v0
    z_dir = axis.normalized()
    up = Vector((1, 0, 0)) if abs(z_dir.x) < 0.8 else Vector((0, 1, 0))
    x_dir = z_dir.cross(up).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    pts = obj.data.splines[0].points
    steps = len(pts) - 1
    for i in range(steps + 1):
        u = i / max(1, steps)
        ang = u * turns * 2.0 * pi
        pos = v0 + axis * u + x_dir * (coil_r * cos(ang)) + y_dir * (coil_r * sin(ang))
        pts[i].co = (pos.x, pos.y, pos.z, 1.0)


def eval_curve(pts: list[tuple[float, float, float]], u: float) -> tuple[Vector, Vector]:
    """Interpoliert Position und Tangente (u in 0..1) entlang einer 3D-Punktliste."""
    u = max(0.0, min(1.0, u))
    n = len(pts) - 1
    if n <= 0:
        return Vector(pts[0]), Vector((0, 0, 1))
    seg = min(n - 1, int(u * n))
    t = u * n - seg
    p_a, p_b = Vector(pts[seg]), Vector(pts[seg + 1])
    pos = p_a.lerp(p_b, t)
    tangent = (p_b - p_a).normalized() if (p_b - p_a).length > 1e-6 else Vector((0, 0, 1))
    return pos, tangent


def cam_impact(f: int, event_f: int, dur_f: int = 5, strength: float = 0.014) -> float:
    """Kurzer mechanischer Mikro-Impuls für Klicks oder Schaltvorgänge."""
    if f < event_f or f > event_f + dur_f:
        return 0.0
    t = (f - event_f) / max(1, dur_f)
    return strength * sin(pi * t) * (1.0 - t)


def add_text_label(name: str, text: str, loc, rot, size: float, mat, parent=None):
    """Plastische 3D-Gerätebeschriftung (z. B. B16, 230/400V~)."""
    bpy.ops.object.text_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = text
    obj.data.size = size
    obj.data.extrude = 0.0015
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Licht-Presets & Kamera-Choreografie
# ---------------------------------------------------------------------------

def add_light(name: str, kind: str, loc, energy: float, color=(1, 1, 1), size: float = 2.0, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.collection.objects.link(obj)
    return obj


def setup_lights(theme: str = "light"):
    """Studiolicht mit 7 wählbaren Moods."""
    if theme == "light" or theme == "daylight":
        add_light("Key", "AREA", (1.0, 2.2, 1.8), 220, (1.0, 0.97, 0.93), size=2.4, rot=(1.0, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.1, 1.8, 1.0), 130, (0.88, 0.94, 1.0), size=2.0, rot=(1.2, 0.0, -2.5))
        add_light("TopRim", "AREA", (0.1, 0.8, 2.2), 90, (1.0, 1.0, 1.0), size=1.8, rot=(0.4, 0, 3.14))
    elif theme == "clean_lab":
        add_light("Key", "AREA", (1.1, 2.0, 2.0), 240, (0.95, 0.98, 1.0), size=2.6, rot=(0.95, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.2, 1.7, 1.2), 140, (0.80, 0.92, 1.0), size=2.2, rot=(1.1, 0.0, -2.5))
        add_light("BackRim", "AREA", (0.0, -1.2, 1.8), 110, (0.75, 0.95, 1.0), size=2.0, rot=(-0.9, 0.0, 0.0))
    elif theme == "warm_workshop":
        add_light("Key", "AREA", (1.2, 2.1, 1.9), 200, (1.0, 0.84, 0.64), size=2.0, rot=(1.0, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.1, 1.7, 1.1), 85, (0.65, 0.82, 1.0), size=2.2, rot=(1.2, 0.0, -2.5))
        add_light("Rim", "AREA", (-0.5, -1.0, 1.6), 95, (1.0, 0.72, 0.42), size=1.5, rot=(-0.8, 0.0, -0.4))
    elif theme == "cyber_neon":
        add_light("Key", "AREA", (1.1, 2.0, 1.8), 150, (0.55, 0.92, 1.0), size=2.0, rot=(1.0, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.2, 1.6, 1.0), 95, (1.0, 0.35, 0.82), size=2.0, rot=(1.1, 0.0, -2.5))
        add_light("TopRim", "AREA", (0.0, -1.0, 2.0), 120, (0.30, 0.85, 1.0), size=1.6, rot=(-0.7, 0.0, 0.0))
    elif theme == "night_industry":
        add_light("Key", "AREA", (1.2, 2.2, 2.0), 160, (0.85, 0.92, 1.0), size=2.2, rot=(0.95, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.0, 1.8, 1.2), 75, (0.55, 0.72, 1.0), size=2.0, rot=(1.1, 0.0, -2.5))
        add_light("AccentRim", "AREA", (0.6, -1.1, 1.4), 90, (1.0, 0.65, 0.30), size=1.5, rot=(-0.8, 0.0, 0.5))
    else:
        add_light("Key", "AREA", (1.2, 2.2, 2.0), 140, (0.85, 0.92, 1.0), size=2.2, rot=(0.95, 0.1, 2.7))
        add_light("Fill", "AREA", (-1.0, 1.8, 1.2), 70, (0.65, 0.78, 1.0), size=2.0, rot=(1.1, 0.0, -2.5))


def setup_camera(scene, lens: float = 36.0, dof: bool = False, fstop: float = 2.8):
    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    if dof:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = target
        cam_data.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cns = cam.constraints.new("TRACK_TO")
    cns.target = target
    cns.track_axis = "TRACK_NEGATIVE_Z"
    cns.up_axis = "UP_Y"
    scene.camera = cam
    return cam, target


def enable_dof(cam, target, fstop: float = 2.8):
    """Aktiviert Schärfentiefe mit Fokus auf das Kamera-Ziel."""
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = fstop


def cam_shots(
    cam,
    target,
    f: int,
    shots: list[tuple[int, int, tuple, tuple]],
    drift: float = 0.015,
    shake: float = 0.0,
):
    """Interpoliert weich zwischen Kamerapositionen + optionalem Mikro-Shake."""
    pos = Vector(shots[0][2])
    tgt = Vector(shots[0][3])
    for start_f, dur_f, p, g in shots[1:]:
        t = ease_in_out_cubic(start_f, start_f + max(1, dur_f), f)
        pos = pos.lerp(Vector(p), t)
        tgt = tgt.lerp(Vector(g), t)
    pos.x += drift * sin(f * 0.02)
    if shake > 0.0:
        pos.x += shake * sin(f * 1.7)
        pos.z += shake * 0.7 * cos(f * 2.3)
    cam.location = pos
    target.location = tgt


# ---------------------------------------------------------------------------
# Animations-Welt, Partikel & Explosionsansicht
# ---------------------------------------------------------------------------

def add_black_stage(z_floor: float = -0.45, size: float = 16.0):
    """Schlichtes tiefschwarzes Studio mit mattem Boden – ohne Raster, Säulen oder Deko-Partikel."""
    stage = bpy.data.objects.new("BlackStage", None)
    bpy.context.collection.objects.link(stage)
    floor_mat = make_mat("BlackStageFloor", (0.004, 0.005, 0.008), metallic=0.0, roughness=0.92)
    add_box("Stage_Floor", (0, 0, z_floor - 0.04), (size, size, 0.08), floor_mat, parent=stage)
    return {"root": stage, "motes": []}


def add_studio_stage(theme: str = "black", z_floor: float = -0.65, size: float = 14.0, add_pillars: bool = False, add_grid: bool = False, add_motes: bool = False):
    """Ruhiger dunkler Studio-Boden (Standard ohne künstliche Gitter/Säulen; echte Umgebung oder reines Schwarz bevorzugen)."""
    stage = bpy.data.objects.new("StudioStage", None)
    bpy.context.collection.objects.link(stage)

    if theme in ("light", "clean_lab", "daylight"):
        floor_col = (0.78, 0.82, 0.86)
        grid_col = (0.25, 0.55, 0.85)
        pillar_col = (0.62, 0.66, 0.72)
        mote_col = (0.20, 0.65, 1.0)
        grid_emit = 0.8
    elif theme == "warm_workshop":
        floor_col = (0.14, 0.11, 0.08)
        grid_col = (1.0, 0.55, 0.15)
        pillar_col = (0.20, 0.16, 0.12)
        mote_col = (1.0, 0.65, 0.20)
        grid_emit = 1.4
    elif theme == "cyber_neon":
        floor_col = (0.03, 0.035, 0.07)
        grid_col = (0.05, 0.82, 1.0)
        pillar_col = (0.06, 0.06, 0.12)
        mote_col = (1.0, 0.25, 0.78)
        grid_emit = 2.2
    else:
        floor_col = (0.015, 0.018, 0.025)
        grid_col = (0.10, 0.55, 0.95)
        pillar_col = (0.08, 0.10, 0.15)
        mote_col = (0.25, 0.75, 1.0)
        grid_emit = 1.2

    floor_mat = make_mat("StageFloor", floor_col, metallic=0.22, roughness=0.38, bump_scale=25.0, bump_strength=0.015)
    grid_mat = make_mat("StageGrid", grid_col, emission=grid_emit, alpha=0.55)
    pillar_mat = make_mat("StagePillar", pillar_col, metallic=0.65, roughness=0.38)
    mote_mat = make_mat("StageMote", mote_col, emission=2.4)

    add_box("Stage_Floor", (0, 0, z_floor - 0.04), (size, size, 0.08), floor_mat, parent=stage)

    if add_grid:
        step = 0.8
        half = int(size / 2 / step)
        for i in range(-half, half + 1):
            pos = i * step
            add_box(f"GridX_{i}", (0, pos, z_floor + 0.002), (size, 0.008, 0.002), grid_mat, parent=stage)
            add_box(f"GridY_{i}", (pos, 0, z_floor + 0.002), (0.008, size, 0.002), grid_mat, parent=stage)

    if add_pillars:
        for idx, x_p in enumerate((-2.4, -0.9, 0.9, 2.4)):
            add_box(f"Stage_Pillar_{idx}", (x_p, -2.6, z_floor + 2.2), (0.14, 0.14, 4.4), pillar_mat, bevel=0.015, parent=stage)
        add_box("Stage_RearBeam", (0, -2.55, z_floor + 3.1), (5.4, 0.16, 0.16), pillar_mat, bevel=0.015, parent=stage)
        add_box("Stage_RearStrip", (0, -2.46, z_floor + 3.1), (4.6, 0.02, 0.03), grid_mat, parent=stage)

    motes = []
    if add_motes:
        for i in range(18):
            mx = sin(i * 1.9) * 2.2
            my = -0.8 - (i % 5) * 0.42
            mz = z_floor + 0.4 + (i % 6) * 0.45
            m = add_sphere(f"Stage_Mote_{i}", (mx, my, mz), 0.014 + (i % 3) * 0.006, mote_mat, segs=10, rings=6, parent=stage)
            motes.append((m, (mx, my, mz), i))

    return {"root": stage, "motes": motes}


def animate_stage(stage_data: dict, f: int):
    """Lässt die Hintergrund-Partikel der StudioStage sanft schweben."""
    for m, (mx, my, mz), i in stage_data.get("motes", []):
        m.location = (
            mx + 0.06 * sin(f * 0.025 + i),
            my,
            mz + 0.08 * cos(f * 0.02 + i * 1.3),
        )


def add_spark_burst(name: str, origin, mat, count: int = 14, radius: float = 0.014, parent=None):
    """Erstellt einen Satz 3D-Funken/Partikel für animierte Impulse."""
    sparks = []
    for i in range(count):
        ang = (2.0 * pi * i) / max(1, count)
        elev = 0.25 + 0.65 * ((i * 7) % 11) / 10.0
        dir_v = Vector((cos(ang), sin(ang) * 0.6, elev)).normalized()
        obj = add_sphere(f"{name}_{i}", origin, radius, mat, segs=8, rings=6, parent=parent)
        obj.scale = (0.0, 0.0, 0.0)
        sparks.append((obj, Vector(origin), dir_v, 0.6 + 0.6 * ((i * 3) % 5) / 4.0))
    return sparks


def animate_sparks(sparks: list, f: int, start_f: int, dur_f: int, spread: float = 0.75, gravity: float = 0.45):
    """Animiert einen Funken-/Partikel-Ausbruch mit Gravitation und Ausblenden."""
    t = _norm(start_f, start_f + max(1, dur_f), f)
    if t <= 0.0 or t >= 1.0:
        for obj, origin, _, _ in sparks:
            obj.location = origin
            obj.scale = (0.0, 0.0, 0.0)
        return
    fade = sin(pi * t)
    for obj, origin, dir_v, spd in sparks:
        dist = spread * spd * ease_out_cubic(0.0, 1.0, t)
        pos = origin + dir_v * dist
        pos.z -= gravity * (t * t)
        obj.location = pos
        s = max(0.001, fade)
        obj.scale = (s, s, s)


def animate_explode(parts: list, f: int, start_f: int, dur_f: int, use_back: bool = True):
    """Fährt Bauteile sanft auseinander (Explosions-/Schnittansicht): [(obj, base_loc, offset), ...]."""
    t = ease_out_back(start_f, start_f + dur_f, f) if use_back else ease_in_out_cubic(start_f, start_f + dur_f, f)
    for obj, base_loc, offset in parts:
        obj.location = Vector(base_loc) + Vector(offset) * t


def add_kitchen_stage(
    z_counter: float = 0.0,
    cut_front: bool = False,
    tile_color=(0.15, 0.17, 0.20),
    grout_color=(0.06, 0.07, 0.08),
    add_props: bool = True,
    add_lights: bool = True,
) -> dict:
    """Erstellt eine echte Küchen-Bühne mit prozeduralem Fliesen-Shader (1 Mesh statt ~100 Einzel-Objekte)."""
    root = bpy.data.objects.new("KitchenStage", None)
    bpy.context.collection.objects.link(root)

    walnut = make_mat("KitchenWalnut", (0.18, 0.10, 0.05), 0.0, 0.38, bump_scale=22.0, bump_strength=0.04)

    # Prozedurales Fliesen-Material (Brick Texture + Bump)
    tile_mat = bpy.data.materials.new("KitchenTilesProc")
    tile_mat.use_nodes = True
    nt = tile_mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.26
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (pi / 2.0, 0.0, 0.0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Color1"].default_value = (*tile_color, 1.0)
    brick.inputs["Color2"].default_value = (tile_color[0] * 0.94, tile_color[1] * 0.94, tile_color[2] * 0.96, 1.0)
    brick.inputs["Mortar"].default_value = (*grout_color, 1.0)
    brick.inputs["Scale"].default_value = 3.2
    brick.inputs["Mortar Size"].default_value = 0.025
    brick.inputs["Brick Width"].default_value = 0.65
    brick.inputs["Row Height"].default_value = 0.30
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    out = {"root": root, "walnut": walnut, "counter_front": None}

    if cut_front:
        walnut_cut = make_mat("KitchenWalnutCut", (0.18, 0.10, 0.05), 0.0, 0.38, alpha=1.0)
        add_box("Kitchen_CounterBack", (0.0, -0.80, z_counter - 0.22), (8.0, 1.60, 0.44), walnut, bevel=0.02, parent=root)
        add_box("Kitchen_CounterL", (-2.75, 0.45, z_counter - 0.22), (2.50, 1.50, 0.44), walnut, bevel=0.02, parent=root)
        add_box("Kitchen_CounterR", (2.75, 0.45, z_counter - 0.22), (2.50, 1.50, 0.44), walnut, bevel=0.02, parent=root)
        out["counter_front"] = add_box("Kitchen_CounterFront", (0.0, 0.88, z_counter - 0.22), (3.00, 0.72, 0.44), walnut_cut, bevel=0.02, parent=root)
        out["walnut_cut"] = walnut_cut
    else:
        add_box("Kitchen_Counter", (0.0, 0.0, z_counter - 0.14), (9.0, 4.4, 0.28), walnut, bevel=0.02, parent=root)

    add_box("Kitchen_Backsplash", (0.0, -1.62, z_counter + 2.0), (9.0, 0.08, 4.4), tile_mat, parent=root)

    if add_props:
        sage = make_mat("KitchenSage", (0.18, 0.36, 0.32), 0.04, 0.20)
        cream = make_mat("KitchenCream", (0.86, 0.82, 0.74), 0.02, 0.24)
        add_cyl("Kitchen_Jar", (-1.55, -0.85, z_counter + 0.22), 0.16, 0.44, sage, segs=24, parent=root)
        add_cyl("Kitchen_JarLid", (-1.55, -0.85, z_counter + 0.46), 0.17, 0.05, walnut, segs=24, parent=root)
        add_cyl("Kitchen_Mug", (1.48, -0.55, z_counter + 0.20), 0.18, 0.40, cream, segs=24, parent=root)

    if add_lights:
        add_light("KitchenKey", "AREA", (1.8, 2.8, 3.0), 230, (1.0, 0.90, 0.76), size=2.4, rot=(0.95, 0.15, 2.55))
        add_light("WindowFill", "AREA", (-2.4, 2.0, 2.0), 125, (0.72, 0.86, 1.0), size=2.6, rot=(1.05, 0.0, -2.3))

    return out


# ---------------------------------------------------------------------------
# Caption-Sync & Render-Runner
# ---------------------------------------------------------------------------

def load_cues(captions_path: str, keywords: dict[str, str], fps: int = 30) -> dict[str, dict]:
    """Liest aus Whisper captions.json exakte Sekunden- und Frame-Werte für Schlüsselwörter."""
    with open(captions_path, "r", encoding="utf-8") as fh:
        words = json.load(fh)

    cues: dict[str, dict] = {}
    for cue_id, kw in keywords.items():
        kw_low = kw.lower()
        for w in words:
            txt = w.get("text", "").strip().lower()
            if kw_low in txt:
                start_s = w["startMs"] / 1000.0
                cues[cue_id] = {
                    "word": w.get("text", "").strip(),
                    "sec": round(start_s, 3),
                    "frame": int(round(start_s * fps)),
                }
                break
    return cues


def render_frames(scene, out_dir: str, apply_fn, test_frames=(60, 180, 320)):
    """Unterstützt --test (nur Prüfbilder) und --range A:B (einzelne Szenen-Clips) + Auto-Resume."""
    os.makedirs(out_dir, exist_ok=True)
    argv = sys.argv
    if "--test" in argv:
        for f in test_frames:
            scene.frame_set(f)
            apply_fn(f)
            scene.render.filepath = os.path.join(out_dir, f"test_{f:04d}.jpg")
            bpy.ops.render.render(write_still=True)
        print("BLENDER_TEST_DONE")
        return

    f_start, f_end = scene.frame_start, scene.frame_end
    if "--range" in argv:
        idx = argv.index("--range")
        if idx + 1 < len(argv) and ":" in argv[idx + 1]:
            a, b = argv[idx + 1].split(":", 1)
            f_start, f_end = int(a), int(b)

    for f in range(f_start, f_end + 1):
        out_path = os.path.join(out_dir, f"frame_{f:04d}.jpg")
        if os.path.exists(out_path):
            continue
        scene.frame_set(f)
        apply_fn(f)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
    print("BLENDER_RENDER_DONE")


# ---------------------------------------------------------------------------
# 3D -> 2D Callout-Tracking für punktgenaue Beschriftungen
# ---------------------------------------------------------------------------

def project_point(scene, cam, target_obj, local_offset=(0.0, 0.0, 0.0)) -> tuple[float, float]:
    """Projiziert ein 3D-Bauteil (plus optionalem Lokal-Offset) in normalisierte 2D-Bildkoordinaten (0..1)."""
    from bpy_extras.object_utils import world_to_camera_view
    world_pos = target_obj.matrix_world @ Vector(local_offset)
    co = world_to_camera_view(scene, cam, world_pos)
    dx = max(0.02, min(0.98, float(co.x)))
    dy = max(0.02, min(0.98, 1.0 - float(co.y)))
    return round(dx, 4), round(dy, 4)


class TrackRecorder:
    """Zeichnet 2D-Bildkoordinaten bewegter Bauteile pro Frame auf und speichert sie als JSON."""

    def __init__(self, scene, cam):
        self.scene = scene
        self.cam = cam
        self.targets: list[tuple[str, object, tuple[float, float, float]]] = []
        self.data: dict[str, dict[str, list[float]]] = {}

    def add(self, track_id: str, obj, offset=(0.0, 0.0, 0.0)):
        self.targets.append((track_id, obj, offset))
        self.data[track_id] = {}

    def record(self, frame: int):
        bpy.context.view_layer.update()
        key = str(frame)
        for track_id, obj, offset in self.targets:
            dx, dy = project_point(self.scene, self.cam, obj, offset)
            self.data[track_id][key] = [dx, dy]

    def save(self, path: str):
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh)


# ---------------------------------------------------------------------------
# Animierter Live-Cutaway (Boolean-Schnittebene) & Cycles-Cover-Helfer
# ---------------------------------------------------------------------------

def add_live_cutaway(targets, name: str = "LiveCutaway", size=(2.0, 2.0, 2.0), loc=(0.0, 1.5, 0.0), cut_mat=None):
    """Erstellt einen unsichtbaren Boolean-Schnittkörper mit optionaler farbiger Schnittfläche.

    Durch Verschieben von `cutter.location` im Animations-Loop werden Gehäuse live aufgeschnitten
    und die freigelegte Schnittfläche automatisch mit `cut_mat` eingefärbt.
    """
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    cutter = bpy.context.active_object
    cutter.name = name
    cutter.scale = size
    bpy.ops.object.transform_apply(scale=True)
    cutter.hide_render = True
    cutter.display_type = "WIRE"

    if cut_mat is not None:
        cutter.data.materials.append(cut_mat)

    obj_list = targets if isinstance(targets, (list, tuple)) else [targets]
    for obj in obj_list:
        if obj is None or obj.type != "MESH":
            continue
        if cut_mat is not None and cut_mat.name not in [ms.name for ms in obj.data.materials if ms]:
            obj.data.materials.append(cut_mat)
        mod = obj.modifiers.new(name=f"Cut_{name}", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        if hasattr(mod, "solver"):
            avail = [i.identifier for i in mod.bl_rna.properties["solver"].enum_items]
            mod.solver = "EXACT" if (cut_mat is not None and "EXACT" in avail) else ("FLOAT" if "FLOAT" in avail else "EXACT")
        if hasattr(mod, "material_mode"):
            mod.material_mode = "TRANSFER"
    return cutter


def render_cycles_cover(scene, out_jpg: str, samples: int = 28):
    """Rendert den aktuellen Frame einmalig als Fotostudio-Cover in Cycles Metal GPU (~4 s auf M4)."""
    prev_engine = scene.render.engine
    prev_path = scene.render.filepath
    enable_cycles_metal(scene, samples=samples, adaptive_threshold=0.02)
    scene.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)
    scene.render.engine = prev_engine
    scene.render.filepath = prev_path


# ---------------------------------------------------------------------------
# Dark-Pro Engineering Studio & Multi-Part CAD Helfer (Wisonaut 16:9 Standard)
# ---------------------------------------------------------------------------

def make_soft_glass_mat(name: str, color, roughness: float = 0.06, alpha: float = 0.20, emission: float = 0.05):
    """Seidenweiches Glas-/Wasser-Material ohne körniges Hash-Rauschen (EEVEE BLENDED, backface-culled)."""
    mat = make_mat(name, color, metallic=0.0, roughness=roughness, emission=emission, alpha=alpha)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = True
    return mat


def make_soft_steam_mat(name: str, color=(0.86, 0.94, 1.0), peak_alpha: float = 0.26, emission: float = 0.55):
    """Volumetrisch weiches Dampf-/Nebel-Material mit Fresnel-Kanten-Fade (keine harten Kugelkanten!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = emission

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.4
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = peak_alpha

    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_dark_pro_studio(scene, floor_z: float = 0.0, scale: float = 1.0, with_grid: bool = True):
    """Tiefes Apple-/Animagraffs-Dark-Engineering-Studio mit fokussierten Softboxen (null Neon-Matsch)."""
    import math as _m
    if scene.world and scene.world.use_nodes:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Strength"].default_value = 0.12

    floor_mat = make_mat("ProStudio_Floor", (0.015, 0.020, 0.030), metallic=0.22, roughness=0.22)
    wall_mat = make_mat("ProStudio_Wall", (0.009, 0.013, 0.021), metallic=0.04, roughness=0.88)
    grid_mat = make_mat("ProStudio_Grid", (0.045, 0.072, 0.110), metallic=0.20, roughness=0.40)

    add_box("ProStudio_Floor", (0.0, 0.3 * scale, floor_z - 0.02 * scale), (8.0 * scale, 6.5 * scale, 0.04 * scale), floor_mat)
    add_box("ProStudio_Backdrop", (0.0, 2.8 * scale, floor_z + 1.2 * scale), (9.5 * scale, 0.06 * scale, 4.5 * scale), wall_mat)

    if with_grid:
        for i in (-3, -1, 1, 3):
            add_box(f"ProGridX_{i}", (i * 0.18 * scale, 0.15 * scale, floor_z + 0.0006 * scale), (0.0014 * scale, 1.8 * scale, 0.0008 * scale), grid_mat)
        for j in (-1, 0, 1, 2):
            add_box(f"ProGridY_{j}", (0.0, j * 0.28 * scale, floor_z + 0.0006 * scale), (2.2 * scale, 0.0014 * scale, 0.0008 * scale), grid_mat)

    s2 = scale * scale
    lights = [
        add_light("ProStudio_Top", "AREA", (0.0, -0.10 * scale, floor_z + 1.35 * scale), 54.0 * s2, (0.94, 0.97, 1.0), size=1.20 * scale, rot=(0.06, 0.0, 0.0)),
        add_light("ProStudio_Key", "AREA", (-0.85 * scale, -0.92 * scale, floor_z + 0.66 * scale), 50.0 * s2, (1.0, 0.96, 0.90), size=0.76 * scale, rot=(1.02, 0.0, -0.68)),
        add_light("ProStudio_RimR", "AREA", (0.90 * scale, 0.62 * scale, floor_z + 0.60 * scale), 88.0 * s2, (0.58, 0.86, 1.0), size=0.58 * scale, rot=(-1.08, 0.0, 0.72)),
        add_light("ProStudio_RimL", "AREA", (-0.88 * scale, 0.66 * scale, floor_z + 0.54 * scale), 52.0 * s2, (0.54, 0.82, 1.0), size=0.54 * scale, rot=(-1.06, 0.0, -0.76)),
        add_light("ProStudio_Fill", "AREA", (0.14 * scale, -1.10 * scale, floor_z + 0.24 * scale), 12.0 * s2, (0.86, 0.92, 1.0), size=0.80 * scale, rot=(1.42, 0.0, 0.10)),
    ]
    for lobj in lights:
        if hasattr(lobj.data, "spread"):
            lobj.data.spread = _m.radians(72.0)
    return lights


def add_thick_revolve(name: str, profile_outer: list, wall_t: float, ang_start_deg: float, ang_end_deg: float, segs: int, mat, parent=None):
    """Präzise dickwandige Rotations-Schale via bmesh (saubere Cutaway-Stirnflächen ohne Boolean-Fehler)."""
    import bmesh
    import math as _m
    bm = bmesh.new()
    full_circle = abs((ang_end_deg - ang_start_deg) - 360.0) < 0.01
    prof = list(profile_outer)
    for r, z in reversed(profile_outer):
        prof.append((max(0.002, r - wall_t), z))
    n_p = len(prof)
    a0, a1 = _m.radians(ang_start_deg), _m.radians(ang_end_deg)
    rings = []
    n_steps = segs if full_circle else segs + 1
    for i in range(n_steps):
        ang = a0 + (a1 - a0) * (i / segs)
        ca, sa = _m.cos(ang), _m.sin(ang)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in prof])
    n_rings = len(rings)
    for i in range(n_rings if full_circle else n_rings - 1):
        r0, r1 = rings[i], rings[(i + 1) % n_rings]
        for j in range(n_p):
            jn = (j + 1) % n_p
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    if not full_circle:
        half = len(profile_outer)
        for end_ring, flip in ((rings[0], True), (rings[-1], False)):
            for j in range(half - 1):
                v0, v1 = end_ring[j], end_ring[j + 1]
                v2, v3 = end_ring[n_p - 2 - j], end_ring[n_p - 1 - j]
                bm.faces.new((v0, v3, v2, v1) if flip else (v0, v1, v2, v3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj
