# Wisonaut – Phase 01b: Visuelle Neuausrichtung & Entwicklungsplan

> **Stand:** 22.12.2026 · Branch: `feat/wisonaut-quality-upgrade` (integriert wertvolle Inhalte aus `origin/main:produktion/VISUELLE-NEUAUSRICHTUNG.md`, **kein** Merge von `main`).
> **Status:** Grundsatz- & Architekturplan **vor** neuer vollständiger Videoproduktion. Bestehende Projekte (inkl. LS-Schalter V3/V4/V4.3, `audio/` und Legacy-Archiv) bleiben unverändert erhalten.

---

## 1. Kernprinzip: Optik folgt Inhalt (keine Schablone!)

Wisonaut beschränkt sich **nicht** auf einen einzelnen Stil, **keine** verpflichtende Nachtwelt, **kein** erzwungenes Schwarz, **keine** feste Kameraperspektive, **keine** 30-Minuten-Stoppuhr und **keine** reine CAD-/Maschinenbau-Optik.

Ein wiedererkennbarer Kanal entsteht durch **Neugier, erzählerische Klarheit, fachliche Genauigkeit, saubere Typografie und hohe handwerkliche Qualität** – nicht durch immer denselben Hintergrund.

---

## 2. Das 14-Methoden-Entscheidungssystem (Auswahl pro Thema & Szene)

| # | Visuelle Methode | Wann ideal? | Primäres Werkzeug (0 Credits) |
| --- | --- | --- | --- |
| 1 | **Fotorealistische 3D-Animation** | Alltagsgeräte, Materialien, reale Räume, Produkt-Hooks | Blender Cycles + CC0-HDRIs/PBRs |
| 2 | **Stilisierte 3D-Welten** | Ruhige, klare Abstraktion komplexer Umgebungen (`@so.thats.how`) | Blender EEVEE / Cycles, reduzierte Shader |
| 3 | **Miniatur- & Diorama-Welten** | Baustellen, Städte, Logistik, Infrastruktur (`Mildly Elsewhere`, `Primer`) | Blender + Geometry Nodes |
| 4 | **Cinematische Darstellungen** | Starke Einstiegshooks, Dramatik, Fehlerfälle | Blender Cycles, AgX, gezielte Schärfentiefe |
| 5 | **Technische Schnittmodelle** | Gehäuse-Innenleben, Mechanik, Elektromechanik (`Animagraffs`, `Jared Owen`) | Build123d-CAD + Blender |
| 6 | **2D-Erkläranimationen** | Regeln, Schaltlogik, Vergleiche, schnelle Ablaufketten | Remotion / Manim |
| 7 | **Charakteranimationen** | Humor, Alltagsszenen, Maßstab, menschliche Perspektive | `blender-lib/characters.py` / 2D-Rigs |
| 8 | **Physiksimulationen** | Kräfte, Verformung, Strömung, Fallen, Wärme | Blender Rigid Body / Shape Keys / Python |
| 9 | **Prozedurale Animationen** | Wiederholende Muster, Felder, Netzwerke, Partikelflüsse | Blender Geometry Nodes (`geonodes_mograph.py`) |
| 10 | **Abstrakte Motion Graphics** | Digitale Systeme, KI, Algorithmen, Konzepte (`Simpleclub`) | Remotion + Manim |
| 11 | **Isometrische Welten** | Übersichten ganzer Anlagen, Gebäude, Produktionsketten | Orthografische Blender-Kamera / R3F |
| 12 | **Makro- & Mikrowelten** | Transistoren, Glasfaser, Atome, Oberflächen (`Branch Education`) | Blender Makro-Lens + Manim-Ebenen |
| 13 | **Dynamische Infografiken** | Kennlinien, Balkenvergleiche, Zeitleisten, Messwerte | Remotion / Manim (nur belegte Zahlen!) |
| 14 | **Hybrid-Kombinationen** | Reale 3D-Szene + unsichtbare Felder/Pfeile (`@sparethoughtstudios`) | Blender-Render + Manim-Alpha-Overlay + Remotion |

**Entscheidungsregel pro Szene (Pflicht vor dem Modellieren):**
1. *Welches konkrete Lernziel hat diese Szene?*
2. *Welche sichtbare Handlung beweist die Antwort?*
3. *Welche der 14 Methoden macht es für einen Laien in 2 Sekunden klar?*
4. *Welche Helligkeit, Farbe & Kamera dient der Sache (hell/dunkel/Makro/Totale/Split)?*

---

## 3. Technische Bestandsaufnahme & konkrete Lücken

- **Vorhanden & bewährt:** `19` Module in `blender-lib/`, `35` Ordner in `produktion/`, `10` in `shorts/`, `3` in `videos/`. Lokal installiert (0 Credits): Blender `5.2.2 LTS` (Apple M4 Metal GPU), Build123d `0.12.0` (OpenCASCADE `7.9.3.1.1`), Manim Community `v0.22.1`, Remotion + Three.js/R3F, FFmpeg `9.0.2`, Qwen3-TTS (`stickman-user-clone`), Whisper.cpp, `sound_lib_wisonaut.py`.
- **Konkrete Schwächen, die als Nächstes behoben werden:**
  1. Build123d `.scale()`-Offset-Falle bei Top-Level-`Location` (`coil_core +650 mm`, `striker -1301 mm`, `stirrup ±84 mm`) → generischen `bbox`- & Kontaktspalt-Regression-Helper bauen.
  2. Legacy-Shading (`use_smooth=True` ohne `EdgeSplit`) → konsequent `EdgeSplit` / Weighted Normals.
  3. **Manim + Remotion + Blender** noch kaum zu nahtlosen Hybrid-Overlays verbunden → einheitliche Alpha-Overlay-Brücke definieren.
  4. Bisher zu einseitige Konzentration auf Elektromechanik → neue modulare Welt-Templates für Alltag, Infrastruktur, Diorama & Physik.

