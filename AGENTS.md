# Wisonaut (Technik-Kanal) – Anleitung für KI-Agenten (Codex, Antigravity, Claude)

> **Vor der Weiterarbeit an Wisonaut** zuerst den [Projektstand und nächsten Schritt](PROJEKTSTAND.md) lesen und bei der Übergabe aktualisieren.

Kanal **„Wisonaut“**: Alltagstechnik, Mechanik, Elektrotechnik und Physik einfach erklärt, auf **Deutsch** (Branding-SVG & Bios in `channel/branding/`). Gebaut mit **Blender 5.2 (`blender-lib/`)**, **Manim** (Physik-/Diagramm-Overlays) und **Remotion** (React/Three.js). Diese Datei reicht, um ohne Vorwissen **Shorts und Langvideos komplett** zu bauen: Skript → Stimme → Untertitel → Bilder/Animation → Render → Prüfen.

| Format | Größe | Art | Regeln |
|---|---|---|---|
| **Short** | 9:16, 1080×1920, 30 fps, Richtwert 60–90 s (nach Erklärqualität) | animierte Szene (oft 3D), Untertitel | [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md), [CLAUDE.md](CLAUDE.md), [docs/RAHMEN.md](docs/RAHMEN.md) |
| **Langvideo** | 16:9, 1920×1080, 30 fps, Richtwert 5–10 Min. (nach Erklärqualität) | 100 % Pure-Code Animation (Blender 5.2 `blender-lib/`, Manim, Remotion – Werkzeugwahl pro Szene, 0 Credits, **keine KI-Videos**) | [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md), [PRODUKTION.md](PRODUKTION.md), [blender-lib/README.md](blender-lib/README.md) |

Mit dem Nutzer (Arman) immer **Deutsch**, kurz und einfach. Fachlich korrekt, Quellen pro Video in `quellen.md`.

---

## Verbindlicher Produktionsentscheid (26.12.2026)

- **Eigenständiges Animationsstudio:** Verbindliche Methode in [docs/WISONAUT-STUDIO-METHODE.md](docs/WISONAUT-STUDIO-METHODE.md). Keine endlosen Einzel-Experimente mehr — jede neue Folge folgt dem 5-Stufen-Ablauf (**Recherche & Regie → Stimme → vollständiger bewegter Animatic zur Freigabe → getrennte visuelle Ausarbeitung mit unabhängiger Kritik → Final-Export**).
- **Bewährte Werkzeuge bleiben erhalten:** Zustandsbehafteter Blender-MCP-Workflow (`blender_studio_render`), Blender Python / Build123d / Geometry Nodes, Three.js & GLSL, Remotion, Manim, prozedurales Sounddesign (`sound_library.py`) und Geometrie-QA (`geometry_qa.py`). Keine unnötigen Systemumstellungen oder Paket-Installationen.
- **Unverhandelbare Grundsätze:**
  - Jede Folge erhält eine individuell gestaltete Bildwelt; jede Einstellung hat einen konkreten erzählerischen oder erklärenden Zweck.
  - Wir kombinieren 3D, Makro, Schnittmodelle, 2D/2.5D, Simulationen und Maßstabssprünge je nach Thema — verständlich auch ohne unnötige Texteinblendungen.
  - **Ausschließlich 100 % codebasierte visuelle Produktion** — **keine KI-generierten Bilder oder Videos**, **keine kostenpflichtigen Generierungsdienste**.
  - Fachliche Korrektheit, Unterhaltung und sichtbare Ursache-Wirkung haben Vorrang.

---

## Produktionsübergabe für Antigravity

Für Shorts und Langvideos zuerst die [Referenzclips und Produktionsentscheidungen](produktion/ANTIGRAVITY.md) zur Bildwelt, zum Fließtext und zur Kameraführung lesen.

## 0. Voraussetzungen (vor jeder Aufgabe prüfen)

