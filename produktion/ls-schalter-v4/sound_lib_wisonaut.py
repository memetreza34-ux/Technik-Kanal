"""
sound_lib_wisonaut.py – Wiederverwendbare, lizenzfreie prozedurale Technik-Soundbibliothek
für Wisonaut-Erklärvideos (100 % eigene physikalische Klangsynthese, 48 kHz mono 16-bit PCM,
keine externen Samples, keine kostenpflichtigen Dienste, volle kommerzielle Nutzbarkeit).

Funktionen:
  - synth_room_tone():       Dezente Technikraum-Atmosphäre + leichtes 50-Hz-Netzbrummen
  - synth_cover_slide():     Gedämpfte Kunststoff-Gleitbewegung für Schnittmodell-Freilegung
  - synth_solenoid_strike(): Magnetischer 50/100-Hz-Impuls + metallischer Schlaganker-Anschlag
  - synth_latch_spring():    Präzises Entriegeln + Feder-Entspannung + kurze Metallresonanz
  - synth_breaker_snap():    Kräftiges mechanisches Schaltgeräusch + elektrische Zündung
  - synth_arc_crackle():     Kontinuierliches Lichtbogen-Knistern mit zunehmender Dämpfung
  - synth_metal_settle():    Kurzes mechanisches Nachschwingen beim Erlöschen
  - build_v43_sfx_mix():     Framegenauer 10,00-s-SFX-Mix für LS-Schalter V4.3 (Kurzschluss)
"""
from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np

SR = 48000
LIB_DIR = Path("/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/v43_polish/sfx_lib")
LIB_DIR.mkdir(parents=True, exist_ok=True)


def _save_wav(path: Path, data: np.ndarray):
    arr = np.clip(data, -0.95, 0.95)
    pcm = (arr * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


def _lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    y = np.empty_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = prev + alpha * (x[i] - prev)
        y[i] = prev
    return y


def _bandpass_simple(x: np.ndarray, a_lp: float, a_hp: float) -> np.ndarray:
    lp = _lowpass(x, a_lp)
    hp = lp - _lowpass(lp, a_hp)
    return hp


def _normalize(x: np.ndarray, peak: float = 0.72) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x * (peak / m)


def synth_room_tone(dur_s: float = 10.0) -> np.ndarray:
    rng = np.random.default_rng(1)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    noise = _lowpass(rng.standard_normal(n), 0.025)
    hum = 0.16 * np.sin(2 * math.pi * 50 * t) + 0.09 * np.sin(2 * math.pi * 100 * t) + 0.04 * np.sin(2 * math.pi * 150 * t)
    sig = _normalize(noise * 0.5 + hum * 0.5, peak=0.055)
    # Sanfter Ein-/Ausstieg
    fade = int(SR * 0.25)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)
    return sig


def synth_cover_slide(dur_s: float = 1.05) -> np.ndarray:
    rng = np.random.default_rng(2)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 1.4
    air = _bandpass_simple(rng.standard_normal(n), 0.14, 0.018)
    body = 0.18 * np.sin(2 * math.pi * (140 + 45 * (t / dur_s)) * t)
    return _normalize((air * 0.9 + body) * env, peak=0.14)


def synth_solenoid_strike(dur_s: float = 0.95) -> np.ndarray:
    rng = np.random.default_rng(3)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    # 0.0–0.62s ansteigender Magnetfeld-Impuls (50/100/200 Hz)
    ramp = np.clip(t / 0.62, 0, 1) ** 1.8 * (t < 0.72)
    buzz = (0.55 * np.sin(2 * math.pi * 100 * t) + 0.30 * np.sin(2 * math.pi * 200 * t) + 0.15 * np.sin(2 * math.pi * 300 * t)) * ramp
    # 0.62s scharfer metallischer Anschlag des Schlagankers
    dt = np.maximum(0.0, t - 0.62)
    hit_mask = t >= 0.62
    metal = hit_mask * (
        0.55 * np.sin(2 * math.pi * 1120 * dt) * np.exp(-dt * 42)
        + 0.35 * np.sin(2 * math.pi * 2480 * dt) * np.exp(-dt * 58)
        + 0.45 * np.sin(2 * math.pi * 240 * dt) * np.exp(-dt * 28)
        + 0.25 * _bandpass_simple(rng.standard_normal(n), 0.38, 0.08) * np.exp(-dt * 75)
    )
    return _normalize(buzz * 0.34 + metal * 0.95, peak=0.58)


