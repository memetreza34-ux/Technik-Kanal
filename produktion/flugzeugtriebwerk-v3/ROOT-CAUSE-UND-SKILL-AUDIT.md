# Wisonaut – Root Cause Analysis & Creative Skill Audit (Commit `af62123`)

*Stand: 29.12.2026 · Branch: `feat/wisonaut-quality-upgrade` · Alle bestehenden Produktionen bleiben unverändert erhalten.*

---

## 1. Ursachenanalyse mit konkreten Codebelegen (Commit `af62123`)

Die Ablehnung der Flugzeugtriebwerk-V2-Vorschau liegt **nicht** an der Render-Auflösung (`720×1280`), nicht an Blender EEVEE Next und nicht an fehlenden allgemeinen Produktionsregeln. Die echten Ursachen liegen direkt im Code und in unserer künstlerischen Arbeitsweise:

| Bestätigtes Problem | Direkter Codebeleg in Commit `af62123` | Tatsächliche Ursache |
|---|---|---|
| **Primitive Geometrie für komplexe Physik (Flammen, Kraftstoff, Drehmoment)** | `build_turbofan_v2_stylized.py` **L397–399** (`primitive_cone_add` für `FuelSprayCone`), **L409–413** (`primitive_cylinder_add` für `ContinuousFlameStream`), **L446–449** (`primitive_torus_add` für `TorqueRing`), **L468–471** (`primitive_cylinder_add` für `BypassStream`) | Statt Blender Geometry Nodes (`Curve to Mesh` mit verjüngtem `Spline Factor`, Krümmung und Geschwindigkeits-Farbverlauf) und prozeduralen 3D-Noise-/Blackbody-Shadern wurden starre Grundkörper als Platzhalter eingesetzt. |
| **Falsche Geometrie bei „HP-Hohlwelle“** | `build_turbofan_v2_stylized.py` **L439** (`primitive_cylinder_add(radius=0.16, depth=2.45)`) | Im Kommentar als „Titan-HP-Hohlwelle“ bezeichnet, im Code aber als massiver Vollzylinder erzeugt – im Querschnitt technisch falsch. |
| **Entkoppelte, rein lineare Druck-/Temperaturanzeige** | `compose_v2_preview.py` **L196–207** (`pr = int(round(1 + 39 * u))`, `tc = int(round(20 + 530 * u))` mit `u = s / (steps - 1)`) | Reine Zeit-Interpolation ohne Kopplung an die tatsächliche Geometrie der 7 Verdichterstufen (Querschnittsverengung / adiabatische Zustandsänderung). |
| **Remotion ignoriert – Rückfall auf ASCII-Text in `.ass`** | `compose_v2_preview.py` **L162–215** (`bar = "█" * bar_n + "░" * (10 - bar_n)` in `wisonaut_v2_motion_subs.ass`) | Obwohl Remotion `4.0.490`, React `19.2.4`, SVG und `src/lib/anatomy/` installiert sind, wurden alle grafischen Erklärelemente als simple FFmpeg-Untertitel-Zeilen erzeugt. |
| **Eintönige dunkelblaue Bildwelt & schlechte 9:16-Nutzung** | `build_turbofan_v2_stylized.py` **L110–131** (eine einzige dunkelblaue World für alle 93,5 s) + **L544–572** (horizontales Triebwerk quer im Hochformat → ~60 % leere Fläche oben/unten) | Fehlende Art Direction pro Szene: Ein langes horizontales Objekt wurde ohne Hochformat-Komposition (vertikale/diagonale Achse, Split-Screen, isolierte Makros, Editorial-Grafik) mittig in 9:16 gepresst. |
| **Überstrahlte Brennkammer & Turbine** | `build_turbofan_v2_stylized.py` **L615–618** (`emission=7.5` auf glatten Zylindern + Compositor `FOG_GLOW` `threshold=1.15`, `mix=-0.35`) | Hohe flache Emission ohne Noise-/Dichte-Gradienten brennt unter AgX + Fog Glow zu flächigem Weiß/Beige aus. |

---

## 2. Vollständiges 4-Stufen-Skill- & Werkzeug-Audit

> **Grundsatz:** Eine installierte Bibliothek oder ein bestandener Unit-Test ist noch **keine** nachgewiesene visuelle Qualität.

