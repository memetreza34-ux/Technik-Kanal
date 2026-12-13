import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {type Beats} from '../../world/kit';
import {Heading, Marker} from '../../frame/Frame';

// Blender-3D-Short (61 s): "Warum wird eine Steckdose beim E-Auto-Laden heiß?"
// Videoquelle: public/shorts/2026-11-24_steckdose-dauerlast/blender.mp4

export const SteckdoseDauerlastScene: React.FC<{beats: Beats; width: number; height: number; theme?: 'dark' | 'light'}> = ({beats, theme = 'light'}) => {
  const f = useCurrentFrame();
  const b = (k: string, fb: number) => beats[k] ?? fb;

  const T = {
    frage: 0,
    vergleich: b('vergleich', 255),
    kontakt: b('kontakt', 780),
    teufelskreis: b('teufelskreis', 1200),
    loesung: b('loesung', 1560),
  };

  return (
    <AbsoluteFill style={{background: '#f2f0ec'}}>
      <OffthreadVideo
        src={staticFile('shorts/2026-11-24_steckdose-dauerlast/blender.mp4')}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />

      {f < T.vergleich ? <Heading theme={theme} text="3.600 Watt [Dauerlast]?" /> :
        f < T.kontakt ? <Heading theme={theme} text="1 · Spitze vs. [Dauerlast]" from={T.vergleich} /> :
        f < T.teufelskreis ? <Heading theme={theme} text="2 · [Übergangswiderstand]" from={T.kontakt} /> :
        f < T.loesung ? <Heading theme={theme} text="3 · [Teufelskreis] Hitze" from={T.teufelskreis} /> :
        <Heading theme={theme} text="Lösung: [CEE / Wallbox]" from={T.loesung} />}

      <Marker theme={theme} x={520} y={840} show={T.kontakt + 30} hide={T.teufelskreis - 10} side="right">Messing-Federkontakt</Marker>
      <Marker theme={theme} x={520} y={960} show={T.teufelskreis + 20} hide={T.loesung - 10} side="right">Kontakt weitet sich</Marker>
      <Marker theme={theme} x={560} y={860} show={T.loesung + 30} hide={T.loesung + 240} side="right">Große Kontaktfläche</Marker>
    </AbsoluteFill>
  );
};
