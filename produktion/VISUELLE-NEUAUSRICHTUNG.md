# Wisonaut – Phase 01: Visuelle und technische Neuausrichtung (Entwicklungsplan)

> **Stand:** 22.12.2026 · Branch: `feat/wisonaut-quality-upgrade` (letzter Produktionscommit: `5b7e084` / Doku-Stand: `45e3ff4`)
> **Scope:** Strategischer & technischer Entwicklungsplan **vor** einer vollständigen neuen Videoproduktion. Bestehende V3-, V4-, Audio- und Legacy-Bestände bleiben unverändert erhalten.

> [!NOTE]
> Die im Auftrag genannten Dateien `produktion/VISUELLE-NEUAUSRICHTUNG.md` und `produktion/REFERENZEN-TIKTOK-INSTAGRAM.md` existierten vor Phase 01 auf keinem Branch des Repos (`git fetch --all` geprüft). Sie werden mit diesem Commit als dauerhafte Referenz angelegt (Hinweis: Dateinamen bewusst vertauscht? Nein – diese Datei enthält den **Masterplan / Neuausrichtung**, und [REFERENZEN-TIKTOK-INSTAGRAM.md](REFERENZEN-TIKTOK-INSTAGRAM.md) enthält die **Konkurrenzanalyse**; beide wurden direkt parallel erzeugt!).

---

## 1. Bestandsaufnahme des bestehenden Produktionssystems

### 1.1 Code- & Medienbestand im Repository
- **Projekte:** `35` Ordner in `produktion/` (darunter `ls-schalter-v2`, `ls-schalter-rebuild-v3`, `ls-schalter-v4`, `ls-schalter-langvideo-pilot`, `zylinderschloss-cad`, `rauchmelder`, `nfc-bezahlen`, `einparkhilfe`, `mikrowelle`, `anc-kopfhoerer`, `kuehlschrank`, `airbag`, `wlan-router`, `fi-schutzschalter` u. a.), `10` in `shorts/`, `3` in `videos/`.
- **`blender-lib/` (19 Python-Module):**
  - *Starke Bausteine (behalten!):* `cad_parts.py`, `pro_materials.py`, `compose.py` (inkl. Hex-Akzentfarben & 16:9-Fix), `storyboard_bridge.py`, `keyframes.py`, `editorial_hud.py`, `geonodes_mograph.py`, `volumetrics.py`, `worlds.py`, `fetch_cc0_assets.py`.
  - *Bewährte Tests & Gates:* `npm run check`, `npm test` (`13/13` Tests inkl. reihenfolgetreuem Textabgleich & Timeline-Sync), `scripts/check-production.mjs`, `scripts/qa-render.mjs`, `scripts/verify-render.mjs`.
- **Lokal installierte kostenlose Werkzeuge (0 Credits):**
  - **Blender `5.2.2 LTS`** (Apple M4 Metal GPU Cycles + EEVEE Raytracing + OpenImageDenoise + AgX)
  - **Build123d `0.12.0`** + **OpenCASCADE `7.9.3.1.1`** + **Trimesh `5.1.1`** + **Manifold3D `3.5.4`**
  - **Manim Community `v0.22.1`**
  - **Remotion + React Three Fiber (`@react-three/fiber`, `drei`, `postprocessing`, `three`)**
  - **FFmpeg `9.0.2`** (`h264_videotoolbox`, `ebur128`, `sidechaincompress`, `alimiter`)
  - **Qwen3-TTS 1.7B MLX** (`stickman-user-clone`) + **Whisper.cpp** (`short:captions`)
  - **Prozedurale Soundbibliothek** (`produktion/ls-schalter-v4/sound_lib_wisonaut.py`, 7 eigene 48-kHz-WAVs)

