"""Allgemeine, kategorisierte prozedurale Soundbibliothek für Wisonaut (0 Credits, 48 kHz mono).

Getrennt von LS-Schalter-spezifischen Sequenzen in `produktion/ls-schalter-v4/sound_lib_wisonaut.py`.
Jedes Geräusch wird 100 % lokal physikalisch synthetisiert (keine externen Samples, keine Lizenzen).

Kategorien:
  - mechanik:       mech_click, spring_release, gear_whir
  - elektronik:     relay_snap, hum_50hz, arc_crackle
  - fluessigkeiten: water_flow, valve_hiss
  - luft_druck:     air_whoosh_soft, pressure_release
  - materialien:    plastic_slide, metal_tap
  - umgebung:       room_tone_tech, room_tone_home
  - digital:        ui_tick, data_pulse
"""

from __future__ import annotations

import json
import math
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

import numpy as np

SR = 48000


def _lowpass(x: np.ndarray, alpha: float) -> np.ndarray:
    y = np.empty_like(x, dtype=np.float64)
    prev = 0.0
    for i in range(len(x)):
        prev = prev + alpha * (float(x[i]) - prev)
        y[i] = prev
    return y


def _bandpass(x: np.ndarray, a_lp: float, a_hp: float) -> np.ndarray:
    lp = _lowpass(x, a_lp)
    return lp - _lowpass(lp, a_hp)


def _normalize(x: np.ndarray, peak: float = 0.72) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x * (peak / m)


def _fade_edges(x: np.ndarray, fade_in_s: float = 0.008, fade_out_s: float = 0.015) -> np.ndarray:
    y = x.copy()
    fi = min(len(y), max(1, int(SR * fade_in_s)))
    fo = min(len(y), max(1, int(SR * fade_out_s)))
    y[:fi] *= np.linspace(0.0, 1.0, fi)
    y[-fo:] *= np.linspace(1.0, 0.0, fo)
    return y


def save_wav(path: Path, data: np.ndarray, peak_limit: float = 0.94) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.clip(data, -peak_limit, peak_limit)
    pcm = (arr * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path


# --- Mechanik ---

def _synth_mech_click(dur_s: float = 0.14, seed: int = 10) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    body = np.sin(2 * math.pi * (1650 * np.exp(-t * 40) + 420) * t) * np.exp(-t * 85)
    snap = _bandpass(rng.standard_normal(n), 0.52, 0.12) * np.exp(-t * 110)
    return _fade_edges(_normalize(body * 0.55 + snap * 0.75, peak=0.60), 0.002, 0.01)


def _synth_spring_release(dur_s: float = 0.65, seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    click = _bandpass(rng.standard_normal(n), 0.55, 0.14) * np.exp(-t * 95)
    coil = np.exp(-t * 12) * (
        0.5 * np.sin(2 * math.pi * (680 - 150 * np.exp(-t * 9)) * t)
        + 0.25 * np.sin(2 * math.pi * 1390 * t) * np.exp(-t * 6)
    )
    return _fade_edges(_normalize(click * 0.75 + coil * 0.60, peak=0.52), 0.002, 0.02)


def _synth_gear_whir(dur_s: float = 1.2, seed: int = 12) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    teeth = 0.5 + 0.5 * np.sin(2 * math.pi * 38 * t)
    tone = 0.45 * np.sin(2 * math.pi * (185 + 25 * np.sin(2 * math.pi * 1.5 * t)) * t) * (0.4 + 0.6 * teeth)
    tex = _bandpass(rng.standard_normal(n), 0.26, 0.05) * (0.35 + 0.65 * teeth)
    return _fade_edges(_normalize(tone * 0.45 + tex * 0.65, peak=0.32), 0.08, 0.12)


# --- Elektronik ---

def _synth_relay_snap(dur_s: float = 0.28, seed: int = 20) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    thump = np.sin(2 * math.pi * (150 * np.exp(-t * 22) + 80) * t) * np.exp(-t * 28)
    clack = _bandpass(rng.standard_normal(n), 0.48, 0.10) * np.exp(-t * 65)
    ring = 0.28 * np.sin(2 * math.pi * 2200 * t) * np.exp(-t * 42)
    return _fade_edges(_normalize(thump * 0.55 + clack * 0.85 + ring, peak=0.66), 0.001, 0.015)


def _synth_hum_50hz(dur_s: float = 2.0, seed: int = 21) -> np.ndarray:
    _ = seed
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    sig = (
        0.55 * np.sin(2 * math.pi * 50 * t)
        + 0.30 * np.sin(2 * math.pi * 100 * t)
        + 0.15 * np.sin(2 * math.pi * 150 * t)
    )
    return _fade_edges(_normalize(sig, peak=0.22), 0.12, 0.15)


def _synth_arc_crackle(dur_s: float = 1.6, seed: int = 22) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    u = t / max(1e-6, dur_s)
    spikes = np.zeros(n)
    pos = rng.uniform(0.0, 0.015)
    while pos < dur_s - 0.01:
        idx = int(pos * SR)
        blen = int(SR * rng.uniform(0.002, 0.008))
        end = min(n, idx + blen)
        amp = rng.uniform(0.3, 1.0) * (1.0 - 0.45 * u[idx])
        spikes[idx:end] += rng.standard_normal(end - idx) * amp * np.exp(-np.arange(end - idx) / (SR * 0.002))
        pos += rng.exponential(1.0 / max(20.0, 125.0 * (1.0 - 0.55 * u[idx])))
    crackle = _bandpass(spikes, 0.70, 0.20)
    ac = 0.20 * np.sin(2 * math.pi * 100 * t) * (0.65 + 0.35 * np.sin(2 * math.pi * 17 * t))
    return _fade_edges(_normalize(crackle * 0.9 + ac * 0.3, peak=0.45), 0.04, 0.18)


# --- Flüssigkeiten ---

def _synth_water_flow(dur_s: float = 1.8, seed: int = 30) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    mod = 0.75 + 0.25 * np.sin(2 * math.pi * 2.2 * t)
    stream = _bandpass(rng.standard_normal(n), 0.18, 0.022) * mod
    return _fade_edges(_normalize(stream, peak=0.28), 0.10, 0.18)


def _synth_valve_hiss(dur_s: float = 0.9, seed: int = 31) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    env = np.exp(-t * 2.8)
    hiss = _bandpass(rng.standard_normal(n), 0.55, 0.14) * env
    return _fade_edges(_normalize(hiss, peak=0.30), 0.015, 0.08)


# --- Luft und Druck ---

def _synth_air_whoosh_soft(dur_s: float = 0.75, seed: int = 40) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / max(1e-6, dur_s), 0.0, 1.0)) ** 1.6
    air = _bandpass(rng.standard_normal(n), 0.16, 0.018) * env
    return _normalize(air, peak=0.22)


