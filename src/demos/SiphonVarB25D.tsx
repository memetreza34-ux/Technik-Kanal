import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

/**
 * Phase 03 – Variante B: Moderne 2.5D-/3D-Motion-Animation (Siphon / Geruchsverschluss).
 *
 * 100 % codebasierte technische Illustration mit räumlicher Tiefe, präzisen Konturen,
 * dynamischer Fluid-Wellenphysik, organischen Bézier-Gasfahnen und nahtlosem Vergleich
 * zwischen funktionierendem Wasserverschluss und ausgetrocknetem Siphon — ohne Sprechertext lesbar!
 *
 * Dauer: 11,5 s (345 Frames @ 30 fps, 1080×1920)
 */

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (u: number) => {
  const x = clamp01(u);
  return x * x * (3 - 2 * x);
};

// U-Bend Siphon geometry in clean 1080×1920 artboard coordinates:
// Left vertical leg: x = 355 (from y = 780 down to 1290)
// Bottom U-bend semicircle: center (515, 1290), radius = 160 -> right leg at x = 675
// Right rising leg: x = 675 (from y = 1290 up to 1120)
// 90° elbow right: center (775, 1120), radius = 100 -> horizontal sewer pipe y = 1020, x = 775..1080
// Pipe inner half-width = 48 px, outer half-width = 62 px (real double-walled pipe!)
// EXACT PHYSICAL WEIR LEVEL: bottom of horizontal outlet pipe = y = 1020 + 48 = 1068!
const PIPE_PATH =
  'M 355 770 L 355 1290 A 160 160 0 0 0 675 1290 L 675 1120 A 100 100 0 0 1 775 1020 L 1110 1020';

// Closed polygon representing the interior of the pipe up to any water level ySurf (physically exact!)
const buildWaterWaveRect = (ySurf: number, t: number, amp: number) => {
  const pts: string[] = [];
  for (let x = 260; x <= 780; x += 14) {
    const dy =
      Math.sin(x * 0.038 - t * 6.5) * amp +
      Math.cos(x * 0.072 + t * 4.2) * (amp * 0.45);
    pts.push(`${x.toFixed(1)},${(ySurf + dy).toFixed(1)}`);
  }
  return `M 260 1560 L ${pts.join(' L ')} L 780 1560 Z`;
};

// Sinuous animated sewer-gas ribbon path (either blocked at right meniscus OR sweeping through dry U-bend!)
const buildGasRibbon = (t: number, idx: number, dryMix: number) => {
  const phase = t * 2.4 + idx * 1.15;
  const offY = (idx - 1) * 16;

  if (dryMix < 0.05) {
    // Blocked mode: enters from right pipe (x=1080, y=1020), curls toward right meniscus (x=675, y=1065), deflects back!
    const push = 0.5 + 0.5 * Math.sin(phase);
    const tipX = 720 - 38 * push;
    const tipY = 1030 + offY * 0.65 + 10 * Math.sin(phase * 1.4);
    const c1x = 940;
    const c1y = 1020 + offY + 14 * Math.sin(phase);
    const c2x = 810;
    const c2y = 1012 - offY * 0.8 - 14 * Math.cos(phase * 1.2);
    // Curl-back loop at barrier
    const curlX = tipX + 46 + 14 * Math.cos(phase);
    const curlY = tipY - 22 + 12 * Math.sin(phase);
    return `M 1090 ${1020 + offY} C ${c1x} ${c1y}, ${c2x} ${c2y}, ${tipX} ${tipY} Q ${tipX - 18} ${tipY - 12}, ${curlX} ${curlY}`;
  }

  // Dry mode: gas sweeps straight down right leg, under the dry U-bend, and curls UP out of the sink!
  const reach = ease(dryMix);
  const w1 = 12 * Math.sin(phase);
  const w2 = 14 * Math.cos(phase * 1.3);
  const fullPts = [
    [1090, 1020 + offY],
    [820, 1020 + offY * 0.6 + w1],
    [675 + offY * 0.5, 1120 + w2],
    [675 + offY * 0.4, 1295],
    [515, 1445 - offY * 0.4 + w1],
    [355 - offY * 0.4, 1290],
    [355 + w2 * 0.6, 1020],
    [355 - w1 * 0.8, 760],
    [355 + offY * 1.6 + w2, 540],
    [355 + offY * 2.4 - w1, 370],
  ];
  // Interpolate visible prefix of the path according to reach (0 -> 1)
  const maxSeg = Math.max(2, Math.floor(reach * (fullPts.length - 1)));
  const frac = reach * (fullPts.length - 1) - maxSeg;
  const sub = fullPts.slice(0, maxSeg + 1);
  if (maxSeg < fullPts.length - 1 && frac > 0) {
    const a = fullPts[maxSeg];
    const b = fullPts[maxSeg + 1];
    sub.push([a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac]);
  }
  let d = `M ${sub[0][0].toFixed(1)} ${sub[0][1].toFixed(1)}`;
  for (let i = 1; i < sub.length - 1; i++) {
    const xc = (sub[i][0] + sub[i + 1][0]) * 0.5;
    const yc = (sub[i][1] + sub[i + 1][1]) * 0.5;
    d += ` Q ${sub[i][0].toFixed(1)} ${sub[i][1].toFixed(1)} ${xc.toFixed(1)} ${yc.toFixed(1)}`;
  }
  const last = sub[sub.length - 1];
  d += ` L ${last[0].toFixed(1)} ${last[1].toFixed(1)}`;
  return d;
};

