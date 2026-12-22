# Wisonaut – Einheitlicher Produktionsstandard (Single Source of Truth)

> Verbindliche Referenz für alle neuen **9:16-Shorts** und **16:9-Langvideos** des deutschsprachigen Technik-Kanals **Wisonaut**.
> Alle anderen Produktionsdokumente (`README.md`, `AGENTS.md`, `CLAUDE.md`, `PRODUKTION.md`, `docs/RAHMEN.md`, `produktion/ANTIGRAVITY.md`) verweisen auf diesen Standard.

---

## 1. Architektur & Kostenregel (100 % lokal, 0 Credits)
- **Verbindlicher Stack:** Blender 5.2 LTS (`blender-lib/`), Manim Community (unsichtbare Physik/Diagramme), Remotion (2D/Schaltplan/Legacy-Szenen), Qwen3-TTS (lokal, Master-Referenz `channel/audio/reference/user_voice_reference.wav`), Whisper.cpp (`short:captions`), `ffmpeg`/`ffprobe` und lokale SFX (`public/sfx/`).
- **Keine bezahlten Dienste / keine KI-Video-Credits:** Für Wisonaut werden weder Google Flow noch externe KI-Videogeneratoren verwendet.
- **Speicherort:** Projektcode im Repo `/Volumes/Mac-Projekte/Home/Technik`; große Medien, Renders, Cache und CC0-Assets ausschließlich auf der externen SSD `/Volumes/T7/Technik-Ausgaben/`.

---

## 2. Formate, Laufzeiten & Bildrate

| Format | Auflösung | FPS | Richtwert-Laufzeit | Grundprinzip |
|---|---|---|---|---|
| **Short (9:16)** | `1080 × 1920` | **30 fps** | **60–90 s** (Kurz-Stiltests: 15–30 s) | Eine Alltagsfrage, eine klare Ursache-Wirkung-Kette, ein sichtbares Aha-Finale. |
| **Langvideo (16:9)** | `1920 × 1080` | **30 fps** | **5–10 Min.** (Pilotsequenz: 2–3 Min.) | Mehr-Kapitel-Dramaturgie mit echter technischer Tiefe – keine aneinandergereihten Shorts. |

- **Qualität vor Stoppuhr:** Die konkrete Dauer richtet sich nach der **Erklärqualität und dem Thema**, nicht nach einer starren Sekundenzahl.
- **Einheitliche 30 FPS** für beide Formate (kompatibel mit `scripts/verify-render.mjs`, `compose.py` und Remotion).

---

## 3. Skripterstellung & Faktenprüfung
- Natürliches, klares Hochdeutsch im Präsens als zusammenhängender Fließtext (`script-fliesstext.txt`).
- **Einstieg ohne Leerlauf:** Erstes Bild und erster Satz zeigen sofort den beobachtbaren Effekt, das Problem oder die zentrale Frage (kein statisches Cover als Eröffnungsszene).
- **Fachliche Verlässlichkeit:** Jedes Projekt enthält `quellen.md` mit seriösen technischen Quellen (Normen wie DIN/VDE/IEC, Hersteller-Datenblätter, Fachliteratur). Keine erfundenen Messwerte, keine gefährlichen Handlungsanleitungen an Netzspannung.
- **Vereinfachungen kennzeichnen:** Wo ein Modell vereinfacht, muss dies fachlich sauber bleiben und darf keinen falschen Wirkmechanismus suggerieren.

---

## 4. Storyboard & Visuelle Regie (`storyboard.json`)
Jede neue Produktion besitzt eine strukturierte `storyboard.json` (kompatibel mit `compose_config.json` und `cues.json`). Jede Szene dokumentiert mindestens:
- `scene_id`, `duration`, `narration`, `learning_objective`
- `visual_subject`, `mechanism_or_process`
- `camera_plan`, `animation_events`, `labels`, `sound_events`
- `transition`, `quality_checks`

**Grundgesetz der Animation:** Jede Bewegung, jeder Schnitt und jeder Effekt muss eine **fachliche Aussage** beweisen. Keine dekorative Dauerbewegung, keine unbegründeten Partikel, kein Dauer-Zoom.

---

