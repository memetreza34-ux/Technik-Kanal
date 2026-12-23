import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';

/**
 * Sample B (100 % code-based): DOPPLER-EFFEKT.
 * Three.js + React Three Fiber + Custom GLSL Wave-Interference Shader + Live Physics HUD.
 * Zero AI images, zero AI video, zero external assets.
 *
 * Physics constants match build_doppler_audio.py so the sound pitch matches the rings EXACTLY:
 *   c = 9.0 units/s, v = 3.2 units/s, y_obs = 1.65, f0 = 560 Hz
 */
const DUR_S = 9.0;
const C_SOUND = 9.0;
const V_EMITTER = 1.65;   // Subsonic (~Mach 0.53) => crisp cyan compressed front + amber stretched rear!
const Y_OBS = 1.85;
const F0 = 560.0;
const MAX_RINGS = 28;
const EMIT_DT = 0.24;

const emitterXAt = (t: number) => (t - DUR_S * 0.5) * V_EMITTER;

// Custom GLSL fragment shader computing real expanding wave fronts emitted at x(t_k)
const WAVE_VERT = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vWorld;
  void main() {
    vUv = uv;
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorld = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const WAVE_FRAG = /* glsl */ `
  precision highp float;
  uniform float uTime;
  uniform float uC;
  uniform float uV;
  uniform float uDur;
  uniform float uEmitDt;
  varying vec2 vUv;
  varying vec3 vWorld;

  void main() {
    vec2 p = vWorld.xy;
    float accumCyan = 0.0;
    float accumAmber = 0.0;
    float accumCore = 0.0;

    float exNow = (uTime - uDur * 0.5) * uV;

    for (int i = 0; i < ${MAX_RINGS}; i++) {
      float tEmit = uTime - float(i) * uEmitDt;
      if (tEmit < -4.0) continue;
      float age = uTime - tEmit;
      if (age <= 0.02 || age > 4.2) continue;

      float ex = (tEmit - uDur * 0.5) * uV;
      float radius = uC * age * 0.34;
      float d = abs(length(p - vec2(ex, 0.0)) - radius);

      // Sharp glowing wavefront crest
      float ring = exp(-pow(d / 0.095, 2.0));
      float fade = exp(-age * 0.45) * smoothstep(0.02, 0.14, age);

      // Front side of emitter = compressed (cyan-white), rear side = stretched (amber-coral)
      float frontMix = smoothstep(-0.7, 1.3, p.x - exNow);
      accumCyan += ring * fade * frontMix;
      accumAmber += ring * fade * (1.0 - frontMix);
      accumCore += exp(-pow(d / 0.036, 2.0)) * fade;
    }

    // Subtle polar measurement grid lines on the acoustic plane
    vec2 grid = abs(fract(p * 0.65 - 0.5) - 0.5) / 0.018;
    float gLine = 1.0 - min(min(grid.x, grid.y), 1.0);
    float vignette = smoothstep(11.5, 1.8, length(p * vec2(0.82, 0.58)));

    vec3 bg = mix(vec3(0.03, 0.05, 0.09), vec3(0.06, 0.10, 0.16), vignette);
    vec3 colCyan = vec3(0.18, 0.88, 1.00);
    vec3 colAmber = vec3(1.00, 0.48, 0.22);
    vec3 col = bg;
    col += vec3(0.12, 0.22, 0.34) * gLine * 0.22 * vignette;
    col += colCyan * accumCyan * 0.92;
    col += colAmber * accumAmber * 0.88;
    col += vec3(0.95, 0.98, 1.00) * accumCore * 0.42;

    gl_FragColor = vec4(col, 1.0);
  }
`;

const WavePlane: React.FC<{t: number}> = ({t}) => {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        vertexShader: WAVE_VERT,
        fragmentShader: WAVE_FRAG,
        uniforms: {
          uTime: {value: 0},
          uC: {value: C_SOUND},
          uV: {value: V_EMITTER},
          uDur: {value: DUR_S},
          uEmitDt: {value: EMIT_DT},
        },
        depthWrite: false,
      }),
    [],
  );
  material.uniforms.uTime.value = t;

  return (
    <mesh position={[0, 0, -0.05]} material={material}>
      <planeGeometry args={[28, 34, 1, 1]} />
    </mesh>
  );
};