| Komponente / Skill / MCP | Installiert | Technisch funktionsfähig | In Produktionen eingesetzt | Visuell erfolgreich nachgewiesen | Ehrliche Bewertung (Warum bisher nicht ausgeschöpft?) |
|---|---|---|---|---|---|
| **Blender 5.2 (Cycles Metal GPU + EEVEE Next)** | Ja | Ja | Ja (Hafen Pro, LS-Schalter, Triebwerk) | **Teilweise** (Hafen Pro `f6c0898` freigegeben; Triebwerk V1/V2 abgelehnt) | Stark bei gebauten Umgebungen mit CC0-Assets; bisher schwach bei prozeduralen Effekten, weil wir Primitive statt Geometry Nodes & Shader-Nodes genutzt haben. |
| **Blender Geometry Nodes (`blender-lib/geonodes_mograph.py`)** | Ja | Ja | Nein (nur isolierte Tests) | **Nein** | Existiert im Repo, wurde in V1/V2 überhaupt nicht für echte gekrümmte Strömungs-Kurven (`Curve to Mesh` + `Spline Factor`) eingesetzt. |
| **Blender Shader / Volumetrics (`pro_materials.py`, `volumetrics.py`)** | Ja | Ja | Teilweise | **Nein** | In V2 wurden flache Principled-Emission-Farben statt 3D-Noise + Blackbody-Temperatur-Rampen verwendet. |
| **Remotion `4.0.490` + React `19.2.4` + SVG** | Ja | Ja (`remotion still/render`) | Teilweise (Stahlschiff-Animatic) | **Nein** | In Triebwerk V1 & V2 **komplett umgangen** zugunsten von FFmpeg `.ass`! Genau hier liegt unser größter sofortiger Hebel für Editorial Motion Design, Diagramme & 2D/3D-Hybride. |
| **Anatomy (`src/lib/anatomy/`, MIT)** | Ja | Ja (`test-anatomy-integration.mjs`) | Nein (nur integriert) | **Nein** | Bietet fertige isometrische Vektor-/3D-Komponenten (`IsoCanvas`, `evalStaggeredExplode`, `IsoWebGLLayer`), wurde aber in keiner echten Folge gestalterisch eingesetzt. |
| **Three.js / R3F (`@react-three/fiber`, `src/demos/Doppler3D.tsx`)** | Ja | Ja | Nur Einzel-Demo | **Nein** | Technisch stabil für Echtzeit-Wellenfelder, aber bisher ohne eigene Art Direction in eine komplette Folge integriert. |
| **Manim Community (`manim-workflow`, `manimce-best-practices`)** | Ja | Ja | Nur Phase-04/05-Tests | **Nein** | Ideal für präzise physikalische Kurven (z. B. Druck-/Temperatur-Diagramm, Vektor-Zerlegung), bisher in Triebwerk V1/V2 nicht genutzt. |
| **Motion-Design-Skills (`remocn`, `explainer-video`, `diagram-animation`, `isometric-animation`, `frontend-design`)** | Ja | Ja (Doku/Patterns) | Kaum aktiv angewandt | **Nein** | Wurden gelesen, aber bei Zeitdruck im Code wieder durch simple Standard-Skripte ersetzt. |
| **Poly Haven CC0 & `amvlab/aircraft-models` (CC BY 4.0)** | Ja | Ja | Ja (Hafen Pro, Triebwerk) | **Ja** (Hafen Pro `f6c0898`) | Nachweislich hochwertig für reale Kontext-Objekte, aber kein Ersatz für erklärende Physik-Visualisierung. |
| **Qwen3-TTS (`stickman-user-clone`) + Whisper.cpp** | Ja | Ja | Ja (alle Folgen) | **Ja** (`95–96 %` Wortabgleich) | Zuverlässig; Stimme bleibt unverändert erhalten. |
| **CAD MCP (`cad_cad`)** | Ja | Ja | LS-Schalter V4 | Teilweise (LS-Schalter V4.1/V4.2) | Gut für mechanische Präzision, aber ungeeignet als Ersatz für künstlerisches Storytelling. |

---

## 3. Ehrliche Referenzanalyse (nur tatsächlich gesichtete Quellen)

> **Transparenzhinweis:** Die folgenden Beobachtungen stammen ausschließlich aus den **4 direkt im Chat hochgeladenen Instagram-Screenshots** von Arman sowie der dokumentierten Browser-Sichtung in `produktion/sothatshow-analyse.md`. Nicht zugängliche Videos wurden **nicht** erfunden.

