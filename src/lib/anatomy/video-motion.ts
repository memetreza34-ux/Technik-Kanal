/**
 * video-motion.ts – Deterministische, framebasierte Bewegungskurven für Remotion & Wisonaut-Videos.
 *
 * Ersetzt die interaktiven requestAnimationFrame-/Pointer-Loops aus wheresryan22/anatomy
 * (MIT License, Copyright (c) 2026 Ryan; siehe THIRD_PARTY_LICENSES/ANATOMY-MIT.txt)
 * durch reine Funktionen f(frame, fps) -> Wert. Jeder Frame ist exakt reproduzierbar,
 * unabhängig von Renderreihenfolge oder Parallelisierung in Remotion.
 */

export const smoothWindow = (a: number, b: number, x: number): number => {
  if (b <= a) return x >= b ? 1 : 0;
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/**
 * Glatter physikalischer Einmal-Impuls (Attack + exponentieller Decay, kein Pop).
 */
export function evalBurstAtTime(timeS: number, triggerS: number, riseS: number, fallS: number): number {
  const age = timeS - triggerS;
  if (age <= 0) return 0;
  return smoothWindow(0, riseS, age) * Math.exp(-Math.max(0, age - riseS) / Math.max(1e-6, fallS));
}

/**
 * Deterministische exponentielle Annäherung (entspricht anatomy's follow(), aber rein funktional).
 */
export function evalFollowAtFrame(
  frame: number,
  fps: number,
  startFrame: number,
  from: number,
  to: number,
  tauSeconds = 0.14,
): number {
  const dt = Math.max(0, (frame - startFrame) / fps);
  if (dt <= 0) return from;
  const alpha = 1 - Math.exp(-dt / Math.max(1e-4, tauSeconds));
  const val = from + (to - from) * alpha;
  return Math.abs(to - val) < 1e-4 ? to : val;
}

/**
 * Deterministische gedämpfte Feder (RK-Substeps mit 240 Hz wie in anatomy/kit/react/live.tsx).
 * Liefert für jedes (frame, fps) garantiert denselben physikalischen Zustand ohne Mutable-Ref-Drift.
 */
export function evalSpringAtFrame(
  frame: number,
  fps: number,
  startFrame: number,
  from: number,
  to: number,
  stiffness = 64,
  damping = 14.2,
): number {
  const elapsed = (frame - startFrame) / fps;
  if (elapsed <= 0) return from;
  const subHz = 240;
  const totalSteps = Math.min(Math.round(elapsed * subHz), subHz * 12);
  const h = 1 / subHz;
  let at = from;
  let rate = 0;
  for (let i = 0; i < totalSteps; i++) {
    rate += (to - at) * stiffness * h - rate * damping * h;
    at += rate * h;
    if (Math.abs(to - at) < 5e-4 && Math.abs(rate) < 5e-4) {
      return to;
    }
  }
  return at;
}

/**
 * Kritisch gedämpftes Settle (wie gl.mjs settle(), aber rein framebasiert).
 */
export function evalSettleAtFrame(
  frame: number,
  fps: number,
  startFrame: number,
  from: number,
  to: number,
  seconds = 0.28,
): number {
  const w = 1 / Math.max(1e-3, seconds);
  return evalSpringAtFrame(frame, fps, startFrame, from, to, w * w, 2 * w);
}

/**
 * Gestaffelte Explosionsansicht (wie Raptor-Engine Staggered Springs) – deterministisch pro Baugruppe.
 */
export function evalStaggeredExplode(
  order: readonly string[],
  frame: number,
  fps: number,
  startFrame: number,
  {
    staggerS = 0.08,
    stiffness = 64,
    damping = 14.2,
    reverse = false,
  }: { staggerS?: number; stiffness?: number; damping?: number; reverse?: boolean } = {},
): Record<string, number> {
  const out: Record<string, number> = {};
  const list = reverse ? [...order].reverse() : order;
  list.forEach((name, idx) => {
    const pieceStart = startFrame + Math.round(idx * staggerS * fps);
    out[name] = reverse
      ? evalSpringAtFrame(frame, fps, pieceStart, 1, 0, stiffness, damping)
      : evalSpringAtFrame(frame, fps, pieceStart, 0, 1, stiffness, damping);
  });
  return out;
}

/**
 * Deterministischer Dash-Offset für fließende Signale/Strömungen (ersetzt CSS @keyframes iso-flow).
 */
export function evalFlowDashOffset(frame: number, fps: number, speedPxPerSec = 20): number {
  return -((frame / fps) * speedPxPerSec);
}