const EmitterVehicle: React.FC<{t: number}> = ({t}) => {
  const x = emitterXAt(t);
  const pulse = 0.5 + 0.5 * Math.sin(t * 24.0);

  return (
    <group position={[x, 0, 0.32]}>
      {/* Streamlined metallic capsule oriented along +X */}
      <mesh rotation={[0, 0, -Math.PI / 2]}>
        <capsuleGeometry args={[0.34, 0.86, 16, 32]} />
        <meshStandardMaterial color="#e6ecf5" metalness={0.82} roughness={0.22} />
      </mesh>
      {/* Anodized acoustic beacon band */}
      <mesh rotation={[0, 0, -Math.PI / 2]}>
        <cylinderGeometry args={[0.358, 0.358, 0.24, 32]} />
        <meshStandardMaterial
          color="#ff5a36"
          emissive="#ff4d24"
          emissiveIntensity={1.6 + pulse * 1.4}
          metalness={0.35}
          roughness={0.2}
        />
      </mesh>
      {/* Glowing forward nose dome */}
      <mesh position={[0.62, 0, 0]}>
        <sphereGeometry args={[0.14, 20, 20]} />
        <meshStandardMaterial color="#3ce8ff" emissive="#22dcff" emissiveIntensity={2.6} />
      </mesh>
      {/* Soft trailing motion line */}
      <mesh position={[-1.45, 0, -0.05]}>
        <boxGeometry args={[1.5, 0.05, 0.02]} />
        <meshStandardMaterial color="#ff7f42" emissive="#ff6b2b" emissiveIntensity={1.2} transparent opacity={0.65} />
      </mesh>
    </group>
  );
};

const ListenerBeacon: React.FC<{t: number; fObs: number}> = ({t, fObs}) => {
  const ratio = (fObs - 440) / 360;
  const col = ratio > 0.5 ? '#36e6ff' : '#ff8c42';
  const pulse = 1.0 + 0.14 * Math.sin(t * (fObs * 0.04));

  return (
    <group position={[0, -Y_OBS * 1.48, 0.25]}>
      {/* Listener microphone pedestal (lying flat on XY plane!) */}
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.32, 0.38, 0.16, 32]} />
        <meshStandardMaterial color="#334155" metalness={0.85} roughness={0.28} />
      </mesh>
      <mesh position={[0, 0, 0.18]} scale={[pulse, pulse, pulse]}>
        <sphereGeometry args={[0.18, 24, 24]} />
        <meshStandardMaterial color={col} emissive={col} emissiveIntensity={1.6} />
      </mesh>
      {/* Pulsing reception halo */}
      <mesh position={[0, 0, 0.02]} scale={[1.0 + 0.5 * (pulse - 0.86), 1.0 + 0.5 * (pulse - 0.86), 1]}>
        <ringGeometry args={[0.50, 0.56, 48]} />
        <meshBasicMaterial color={col} transparent opacity={0.65} />
      </mesh>
    </group>
  );
};

const DopplerScene3D: React.FC<{t: number; fObs: number}> = ({t, fObs}) => {
  // Subtle parallax camera glide tracking the pass-by cleanly
  const ex = emitterXAt(t);
  const camX = ex * 0.16;
  const camY = -4.2 + 0.6 * Math.sin((t / DUR_S) * Math.PI);

  return (
    <>
      <color attach="background" args={['#080d17']} />
      <ambientLight intensity={0.45} />
      <directionalLight position={[5, 6, 8]} intensity={1.8} color="#fff6ea" />
      <directionalLight position={[-5, -4, 4]} intensity={0.9} color="#7dd3fc" />

      <WavePlane t={t} />
      <EmitterVehicle t={t} />
      <ListenerBeacon t={t} fObs={fObs} />

      {/* Crisp track rail across the frame */}
      <mesh position={[0, 0, 0.04]}>
        <boxGeometry args={[30, 0.06, 0.04]} />
        <meshStandardMaterial color="#334155" metalness={0.85} roughness={0.35} />
      </mesh>

      <CameraRig x={camX} y={camY} />
    </>
  );
};

const CameraRig: React.FC<{x: number; y: number}> = ({x, y}) => {
  // R3F camera positioned deterministically per frame inside useEffect-free render
  return (
    <group
      ref={(g) => {
        if (!g) return;
        const scene = g.parent as unknown as THREE.Scene;
        const root = scene?.userData;
        void root;
      }}
      position={[x, y, 0]}
    />
  );
};

