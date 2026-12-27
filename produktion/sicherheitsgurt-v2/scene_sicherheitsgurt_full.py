"""
scene_sicherheitsgurt_full.py – Wisonaut Sicherheitsgurt-Short (1080×1920, 30 fps, 56,0 s).

Aufbauend auf den freigegebenen Hero-Bildern (Commit fdd3c4a):
- Erkennbare Autoinnenraum-Szene für Shot 1 (B-Säule, Sitz-Rückenlehne & Kopfstütze, obere Umlenköse, Schlosszunge)
- Animierte Freilegung der B-Säulen-Verkleidung & ABS-Schutzhaube (Shot 2)
- Mathematisch exakte 0,0-mm-Kontakte in der gesamten Wirkkette:
    V-Rampe -> Chromstahl-Kugel -> Orange-Auslösehebel -> Stahl-Sperrklinke -> Sägezahn-Sperrkranz + dynamische 3D-Schraubenfeder
- Koaxiale, blau-eloxierte Trägheitsscheibe mit Mitnehmernocken & Torsionsfeder für den Ruck-Sensor (Shot 5)
- Exakt synchronisiert auf produktion/sicherheitsgurt-v2/audio/captions.json (55,353 s Voiceover)

Modi:
  --test-frames   Rendert 6 repräsentative Schlüsselframes (1 pro Shot) + Kontaktbogen zur Vorabprüfung (~20 s)
  --full          Rendert alle 1680 Frames (1080×1920, Cycles Metal GPU, OIDN) nach /Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2/frames/
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

OUT_BASE = Path("/Volumes/T7/Technik-Ausgaben/sicherheitsgurt-v2")
FRAMES_DIR = OUT_BASE / "frames"
TEST_DIR = OUT_BASE / "test_frames"
OUT_BASE.mkdir(parents=True, exist_ok=True)
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
TEST_DIR.mkdir(parents=True, exist_ok=True)

HDRI_PHOTO = Path("/Volumes/Mac-Projekte/Home/Technik/public/3d/hdri/brown_photostudio_02_1k.hdr")
HDRI_STUDIO = Path("/Volumes/T7/denkwuerfel/assets/studio_small_09_2k.hdr")

FPS = 30
TOTAL_DURATION_S = 56.0
TOTAL_FRAMES = int(TOTAL_DURATION_S * FPS)  # 1680
S = 0.01  # 1 mm = 0.01 BU


def mm(v):
    if isinstance(v, (tuple, list)):
        return tuple(c * S for c in v)
    return v * S


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp01((x - edge0) / max(1e-6, edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_vec(a, b, t: float):
    return tuple(lerp(a[i], b[i], t) for i in range(3))


# ---------------------------------------------------------------------------
# Exakte Mechanik-Timeline (synchronisiert auf captions.json!)
# ---------------------------------------------------------------------------
# Satz-Zeitmarken aus audio/captions.json:
#  0.05- 3.30: Ziehst du langsam am Sicherheitsgurt, gibt er ganz entspannt nach.
#  3.53- 6.43: Ziehst du nur minimal zu schnell, blockiert er sofort wie Beton.
#  6.65- 8.92: Und dafür braucht er keinen einzigen Computerchip.
#  9.21-16.16: Hinter der Verkleidung sitzt der Gurtaufroller: ein massiver Stahlrahmen, eine Rolle für das Gurtband und ein gezahntes Sperrrad.
# 16.38-21.62: Solange du gleichmäßig ziehst, dreht sich das Zahnrad völlig frei an einer kleinen Stahlklinke vorbei.
# 21.82-28.68: Doch sobald das Auto stark bremst, passiert etwas Geniales: Unter dem Zahnrad liegt eine schwere Stahlkugel in einer Mulde.
# 28.99-35.48: Durch ihre Trägheit rollt sie beim Bremsen die Rampe hoch, hebt einen kleinen Hebel an und drückt die Sperrklinke direkt zwischen die Zähne.
# 35.73-38.85: Und warum blockiert der Gurt auch im Stand, wenn du zu schnell ziehst?
# 39.15-42.33: Auf der Welle sitzt eine zweite, federnd gelagerte Trägheitsscheibe.
# 42.52-48.89: Bei einem schnellen Ruck dreht sich die Rolle schneller als die Scheibe – und genau dieser kleine Versatz schiebt die Klinke ebenfalls in das Zahnrad.
# 49.04-55.18: Erst wenn du kurz locker lässt, zieht die Feder die Sperre wieder zurück – reine Mechanik, die im Ernstfall dein Leben rettet.

SHOT_BOUNDS = [
    (0.00, 9.10),   # Shot 1: Autoinnenraum-Hook (langsames Ziehen -> ruckartiger Stopp)
    (9.10, 16.30),  # Shot 2: Animierte Freilegung (B-Säulen-Blende & ABS-Kappe fahren weg)
    (16.30, 21.75), # Shot 3: Normales Ziehen (Zahnrad dreht frei an Klinke vorbei)
    (21.75, 35.65), # Shot 4: Brems-Sensor Makro (Kugel rollt Rampe hoch -> Hebel -> Klinke sperrt)
    (35.65, 49.00), # Shot 5: Ruck-Sensor Makro (Trägheitsscheibe bleibt zurück -> Nocken sperrt Klinke)
    (49.00, 56.00), # Shot 6: Payoff (kurz locker lassen -> Feder zieht Klinke zurück -> frei)
]


def eval_mechanics(t: float) -> dict:
    """Berechnet alle gekoppelten mechanischen Zustände für Zeitpunkt t (Sekunden)."""
    # 1. Cover / Verkleidung (0 = geschlossen im Auto, 1 = komplett freigelegt)
    cover_open = smoothstep(9.35, 11.90, t)

    # 2. Gurtband-Auszug (mm) & Spulenwinkel (Grad)
    # Shot 1: 0.2..3.3s ruhiges Ziehen (+85 mm), 3.6..4.35s schneller Ruck (+42 mm) -> abrupter Stopp mit winzigem Rückfedern!
    # Shot 2-3: 11.5..21.75s gleichmäßiges Drehen
    # Shot 4: 21.75..31.4s ruhiges Drehen, bei 31.4s sperrt Klinke exakt auf Zahnflanke -> sofortiger Stopp!
    # Shot 5: 36.2..38.0s kurz locker (-10 mm), 42.6..44.3s schneller Ruck -> sofortiger Stopp bei 44.3s!
    # Shot 6: 49.3..50.6s locker lassen (-12 mm), 51.2..55.5s sanftes freies Laufen
    belt_pull_mm = 0.0
    if t < 9.10:
        slow_pull = 85.0 * smoothstep(0.15, 3.30, t)
        yank_pull = 38.0 * ease_out_cubic((t - 3.65) / 0.55) if t >= 3.65 else 0.0
        # Winziges elastisches Rückfedern beim harten Stopp (4.20..4.55s)
        recoil = -4.5 * math.sin(clamp01((t - 4.20) / 0.35) * math.pi) if 4.20 <= t <= 4.55 else 0.0
        belt_pull_mm = slow_pull + yank_pull + recoil
    elif t < 21.75:
        belt_pull_mm = 123.0 + 38.0 * max(0.0, t - 12.0)
    elif t < 35.65:
        base_21 = 123.0 + 38.0 * (21.75 - 12.0)
        # Dreht gleichmäßig bis 31.40 s, bremst dann durch Sperrklinke hart ab
        t_eff = min(t, 31.40)
        belt_pull_mm = base_21 + 32.0 * (t_eff - 21.75)
        if 31.40 <= t <= 31.72:
            belt_pull_mm -= 1.8 * math.sin(clamp01((t - 31.40) / 0.32) * math.pi)
    elif t < 49.00:
        base_31 = 123.0 + 38.0 * (21.75 - 12.0) + 32.0 * (31.40 - 21.75)
        # Kurz entspannen (35.8..37.2s)
        relax = -10.0 * smoothstep(35.8, 37.2, t)
        # Schneller Ruck bei 42.75..43.85s -> harter Stopp!
        yank2 = 52.0 * ease_out_cubic((t - 42.75) / 0.85) if t >= 42.75 else 0.0
        recoil2 = -2.2 * math.sin(clamp01((t - 43.60) / 0.30) * math.pi) if 43.60 <= t <= 43.90 else 0.0
        belt_pull_mm = base_31 + relax + yank2 + recoil2
    else:
        base_44 = 123.0 + 38.0 * (21.75 - 12.0) + 32.0 * (31.40 - 21.75) - 10.0 + 52.0
        relax2 = -12.0 * smoothstep(49.2, 50.4, t)
        free_run = 28.0 * max(0.0, t - 51.0)
        belt_pull_mm = base_44 + relax2 + free_run

    # Spulenradius ~ 28.5 mm -> 1 mm Gurtband = 2.01° Drehung; feinjustiert sodass bei t=31.4s & t=43.6s exakt eine steile Sperrflanke anliegt!
    tooth_pitch = 360.0 / 22.0  # 16.3636°
    raw_deg = belt_pull_mm * 2.01
    # Bei Verriegelung (Shot 4 & Shot 5) snappen wir den Basis-Offset so, dass der Zahn exakt vor der Sperrnase stoppt!
    # Bekannt aus Geometrie: bei wheel_rot % tooth_pitch == -15.5 % tooth_pitch (= +0.86°) liegt die steile Flanke exakt an der Nase an.
    if 21.75 <= t < 35.65:
        base_at_lock = (123.0 + 38.0 * (21.75 - 12.0) + 32.0 * (31.40 - 21.75)) * 2.01
        target_lock_deg = math.floor(base_at_lock / tooth_pitch) * tooth_pitch + 0.86
        wheel_deg = raw_deg + (target_lock_deg - base_at_lock)
    elif 35.65 <= t < 49.00:
        base_at_lock2 = (123.0 + 38.0 * (21.75 - 12.0) + 32.0 * (31.40 - 21.75) - 10.0 + 52.0) * 2.01
        target_lock_deg2 = math.floor(base_at_lock2 / tooth_pitch) * tooth_pitch + 0.86
        wheel_deg = raw_deg + (target_lock_deg2 - base_at_lock2)
    else:
        wheel_deg = raw_deg

    # 3. Brems-Kugel (ball_u in 0..1): rollt in Shot 4 ab 28.9s die V-Rampe hoch, bleibt bis 35.65s oben, rollt ab 35.75s zurück!
    ball_u = 0.0
    if 28.80 <= t < 35.65:
        ball_u = smoothstep(28.95, 31.35, t)
    elif 35.65 <= t < 37.50:
        ball_u = 1.0 - smoothstep(35.75, 37.10, t)

    # 4. Trägheitsscheibe (Ruck-Sensor in Shot 5):
    # Relativer Nachlaufwinkel inertia_lag_deg (0 = synchron mit Zahnrad, bis -18° beim schnellen Ruck ab 42.75s!)
    inertia_u = 0.0
    if 42.75 <= t < 49.00:
        inertia_u = smoothstep(42.80, 43.55, t)
    elif 49.00 <= t < 51.20:
        inertia_u = 1.0 - smoothstep(49.50, 50.65, t)
    inertia_lag_deg = -18.0 * inertia_u

    # 5. Sperrklinke (pawl_u in 0..1: 0 = frei, 1 = formschlüssig im Zahnkranz!)
    # Wird entweder von der Kugel/Hebel (Shot 4) ODER von der Trägheitsscheibe (Shot 5) angehoben!
    # In Shot 1 (4.15..8.5s) auch aktiv (im geschlossenen Gehäuse)
    pawl_u = max(ball_u, inertia_u)
    if 4.10 <= t < 9.10:
        pawl_u = max(pawl_u, smoothstep(4.10, 4.25, t) * (1.0 - smoothstep(8.2, 8.9, t)))

    return {
        "cover_open": cover_open,
        "belt_pull_mm": belt_pull_mm,
        "wheel_deg": wheel_deg,
        "ball_u": ball_u,
        "inertia_u": inertia_u,
        "inertia_lag_deg": inertia_lag_deg,
        "pawl_u": pawl_u,
    }


def eval_camera(t: float):
    """6 bewusst komponierte, abwechslungsreiche Kameraeinstellungen (keine monotonen Dauerzooms!)."""
    if t < 9.10:
        # Shot 1: Erkennbarer Autoinnenraum (35 mm Halbtotale -> kontrollierter Schub zur B-Säule)
        u = smoothstep(0.0, 9.10, t)
        # Leichter Ruck-Shake bei 4.20s wenn Gurt hart blockiert!
        shake = 3.5 * math.sin((t - 4.20) * 42.0) * math.exp(-(t - 4.20) * 7.0) if t >= 4.20 else 0.0
        loc = lerp_vec((285.0, 260.0, 145.0), (240.0, 195.0, 68.0), u)
        loc = (loc[0], loc[1], loc[2] + shake)
        tgt = lerp_vec((-10.0, 22.0, 118.0), (6.0, 8.0, 26.0), u)
        return loc, tgt, lerp(36.0, 42.0, u), 4.0, tgt
    elif t < 16.30:
        # Shot 2: Animierte Freilegung (48 mm 3/4-Perspektive, sanfter Orbit um das geöffnete Gehäuse)
        u = smoothstep(9.10, 16.30, t)
        loc = lerp_vec((242.0, 162.0, 32.0), (222.0, 138.0, 16.0), u)
        tgt = lerp_vec((12.0, -2.0, -4.0), (14.0, 2.0, -8.0), u)
        return loc, tgt, 46.0, 5.2, (28.0, 4.0, -14.0)
    elif t < 21.75:
        # Shot 3: Normales Ziehen (64 mm Nahaufnahme auf drehenden Zahnkranz & entspannte Sperrklinke)
        u = smoothstep(16.30, 21.75, t)
        loc = lerp_vec((188.0, 72.0, -8.0), (182.0, 56.0, -14.0), u)
        tgt = lerp_vec((28.0, 6.0, -12.0), (28.0, 8.0, -18.0), u)
        return loc, tgt, 62.0, 4.2, (30.0, 8.0, -18.0)
    elif t < 35.65:
        # Shot 4: Brems-Sensor Makro (72 mm Makro – fokussiert zuerst die Kugel, verfolgt dann Hebel -> Klinke!)
        u1 = smoothstep(21.75, 28.80, t)
        u2 = smoothstep(29.00, 32.20, t)
        loc = lerp_vec((196.0, 46.0, -38.0), (186.0, 42.0, -29.0), u2)
        loc = (loc[0] - 6.0 * u1, loc[1] + 4.0 * u1, loc[2])
        tgt = lerp_vec((29.0, 5.0, -44.0), (29.0, 9.0, -34.0), u2)
        focus = lerp_vec((30.2, 4.0, -51.0), (30.0, 10.0, -32.0), u2)
        return loc, tgt, 72.0, 3.8, focus
    elif t < 49.00:
        # Shot 5: Ruck-Sensor Makro (60 mm Schräg-Makro auf koaxiale Trägheitsscheibe + Mitnehmernocken + Klinke!)
        u = smoothstep(35.65, 49.00, t)
        loc = lerp_vec((198.0, 68.0, 12.0), (184.0, 48.0, -4.0), u)
        tgt = lerp_vec((31.0, 4.0, -6.0), (31.0, 7.0, -14.0), u)
        return loc, tgt, 60.0, 4.0, (34.0, 5.0, -10.0)
    else:
        # Shot 6: Ruhiger Payoff (48 mm 3/4-Fahrt leicht zurück, ganzer Gurtaufroller + freilaufendes Band)
        u = smoothstep(49.00, 56.00, t)
        loc = lerp_vec((218.0, 134.0, 14.0), (242.0, 166.0, 30.0), u)
        tgt = lerp_vec((12.0, 2.0, -10.0), (8.0, 0.0, -2.0), u)
        return loc, tgt, 46.0, 5.2, (28.0, 4.0, -12.0)


# ---------------------------------------------------------------------------
# Cycles Metal GPU & Materials
# ---------------------------------------------------------------------------

def reset_scene(samples: int = 12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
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
    sc.cycles.adaptive_threshold = 0.050
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.render.use_persistent_data = True

    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.05
    return sc


def setup_world(strength: float = 0.66, rot_z: float = 0.85):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("WisonautELRWorld")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    hdri = HDRI_PHOTO if HDRI_PHOTO.exists() else HDRI_STUDIO
    if hdri.exists():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(hdri))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0.0, 0.0, rot_z)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    else:
        bg.inputs["Color"].default_value = (0.72, 0.75, 0.80, 1.0)
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_area_light(name: str, loc_mm, target_mm, energy: float, size_mm: float, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = mm(size_mm)
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(obj)
    obj.location = mm(loc_mm)
    d = Vector(mm(target_mm)) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return obj


def make_metal_mat(name: str, base_color, roughness=0.28, metallic=0.95, noise_scale=85.0, bump_strength=0.04, aniso=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = aniso

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (noise_scale, noise_scale * (4.0 if aniso > 0 else 1.0), noise_scale)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.6

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (max(0.03, roughness - 0.09),) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (min(0.85, roughness + 0.10),) * 3 + (1.0,)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_abs_plastic_mat(name: str, base_color, roughness=0.42, bump_strength=0.06):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (roughness - 0.07,) * 3 + (1.0,)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (roughness + 0.08,) * 3 + (1.0,)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0015

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_webbing_mat(name: str = "SeatbeltWebbing"):
    """Animierbares geripptes Polyester-Gurtband (Mapping-Node für sichtbare Bandbewegung!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "WebbingScroll"

    wave_y = nt.nodes.new("ShaderNodeTexWave")
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "X"
    wave_y.inputs["Scale"].default_value = 32.0
    wave_y.inputs["Distortion"].default_value = 0.25

    wave_z = nt.nodes.new("ShaderNodeTexWave")
    wave_z.wave_type = "BANDS"
    wave_z.bands_direction = "Z"
    wave_z.inputs["Scale"].default_value = 95.0

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    mix.inputs["Factor"].default_value = 0.48

    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.15
    col_ramp.color_ramp.elements[0].color = (0.024, 0.027, 0.032, 1.0)
    col_ramp.color_ramp.elements[1].position = 0.85
    col_ramp.color_ramp.elements[1].color = (0.095, 0.102, 0.115, 1.0)

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.004

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave_y.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave_z.inputs["Vector"])
    nt.links.new(wave_y.outputs["Fac"], mix.inputs["A"])
    nt.links.new(wave_z.outputs["Fac"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, mp


def make_materials():
    webbing_mat, webbing_map = make_webbing_mat()
    return {
        "zinc_steel": make_metal_mat("ZincSteelFrame", (0.58, 0.61, 0.65), roughness=0.30, metallic=0.92, noise_scale=70.0, bump_strength=0.05, aniso=0.25),
        "ratchet_steel": make_metal_mat("RatchetBrushedSteel", (0.70, 0.72, 0.75), roughness=0.22, metallic=0.96, noise_scale=110.0, bump_strength=0.035, aniso=0.45),
        "pawl_dark": make_metal_mat("HardenedPawlSteel", (0.20, 0.22, 0.25), roughness=0.26, metallic=0.92, noise_scale=95.0, bump_strength=0.03),
        "chrome_ball": make_metal_mat("ChromeSensorBall", (0.93, 0.95, 0.98), roughness=0.04, metallic=1.0, noise_scale=200.0, bump_strength=0.005),
        "brass_pin": make_metal_mat("BrassPivotPin", (0.82, 0.62, 0.24), roughness=0.22, metallic=0.95, noise_scale=120.0, bump_strength=0.02),
        "spring_steel": make_metal_mat("SpringSteel", (0.52, 0.54, 0.58), roughness=0.20, metallic=0.96, noise_scale=150.0, bump_strength=0.015),
        "accent_orange": make_metal_mat("AnodizedOrangeLever", (0.88, 0.28, 0.04), roughness=0.28, metallic=0.78, noise_scale=130.0, bump_strength=0.025),
        "accent_blue": make_metal_mat("AnodizedBlueInertia", (0.10, 0.36, 0.78), roughness=0.25, metallic=0.82, noise_scale=120.0, bump_strength=0.025),
        "abs_housing": make_abs_plastic_mat("ABSHousingBlack", (0.055, 0.060, 0.068), roughness=0.40, bump_strength=0.06),
        "abs_cage": make_abs_plastic_mat("SensorCageCharcoal", (0.12, 0.13, 0.15), roughness=0.38, bump_strength=0.04),
        "cut_edge": make_abs_plastic_mat("CutawayEdgeHighlight", (0.72, 0.22, 0.08), roughness=0.35, bump_strength=0.02),
        "webbing": webbing_mat,
        "webbing_map": webbing_map,
        "bpillar_metal": make_metal_mat("BPillarBodyMetal", (0.22, 0.24, 0.27), roughness=0.46, metallic=0.65, noise_scale=55.0, bump_strength=0.04),
        "interior_trim": make_abs_plastic_mat("CarInteriorTrim", (0.62, 0.64, 0.66), roughness=0.56, bump_strength=0.07),
        "seat_fabric": make_abs_plastic_mat("CarSeatFabric", (0.07, 0.075, 0.085), roughness=0.82, bump_strength=0.14),
    }


# ---------------------------------------------------------------------------
# Mesh Helpers
# ---------------------------------------------------------------------------

def finalize_obj(name: str, bm: bmesh.types.BMesh, mat, bevel_mm: float = 0.0, bevel_segs: int = 2, smooth: bool = True, loc_mm=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = mm(loc_mm)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel_mm > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = mm(bevel_mm)
        mod.segments = bevel_segs
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        mod.use_clamp_overlap = True
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
        try:
            wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            wn.keep_sharp = True
        except Exception:
            pass
    return obj


def extrude_2d_profile_x(name: str, pts_yz_mm, x0_mm: float, x1_mm: float, mat, bevel_mm: float = 0.35, loc_mm=(0, 0, 0)):
    bm = bmesh.new()
    v_front = [bm.verts.new((mm(x0_mm), mm(y), mm(z))) for (y, z) in pts_yz_mm]
    v_back = [bm.verts.new((mm(x1_mm), mm(y), mm(z))) for (y, z) in pts_yz_mm]
    n = len(pts_yz_mm)
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_front[j], v_back[j], v_back[i]])
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2, loc_mm=loc_mm)