def _synth_pressure_release(dur_s: float = 0.85, seed: int = 41) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    env = np.clip(t / 0.03, 0, 1) * np.exp(-t * 3.6)
    burst = _bandpass(rng.standard_normal(n), 0.65, 0.18) * env
    low = np.sin(2 * math.pi * 110 * t) * np.exp(-t * 14) * 0.35
    return _fade_edges(_normalize(burst + low, peak=0.40), 0.005, 0.05)


# --- Materialien ---

def _synth_plastic_slide(dur_s: float = 0.85, seed: int = 50) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / max(1e-6, dur_s), 0.0, 1.0)) ** 1.4
    fric = _bandpass(rng.standard_normal(n), 0.14, 0.018)
    body = 0.2 * np.sin(2 * math.pi * (145 + 40 * (t / max(1e-6, dur_s))) * t)
    return _normalize((fric * 0.9 + body) * env, peak=0.20)


def _synth_metal_tap(dur_s: float = 0.35, seed: int = 51) -> np.ndarray:
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    sig = (
        0.55 * np.sin(2 * math.pi * 1180 * t) * np.exp(-t * 28)
        + 0.35 * np.sin(2 * math.pi * 2640 * t) * np.exp(-t * 38)
        + 0.20 * np.sin(2 * math.pi * 4120 * t) * np.exp(-t * 52)
    )
    return _fade_edges(_normalize(sig, peak=0.42), 0.001, 0.02)


# --- Umgebung ---

def _synth_room_tone_tech(dur_s: float = 4.0, seed: int = 60) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    noise = _lowpass(rng.standard_normal(n), 0.025)
    hum = 0.14 * np.sin(2 * math.pi * 50 * t) + 0.07 * np.sin(2 * math.pi * 100 * t)
    return _fade_edges(_normalize(noise * 0.6 + hum * 0.4, peak=0.06), 0.2, 0.2)


def _synth_room_tone_home(dur_s: float = 4.0, seed: int = 61) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_s)
    air = _lowpass(rng.standard_normal(n), 0.015)
    return _fade_edges(_normalize(air, peak=0.045), 0.25, 0.25)


# --- Digitale Prozesse ---

def _synth_ui_tick(dur_s: float = 0.06, seed: int = 70) -> np.ndarray:
    _ = seed
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    sig = np.sin(2 * math.pi * 1950 * t) * np.exp(-t * 140)
    return _fade_edges(_normalize(sig, peak=0.22), 0.001, 0.005)


def _synth_data_pulse(dur_s: float = 0.22, seed: int = 71) -> np.ndarray:
    _ = seed
    n = int(SR * dur_s)
    t = np.arange(n) / SR
    sig = (0.7 * np.sin(2 * math.pi * 760 * t) + 0.3 * np.sin(2 * math.pi * 1140 * t)) * np.exp(-t * 22)
    return _fade_edges(_normalize(sig, peak=0.20), 0.004, 0.015)


@dataclass(frozen=True)
class SoundSpec:
    name: str
    category: str
    default_dur_s: float
    description: str
    fn: Callable[..., np.ndarray]