### 1.2 Konkrete technische Schwächen (aus V2 → V4.3 gelernt)
1. **Build123d `.scale()`-Offset-Falle:** Top-Level-`Location`-Verschiebungen auf Einzel-Solids wurden nicht mitskaliert (`coil_core +650 mm`, `striker -1301 mm`, `stirrup ±84 mm`). → *Lösung:* Immer vor dem Export prüfen (`|bbox|`) und geometrisch in Blender/CAD-Wrapper verifizieren.
2. **Alte Primitiv-Geometrie & Shading-Artefakte:** `electro_parts.py` und ältere `kit.py`-Szenen nutzen glatt-geschattete Würfel (`use_smooth=True` ohne `EdgeSplit`/Weighted Normals) → „Wurst-Look“. → *Lösung:* Neue Szenen standardmäßig mit `Build123d`-CAD + `EdgeSplit` (`34°–38°`) oder echten Bevel-/Weighted-Normal-Stacks bauen.
3. **Untergenutzte Hybrid-Stärken (Manim + Remotion + Blender):** Manim `v0.22.1` und Remotion/R3F sind voll installiert, werden aber in den neuen Blender-Szenen kaum systematisch für unsichtbare Physik, Diagramme, Kennlinien oder schnelle 2D/UI-Erklärsequenzen kombiniert.
4. **Fehlende zentrale Welt-/Szenen-Bibliothek für *Nicht*-Maschinenbau-Themen:** Der Fokus lag zuletzt stark auf Elektromechanik (LS-Schalter, Zylinderschloss). Es fehlen modulare Templates für Alltagsumgebungen, stilisierte Miniaturwelten, Physikexperimente und Infrastruktur-Übersichten.
5. **Automatisierte Geometrie-/Kinematik-Checks nur im LS-Schalter V4.1:** Noch nicht als wiederverwendbarer Helper für *alle* künftigen mechanischen Blender-Projekte extrahiert.
6. **Fehlende echte Hörprüfung im Agenten-Loop:** Technische Audio-Metriken (`LUFS`, `True Peak`, Whisper-Alignment) sind stark, ersetzen aber kein kurzes Gegenhören durch Arman (Smartphone-Lautsprecher, Natürlichkeit des Lichtbogens/SFX).

---

## 2. Unsere Vision: Individuelle Welten statt Einheits-Schablone

Wisonaut bekommt **keine starre Einheits-Welt**, sondern eine **wiedererkennbare Erzählhaltung** (neugierig, präzise, verständlich, unterhaltsam, eine klare Akzentfarbe pro Video, sauberes Swiss-Editorial-/Sub-System) kombiniert mit der **jeweils besten visuellen Welt pro Szene**:

- **Realistische 3D-Alltagswelten** (Küche, Flur, Auto, Supermarkt-Kasse, Werkstatt) – für *Einstieg & Wiedererkennung*.
- **Technische Schnittmodelle & Explosionsansichten** (Build123d + Cycles) – für *Mechanik & Innenleben*.
- **Stilisierte Miniatur- & Diorama-Welten** (Primer-/Polyfjord-Prinzip) – für *Prozesse, Logistik & große Systeme*.
- **Infrastruktur & Skalensprünge** (Haus → Straße → Kraftwerk → Glasfaser) – für *räumliche Kontinuität*.
- **Physik- & Experiment-Animationen** (Rigid Body, Felder, Wärme, Wellen, Druck, Strömung) – für *Ursache → Wirkung*.
- **Bewegliche stilisierte Figuren & Alltagsobjekte** (`characters.py` + einfache Requisiten) – für *Humor & sofortigen Maßstab*.
- **2D/3D-Kombinationen & Manim-Overlays** – für *unsichtbare Physik (Vektoren, Magnetfelder, Kennlinien, Bandlücken)*.
- **Hochwertige Motion Graphics & UI/Diagramme** (Remotion) – für *Software, Netzwerke, Vergleiche & Kapitelkarten*.

**Grundsatz:** Jedes Bild und jede Bewegung muss einen **konkreten Erklärwert** liefern. Keine Deko-Partikel, keine Dauer-Zooms, kein generisches Einheits-Schwarz.

---

## 3. Kostenlose, codebasierte Werkzeug-Matrix (0 Credits)