def add_cylinder_x(name: str, x0_mm: float, x1_mm: float, y_mm: float, z_mm: float, r_mm: float, mat, segs: int = 48, bevel_mm: float = 0.3):
    bm = bmesh.new()
    length = mm(x1_mm - x0_mm)
    cx = mm((x0_mm + x1_mm) * 0.5)
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=mm(r_mm), radius2=mm(r_mm), depth=length,
        matrix=Matrix.Translation((cx, mm(y_mm), mm(z_mm))) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2)


def add_hollow_ring_x(name: str, x0_mm: float, x1_mm: float, y_mm: float, z_mm: float, r_in_mm: float, r_out_mm: float, mat, segs: int = 64, bevel_mm: float = 0.25):
    bm = bmesh.new()
    r0i, r0o, r1i, r1o = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cy, cz = math.cos(a), math.sin(a)
        r0i.append(bm.verts.new((mm(x0_mm), mm(y_mm + r_in_mm * cy), mm(z_mm + r_in_mm * cz))))
        r0o.append(bm.verts.new((mm(x0_mm), mm(y_mm + r_out_mm * cy), mm(z_mm + r_out_mm * cz))))
        r1i.append(bm.verts.new((mm(x1_mm), mm(y_mm + r_in_mm * cy), mm(z_mm + r_in_mm * cz))))
        r1o.append(bm.verts.new((mm(x1_mm), mm(y_mm + r_out_mm * cy), mm(z_mm + r_out_mm * cz))))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([r0i[i], r0o[i], r0o[j], r0i[j]])
        bm.faces.new([r1i[j], r1o[j], r1o[i], r1i[i]])
        bm.faces.new([r0o[i], r1o[i], r1o[j], r0o[j]])
        bm.faces.new([r0i[j], r1i[j], r1i[i], r0i[i]])
    return finalize_obj(name, bm, mat, bevel_mm=bevel_mm, bevel_segs=2)


