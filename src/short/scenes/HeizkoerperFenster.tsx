import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {type Beats} from '../../world/kit';
import {Heading, Marker} from '../../frame/Frame';

// Blender-3D-Short: "Warum hängt der Heizkörper unter dem Fenster?"
// Videoquelle: public/shorts/2026-11-23_heizkoerper-fenster/blender.mp4 (gerendert in Blender EEVEE)

export const HeizkoerperFensterScene: React.FC<{beats: Beats; width: number; height: number; theme?: 'dark' | 'light'}> = ({beats, theme = 'light'}) => {
  const f = useCurrentFrame();
  const b = (k: string, fb: number) => beats[k] ?? fb;

  const T = {
    frage: 0,
    kalt: b('kalt', 110),
    walze: b('walze', 200),
    ende: b('walze@gleichmäßig', 285),
  };

  return (
    <AbsoluteFill style={{background: '#f2f0ec'}}>
      <OffthreadVideo
        src={staticFile('shorts/2026-11-23_heizkoerper-fenster/blender.mp4')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {/* Zwischenüberschrift oben */}
      {f < T.kalt ? <Heading theme={theme} text="Heizkörper am [Fenster]" /> :
        f < T.walze ? <Heading theme={theme} text="1 · [Kaltluft] fällt ab" from={T.kalt} /> :
        f < T.ende ? <Heading theme={theme} text="2 · [Wärmewalze]" from={T.walze} /> :
        <Heading theme={theme} text="Gleichmäßige [Raumwärme]" from={T.ende} />}

      {/* Dezente Bauteil-Markierungen */}
      <Marker theme={theme} x={450} y={540} show={T.kalt} hide={T.walze - 6} side="right">Kaltes Glas</Marker>
      <Marker theme={theme} x={450} y={1020} show={T.walze} hide={T.ende + 20} side="right">Heizkörper</Marker>
    </AbsoluteFill>
  );
};