def synth_latch_spring(dur_s: float = 0.85) -> np.ndarray:
    rng = np.random.default_rng(4)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    # Präzises Klinken-Klicken + kurze Feder-Resonanz
    click = np.exp(-t * 95) * (
        0.55 * np.sin(2 * math.pi * 1850 * t)
        + 0.45 * _bandpass_simple(rng.standard_normal(n), 0.55, 0.12)
    )
    spring = np.exp(-t * 16) * (
        0.35 * np.sin(2 * math.pi * (620 - 110 * np.exp(-t * 10)) * t)
        + 0.20 * np.sin(2 * math.pi * 1340 * t) * np.exp(-t * 8)
    )
    return _normalize(click * 0.85 + spring * 0.42, peak=0.48)


def synth_breaker_snap(dur_s: float = 0.65) -> np.ndarray:
    rng = np.random.default_rng(5)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    # Kontrollierter tiefer Thump (smartphone-freundlich ab 85 Hz!) + scharfer Kontakttrenn-Knack + Zünd-Zip
    thump = np.sin(2 * math.pi * (145 * np.exp(-t * 18) + 75) * t) * np.exp(-t * 22)
    clack = _bandpass_simple(rng.standard_normal(n), 0.48, 0.09) * np.exp(-t * 55)
    ring = 0.28 * np.sin(2 * math.pi * 2150 * t) * np.exp(-t * 36)
    zap = 0.35 * _bandpass_simple(rng.standard_normal(n), 0.78, 0.26) * np.exp(-np.maximum(0, t - 0.06) * 24) * (t >= 0.06)
    return _normalize(thump * 0.58 + clack * 0.88 + ring + zap * 0.75, peak=0.68)


def synth_arc_crackle(dur_s: float = 3.55) -> np.ndarray:
    rng = np.random.default_rng(6)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    u = t / dur_s
    # Stochastische Mikro-Entladungen (dichter am Anfang, gedämpfter beim Einlauf in die Löschkammer)
    spikes = np.zeros(n)
    density = 135.0 * (1.0 - 0.62 * u)
    pos = rng.uniform(0.0, 0.015)
    while pos < dur_s - 0.02:
        idx = int(pos * SR)
        burst_len = int(SR * rng.uniform(0.002, 0.009))
        end = min(n, idx + burst_len)
        amp = rng.uniform(0.25, 1.0) * (1.0 - 0.5 * u[idx])
        spikes[idx:end] += rng.standard_normal(end - idx) * amp * np.exp(-np.arange(end - idx) / (SR * 0.0022))
        pos += rng.exponential(1.0 / max(15.0, density[idx]))
    # Zunehmende akustische Dämpfung (Löschbleche kühlen & teilen den Lichtbogen!)
    bright = _bandpass_simple(spikes, 0.72, 0.22)
    muted = _bandpass_simple(spikes, 0.28, 0.06)
    crackle = bright * (1.0 - u) + muted * u
    # Subtiles 100-Hz-Lichtbogen-Summen (AC-Plasmamodulation)
    ac_hum = 0.22 * np.sin(2 * math.pi * 100 * t) * (0.65 + 0.35 * np.sin(2 * math.pi * 17 * t))
    env = np.clip(t / 0.16, 0, 1) * np.clip((dur_s - t) / 0.58, 0, 1) ** 1.4
    return _normalize((crackle * 0.90 + ac_hum * 0.35) * env, peak=0.46)


def synth_metal_settle(dur_s: float = 0.60) -> np.ndarray:
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    sig = (0.5 * np.sin(2 * math.pi * 520 * t) + 0.3 * np.sin(2 * math.pi * 1180 * t)) * np.exp(-t * 14)
    return _normalize(sig, peak=0.14)


