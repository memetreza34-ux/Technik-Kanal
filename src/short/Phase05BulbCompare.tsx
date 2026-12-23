import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useLoader, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

const FPS = 30;
const GOLD = "#E8A317";
const ORANGE = "#E55320";
const CYAN = "#0D9488";
const INK = "#141A24";

function NormalizedBulb({
  url,
  position,
  targetHeight = 2.0,
  glassTint,
  emissiveColor,
  emissiveStrength = 0,
}: {
  url: string;
  position: [number, number, number];
  targetHeight?: number;
  glassTint?: string;
  emissiveColor?: string;
  emissiveStrength?: number;
}) {
  const gltf = useLoader(GLTFLoader, url);
  const { scene, scale, offset } = useMemo(() => {
    const clone = gltf.scene.clone(true);
    if (glassTint) {
      clone.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          const mesh = child as THREE.Mesh;
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
          const replaced = mats.map((m) => {
            const nm = (m.name || "").toLowerCase();
            if (nm.includes("glass") || nm.includes("clear")) {
              return new THREE.MeshPhysicalMaterial({
                color: new THREE.Color(glassTint),
                transparent: true,
                opacity: 0.42,
                roughness: 0.08,
                metalness: 0.05,
                clearcoat: 1.0,
                emissive: new THREE.Color(emissiveColor || glassTint),
                emissiveIntensity: 0.35,
              });
            }
            return m;
          });
          mesh.material = Array.isArray(mesh.material) ? replaced : replaced[0];
        }
      });
    }
    const box = new THREE.Box3().setFromObject(clone);
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    const s = targetHeight / Math.max(0.0001, size.y);
    return {
      scene: clone,
      scale: s,
      offset: [-center.x * s, -box.min.y * s, -center.z * s] as [number, number, number],
    };
  }, [gltf, targetHeight, glassTint, emissiveColor]);

  // Animate emissive intensity on replaced glass smoothly per frame
  useMemo(() => {
    if (!glassTint) return;
    scene.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        mats.forEach((m) => {
          if (m instanceof THREE.MeshPhysicalMaterial && m.transparent) {
            m.emissiveIntensity = emissiveStrength;
          }
        });
      }
    });
  }, [scene, glassTint, emissiveStrength]);

  return (
    <group position={position}>
      <group position={offset} scale={[scale, scale, scale]}>
        <primitive object={scene} />
      </group>
    </group>
  );
}