- **Alles liegt auf der externen SSD, nie auf dem Mac-Speicher.** Die SSD `T7` und das Disk-Image `Mac-Projekte` müssen eingehängt sein:
  ```bash
  ls /Volumes/T7 /Volumes/Mac-Projekte/Home/Technik >/dev/null && echo ok
  ```
  Fehlt `/Volumes/Mac-Projekte`: `hdiutil attach /Volumes/T7/Mac-Projekte.sparsebundle`. Fehlt die T7 ganz: aufhören und den Nutzer fragen – **nicht** auf den Mac ausweichen.
- Projekt: `/Volumes/Mac-Projekte/Home/Technik` (`~/Technik` ist nur ein Link darauf). Neue Dateien, Renders, Downloads, temporäre Dateien immer dort oder unter `/Volumes/T7/…`.
- Werkzeuge: Node ≥ 20, `ffmpeg`/`ffprobe`. Einmalig `npm install`.
- Ansehen aller Kompositionen: `npm run studio` (Remotion Studio).
- Nach Änderungen am Code: `npm run check` (TypeScript + Repo-Prüfung) muss grün sein.

## 1. Stimme (für beide Formate gleich)

Sprechtext steht in `<ordner>/script-fliesstext.txt` (ein Satz pro Zeile ist gut). Stimme = Armans geklonte Kanalstimme (Qwen3-TTS, lokal, kostenlos):
```bash
npm run voice:youtube -- --dir <ordner>          # schreibt <ordner>/audio/voiceover.wav
npm run voice:youtube -- --dir <ordner> --dry-run  # nur Satzaufteilung + Längenschätzung
```
Benötigt die Python-Umgebung `~/finanzneo-tts/.venv` (liegt auf der SSD) und die Referenz `channel/audio/reference/user_voice_reference.wav`. Danach wortgenaue Zeitmarken:
```bash
npm run short:captions -- <ordner>               # schreibt <ordner>/audio/captions.json (Whisper, Text 1:1 aus dem Skript)
```
Funktioniert für `shorts/…` und `videos/…`. `.wav`/`.mp4` kommen nicht ins Git.

## 2. Short bauen

Plane reguläre Shorts nach Erklärqualität (Richtwert **60–90 Sekunden**, siehe [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md)). Miss die Laufzeit am erzeugten Sprechertext und gib jedem Bildwechsel einen sichtbaren Erklärungsschritt. Die 15–30-Sekunden-Clips sind Stiltests.

Beispiele: `shorts/2026-11-15_waermepumpe/` (3D, Nacht-Welt – **ein Beispiel für dunkle Welten, kein pauschaler Maßstab**), weitere in `shorts/`. Die Bildwelt wird pro Thema und Szene individuell gewählt.

```
shorts/<YYYY-MM-DD>_<thema>/
  script-fliesstext.txt   Sprechtext
  short.json              Titel, Szene, Theme, Kapitel (s. u.)
  quellen.md              Quellen
  audio/voiceover.wav     Stimme (nicht im Git)
  audio/captions.json     Wort-Zeitmarken
  export/short.mp4        fertiger Short (nicht im Git)
```

`short.json`:
```json
{"format":"short-9x16","title":"…?","status":"draft","scene":"<szenen-id>","style":"frame","theme":"dark","overlays":true,
 "scenes":[{"id":"frage","text":"erster Satz …"},{"id":"…","text":"…"}]}
```
Die `scenes[].text` müssen zusammen genau dem Sprechtext entsprechen; die `id`s sind die Kapitel/Beats, an denen die Animation umschaltet.

Ablauf:
1. Ordner + `script-fliesstext.txt` + `short.json` + `quellen.md` anlegen.
2. Stimme + Untertitel (Abschnitt 1).
3. **Szene bauen:** neue Datei `src/short/scenes/<Name>.tsx` (Vorlage `Waermepumpe.tsx` für 3D, `Wechselrichter.tsx`/`WendeschuetzScene.tsx` für 2D/Schaltplan) und in `src/short/ShortVideo.tsx` in `SCENES` unter der `scene`-ID aus `short.json` eintragen. Optional Geräusche in `SFX`.
4. Vorschau: `npm run short:stage -- shorts/<ordner>` und dann `npm run studio` → Komposition `TechnikShort`.
5. Render: `npm run short:render -- shorts/<ordner>` → `export/short.mp4`.
6. Prüfen (Abschnitt 5).

