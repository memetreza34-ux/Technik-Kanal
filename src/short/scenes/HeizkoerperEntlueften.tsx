import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {type Beats} from '../../world/kit';
import {Heading, Marker} from '../../frame/Frame';

// Blender-3D-Short (64 s): "Warum bleibt der Heizkörper oben kalt und gluckert?"
// Videoquelle: public/shorts/2026-11-28_heizkoerper-entlueften/blender.mp4

export const HeizkoerperEntlueftenScene: React.FC<{beats: Beats; width: number; height: number; theme?: 'dark' | 'light'}> = ({beats, theme = 'light'}) => {
  const f = useCurrentFrame();
  const b = (k: string, fb: number) => beats[k] ?? fb;

  const T = {
    frage: 0,
    luft: b('luft', 255),
    sperre: b('sperre', 595),
    entlueften: b('entlueften', 945),
    druck: b('druck', 1290),
    tipp: b('tipp', 1620),
  };

  return (
    <AbsoluteFill style={{background: '#f2f0ec'}}>
      <OffthreadVideo
        src={staticFile('shorts/2026-11-28_heizkoerper-entlueften/blender.mp4')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {f < T.luft ? <Heading theme={theme} text="Oben kalt & [gluckert]?" /> :
        f < T.sperre ? <Heading theme={theme} text="1 · [Luftblasen] steigen auf" from={T.luft} /> :
        f < T.entlueften ? <Heading theme={theme} text="2 · [Luftpolster] blockiert" from={T.sperre} /> :
        f < T.druck ? <Heading theme={theme} text="3 · Ventil [entlüften]" from={T.entlueften} /> :
        f < T.tipp ? <Heading theme={theme} text="4 · [Manometer] prüfen" from={T.druck} /> :
        <Heading theme={theme} text="Komplett [durchströmt]" from={T.tipp} />}

      <Marker theme={theme} x={540} y={640} show={T.sperre + 30} hide={T.entlueften - 10} side="left">Luftpolster</Marker>
      <Marker theme={theme} x={540} y={960} show={T.sperre + 50} hide={T.entlueften - 10} side="left">Warmwasser</Marker>
      <Marker theme={theme} x={560} y={840} show={T.entlueften + 30} hide={T.druck - 10} side="left">Entlüftungsventil</Marker>
      <Marker theme={theme} x={520} y={880} show={T.druck + 40} hide={T.tipp - 10} side="right">Grüner Bereich</Marker>
    </AbsoluteFill>
  );
};
