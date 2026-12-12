import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {type Beats} from '../../world/kit';
import {Heading, Marker} from '../../frame/Frame';

// Blender-3D-Short (64 s): "Wie bremst ein ICE mit Magneten ohne Berührung?"
// Videoquelle: public/shorts/2026-11-28_wirbelstrombremse/blender.mp4

export const WirbelstrombremseScene: React.FC<{beats: Beats; width: number; height: number; theme?: 'dark' | 'light'}> = ({beats, theme = 'dark'}) => {
  const f = useCurrentFrame();
  const b = (k: string, fb: number) => beats[k] ?? fb;

  const T = {
    frage: 0,
    scheibe: b('scheibe', 246),
    magnet: b('magnet', 403),
    pole: b('pole', 632),
    wirbel: b('wirbel', 913),
    gegenfeld: b('gegenfeld', 1174),
    waerme: b('waerme', 1434),
    fazit: b('fazit', 1701),
  };

  return (
    <AbsoluteFill style={{background: '#081124'}}>
      <OffthreadVideo
        src={staticFile('shorts/2026-11-28_wirbelstrombremse/blender.mp4')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {f < T.scheibe ? <Heading theme={theme} text="Bremsen ohne [Berührung]?" /> :
        f < T.magnet ? <Heading theme={theme} text="Scheibenbremse [verglüht]" from={T.scheibe} /> :
        f < T.pole ? <Heading theme={theme} text="1 · [7 mm] Luftspalt" from={T.magnet} /> :
        f < T.wirbel ? <Heading theme={theme} text="2 · [Nord & Süd] Pole" from={T.pole} /> :
        f < T.gegenfeld ? <Heading theme={theme} text="3 · [Wirbelströme] im Stahl" from={T.wirbel} /> :
        f < T.waerme ? <Heading theme={theme} text="4 · [Gegenfeld] bremst" from={T.gegenfeld} /> :
        f < T.fazit ? <Heading theme={theme} text="5 · Energie wird [Wärme]" from={T.waerme} /> :
        <Heading theme={theme} text="Physik statt [Reibung]" from={T.fazit} />}

      <Marker theme={theme} x={560} y={890} show={T.scheibe + 15} hide={T.magnet - 8} side="left">Glühende Bremsscheibe</Marker>
      <Marker theme={theme} x={540} y={920} show={T.magnet + 25} hide={T.pole - 8} side="right">7 mm Luftspalt</Marker>
      <Marker theme={theme} x={520} y={840} show={T.pole + 25} hide={T.wirbel - 8} side="left">Magnetfelder</Marker>
      <Marker theme={theme} x={540} y={960} show={T.wirbel + 25} hide={T.gegenfeld - 8} side="right">Wirbelströme</Marker>
      <Marker theme={theme} x={540} y={920} show={T.gegenfeld + 25} hide={T.waerme - 8} side="left">Gegen-Magnetfeld</Marker>
    </AbsoluteFill>
  );
};
