import React from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import captionsData from '../../produktion/stahlschiff-pilot/audio/captions.json';

export const STAHLSCHIFF_FPS = 30;
export const STAHLSCHIFF_DURATION_S = 69.5;
export const STAHLSCHIFF_TOTAL_FRAMES = Math.round(STAHLSCHIFF_DURATION_S * STAHLSCHIFF_FPS); // 2085

// Gemeinsame framebasierte Zeitleiste (exakt auf captions.json synchronisiert)
export const EVENTS_S = {
  s01a_drop: 0.0,
  s01b_harbor: 3.30,
  s02_density: 8.85,
  s02_melt: 13.15,
  s03_morph: 19.10,
  s04_tank: 28.00,
  s04_split: 36.85,
  s05_xray: 42.50,
  s06_crane: 49.30,
  s07_leak: 56.10,
  s08_payoff: 62.10,
  end: STAHLSCHIFF_DURATION_S,
} as const;

type WordItem = {text: string; startMs: number; endMs: number};
const RAW_WORDS: WordItem[] = (Array.isArray(captionsData)
  ? captionsData
  : (captionsData as {captions?: WordItem[]; words?: WordItem[]}).captions ?? []
).filter((w) => w.text && w.text.trim().length > 0);

// Gruppiere in knackige 3-Wort-Phrasen für Spare-Thought-artigen Fokus-Untertitel
type Phrase = {words: WordItem[]; startMs: number; endMs: number};
const PHRASES: Phrase[] = (() => {
  const out: Phrase[] = [];
  let cur: WordItem[] = [];
  for (const w of RAW_WORDS) {
    cur.push(w);
    const t = w.text.trim();
    if (cur.length >= 3 || /[.?!,:–]$/.test(t)) {
      out.push({words: cur, startMs: cur[0].startMs, endMs: cur[cur.length - 1].endMs});
      cur = [];
    }
  }
  if (cur.length) out.push({words: cur, startMs: cur[0].startMs, endMs: cur[cur.length - 1].endMs});
  return out;
})();

