import React, {useMemo} from 'react';
import * as THREE from 'three';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {Environment, RoundedBox} from '@react-three/drei';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Bloom, EffectComposer, ToneMapping} from '@react-three/postprocessing';
import {ToneMappingMode} from 'postprocessing';
import {hdriUrl} from '../../world/assets';
import {type Beats, type V3, mix3} from '../../world/kit';
import {Heading, Marker} from '../../frame/Frame';

// Aufzug-Fangbremse in 3D (Nacht-Welt im Stil von docs/bildwelten/wie-shorts/):
// Aufgeschnittenes Haus mit warmen Zimmern, Glaskabine mit Rahmen & Geländer,
// sichtbare Seilrolle + Doppelseil, verglaster Fliehkraftregler mit Federn,
// transparenter Bremskeil-Block mit Cyan-Gestänge an der Stahlschiene.

const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const ease = Easing.bezier(0.45, 0, 0.2, 1);
const ramp = (f: number, a: number, d = 16) => interpolate(f, [a, a + Math.max(1, d)], [0, 1], {...cl, easing: ease});

const NIGHT = '#0d182e';
const STEEL = '#c0cbd8';
const DARK_STEEL = '#2b3444';
const RAIL = '#9aa8ba';
const CYAN = '#3ce2ff';
const ORANGE = '#ff7b24';
const RED = '#ff3b1f';

type Shot = {pos: V3; target: V3};
const SHOTS: Record<string, Shot> = {
  wide: {pos: [0.35, 0.42, 3.35], target: [0.02, 0.28, 0]},
  regler: {pos: [0.68, 1.24, 1.48], target: [0.46, 1.18, 0]},
  keile: {pos: [0.36, -0.34, 1.55], target: [0.16, -0.36, 0]},
  end: {pos: [0.45, 0.36, 3.15], target: [0.02, 0.22, 0]},
};

const projectTo = (p: V3, cam: Shot): [number, number] => {
  const c = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.01, 20);
  c.position.set(...cam.pos);
  c.lookAt(...cam.target);
  c.updateMatrixWorld();
  const v = new THREE.Vector3(...p).project(c);
  return [(v.x + 1) * 540, (1 - v.y) * 960];
};

const Rig: React.FC<{pos: V3; target: V3}> = ({pos, target}) => {
  const camera = useThree((s) => s.camera);
  camera.position.set(...pos);
  camera.lookAt(...target);
  return null;
};