| Aufgabe | Bestes Werkzeug (lokal installiert) | Warum genau hier? |
| --- | --- | --- |
| Präzise Gehäuse, Schrauben, Klemmen, Schnittkanten | **Build123d `0.12.0` + OpenCASCADE** | Exakte Fasen, Kavitäten, Bohrungen, wasserdichte STLs. |
| Organische Kurven, Spulen, Federn, Litzen, Lichtbögen, Animation | **Blender `5.2.2 LTS` (Python + Geometry Nodes)** | Flexible Deformation, Shape-Keys, F-Curves, HDRI-Reflexionen. |
| Fotorealistische Stills, Cover & Produkt-Makros | **Blender Cycles (Apple M4 Metal GPU + OIDN + AgX)** | Physikalisch glaubwürdige Schatten, Metalle & Glas. |
| Schnelle Bewegungs- & Timing-Vorschauen | **Blender EEVEE (Draft `432×768`)** | Schnelle Iteration für Schnitt- & Tempo-Checks. |
| Unsichtbare Physik, Felder, Diagramme, Formeln | **Manim Community `v0.22.1`** | Messerscharfe Vektor-/3D-Overlays mit Transparenz. |
| Daten-Visualisierungen, UI, Schaltpläne, Typo-Sequenzen | **Remotion + Three.js / R3F** | Deterministische React-Komponenten & schnelle 2D/UI-Renders. |
| Kausales Sounddesign (Klick, Feder, Brummen, Knistern) | **`sound_lib_wisonaut.py` (Python/NumPy) + `public/sfx/`** | 100 % lizenzfrei, framegenau, smartphone-optimiert. |
| Stimme, Wort-Timing, Ducking & Export | **Qwen3-TTS + Whisper.cpp + FFmpeg `9.0.2`** | Lokale Kanalstimme, exakte Untertitel, `ebur128`-Zielkorridor. |

**Ergänzende kostenlose Optionen (noch zu prüfen bei Bedarf):**
- **Poly Haven CC0** (bereits über `fetch_cc0_assets.py` angebunden – HDRIs, PBR-Texturen, einzelne Requisiten).
- **Godot / MuJoCo / Taichi** (optional nur für komplexe Echtzeit-Physik-/Strömungssimulationen, falls Blender-Modifier nicht reichen – *nicht* vorschnell einbauen).

---

## 4. Priorisierte Entwicklungsphasen

| Phase | Fokus | Konkreter Output | Abnahmekriterium |
| --- | --- | --- | --- |
| **Phase 01** *(jetzt)* | Bestandsaufnahme, Konkurrenzanalyse & Architekturplan | `REFERENZEN-TIKTOK-INSTAGRAM.md`, `VISUELLE-NEUAUSRICHTUNG.md`, aktualisierte `PROJEKTSTAND.md` | Vollständig, ehrlich, keine erfundenen Messwerte, auf GitHub gepusht. |
| **Phase 02** | **LS-Schalter V4.4 (Pilot-Abschluss)** | Kurzer Hörcheck V4.3 → optional 2-Frame-Schnitt-Polish → **1× Finaler 1080×1920-Short (60–90 s)** inkl. Manim-Feldschema & Story-Einstieg (*„Kontakte schon offen – warum fließt noch Strom?“*) | Laie kann danach erklären, wie Überlast & Kurzschluss trennen + warum ein Lichtbogen entsteht/erlischt. |
| **Phase 03** | **Wiederverwendbares Hybrid-Kit** | Generischer Blender-Regression-Helper (`bbox`-, Kontakt- & `.scale()`-Check), einheitliches **Manim-Overlay-Template** (`alpha`-MOV/PNG), Ausbau `sound_lib_wisonaut.py` (Kategorien: Mechanik, Fluid, Elektronik, UI) | In >= 2 unterschiedlichen Themen wiederverwendbar ohne Copy-Paste-Bloat. |
| **Phase 04** | **Stil-Prototypen für 3 neue Bildwelten** | Je 1 kurzer `5–10 s`-Stiltest (keine Vollproduktion!) in völlig *anderen* Welten (siehe Abschnitt 5) | Klare Entscheidung, welche Welt für welches Thema am stärksten trägt. |
| **Phase 05** | **16:9-Langvideo-Pipeline (5–10 Min.)** | 1 vollständiger Pilot (Kapitel-Dramaturgie, Mix aus Alltagswelt → Schnitt → Manim-Schema → Finale, `editorial_hud.py`) | Saubere Retention-Struktur, `verify-render.mjs` + `qa-render.mjs` grün, manuelle Hör-/Sichtprüfung. |