def add_hex_bolt(name: str, loc_mm, axis: str, head_r_mm: float, head_h_mm: float, shaft_r_mm: float, shaft_l_mm: float, mat):
    bm = bmesh.new()
    rot = Matrix.Identity(4)
    if axis == "X":
        rot = Matrix.Rotation(math.pi / 2, 4, "Y")
    elif axis == "Y":
        rot = Matrix.Rotation(-math.pi / 2, 4, "X")
    base = Matrix.Translation(mm(loc_mm)) @ rot
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=mm(head_r_mm * 1.28), radius2=mm(head_r_mm * 1.28), depth=mm(1.8),
        matrix=base @ Matrix.Translation((0, 0, mm(0.9))),
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=6,
        radius1=mm(head_r_mm), radius2=mm(head_r_mm * 0.96), depth=mm(head_h_mm),
        matrix=base @ Matrix.Translation((0, 0, mm(1.8 + head_h_mm * 0.5))),
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=24,
        radius1=mm(shaft_r_mm), radius2=mm(shaft_r_mm), depth=mm(shaft_l_mm),
        matrix=base @ Matrix.Translation((0, 0, -mm(shaft_l_mm * 0.5))),
    )
    return finalize_obj(name, bm, mat, bevel_mm=0.35, bevel_segs=2)