const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
const prog = (t: number, t0: number, t1: number) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
const easeOut = (u: number) => 1 - Math.pow(1 - clamp01(u), 3);
const easeInOut = (u: number) => {
  const x = clamp01(u);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

// Hilfskomponente: Animierte Wellenfläche
const WaveWater: React.FC<{yTop: number; t: number; color1: string; color2: string; amp?: number}> = ({
  yTop,
  t,
  color1,
  color2,
  amp = 14,
}) => {
  const pts: string[] = [];
  for (let x = 0; x <= 1080; x += 60) {
    const y = yTop + Math.sin(x * 0.011 + t * 3.2) * amp + Math.cos(x * 0.006 - t * 2.1) * (amp * 0.45);
    pts.push(`${x === 0 ? 'M' : 'L'} ${x} ${y.toFixed(1)}`);
  }
  const d = `${pts.join(' ')} L 1080 1920 L 0 1920 Z`;
  const dCrest = pts.join(' ');
  return (
    <g>
      <defs>
        <linearGradient id={`wg_${Math.round(yTop)}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color1} />
          <stop offset="100%" stopColor={color2} />
        </linearGradient>
      </defs>
      <path d={d} fill={`url(#wg_${Math.round(yTop)})`} />
      <path d={dCrest} fill="none" stroke="rgba(255,255,255,0.42)" strokeWidth={5} />
    </g>
  );
};

// Hilfskomponente: Containerschiff-Silhouette (wiederverwendbar in S01b, S06, S08)
const ContainerShip: React.FC<{
  cx: number;
  waterY: number;
  scale?: number;
  draftOffset?: number;
  tiltDeg?: number;
  xrayAlpha?: number;
  containersCount?: number;
  showPlimsoll?: boolean;
}> = ({
  cx,
  waterY,
  scale = 1,
  draftOffset = 0,
  tiltDeg = 0,
  xrayAlpha = 0,
  containersCount = 14,
  showPlimsoll = false,
}) => {
  const colors = ['#E85D04', '#1D6FE2', '#2A9D8F', '#D62828', '#E9C46A', '#457B9D'];
  const stacks: Array<{x: number; y: number; c: string}> = [];
  let idx = 0;
  for (let row = 0; row < 3; row++) {
    for (let col = 0; col < 6; col++) {
      if (idx >= containersCount) break;
      stacks.push({x: -210 + col * 62, y: -96 - row * 38, c: colors[(col + row * 2) % colors.length]});
      idx++;
    }
  }
  return (
    <g transform={`translate(${cx}, ${waterY + draftOffset}) rotate(${tiltDeg}) scale(${scale})`}>
      {/* Brücke / Aufbau */}
      <rect x={165} y={-215} width={78} height={155} rx={6} fill="#F1F3F5" stroke="#2B3440" strokeWidth={4} />
      <rect x={152} y={-205} width={104} height={24} rx={4} fill="#E2E6EA" stroke="#2B3440" strokeWidth={4} />
      <rect x={178} y={-198} width={52} height={11} rx={2} fill="#1B3A57" />
      <rect x={196} y={-255} width={22} height={42} rx={3} fill="#D62828" stroke="#2B3440" strokeWidth={3} />
      {/* Container-Stapel */}
      {stacks.map((b, i) => (
        <g key={i}>
          <rect x={b.x} y={b.y} width={56} height={34} rx={3} fill={b.c} stroke="#1B2430" strokeWidth={2.5} />
          <line x1={b.x + 14} y1={b.y + 4} x2={b.x + 14} y2={b.y + 30} stroke="rgba(0,0,0,0.2)" strokeWidth={2} />
          <line x1={b.x + 28} y1={b.y + 4} x2={b.x + 28} y2={b.y + 30} stroke="rgba(0,0,0,0.2)" strokeWidth={2} />
          <line x1={b.x + 42} y1={b.y + 4} x2={b.x + 42} y2={b.y + 30} stroke="rgba(0,0,0,0.2)" strokeWidth={2} />
        </g>
      ))}
      {/* Rumpf oben (dunkler Stahl) + Unterwasserschiff (Rostrot) */}
      <path
        d="M -320 -64 L 270 -64 L 255 12 L -290 12 Z"
        fill="#1E2B38"
        stroke="#0E1720"
        strokeWidth={4}
      />
      <path
        d="M -290 12 L 255 12 L 235 72 L -262 72 Z"
        fill="#B5382A"
        stroke="#0E1720"
        strokeWidth={4}
      />
      {/* Optionaler Röntgen-Blick auf die riesige Luftkammer */}
      {xrayAlpha > 0.01 && (
        <g opacity={xrayAlpha}>
          <path
            d="M -255 -48 L 155 -48 L 145 54 L -235 54 Z"
            fill="rgba(244, 162, 97, 0.34)"
            stroke="#F4A261"
            strokeWidth={4}
            strokeDasharray="10 6"
          />
          <text
            x={-50}
            y={12}
            textAnchor="middle"
            fill="#FFE8CC"
            fontSize={34}
            fontWeight={800}
            fontFamily="Helvetica Neue, Arial, sans-serif"
            letterSpacing={3}
          >
            LUFTKAMMER
          </text>
        </g>
      )}
      {/* Plimsoll-Marke */}
      {showPlimsoll && (
        <g transform="translate(-15, 10)">
          <circle cx={0} cy={0} r={16} fill="none" stroke="#FFFFFF" strokeWidth={4} />
          <line x1={-28} y1={0} x2={28} y2={0} stroke="#FFFFFF" strokeWidth={4} />
        </g>
      )}
    </g>
  );
};

// Kraftpfeil (Orange = Auftrieb F_A, Blau = Gewicht F_G)
const ForceArrow: React.FC<{
  x: number;
  y: number;
  length: number;
  dir: 'up' | 'down';
  color: string;
  label: string;
}> = ({x, y, length, dir, color, label}) => {
  const s = dir === 'down' ? 1 : -1;
  const tipY = y + s * length;
  return (
    <g>
      <line x1={x} y1={y} x2={x} y2={tipY - s * 22} stroke={color} strokeWidth={16} strokeLinecap="round" />
      <polygon
        points={`${x},${tipY} ${x - 24},${tipY - s * 32} ${x + 24},${tipY - s * 32}`}
        fill={color}
      />
      <text
        x={x}
        y={dir === 'down' ? y - 20 : y + 36}
        textAnchor="middle"
        fill={color}
        fontSize={30}
        fontWeight={800}
        fontFamily="Helvetica Neue, Arial, sans-serif"
      >
        {label}
      </text>
    </g>
  );
};

export const StahlschiffAnimatic: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const nowMs = t * 1000;

  // Aktuelle Fokus-Untertitel-Phrase (oberes/sicheres Sichtfeld – nie winzig im UI-Balken!)
  const activePhrase = PHRASES.find((p) => nowMs >= p.startMs - 80 && nowMs <= p.endMs + 140);
  const isLightScene = t >= EVENTS_S.s02_density && t < EVENTS_S.s05_xray;

  // Welcher Shot ist aktiv?
  const renderScene = () => {
    // === SHOT 1a: Stahlwürfel sinkt blitzschnell (0.0 - 3.30 s) ===
    if (t < EVENTS_S.s01b_harbor) {
      const u = prog(t, 0.25, 3.25);
      const cubeY = interpolate(u, [0, 0.18, 1], [380, 620, 1620], {...cl, easing: Easing.in(Easing.quad)});
      const splash = prog(t, 0.55, 1.15);
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <defs>
            <linearGradient id="sky1a" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1D3557" />
              <stop offset="100%" stopColor="#457B9D" />
            </linearGradient>
          </defs>
          <rect width={1080} height={680} fill="url(#sky1a)" />
          <WaveWater yTop={640} t={t} color1="#124559" color2="#06141D" amp={10} />
          {/* Spritz-Wassertropfen beim Eintauchen */}
          {splash > 0 && splash < 1 && (
            <g opacity={1 - splash}>
              {[-110, -65, -25, 30, 75, 120].map((dx, i) => (
                <circle
                  key={i}
                  cx={540 + dx * (0.6 + splash * 1.4)}
                  cy={630 - Math.sin(splash * Math.PI) * (95 + (i % 3) * 35)}
                  r={10 + (i % 2) * 6}
                  fill="#B8E0F6"
                />
              ))}
            </g>
          )}
          {/* Aufsteigende Blasen hinter dem Stahlwürfel */}
          {u > 0.18 &&
            [0, 1, 2, 3, 4, 5, 6].map((i) => (
              <circle
                key={i}
                cx={540 + Math.sin(i * 2.1 + t * 4) * 58}
                cy={cubeY - 80 - i * 85 - (t * 90) % 60}
                r={8 + (i % 3) * 5}
                fill="none"
                stroke="rgba(200,235,255,0.65)"
                strokeWidth={3}
              />
            ))}
          {/* Massiver Stahlwürfel (isometrisch angedeutet) */}
          <g transform={`translate(540, ${cubeY}) rotate(${u * 14})`}>
            <polygon points="-75,-55 75,-55 75,65 -75,65" fill="#495057" stroke="#212529" strokeWidth={5} />
            <polygon points="-75,-55 -40,-85 110,-85 75,-55" fill="#6C757D" stroke="#212529" strokeWidth={5} />
            <polygon points="75,-55 110,-85 110,35 75,65" fill="#343A40" stroke="#212529" strokeWidth={5} />
            <text x={0} y={14} textAnchor="middle" fill="#F8F9FA" fontSize={30} fontWeight={800} fontFamily="Helvetica Neue">
              STAHL
            </text>
          </g>
        </svg>
      );
    }

    // === SHOT 1b: Gigantisches Containerschiff im goldenen Hafen (3.30 - 8.85 s) ===
    if (t < EVENTS_S.s02_density) {
      const u = prog(t, EVENTS_S.s01b_harbor, EVENTS_S.s02_density);
      const shipX = lerp(420, 560, easeOut(u));
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <defs>
            <linearGradient id="harborSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#264653" />
              <stop offset="55%" stopColor="#E9C46A" />
              <stop offset="100%" stopColor="#F4A261" />
            </linearGradient>
          </defs>
          <rect width={1080} height={1120} fill="url(#harborSky)" />
          {/* Morgensonne */}
          <circle cx={820} cy={520} r={110} fill="rgba(255,244,214,0.75)" />
          {/* Hafenkräne im Hintergrund */}
          {[140, 320, 890].map((kx, i) => (
            <g key={i} opacity={0.35} transform={`translate(${kx}, 660)`}>
              <rect x={0} y={0} width={18} height={380} fill="#1D2D3A" />
              <rect x={-90} y={40} width={220} height={14} fill="#1D2D3A" />
              <line x1={9} y1={0} x2={120} y2={42} stroke="#1D2D3A" strokeWidth={5} />
            </g>
          ))}
          <ContainerShip cx={shipX} waterY={1095} scale={1.38} tiltDeg={Math.sin(t * 1.8) * 1.1} />
          <WaveWater yTop={1120} t={t} color1="#16425B" color2="#0B2030" amp={14} />
          {/* Große Zahl als visueller Maßstabs-Anker */}
          <text
            x={540}
            y={1440}
            textAnchor="middle"
            fill="#FFE8CC"
            fontSize={72}
            fontWeight={900}
            fontFamily="Helvetica Neue"
            opacity={easeOut(prog(t, 4.1, 4.9))}
          >
            200.000 TONNEN
          </text>
        </svg>
      );
    }

    // === SHOT 2: Helles Labor – Waage (7,85× schwerer) & Schmelz-Vision (8.85 - 19.10 s) ===
    if (t < EVENTS_S.s03_morph) {
      const isMelt = t >= EVENTS_S.s02_melt;
      const uScale = easeOut(prog(t, EVENTS_S.s02_density + 0.3, 11.4));
      const beamDeg = lerp(0, -19, uScale);
      const uMelt = prog(t, EVENTS_S.s02_melt, EVENTS_S.s03_morph);
      const shrink = easeInOut(prog(uMelt, 0.0, 0.42));
      const dropY = interpolate(uMelt, [0.42, 0.95], [760, 1520], {...cl, easing: Easing.in(Easing.quad)});
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#F5F3EE" />
          {!isMelt ? (
            <g transform="translate(540, 1080)">
              {/* Dreiecks-Ständer */}
              <polygon points="0,-20 -55,160 55,160" fill="#2B3440" />
              <rect x={-160} y={160} width={320} height={24} rx={8} fill="#1E252E" />
              {/* Kippender Waagebalken */}
              <g transform={`rotate(${beamDeg})`}>
                <rect x={-340} y={-14} width={680} height={28} rx={12} fill="#3C424B" />
                {/* Links: 1 m³ Stahl (7,85 t) */}
                <g transform="translate(-250, -14)">
                  <rect x={-78} y={-156} width={156} height={156} rx={10} fill="#3C424B" stroke="#1E252E" strokeWidth={6} />
                  <text x={0} y={-88} textAnchor="middle" fill="#FFFFFF" fontSize={32} fontWeight={800} fontFamily="Helvetica Neue">
                    STAHL
                  </text>
                  <text x={0} y={-42} textAnchor="middle" fill="#F4A261" fontSize={36} fontWeight={900} fontFamily="Helvetica Neue">
                    7,85 t
                  </text>
                </g>
                {/* Rechts: 1 m³ Wasser (1,0 t) */}
                <g transform="translate(250, -14)">
                  <rect x={-78} y={-156} width={156} height={156} rx={10} fill="#1D6FE2" stroke="#104494" strokeWidth={6} />
                  <text x={0} y={-88} textAnchor="middle" fill="#FFFFFF" fontSize={30} fontWeight={800} fontFamily="Helvetica Neue">
                    WASSER
                  </text>
                  <text x={0} y={-42} textAnchor="middle" fill="#D8ECFF" fontSize={36} fontWeight={900} fontFamily="Helvetica Neue">
                    1,0 t
                  </text>
                </g>
              </g>
              <text x={0} y={295} textAnchor="middle" fill="#1E252E" fontSize={54} fontWeight={900} fontFamily="Helvetica Neue">
                FAST 8× SCHWERER
              </text>
            </g>
          ) : (
            <g>
              {/* Schmelz-Vision: Schiff -> kompakter Klotz -> sinkt ab */}
              <WaveWater yTop={980} t={t} color1="#277DA1" color2="#12384C" amp={10} />
              <g transform={`translate(540, ${dropY})`}>
                <rect
                  x={lerp(-280, -95, shrink)}
                  y={lerp(-70, -95, shrink)}
                  width={lerp(560, 190, shrink)}
                  height={lerp(130, 190, shrink)}
                  rx={lerp(18, 12, shrink)}
                  fill={shrink > 0.35 ? '#495057' : '#B5382A'}
                  stroke="#1E252E"
                  strokeWidth={6}
                />
                <text x={0} y={10} textAnchor="middle" fill="#FFFFFF" fontSize={28} fontWeight={800} fontFamily="Helvetica Neue">
                  {shrink > 0.5 ? 'STAHL' : 'SCHMELZEN'}
                </text>
              </g>
            </g>
          )}
        </svg>
      );
    }

    // === SHOT 3: Form-Verwandlung – Stahlblock wird zur hohlen Schale & schwimmt! (19.10 - 28.00 s) ===
    if (t < EVENTS_S.s04_tank) {
      const uMorph = easeInOut(prog(t, EVENTS_S.s03_morph + 0.4, 24.4));
      const uFloat = easeOut(prog(t, 24.2, 27.2));
      const halfW = lerp(110, 310, uMorph);
      const wallThick = lerp(110, 26, uMorph);
      const yPos = lerp(840, 1070 + Math.sin(t * 3.0) * 10, uFloat);
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#F5F3EE" />
          <WaveWater yTop={1100} t={t} color1="#277DA1" color2="#12384C" amp={11} />
          <g transform={`translate(540, ${yPos})`}>
            {/* Warme eingeschlossene Luft im Inneren der Schale */}
            {uMorph > 0.25 && (
              <rect
                x={-(halfW - wallThick)}
                y={-95}
                width={(halfW - wallThick) * 2}
                height={180 - wallThick}
                fill="rgba(244, 162, 97, 0.38)"
                opacity={clamp01((uMorph - 0.25) / 0.5)}
              />
            )}
            {/* U-förmige Stahlschale (morphing aus massivem Block) */}
            <path
              d={`M ${-halfW} -105 L ${-halfW + wallThick} -105 L ${-halfW + wallThick} ${85 - wallThick} L ${halfW - wallThick} ${85 - wallThick} L ${halfW - wallThick} -105 L ${halfW} -105 L ${halfW} 85 L ${-halfW} 85 Z`}
              fill="#3C424B"
              stroke="#1A1F26"
              strokeWidth={6}
            />
            {uMorph > 0.55 && (
              <text
                x={0}
                y={-4}
                textAnchor="middle"
                fill="#C85A00"
                fontSize={36}
                fontWeight={900}
                fontFamily="Helvetica Neue"
                opacity={clamp01((uMorph - 0.55) / 0.35)}
              >
                LUFT IM INNEREN
              </text>
            )}
          </g>
          <text x={540} y={560} textAnchor="middle" fill="#1E252E" fontSize={50} fontWeight={900} fontFamily="Helvetica Neue">
            GLEICHES GEWICHT · NEUE FORM
          </text>
        </svg>
      );
    }

    // === SHOT 4: Archimedisches Prinzip – Überlauftank & Split-Vergleich (28.00 - 42.50 s) ===
    if (t < EVENTS_S.s05_xray) {
      const isSplit = t >= EVENTS_S.s04_split;
      const uDip = easeInOut(prog(t, EVENTS_S.s04_tank + 0.6, 35.0));
      const uSplit = easeOut(prog(t, EVENTS_S.s04_split + 0.2, 41.0));
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#F2F4F8" />
          {!isSplit ? (
            <g>
              {/* Großer transparenter Überlauftank links */}
              <rect x={120} y={760} width={540} height={620} fill="#DCEEFB" stroke="#2B3440" strokeWidth={7} />
              <rect
                x={124}
                y={930 - uDip * 35}
                width={532}
                height={446 + uDip * 35}
                fill="#277DA1"
                opacity={0.78}
              />
              {/* Überlaufrohr nach rechts in den Messbecher */}
              <path d="M 660 935 L 770 935 L 770 1010" fill="none" stroke="#2B3440" strokeWidth={18} strokeLinecap="round" />
              {uDip > 0.15 && (
                <rect x={762} y={1000} width={16} height={370 - uDip * 210} fill="#277DA1" opacity={0.85} />
              )}
              {/* Messbecher rechts (fängt verdrängtes Wasser auf) */}
              <rect x={700} y={1100} width={250} height={280} fill="#E9F2FA" stroke="#2B3440" strokeWidth={6} />
              <rect x={704} y={1376 - uDip * 210} width={242} height={uDip * 210} fill="#1D6FE2" opacity={0.85} />
              <text x={825} y={1440} textAnchor="middle" fill="#1D6FE2" fontSize={30} fontWeight={800} fontFamily="Helvetica Neue">
                VERDRÄNGT
              </text>
              {/* Eintauchende Schale */}
              <g transform={`translate(390, ${800 + uDip * 165})`}>
                <path d="M -140 -60 L -115 -60 L -115 45 L 115 45 L 115 -60 L 140 -60 L 140 70 L -140 70 Z" fill="#3C424B" />
              </g>
              {/* Oranger Auftriebspfeil wächst mit verdrängtem Wasser */}
              {uDip > 0.1 && (
                <ForceArrow
                  x={390}
                  y={1280}
                  length={80 + uDip * 180}
                  dir="up"
                  color="#E85D04"
                  label="AUFTRIEB"
                />
              )}
            </g>
          ) : (
            <g>
              {/* Split-Vergleich: Links massiver Würfel sinkt vs. Rechts hohle Schale schwimmt */}
              <line x1={540} y1={520} x2={540} y2={1560} stroke="#CBD2D9" strokeWidth={4} strokeDasharray="12 10" />
              {/* Links: Tank 1 */}
              <rect x={70} y={760} width={410} height={680} fill="#E4F1FA" stroke="#2B3440" strokeWidth={6} />
              <rect x={74} y={960 - uSplit * 18} width={402} height={476 + uSplit * 18} fill="#277DA1" opacity={0.75} />
              <rect x={215} y={lerp(880, 1290, uSplit)} width={120} height={120} rx={8} fill="#3C424B" />
              <ForceArrow x={275} y={1485} length={75} dir="up" color="#E85D04" label="WENIG AUFTRIEB" />
              <text x={275} y={690} textAnchor="middle" fill="#D62828" fontSize={36} fontWeight={900} fontFamily="Helvetica Neue">
                MASSIV → SINKT
              </text>
              {/* Rechts: Tank 2 */}
              <rect x={600} y={760} width={410} height={680} fill="#E4F1FA" stroke="#2B3440" strokeWidth={6} />
              <rect x={604} y={960 - uSplit * 95} width={402} height={476 + uSplit * 95} fill="#277DA1" opacity={0.75} />
              <g transform={`translate(805, ${lerp(850, 960, uSplit)})`}>
                <rect x={-115} y={-40} width={230} height={95} fill="rgba(244,162,97,0.38)" />
                <path d="M -135 -50 L -112 -50 L -112 52 L 112 52 L 112 -50 L 135 -50 L 135 72 L -135 72 Z" fill="#3C424B" />
              </g>
              <ForceArrow x={805} y={1485} length={210} dir="up" color="#E85D04" label="STARKER AUFTRIEB" />
              <text x={805} y={690} textAnchor="middle" fill="#2A9D8F" fontSize={36} fontWeight={900} fontFamily="Helvetica Neue">
                HOHL → SCHWIMMT
              </text>
            </g>
          )}
        </svg>
      );
    }

    // === SHOT 5: Röntgen-Querschnitt im Riesenschiff (42.50 - 49.30 s) ===
    if (t < EVENTS_S.s06_crane) {
      const u = easeOut(prog(t, EVENTS_S.s05_xray, EVENTS_S.s05_xray + 2.2));
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#0F1D2B" />
          <WaveWater yTop={1040} t={t} color1="#1B4965" color2="#081622" amp={12} />
          <ContainerShip cx={540} waterY={1025} scale={1.42} xrayAlpha={u} showPlimsoll />
          {/* Ausgeglichene Kräfte F_G = F_A */}
          <ForceArrow x={360} y={610} length={185} dir="down" color="#4EA8DE" label="GEWICHT" />
          <ForceArrow x={720} y={1460} length={185} dir="up" color="#E85D04" label="AUFTRIEB" />
        </svg>
      );
    }

    // === SHOT 6: Kran-Beladung, tieferer Tiefgang & Plimsoll-Marke (49.30 - 56.10 s) ===
    if (t < EVENTS_S.s07_leak) {
      const uLoad = easeInOut(prog(t, EVENTS_S.s06_crane + 0.4, 54.4));
      const draft = uLoad * 52;
      const forceLen = 145 + uLoad * 105;
      const craneY = lerp(520, 775, clamp01(uLoad * 1.4));
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#132638" />
          {/* Hafenkran-Ausleger oben */}
          <rect x={0} y={420} width={780} height={24} fill="#E9C46A" />
          <line x1={525} y1={444} x2={525} y2={craneY} stroke="#CBD2D9" strokeWidth={5} />
          {uLoad < 0.72 && <rect x={470} y={craneY} width={110} height={58} rx={4} fill="#E85D04" stroke="#111" strokeWidth={3} />}
          <ContainerShip
            cx={540}
            waterY={1010}
            scale={1.45}
            draftOffset={draft}
            containersCount={Math.round(6 + uLoad * 12)}
            showPlimsoll
          />
          <WaveWater yTop={1040} t={t} color1="#1D5C7A" color2="#091C2B" amp={11} />
          <ForceArrow x={240} y={560} length={forceLen} dir="down" color="#4EA8DE" label="MEHR GEWICHT" />
          <ForceArrow x={760} y={1500} length={forceLen} dir="up" color="#E85D04" label="MEHR AUFTRIEB" />
        </svg>
      );
    }

    // === SHOT 7: Dramatisches Leck – Wasser verdrängt Luft (56.10 - 62.10 s) ===
    if (t < EVENTS_S.s08_payoff) {
      const uLeak = easeInOut(prog(t, EVENTS_S.s07_leak + 0.3, 61.5));
      return (
        <svg viewBox="0 0 1080 1920" width="100%" height="100%">
          <rect width={1080} height={1920} fill="#091119" />
          <WaveWater yTop={1020} t={t} color1="#163F59" color2="#050C12" amp={13} />
          <ContainerShip
            cx={540}
            waterY={1010}
            scale={1.42}
            draftOffset={uLeak * 125}
            tiltDeg={-uLeak * 14}
            xrayAlpha={1 - uLeak * 0.65}
          />
          {/* Roter Riss & einströmendes Wasser */}
          <g transform={`translate(350, ${1085 + uLeak * 90})`}>
            <path d="M -20 -25 L 8 -4 L -12 16 L 18 35" fill="none" stroke="#E63946" strokeWidth={9} strokeLinecap="round" />
            <circle cx={45} cy={-10} r={16 + uLeak * 30} fill="rgba(29,111,226,0.55)" />
          </g>
          <ForceArrow x={340} y={580} length={245} dir="down" color="#E63946" label="DICHTE STEIGT" />
          <ForceArrow x={740} y={1490} length={Math.max(60, 210 - uLeak * 140)} dir="up" color="#E85D04" label="AUFTRIEB SINKT" />
        </svg>
      );
    }

    // === SHOT 8: Hafen-Payoff & Aha-Schluss (62.10 - 69.50 s) ===
    const uEnd = prog(t, EVENTS_S.s08_payoff, EVENTS_S.end);
    const xrayPulse = Math.sin(clamp01(prog(t, 65.2, 68.5)) * Math.PI) * 0.9;
    return (
      <svg viewBox="0 0 1080 1920" width="100%" height="100%">
        <defs>
          <linearGradient id="payoffSky" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1D3557" />
            <stop offset="55%" stopColor="#E9C46A" />
            <stop offset="100%" stopColor="#F4A261" />
          </linearGradient>
        </defs>
        <rect width={1080} height={1140} fill="url(#payoffSky)" />
        <circle cx={810} cy={520} r={115} fill="rgba(255,244,214,0.8)" />
        <ContainerShip
          cx={lerp(510, 600, easeOut(uEnd))}
          waterY={1100}
          scale={lerp(1.4, 1.24, easeOut(uEnd))}
          tiltDeg={Math.sin(t * 1.6) * 1.0}
          xrayAlpha={xrayPulse}
        />
        <WaveWater yTop={1125} t={t} color1="#16425B" color2="#0B2030" amp={14} />
      </svg>
    );
  };

  return (
    <AbsoluteFill style={{backgroundColor: '#0B1926', fontFamily: 'Helvetica Neue, Arial, sans-serif'}}>
      {renderScene()}

      {/* Dezente Animatic-Kennzeichnung ganz oben links */}
      <div
        style={{
          position: 'absolute',
          top: 56,
          left: 48,
          padding: '8px 16px',
          borderRadius: 999,
          backgroundColor: isLightScene ? 'rgba(18,24,34,0.12)' : 'rgba(255,255,255,0.12)',
          color: isLightScene ? '#1E252E' : '#F1F5F9',
          fontSize: 22,
          fontWeight: 700,
          letterSpacing: 1.2,
        }}
      >
        WISONAUT · ANIMATIC
      </div>

      {/* Große, klar lesbare Fokus-Untertitel im oberen sicheren Blickfeld (wie Spare Thought Studios) */}
      {activePhrase && (
        <div
          style={{
            position: 'absolute',
            top: 235,
            left: 72,
            right: 72,
            display: 'flex',
            flexWrap: 'wrap',
            justifyContent: 'center',
            gap: '10px 14px',
            textAlign: 'center',
          }}
        >
          {activePhrase.words.map((w, i) => {
            const isNow = nowMs >= w.startMs - 40 && nowMs <= w.endMs + 40;
            return (
              <span
                key={i}
                style={{
                  fontSize: 60,
                  fontWeight: 900,
                  lineHeight: 1.15,
                  padding: isNow ? '4px 14px' : '4px 2px',
                  borderRadius: 12,
                  backgroundColor: isNow ? '#E85D04' : 'transparent',
                  color: isNow ? '#FFFFFF' : isLightScene ? '#141B24' : '#FFFFFF',
                  textShadow:
                    isNow || isLightScene ? 'none' : '0 4px 18px rgba(0,0,0,0.65), 0 1px 4px rgba(0,0,0,0.85)',
                }}
              >
                {w.text.trim()}
              </span>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};
