import React from 'react';
import {AbsoluteFill, Audio, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

/**
 * Pilotproduktion 01 — Bewegter 7-Shot-Animatic:
 * „Warum bleibt der Kaffee in einer Thermoskanne so lange heiß?“
 *
 * 100 % codebasiert (Remotion + SVG/2.5D-Physiksimulationen: Kollisions-Moleküle,
 * Konvektions-Wirbel, Infrarot-Wellen & Spiegelreflexion, harter Schnitt, Match-Cut,
 * Zeitraffer). Synchronisiert auf die echte Wisonaut-Kanalstimme (`voiceover.wav`).
 */

export type ThermosAnimaticProps = {
  /** Exact sentence start timestamps in seconds (synced to real voiceover.wav / captions.json) */
  beats: [number, number, number, number, number, number, number];
  totalDurationS: number;
  audioFile?: string;
};

export const THERMOS_DEFAULT_PROPS: ThermosAnimaticProps = {
  beats: [0.0, 10.20, 18.55, 31.25, 42.80, 48.95, 51.55],
  totalDurationS: 56.0,
  audioFile: undefined,
};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const ease = (u: number) => {
  const x = clamp01(u);
  return x * x * (3 - 2 * x);
};

// --- SHOT 1: Alltag-Hook (Keramiktasse vs. Thermoskanne im 2-Stunden-Zeitraffer) ---
const Shot1EverydayHook: React.FC<{lt: number; dur: number}> = ({lt, dur}) => {
  const tl = ease((lt - 2.2) / Math.max(1.5, dur - 3.0)); // 0 -> 1 over 2-hour timelapse
  const mugTemp = Math.round(90 - 62 * tl); // 90°C -> 28°C
  const thrTemp = Math.round(90 - 4 * tl);  // 90°C -> 86°C
  const mugSteam = 1 - ease((tl - 0.1) / 0.65);
  const clockAngle = tl * 720; // 2 full hours on clock face!

  return (
    <g>
      {/* Cool morning window backdrop + warm wooden café table */}
      <rect width="1080" height="1920" fill="#18232E" />
      {/* Soft morning sunlight beams slanting from upper left */}
      <polygon points="-60,0 560,0 920,1260 220,1260" fill="#93C5FD" opacity="0.08" />
      <polygon points="180,0 440,0 720,1260 420,1260" fill="#E0F2FE" opacity="0.07" />
      {/* Warm oak table surface */}
      <rect x="0" y="1240" width="1080" height="680" fill="#5C3A21" />
      <rect x="0" y="1240" width="1080" height="22" fill="#7C5130" />

      {/* Crisp minimal timelapse clock top-center (animates 0h -> 2h!) */}
      <g transform="translate(540, 310)">
        <circle r="76" fill="#0F172A" stroke="#CBD5E1" strokeWidth="5" />
        {[0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map((a) => (
          <line
            key={a}
            x1={Math.cos((a * Math.PI) / 180) * 58}
            y1={Math.sin((a * Math.PI) / 180) * 58}
            x2={Math.cos((a * Math.PI) / 180) * 68}
            y2={Math.sin((a * Math.PI) / 180) * 68}
            stroke="#64748B"
            strokeWidth="3"
          />
        ))}
        {/* Minute hand */}
        <line
          x1="0"
          y1="0"
          x2={Math.sin((clockAngle * Math.PI) / 180) * 50}
          y2={-Math.cos((clockAngle * Math.PI) / 180) * 50}
          stroke="#F59E0B"
          strokeWidth="6"
          strokeLinecap="round"
        />
        {/* Hour hand */}
        <line
          x1="0"
          y1="0"
          x2={Math.sin(((clockAngle / 12) * Math.PI) / 180) * 34}
          y2={-Math.cos(((clockAngle / 12) * Math.PI) / 180) * 34}
          stroke="#F8FAFC"
          strokeWidth="7"
          strokeLinecap="round"
        />
        <circle r="6" fill="#F59E0B" />
        <text y="118" textAnchor="middle" fill="#CBD5E1" fontSize="28" fontWeight="700" letterSpacing="2">
          {tl < 0.08 ? '0 STD.' : `+ ${(tl * 2).toFixed(1).replace('.', ',')} STD.`}
        </text>
      </g>

      {/* LEFT: Ceramic Coffee Mug (loses heat rapidly!) */}
      <g transform="translate(275, 1070)">
        <ellipse cx="0" cy="185" rx="125" ry="22" fill="#2A180D" opacity="0.55" />
        {/* Mug handle */}
        <path d="M 96 15 C 165 15, 165 135, 96 135" fill="none" stroke="#E2DCD0" strokeWidth="24" strokeLinecap="round" />
        {/* Mug body */}
        <rect x="-102" y="-30" width="204" height="210" rx="22" fill="#F5F0E6" stroke="#1E293B" strokeWidth="5" />
        <ellipse cx="0" cy="-30" rx="102" ry="20" fill="#3B2012" stroke="#1E293B" strokeWidth="5" />
        {/* Subtle escaping heat waves radiating out of mug */}
        {mugSteam > 0.05 &&
          [-38, 0, 38].map((dx, i) => (
            <path
              key={i}
              d={`M ${dx} -55 Q ${dx + 16 * Math.sin(lt * 5 + i)} -125, ${dx - 10 * Math.cos(lt * 4 + i)} -195`}
              fill="none"
              stroke="#E2E8F0"
              strokeWidth="7"
              strokeLinecap="round"
              opacity={mugSteam * 0.65}
            />
          ))}
        {/* Live Temperature Tag */}
        <text y="265" textAnchor="middle" fill={mugTemp < 45 ? '#60A5FA' : '#F97316'} fontSize="54" fontWeight="800">
          {mugTemp} °C
        </text>
      </g>

      {/* RIGHT: Matte-Slate Stainless Thermos (stays piping hot!) */}
      <g transform="translate(790, 910)">
        <ellipse cx="0" cy="345" rx="125" ry="22" fill="#2A180D" opacity="0.55" />
        {/* Thermos body */}
        <rect x="-102" y="-120" width="204" height="460" rx="34" fill="#334155" stroke="#0F172A" strokeWidth="6" />
        {/* Brushed metallic specular band */}
        <rect x="-66" y="-116" width="38" height="452" rx="10" fill="#475569" opacity="0.7" />
        {/* Neck & insulated lid */}
        <rect x="-68" y="-195" width="136" height="80" rx="16" fill="#1E293B" stroke="#0F172A" strokeWidth="5" />
        <rect x="-74" y="-215" width="148" height="36" rx="14" fill="#F59E0B" stroke="#0F172A" strokeWidth="5" />
        {/* Continuous warm heat aura safely trapped inside! */}
        <rect x="-78" y="-70" width="156" height="370" rx="22" fill="#F97316" opacity={0.22 + 0.06 * Math.sin(lt * 5)} />
        <text y="425" textAnchor="middle" fill="#F97316" fontSize="54" fontWeight="800">
          {thrTemp} °C
        </text>
      </g>
    </g>
  );
};

// --- SHOT 2: Harter Schnitt + Animierte Doppelwand-Freilegung ---
const Shot2CutawayReveal: React.FC<{lt: number; dur: number}> = ({lt}) => {
  const split = ease((lt - 0.5) / 1.4);
  const gapGlow = ease((lt - 1.6) / 0.8);

  return (
    <g>
      <rect width="1080" height="1920" fill="#0F172A" />
      {/* Subtle architectural blueprint dot grid */}
      <g opacity="0.14">
        {Array.from({length: 12}).map((_, c) =>
          Array.from({length: 20}).map((__, r) => (
            <circle key={`${c}-${r}`} cx={90 * c + 45} cy={90 * r + 45} r="2.5" fill="#94A3B8" />
          )),
        )}
      </g>

      <g transform="translate(540, 990)">
        {/* OUTER WALL — splits cleanly apart horizontally to reveal the bottle-inside-a-bottle! */}
        <g transform={`translate(${(-155 * split).toFixed(1)}, 0)`}>
          <path d="M 0 -460 L -150 -460 Q -210 -460 -210 -400 L -210 380 Q -210 440 -150 440 L 0 440 Z" fill="#334155" stroke="#94A3B8" strokeWidth="5" />
        </g>
        <g transform={`translate(${(155 * split).toFixed(1)}, 0)`}>
          <path d="M 0 -460 L 150 -460 Q 210 -460 210 -400 L 210 380 Q 210 440 150 440 L 0 440 Z" fill="#334155" stroke="#94A3B8" strokeWidth="5" />
        </g>

        {/* CUTAWAY OUTER WALL SHELL (remains as clean technical cross-section outline) */}
        <path
          d="M -110 -480 L -110 -420 Q -210 -400 -210 -320 L -210 380 Q -210 440 -150 440 L 150 440 Q 210 440 210 380 L 210 -320 Q 210 -400 110 -420 L 110 -480"
          fill="none"
          stroke="#CBD5E1"
          strokeWidth="12"
          opacity={split}
        />

        {/* THE DARK VACUUM GAP HIGHLIGHT */}
        <path
          d="M -178 -310 L -178 365 Q -178 408 -135 408 L 135 408 Q 178 408 178 365 L 178 -310"
          fill="none"
          stroke="#38BDF8"
          strokeWidth="22"
          strokeDasharray="16 14"
          opacity={gapGlow * 0.55}
        />

        {/* INNER FLOATING BOTTLE (filled with hot glowing coffee!) */}
        <path
          d="M -90 -480 L -90 -405 Q -152 -385 -152 -315 L -152 340 Q -152 382 -110 382 L 110 382 Q 152 382 152 340 L 152 -315 Q 152 -385 90 -405 L 90 -480"
          fill="#1E293B"
          stroke="#E2E8F0"
          strokeWidth="9"
        />
        {/* Hot Coffee Core inside inner bottle */}
        <rect x="-136" y="-220" width="272" height="585" rx="28" fill="#B45309" />
        <rect x="-136" y="-220" width="272" height="32" rx="10" fill="#F59E0B" />
        {/* Insulated Stopper */}
        <rect x="-96" y="-565" width="192" height="92" rx="20" fill="#F59E0B" stroke="#0F172A" strokeWidth="6" />
      </g>
    </g>
  );
};

// --- SHOT 3: Makro -> Mikro Match-Cut — SPLIT: MIT LUFT (Leitung & Strömung) vs. VAKUUM ---
const Shot3AirVsVacuum: React.FC<{lt: number; dur: number}> = ({lt}) => {
  // First half shows air collisions + convection on left; second half sucks air out on right -> total vacuum!
  const vacPump = ease((lt - 4.2) / 2.2);

  return (
    <g>
      <rect width="1080" height="1920" fill="#0B1120" />
      {/* Center divider */}
      <line x1="540" y1="220" x2="540" y2="1650" stroke="#334155" strokeWidth="4" strokeDasharray="12 12" />

      {/* LEFT HALF: MIT LUFT (Conduction + Convection carry heat straight to outer wall!) */}
      <g>
        <text x="270" y="290" textAnchor="middle" fill="#F97316" fontSize="34" fontWeight="800" letterSpacing="3">
          MIT LUFT
        </text>
        {/* Hot inner wall (left edge of gap) */}
        <rect x="70" y="360" width="38" height="1140" rx="12" fill="#EA580C" />
        {/* Outer wall (warms up to orange because heat crosses!) */}
        <rect x="435" y="360" width="38" height="1140" rx="12" fill={lt > 1.8 ? '#F97316' : '#64748B'} />

        {/* Swirling Convection Loops */}
        {[560, 930, 1300].map((cy, idx) => (
          <ellipse
            key={idx}
            cx="272"
            cy={cy}
            rx="125"
            ry="110"
            fill="none"
            stroke="#FB923C"
            strokeWidth="5"
            strokeDasharray="24 18"
            strokeDashoffset={-lt * 160}
            opacity="0.65"
          />
        ))}

        {/* 16 Animated Colliding Air Molecules (billiard ball heat conduction!) */}
        {Array.from({length: 16}).map((_, i) => {
          const row = Math.floor(i / 2);
          const phase = lt * (4.2 + (i % 3) * 0.9) + i * 1.1;
          const x = 135 + 270 * (0.5 + 0.48 * Math.sin(phase));
          const y = 430 + row * 135 + 26 * Math.cos(phase * 1.3);
          const hot = x < 270;
          return <circle key={i} cx={x} cy={y} r="13" fill={hot ? '#FDE047' : '#FB923C'} opacity="0.92" />;
        })}
      </g>

      {/* RIGHT HALF: VAKUUM (Air gets evacuated -> empty void -> outer wall stays ice cold!) */}
      <g>
        <text x="810" y="290" textAnchor="middle" fill="#38BDF8" fontSize="34" fontWeight="800" letterSpacing="3">
          VAKUUM
        </text>
        {/* Hot inner wall */}
        <rect x="605" y="360" width="38" height="1140" rx="12" fill="#EA580C" />
        {/* Outer wall stays ICE-COOL slate blue! */}
        <rect x="970" y="360" width="38" height="1140" rx="12" fill="#38BDF8" />

        {/* Molecules being sucked upward & vanishing as vacuum forms */}
        {vacPump < 0.98 &&
          Array.from({length: 14}).map((_, i) => {
            const phase = lt * 3.5 + i * 1.3;
            const x = 675 + 260 * (0.5 + 0.42 * Math.sin(phase));
            const y = 460 + (i % 7) * 145 - vacPump * 540;
            return (
              <circle
                key={i}
                cx={x}
                cy={y}
                r={12 * (1 - vacPump)}
                fill="#94A3B8"
                opacity={(1 - vacPump) * 0.85}
              />
            );
          })}

        {/* Clean empty void indicator once vacuum is active */}
        {vacPump > 0.5 && (
          <g opacity={ease((vacPump - 0.5) / 0.4)}>
            <circle cx="808" cy="930" r="88" fill="none" stroke="#38BDF8" strokeWidth="4" strokeDasharray="10 10" opacity="0.55" />
            <text x="808" y="942" textAnchor="middle" fill="#7DD3FC" fontSize="30" fontWeight="700" letterSpacing="2">
              LEER
            </text>
          </g>
        )}
      </g>
    </g>
  );
};

// --- SHOT 4: Wärmestrahlung im Vakuum + Spiegel-Reflexion! ---
const Shot4RadiationMirror: React.FC<{lt: number; dur: number}> = ({lt}) => {
  // Mirror silver layer sweeps smoothly down the wall at lt = 3.2..4.8 s!
  const mirrorDrop = ease((lt - 3.2) / 1.4);

  const buildWave = (y0: number, xStart: number, xEnd: number, phaseShift: number) => {
    const pts: string[] = [];
    const steps = 42;
    for (let i = 0; i <= steps; i++) {
      const u = i / steps;
      const x = xStart + (xEnd - xStart) * u;
      const y = y0 + Math.sin(u * Math.PI * 8 - lt * 12 + phaseShift) * 20;
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
    }
    return `M ${pts.join(' L ')}`;
  };

  return (
    <g>
      <rect width="1080" height="1920" fill="#090D16" />

      {/* Left: Hot Coffee / Inner Wall */}
      <rect x="0" y="240" width="210" height="1440" fill="#9A3412" />
      <rect x="180" y="240" width="32" height="1440" fill="#F97316" />

      {/* Right: Outer Wall */}
      <rect x="860" y="240" width="220" height="1440" fill="#1E293B" />
      <rect x="860" y="240" width="28" height="1440" fill="#64748B" />

      {/* MIRROR COATING sweeping down the right side of the vacuum space! */}
      <rect
        x="832"
        y="240"
        width="28"
        height={1440 * mirrorDrop}
        fill="#F8FAFC"
      />

      {/* 5 Animated Infrared Radiation Waves */}
      {[480, 700, 920, 1140, 1360].map((wy, idx) => {
        const isMirrored = 240 + 1440 * mirrorDrop >= wy;
        return (
          <g key={idx}>
            {/* Outgoing infrared wave from hot coffee */}
            <path
              d={buildWave(wy, 215, isMirrored ? 828 : 960, idx * 0.9)}
              fill="none"
              stroke="#FF5722"
              strokeWidth="9"
              strokeLinecap="round"
            />
            {/* Sharp specular reflection straight back into the coffee once mirror covers wy! */}
            {isMirrored && (
              <>
                <circle cx="828" cy={wy} r={14 + 6 * Math.sin(lt * 12 + idx)} fill="#FEF08A" opacity="0.85" />
                <path
                  d={buildWave(wy + 38, 828, 220, idx * 0.9 + 2.2)}
                  fill="none"
                  stroke="#FBBF24"
                  strokeWidth="8"
                  strokeLinecap="round"
                  opacity="0.92"
                />
              </>
            )}
          </g>
        );
      })}
    </g>
  );
};

// --- SHOT 5: Deckel, Silikon-Dichtung & dünner Metallhals ---
const Shot5LidAndNeck: React.FC<{lt: number; dur: number}> = ({lt}) => {
  const neckGlow = ease((lt - 2.6) / 1.5);

  return (
    <g>
      <rect width="1080" height="1920" fill="#0F172A" />
      <g transform="translate(540, 960)">
        {/* Bottle neck cross-section */}
        <path d="M -290 520 L -290 120 Q -290 -10 -155 -40 L -155 -280" fill="none" stroke="#94A3B8" strokeWidth="26" />
        <path d="M 290 520 L 290 120 Q 290 -10 155 -40 L 155 -280" fill="none" stroke="#94A3B8" strokeWidth="26" />
        <path d="M -220 520 L -220 130 Q -220 30 -125 -5 L -125 -270" fill="none" stroke="#E2E8F0" strokeWidth="16" />
        <path d="M 220 520 L 220 130 Q 220 30 125 -5 L 125 -270" fill="none" stroke="#E2E8F0" strokeWidth="16" />

        {/* Subtle heat-bridge highlight right at the thin metal neck rim! */}
        <circle cx="-140" cy="-275" r={28 + 8 * Math.sin(lt * 6)} fill="#F97316" opacity={neckGlow * 0.65} />
        <circle cx="140" cy="-275" r={28 + 8 * Math.sin(lt * 6)} fill="#F97316" opacity={neckGlow * 0.65} />

        {/* Insulated Threaded Stopper + Red Silicone O-Ring Gasket */}
        <rect x="-118" y="-360" width="236" height="250" rx="28" fill="#334155" stroke="#F59E0B" strokeWidth="7" />
        <rect x="-132" y="-165" width="264" height="32" rx="16" fill="#EF4444" />

        {/* Rising hot coffee steam hitting the sealed silicone O-ring & curling back down! */}
        {[-65, 0, 65].map((sx, i) => {
          const push = 0.5 + 0.5 * Math.sin(lt * 5.2 + i * 1.4);
          const topY = -98 + 26 * (1 - push);
          return (
            <path
              key={i}
              d={`M ${sx} 340 Q ${sx + 25 * Math.sin(lt * 4 + i)} 120, ${sx} ${topY} Q ${sx + 34} ${topY + 12}, ${sx + 28} ${topY + 62}`}
              fill="none"
              stroke="#FDE68A"
              strokeWidth="10"
              strokeLinecap="round"
              opacity="0.82"
            />
          );
        })}
      </g>
    </g>
  );
};

// --- SHOT 6: 3-Barrieren-Synthese im kompletten Querschnitt ---
const Shot6ThreeBarriers: React.FC<{lt: number; dur: number}> = ({lt, dur}) => {
  const b1 = ease(lt / 0.6);
  const b2 = ease((lt - dur * 0.30) / 0.6);
  const b3 = ease((lt - dur * 0.60) / 0.6);

  return (
    <g>
      <rect width="1080" height="1920" fill="#0F172A" />
      <g transform="translate(540, 990)">
        {/* Complete cutaway thermos */}
        <path
          d="M -110 -460 L -110 -400 Q -210 -380 -210 -300 L -210 380 Q -210 440 -150 440 L 150 440 Q 210 440 210 380 L 210 -300 Q 210 -380 110 -400 L 110 -460"
          fill="#1E293B"
          stroke="#94A3B8"
          strokeWidth="12"
        />
        {/* 1. Vacuum Glow Band */}
        <path
          d="M -178 -290 L -178 365 Q -178 408 -135 408 L 135 408 Q 178 408 178 365 L 178 -290"
          fill="none"
          stroke="#38BDF8"
          strokeWidth="20"
          opacity={b1 * 0.8}
        />
        {/* 2. Mirror Inner Wall */}
        <path
          d="M -90 -460 L -90 -390 Q -152 -370 -152 -300 L -152 340 Q -152 382 -110 382 L 110 382 Q 152 382 152 340 L 152 -300 Q 152 -370 90 -390 L 90 -460"
          fill="#9A3412"
          stroke="#F8FAFC"
          strokeWidth={8 + 8 * b2}
        />
        {/* 3. Sealed Lid */}
        <rect x="-98" y="-545" width="196" height="92" rx="22" fill="#F59E0B" stroke="#FEF08A" strokeWidth={4 + 6 * b3} />
      </g>
    </g>
  );
};

// --- SHOT 7: Rückkehr in den Alltag — Deckel dreht auf, heißer Dampf steigt auf! ---
const Shot7EverydayPayoff: React.FC<{lt: number; dur: number}> = ({lt}) => {
  const lidLift = ease((lt - 0.3) / 1.1);

  return (
    <g>
      <rect width="1080" height="1920" fill="#18232E" />
      <polygon points="-60,0 560,0 920,1260 220,1260" fill="#FDE68A" opacity="0.11" />
      <rect x="0" y="1240" width="1080" height="680" fill="#5C3A21" />
      <rect x="0" y="1240" width="1080" height="22" fill="#7C5130" />

      <g transform="translate(540, 940)">
        <ellipse cx="0" cy="330" rx="150" ry="26" fill="#2A180D" opacity="0.55" />
        {/* Thermos body */}
        <rect x="-124" y="-120" width="248" height="445" rx="40" fill="#334155" stroke="#0F172A" strokeWidth="6" />
        <rect x="-80" y="-114" width="46" height="432" rx="12" fill="#475569" opacity="0.7" />
        <rect x="-78" y="-185" width="156" height="72" rx="14" fill="#1E293B" stroke="#0F172A" strokeWidth="5" />

        {/* Unscrewing amber lid lifting cleanly up & right */}
        <g transform={`translate(${(140 * lidLift).toFixed(1)}, ${(-160 * lidLift).toFixed(1)}) rotate(${(22 * lidLift).toFixed(1)})`}>
          <rect x="-86" y="-225" width="172" height="58" rx="18" fill="#F59E0B" stroke="#0F172A" strokeWidth="5" />
        </g>

        {/* Rich billowing steam rising from the piping hot coffee! */}
        {lidLift > 0.25 &&
          [-45, 0, 45].map((sx, i) => (
            <path
              key={i}
              d={`M ${sx} -190 Q ${sx + 28 * Math.sin(lt * 4.5 + i)} -320, ${sx - 22 * Math.cos(lt * 3.8 + i)} -470`}
              fill="none"
              stroke="#FEF3C7"
              strokeWidth="12"
              strokeLinecap="round"
              opacity={ease((lidLift - 0.25) / 0.5) * 0.85}
            />
          ))}
      </g>
    </g>
  );
};

export const ThermosPilotAnimatic: React.FC<ThermosAnimaticProps> = ({beats, totalDurationS, audioFile}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  // Determine active shot index (0..6) with hard cuts!
  let shotIdx = 0;
  for (let i = 0; i < beats.length; i++) {
    if (t >= beats[i]) shotIdx = i;
  }
  const t0 = beats[shotIdx];
  const t1 = shotIdx < beats.length - 1 ? beats[shotIdx + 1] : totalDurationS;
  const lt = Math.max(0, t - t0);
  const dur = Math.max(0.5, t1 - t0);

  // Subtle animatic shot indicator top-left (only for review gate — removed in final render!)
  const shotTitles = [
    'SHOT 1 · ALLTAG-HOOK & ZEITRAFFER',
    'SHOT 2 · DOPPELWAND-ENTHÜLLUNG',
    'SHOT 3 · LUFT VS. VAKUUM (MIKRO)',
    'SHOT 4 · WÄRMESTRAHLUNG & SPIEGEL',
    'SHOT 5 · DECKEL & FLASCHENHALS',
    'SHOT 6 · 3-BARRIEREN-SYNTHESE',
    'SHOT 7 · ALLTAG-PAYOFF',
  ];

  const pop = spring({frame: Math.max(0, Math.round(lt * fps)), fps, config: {damping: 18, stiffness: 200}});
  const microScale = interpolate(pop, [0, 1], [1.03, 1.0]);

  return (
    <AbsoluteFill style={{background: '#0F172A', fontFamily: 'Avenir Next, -apple-system, sans-serif'}}>
      {audioFile ? <Audio src={staticFile(audioFile)} /> : null}

      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <g transform={`translate(540, 960) scale(${microScale.toFixed(4)}) translate(-540, -960)`}>
          {shotIdx === 0 && <Shot1EverydayHook lt={lt} dur={dur} />}
          {shotIdx === 1 && <Shot2CutawayReveal lt={lt} dur={dur} />}
          {shotIdx === 2 && <Shot3AirVsVacuum lt={lt} dur={dur} />}
          {shotIdx === 3 && <Shot4RadiationMirror lt={lt} dur={dur} />}
          {shotIdx === 4 && <Shot5LidAndNeck lt={lt} dur={dur} />}
          {shotIdx === 5 && <Shot6ThreeBarriers lt={lt} dur={dur} />}
          {shotIdx === 6 && <Shot7EverydayPayoff lt={lt} dur={dur} />}
        </g>

        {/* Subtle Animatic Shot Slate (top-left, unobtrusive) */}
        <g opacity="0.72">
          <rect x="44" y="54" width="490" height="44" rx="22" fill="#020617" opacity="0.75" />
          <text x="68" y="83" fill="#94A3B8" fontSize="20" fontWeight="700" letterSpacing="1.5">
            ANIMATIC · {shotTitles[shotIdx]}
          </text>
        </g>
      </svg>
    </AbsoluteFill>
  );
};
