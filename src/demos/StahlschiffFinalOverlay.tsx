import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import captionsData from '../../produktion/stahlschiff-pilot/audio/captions.json';
import {EVENTS_S, STAHLSCHIFF_FPS, STAHLSCHIFF_TOTAL_FRAMES} from './StahlschiffAnimatic';

type WordItem = {text: string; startMs: number; endMs: number};
const RAW_WORDS: WordItem[] = (Array.isArray(captionsData)
  ? captionsData
  : (captionsData as {captions?: WordItem[]; words?: WordItem[]}).captions ?? []
).filter((w) => w.text && w.text.trim().length > 0);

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

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const prog = (t: number, t0: number, t1: number) => clamp01((t - t0) / Math.max(0.001, t1 - t0));
const easeOut = (u: number) => 1 - Math.pow(1 - clamp01(u), 3);

// Dezenter, moderner Wisonaut-Kraftpfeil (SVG-Overlay über der 3D-Szene)
const ForceOverlayArrow: React.FC<{
  x: number;
  y: number;
  length: number;
  dir: 'up' | 'down';
  color: string;
  label: string;
  opacity?: number;
}> = ({x, y, length, dir, color, label, opacity = 1}) => {
  const s = dir === 'down' ? 1 : -1;
  const tipY = y + s * length;
  return (
    <g opacity={opacity}>
      <line x1={x} y1={y} x2={x} y2={tipY - s * 22} stroke="rgba(0,0,0,0.45)" strokeWidth={18} strokeLinecap="round" />
      <line x1={x} y1={y} x2={x} y2={tipY - s * 22} stroke={color} strokeWidth={12} strokeLinecap="round" />
      <polygon points={`${x},${tipY} ${x - 22},${tipY - s * 30} ${x + 22},${tipY - s * 30}`} fill={color} />
      <rect
        x={x - 135}
        y={dir === 'down' ? y - 54 : y + 14}
        width={270}
        height={40}
        rx={10}
        fill="rgba(12,18,26,0.72)"
      />
      <text
        x={x}
        y={dir === 'down' ? y - 24 : y + 44}
        textAnchor="middle"
        fill="#FFFFFF"
        fontSize={24}
        fontWeight={800}
        fontFamily="Helvetica Neue, Arial, sans-serif"
        letterSpacing={1.1}
      >
        {label}
      </text>
    </g>
  );
};

// Dezentes technisches Badge (nur an den gezielten Erklär-Beats, kein permanenter HUD-Müll)
const CleanCallout: React.FC<{
  x: number;
  y: number;
  title: string;
  sub?: string;
  accent?: string;
  opacity?: number;
}> = ({x, y, title, sub, accent = '#E85D04', opacity = 1}) => (
  <g transform={`translate(${x}, ${y})`} opacity={opacity}>
    <rect x={-165} y={-44} width={330} height={sub ? 88 : 56} rx={14} fill="rgba(14,20,28,0.78)" stroke={accent} strokeWidth={2.5} />
    <text
      x={0}
      y={sub ? -8 : 8}
      textAnchor="middle"
      fill="#FFFFFF"
      fontSize={30}
      fontWeight={900}
      fontFamily="Helvetica Neue, Arial, sans-serif"
      letterSpacing={0.8}
    >
      {title}
    </text>
    {sub && (
      <text
        x={0}
        y={28}
        textAnchor="middle"
        fill="#CBD5E1"
        fontSize={22}
        fontWeight={700}
        fontFamily="Helvetica Neue, Arial, sans-serif"
      >
        {sub}
      </text>
    )}
  </g>
);