/* ---------- Aufgeschnittenes Haus & Schacht ---------- */
const BuildingAndShaft: React.FC = () => {
  const floors = [-0.65, 0.05, 0.75];
  return (
    <group>
      {/* Schacht-Rückwand (gut sichtbar, nicht schwarz) */}
      <mesh position={[0, 0.32, -0.34]} receiveShadow>
        <boxGeometry args={[0.92, 3.1, 0.04]} />
        <meshStandardMaterial color="#1f2f4d" roughness={0.85} metalness={0.12} />
      </mesh>
      {/* Schacht-Seitenwände (Schnittkanten) */}
      {[-0.44, 0.44].map((x) => (
        <mesh key={x} position={[x, 0.28, -0.15]} receiveShadow>
          <boxGeometry args={[0.04, 2.95, 0.38]} />
          <meshStandardMaterial color="#425068" roughness={0.75} metalness={0.15} />
        </mesh>
      ))}

      {/* Warme Zimmer links & rechts (wie 02-schacht.jpeg) */}
      {[-0.86, 0.86].map((rx, sideIdx) => (
        <group key={sideIdx}>
          {floors.map((fy, fi) => (
            <group key={fi} position={[rx, fy, -0.18]}>
              {/* Zimmer-Rückwand */}
              <mesh position={[0, 0.28, -0.14]}>
                <boxGeometry args={[0.78, 0.58, 0.03]} />
                <meshStandardMaterial color="#5c4636" roughness={0.9} />
              </mesh>
              {/* Bodenplatte */}
              <mesh position={[0, 0, 0.04]}>
                <boxGeometry args={[0.8, 0.035, 0.36]} />
                <meshStandardMaterial color="#7a593e" roughness={0.8} />
              </mesh>
              {/* Warmes Zimmerlicht-Panel / Türrahmen */}
              <mesh position={[sideIdx === 0 ? 0.14 : -0.14, 0.24, -0.11]}>
                <boxGeometry args={[0.18, 0.38, 0.02]} />
                <meshStandardMaterial color="#ffb86c" emissive="#ff9f43" emissiveIntensity={0.45} roughness={0.6} />
              </mesh>
              {/* Stehlampe */}
              <mesh position={[sideIdx === 0 ? -0.18 : 0.18, 0.16, 0.02]}>
                <cylinderGeometry args={[0.01, 0.01, 0.26, 8]} />
                <meshStandardMaterial color="#2a2d34" />
              </mesh>
              <mesh position={[sideIdx === 0 ? -0.18 : 0.18, 0.3, 0.02]}>
                <coneGeometry args={[0.055, 0.08, 12]} />
                <meshStandardMaterial color="#ffe4b5" emissive="#ffc46b" emissiveIntensity={0.9} />
              </mesh>
            </group>
          ))}
        </group>
      ))}

      {/* Zwei helle T-Führungsschienen */}
      {[-0.35, 0.35].map((x) => (
        <group key={x} position={[x, 0.28, 0]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.042, 2.9, 0.05]} />
            <meshStandardMaterial color={RAIL} metalness={0.75} roughness={0.28} />
          </mesh>
          <mesh position={[x < 0 ? 0.024 : -0.024, 0, 0]}>
            <boxGeometry args={[0.018, 2.9, 0.018]} />
            <meshStandardMaterial color="#d8e2ee" metalness={0.85} roughness={0.2} />
          </mesh>
        </group>
      ))}

      {/* Oberer Maschinenraum-Träger + Treibscheibe (Seilrolle) */}
      <mesh position={[0.06, 1.56, -0.05]} castShadow>
        <boxGeometry args={[1.35, 0.08, 0.42]} />
        <meshStandardMaterial color={DARK_STEEL} metalness={0.6} roughness={0.4} />
      </mesh>
      <group position={[0, 1.44, 0]}>
        <mesh rotation-x={Math.PI / 2}>
          <cylinderGeometry args={[0.11, 0.11, 0.055, 28]} />
          <meshStandardMaterial color={STEEL} metalness={0.82} roughness={0.24} />
        </mesh>
        <mesh rotation-x={Math.PI / 2}>
          <cylinderGeometry args={[0.045, 0.045, 0.075, 18]} />
          <meshStandardMaterial color={DARK_STEEL} metalness={0.7} roughness={0.35} />
        </mesh>
      </group>
    </group>
  );
};