**Feste Regeln Shorts** (Details [docs/RAHMEN.md](docs/RAHMEN.md), Bausteine `src/frame/Frame.tsx`: `Z`, `CaptionSlot`, `Mark`, `Shade`, `Heading`, `Marker`):
- **Immer individuell & alle kostenlosen Tools flexibel kombinieren (ohne starre Zeitgrenze, 0 Credits):**
  1. **Skript & Stimme:** Fließtext einfrieren → lokale Qwen-Stimme + Wort-Zeitmarken (`short:captions`).
  2. **Stil- & Werkzeugwahl pro Szene** nach dem [14-Methoden-Entscheidungssystem](produktion/VISUELLE-NEUAUSRICHTUNG.md) (Blender `5.2`, `Build123d`, Geometry Nodes, Manim, Remotion/R3F, CC0-Assets über `fetch_cc0_assets.py` – **keine** Beschränkung auf Maschinenbau/CAD!).
  3. **Vorabcheck & Rohschnitt:** Schneller Draft-Vorschaurender (`compose.py --check-frames` oder EEVEE Draft) → kritische Prüfung auf Geometrie, Kontakt, Blickführung & Verständlichkeit → Schwachstellen beheben.
  4. **Final-Animation & Hybrid-Overlays:** Passend zur Szene Cycles Metal GPU oder EEVEE Raytracing; für unsichtbare Physik (Felder, Wellen, Diagramme) transparente **Manim**-Overlays oder **Remotion**-Infografiken einmischen.
  5. **Audio, Export & 6-Dimensionen-QA:** Kausale SFX (`sound_lib_wisonaut.py` / `public/sfx/`), `compose.py --strict --upscale-1080 --hw` (Ziel: `-16..-14 LUFS`, Toleranz `-20..-12`, `True Peak <= -0,5 dBFS`), `ffprobe`-Check + manuelle Sicht-/Hörprüfung.
- **Hintergrund & Licht folgen dem Inhalt (keine Nacht-/Schwarz-Pflicht!):** Hell, Tageslicht, realistische Alltagswelt, stilisierte Miniaturwelt, Studio oder gezielt dunkel/schwarz – wähle pro Szene die Darstellung mit dem höchsten Erklärwert. Keine künstlichen Sci-Fi-Neon-Raster oder Deko-Partikel ohne Funktion.
- **Kamera & Bildabstand flexibel:** Nutze Totale, Halbnah, Makro, Querschnitt, Isometrie oder Split-View passend zur Aussage – **keine** erzwungene Standard-Totale.
- **Zügiger Qualitäts-Ablauf:** Skript vor Audio einfrieren → 1× `voice:youtube` + `short:captions` → **5–8 Keyframe-Stills prüfen** → erst dann Vollrender → technische + redaktionelle Prüfung.
- **Untertitel, Überschriften & einheitliche Video-Farbe:**
  - **Überschrift nur am Anfang (0–2,5 s):** Der Titel (`cover`) erscheint nur zum Einstieg und verschwindet dann komplett – **keine** laufenden Zwischen-Überschriften (`headings: []`) mitten im Video.
  - **Einheitliche Akzentfarbe pro Video (individuell zum Thema):** Pro Video eine stimmige Haupt-Akzentfarbe (`accent_color` in `compose_config.json`, z. B. Gold für Software/Mechanik, Cyan für Elektro/Wasser, Orange für Wärme) für Intro-Titel, **alle** Callouts und die aktive Untertitel-Markierung durchgehend verwenden – kein wildes Farbspringen im selben Clip.
  - **Untertitel & Ruhezone:** Untertitel ist der Haupttext, genau **eine Zeile**, max. 860 px breit, bei **y 1420**, gesprochenes Wort in der Video-Akzentfarbe. Erlaubt zusätzlich nur kurze Markierungen am Bauteil (`Marker` / `TrackRecorder`). **Keine** Karten, Merksätze, Fortschrittsbalken, Kanal-Marke.
  - **Kamera-Wahl:** Passend zum Erklärziel (Totale, Halbnah, Makro, Querschnitt, Isometrie oder Split-View). Keine erzwungene Dauer-Totale und kein sinnloses Dauer-Zoomen.