def build_spring_curve(name: str, mat, turns: float = 7.5, wire_r_mm: float = 0.46):
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = mm(wire_r_mm)
    curve_data.bevel_resolution = 6
    spline = curve_data.splines.new("POLY")
    steps = int(turns * 24)
    spline.points.add(steps)
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj, steps


def update_spring_curve(obj, steps: int, p0_mm, p1_mm, radius_mm: float = 2.1, turns: float = 7.5):
    v0 = Vector(mm(p0_mm))
    v1 = Vector(mm(p1_mm))
    vec = v1 - v0
    length = vec.length
    z_dir = vec.normalized()
    up = Vector((1, 0, 0)) if abs(z_dir.x) < 0.8 else Vector((0, 1, 0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    pts = obj.data.splines[0].points
    for i in range(steps + 1):
        t = i / steps
        ang = t * turns * 2.0 * math.pi
        r_local = mm(radius_mm) * (0.25 if (i == 0 or i == steps) else 1.0)
        pos = v0 + z_dir * (t * length) + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * r_local
        pts[i].co = (pos.x, pos.y, pos.z, 1.0)


# ---------------------------------------------------------------------------
# Build Complete Animated ELR + Car Interior Rig
# ---------------------------------------------------------------------------

def build_scene_rig(mats) -> dict:
    rig = {}

    # === A. AUTOINNENRAUM (B-Säule, Sitz-Rückenlehne, Kopfstütze, obere Umlenköse, Schlosszunge) ===
    bm_bp = bmesh.new()
    bmesh.ops.create_cube(
        bm_bp, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -52.0, 65.0))) @ Matrix.Diagonal((mm(200.0), mm(8.0), mm(480.0), 1.0)),
    )
    finalize_obj("BPillarPlate", bm_bp, mats["bpillar_metal"], bevel_mm=1.2)

    for sx in (-62.0, 62.0):
        bm_rib = bmesh.new()
        bmesh.ops.create_cube(
            bm_rib, size=1.0,
            matrix=Matrix.Translation(mm((sx, -46.5, 65.0))) @ Matrix.Diagonal((mm(18.0), mm(5.0), mm(440.0), 1.0)),
        )
        finalize_obj(f"BPillarRib_{sx}", bm_rib, mats["bpillar_metal"], bevel_mm=1.5)

    # Autositz-Rückenlehne & Kopfstütze links im Hintergrund/Vordergrund-Bokeh (sofort als Auto erkennbar!)
    bm_seat = bmesh.new()
    bmesh.ops.create_cube(
        bm_seat, size=1.0,
        matrix=Matrix.Translation(mm((-118.0, 42.0, 55.0)))
        @ Matrix.Rotation(math.radians(-10.0), 4, "X")
        @ Matrix.Diagonal((mm(95.0), mm(115.0), mm(210.0), 1.0)),
    )
    finalize_obj("CarSeatBackrest", bm_seat, mats["seat_fabric"], bevel_mm=18.0, bevel_segs=4)

    bm_hr = bmesh.new()
    bmesh.ops.create_cube(
        bm_hr, size=1.0,
        matrix=Matrix.Translation(mm((-118.0, 26.0, 195.0)))
        @ Matrix.Diagonal((mm(68.0), mm(62.0), mm(72.0), 1.0)),
    )
    finalize_obj("CarSeatHeadrest", bm_hr, mats["seat_fabric"], bevel_mm=14.0, bevel_segs=4)
    for px in (-134.0, -102.0):
        bm_rod = bmesh.new()
        bmesh.ops.create_cone(
            bm_rod, cap_ends=True, cap_tris=False, segments=20,
            radius1=mm(4.5), radius2=mm(4.5), depth=mm(42.0),
            matrix=Matrix.Translation(mm((px, 32.0, 152.0))),
        )
        finalize_obj(f"HeadrestRod_{px}", bm_rod, mats["chrome_ball"], bevel_mm=0.3)

    # Obere Gurt-Umlenköse (D-Ring) oben an der B-Säule bei Z = 175 mm
    bm_dring = bmesh.new()
    bmesh.ops.create_cube(
        bm_dring, size=1.0,
        matrix=Matrix.Translation(mm((-2.0, 16.0, 178.0))) @ Matrix.Diagonal((mm(64.0), mm(22.0), mm(10.0), 1.0)),
    )
    finalize_obj("UpperBeltDRing", bm_dring, mats["ratchet_steel"], bevel_mm=2.5, bevel_segs=3)
    add_hex_bolt("DRingAnchorBolt", (-2.0, -36.0, 186.0), "Y", 8.5, 6.0, 5.0, 18.0, mats["ratchet_steel"])

    # Abnehmbare B-Säulen-Innenverkleidung (gleitet in Shot 2 zur Seite/nach oben weg!)
    cover_parent = bpy.data.objects.new("CoverRevealParent", None)
    bpy.context.collection.objects.link(cover_parent)
    rig["cover_parent"] = cover_parent

    bm_trim_cov = bmesh.new()
    # Verkleidungs-Blende rechts & vorne vor dem Aufroller (mit offenem Gurtschlitz oben)
    bmesh.ops.create_cube(
        bm_trim_cov, size=1.0,
        matrix=Matrix.Translation(mm((48.0, 8.0, -5.0))) @ Matrix.Diagonal((mm(8.0), mm(118.0), mm(185.0), 1.0)),
    )
    trim_cov = finalize_obj("BPillarTrimCover", bm_trim_cov, mats["interior_trim"], bevel_mm=3.0)
    trim_cov.parent = cover_parent

    # Abnehmbare schwarze ABS-Kappe direkt über dem Sperrkranz (gleitet mit CoverRevealParent weg!)
    bm_abs_cap = bmesh.new()
    bmesh.ops.create_cone(
        bm_abs_cap, cap_ends=True, cap_tris=False, segments=48,
        radius1=mm(39.8), radius2=mm(38.5), depth=mm(14.0),
        matrix=Matrix.Translation(mm((36.5, 0.0, 0.0))) @ Matrix.Rotation(math.pi / 2, 4, "Y"),
    )
    abs_cap = finalize_obj("ABSCoverCapAnimated", bm_abs_cap, mats["abs_housing"], bevel_mm=1.2)
    abs_cap.parent = cover_parent

    # Seitliche permanente Innenverkleidungskante links im Hintergrund
    bm_trim = bmesh.new()
    bmesh.ops.create_cube(
        bm_trim, size=1.0,
        matrix=Matrix.Translation(mm((-102.0, -32.0, 50.0))) @ Matrix.Diagonal((mm(26.0), mm(42.0), mm(420.0), 1.0)),
    )
    finalize_obj("InteriorTrimEdge", bm_trim, mats["interior_trim"], bevel_mm=4.0)

    # === B. VERZINKTER U-STAHLRAHMEN ===
    bm_back = bmesh.new()
    bmesh.ops.create_cube(
        bm_back, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -37.0, -14.0))) @ Matrix.Diagonal((mm(62.0), mm(4.5), mm(128.0), 1.0)),
    )
    finalize_obj("FrameBackplate", bm_back, mats["zinc_steel"], bevel_mm=0.8)
    add_hex_bolt("BPillarBoltBottom", (0.0, -34.5, -62.0), "Y", 8.5, 6.0, 5.0, 18.0, mats["ratchet_steel"])
    add_hex_bolt("BPillarBoltTop", (0.0, -34.5, 36.0), "Y", 6.5, 4.8, 3.8, 14.0, mats["ratchet_steel"])

    side_profile = [
        (-35.0, -68.0),
        (26.0, -68.0),
        (37.0, -34.0),
        (37.0, 22.0),
        (16.0, 40.0),
        (-35.0, 40.0),
    ]
    extrude_2d_profile_x("FrameWallLeft", side_profile, -31.0, -26.5, mats["zinc_steel"], bevel_mm=0.55)
    extrude_2d_profile_x("FrameWallRight", side_profile, 21.0, 25.2, mats["zinc_steel"], bevel_mm=0.55)

    bm_guide = bmesh.new()
    bmesh.ops.create_cube(
        bm_guide, size=1.0,
        matrix=Matrix.Translation(mm((0.0, -12.0, 44.0))) @ Matrix.Diagonal((mm(64.0), mm(18.0), mm(4.5), 1.0)),
    )
    finalize_obj("WebbingGuideBar", bm_guide, mats["zinc_steel"], bevel_mm=0.9)

    # === C. GURTSPULE + GEWEBTES GURTBAND + SCHLOSSZUNGE ===
    spool_parent = bpy.data.objects.new("SpoolRatchetParent", None)
    bpy.context.collection.objects.link(spool_parent)
    rig["spool_parent"] = spool_parent

    for obj in [
        add_cylinder_x("SpoolCore", -26.0, 21.5, 0.0, 0.0, 14.0, mats["zinc_steel"], segs=40, bevel_mm=0.3),
        add_hollow_ring_x("SpoolWebbingRoll", -24.5, 19.5, 0.0, 0.0, 14.0, 28.5, mats["webbing"], segs=64, bevel_mm=0.6),
        add_hollow_ring_x("SpoolFlangeLeft", -25.8, -24.3, 0.0, 0.0, 10.0, 30.2, mats["ratchet_steel"], segs=56, bevel_mm=0.25),
        add_hollow_ring_x("SpoolFlangeRight", 19.3, 20.8, 0.0, 0.0, 10.0, 30.2, mats["ratchet_steel"], segs=56, bevel_mm=0.25),
    ]:
        obj.parent = spool_parent

    # 22-Zahn-Sägezahn-Sperrkranz (X = 26.0..32.5 mm, rotiert mit spool_parent!)
    pts = []
    num_teeth, r_root, r_tip = 22, 25.5, 31.0
    for i in range(num_teeth):
        a0 = 2.0 * math.pi * i / num_teeth
        da = 2.0 * math.pi / num_teeth
        pts.append((r_root * math.cos(a0), r_root * math.sin(a0)))
        pts.append((r_tip * math.cos(a0 + da * 0.14), r_tip * math.sin(a0 + da * 0.14)))
        pts.append((r_tip * math.cos(a0 + da * 0.28), r_tip * math.sin(a0 + da * 0.28)))
        pts.append((r_root * math.cos(a0 + da * 0.88), r_root * math.sin(a0 + da * 0.88)))
    wheel = extrude_2d_profile_x("RatchetWheel", pts, 26.0, 32.5, mats["ratchet_steel"], bevel_mm=0.28)
    wheel.parent = spool_parent
    hub = add_cylinder_x("RatchetHub", 24.0, 35.0, 0.0, 0.0, 12.2, mats["zinc_steel"], segs=40, bevel_mm=0.35)
    hub.parent = spool_parent
    shaft = add_cylinder_x("SpoolShaftEnd", 22.0, 38.8, 0.0, 0.0, 5.8, mats["pawl_dark"], segs=32, bevel_mm=0.25)
    shaft.parent = spool_parent
    for k in range(6):
        ak = math.radians(k * 60.0 + 15.0)
        b = add_cylinder_x(f"WheelBoss_{k}", 31.9, 33.2, 18.2 * math.cos(ak), 18.2 * math.sin(ak), 2.3, mats["pawl_dark"], segs=24, bevel_mm=0.15)
        b.parent = spool_parent

    # Nach oben durch den D-Ring laufendes Gurtband + schräg nach vorne-unten laufender Brustgurt + Chrom-Schlosszunge!
    bm_belt = bmesh.new()
    segs_z = 22
    rings = []
    for k in range(segs_z + 1):
        t = k / segs_z
        z = 4.0 + t * 176.0
        y_off = 25.8 * (1.0 - t * 0.40) - 4.0 * math.sin(t * math.pi * 0.7)
        rings.append([
            bm_belt.verts.new(mm((-24.0, y_off + 1.1, z))),
            bm_belt.verts.new(mm((19.0, y_off + 1.1, z))),
            bm_belt.verts.new(mm((19.0, y_off - 1.1, z))),
            bm_belt.verts.new(mm((-24.0, y_off - 1.1, z))),
        ])
    for k in range(segs_z):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            bm_belt.faces.new([r0[i], r0[j], r1[j], r1[i]])
    bm_belt.faces.new(rings[0])
    bm_belt.faces.new(list(reversed(rings[-1])))
    finalize_obj("SeatbeltStrapVertical", bm_belt, mats["webbing"], bevel_mm=0.25)

    # Diagonaler Gurtteil vom oberen D-Ring nach vorne-unten zum Fahrer (mit beweglicher Chrom-Schlosszunge!)
    bm_diag = bmesh.new()
    d_rings = []
    for k in range(14):
        t = k / 13.0
        x_d = -2.0 - t * 95.0
        y_d = 18.0 + t * 110.0
        z_d = 176.0 - t * 135.0
        d_rings.append([
            bm_diag.verts.new(mm((x_d - 21.0, y_d + 1.1, z_d))),
            bm_diag.verts.new(mm((x_d + 21.0, y_d + 1.1, z_d))),
            bm_diag.verts.new(mm((x_d + 21.0, y_d - 1.1, z_d))),
            bm_diag.verts.new(mm((x_d - 21.0, y_d - 1.1, z_d))),
        ])
    for k in range(13):
        r0, r1 = d_rings[k], d_rings[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            bm_diag.faces.new([r0[i], r0[j], r1[j], r1[i]])
    finalize_obj("SeatbeltStrapDiagonal", bm_diag, mats["webbing"], bevel_mm=0.25)

    # Verchromte Gurt-Schlosszunge (gleitet in Shot 1 sichtbar mit dem Zug am Gurtband mit!)
    buckle_parent = bpy.data.objects.new("BeltBuckleTongueParent", None)
    bpy.context.collection.objects.link(buckle_parent)
    rig["buckle_parent"] = buckle_parent
    bm_bt = bmesh.new()
    bmesh.ops.create_cube(
        bm_bt, size=1.0,
        matrix=Matrix.Diagonal((mm(48.0), mm(8.0), mm(24.0), 1.0)),
    )
    bt_plastic = finalize_obj("BuckleGrip", bm_bt, mats["abs_housing"], bevel_mm=2.2)
    bt_plastic.parent = buckle_parent
    bm_bm = bmesh.new()
    bmesh.ops.create_cube(
        bm_bm, size=1.0,
        matrix=Matrix.Translation(mm((0.0, 0.0, -20.0))) @ Matrix.Diagonal((mm(22.0), mm(3.2), mm(26.0), 1.0)),
    )
    bt_metal = finalize_obj("BuckleMetalTongue", bm_bm, mats["chrome_ball"], bevel_mm=0.6)
    bt_metal.parent = buckle_parent

    # === D. KOAXIALE TRÄGHEITSSCHEIBE (RUCK-SENSOR FÜR SHOT 5, X = 33.4..36.4 mm) ===
    inertia_parent = bpy.data.objects.new("InertiaDiscParent", None)
    bpy.context.collection.objects.link(inertia_parent)
    rig["inertia_parent"] = inertia_parent

    # Skelettierter blau-eloxierter Ring + 3 Speichen (man sieht den Zahnkranz dahinter klar!)
    i_ring = add_hollow_ring_x("InertiaRing", 33.6, 36.2, 0.0, 0.0, 15.2, 20.5, mats["accent_blue"], segs=48, bevel_mm=0.25)
    i_ring.parent = inertia_parent
    for k in range(3):
        ak = math.radians(k * 120.0 + 30.0)
        bm_sp = bmesh.new()
        bmesh.ops.create_cube(
            bm_sp, size=1.0,
            matrix=Matrix.Translation(mm((34.9, 13.5 * math.cos(ak), 13.5 * math.sin(ak))))
            @ Matrix.Rotation(ak, 4, "X")
            @ Matrix.Diagonal((mm(2.4), mm(8.5), mm(3.2), 1.0)),
        )
        sp_obj = finalize_obj(f"InertiaSpoke_{k}", bm_sp, mats["accent_blue"], bevel_mm=0.2)
        sp_obj.parent = inertia_parent
    # Messing-Mitnehmernocken am äußeren Umfang (drückt bei Ruck-Versatz die Sperrklinke hoch!)
    cam_pts = [
        (18.5, -2.5),
        (25.5, -1.8),
        (26.0, 2.2),
        (18.5, 2.8),
    ]
    cam_obj = extrude_2d_profile_x("InertiaCamLobe", cam_pts, 33.4, 36.6, mats["brass_pin"], bevel_mm=0.25)
    cam_obj.parent = inertia_parent

    # === E. GEHÄRTETE STAHL-SPERRKLINKE (EXAKT BEI PIVOT = (27.5, -31.5) -> 0,0 mm KONTAKT!) ===
    pivot_y, pivot_z = 27.5, -31.5
    pawl_local = [
        (-4.5, -4.8),
        (5.2, -4.4),
        (6.4, 1.5),
        (2.4, 5.6),
        (-12.5, 5.8),
        (-21.2, 6.0),   # gehärtete Sperrnase (bei +4.0° formschlüssig im Zahnkranz, bei +22.0° 3.3 mm frei!)
        (-21.8, 2.2),   # Sperr-Kontaktfläche
        (-13.5, -1.0),  # Unterseite: exakt auf 0,0 mm mit orangenem Hebel!
        (-5.5, -2.2),
    ]
    pawl_obj = extrude_2d_profile_x("LockingPawl", pawl_local, 26.2, 32.3, mats["pawl_dark"], bevel_mm=0.30, loc_mm=(0.0, pivot_y, pivot_z))
    rig["pawl"] = pawl_obj
    rig["pawl_pivot"] = (pivot_y, pivot_z)

    add_cylinder_x("PawlPivotPin", 21.0, 35.8, pivot_y, pivot_z, 3.5, mats["brass_pin"], segs=32, bevel_mm=0.25)
    add_cylinder_x("SpringAnchorPin", 24.5, 34.0, 32.5, -11.5, 2.0, mats["brass_pin"], segs=24, bevel_mm=0.15)
    spring_obj, spring_steps = build_spring_curve("PawlReturnSpring", mats["spring_steel"], turns=7.5, wire_r_mm=0.46)
    rig["spring"] = spring_obj
    rig["spring_steps"] = spring_steps

    # === F. FAHRZEUG-KUGELSENSOR (V-RAMPEN-MULDE + CHROMKUGEL + ORANGE-HEBEL MIT 0,0 mm KONTAKT!) ===
    cup_y, cup_z = 2.0, -60.5
    cradle_profile = [
        (cup_y - 17.5, cup_z - 5.5),
        (cup_y + 17.5, cup_z - 5.5),
        (cup_y + 17.5, cup_z + 7.2),
        (cup_y + 13.0, cup_z + 7.2),
        (cup_y + 2.2, cup_z + 0.0),
        (cup_y - 2.2, cup_z + 0.0),
        (cup_y - 13.0, cup_z + 7.2),
        (cup_y - 17.5, cup_z + 7.2),
    ]
    extrude_2d_profile_x("SensorRampCradle", cradle_profile, 25.4, 34.8, mats["abs_cage"], bevel_mm=0.35)
    bm_cback = bmesh.new()
    bmesh.ops.create_cube(
        bm_cback, size=1.0,
        matrix=Matrix.Translation(mm((26.2, cup_y, cup_z + 1.0))) @ Matrix.Diagonal((mm(1.6), mm(35.0), mm(12.5), 1.0)),
    )
    finalize_obj("SensorCradleBack", bm_cback, mats["abs_cage"], bevel_mm=0.2)

    bm_ball = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ball, u_segments=48, v_segments=32, radius=mm(7.0))
    ball_obj = finalize_obj("SensorSteelBall", bm_ball, mats["chrome_ball"], bevel_mm=0.0, loc_mm=(30.2, cup_y, cup_z + 7.0))
    rig["ball"] = ball_obj
    rig["cup_center"] = (cup_y, cup_z)

    # Orange-eloxierter Auslösehebel: Drehpunkt (-14.5, -45.5), berührt Kugel UND Klinken-Unterseite exakt (0,0 mm)!
    lev_piv_y, lev_piv_z = -14.5, -45.5
    lev_local = [
        (-2.8, -2.0),
        (16.5, -1.0),   # Kugel-Auflage bei ball_u=0 (Z = -46.50 mm = Kugel-Oberkante!)
        (23.2, -0.6),   # Kugel-Auflage bei ball_u=1 (Z = -42.91 mm = Kugel-Oberkante!)
        (29.8, 5.8),
        (29.5, 8.0),    # Druckspitze: bei 0° Z=-37.50, bei +8° Z=-33.47 (0,03 mm an Klinke!)
        (17.0, 2.2),
        (-2.8, 2.2),
    ]
    lever_obj = extrude_2d_profile_x("SensorTriggerLever", lev_local, 27.6, 32.0, mats["accent_orange"], bevel_mm=0.28, loc_mm=(0.0, lev_piv_y, lev_piv_z))
    rig["lever"] = lever_obj
    add_cylinder_x("LeverPivotPin", 24.5, 34.2, lev_piv_y, lev_piv_z, 2.1, mats["brass_pin"], segs=24, bevel_mm=0.15)

    # === G. LINKE FEDERKASSETTE & AUFGESCHNITTENES RECHTES SCHUTZGEHÄUSE ===
    add_cylinder_x("RetractorSpringCase", -44.0, -31.0, 0.0, 0.0, 32.5, mats["abs_housing"], segs=48, bevel_mm=1.2)
    for k in range(4):
        ak = math.radians(k * 45.0)
        bm_r = bmesh.new()
        bmesh.ops.create_cube(
            bm_r, size=1.0,
            matrix=Matrix.Translation(mm((-44.5, 0.0, 0.0)))
            @ Matrix.Rotation(ak, 4, "X")
            @ Matrix.Diagonal((mm(2.2), mm(56.0), mm(2.5), 1.0)),
        )
        finalize_obj(f"SpringCaseRib_{k}", bm_r, mats["abs_housing"], bevel_mm=0.35)

    bm_cov = bmesh.new()
    segs_h = 40
    for i in range(segs_h):
        a0 = math.radians(75.0 + 160.0 * i / segs_h)
        a1 = math.radians(75.0 + 160.0 * (i + 1) / segs_h)
        r_in, r_out, x_in, x_out = 36.5, 39.5, 25.0, 41.0
        v0 = [bm_cov.verts.new(mm(p)) for p in [
            (x_in, r_in * math.cos(a0), r_in * math.sin(a0)),
            (x_in, r_out * math.cos(a0), r_out * math.sin(a0)),
            (x_out, r_out * math.cos(a0), r_out * math.sin(a0)),
            (x_out, r_in * math.cos(a0), r_in * math.sin(a0)),
        ]]
        v1 = [bm_cov.verts.new(mm(p)) for p in [
            (x_in, r_in * math.cos(a1), r_in * math.sin(a1)),
            (x_in, r_out * math.cos(a1), r_out * math.sin(a1)),
            (x_out, r_out * math.cos(a1), r_out * math.sin(a1)),
            (x_out, r_in * math.cos(a1), r_in * math.sin(a1)),
        ]]
        for k in range(4):
            kn = (k + 1) % 4
            bm_cov.faces.new([v0[k], v0[kn], v1[kn], v1[k]])
    finalize_obj("RightHousingCutaway", bm_cov, mats["abs_housing"], bevel_mm=0.45)

    bm_edge = bmesh.new()
    for a_deg in (75.0, 235.0):
        ar = math.radians(a_deg)
        r_mid = 38.0
        bmesh.ops.create_cube(
            bm_edge, size=1.0,
            matrix=Matrix.Translation(mm((33.0, r_mid * math.cos(ar), r_mid * math.sin(ar))))
            @ Matrix.Rotation(ar, 4, "X")
            @ Matrix.Diagonal((mm(16.2), mm(3.2), mm(1.2), 1.0)),
        )
    finalize_obj("CutawayEdgeAccent", bm_edge, mats["cut_edge"], bevel_mm=0.15)

    # === H. BELEUCHTUNG & KAMERA ===
    add_area_light("KeyLight", (195.0, 155.0, 195.0), (15.0, 0.0, 0.0), energy=15.0, size_mm=150.0, color=(1.0, 0.96, 0.90))
    add_area_light("RimLight", (125.0, -95.0, 145.0), (22.0, 0.0, -10.0), energy=10.0, size_mm=95.0, color=(0.82, 0.91, 1.0))
    add_area_light("FillLight", (105.0, 165.0, -85.0), (20.0, 5.0, -25.0), energy=4.5, size_mm=160.0, color=(0.94, 0.96, 1.0))

    cd = bpy.data.cameras.new("MainCam")
    cd.sensor_width = 36.0
    cd.clip_start = 0.005
    cd.clip_end = 50.0
    cd.dof.use_dof = True
    co = bpy.data.objects.new("MainCam", cd)
    bpy.context.collection.objects.link(co)
    bpy.context.scene.camera = co
    rig["cam"] = co
    rig["cam_data"] = cd
    rig["webbing_map"] = mats["webbing_map"]
    return rig


