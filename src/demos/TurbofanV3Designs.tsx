import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';

const FONT_SANS = '"Helvetica Neue", -apple-system, BlinkMacSystemFont, "Inter", sans-serif';
const FONT_MONO = '"SF Mono", ui-monospace, Menlo, monospace';

/**
 * DESIGNBILD 1 (Szene 1): Reines Remotion Editorial Motion Design + Visuelle Metapher
 * Warm-Ivory Editorial-Fläche (#F4F1EA), 10×10 Sportwagen-Matrix -> 1 Triebwerk,
 * drastische 20 % Feuerstrahl vs. 80 % ? Aufteilung.
 */
export const TurbofanV3Design01: React.FC = () => {
  const cars = Array.from({length: 100}, (_, i) => i);
  return (
    <AbsoluteFill
      style={{
        background: 'linear-gradient(180deg, #F6F3EC 0%, #ECE7DC 100%)',
        fontFamily: FONT_SANS,
        color: '#0F172A',
        padding: '96px 76px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
      }}
    >
      {/* Feines architektonisches Punktraster im Hintergrund */}
      <svg
        width="1080"
        height="1920"
        style={{position: 'absolute', inset: 0, opacity: 0.22, pointerEvents: 'none'}}
      >
        <defs>
          <pattern id="dotgrid" width="36" height="36" patternUnits="userSpaceOnUse">
            <circle cx="2" cy="2" r="1.4" fill="#64748B" />
          </pattern>
        </defs>
        <rect width="1080" height="1920" fill="url(#dotgrid)" />
      </svg>

      {/* Editorial Header */}
      <div style={{position: 'relative', zIndex: 2}}>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 14,
            background: '#0F172A',
            color: '#F7C948',
            padding: '12px 24px',
            borderRadius: 999,
            fontSize: 26,
            fontWeight: 800,
            letterSpacing: 3,
            textTransform: 'uppercase',
          }}
        >
          <span>WISONAUT</span>
          <span style={{color: '#94A3B8'}}>·</span>
          <span style={{color: '#FFFFFF'}}>SZENE 01 · HOOK</span>
        </div>

        <h1
          style={{
            fontSize: 82,
            fontWeight: 900,
            lineHeight: 1.02,
            letterSpacing: -2.2,
            margin: '36px 0 18px 0',
            color: '#0F172A',
          }}
        >
          1 TRIEBWERK =
          <br />
          <span style={{color: '#EA580C'}}>100 SPORTWAGEN</span>
        </h1>
        <p style={{fontSize: 34, color: '#475569', fontWeight: 500, margin: 0, lineHeight: 1.35}}>
          Doch der heiße Feuerstrahl hinten liefert nur einen winzigen Teil davon.
        </p>
      </div>

      {/* Mitte: 10×10 Sportwagen-Vektor-Matrix -> Konvergenz-Pfeil -> Triebwerks-Ikone */}
      <div
        style={{
          position: 'relative',
          zIndex: 2,
          background: '#FFFFFF',
          borderRadius: 36,
          padding: '44px 44px 40px',
          boxShadow: '0 24px 60px rgba(15, 23, 42, 0.08)',
          border: '2px solid rgba(15, 23, 42, 0.08)',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 24,
          }}
        >
          <span style={{fontFamily: FONT_MONO, fontSize: 22, fontWeight: 700, color: '#64748B'}}>
            VERGLEICH · VORTRIEBSLEISTUNG (~30 MW)
          </span>
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 24,
              fontWeight: 800,
              color: '#0284C7',
              background: '#E0F2FE',
              padding: '6px 16px',
              borderRadius: 10,
            }}
          >
            10 × 10 = 100
          </span>
        </div>

        {/* 10×10 Silhouetten-Raster */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(10, 1fr)',
            gap: 10,
            marginBottom: 32,
          }}
        >
          {cars.map((idx) => {
            const isHot = idx >= 80;
            return (
              <svg key={idx} viewBox="0 0 48 22" style={{width: '100%', height: 34}}>
                <path
                  d="M4 16 L8 10 L17 6 L31 6 L39 10 L45 12 L45 16 Z"
                  fill={isHot ? '#EA580C' : '#0F172A'}
                  opacity={isHot ? 0.95 : 0.82}
                />
                <circle cx="13" cy="17" r="3.4" fill={isHot ? '#EA580C' : '#0F172A'} />
                <circle cx="36" cy="17" r="3.4" fill={isHot ? '#EA580C' : '#0F172A'} />
              </svg>
            );
          })}
        </div>

        {/* Visuelle 80 % vs 20 % Schub-Aufteilung (das Rätsel!) */}
        <div style={{marginTop: 12}}>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              fontSize: 24,
              fontWeight: 800,
              marginBottom: 14,
            }}
          >
            <span style={{color: '#0284C7'}}>WOHER KOMMEN ~80 % DES SCHUBS?</span>
            <span style={{color: '#EA580C'}}>FEUERSTRAHL ~20 %</span>
          </div>
          <div
            style={{
              display: 'flex',
              height: 86,
              borderRadius: 20,
              overflow: 'hidden',
              border: '3px solid #0F172A',
            }}
          >
            <div
              style={{
                width: '80%',
                background: 'repeating-linear-gradient(-45deg, #E0F2FE, #E0F2FE 18px, #BAE6FD 18px, #BAE6FD 36px)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 38,
                fontWeight: 900,
                color: '#0369A1',
                letterSpacing: 1,
              }}
            >
              ? &nbsp; 80 % UNSICHTBAR
            </div>
            <div
              style={{
                width: '20%',
                background: 'linear-gradient(135deg, #F97316, #DC2626)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: 32,
                fontWeight: 900,
                color: '#FFFFFF',
              }}
            >
              20 %
            </div>
          </div>
        </div>
      </div>

      {/* Untertitel-Beispiel im klaren @so.thats.how / Editorial-Stil */}
      <div style={{position: 'relative', zIndex: 2, textAlign: 'center', marginBottom: 40}}>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 14,
            fontSize: 54,
            fontWeight: 900,
            color: '#0F172A',
          }}
        >
          <span>nur einen</span>
          <span
            style={{
              background: '#EA580C',
              color: '#FFFFFF',
              padding: '6px 22px',
              borderRadius: 16,
            }}
          >
            winzigen
          </span>
          <span>Teil</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/**
 * DESIGNBILD 2 (Szene 3): Vertikales 9:16-3D + Blender Geometry Nodes Strömungskurven + Remotion Infografik
 */