- **Unten ab y 1530 frei** (App-Bedienung). Seitenrand rechts 120 px zwischen y 900–1700 frei.
- **Upload-Pakete zum Veröffentlichen:** Immer auf `/Volumes/T7/Technik-Ausgaben/Upload-Pakete/Paket-XX/` mit **maximal 7 Clips pro Paket-Ordner** (`01_<thema>/` bis `07_<thema>/`). Jeder Clip-Ordner enthält genau drei fertige Dateien: `short.mp4`, `cover.jpg` (`1080×1920`, starker Hook ohne Textmüll) und `caption.txt` (1:1 Copy-Paste-fertig mit Titel, Beschreibung und Hashtags).

## 3. Langvideo bauen (100 % Pure Code, 0 Credits – Wisonaut Pro-Standard)

**Verbindliche Strategie (von Arman vorgegeben):** Alle neuen Wisonaut-Langvideos (Richtwert 5–10 Min., 16:9, `1920×1080`, **30 fps**, siehe [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md)) entstehen **ausschließlich lokal aus Code (0 Credits)** in **Blender 5.2, Manim und/oder Remotion** – **keine** KI-Videogeneratoren (kein Google Flow / Veo / Higgsfield) und keine statischen Bildfolgen für neue Videos!

**Modulare Werkzeug-Bausteine (situativ pro Szene wählen – keine pauschale Pflicht für jedes 3D-Video):**
1. **Geometrie & CAD (`blender-lib/cad_parts.py`, `Build123d`, `electro_parts.py`):** Wenn präzise Mechanik oder reale Baugruppen gefragt sind – echte gefaste Schrauben, Gabelgelenke, Profile, Federn, Rippen statt primitiver Klötze. Für stilisierte, organische oder abstrakte Welten sind freie Meshes, Geometry Nodes oder 2D-Animation oft die bessere Wahl.
2. **Materialien & Licht (`blender-lib/pro_materials.py`, HDRI, Toon-/Studio-/Tageslicht):** Physikalisch plausible PBR-Materialien (Gussstahl, Eloxal, Kunststoff, AO, Compositor) für realistische Szenen; bewusste stilisierte oder reduzierte Shader für Miniatur-, Grafik- oder Erklärwelten.
3. **Bewegung & Inszenierung (`blender-lib/keyframes.py`, `geometry_qa.py`, `vfx_fx.py`, `characters.py`, `volumetrics.py`):** Echte F-Curves, geprüfte Kinematik/Kontakte (`geometry_qa.py`), Shape-Key-Morphs, optionale Figuren, gezielte Volumen-Effekte und **situatives Motion Blur** (z. B. 180° bei schnellen Bewegungen, aus bei gestochen scharfen Technik-Makros/Grafiken) sowie fachlich motivierte Kamerawechsel (`bind_camera_cut`).
4. **Dramaturgie-Struktur (für Shorts, Richtwert 60–90 s):** Einstieg mit beobachtbarer Alltagsfrage oder sichtbarem Auslösevorgang → Schritt-für-Schritt-Mechanismus (Ursache-Wirkung-Kette) → klares, sichtbares Aha-Finale. Keine pauschale Sekunden-Schablone; die Länge richtet sich nach Verständlichkeit. Kein 1:1-Klon eines einzelnen Kanals – eigener **Wisonaut-Signature-Look**!
5. **Render-Engine & Overlays (`editorial_hud.py`, Manim, Remotion):** Blender 5.2 EEVEE Raytracing oder Cycles Metal GPU passend zur Szene. `editorial_hud.py` (Swiss-Editorial, 3D-getrackte Haarlinien) ist eine **optionale** Overlay-Methode – nicht verpflichtend, wenn transparente Manim-Overlays, direkte 3D-Hinweise oder reine Bildsprache klarer sind.

