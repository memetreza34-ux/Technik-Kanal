import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import captionsData from '../../produktion/flugzeugtriebwerk-v4-sequenz/audio/captions.json';

interface WordItem {
  text: string;
  startMs: number;
  endMs: number;
}

const FONT_SANS = '"Helvetica Neue", -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
const FONT_MONO = '"SF Mono", ui-monospace, Menlo, monospace';

const WORDS = captionsData as WordItem[];

// Gruppiere in kompakte 3-Wort-Gruppen für maximale Smartphone-Lesbarkeit
function buildChunks(words: WordItem[]): WordItem[][] {
  const out: WordItem[][] = [];
  let cur: WordItem[] = [];
  for (const w of words) {
    cur.push(w);
    if (cur.length >= 3 || /[.?!:–]$/.test(w.text)) {
      out.push(cur);
      cur = [];
    }
  }
  if (cur.length) out.push(cur);
  return out;
}

const CHUNKS = buildChunks(WORDS);

/**
 * Transparentes Remotion-Motion-Design- & Untertitel-Overlay für V4 (20,00 s = 600 Frames @ 30 fps).
 * Bewusst zurückhaltend (KEIN dauerhaftes HUD!):
 *  - Elegante Wortgruppen-Untertitel mit farbigem Pill-Highlight im unteren sicheren Sichtfeld
 *  - Ein einziger präziser, physikalisch sauberer Aha-Callout ab 14,5 s (unterscheidet sauber:
 *    Nebenstromverhältnis ~9:1 · ~90 % Luftmasse außen · ~75–80 % Schubanteil)
 */
