import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {FONT} from '../short/theme';
import {Z} from '../frame/Frame';

export const TECHNIK_WELT_FRAMES = 300; // 10s @ 30fps

// Feste Welt-Palette: "Tech-Atelier" (ruhiges Schieferblau + Kupfer + klare Physik-Farben)
const W = {
  bgTop: '#0A1420',
  bgMid: '#102030',
  bgBot: '#09111B',
  grid: 'rgba(130, 185, 225, 0.06)',
  gridMajor: 'rgba(130, 185, 225, 0.12)',
  bench: '#162738',
  benchEdge: '#27415A',
  metalLight: '#8BA2B8',
  metalMid: '#4A6075',
  metalDark: '#233242',
  copper: '#D98245',
  copperDark: '#8F4C20',
  north: '#FF5449',
  south: '#3898FF',
  p1: '#4DE1FF', // L1 Cyan
  p2: '#FFC857', // L2 Gold
  p3: '#FF6B6B', // L3 Koralle
  text: '#F2F7FA',
  muted: '#9AB3C7',
};

/** Technisches Millimeter-Raster + ruhige Studio-Vignette */
const TechAtelierBackdrop: React.FC = () => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(circle at 50% 44%, ${W.bgMid} 0%, ${W.bgTop} 58%, ${W.bgBot} 100%)`,
    }}
  >
    {/* Feines Raster */}
    <AbsoluteFill
      style={{
        backgroundImage: `
          linear-gradient(to right, ${W.grid} 1px, transparent 1px),
          linear-gradient(to bottom, ${W.grid} 1px, transparent 1px),
          linear-gradient(to right, ${W.gridMajor} 1px, transparent 1px),
          linear-gradient(to bottom, ${W.gridMajor} 1px, transparent 1px)
        `,
        backgroundSize: '36px 36px, 36px 36px, 180px 180px, 180px 180px',
      }}
    />
    {/* Dezente Werkbank-Plattform unten */}
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 0,
        height: 390,
        background: `linear-gradient(180deg, ${W.bench} 0%, #0A131D 100%)`,
        borderTop: `3px solid ${W.benchEdge}`,
        boxShadow: '0 -24px 60px rgba(0,0,0,0.45)',
      }}
    />
  </AbsoluteFill>
);

/** Live 3-Phasen-Oszilloskop (zeigt zeitversetzte Wechselströme in Echtzeit) */
const PhaseScope: React.FC<{frame: number; opacity: number}> = ({frame, opacity}) => {
  const phases = [
    {label: 'L1', color: W.p1, offset: 0},
    {label: 'L2', color: W.p2, offset: (2 * Math.PI) / 3},
    {label: 'L3', color: W.p3, offset: (4 * Math.PI) / 3},
  ];

  const width = 820;
  const height = 150;
  const midY = height / 2;

  const buildWave = (offset: number) => {
    const pts: string[] = [];
    for (let x = 0; x <= width; x += 12) {
      const t = x / 115 - frame * 0.11;
      const y = midY - Math.sin(t - offset) * 46;
      pts.push(`${x === 0 ? 'M' : 'L'} ${x} ${y.toFixed(1)}`);
    }
    return pts.join(' ');
  };

  return (
    <div
      style={{
        position: 'absolute',
        top: 295,
        left: 130,
        width: 820,
        opacity,
      }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 10,
          fontFamily: FONT,
          fontSize: 22,
          fontWeight: 700,
          color: W.muted,
          letterSpacing: '0.06em',
        }}
      >
        <span>3-PHASEN-WECHSELSTROM</span>
        <div style={{display: 'flex', gap: 18}}>
          {phases.map((p) => (
            <span key={p.label} style={{color: p.color}}>
              ● {p.label}
            </span>
          ))}
        </div>
      </div>

      <div
        style={{
          background: 'rgba(8, 17, 27, 0.72)',
          border: `2px solid ${W.benchEdge}`,
          borderRadius: 18,
          padding: '10px 0',
          boxShadow: '0 14px 35px rgba(0,0,0,0.35)',
        }}
      >
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
          <line x1={0} y1={midY} x2={width} y2={midY} stroke="rgba(255,255,255,0.12)" strokeWidth={1.5} strokeDasharray="6 6" />
          {phases.map((p) => (
            <path
              key={p.label}
              d={buildWave(p.offset)}
              fill="none"
              stroke={p.color}
              strokeWidth={4.5}
              strokeLinecap="round"
            />
          ))}
        </svg>
      </div>
    </div>
  );
};