export const StahlschiffFinalOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const nowMs = t * 1000;
  const activePhrase = PHRASES.find((p) => nowMs >= p.startMs - 80 && nowMs <= p.endMs + 140);
  const isLightScene = t >= EVENTS_S.s02_density && t < EVENTS_S.s05_xray;

  return (
    <AbsoluteFill style={{backgroundColor: 'transparent', fontFamily: 'Helvetica Neue, Arial, sans-serif'}}>
      {/* Gezielte, physikalisch präzise Motion-Graphics-Overlays (transparent über den 3D-Render!) */}
      <svg viewBox="0 0 1080 1920" width="100%" height="100%" style={{position: 'absolute', inset: 0}}>
        {/* S01b: Maßstabs-Anker am Containerschiff */}
        {t >= 4.0 && t < EVENTS_S.s02_density && (
          <CleanCallout
            x={540}
            y={1440}
            title="200.000 TONNEN"
            sub="REINER SCHIFFBAUSTAHL"
            accent="#E85D04"
            opacity={easeOut(prog(t, 4.0, 4.6)) * (1 - prog(t, 8.3, 8.8))}
          />
        )}

        {/* S02a: Dichte-Vergleich über der 3D-Messingwaage */}
        {t >= 9.3 && t < EVENTS_S.s02_melt && (
          <g opacity={easeOut(prog(t, 9.3, 9.8)) * (1 - prog(t, 12.7, 13.1))}>
            <CleanCallout x={275} y={1360} title="STAHL" sub="7,85 t / m³" accent="#E85D04" />
            <CleanCallout x={805} y={1360} title="WASSER" sub="1,0 t / m³" accent="#1D6FE2" />
          </g>
        )}

        {/* S03: Gleiche Masse, neue Form */}
        {t >= 20.0 && t < EVENTS_S.s04_tank && (
          <CleanCallout
            x={540}
            y={1450}
            title="GLEICHE MASSE"
            sub="HOHLFORM SCHLIESST LUFT EIN"
            accent="#E85D04"
            opacity={easeOut(prog(t, 20.0, 20.6)) * (1 - prog(t, 27.5, 27.95))}
          />
        )}

        {/* S04a: Überlauftank – Auftrieb wächst mit verdrängtem Wasser */}
        {t >= 29.0 && t < EVENTS_S.s04_split && (
          <g opacity={easeOut(prog(t, 29.0, 29.6)) * (1 - prog(t, 36.4, 36.8))}>
            <ForceOverlayArrow
              x={380}
              y={1460}
              length={90 + easeOut(prog(t, 29.2, 34.8)) * 165}
              dir="up"
              color="#E85D04"
              label="AUFTRIEB Fₐ"
            />
            <CleanCallout x={800} y={1440} title="VERDRÄNGT" sub="= AUFTRIEBSKRAFT" accent="#1D6FE2" />
          </g>
        )}

        {/* S04b: Dual-Tank-Vergleich */}
        {t >= 37.2 && t < EVENTS_S.s05_xray && (
          <g opacity={easeOut(prog(t, 37.2, 37.7)) * (1 - prog(t, 42.1, 42.45))}>
            <CleanCallout x={285} y={1450} title="MASSIV" sub="WENIG VERDRÄNGUNG" accent="#D62828" />
            <CleanCallout x={795} y={1450} title="HOHL" sub="STARKER AUFTRIEB" accent="#2A9D8F" />
          </g>
        )}

        {/* S05: 3D-Schiffsquerschnitt – Gleichgewicht F_G = F_A */}
        {t >= 43.2 && t < EVENTS_S.s06_crane && (
          <g opacity={easeOut(prog(t, 43.2, 43.8)) * (1 - prog(t, 48.9, 49.25))}>
            <ForceOverlayArrow x={300} y={620} length={185} dir="down" color="#4EA8DE" label="GEWICHT F_G" />
            <ForceOverlayArrow x={780} y={1480} length={185} dir="up" color="#E85D04" label="AUFTRIEB F_A" />
          </g>
        )}

        {/* S06: Beladung – beide Kräfte wachsen synchron */}
        {t >= 49.8 && t < EVENTS_S.s07_leak && (
          <g opacity={easeOut(prog(t, 49.8, 50.3)) * (1 - prog(t, 55.7, 56.05))}>
            <ForceOverlayArrow
              x={260}
              y={590}
              length={145 + easeOut(prog(t, 50.0, 54.8)) * 95}
              dir="down"
              color="#4EA8DE"
              label="MEHR GEWICHT"
            />
            <ForceOverlayArrow
              x={800}
              y={1500}
              length={145 + easeOut(prog(t, 50.0, 54.8)) * 95}
              dir="up"
              color="#E85D04"
              label="MEHR AUFTRIEB"
            />
          </g>
        )}

        {/* S07: Dramatisches Leck – Dichte steigt, Auftrieb kippt */}
        {t >= 56.5 && t < EVENTS_S.s08_payoff && (
          <g opacity={easeOut(prog(t, 56.5, 57.0)) * (1 - prog(t, 61.7, 62.05))}>
            <ForceOverlayArrow x={290} y={610} length={240} dir="down" color="#E63946" label="DICHTE STEIGT" />
            <ForceOverlayArrow
              x={790}
              y={1490}
              length={Math.max(65, 200 - easeOut(prog(t, 56.6, 61.4)) * 130)}
              dir="up"
              color="#E85D04"
              label="AUFTRIEB SINKT"
            />
          </g>
        )}
      </svg>

      {/* Große, klar lesbare Wisonaut-Fokus-Untertitel im oberen sicheren Blickfeld */}
      {activePhrase && (
        <div
          style={{
            position: 'absolute',
            top: 210,
            left: 68,
            right: 68,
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
                  fontSize: 62,
                  fontWeight: 900,
                  lineHeight: 1.14,
                  padding: isNow ? '4px 16px' : '4px 2px',
                  borderRadius: 12,
                  backgroundColor: isNow ? '#E85D04' : 'transparent',
                  color: isNow ? '#FFFFFF' : isLightScene ? '#141B24' : '#FFFFFF',
                  textShadow:
                    isNow || isLightScene
                      ? 'none'
                      : '0 4px 20px rgba(0,0,0,0.75), 0 1px 4px rgba(0,0,0,0.9)',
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
