# Anatomy-Integration für Wisonaut (MIT-lizenziert)

> **Einbindung in den Gesamtstandard:** [docs/WISONAUT-MASTER-PRODUCTION.md](WISONAUT-MASTER-PRODUCTION.md) (Abschnitt 2 & 4).

*Stand: 26.12.2026 – Quelle: `github.com/wheresryan22/anatomy` (MIT License, Copyright (c) 2026 Ryan; vollständiger Lizenztext in [ANATOMY-MIT.txt](file:///Volumes/Mac-Projekte/Home/Technik/THIRD_PARTY_LICENSES/ANATOMY-MIT.txt)).*

## 1. Übernommene Komponenten & Nutzen für Wisonaut

| Bereich | Dateien im Repo | Konkreter Nutzen für Wisonaut |
|---|---|---|
| **Isometrische CAD- & Detailmodellierung** | `src/lib/anatomy/vendor/iso-kit.ts`, `iso-kit.mjs`, `lathe.mjs`, `tube.mjs` | Präzise 4-Ton-Körper (`slabOf`, `extrude`, `cylinder`), runde Drehteile auf beliebiger 3D-Achse (`lathe`, `sphereOf`, `saddleOf`, `bandsOf`), tiefensortierbare 3D-Rohre & Kabel (`tubePieces` inkl. Schellen-Lücken & Gewebe-Ringen), technische Details (`knurl`, `coil`, `topTicks`, `radialTicks`). |
| **Automatische 3D-Geometrie- & Tiefenprüfung** | `src/lib/anatomy/vendor/audit.mjs`, `turn-audit.mjs` | Mathematische SDF- & Raycast-Prüfung (`clearances`, `terminals`, `looseEnds`, `supports`, `folds`, `depthOrder`, `settle`, `orbitOrExit`) – erkennt Durchdringungen, schwebende Enden und falsche Tiefenreihenfolgen automatisch vor dem Render. |
| **Bewegliche 3D-Komponenten** | `src/lib/anatomy/vendor/turn.mjs`, `turn-build.mjs`, `turn-fixed.mjs`, `canvas-painter.mjs` | Konvexe 3D-Dreh-, Scharnier- und Schiebe-Baugruppen mit GJK-Separierungsebenen (`gjk`, `separate`) und Metall-Material-Ramps. |
| **Isometrische WebGL-Shader** | `src/lib/anatomy/vendor/gl.mjs`, `gl-shared.mjs`, `src/lib/anatomy/IsoWebGLLayer.tsx` | Weltkoordinaten-Shader (`GLSL_ISO`: `onFloor`, `onWallX`, `onWallY`, `rayOf`, `tonemap`) exakt in derselben isometrischen Kamera für Wärme, Licht, Strömung oder Caustics – angepasst mit `preserveDrawingBuffer: true` und `timeSeconds = frame / fps` für Remotion. |
| **Deterministische Video-Motion (NEU)** | `src/lib/anatomy/video-motion.ts`, `src/lib/anatomy/IsoCanvas.tsx`, `src/lib/anatomy/iso-video.css` | Ersetzt interaktive `requestAnimationFrame`-/Hover-Loops durch rein framebasierte Funktionen (`evalSpringAtFrame`, `evalFollowAtFrame`, `evalBurstAtTime`, `evalSettleAtFrame`, `evalStaggeredExplode`, `evalFlowDashOffset`). 100 % reproduzierbar beim parallelen Remotion-Rendering. |
| **Visuelle Linienenden-Prüfung** | `scripts/anatomy/line-ends.mjs` | Erkennt lose, nicht sauber auf Kanten/Konturen endende Textur- oder Nahtlinien in SVG-Renders. |

## 2. Bewusst NICHT übernommen

- **Keine Webseiten-Karten, Bedienelemente oder permanenten Messanzeigen:** `Plate`, `.iso-plate-corners`, `useReadout`, `useInView`, `useLoop` (`requestAnimationFrame`) und CSS-`@keyframes` wurden vollständig entfernt.
- **Keine sicherheitskritischen / unnötigen Skripte:** `publish.mjs` (Gallery-Upload), `session.mjs` (Zugriff auf Agent-Session-Logs), `fingerprint.mjs` und A4-PDF-Druckskripte wurden **nicht** übernommen.

## 3. Zusammenspiel mit Remotion & Blender-Pipeline

- **Remotion:** Direkt importierbar über `src/lib/anatomy` (`IsoCanvas`, `Solid`, `Line`, `Wire`, `Dots`, `IsoWebGLLayer`, `evalSpringAtFrame`, `evalStaggeredExplode`) — komplett kartenlos, wahlweise transparent (`transparent={true}`).
- **Blender-Cycles-Pipeline (geschützt):** Bestehende Blender-Szenen (inkl. `produktion/sicherheitsgurt-v2/` und `blender-lib/`) bleiben unberührt. Transparente Anatomy-SVG-/WebGL-Sequenzen lassen sich bei Bedarf direkt über `blender-lib/compose.py` als präzise technische Overlay-Ebene über Cycles-Renders legen.

## 4. Verifikation

```bash
npx tsc --noEmit
node scripts/anatomy/test-anatomy-integration.mjs
```

## 5. Wo Anatomy in zukünftigen Wisonaut-Videos den größten Mehrwert bringt

Bei rein mechanischen Cycles-Folgen wie dem **Sicherheitsgurt-Short** bleibt die einheitliche 3D-Cycles-Bildsprache überlegen (bewusst kein Mischstil). Für folgende **zukünftige Wisonaut-Themen** bringt die Anatomy-Integration dagegen einen direkten, sichtbaren Qualitäts- und Geschwindigkeitsvorteil:

1. **Komplexe Rohr-, Leitungs- & Kabelsysteme (`tube.mjs` + `audit.mjs`):**
   - *Themen:* Wärmepumpen-Kältekreislauf, Raketentriebwerk/Treibstoffleitungen, Hydraulikbremsen, Unterseekabel-Repeater.
   - *Vorteil:* `tubePieces` + `A.clearances` / `A.settle` garantieren mathematisch kollisionsfreie Leitungen in perfekter Tiefenreihenfolge.
2. **Unsichtbare Physikfelder im exakten Kameraraum (`IsoWebGLLayer.tsx` + `GLSL_ISO`):**
   - *Themen:* Induktionskochfeld (Wirbelströme/Wärme), WLAN/Funkwellen, Wärmestrahlung in der Thermoskanne, Lichtbrechung/Optik, Verbrennung & Abgasströmung.
   - *Vorteil:* Weltkoordinaten-Shader liegen millimetergenau auf denselben isometrischen Ebenen wie die technischen Bauteile – ohne Pop-Effekte und 100 % frame-deterministisch in Remotion.
3. **Gestaffelte Explosionsansichten & Zerlegungen (`evalStaggeredExplode` + `lathe.mjs`):**
   - *Themen:* Kameraobjektiv, Zahlenschloss, Wasserkocher-Bimetall, Uhrwerk/Ankerhemmung.
   - *Vorteil:* Gestaffelte, physikalisch gedämpfte Feder-Explosionen (`evalSpringAtFrame`) mit automatischer Tiefensortierung und weichem Drehteil-Shading.
4. **Transparente Schema-Overlays über Blender-Cycles (`IsoCanvas` + `blender-lib/compose.py`):**
   - *Themen:* Langvideos (5–7 Min.), bei denen kurzzeitig ein präziser Kräfteverlauf, Schaltplan oder Schnitt-Ausschnitt über eine echte Cycles-Szene gelegt wird – kartenlos, ohne Textwände.