/* ---------- Fliehkraftregler oben (wie 04-fliehkraftregler.jpeg) ---------- */
const Governor: React.FC<{spin: number; spread: number; locked: number}> = ({spin, spread, locked}) => {
  return (
    <group position={[0.48, 1.18, 0]}>
      {/* Haltekonsole */}
      <mesh position={[0, 0.18, -0.05]}>
        <boxGeometry args={[0.12, 0.34, 0.04]} />
        <meshStandardMaterial color="#4a586e" metalness={0.7} roughness={0.35} />
      </mesh>
      {/* Äußerer Sperrkranz */}
      <mesh>
        <torusGeometry args={[0.165, 0.014, 12, 36]} />
        <meshStandardMaterial
          color={locked > 0.1 ? ORANGE : '#5a687d'}
          emissive={ORANGE}
          emissiveIntensity={locked * 1.1}
          metalness={0.75}
          roughness={0.28}
        />
      </mesh>
      {/* Sperrklinke rechts am Rand */}
      <mesh position={[0.175, 0.03, 0.01]} rotation-z={-0.35 + locked * 0.4}>
        <boxGeometry args={[0.045, 0.022, 0.03]} />
        <meshStandardMaterial color={locked > 0.1 ? ORANGE : STEEL} emissive={ORANGE} emissiveIntensity={locked * 1.4} metalness={0.8} roughness={0.25} />
      </mesh>

      {/* Rotierendes Reglerrad */}
      <group rotation-z={spin}>
        <mesh>
          <torusGeometry args={[0.125, 0.018, 14, 36]} />
          <meshStandardMaterial color={STEEL} metalness={0.85} roughness={0.22} />
        </mesh>
        {/* Transparente Glasscheibe */}
        <mesh>
          <cylinderGeometry args={[0.12, 0.12, 0.012, 32]} />
          <meshStandardMaterial color="#a8c8f0" transparent opacity={0.18} metalness={0.2} roughness={0.15} />
        </mesh>
        {/* Nabe */}
        <mesh rotation-x={Math.PI / 2}>
          <cylinderGeometry args={[0.032, 0.032, 0.04, 20]} />
          <meshStandardMaterial color="#6e7c91" metalness={0.8} roughness={0.25} />
        </mesh>
        {/* 2 Fliehgewichte + Federn */}
        {[-1, 1].map((side) => (
          <group key={side}>
            {/* Feder */}
            <mesh position={[side * 0.048, 0, 0.015]} rotation-z={Math.PI / 2}>
              <cylinderGeometry args={[0.008, 0.008, 0.045, 10]} />
              <meshStandardMaterial color="#9aa6b5" metalness={0.85} roughness={0.25} />
            </mesh>
            {/* Ausklappender Arm + leuchtendes Gewicht */}
            <group rotation-z={side * (0.15 + spread * 0.65)}>
              <mesh position={[side * 0.07, 0, 0.022]}>
                <boxGeometry args={[0.07, 0.016, 0.014]} />
                <meshStandardMaterial color={ORANGE} emissive={ORANGE} emissiveIntensity={0.45 + locked * 0.8} metalness={0.4} roughness={0.3} />
              </mesh>
              <mesh position={[side * 0.115, 0, 0.022]}>
                <cylinderGeometry args={[0.022, 0.022, 0.024, 16]} />
                <meshStandardMaterial color={ORANGE} emissive={ORANGE} emissiveIntensity={0.7 + locked * 1.1} metalness={0.35} roughness={0.25} />
              </mesh>
            </group>
          </group>
        ))}
      </group>
    </group>
  );
};