function StudioRig({ frame }: { frame: number }) {
  const { camera } = useThree();
  const u1 = interpolate(frame, [0, 120], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const u2 = interpolate(frame, [150, 250], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const e1 = u1 * u1 * (3 - 2 * u1);
  const e2 = u2 * u2 * (3 - 2 * u2);

  camera.position.set(
    0.55 * (1 - e1) - 0.35 * e1 + 0.35 * e2,
    2.45 - 0.32 * e1 + 0.24 * e2,
    9.8 - 1.1 * e1 + 0.85 * e2,
  );
  camera.lookAt(0, 1.05, 0);
  return null;
}

export const Phase05BulbCompare: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();

  const onLed = interpolate(frame, [32, 46], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const onInc = interpolate(frame, [34, 72], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const titleOpacity = interpolate(frame, [0, 12, 62, 76], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const cardIn = spring({ frame: frame - 76, fps, config: { damping: 18, stiffness: 120 } });
  const barProg = interpolate(frame, [95, 195], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const summaryIn = interpolate(frame, [190, 212], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Dezente Wärmepunkte über der Glühbirne (links)
  const sparks = Array.from({ length: 10 }, (_, i) => {
    const ph = ((frame / fps) * 0.65 + i * 0.1) % 1;
    return {
      x: -1.15 + Math.sin(frame * 0.08 + i * 1.3) * 0.28,
      y: 1.7 + ph * 1.6,
      z: Math.cos(i * 2.1) * 0.18,
      s: Math.sin(ph * Math.PI) * 0.06 * onInc,
    };
  });

  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg, #EEF2F7 0%, #DCE3EC 65%, #CBD5E1 100%)", fontFamily: "Avenir Next, Helvetica Neue, sans-serif" }}>
      <ThreeCanvas width={width} height={height} shadows camera={{ fov: 36, position: [0.5, 2.1, 6.4] }}>
        <color attach="background" args={["#E5EBF3"]} />
        <ambientLight intensity={1.1} color="#F8FAFC" />
        <directionalLight position={[-4, 7, 5]} intensity={2.2} color="#FFF8EB" castShadow />
        <directionalLight position={[5, 4, -3]} intensity={1.2} color="#DBEAFE" />

        {/* Helle Studio-Bodenfläche */}
        <mesh position={[0, -0.02, 0]} receiveShadow>
          <boxGeometry args={[14, 0.04, 8]} />
          <meshStandardMaterial color="#D5DDE8" roughness={0.62} metalness={0.05} />
        </mesh>

        {/* Zwei saubere Keramik-Sockel */}
        {[-1.08, 1.08].map((x) => (
          <mesh key={x} position={[x, 0.12, 0]} castShadow receiveShadow>
            <cylinderGeometry args={[0.42, 0.46, 0.24, 48]} />
            <meshStandardMaterial color="#1E293B" roughness={0.35} metalness={0.2} />
          </mesh>
        ))}

        {/* Echte Poly Haven CC0 GLTF-Modelle */}
        <NormalizedBulb
          url={staticFile("3d/phase05/lightbulb_01/lightbulb_01.gltf")}
          position={[-1.08, 0.23, 0]}
          targetHeight={1.85}
          glassTint="#FFE8B8"
          emissiveColor="#FF7A24"
          emissiveStrength={0.18 + 1.65 * onInc}
        />
        <NormalizedBulb
          url={staticFile("3d/phase05/lightbulb_led/lightbulb_led.gltf")}
          position={[1.08, 0.23, 0]}
          targetHeight={1.85}
        />

        {/* Dynamische Lichter */}
        <pointLight position={[-1.15, 1.45, 0.35]} intensity={14 * onInc} distance={6} color="#FF9E44" />
        <pointLight position={[1.15, 1.45, 0.35]} intensity={12 * onLed} distance={6} color="#E0F7FF" />

        {/* Feine Wärme-Aufstiegspunkte links */}
        {sparks.map((sp, idx) => (
          <mesh key={idx} position={[sp.x, sp.y, sp.z]} scale={[sp.s, sp.s, sp.s]}>
            <sphereGeometry args={[1, 12, 12]} />
            <meshBasicMaterial color="#F97316" />
          </mesh>
        ))}

        <StudioRig frame={frame} />
      </ThreeCanvas>

      {/* @so.thats.how-inspirierte Editorial-Titelkarte (hell!) */}
      <div style={{ position: "absolute", top: 56, left: 38, right: 38, opacity: titleOpacity }}>
        <div style={{ color: GOLD, fontSize: 13, fontWeight: 800, letterSpacing: "0.14em" }}>
          SO FUNKTIONIERT ES WIRKLICH
        </div>
        <div style={{ color: INK, fontSize: 38, fontWeight: 900, letterSpacing: "-0.02em", marginTop: 4 }}>
          GLÜHBIRNE vs. LED<span style={{ color: GOLD }}>.</span>
        </div>
        <div style={{ color: "#475569", fontSize: 17, fontWeight: 600, marginTop: 4 }}>
          Wohin fließt der Strom wirklich?
        </div>
      </div>

      {/* Motion-Design-Vergleichskarten im unteren Ruhebereich */}
      <div
        style={{
          position: "absolute",
          bottom: 120,
          left: 28,
          right: 28,
          display: "flex",
          gap: 14,
          opacity: cardIn,
          transform: `translateY(${(1 - cardIn) * 24}px)`,
        }}
      >
        <div style={{ flex: 1, background: "rgba(255,255,255,0.88)", borderRadius: 14, padding: 14, boxShadow: "0 8px 24px rgba(15,23,42,0.10)" }}>
          <div style={{ fontSize: 13, fontWeight: 800, color: ORANGE, letterSpacing: "0.06em" }}>GLÜHBIRNE</div>
          <div style={{ marginTop: 8, height: 10, borderRadius: 6, background: "#E2E8F0", overflow: "hidden" }}>
            <div style={{ height: "100%", width: `${95 * barProg}%`, background: ORANGE }} />
          </div>
          <div style={{ marginTop: 6, fontSize: 14, fontWeight: 800, color: INK }}>{Math.round(95 * barProg)} % Hitze</div>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#64748B" }}>nur {Math.round(5 * barProg)} % Licht</div>
        </div>

        <div style={{ flex: 1, background: "rgba(255,255,255,0.88)", borderRadius: 14, padding: 14, boxShadow: "0 8px 24px rgba(15,23,42,0.10)" }}>
          <div style={{ fontSize: 13, fontWeight: 800, color: CYAN, letterSpacing: "0.06em" }}>LED-LAMPE</div>
          <div style={{ marginTop: 8, height: 10, borderRadius: 6, background: "#E2E8F0", overflow: "hidden" }}>
            <div style={{ height: "100%", width: `${80 * barProg}%`, background: CYAN }} />
          </div>
          <div style={{ marginTop: 6, fontSize: 14, fontWeight: 800, color: INK }}>{Math.round(80 * barProg)} % Licht</div>
          <div style={{ fontSize: 12, fontWeight: 600, color: "#64748B" }}>nur {Math.round(20 * barProg)} % Wärme</div>
        </div>
      </div>

      {/* Ruhige Abschlusszeile */}
      <div
        style={{
          position: "absolute",
          bottom: 58,
          left: 28,
          right: 28,
          textAlign: "center",
          fontSize: 18,
          fontWeight: 800,
          color: INK,
          opacity: summaryIn,
        }}
      >
        Gleiches Licht – ein Bruchteil der Hitze<span style={{ color: GOLD }}>.</span>
      </div>
    </AbsoluteFill>
  );
};