/** Magazin-Callout ohne klobigen Kasten (wie in BILDWELT-LANGVIDEO.md) */
const Callout: React.FC<{
  x: number;
  y: number;
  tx: number;
  ty: number;
  title: string;
  sub: string;
  color: string;
  progress: number;
  alignRight?: boolean;
}> = ({x, y, tx, ty, title, sub, color, progress, alignRight = false}) => {
  if (progress <= 0.02) return null;
  return (
    <g opacity={progress}>
      <circle cx={x} cy={y} r={9} fill={W.bgTop} stroke={color} strokeWidth={4} />
      <polyline
        points={`${x},${y} ${(x + tx) / 2},${ty} ${tx},${ty}`}
        fill="none"
        stroke={color}
        strokeWidth={3}
      />
      <text
        x={alignRight ? tx - 14 : tx + 14}
        y={ty - 8}
        textAnchor={alignRight ? 'end' : 'start'}
        fill={W.text}
        fontFamily={FONT}
        fontSize={28}
        fontWeight={800}
      >
        {title}
      </text>
      <text
        x={alignRight ? tx - 14 : tx + 14}
        y={ty + 24}
        textAnchor={alignRight ? 'end' : 'start'}
        fill={W.muted}
        fontFamily={FONT}
        fontSize={20}
        fontWeight={600}
      >
        {sub}
      </text>
    </g>
  );
};