/* ---------- Echte Glaskabine + transparenter Bremskeil-Block (wie 02-schacht & 05-bremskeil) ---------- */
const CabinAndBrakes: React.FC<{y: number; keil: number; glow: number}> = ({y, keil, glow}) => {
  const wedgeSlide = keil * 0.048;
  const wedgeIn = keil * 0.022;
  return (
    <group position={[0, y, 0]}>
      {/* Kabinenboden & Dach (Metallrahmen) */}
      <mesh position={[0, -0.26, 0]} castShadow>
        <boxGeometry args={[0.56, 0.045, 0.42]} />
        <meshStandardMaterial color="#3c4657" metalness={0.75} roughness={0.3} />
      </mesh>
      <mesh position={[0, 0.26, 0]} castShadow>
        <boxGeometry args={[0.56, 0.04, 0.42]} />
        <meshStandardMaterial color="#3c4657" metalness={0.75} roughness={0.3} />
      </mesh>
      {/* Brüstung unten */}
      <mesh position={[0, -0.14, -0.18]}>
        <boxGeometry args={[0.52, 0.2, 0.02]} />
        <meshStandardMaterial color="#4e5b70" metalness={0.5} roughness={0.4} />
      </mesh>
      {/* Rückwand der Kabine (warm beleuchtet, nicht überstrahlt) */}
      <mesh position={[0, 0.01, -0.19]}>
        <boxGeometry args={[0.52, 0.48, 0.02]} />
        <meshStandardMaterial color="#d9c6a5" emissive="#ffb966" emissiveIntensity={0.22} roughness={0.7} />
      </mesh>
      {/* 4 schlanke Eckpfosten */}
      {[-0.255, 0.255].map((px) =>
        [-0.185, 0.185].map((pz) => (
          <mesh key={`${px}_${pz}`} position={[px, 0, pz]}>
            <boxGeometry args={[0.028, 0.52, 0.028]} />
            <meshStandardMaterial color={STEEL} metalness={0.8} roughness={0.25} />
          </mesh>
        )),
      )}
      {/* Glasfront (dezent, durchsichtig!) */}
      <mesh position={[0, 0, 0.19]}>
        <boxGeometry args={[0.49, 0.48, 0.008]} />
        <meshStandardMaterial color="#cce4ff" transparent opacity={0.14} metalness={0.1} roughness={0.1} />
      </mesh>
      {/* Handlauf + Lichtleiste oben in der Kabine */}
      <mesh position={[0, -0.02, -0.16]} rotation-z={Math.PI / 2}>
        <cylinderGeometry args={[0.009, 0.009, 0.44, 12]} />
        <meshStandardMaterial color={STEEL} metalness={0.9} roughness={0.2} />
      </mesh>
      <mesh position={[0, 0.23, 0]}>
        <boxGeometry args={[0.34, 0.012, 0.2]} />
        <meshStandardMaterial color="#fff1d6" emissive="#ffd28a" emissiveIntensity={0.85} />
      </mesh>
      {/* Seilaufhängung (Bügel auf dem Dach) */}
      <mesh position={[0, 0.305, 0]}>
        <boxGeometry args={[0.14, 0.05, 0.08]} />
        <meshStandardMaterial color={STEEL} metalness={0.8} roughness={0.28} />
      </mesh>

      {/* Fanggestänge oben rechts → zum Bremsblock */}
      <mesh position={[0.17, 0.31, 0]}>
        <boxGeometry args={[0.34, 0.016, 0.016]} />
        <meshStandardMaterial color={CYAN} emissive={CYAN} emissiveIntensity={0.75} />
      </mesh>

      {/* Transparenter Bremskeil-Block rechts an der Stahlschiene (wie 05-bremskeil.jpeg) */}
      <group position={[0.315, -0.22, 0]}>
        {/* Glasgehäuse */}
        <RoundedBox args={[0.13, 0.14, 0.1]} radius={0.01} smoothness={2}>
          <meshStandardMaterial color="#b8d0e8" transparent opacity={0.28} roughness={0.2} metalness={0.1} />
        </RoundedBox>
        {/* Leuchtend oranger Bremskeil innen */}
        <mesh position={[-0.01 + wedgeIn, -0.015 + wedgeSlide, 0]} rotation-z={0.28}>
          <boxGeometry args={[0.042, 0.085, 0.048]} />
          <meshStandardMaterial
            color={ORANGE}
            emissive={glow > 0.1 ? RED : ORANGE}
            emissiveIntensity={0.65 + glow * 1.4}
            roughness={0.3}
          />
        </mesh>
        {/* Cyan-Hebelgestänge am Block */}
        <mesh position={[-0.04, -0.055, 0.055]}>
          <boxGeometry args={[0.09, 0.016, 0.016]} />
          <meshStandardMaterial color={CYAN} emissive={CYAN} emissiveIntensity={0.9} />
        </mesh>
        <mesh position={[-0.08, -0.02 + wedgeSlide * 0.6, 0.055]}>
          <boxGeometry args={[0.016, 0.08, 0.016]} />
          <meshStandardMaterial color={CYAN} emissive={CYAN} emissiveIntensity={0.9} />
        </mesh>
        {/* Reibungsfunken an der Schiene */}
        {glow > 0.08 ? (
          <mesh position={[0.032, 0.02, 0.02]} scale={glow}>
            <sphereGeometry args={[0.02, 12, 10]} />
            <meshStandardMaterial color={ORANGE} emissive={ORANGE} emissiveIntensity={2.0} transparent opacity={0.9} />
          </mesh>
        ) : null}
      </group>

      {/* Zweiter Bremskeil links symmetrisch */}
      <group position={[-0.315, -0.22, 0]}>
        <RoundedBox args={[0.11, 0.13, 0.09]} radius={0.01} smoothness={2}>
          <meshStandardMaterial color="#b8d0e8" transparent opacity={0.25} roughness={0.2} />
        </RoundedBox>
        <mesh position={[0.01 - wedgeIn, -0.015 + wedgeSlide, 0]} rotation-z={-0.28}>
          <boxGeometry args={[0.038, 0.08, 0.044]} />
          <meshStandardMaterial color={ORANGE} emissive={ORANGE} emissiveIntensity={0.55 + glow * 1.2} />
        </mesh>
      </group>
    </group>
  );
};