---

## 4. Entkoppelte Entwicklungsreihenfolge (LS-Schalter blockiert **nicht**!)

- **Schiene A – Plattform & Stil-Evolution (PRIORITÄT 1):**
  1. **Phase 01b (jetzt):** Referenzen aus `origin/main` integriert, alte Regeldokus widerspruchsfrei gemacht, 14-Methoden-System & 6 QA-Dimensionen verankert.
  2. **Phase 02 (Technische Grundlagen):** Wiederverwendbarer Geometrie-/`bbox`-Checker, sauberes **Manim-Alpha-Overlay-Template** (`prores`/PNG-Alpha in `compose.py`), modularer Ausbau von `sound_lib_wisonaut.py` (Mechanik, Fluid, Elektronik, UI).
  3. **Phase 03 (Praktische Stil-Prototypen – 5 Starter-Tests, *nicht* abschließend!):** Kurze `5–10 s`-Tests in völlig verschiedenen Methoden (siehe Abschnitt 5), bevor eine Vollproduktion startet.
  4. **Phase 04 (Erweiterbare Stilbibliothek + 16:9-Langvideo-Test):** Weitere Methoden aus Abschnitt 2 (Isometrie, Charakter, 2D-Infografik, Diorama) gezielt ergänzen & einen Langvideo-Pilot aufbauen.
- **Schiene B – Bestehende Produktionen (unabhängig & parallel bei Bedarf):**
  - **LS-Schalter V4.3 (`5b7e084`):** Wartet unabhängig auf Armans Hörprüfung (Version A vs. B). Ein offener LS-Schalter-Punkt **blockiert keine** Weiterentwicklung von Schiene A!

---

## 5. Fünf Starter-Stil-Prototypen (Anfang, keine Begrenzung!)

| Test | Getestete Methode | Thema (kurzer `5–10 s`-Test) | Ziel |
| --- | --- | --- | --- |
| P1 | **Alltag + unsichtbares Feld (Hybrid)** | Supermarkt-Diebstahlsicherung (EAS) | Reale Kasse + transparentes Feld-Overlay |
| P2 | **Direktvergleich in Bewegung** | Induktionskochfeld (Topf vs. Glas) | Split-View / zwei Zustände gleichzeitig lesbar |
| P3 | **Skalensprung Infrastruktur / Diorama** | Tiefseekabel-Querschnitt & Ortung | Orientierung über große Distanzen |
| P4 | **Physik & Sicherheit** | Gurtstraffer / Airbag-Auslösung | Kräfte & Zeitverlauf ruhig und glaubwürdig |
| P5 | **3D + Manim-Vektor-Hybrid** | WLAN 2,4 GHz vs. 5 GHz durch Wand | Reales Zimmer + scharfe Wellen-/Dämpfungs-Grafik |

*(Weitere Prototypen – z. B. isometrische Anlage, Charakter-Miniatur, dynamische 2D-Infografik – folgen bedarfsorientiert.)*

---

## 6. Einheitliche Audio-Ziele & die 6 getrennten QA-Dimensionen

### Einheitliche Audio-Grenzwerte (Single Source of Truth)
- **Ziel-Lautheit (gemixtes Video mit Sprache):** **`-16 bis -14 LUFS`** (akzeptabler Toleranzkorridor: **`-20 bis -12 LUFS`**)
- **True Peak:** Ziel **`<= -1,0 dBTP`**, automatischer Hard-Gate in `qa-render.mjs`: **`<= -0,5 dBFS`**
- **SFX-only-Vorschauen (ohne Sprecher):** niedrigere integrierte Lautheit erlaubt (natürliche Dynamik / Raumton), solange **True Peak `<= -0,5 dBFS`**.

### Die 6 QA-Dimensionen (ein grünes `npm run check` deckt NUR Punkt 1 ab!)
1. **Technische Funktionsfähigkeit (automatisiert):** `npm run check`, `npm test`, `qa-render.mjs` (Frames, FPS, Auflösung, Audio-LUFS/Peak), Geometrie-Bounds.
2. **Fachliche Korrektheit (manuell + Quellen):** `quellen.md`, reale Normen/Mechanismen, keine KI-Clips als Fachquelle, ehrliche Vereinfachungen.
3. **Visuelle Qualität (manuell an echten Frames):** Materialrealismus, Licht, Schatten, Kantenschärfe, keine Durchdringungen/Artefakte, Lesbarkeit am Handy.
4. **Verständlichkeit (manuell, auch ohne Ton):** Kann ein Laie den Vorgang nach einmaligem Sehen erklären?
5. **Unterhaltungswert (manuell):** Überraschender Einstieg, visuelle Abwechslung, Tempo ohne Hektik, befriedigende Auflösung.
6. **Erzählerische Qualität (manuell + Hörprüfung):** Natürliche deutsche Sprache, Betonung, Wort-Bild-Timing, kausales Sounddesign.