export const TechnikWeltDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  // Timing:
  // 0..45: Motor erscheint auf Werkbank
  // 45..100: Gehäuse fährt sauber auf -> Blick auf Stator, Kupferspulen & Magnet-Rotor
  // 80..300: 3-Phasen-Welle + Drehfeld + Rotor drehen synchron
  const intro = spring({frame, fps, config: {damping: 15, stiffness: 110}});
  const cutaway = spring({frame: Math.max(0, frame - 45), fps, config: {damping: 16, stiffness: 95}});
  const scopeIn = spring({frame: Math.max(0, frame - 65), fps, config: {damping: 14, stiffness: 110}});
  const calloutIn = spring({frame: Math.max(0, frame - 115), fps, config: {damping: 14, stiffness: 120}});

  // Elektrischer Winkel des Drehfelds (synchron zu PhaseScope)
  const omega = 0.11;
  const fieldAngleRad = frame * omega;
  const fieldAngleDeg = (fieldAngleRad * 180) / Math.PI;

  // Rotor läuft weich an und folgt dem Drehfeld mit leichtem Schlupf
  const spinRamp = interpolate(frame, [20, 85], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const rotorAngleDeg = fieldAngleDeg * spinRamp - 14 * spinRamp;

  // 6 Stator-Spulen (gegenüberliegende Paare = U, V, W)
  const coils = [
    {angle: 0, phaseOffset: 0, color: W.p1, name: 'U'},
    {angle: 60, phaseOffset: (2 * Math.PI) / 3, color: W.p2, name: 'V'},
    {angle: 120, phaseOffset: (4 * Math.PI) / 3, color: W.p3, name: 'W'},
    {angle: 180, phaseOffset: 0, color: W.p1, name: 'U'},
    {angle: 240, phaseOffset: (2 * Math.PI) / 3, color: W.p2, name: 'V'},
    {angle: 300, phaseOffset: (4 * Math.PI) / 3, color: W.p3, name: 'W'},
  ];

  // Gehäuse-Deckel fährt im Schnitt sauber nach links/oben weg bzw. wird transparent
  const coverOpacity = interpolate(cutaway, [0, 0.8], [1, 0], {extrapolateRight: 'clamp'});
  const coverShiftX = interpolate(cutaway, [0, 1], [0, -140]);

  return (
    <AbsoluteFill style={{fontFamily: FONT}}>
      <TechAtelierBackdrop />

      {/* Top Titel & Hook */}
      <div
        style={{
          position: 'absolute',
          top: 115,
          left: 80,
          right: 80,
          opacity: intro,
          transform: `translateY(${(1 - intro) * 24}px)`,
        }}
      >
        <div
          style={{
            display: 'inline-block',
            borderLeft: `6px solid ${W.p2}`,
            paddingLeft: 18,
          }}
        >
          <div style={{fontSize: 24, fontWeight: 700, color: W.p2, letterSpacing: '0.08em'}}>
            ELEKTROMOTOR · PRINZIP
          </div>
          <div style={{fontSize: 54, fontWeight: 900, color: W.text, lineHeight: 1.08, marginTop: 6}}>
            Warum dreht der Motor?
          </div>
        </div>
      </div>

      {/* Live 3-Phasen-Oszilloskop */}
      <PhaseScope frame={frame} opacity={scopeIn} />

      {/* Hauptbühne: Motor-Querschnitt auf der Werkbank */}
      <svg
        viewBox="0 0 1080 1920"
        width="100%"
        height="100%"
        style={{position: 'absolute', inset: 0}}
      >
        <defs>
          <radialGradient id="motorBodyGrad" cx="40%" cy="35%" r="70%">
            <stop offset="0%" stopColor={W.metalLight} />
            <stop offset="55%" stopColor={W.metalMid} />
            <stop offset="100%" stopColor={W.metalDark} />
          </radialGradient>
          <linearGradient id="copperGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#F2A466" />
            <stop offset="100%" stopColor={W.copperDark} />
          </linearGradient>
          <filter id="softGlow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="12" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <g transform={`translate(540, ${1080 + (1 - intro) * 80})`}>
          {/* Schatten auf der Werkbank */}
          <ellipse cx={0} cy={445} rx={320} ry={34} fill="rgba(0,0,0,0.55)" />

          {/* Montagefüße auf der Werkbank */}
          <path
            d="M -250 320 L -290 430 L -165 430 L -145 340 Z M 250 320 L 290 430 L 165 430 L 145 340 Z"
            fill={W.metalDark}
            stroke="#59738C"
            strokeWidth={3}
          />

          {/* Äußeres Aluminium-Gehäuse mit Kühlrippen */}
          <circle cx={0} cy={0} r={355} fill={W.metalDark} stroke="#59738C" strokeWidth={4} />
          {Array.from({length: 24}).map((_, i) => {
            const a = (i * 360) / 24;
            return (
              <rect
                key={i}
                x={-11}
                y={-378}
                width={22}
                height={28}
                rx={5}
                fill={W.metalMid}
                transform={`rotate(${a})`}
              />
            );
          })}

          {/* Stator-Eisenpaket (laminiert) */}
          <circle cx={0} cy={0} r={308} fill="#1A2634" stroke="#476078" strokeWidth={4} />
          <circle cx={0} cy={0} r={195} fill="#0B1520" stroke="#2D4459" strokeWidth={3} />

          {/* 6 Kupferspulen – leuchten synchron zur jeweiligen Wechselstrom-Phase */}
          {coils.map((c, idx) => {
            const amp = Math.max(0, Math.sin(fieldAngleRad - c.phaseOffset));
            const glowOpacity = 0.18 + amp * 0.82;
            return (
              <g key={idx} transform={`rotate(${c.angle})`}>
                {/* Eisen-Zahn */}
                <rect x={-32} y={-298} width={64} height={98} rx={8} fill="#2A3C4F" />
                {/* Kupferwicklung */}
                <rect
                  x={-48}
                  y={-280}
                  width={96}
                  height={62}
                  rx={12}
                  fill="url(#copperGrad)"
                  stroke="#3B1F0B"
                  strokeWidth={3}
                />
                {/* Aktiver Strom-Indikator */}
                <rect
                  x={-48}
                  y={-280}
                  width={96}
                  height={62}
                  rx={12}
                  fill={c.color}
                  opacity={glowOpacity * 0.65}
                  filter="url(#softGlow)"
                />
                <text
                  x={0}
                  y={-240}
                  textAnchor="middle"
                  fill={W.text}
                  fontSize={22}
                  fontWeight={900}
                  fontFamily={FONT}
                >
                  {c.name}
                </text>
              </g>
            );
          })}

          {/* Rotierendes Magnetfeld (sichtbarer Feld-Vektor) */}
          <g transform={`rotate(${fieldAngleDeg})`} opacity={cutaway}>
            <circle
              cx={0}
              cy={0}
              r={172}
              fill="none"
              stroke={W.p1}
              strokeWidth={3}
              strokeDasharray="14 14"
              opacity={0.55}
            />
            <line
              x1={0}
              y1={0}
              x2={0}
              y2={-165}
              stroke={W.p1}
              strokeWidth={7}
              strokeLinecap="round"
              filter="url(#softGlow)"
            />
            <polygon points="0,-184 -16,-150 16,-150" fill={W.p1} filter="url(#softGlow)" />
          </g>

          {/* Magnet-Rotor (dreht dem Drehfeld hinterher) */}
          <g transform={`rotate(${rotorAngleDeg})`}>
            {/* Rotor-Kern */}
            <circle cx={0} cy={0} r={118} fill={W.metalMid} stroke={W.metalLight} strokeWidth={4} />
            {/* Nordpol (Rot) oben */}
            <path
              d="M -78 -10 A 78 78 0 0 1 78 -10 L 78 -4 L -78 -4 Z"
              fill={W.north}
              stroke="#5A1410"
              strokeWidth={3}
            />
            {/* Südpol (Blau) unten */}
            <path
              d="M -78 10 A 78 78 0 0 0 78 10 L 78 4 L -78 4 Z"
              fill={W.south}
              stroke="#0D2F59"
              strokeWidth={3}
            />
            <text x={0} y={-32} textAnchor="middle" fill="#FFF" fontSize={34} fontWeight={900} fontFamily={FONT}>
              N
            </text>
            <text x={0} y={56} textAnchor="middle" fill="#FFF" fontSize={34} fontWeight={900} fontFamily={FONT}>
              S
            </text>
            {/* Stahlwelle in der Mitte */}
            <circle cx={0} cy={0} r={28} fill="url(#motorBodyGrad)" stroke="#1B2836" strokeWidth={4} />
            <circle cx={0} cy={0} r={8} fill="#1B2836" />
          </g>

          {/* Vorderer Gehäusedeckel (nur zu Beginn sichtbar, fährt dann weg) */}
          <g transform={`translate(${coverShiftX}, 0)`} opacity={coverOpacity}>
            <circle cx={0} cy={0} r={332} fill="url(#motorBodyGrad)" stroke="#6F8AA3" strokeWidth={5} />
            <circle cx={0} cy={0} r={115} fill={W.metalDark} stroke="#6F8AA3" strokeWidth={4} />
            <circle cx={0} cy={0} r={34} fill="#CBD9E6" stroke={W.metalDark} strokeWidth={5} />
            {[0, 60, 120, 180, 240, 300].map((a) => (
              <circle
                key={a}
                cx={Math.cos((a * Math.PI) / 180) * 285}
                cy={Math.sin((a * Math.PI) / 180) * 285}
                r={12}
                fill={W.metalDark}
                stroke={W.metalLight}
                strokeWidth={2.5}
              />
            ))}
          </g>
        </g>

        {/* Saubere Magazin-Callouts (ohne Kisten) */}
        <Callout
          x={540 + 250}
          y={1080 - 150}
          tx={965}
          ty={820}
          title="Stator-Spulen"
          sub="Leuchten im Takt"
          color={W.p2}
          progress={calloutIn}
          alignRight
        />
        <Callout
          x={540}
          y={1080 - 65}
          tx={115}
          ty={1325}
          title="Magnet-Rotor"
          sub="Folgt dem Drehfeld"
          color={W.north}
          progress={calloutIn}
        />
        <Callout
          x={540 + 115}
          y={1080 + 115}
          tx={965}
          ty={1325}
          title="Drehfeld"
          sub="Zieht Nord & Süd mit"
          color={W.p1}
          progress={calloutIn}
          alignRight
        />
      </svg>

      {/* Untertitel-Zone (unteres Drittel bei Z.caption, Ruhezone ab y 1530 bleibt frei) */}
      <div
        style={{
          position: 'absolute',
          top: Z.caption,
          left: (1080 - 860) / 2,
          width: 860,
          height: 90,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          textAlign: 'center',
          whiteSpace: 'nowrap',
          fontSize: 46,
          fontWeight: 900,
          color: W.text,
          textShadow: '0 4px 18px rgba(0,0,0,0.85)',
        }}
      >
        {frame < 75 ? (
          <span>
            Warum <span style={{color: W.p2}}>dreht</span> der Motor?
          </span>
        ) : frame < 180 ? (
          <span>
            Drei Ströme erzeugen ein <span style={{color: W.p1}}>Drehfeld</span>
          </span>
        ) : (
          <span>
            Der <span style={{color: W.north}}>Magnet-Rotor</span> dreht einfach mit
          </span>
        )}
      </div>
    </AbsoluteFill>
  );
};