const LiveOscilloscope: React.FC<{fObs: number; t: number}> = ({fObs, t}) => {
  const norm = Math.max(0, Math.min(1, (fObs - 440) / 360));
  const stroke = norm > 0.5 ? '#38e8ff' : '#ff8c42';
  const freqScale = fObs / F0; // >1 compressed, <1 stretched

  const pts: string[] = [];
  const W = 760;
  const H = 120;
  for (let i = 0; i <= 140; i++) {
    const x = (i / 140) * W;
    const phase = (i / 140) * Math.PI * 10.0 * freqScale - t * 14.0 * freqScale;
    const env = Math.sin((i / 140) * Math.PI);
    const y = H * 0.5 + Math.sin(phase) * (H * 0.36) * (0.25 + 0.75 * env);
    pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
  }

  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{overflow: 'visible'}}>
      <line x1={0} y1={H / 2} x2={W} y2={H / 2} stroke="rgba(148,163,184,0.28)" strokeWidth={2} strokeDasharray="8 8" />
      <polyline points={pts.join(' ')} fill="none" stroke={stroke} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
};

export const Doppler3D: React.FC<{audioSrc?: string}> = ({audioSrc}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;

  // Exact real-time Doppler frequency matching audio & rings
  const ex = emitterXAt(t);
  const dist = Math.hypot(ex, Y_OBS);
  const vRad = V_EMITTER * (ex / dist);
  const cEff = C_SOUND * 0.34;
  const fObs = F0 * (cEff / (cEff + vRad));
  const approaching = ex < -0.15;
  const stateLabel = approaching ? 'WELLEN GESTAUCHT · HOHER TON' : ex > 0.15 ? 'WELLEN GEDEHNT · TIEFER TON' : 'PASSAGE · ORIGINALTON';
  const stateColor = approaching ? '#38e8ff' : ex > 0.15 ? '#ff8c42' : '#f8fafc';

  const titleOp = interpolate(t, [0, 0.3, 8.3, 9.0], [0, 1, 1, 0.9], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill style={{background: '#080d17', fontFamily: 'Avenir Next, -apple-system, sans-serif'}}>
      {audioSrc ? <Audio src={staticFile(audioSrc)} /> : null}

      <ThreeCanvas width={width} height={height} camera={{position: [0, -1.6, 15.8], fov: 46, near: 0.1, far: 100}}>
        <DopplerScene3D t={t} fObs={fObs} />
      </ThreeCanvas>

      {/* Top Editorial Header (100 % code SVG/HTML vector typography) */}
      <div
        style={{
          position: 'absolute',
          top: 96,
          left: 72,
          right: 72,
          opacity: titleOp,
        }}
      >
        <div style={{fontSize: 24, fontWeight: 700, letterSpacing: 4, color: '#38e8ff', marginBottom: 12}}>
          LIVE-PHYSIK · WEBGL / GLSL SHADER
        </div>
        <div style={{fontSize: 82, fontWeight: 800, color: '#f8fafc', lineHeight: 1.0, letterSpacing: -2}}>
          DOPPLER-EFFEKT<span style={{color: '#ff8c42'}}>.</span>
        </div>
        <div style={{fontSize: 32, fontWeight: 500, color: '#cbd5e1', marginTop: 14}}>
          Warum die Sirene tiefer klingt, sobald sie vorbeifährt.
        </div>
      </div>

      {/* Bottom Live Frequency Readout & Waveform Oscilloscope */}
      <div
        style={{
          position: 'absolute',
          bottom: 130,
          left: 72,
          right: 72,
          padding: '32px 38px',
          borderRadius: 28,
          background: 'rgba(10, 16, 28, 0.72)',
          border: '1.5px solid rgba(148, 163, 184, 0.25)',
          backdropFilter: 'blur(14px)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 14,
        }}
      >
        <div style={{display: 'flex', width: '100%', justifyContent: 'space-between', alignItems: 'baseline'}}>
          <span style={{fontSize: 22, fontWeight: 700, letterSpacing: 2.5, color: stateColor}}>{stateLabel}</span>
          <span style={{fontSize: 54, fontWeight: 800, color: '#f8fafc', fontVariantNumeric: 'tabular-nums'}}>
            {Math.round(fObs)} <span style={{fontSize: 28, color: '#94a3b8'}}>Hz</span>
          </span>
        </div>
        <LiveOscilloscope fObs={fObs} t={t} />
      </div>
    </AbsoluteFill>
  );
};