REGISTRY: Dict[str, SoundSpec] = {
    s.name: s
    for s in [
        SoundSpec("mech_click", "mechanik", 0.14, "Präziser mechanischer Klick", _synth_mech_click),
        SoundSpec("spring_release", "mechanik", 0.65, "Feder-Entspannung mit kurzer Resonanz", _synth_spring_release),
        SoundSpec("gear_whir", "mechanik", 1.20, "Dezentes Zahnrad-/Motor-Surren", _synth_gear_whir),
        SoundSpec("relay_snap", "elektronik", 0.28, "Magnetisches Schalten / Relais-Anschlag", _synth_relay_snap),
        SoundSpec("hum_50hz", "elektronik", 2.00, "Ruhiges 50/100/150-Hz-Netzbrummen", _synth_hum_50hz),
        SoundSpec("arc_crackle", "elektronik", 1.60, "Kontrolliertes Lichtbogen-Knistern", _synth_arc_crackle),
        SoundSpec("water_flow", "fluessigkeiten", 1.80, "Ruhige Rohr-/Wasserströmung", _synth_water_flow),
        SoundSpec("valve_hiss", "fluessigkeiten", 0.90, "Ventil-/Dampf-Zischen", _synth_valve_hiss),
        SoundSpec("air_whoosh_soft", "luft_druck", 0.75, "Weiche Luftbewegung", _synth_air_whoosh_soft),
        SoundSpec("pressure_release", "luft_druck", 0.85, "Kurzer Druckabfall / Pneumatik", _synth_pressure_release),
        SoundSpec("plastic_slide", "materialien", 0.85, "Kunststoff-Gleitbewegung", _synth_plastic_slide),
        SoundSpec("metal_tap", "materialien", 0.35, "Kurzer metallischer Anschlag", _synth_metal_tap),
        SoundSpec("room_tone_tech", "umgebung", 4.00, "Technikraum-Atmosphäre mit leisem 50-Hz-Ton", _synth_room_tone_tech),
        SoundSpec("room_tone_home", "umgebung", 4.00, "Ruhige Wohnraum-Atmosphäre", _synth_room_tone_home),
        SoundSpec("ui_tick", "digital", 0.06, "Dezenter Daten-/Markierungs-Tick", _synth_ui_tick),
        SoundSpec("data_pulse", "digital", 0.22, "Sanfter Signal-/Messimpuls", _synth_data_pulse),
    ]
}

CATEGORIES = tuple(sorted({s.category for s in REGISTRY.values()}))


def list_sounds(category: Optional[str] = None) -> List[SoundSpec]:
    items = list(REGISTRY.values())
    if category:
        items = [s for s in items if s.category == category]
    return items


def synthesize(name: str, dur_s: Optional[float] = None, seed: Optional[int] = None) -> np.ndarray:
    if name not in REGISTRY:
        raise KeyError(f"Unbekannter Sound '{name}'. Verfügbar: {sorted(REGISTRY)}")
    spec = REGISTRY[name]
    kwargs = {"dur_s": spec.default_dur_s if dur_s is None else float(dur_s)}
    if seed is not None:
        kwargs["seed"] = int(seed)
    return spec.fn(**kwargs)


def export_sound(name: str, out_path: Path, dur_s: Optional[float] = None, seed: Optional[int] = None) -> Path:
    return save_wav(Path(out_path), synthesize(name, dur_s=dur_s, seed=seed))


def mix_events(
    events: Sequence[dict],
    total_dur_s: float,
    out_wav: Path,
    peak_limit: float = 0.89,
    manifest_path: Optional[Path] = None,
) -> Path:
    """Mischt eine Liste von Sound-Events (`sound`, `t`, optional `vol`, `dur_s`, `seed`) in eine WAV."""
    n_total = max(1, int(round(total_dur_s * SR)))
    buf = np.zeros(n_total, dtype=np.float64)
    placed = []
    for ev in events:
        name = ev["sound"]
        t_s = float(ev.get("t", 0.0))
        vol = float(ev.get("vol", 1.0))
        dur_s = ev.get("dur_s")
        seed = ev.get("seed")
        sig = synthesize(name, dur_s=dur_s, seed=seed) * vol
        idx0 = max(0, int(round(t_s * SR)))
        if idx0 >= n_total:
            continue
        take = min(len(sig), n_total - idx0)
        buf[idx0:idx0 + take] += sig[:take]
        placed.append({"sound": name, "category": REGISTRY[name].category, "t": t_s, "vol": vol, "samples": take})

    # Sanfter Soft-Limiter (tanh nur oberhalb peak_limit)
    max_abs = float(np.max(np.abs(buf)))
    if max_abs > peak_limit:
        buf = np.tanh(buf / max(peak_limit, 1e-6)) * peak_limit

    out = save_wav(Path(out_wav), buf, peak_limit=peak_limit)
    if manifest_path is not None:
        mpath = Path(manifest_path)
        mpath.parent.mkdir(parents=True, exist_ok=True)
        mpath.write_text(
            json.dumps(
                {
                    "sample_rate": SR,
                    "duration_s": total_dur_s,
                    "peak_before_limit": round(max_abs, 4),
                    "peak_after_limit": round(float(np.max(np.abs(buf))), 4),
                    "license": "100% eigene prozedurale Klangsynthese (0 Credits)",
                    "events": placed,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    return out