1. **`@sparethoughtstudios` (*„How do the supermarket gates work?“*, Screenshot im Chat):**
   - **Bildaufbau & Farbe:** Bewusst reduzierte, stimmungsvolle Alltagsszene (dunkler Ladenboden mit weichem warmen Lichtschein), in der das **unsichtbare physikalische Prinzip** (rotes Magnetfeld) als weicher, halbtransparenter Glow zwischen den Schranken sofort ins Auge springt.
   - **Typografie:** Klare, mittig über dem Motiv gesetzte Sans-Serif-Wortgruppe mit **einem** hervorgehobenen Fokuswort (`pay?` in blauem Rahmen) – kein ASCII-HUD, kein Text-Overload.
   - **Übertragbare Technik:** Hardware gestalterisch beruhigen, damit das **unsichtbare Feld / die Strömung** die visuelle Hauptrolle spielt.

2. **`@so.thats.how` (*„SNOWBOARD. Why faster feels easier?“*, Screenshot im Chat & `sothatshow-analyse.md`):**
   - **Bildaufbau (9:16 perfekt genutzt!):** Großes, mutiges Editorial-Titel-System oben im hellen Himmel (`HOW IT ACTUALLY WORKS` in Gelb + fettes weißes `SNOWBOARD.`), volle Figur mit Tiefenstaffelung in der Mitte, kompakte 3-Wort-Untertitel mit farbigem Pill-Highlight (`the`) unten.
   - **Farbharmonie:** Helle, freundliche Farbpalette (klares Schneeweiß, Tannengrün, ein einziger starker Kobaltblau-Akzent auf der Figur) – **bewusster Gegensatz zu permanent dunklen Tech-Räumen**.
   - **Übertragbare Technik:** Wechsel zwischen **hellen Editorial-Welten** und **dunklen Kontrast-Szenen** statt 90 Sekunden Eintönigkeit.

3. **`@zekoshows` (*„HOW DO YOU FIX A CABLE 4 KM UNDER THE OCEAN?“*, Screenshot im Chat):**
   - **Bildaufbau:** Klare, minimalistische grafische Isolation (das gebrochene Kabel schräg/diagonal durch das Hochformat, umgeben von ruhigem Tiefsee-Verlauf und feinen Luftblasen), sodass der Querschnitt mit seinen einzelnen Leitern sofort lesbar ist.
   - **Übertragbare Technik:** **Diagonale/vertikale Führung im 9:16-Format** + radikale Reduktion auf das eine Bauteil, das gerade erklärt wird.

4. **`@inside_decoded` (*„3D RECREATION – …is upside down“*, Screenshot im Chat):**
   - **Bildaufbau:** Überraschender visueller Perspektiv-Hook (ein Formel-1-Wagen hängt kopfüber unter der Decke!) statt einer nüchternen Frontalaufnahme.
   - **Übertragbare Technik:** Einstieg mit einer **starken visuellen Metapher / Überraschung**, nicht mit einer 10-sekündigen Standard-Flugzeugaufnahme.

---

## 4. Neue kreative Arbeitsweise für Wisonaut

1. **Szene bestimmt Medium (kein 3D-Zwang für jede Aussage):**
   - **Vergleiche, Größenordnungen, Prozent-Aufteilungen, Formeln:** **Remotion Editorial Motion Design** (React + SVG + echte Spring-Animationen + klares Grafikdesign auf hellen oder kontrastreichen Editorial-Flächen).
   - **Strömungen & Geometrie-Aufteilung:** **Blender Cycles + Geometry Nodes** (`Curve to Mesh` mit verjüngtem `Spline Factor`, Krümmung und echtem Geschwindigkeits-Farbverlauf) – **vertikal/diagonal für 9:16 komponiert**.
   - **Physikalische Zustandsänderungen (Kompression, Verbrennung):** **Isolierte Schnittmodule** mit **prozeduralen 3D-Noise-/Blackbody-Shadern** und echten **Hohlkörpern** (keine Zylinder-Flammen, keine Kegel-Düsen).
   - **Kräfte, Energieflüsse & Rückstoß:** **Echte 2D/3D-Hybride** (gerendertes 3D-Bauteil in Blender + gestochen scharfe animierte Vektor-Pfeile, Drehmoment-Kurven und physikalisch gekoppelte Diagramme in Remotion).
2. **Kein einziger primitiver Platzhalter in Designbildern oder Vorschauen.**
3. **Gezielter Hell-/Dunkel-Wechsel** über die Folge hinweg (Warm-Ivory Editorial → Helle Architektur-Studio-Bühne → Dunkler Brennkammer-Kontrast → Klarer 2D/3D-Hybrid), damit das Auge aktiv bleibt.