export const SiphonVarB25D: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps; // 0 .. 11.5 s

  // --- 5-BEAT CHOREOGRAPHY ---
  // Beat 1 (0.0 - 2.3 s): Sink & flowing water (clean architectural elevation)
  // Beat 2 (2.3 - 4.2 s): Smooth vertical camera glide down + X-ray wall cutaway reveal
  // Beat 3 (4.2 - 6.6 s): Water drains through U-bend & settles cleanly at WEIR LEVEL (y = 1072)
  // Beat 4 (6.6 - 8.7 s): Sewer gas ribbons arrive from right & rebound off the water wall!
  // Beat 5 (8.7 - 11.5 s): Dry siphon contrast — water evaporates down, gas surges straight up into the sink!

  const camY =
    t < 2.2
      ? 145
      : t < 4.2
        ? interpolate(ease((t - 2.2) / 2.0), [0, 1], [145, -130])
        : t < 8.6
          ? -130
          : interpolate(ease((t - 8.6) / 1.4), [0, 1], [-130, -40]);

  const camScale =
    t < 2.2
      ? 1.06
      : t < 4.2
        ? interpolate(ease((t - 2.2) / 2.0), [0, 1], [1.06, 1.02])
        : t < 8.6
          ? interpolate(ease((t - 4.2) / 4.4), [0, 1], [1.02, 1.06])
          : interpolate(ease((t - 8.6) / 1.4), [0, 1], [1.06, 0.96]);

  // Faucet water stream active 0.15 .. 3.9 s
  const streamOn = ease((t - 0.15) / 0.35) * ease((4.1 - t) / 0.45);
  // Pipe front wall cutaway reveal (2.8 .. 4.3 s)
  const cutaway = ease((t - 2.8) / 1.4);

  // Water level ySurf:
  // While flowing (0..4.5 s): rises slightly above weir (1035), then settles cleanly to EXACT WEIR LEVEL (1072)
  // During Beat 5 (8.7..10.1 s): evaporates down to 1438 (opening air gap below center baffle at y=1130..1360!)
  const drainSettle = ease((t - 3.8) / 1.3);
  const dryEvap = ease((t - 8.7) / 1.25);
  const yWaterSurf =
    1038 + 34 * drainSettle + 365 * dryEvap;
  const waveAmp = 5.5 * (1 - 0.6 * drainSettle) * (1 - 0.7 * dryEvap) + 1.8;

  // Gas presence: blocked phase (6.2..8.7 s), dry breakthrough (9.3..11.5 s)
  const gasVis = ease((t - 6.1) / 0.5);
  const dryBreak = ease((t - 9.25) / 1.45);

  // Crisp minimal state pill (appears ONLY when proving the two contrasting states — zero permanent HUD!)
  const sealedBadgeOp = ease((t - 6.7) / 0.35) * ease((8.65 - t) / 0.3);
  const dryBadgeOp = ease((t - 9.7) / 0.35);

  const springPop = spring({frame: Math.max(0, frame - 200), fps, config: {damping: 14, stiffness: 180}});

  return (
    <AbsoluteFill style={{background: '#F4EFE6', fontFamily: 'Avenir Next, -apple-system, sans-serif'}}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <defs>
          {/* Architectural tile pattern (warm alabaster & subtle terracotta-grey grout) */}
          <pattern id="tiles" width="120" height="64" patternUnits="userSpaceOnUse">
            <rect width="120" height="64" fill="#F2ECE1" />
            <path d="M 120 0 L 0 0 0 64" fill="none" stroke="#DDD4C6" strokeWidth="2.5" />
          </pattern>

          {/* Soft 2.5D architectural drop shadow */}
          <filter id="depthShadow" x="-15%" y="-15%" width="140%" height="140%">
            <feDropShadow dx="10" dy="18" stdDeviation="16" floodColor="#1E293B" floodOpacity="0.16" />
          </filter>

          {/* Satin brass linear gradient */}
          <linearGradient id="brassGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#9A7130" />
            <stop offset="32%" stopColor="#E6C27A" />
            <stop offset="68%" stopColor="#C49545" />
            <stop offset="100%" stopColor="#7C5720" />
          </linearGradient>

          {/* Brushed pipe interior gradient */}
          <linearGradient id="pipeInner" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#1E2B38" />
            <stop offset="50%" stopColor="#314457" />
            <stop offset="100%" stopColor="#1B2632" />
          </linearGradient>

          {/* Vibrant crystal water gradient */}
          <linearGradient id="waterGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.92" />
            <stop offset="55%" stopColor="#0284C7" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#0369A1" stopOpacity="0.98" />
          </linearGradient>

          {/* Pipe interior clip mask so water stays 100 % flush inside the curved U-bend! */}
          <mask id="pipeInteriorMask">
            <rect width="1080" height="1920" fill="black" />
            <path
              d={PIPE_PATH}
              fill="none"
              stroke="white"
              strokeWidth={94}
              strokeLinecap="butt"
              strokeLinejoin="round"
            />
          </mask>
        </defs>

        {/* Subtle warm editorial background */}
        <rect width="1080" height="1920" fill="#EAE2D4" />

        {/* Transformed camera scene */}
        <g transform={`translate(540, 960) scale(${camScale.toFixed(4)}) translate(-540, ${(-960 + camY).toFixed(1)})`}>
          {/* Architectural tiled wall above vanity */}
          <rect x="-120" y="0" width="1320" height="820" fill="url(#tiles)" />
          {/* Deep architectural slate-petrol recessed cabinet zone below vanity (high contrast for brass/water!) */}
          <rect x="-120" y="820" width="1320" height="1220" fill="#18242E" />
          {/* Subtle cabinet vertical shadow line */}
          <line x1="940" y1="820" x2="940" y2="1960" stroke="#263645" strokeWidth="3" />

          {/* Warm Walnut Vanity Countertop (single crisp architectural slab with bevel highlight) */}
          <g filter="url(#depthShadow)">
            <rect x="-40" y="756" width="1160" height="68" rx="8" fill="#6B4226" />
            <rect x="-40" y="756" width="1160" height="14" rx="4" fill="#8C5A37" />
            {/* Clean circular drain collar cut into countertop */}
            <rect x="292" y="756" width="126" height="68" fill="#18242E" />
          </g>

          {/* Sculpted Ceramic Vessel Sink (2.5D layered contour + glossy highlight) */}
          <g filter="url(#depthShadow)">
            {/* Basin outer body */}
            <path
              d="M 110 568 C 110 706, 200 756, 355 756 C 510 756, 600 706, 600 568 Z"
              fill="#FAF7F2"
              stroke="#24303C"
              strokeWidth="5"
            />
            {/* Soft shading arc inside ceramic body */}
            <path
              d="M 124 580 C 134 694, 212 742, 355 742 C 460 742, 535 710, 574 630"
              fill="none"
              stroke="#E5DDD0"
              strokeWidth="12"
              strokeLinecap="round"
            />
            {/* Top rim ellipse */}
            <ellipse cx="355" cy="568" rx="245" ry="30" fill="#EFE9DF" stroke="#24303C" strokeWidth="5" />
            <ellipse cx="355" cy="570" rx="224" ry="20" fill="#DDD4C5" />
          </g>

          {/* Curved Satin-Brass Gooseneck Faucet */}
          <g filter="url(#depthShadow)">
            <path
              d="M 555 756 L 555 415 C 555 315, 355 315, 355 425 L 355 462"
              fill="none"
              stroke="#24303C"
              strokeWidth="44"
              strokeLinecap="round"
            />
            <path
              d="M 555 756 L 555 415 C 555 315, 355 315, 355 425 L 355 462"
              fill="none"
              stroke="url(#brassGrad)"
              strokeWidth="34"
              strokeLinecap="round"
            />
            {/* Faucet base escutcheon */}
            <rect x="520" y="726" width="70" height="30" rx="8" fill="url(#brassGrad)" stroke="#24303C" strokeWidth="4" />
            {/* Side handle lever */}
            <path d="M 572 678 L 642 644" stroke="#24303C" strokeWidth="18" strokeLinecap="round" />
            <path d="M 572 678 L 642 644" stroke="url(#brassGrad)" strokeWidth="11" strokeLinecap="round" />
          </g>

          {/* Animated Flowing Water Stream from Faucet into Sink */}
          {streamOn > 0.01 && (
            <g opacity={streamOn}>
              <path
                d={`M 355 468 Q ${355 + 4 * Math.sin(t * 24)} 545, 355 612`}
                fill="none"
                stroke="#38BDF8"
                strokeWidth={22 * streamOn}
                strokeLinecap="round"
              />
              <path
                d={`M 351 472 Q ${351 + 2 * Math.sin(t * 24)} 545, 351 605`}
                fill="none"
                stroke="#E0F2FE"
                strokeWidth={6 * streamOn}
                strokeLinecap="round"
              />
              {/* Animated splash rings inside basin */}
              <ellipse
                cx="355"
                cy="574"
                rx={24 + ((t * 90) % 55)}
                ry={5 + ((t * 18) % 10)}
                fill="none"
                stroke="#7DD3FC"
                strokeWidth="3.5"
                opacity={1 - (((t * 90) % 55) / 55)}
              />
            </g>
          )}

          {/* === HERO SIPHON PIPE (Double-Walled Cutaway with Exact Hydraulic Water Seal) === */}
          <g filter="url(#depthShadow)">
            {/* Outer pipe metallic contour */}
            <path d={PIPE_PATH} fill="none" stroke="#0F172A" strokeWidth={132} strokeLinejoin="round" />
            <path d={PIPE_PATH} fill="none" stroke="url(#brassGrad)" strokeWidth={122} strokeLinejoin="round" />

            {/* Cutaway interior cavity (fades in smoothly as front pipe wall opens!) */}
            <g opacity={cutaway}>
              <path d={PIPE_PATH} fill="none" stroke="url(#pipeInner)" strokeWidth={94} strokeLinejoin="round" />

              {/* Animated falling water droplets inside left tailpiece while faucet runs */}
              {streamOn > 0.02 &&
                [0, 1, 2, 3].map((k) => {
                  const dy = ((t * 480 + k * 90) % 330);
                  return (
                    <line
                      key={k}
                      x1={355 + (k % 2 === 0 ? -12 : 12)}
                      y1={775 + dy}
                      x2={355 + (k % 2 === 0 ? -12 : 12)}
                      y2={815 + dy}
                      stroke="#7DD3FC"
                      strokeWidth="9"
                      strokeLinecap="round"
                      opacity={streamOn * 0.85}
                    />
                  );
                })}

              {/* EXACT HYDRAULIC TRAPPED WATER SEAL masked cleanly inside the curved pipe! */}
              <g mask="url(#pipeInteriorMask)">
                <path d={buildWaterWaveRect(yWaterSurf, t, waveAmp)} fill="url(#waterGrad)" />
                {/* Bright crisp meniscus highlight line right at water surface */}
                <path
                  d={`M 260 ${yWaterSurf + Math.sin(-t * 6.5) * waveAmp} Q 515 ${yWaterSurf - waveAmp}, 780 ${yWaterSurf + Math.cos(t * 4.2) * waveAmp}`}
                  fill="none"
                  stroke="#BAE6FD"
                  strokeWidth="6"
                />
                {/* Subtle rising micro-bubbles inside active water */}
                {dryEvap < 0.5 &&
                  [0, 1, 2, 3, 4].map((b) => {
                    const bx = 390 + b * 62 + 12 * Math.sin(t * 3 + b);
                    const by = 1410 - ((t * 48 + b * 55) % 280);
                    return by > yWaterSurf + 14 ? (
                      <circle key={b} cx={bx} cy={by} r={5 + (b % 3) * 2} fill="#E0F2FE" opacity={0.55 * (1 - dryEvap * 2)} />
                    ) : null;
                  })}
              </g>

              {/* Subtle dashed weir reference line ONLY while settling to show physical balance */}
              <line
                x1="285"
                y1="1072"
                x2="755"
                y2="1072"
                stroke="#7DD3FC"
                strokeWidth="2.5"
                strokeDasharray="10 10"
                opacity={0.38 * ease((t - 4.4) / 0.5) * (1 - dryEvap)}
              />

              {/* Evaporation wisps rising gently when water dries out in Beat 5 */}
              {dryEvap > 0.05 && dryEvap < 0.95 && (
                <g opacity={Math.sin(dryEvap * Math.PI) * 0.75}>
                  {[330, 380, 650, 700].map((ex, i) => (
                    <path
                      key={i}
                      d={`M ${ex} ${yWaterSurf - 25} Q ${ex + 14 * Math.sin(t * 6 + i)} ${yWaterSurf - 70}, ${ex} ${yWaterSurf - 115}`}
                      fill="none"
                      stroke="#BAE6FD"
                      strokeWidth="4.5"
                      strokeLinecap="round"
                    />
                  ))}
                </g>
              )}

              {/* ORGANIC SINUOUS SEWER-GAS RIBBONS (blocked at water seal -> surges through when dry!) */}
              {gasVis > 0.01 && (
                <g opacity={gasVis}>
                  {[0, 1, 2].map((idx) => (
                    <path
                      key={idx}
                      d={buildGasRibbon(t, idx, dryBreak)}
                      fill="none"
                      stroke={dryBreak > 0.25 ? '#F59E0B' : '#A3E635'}
                      strokeWidth={idx === 1 ? 14 : 9}
                      strokeLinecap="round"
                      opacity={idx === 1 ? 0.92 : 0.65}
                    />
                  ))}
                </g>
              )}
            </g>

            {/* Closed pipe highlight sheen before cutaway opens */}
            <path
              d={PIPE_PATH}
              fill="none"
              stroke="#FFF8E7"
              strokeWidth={18}
              strokeLinejoin="round"
              opacity={(1 - cutaway) * 0.42}
            />

            {/* Wall flange collar on right */}
            <rect x="930" y="942" width="28" height="156" rx="8" fill="url(#brassGrad)" stroke="#0F172A" strokeWidth="4" />
          </g>

          {/* Minimal floating state cue (NO permanent HUD, NO clutter — appears ONLY at the two contrasting payoffs!) */}
          {sealedBadgeOp > 0.01 && (
            <g transform={`translate(515, 1595) scale(${(0.92 + 0.08 * springPop).toFixed(3)})`} opacity={sealedBadgeOp}>
              <rect x="-275" y="-36" width="550" height="72" rx="36" fill="#0F2937" stroke="#38BDF8" strokeWidth="3.5" />
              <text x="0" y="9" textAnchor="middle" fill="#E0F2FE" fontSize="26" fontWeight="800" letterSpacing="2">
                WASSERVERSCHLUSS DICHT
              </text>
            </g>
          )}
          {dryBadgeOp > 0.01 && (
            <g transform="translate(515, 1595)" opacity={dryBadgeOp}>
              <rect x="-305" y="-36" width="610" height="72" rx="36" fill="#3B1D14" stroke="#F59E0B" strokeWidth="3.5" />
              <text x="0" y="9" textAnchor="middle" fill="#FEF3C7" fontSize="26" fontWeight="800" letterSpacing="2">
                AUSGETROCKNET · GERUCH FREI
              </text>
            </g>
          )}
        </g>
      </svg>
    </AbsoluteFill>
  );
};