export const TurbofanV4Overlay: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const timeMs = (frame / fps) * 1000;
  const tSec = frame / fps;

  // Aktuelle Wortgruppe finden
  const activeChunk = CHUNKS.find(
    (ch) => timeMs >= ch[0].startMs - 80 && timeMs <= ch[ch.length - 1].endMs + 160
  );

  // Dezente, federnde Einblendung des Aha-Fakten-Ankers bei 14,8 s – 19,5 s (Szene 5 Auflösung)
  const badgeIn = spring({
    frame: Math.max(0, frame - 444),
    fps,
    config: {damping: 16, stiffness: 130, mass: 0.8},
  });
  const badgeOut = interpolate(tSec, [19.0, 19.7], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const badgeOpacity = tSec >= 14.7 ? badgeIn * badgeOut : 0;

  // Kurzer, unaufdringlicher Split-Hinweis bei „außen“ vs. „hinein“ (9,4 s – 14,2 s)
  const splitOp = interpolate(tSec, [9.2, 9.6, 13.9, 14.3], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const coreFocus = interpolate(tSec, [12.3, 12.7], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{backgroundColor: 'transparent', fontFamily: FONT_SANS}}>
      {/* 1. Sehr dezenter, klarer Luftmassen-Split oben (nur während Szene 4, 9.2–14.3 s) */}
      {splitOp > 0.01 && (
        <div
          style={{
            position: 'absolute',
            top: 96,
            left: 64,
            right: 64,
            opacity: splitOp,
            transform: `translateY(${(1 - splitOp) * -14}px)`,
            display: 'flex',
            justifyContent: 'space-between',
            gap: 18,
          }}
        >
          <div
            style={{
              flex: 9,
              background: 'rgba(15, 23, 42, 0.78)',
              backdropFilter: 'blur(10px)',
              borderRadius: 20,
              padding: '18px 24px',
              border: `2.5px solid rgba(56, 189, 248, ${1 - coreFocus * 0.6})`,
              opacity: 1 - coreFocus * 0.35,
            }}
          >
            <div style={{fontFamily: FONT_MONO, fontSize: 19, fontWeight: 800, color: '#7DD3FC', letterSpacing: 1.5}}>
              AUSSEN AM KERN (NEBENSTROM)
            </div>
            <div style={{fontSize: 38, fontWeight: 900, color: '#FFFFFF', marginTop: 4}}>
              ~90 % <span style={{fontSize: 24, fontWeight: 600, color: '#BAE6FD'}}>Luftmasse</span>
            </div>
          </div>

          <div
            style={{
              flex: 4,
              background: 'rgba(15, 23, 42, 0.82)',
              backdropFilter: 'blur(10px)',
              borderRadius: 20,
              padding: '18px 22px',
              border: `2.5px solid rgba(251, 146, 60, ${0.35 + coreFocus * 0.65})`,
              transform: `scale(${1 + coreFocus * 0.04})`,
            }}
          >
            <div style={{fontFamily: FONT_MONO, fontSize: 19, fontWeight: 800, color: '#FDBA74', letterSpacing: 1.5}}>
              KERN
            </div>
            <div style={{fontSize: 38, fontWeight: 900, color: '#FFFFFF', marginTop: 4}}>
              ~10 %
            </div>
          </div>
        </div>
      )}

      {/* 2. Eleganter Aha-Auflösungs-Anker oben (14.8–19.6 s): unterscheidet sauber BPR, Luftmasse & Schubanteil */}
      {badgeOpacity > 0.01 && (
        <div
          style={{
            position: 'absolute',
            top: 96,
            left: 64,
            right: 64,
            opacity: badgeOpacity,
            transform: `translateY(${(1 - badgeIn) * -22}px)`,
            background: 'rgba(15, 23, 42, 0.84)',
            backdropFilter: 'blur(12px)',
            borderRadius: 26,
            padding: '24px 32px',
            border: '2.5px solid rgba(56, 189, 248, 0.65)',
            boxShadow: '0 20px 50px rgba(15, 23, 42, 0.30)',
          }}
        >
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
            <div>
              <div style={{fontFamily: FONT_MONO, fontSize: 20, fontWeight: 800, color: '#7DD3FC', letterSpacing: 1.8}}>
                NEBENSTROMVERHÄLTNIS ~9 : 1
              </div>
              <div style={{fontSize: 44, fontWeight: 900, color: '#FFFFFF', marginTop: 6, letterSpacing: -0.8}}>
                ~80 % DES SCHUBS
              </div>
            </div>
            <div
              style={{
                background: 'linear-gradient(135deg, #0EA5E9, #0284C7)',
                color: '#FFFFFF',
                padding: '12px 22px',
                borderRadius: 16,
                fontSize: 24,
                fontWeight: 900,
                textAlign: 'right',
                lineHeight: 1.2,
              }}
            >
              KALTER
              <br />
              AUSSENSTROM
            </div>
          </div>
        </div>
      )}

      {/* 3. Moderne Wisonaut-Untertitel (3-Wort-Gruppen mit klarem Fokus-Pill, im unteren sicheren Bereich) */}
      {activeChunk && (
        <div
          style={{
            position: 'absolute',
            left: 56,
            right: 56,
            bottom: 240,
            display: 'flex',
            justifyContent: 'center',
            flexWrap: 'wrap',
            gap: '10px 14px',
          }}
        >
          {activeChunk.map((w, idx) => {
            const isActive = timeMs >= w.startMs - 30 && timeMs <= w.endMs + 70;
            return (
              <span
                key={`${w.startMs}-${idx}`}
                style={{
                  fontSize: 58,
                  fontWeight: 900,
                  lineHeight: 1.12,
                  color: isActive ? '#0F172A' : '#FFFFFF',
                  background: isActive ? '#F7C948' : 'rgba(15, 23, 42, 0.72)',
                  padding: isActive ? '6px 20px' : '6px 14px',
                  borderRadius: 16,
                  boxShadow: isActive
                    ? '0 8px 24px rgba(247, 201, 72, 0.40)'
                    : '0 6px 18px rgba(0, 0, 0, 0.35)',
                  transform: isActive ? 'scale(1.06)' : 'scale(1)',
                }}
              >
                {w.text}
              </span>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};
