"""Sample B audio synthesizer: physically accurate Doppler siren sweep (100 % code, zero samples).

Matches the exact observer frequency formula rendered inside src/demos/Doppler3D.tsx:
  f_obs(t) = f0 * c / (c + v_radial(t))
where v_radial is the emitter velocity projected toward the listener at (0, 0).
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

OUT_WAV = Path("/Volumes/T7/Technik-Ausgaben/code-only-experiments/three-doppler/doppler_audio.wav")

SR = 48000
DUR_S = 9.0
F0 = 560.0       # Base acoustic siren pitch (Hz)
C_SOUND = 9.0 * 0.34   # Matches exact GLSL shader wave speed (3.06 units/s)
V_EMITTER = 1.65       # Subsonic (~Mach 0.54)
Y_OFFSET = 1.85        # Perpendicular pass-by distance from listener


def emitter_x(t: float) -> float:
    return (t - DUR_S * 0.5) * V_EMITTER


def main():
    OUT_WAV.parent.mkdir(parents=True, exist_ok=True)
    n = int(SR * DUR_S)
    phase = 0.0
    samples = bytearray()

    for i in range(n):
        t = i / SR
        x = emitter_x(t)
        dist = math.hypot(x, Y_OFFSET)
        # Positive radial velocity means receding (pitch drops); negative means approaching (pitch rises)
        v_rad = V_EMITTER * (x / dist)
        f_obs = F0 * C_SOUND / (C_SOUND + v_rad)

        # Dual-harmonic soft siren tone + subtle air-rush pass-by noise
        phase += 2.0 * math.pi * f_obs / SR
        siren = 0.62 * math.sin(phase) + 0.22 * math.sin(2.0 * phase) + 0.08 * math.sin(3.0 * phase)

        # Subtle warble modulation so it sounds alive and unmistakably like a siren
        lfo = 0.90 + 0.10 * math.sin(2.0 * math.pi * 2.2 * t)
        # Realistic inverse-distance attenuation + smooth fade-in/out
        att = min(1.0, 2.2 / max(1.4, dist))
        env = min(1.0, t / 0.45) * min(1.0, (DUR_S - t) / 0.6)
        val = siren * lfo * att * env * 0.68
        s16 = max(-32767, min(32767, int(val * 32767)))
        samples.extend(struct.pack("<h", s16))

    with wave.open(str(OUT_WAV), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(samples))
    print(f"DOPPLER_AUDIO_DONE: {OUT_WAV} ({DUR_S:.1f}s)")


if __name__ == "__main__":
    main()