export const TurbofanV3Design02: React.FC = () => {
  return (
    <AbsoluteFill style={{background: '#E8EDF4', fontFamily: FONT_SANS}}>
      <Img
        src={staticFile('v3-plates/plate_02_vertical_bypass.jpg')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {/* Oberer Editorial-Header auf hellem Alabaster-Hintergrund */}
      <div
        style={{
          position: 'absolute',
          top: 72,
          left: 64,
          right: 64,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'flex-start',
        }}
      >
        <div>
          <div
            style={{
              fontFamily: FONT_MONO,
              fontSize: 24,
              fontWeight: 800,
              color: '#0284C7',
              letterSpacing: 2.5,
            }}
          >
            HIGH-BYPASS-PRINZIP · VERTIKAL 9:16
          </div>
          <div
            style={{
              fontSize: 64,
              fontWeight: 900,
              color: '#0F172A',
              lineHeight: 1.04,
              marginTop: 10,
              letterSpacing: -1.5,
            }}
          >
            90 % KALT VORBEI
          </div>
        </div>
      </div>

      {/* Rechte klare Vektor-Infografik (nutzt den freien Rand neben dem vertikalen Triebwerk!) */}
      <div
        style={{
          position: 'absolute',
          right: 52,
          top: 620,
          width: 310,
          background: 'rgba(255, 255, 255, 0.90)',
          backdropFilter: 'blur(12px)',
          borderRadius: 28,
          padding: '28px 26px',
          boxShadow: '0 20px 50px rgba(15, 23, 42, 0.14)',
          border: '2px solid rgba(2, 132, 199, 0.25)',
        }}
      >
        <div style={{fontFamily: FONT_MONO, fontSize: 19, fontWeight: 800, color: '#64748B'}}>
          LUFTAUFTEILUNG
        </div>
        <div style={{marginTop: 18}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', fontWeight: 900, fontSize: 22, color: '#0284C7', whiteSpace: 'nowrap', gap: 10}}>
            <span>NEBENSTROM</span>
            <span>90 %</span>
          </div>
          <div style={{height: 16, background: '#E2E8F0', borderRadius: 99, marginTop: 8, overflow: 'hidden'}}>
            <div style={{width: '90%', height: '100%', background: 'linear-gradient(90deg, #06B6D4, #0284C7)'}} />
          </div>
        </div>

        <div style={{marginTop: 22}}>
          <div style={{display: 'flex', justifyContent: 'space-between', fontWeight: 800, fontSize: 24, color: '#EA580C'}}>
            <span>KERN</span>
            <span>10 %</span>
          </div>
          <div style={{height: 16, background: '#E2E8F0', borderRadius: 99, marginTop: 8, overflow: 'hidden'}}>
            <div style={{width: '10%', height: '100%', background: '#EA580C'}} />
          </div>
        </div>

        <div
          style={{
            marginTop: 26,
            paddingTop: 20,
            borderTop: '2px solid #E2E8F0',
            fontSize: 26,
            fontWeight: 900,
            color: '#0F172A',
            lineHeight: 1.25,
          }}
        >
          → liefert <span style={{color: '#0284C7'}}>~80 %</span> des Schubs!
        </div>
      </div>

      {/* Präzise Vektor-Pfeile auf der linken Flanke */}
      <svg width="1080" height="1920" style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
        <line x1="720" y1="710" x2="590" y2="710" stroke="#0284C7" strokeWidth="4" strokeDasharray="8 6" />
        <circle cx="590" cy="710" r="9" fill="#0284C7" />
        <line x1="720" y1="815" x2="495" y2="855" stroke="#EA580C" strokeWidth="4" strokeDasharray="8 6" />
        <circle cx="495" cy="855" r="9" fill="#EA580C" />
      </svg>
    </AbsoluteFill>
  );
};

/**
 * DESIGNBILD 3 (Szene 4–5): Isoliertes Verdichter-/Brennkammer-Modul mit prozeduralem Noise+Blackbody-Shader
 * + echter nicht-linearer physikalischer P/T-Kurve in Remotion!
 */
export const TurbofanV3Design03: React.FC = () => {
  return (
    <AbsoluteFill style={{background: '#0F1520', fontFamily: FONT_SANS, color: '#FFFFFF'}}>
      <Img
        src={staticFile('v3-plates/plate_03_procedural_combustor.jpg')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {/* Oberer Titel */}
      <div style={{position: 'absolute', top: 76, left: 68, right: 68}}>
        <div style={{fontFamily: FONT_MONO, fontSize: 24, fontWeight: 800, color: '#F59E0B', letterSpacing: 2.5}}>
          PROZEDURALE PHYSIK · KONTINUIERLICHE VERBRENNUNG
        </div>
        <div style={{fontSize: 60, fontWeight: 900, lineHeight: 1.06, marginTop: 10}}>
          40× DRUCK &nbsp;→&nbsp; <span style={{color: '#FB923C'}}>~2.000 °C</span>
        </div>
      </div>

      {/* Unten: Echte nicht-lineare physikalische Zustands-Kurve (statt linearem ASCII-Zähler!) */}
      <div
        style={{
          position: 'absolute',
          left: 64,
          right: 64,
          bottom: 130,
          background: 'rgba(15, 23, 42, 0.86)',
          backdropFilter: 'blur(14px)',
          borderRadius: 28,
          padding: '32px 36px',
          border: '2px solid rgba(251, 146, 60, 0.35)',
        }}
      >
        <div style={{display: 'flex', justifyContent: 'space-between', marginBottom: 16}}>
          <span style={{fontFamily: FONT_MONO, fontSize: 22, fontWeight: 800, color: '#94A3B8'}}>
            TEMPERATUR- &amp; DRUCKVERLAUF (BRAYTON-PROZESS)
          </span>
          <span style={{fontFamily: FONT_MONO, fontSize: 22, fontWeight: 800, color: '#FB923C'}}>
            STETIG · KONSTANTER DRUCK
          </span>
        </div>
        <svg viewBox="0 0 880 210" style={{width: '100%', height: 210}}>
          <defs>
            <linearGradient id="tempCurve" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="48%" stopColor="#F59E0B" />
              <stop offset="78%" stopColor="#EA580C" />
              <stop offset="100%" stopColor="#FDBA74" />
            </linearGradient>
          </defs>
          {/* Gitterlinien */}
          <line x1="40" y1="175" x2="850" y2="175" stroke="#334155" strokeWidth="2" />
          <line x1="40" y1="115" x2="850" y2="115" stroke="#1E293B" strokeWidth="2" strokeDasharray="6 6" />
          <line x1="40" y1="50" x2="850" y2="50" stroke="#1E293B" strokeWidth="2" strokeDasharray="6 6" />
          {/* Nicht-lineare Temperaturkurve: 20°C (Einlauf) -> 550°C (Verdichterende) -> 2000°C (Brennkammer) -> 1100°C (Turbine) */}
          <path
            d="M 50 170 C 180 165, 310 148, 430 112 C 510 85, 570 36, 650 34 C 725 34, 785 78, 845 104"
            fill="none"
            stroke="url(#tempCurve)"
            strokeWidth="8"
            strokeLinecap="round"
          />
          {/* Station-Punkte */}
          <circle cx="50" cy="170" r="9" fill="#38BDF8" />
          <circle cx="430" cy="112" r="10" fill="#F59E0B" />
          <circle cx="650" cy="34" r="12" fill="#EA580C" stroke="#FFFFFF" strokeWidth="3" />
          <circle cx="845" cy="104" r="9" fill="#FDBA74" />
          {/* Beschriftungen */}
          <text x="50" y="202" fill="#38BDF8" fontSize="22" fontWeight="800">20 °C · 1×</text>
          <text x="365" y="202" fill="#F59E0B" fontSize="22" fontWeight="800">550 °C · 40×</text>
          <text x="580" y="202" fill="#FB923C" fontSize="22" fontWeight="800">~2.000 °C</text>
          <text x="765" y="202" fill="#FDBA74" fontSize="22" fontWeight="800">TURBINE</text>
        </svg>
      </div>
    </AbsoluteFill>
  );
};

/**
 * DESIGNBILD 4 (Szene 6): Echter 2D/3D-Hybrid – Isoliertes Blender-Zweiwellen-System (RGBA, ECHTE HOHLWELLE!)
 * + gestochen scharfe Remotion-Vektor-Drehmomentpfeile & Beschriftungen auf heller Blueprint-Bühne!
 */
export const TurbofanV3Design04: React.FC = () => {
  return (
    <AbsoluteFill
      style={{
        background: 'linear-gradient(160deg, #F1F5F9 0%, #E2E8F0 100%)',
        fontFamily: FONT_SANS,
        color: '#0F172A',
      }}
    >
      {/* Feines technisches Blueprint-Raster */}
      <svg width="1080" height="1920" style={{position: 'absolute', inset: 0, opacity: 0.35}}>
        <defs>
          <pattern id="bpgrid" width="60" height="60" patternUnits="userSpaceOnUse">
            <path d="M 60 0 L 0 0 0 60" fill="none" stroke="#94A3B8" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="1080" height="1920" fill="url(#bpgrid)" />
      </svg>

      {/* Transparentes Cycles-3D-Zweiwellen-Rendering (echte geschnittene HD-Hohlwelle + goldene ND-Innenwelle!) */}
      <Img
        src={staticFile('v3-plates/plate_04_twinspool_rgba.png')}
        style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {/* Gestochen scharfe 2D-Vektor-Drehmomentpfeile & Leader-Lines (KEINE 3D-Torus-Donuts!) */}
      <svg width="1080" height="1920" style={{position: 'absolute', inset: 0}}>
        <defs>
          <marker id="arrowGold" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706" />
          </marker>
          <marker id="arrowBlue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284C7" />
          </marker>
        </defs>

        {/* Energie-Rückkopplungspfeil parallel zur Wellenachse (Turbine unten-rechts -> Fan oben-links!) */}
        <path
          d="M 810 1310 L 395 790"
          fill="none"
          stroke="#D97706"
          strokeWidth="9"
          strokeDasharray="20 12"
          markerEnd="url(#arrowGold)"
        />
        {/* Gebogene Drehmoment-Pfeile um die Welle */}
        <path
          d="M 650 1090 A 75 42 -38 0 1 735 1015"
          fill="none"
          stroke="#0284C7"
          strokeWidth="7"
          strokeLinecap="round"
          markerEnd="url(#arrowBlue)"
        />
        <path
          d="M 480 880 A 75 42 -38 0 1 565 805"
          fill="none"
          stroke="#D97706"
          strokeWidth="7"
          strokeLinecap="round"
          markerEnd="url(#arrowGold)"
        />

        {/* Präzise Bauteil-Leader-Lines */}
        <polyline points="235,620 110,540" fill="none" stroke="#0F172A" strokeWidth="3.5" />
        <circle cx="235" cy="620" r="8" fill="#0F172A" />

        <polyline points="560,990 120,1135" fill="none" stroke="#0284C7" strokeWidth="3.5" />
        <circle cx="560" cy="990" r="8" fill="#0284C7" />

        <polyline points="615,1055 955,950" fill="none" stroke="#D97706" strokeWidth="3.5" />
        <circle cx="615" cy="1055" r="8" fill="#D97706" />
      </svg>

      {/* Editorial Header */}
      <div style={{position: 'absolute', top: 76, left: 68, right: 68}}>
        <div style={{fontFamily: FONT_MONO, fontSize: 24, fontWeight: 800, color: '#D97706', letterSpacing: 2.5}}>
          2D / 3D HYBRID · ZWEIWELLEN-KREISLAUF
        </div>
        <div style={{fontSize: 64, fontWeight: 900, lineHeight: 1.04, marginTop: 10, letterSpacing: -1.5}}>
          TURBINE TREIBT FAN
        </div>
      </div>

      {/* Präzise Beschriftungs-Chips (HD-Hohlwelle vs. ND-Innenwelle) */}
      <div
        style={{
          position: 'absolute',
          left: 68,
          top: 455,
          background: '#0F172A',
          color: '#FFFFFF',
          padding: '12px 22px',
          borderRadius: 14,
          fontSize: 24,
          fontWeight: 800,
        }}
      >
        FRONT-FAN (22 BLÄTTER)
      </div>

      <div
        style={{
          position: 'absolute',
          left: 68,
          top: 1145,
          background: '#FFFFFF',
          color: '#0369A1',
          padding: '16px 24px',
          borderRadius: 18,
          fontSize: 24,
          fontWeight: 900,
          border: '3px solid #0284C7',
          boxShadow: '0 12px 30px rgba(2,132,199,0.14)',
        }}
      >
        HD-HOHLWELLE (AUSSEN)
        <div style={{fontSize: 19, fontWeight: 600, color: '#475569', marginTop: 4}}>
          treibt Hochdruck-Verdichter
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          right: 54,
          top: 840,
          background: '#FFFFFF',
          color: '#B45309',
          padding: '16px 24px',
          borderRadius: 18,
          fontSize: 24,
          fontWeight: 900,
          border: '3px solid #D97706',
          boxShadow: '0 12px 30px rgba(217,119,6,0.14)',
        }}
      >
        ND-INNENWELLE (GOLD)
        <div style={{fontSize: 19, fontWeight: 600, color: '#475569', marginTop: 4}}>
          läuft innen zum Fan durch
        </div>
      </div>

      {/* Unterer Kreislauf-Balken */}
      <div
        style={{
          position: 'absolute',
          left: 68,
          right: 68,
          bottom: 120,
          background: '#0F172A',
          color: '#FFFFFF',
          borderRadius: 24,
          padding: '26px 34px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: 28,
          fontWeight: 900,
        }}
      >
        <span style={{color: '#FB923C'}}>TURBINE</span>
        <span style={{color: '#F7C948'}}>→</span>
        <span style={{color: '#F7C948'}}>KONZENTRISCHE WELLEN</span>
        <span style={{color: '#F7C948'}}>→</span>
        <span style={{color: '#38BDF8'}}>VERDICHTER &amp; FAN</span>
      </div>
    </AbsoluteFill>
  );
};