def _overlay(mix: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0):
    i0 = int(round(start_s * SR))
    if i0 >= len(mix):
        return
    i1 = min(len(mix), i0 + len(clip))
    mix[i0:i1] += clip[: i1 - i0] * gain


def build_v43_sfx_mix() -> Path:
    assets = {
        "room_tone_tech.wav": (synth_room_tone(10.0), "Technikraum-Atmosphäre + dezentes 50-Hz-Brummen"),
        "cover_slide.wav": (synth_cover_slide(1.05), "Gedämpftes Gleiten beim Öffnen des Gehäusedeckels"),
        "solenoid_strike.wav": (synth_solenoid_strike(0.95), "Magnetischer Impuls + metallischer Schlaganker"),
        "latch_spring.wav": (synth_latch_spring(0.85), "Klinken-Entriegelung + Federentspannung"),
        "breaker_snap.wav": (synth_breaker_snap(0.65), "Schaltschlag + Kontakttrennung + Zündimpuls"),
        "arc_crackle.wav": (synth_arc_crackle(3.55), "Lichtbogen-Knistern, gedämpft beim Eintritt in Löschkammer"),
        "metal_settle.wav": (synth_metal_settle(0.60), "Kurzes gedämpftes Nachschwingen beim Erlöschen"),
    }
    manifest = {"license": "Eigenentwicklung (100 % prozedural synthetisiert, CC0/Wisonaut-Eigentum)", "sample_rate": SR, "channels": 1, "assets": {}}
    for fn, (arr, desc) in assets.items():
        p = _save_wav(LIB_DIR / fn, arr)
        manifest["assets"][fn] = {"path": str(p), "description": desc, "duration_s": round(len(arr) / SR, 3)}

    # Framegenauer 10,00-s-Mix passend zur V4.2/V4.3-Zeitlinie
    mix = np.zeros(int(SR * 10.0), dtype=np.float64)
    _overlay(mix, assets["room_tone_tech.wav"][0], 0.00, 0.90)     # Shot 1–7 Raumton
    _overlay(mix, assets["cover_slide.wav"][0], 1.45, 0.85)        # Shot 2 Freilegung
    _overlay(mix, assets["solenoid_strike.wav"][0], 2.95, 0.95)    # Shot 3 Spule -> Schlaganker (3.57s Hit!)
    _overlay(mix, assets["latch_spring.wav"][0], 3.98, 0.90)       # Shot 4 Entriegelung & Feder
    _overlay(mix, assets["breaker_snap.wav"][0], 5.24, 1.00)       # Shot 5 Kontakttrennung & Zündung
    _overlay(mix, assets["arc_crackle.wav"][0], 5.34, 0.88)        # Shot 5–6 Lichtbogen -> Löschkammer
    _overlay(mix, assets["metal_settle.wav"][0], 8.80, 0.72)       # Shot 7 Erlöschen & ruhiger Abschluss

    # Sanftes Soft-Clipping / Peak-Schutz (-1.5 dBFS Ziel)
    mix = np.tanh(mix * 1.15) * 0.82
    out_mix = _save_wav(LIB_DIR.parent / "mix_sfx_only.wav", mix)

    manifest["sync_map_v43"] = [
        {"shot": 1, "t": 0.00, "asset": "room_tone_tech.wav", "gain": 0.90},
        {"shot": 2, "t": 1.45, "asset": "cover_slide.wav", "gain": 0.85},
        {"shot": 3, "t": 2.95, "asset": "solenoid_strike.wav", "gain": 0.95},
        {"shot": 4, "t": 3.98, "asset": "latch_spring.wav", "gain": 0.90},
        {"shot": 5, "t": 5.24, "asset": "breaker_snap.wav", "gain": 1.00},
        {"shot": "5-6", "t": 5.34, "asset": "arc_crackle.wav", "gain": 0.88},
        {"shot": 7, "t": 8.80, "asset": "metal_settle.wav", "gain": 0.72},
    ]
    (LIB_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"SFX_LIB_DONE: {len(assets)} Assets -> {out_mix}")
    return out_mix


if __name__ == "__main__":
    build_v43_sfx_mix()