## 5. Visuelle Vielfalt, 3D-Animation & Kameraführung
- **Keine Einheits-Welt / keine Nacht- oder CAD-Pflicht:** Wähle pro Thema und Szene aus dem [14-Methoden-Entscheidungssystem](../produktion/VISUELLE-NEUAUSRICHTUNG.md) (fotorealistisch, stilisiert, Miniatur/Diorama, Schnittmodell, 2D, Charakter, Physiksimulation, prozedural, Isometrie, Makro/Mikro, Infografik, Hybrid). Bestehende Welten (`worlds.py`, `add_black_stage`) bleiben als *Optionen* erhalten.
- **Prioritätenfolge für technische Schnittmodelle (`Build123d` + `blender-lib/`):**
  1. Plausible technische Geometrie (`cad_parts.py`, `parts.py`, echte Profile/Schrauben/Federn statt primitiver Klötze)
  2. Saubere, mechanisch korrekte Bewegungen (`keyframes.py` mit echten F-Curves, `animate_mechanical_snap`)
  3. Verständliche Schnittansichten (`add_live_cutaway`, saubere Gehäuseöffnung)
  4. Kontrollierte Beleuchtung (`worlds.py`, CC0-HDRIs, `pro_materials.py` mit AO-Fugen)
  5. Fachlich motivierte Kamerafahrten & Schnitte (Wechsel **nur** bei neuem Erklärschritt, neuem Bauteil oder Ebenenwechsel – **nie** bloß weil ein Zeitintervall abgelaufen ist)
  6. Lesbare Bauteilmarkierungen (`TrackRecorder` / `editorial_hud.py`)
  7. Klare visuelle Hierarchie & wiederverwendbare Baugruppen
- **Bühne & Hintergrund:** Immer passend zur Aussage der Szene – hell, Tageslicht, reale Umgebung, stilisierte Miniatur, neutrales Studio oder gezielt dunkel. Reines Studio-Schwarz ist nur eine Option für isolierte Detail-Schnitte, niemals Pflicht.

---

## 6. Sprecher, Audio & Sounddesign
- **Stimme:** Lokales Qwen3-TTS mit Armans Master-Referenz (`config/voice-policy.json`, 0,95× Tempo, natürliche Satzpausen). Ziel-Dateiname im Projektordner: `audio/voiceover.wav` (mit Rückwärtskompatibilität zu `voiceover-final.wav`).
- **Lautheit & Verständlichkeit (einheitlicher Zielwert):** Gemixte Videos mit Sprache: Ziel **`-16 bis -14 LUFS`** (akzeptabler Toleranzkorridor: **`-20 bis -12 LUFS`**), True Peak Ziel **`<= -1,0 dBTP`**, automatischer Hard-Gate in `qa-render.mjs`: **`<= -0,5 dBFS`**, kein Clipping. SFX-only-Vorschauen (ohne Sprecher) dürfen leiser sein, solange `True Peak <= -0,5 dBFS`.
- **Zeitgesteuerte Soundevents:** Mechanische und elektrische Geräusche (`public/sfx/`) werden über `sound_events` direkt an die echten Animationszeitpunkte gekoppelt (z. B. Klicken beim Auslösen, elektrisches Brummen, Lichtbogen-Knall).
- **Ducking:** Raum-Ambient und eventuelle Hintergrundmusik bleiben dezent im Hintergrund und dürfen die Sprecherstimme niemals überdecken.

---

## 7. Schnitt, Untertitel & Safe-Zones
- **Shorts (9:16):**
  - Untertitel im unteren Drittel (`y = 1420`), **einzeilig** (max. 860 px breit), gesprochenes Wort in der einheitlichen Video-Akzentfarbe (`accent_color`).
  - Intro-Titel nur in den ersten **0–2,5 s** (max. `2,8 s`), danach komplett ausblenden (`headings: []`).
  - Safe-Zones: unten ab `y = 1530` frei, rechter Rand `120 px` zwischen `y = 900–1700` frei.
- **Langvideos (16:9):**
  - Klare Swiss-Editorial-Bauteilbeschriftungen (`editorial_hud.py`), saubere Kapitelübergänge, separates Thumbnail (`export/thumbnail.png` / `cover.jpg`) außerhalb des Videostreams.

---

## 8. Render- & Qualitätskontrolle (6 getrennte Dimensionen)
> Ein grünes `npm run check` oder `npm test` beweist **ausschließlich technische Funktionsfähigkeit** (Punkt 1) – niemals automatisch hohe Animationsqualität!

1. **Technische Funktionsfähigkeit (automatisiert):** Storyboard/Timeline-Sync, Textabgleich, `npm run check`, `npm test`, `qa-render.mjs` (Frames, FPS, Auflösung, Audio-LUFS/Peak), Geometrie-/Kontakt-Checks.
2. **Fachliche Korrektheit (manuell + Quellen):** `quellen.md`, reale Normen/Mechanismen, keine KI-Clips als Fachquelle, ehrliche Vereinfachungen.
3. **Visuelle Qualität (manuell an echten Frames):** Licht, Material, Kanten, Schatten, keine Artefakte/Durchdringungen, Handy-Lesbarkeit.
4. **Verständlichkeit (manuell, auch ohne Ton):** Blickführung, Ursache → Wirkung, kann ein Laie den Vorgang nacherklären?
5. **Unterhaltungswert (manuell):** Einstiegs-Hook, Abwechslung, Tempo ohne Hektik, befriedigende Auflösung.
6. **Erzählerische Qualität (manuell + Hörprüfung):** Natürliche deutsche Aussprache, Betonung, Pausen und kausale SFX-Balance auf Smartphone-Lautsprecher.