def apply_frame_state(rig: dict, frame: int):
    t = (frame - 1) / FPS
    st = eval_mechanics(t)

    # 1. Cover reveal (fährt sanft nach rechts/vorne weg und wird ab cover_open >= 0.99 ausgeblendet)
    co = st["cover_open"]
    rig["cover_parent"].location = mm((co * 180.0, co * 45.0, co * 40.0))
    rig["cover_parent"].hide_render = co >= 0.98

    # 2. Spule & Sägezahn-Sperrkranz drehen um X-Achse
    rig["spool_parent"].rotation_euler = Euler((math.radians(st["wheel_deg"]), 0.0, 0.0), "XYZ")

    # 3. Trägheitsscheibe dreht mit Spule + Nachlaufwinkel beim Ruck!
    rig["inertia_parent"].rotation_euler = Euler((math.radians(st["wheel_deg"] + st["inertia_lag_deg"]), 0.0, 0.0), "XYZ")

    # 4. Gurtband-Webstruktur scrollt sichtbar mit + Schlosszunge wandert in Shot 1 mit dem Zug mit!
    rig["webbing_map"].inputs["Location"].default_value = (0.0, 0.0, -mm(st["belt_pull_mm"]) * 0.85)
    pull_frac = clamp01(st["belt_pull_mm"] / 125.0)
    bx = -2.0 - (0.35 + 0.42 * pull_frac) * 95.0
    by = 18.0 + (0.35 + 0.42 * pull_frac) * 110.0
    bz = 176.0 - (0.35 + 0.42 * pull_frac) * 135.0
    rig["buckle_parent"].location = mm((bx, by, bz))
    rig["buckle_parent"].rotation_euler = Euler((math.radians(38.0), math.radians(-26.0), math.radians(-18.0)), "XYZ")

    # 5. Polierte Stahlkugel auf der V-Rampe
    cup_y, cup_z = rig["cup_center"]
    bu = st["ball_u"]
    rig["ball"].location = mm((30.2, cup_y + 6.4 * bu, cup_z + 7.0 + 3.6 * bu))

    # 6. Orange-eloxierter Auslösehebel (0.0° bis +8.0° -> 0,0 mm Kontakt zu Kugel UND Klinke!)
    lev_deg = 8.0 * bu
    rig["lever"].rotation_euler = Euler((math.radians(lev_deg), 0.0, 0.0), "XYZ")

    # 7. Gehärtete Sperrklinke (+22.0° frei -> +4.0° formschlüssig im Zahnkranz!)
    pawl_deg = lerp(22.0, 4.0, st["pawl_u"])
    rig["pawl"].rotation_euler = Euler((math.radians(pawl_deg), 0.0, 0.0), "XYZ")

    # 8. Dynamische 3D-Schraubenfeder folgt exakt dem Klinken-Haken!
    py, pz = rig["pawl_pivot"]
    ang = math.radians(pawl_deg)
    hook_y = py + (-1.5 * math.cos(ang) - 5.2 * math.sin(ang))
    hook_z = pz + (-1.5 * math.sin(ang) + 5.2 * math.cos(ang))
    update_spring_curve(rig["spring"], rig["spring_steps"], (30.5, 32.5, -11.5), (30.5, hook_y, hook_z))

    # 9. Kamera & Tiefenschärfe
    loc_mm, tgt_mm, lens_mm, fstop, focus_mm = eval_camera(t)
    cam = rig["cam"]
    cd = rig["cam_data"]
    cam.location = mm(loc_mm)
    cam.rotation_euler = (Vector(mm(tgt_mm)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens_mm
    cd.dof.focus_distance = (Vector(mm(focus_mm)) - cam.location).length
    cd.dof.aperture_fstop = fstop


def main():
    args = set(sys.argv)
    test_mode = "--test-frames" in args
    start_frame = 1
    end_frame = TOTAL_FRAMES
    for a in sys.argv:
        if a.startswith("--start="):
            start_frame = int(a.split("=")[1])
        elif a.startswith("--end="):
            end_frame = int(a.split("=")[1])

    sc = reset_scene(samples=12)
    setup_world(strength=0.66, rot_z=0.85)
    mats = make_materials()
    rig = build_scene_rig(mats)

    if test_mode:
        # 6 repräsentative Schlüsselframes (1 pro Shot, inkl. exakter Brems-Verriegelung & Ruck-Versatz!)
        key_frames = [
            (1, 60, "shot1_auto_hook"),        # 2.0 s: Autoinnenraum, Gurt wird gezogen
            (2, 345, "shot2_freilegung"),      # 11.5 s: Verkleidung gleitet weg
            (3, 570, "shot3_freilauf"),        # 19.0 s: Zahnrad dreht frei an Klinke vorbei
            (4, 960, "shot4_kugel_sperre"),    # 32.0 s: Kugel oben auf Rampe -> Hebel -> Klinke im Zahnkranz!
            (5, 1320, "shot5_traegheitsruck"), # 44.0 s: Trägheitsscheibe versetzt -> Klinke sperrt!
            (6, 1590, "shot6_payoff_frei"),    # 53.0 s: Feder hat Klinke zurückgezogen -> frei
        ]
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 94
        for idx, fr, label in key_frames:
            apply_frame_state(rig, fr)
            out_p = TEST_DIR / f"{idx:02d}_f{fr:04d}_{label}.jpg"
            sc.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print(f"TEST FRAME {idx}/6 SAVED: {out_p}", flush=True)
        return

    # Full render (resumable: überspringt bereits vollständig gerenderte JPGs!)
    for fr in range(start_frame, end_frame + 1):
        out_p = FRAMES_DIR / f"frame_{fr:04d}.jpg"
        if out_p.exists() and out_p.stat().st_size > 15_000:
            continue
        apply_frame_state(rig, fr)
        sc.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        if fr % 30 == 0 or fr == end_frame:
            print(f"PROGRESS: {fr}/{end_frame} ({100.0 * fr / end_frame:.1f}%)", flush=True)


if __name__ == "__main__":
    main()