/* ---------- Szene ---------- */
export const AufzugFangbremseScene: React.FC<{beats: Beats; width: number; height: number; theme?: 'dark' | 'light'}> = ({beats, width, height}) => {
  const f = useCurrentFrame();
  const b = (k: string, fb: number) => beats[k] ?? fb;

  const T = {
    frage: 0,
    riss: b('frage@reißt', 22),
    regler: b('regler', 130),
    ausschlag: b('regler@schlägt', 210),
    keile: b('keile', 270),
    fest: b('keile@fest', 320),
    ende: b('keile@ohne', 390),
  };

  const order: [number, string][] = [
    [T.frage, 'wide'],
    [T.regler, 'regler'],
    [T.keile, 'keile'],
    [T.ende, 'end'],
  ];
  let cam: Shot = SHOTS.wide;
  for (let i = 1; i < order.length; i++) {
    const [t0, k] = order[i];
    if (f < t0 - 6) break;
    const p = ramp(f, t0 - 6, 22);
    cam = {pos: mix3(cam.pos, SHOTS[k].pos, p), target: mix3(cam.target, SHOTS[k].target, p)};
  }
  const drift = Math.sin(f / 40) * 0.022;
  cam = {pos: [cam.pos[0] + drift, cam.pos[1] + drift * 0.3, cam.pos[2]], target: cam.target};

  const snapped = ramp(f, T.riss, 6);
  const drop = ramp(f, T.riss + 4, Math.max(24, T.fest - T.riss));
  const caught = ramp(f, T.fest, 10);
  const bounce = caught > 0 && caught < 1 ? Math.sin(caught * Math.PI * 2) * 0.012 * (1 - caught) : 0;
  const cabY = 0.1 - drop * 0.26 + bounce;

  const spinSpeed = 0.05 + 0.24 * drop * (1 - caught);
  const spin = f < T.fest ? f * spinSpeed : T.fest * spinSpeed;
  const spread = ramp(f, T.ausschlag - 10, 18);
  const locked = ramp(f, T.ausschlag + 6, 10);
  const keil = ramp(f, T.keile, 18);
  const glow = ramp(f, T.fest - 6, 12) * (1 - 0.4 * ramp(f, T.ende, 25));
  const sparkOn = ramp(f, T.riss, 4) * (1 - ramp(f, T.riss + 14, 10));

  const at = (p: V3) => projectTo(p, cam);
  const [sx, sy] = at([0, 0.72, 0]);
  const [rx, ry] = at([0.48, 1.18, 0.04]);
  const [kx, ky] = at([0.31, cabY - 0.22, 0.05]);
  const [gx, gy] = at([0.35, cabY - 0.02, 0.03]);

  // Höhe der oberen und unteren Tragseil-Hälften
  const topAnchor = 1.44;
  const snapY = 0.88;
  const cabRoof = cabY + 0.33;

  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <ThreeCanvas width={width} height={height} shadows camera={{fov: 30, position: SHOTS.wide.pos, near: 0.01, far: 20}} gl={{antialias: true}}>
        <Rig {...cam} />
        <color attach="background" args={[NIGHT]} />
        <fog attach="fog" args={[NIGHT, 4.2, 9]} />
        <Environment files={hdriUrl('brown_photostudio_02')} environmentIntensity={0.62} />
        <hemisphereLight args={['#8eb4ff', '#1e2c48', 1.15]} />
        <directionalLight position={[-1.6, 2.4, 2.2]} color="#dbe8ff" intensity={1.55} castShadow />
        <directionalLight position={[1.8, 0.8, 2.4]} color="#b8d0ff" intensity={0.85} />
        <pointLight position={[0, cabY + 0.12, 0.35]} color="#ffd89b" intensity={0.75} distance={2.5} />

        <BuildingAndShaft />
        <Governor spin={spin} spread={spread} locked={locked} />
        <CabinAndBrakes y={cabY} keil={keil} glow={glow} />

        {/* Sichtbares Doppel-Tragseil (reißt bei T.riss mit klarer Lücke) */}
        {[-0.028, 0.028].map((rxOff) => {
          const upperBottom = snapY + snapped * 0.28;
          const upperH = Math.max(0.05, topAnchor - upperBottom);
          const lowerTop = snapY - snapped * 0.25;
          const lowerH = Math.max(0.02, lowerTop - cabRoof);
          return (
            <group key={rxOff}>
              <mesh position={[rxOff, (topAnchor + upperBottom) / 2, 0]}>
                <cylinderGeometry args={[0.012, 0.012, upperH, 10]} />
                <meshStandardMaterial color="#d4dde8" metalness={0.85} roughness={0.22} />
              </mesh>
              {lowerTop > cabRoof + 0.02 ? (
                <mesh position={[rxOff, (lowerTop + cabRoof) / 2, 0]}>
                  <cylinderGeometry args={[0.012, 0.012, lowerH, 10]} />
                  <meshStandardMaterial color="#d4dde8" metalness={0.85} roughness={0.22} />
                </mesh>
              ) : null}
            </group>
          );
        })}

        {/* Funkenblitz beim Seilriss */}
        {sparkOn > 0.05 ? (
          <mesh position={[0, snapY, 0.02]} scale={sparkOn}>
            <sphereGeometry args={[0.04, 12, 10]} />
            <meshStandardMaterial color={ORANGE} emissive={ORANGE} emissiveIntensity={2.5} transparent opacity={0.9} />
          </mesh>
        ) : null}

        {/* Zweites Seil (Reglerseil, cyan leuchtend, rechte Seite) */}
        <mesh position={[0.48, (1.18 + cabY + 0.31) / 2, 0]}>
          <cylinderGeometry args={[0.007, 0.007, Math.abs(1.18 - (cabY + 0.31)), 10]} />
          <meshStandardMaterial color={CYAN} emissive={CYAN} emissiveIntensity={0.8} />
        </mesh>

        <EffectComposer multisampling={4}>
          <Bloom mipmapBlur luminanceThreshold={0.92} luminanceSmoothing={0.2} intensity={0.45} />
          <ToneMapping mode={ToneMappingMode.NEUTRAL} />
        </EffectComposer>
      </ThreeCanvas>

      {/* Zwischenüberschrift */}
      {f < T.regler ? <Heading theme="dark" text="Seilriss im [Aufzug]" /> :
        f < T.keile ? <Heading theme="dark" text="1 · [Fliehkraftregler]" from={T.regler} /> :
        f < T.ende ? <Heading theme="dark" text="2 · [Bremskeile]" from={T.keile} /> :
        <Heading theme="dark" text="Sicher ohne [Strom]" from={T.ende} />}

      {/* Bauteil-Markierungen */}
      <Marker theme="dark" x={sx} y={sy} show={T.riss} hide={T.regler - 4} side="left">Tragseil</Marker>
      <Marker theme="dark" x={rx} y={ry} show={T.regler + 8} hide={T.keile - 4} side="left">Fliehkraftregler</Marker>
      <Marker theme="dark" x={kx} y={ky} show={T.keile + 6} hide={T.ende + 20} side="left">Bremskeil</Marker>
      <Marker theme="dark" x={gx} y={gy} show={T.fest} hide={T.ende + 20} side="left">Stahlschiene</Marker>
    </AbsoluteFill>
  );
};