*(Hinweis: Legacy-`Bildfolge`-Projekte wie `videos/2026-11-29_wie-funktioniert-gps/` bleiben aus Kompatibilitätsgründen im Repo und werden weiterhin von `npm test` geprüft.)*

## 4. Medien-Regel: 0 Credits / Kein Google Flow für Wisonaut

Für Wisonaut-Shorts und -Langvideos werden **keine** externen KI-Video-Credits (Google Flow / Veo / Higgsfield) verbraucht. Alle 3D-Welten, Texturen und Animationen laufen 100 % lokal über Blender 5.2 (`blender-lib/`), kostenlose Poly-Haven-CC0-Assets (`fetch_cc0_assets.py`), Manim, Qwen3-TTS, Whisper.cpp und lokale SFX.

## 5. Prüfen vor Abgabe

- Einzelbilder an mehreren Zeitpunkten ziehen und ansehen: `ffmpeg -ss <s> -i export/<datei>.mp4 -frames:v 1 frame.png`.
- Nichts abgeschnitten, Text lesbar, Labels erscheinen zum richtigen Wort, Untertitel (Short) eine Zeile, unten frei.
- Technik fachlich korrekt (Teile, Reihenfolge, Zahlen = Quellen).
- `npm run check` grün.
- Dem Nutzer sagen, was geprüft wurde und was nicht (z. B. Ton nicht angehört).

## 6. Git

- Remote: `github.com/memetreza34-ux/Technik-Kanal` (**öffentlich** – keine Schlüssel, Passwörter, privaten Daten committen).
- Auf einem Feature-Branch arbeiten, nicht direkt auf `main`. Commit-Nachrichten auf Deutsch. Nur committen/pushen, wenn der Nutzer es will.

## 7. Feste Regeln (immer)

- **Alle Dateien auf der SSD**, nie auf dem Mac-Speicher.
- **Text kommt nie aus der KI** – alle Beschriftungen und Untertitel setzt Remotion.
- Eigener Kanalname **„Wisonaut“** (Branding in `channel/branding/`) – keine fremden Marken oder Kanäle kopieren.
- **Stil & Qualität:** Bewährter ursprünglicher Wisonaut-Stil (`Kugelschreiber`, `Türschloss`, `4ce4981`) als Ausgangspunkt, gezielt veredelt durch optionale Module (`geometry_qa.py`, `pro_materials.py`, `sound_library.py`, Three.js/GLSL, Manim, Remotion). Ausschließlich **100 % codebasierte visuelle Produktion**, **keine** KI-generierten Bilder oder Videos, **keine** kostenpflichtigen Credits. Verworfen bleiben ungeprüfte KI-Slop-Clips, billige Primitiv-Klötze ohne Detail und Deko-Effekte ohne Erklärwert.
- **Jedes Video individuell & kein Dauer-Schwarz / keine Nachtwelt-Pflicht:** Hell, Tageslicht, Technikraum, Natur, Studio oder gezielt dunkel – immer so, wie die jeweilige Szene am besten verständlich und sehenswert wird.
- **3-Wochen-Aufräumregel (T7):** Arbeitsdateien, Roh-Frames (`frames_draft/`, `frames_final/`, `frames_check/`) und erledigte Ausgaben unter `/Volumes/T7/Technik-Ausgaben/`, die **älter als 21 Tage (3 Wochen)** sind, dürfen gelöscht werden, damit die SSD frei bleibt. **Niemals** löschen: `blender-lib/`, `Branding-Wisonaut/` und die im Repo gesicherten Skripte (`produktion/`).
- Bestehende Videos nur auf ausdrücklichen Wunsch umbauen.