---

## 5. Konkrete visuelle Prototypen (Phase 04 – bewusst verschieden!)

Um die Einheits-Optik endgültig zu durchbrechen, planen wir **5 kompakte Stil-Prototypen** (erst *nach* Freigabe starten!):

1. **Alltag + unsichtbares Feld (`@sparethoughtstudios`-Prinzip):** *Supermarkt-Diebstahlsicherung (EAS)* – helle Ladenkasse in 3D + transparentes Manim-/Shader-Magnetfeld, das beim Durchgehen sichtbar reagiert.
2. **Direktvergleich in Bewegung (`@so.thats.how`-Prinzip):** *Wie funktioniert ein Induktionskochfeld (Topf vs. Glasplatte)?* – Split-View in einer realistischen Küchenszene mit Echtzeit-Wirbelstrom-Visualisierung.
3. **Skalensprung Infrastruktur (`@zekoshows`-Prinzip):** *Wie wird ein Tiefseekabel geortet und gespleißt?* – Kontinuierlicher Wechsel von stilisierter Meeres-Diorama-Welt zum präzisen Build123d-Kabelquerschnitt.
4. **Physik & Sicherheit (`Mildly Elsewhere`-Prinzip):** *Wie bremst eine Airbag- oder Gurtstraffer-Einheit in Millisekunden?* – Ruhige 3D-Simulation mit sauberem Timing und klarer Kraftvektor-Anzeige.
5. **2D/3D-Hybrid (`Simpleclub` × `3Blue1Brown`-Prinzip):** *Warum braucht WLAN 2,4 GHz und 5 GHz?* – Modernes Wohnzimmer in 3D (Wanddämpfung) kombiniert mit gestochen scharfen Manim-Wellen-/Frequenz-Overlays.

---

## 6. Überprüfbare Qualitätskriterien (Checkliste für jedes Video)

### Automatisch / technisch prüfbar
- [ ] `npm run check` + `npm test` (inkl. reihenfolgetreuer Skriptabgleich & Timeline-Sync) grün.
- [ ] `qa-render.mjs`: vollständige Frame-Sequenz (keine Lücken), `30 FPS`, Zielauflösung (`1080×1920` oder `1920×1080`).
- [ ] Build123d-/Blender-Geometrie-Check: keine Ausreißer-Offsets (`|bbox|` plausibel), `0,00 mm` Kontaktspalt wo Bauteile schließen, keine Durchdringungen.
- [ ] Audio: Ziel-Lautheit **`−16` bis `−14 LUFS`** (Toleranz `−20..−12`), `True Peak ≤ −0,5 dBFS`, keine unerwarteten Stillelücken.
- [ ] Keine bezahlten APIs / KI-Video-Credits verwendet; Lizenzen in `quellen.md` / `manifest.json` dokumentiert.

### Redaktionell & manuell prüfbar (nicht durch Code ersetzbar!)
- [ ] **Verständlichkeit ohne Ton:** Startbild, Ursache → Wirkung und Aha-Ende sind rein visuell lesbar.
- [ ] **Zuschauerfrage beantwortet:** Ein Laie kann den Kernmechanismus nach dem Video in 2 Sätzen selbst erklären.
- [ ] **Erklärwert je Einstellung:** Keine Füll-Animation, kein sinnloser Dauer-Zoom, keine Wiederholungs-Schleife.
- [ ] **Hörprüfung:** Natürliche deutsche Aussprache, Betonung, Pausen und SFX-Balance auf Smartphone-Lautsprecher.
- [ ] **Schnitt- & Bewegungsfluss:** Keine Geisterbilder/Artefakte an Schnitten, ruhige Kameraführung, lesbare Untertitel in den Safe-Zones.
