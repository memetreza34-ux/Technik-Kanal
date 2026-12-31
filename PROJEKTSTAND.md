# Wisonaut – Projektstand & Übergabe

> **Verbindlicher Produktionsstandard (ab 28.12.2026):** [docs/WISONAUT-MASTER-PRODUCTION.md](docs/WISONAUT-MASTER-PRODUCTION.md) (Master Production System V1 – hybrides codegesteuertes Studio, Animatic-Gate, Shorts 60–90 s, Langvideos 5–10 Min., Post-AAC True Peak `< -1,0 dBTP`, CC0-Assets über Poly Haven).

## Aktueller Stand · 31.12.2026 (V4 – Professionelle Animationsregie & 20-s-Bewegungsprobe)

- **Zusammenhängende, sprachsynchrone `1080×1920`-Bewegungsprobe („Warum fliegt beim Flugzeugtriebwerk fast die gesamte Luft außen am Kern vorbei?“) – BEREIT ZUR FREIGABE (`produktion/flugzeugtriebwerk-v4-sequenz/`):**
  - **Finales MP4 (`1080×1920`, `30 fps`, `600 Frames`, `20,00 s`, `17,2 MB`, H.264 High + AAC 48 kHz 192 kbps):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz/Wisonaut_Flugzeugtriebwerk_V4_Bewegungsprobe_1080x1920.mp4`
  - **Direktvergleich V2 (alt) vs. V4 (neu):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz/Wisonaut_V2_vs_V4_Direktvergleich.mp4` · `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz/Wisonaut_V2_vs_V4_Direktvergleich.jpg`
  - **20-Frame-1fps-QA-Kontaktbogen (aus fertigem MP4):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz/V4_Final_20Frames_1fps_QA.jpg`
  - **Bearbeitbare persistente Blender-Szene (Cycles Metal GPU, AgX, GPU-OIDN):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v4-sequenz/turbofan_bypass_v4.blend`
  - **Reproduzierbare Skripte & Hybrid-Overlay:** [produktion/flugzeugtriebwerk-v4-sequenz/build_bypass_v4_scene.py](produktion/flugzeugtriebwerk-v4-sequenz/build_bypass_v4_scene.py) · [produktion/flugzeugtriebwerk-v4-sequenz/compose_v4_final.py](produktion/flugzeugtriebwerk-v4-sequenz/compose_v4_final.py) · [src/demos/TurbofanV4Overlay.tsx](src/demos/TurbofanV4Overlay.tsx) · [produktion/flugzeugtriebwerk-v4-sequenz/script-fliesstext.txt](produktion/flugzeugtriebwerk-v4-sequenz/script-fliesstext.txt) · [produktion/flugzeugtriebwerk-v4-sequenz/quellen.md](produktion/flugzeugtriebwerk-v4-sequenz/quellen.md)
  - **Verifizierte Audio- & QA-Prüfung:** Wisonaut-Stimme (`19,05 s`, `58` Wörter, Whisper-Alignment `91 %` direkt), räumliches Turbofan-/Strömungs-Sounddesign + helles Musikbett, Post-AAC EBU R128 LRA `2,6 LU` (`-19,0` bis `-16,4 LUFS`), **True Peak `-4,8 dBFS`** (`< -1,0 dBTP`); 2 bewegte Blocking-Runden + unabhängiger Blind-Zuschauercheck (`short-zuschauercheck`) mit anschließender Kamera-Flügelkollisions- und Pylon-Korrektur + vollständigem Cycles-Neurender.
  - **V3-Reproduzierbarkeits-Bug mitbehoben:** `render_plate_04_twinspool_rgba()` in [produktion/flugzeugtriebwerk-v3/build_v3_design_stills.py](produktion/flugzeugtriebwerk-v3/build_v3_design_stills.py) wiederhergestellt.
  - **Nächster Schritt:** Visuelle Freigabe von Arman abwarten — **kein voller 90-s-Render vor Freigabe**, kein Merge in `main`.

### Archiv · 29.12.2026 (V3 – Root Cause Analysis, Skill Audit & 4 Designmethoden)

- **Vollständige Ursachenanalyse (Commit `af62123`), 4-Stufen-Skill-Audit, Visuelles Storyboard V3 & 4 ausgearbeitete `1080×1920`-Designbilder – BEREIT ZUR FREIGABE (`produktion/flugzeugtriebwerk-v3/`):**
  - **Root Cause & 4-Stufen-Skill-Audit (mit konkreten Codebelegen):** [produktion/flugzeugtriebwerk-v3/ROOT-CAUSE-UND-SKILL-AUDIT.md](produktion/flugzeugtriebwerk-v3/ROOT-CAUSE-UND-SKILL-AUDIT.md)
  - **Visuelles Storyboard V3 (8 gestalterisch eigenständige Szenen, 9:16-optimiert):** [produktion/flugzeugtriebwerk-v3/VISUELLES-STORYBOARD-V3.md](produktion/flugzeugtriebwerk-v3/VISUELLES-STORYBOARD-V3.md)
  - **4 ausgearbeitete `1080×1920`-Designbilder auf T7 (echtes Remotion + Blender Cycles 64 Samples + Geometry Nodes + prozeduraler Noise/Blackbody-Flammenshader + echte geschnittene HD-Hohlwelle):**
    - 4er-Übersicht: `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v3/Wisonaut_V3_4Designmethoden_Uebersicht.jpg`
    - Design 01 (Remotion Editorial Motion Design – Warm-Ivory 100-Sportwagen-Hook): `01_Remotion_Editorial_Hook_1080x1920.png`
    - Design 02 (Vertikales 9:16-Schnittmodell auf hellem Alabaster + Blender Geometry Nodes Strömungskurven + Remotion 90/10-Infografik): `02_GeoNodes_Vertical_Bypass_1080x1920.png`
    - Design 03 (Prozeduraler 3D-Noise+Blackbody-Flammenshader + echte Hohlwelle + nicht-lineare Brayton-Kurve in Remotion): `03_Procedural_Combustor_Brayton_1080x1920.png`
    - Design 04 (2D/3D-Hybrid – isolierte echte HD-Hohlwelle + goldene ND-Innenwelle als RGBA + Remotion Vektor-Drehmomentpfeile): `04_Hybrid_2D3D_TwinSpool_Hollow_1080x1920.png`
  - **Remotion-Komponenten & Blender-Skript:** [src/demos/TurbofanV3Designs.tsx](src/demos/TurbofanV3Designs.tsx) · [produktion/flugzeugtriebwerk-v3/build_v3_design_stills.py](produktion/flugzeugtriebwerk-v3/build_v3_design_stills.py) · `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v3/turbofan_v3_designs.blend`.
  - **Nächster Schritt:** Visuelle Freigabe von Arman & ChatGPT abwarten — **kein weiterer Vollrender vor Freigabe**, kein Merge in `main`, Stimme & alle früheren Produktionen unverändert erhalten.

### Archiv · 29.12.2026 (Episode 1 V2 – Abgelehnt, erhalten)

- **Vollständig überarbeitete, sprachsynchrone V2-Bewegungsvorschau (stilisierte 3D-Erklärwelt, 14 Beats) – BEREIT ZUR FREIGABE (`produktion/flugzeugtriebwerk-v2/`):**
  - **Bewegte HD-Vorschau (`720×1280`, `30 fps`, `2.805 Frames`, `93,50 s`, `54,8 MB`, H.264 High + AAC 48 kHz 192 kbps, Post-AAC True Peak `-4,7 dBFS`):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2/Wisonaut_Flugzeugtriebwerk_V2_Vorschau_720x1280.mp4`
  - **12-Frame-QA-Kontaktbogen (aus fertiger Vorschau):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2/Wisonaut_Flugzeugtriebwerk_V2_12Frames_QA.jpg`
  - **Persistente bearbeitbare `.blend`-Szene:** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-v2/turbofan_explainer_v2.blend` (EEVEE Next Metal GPU + Raytracing + AgX + Compositor `FOG_GLOW`)
  - **Neue verbindliche Regeln im Master-Standard ([docs/WISONAUT-MASTER-PRODUCTION.md](docs/WISONAUT-MASTER-PRODUCTION.md) V1.2):** *Sprechertext bestimmt die Animation* (verbindliche Script-to-Animation-Tabelle vor jedem 3D-Build), *Erklärqualität vor Fotorealismus*, *Bewegungslogik*.
  - **Fachkorrektur & Doku:** [produktion/flugzeugtriebwerk-v2/ANALYSE-V1-UND-FAKTENCHECK.md](produktion/flugzeugtriebwerk-v2/ANALYSE-V1-UND-FAKTENCHECK.md) (kontinuierliche Verbrennung statt „explosionsartig“, neue V2-Stimme `92,95 s`, `259` Whisper-Wörter, `95 %` direkt erkannt) · [produktion/flugzeugtriebwerk-v2/SCRIPT-ANIMATION-MAP.md](produktion/flugzeugtriebwerk-v2/SCRIPT-ANIMATION-MAP.md).
  - **Nächster Schritt:** Visuelle & inhaltliche Freigabe von Arman abwarten — **erst danach** erfolgt der finale 1080×1920-Render (kein Merge in `main`, alle V1-Dateien erhalten).

### Archiv · 29.12.2026 (Episode 1 V1 – Abgelehnt, erhalten)

- **Erste vollständige reguläre Premium-Folge nach dem neuen Blender-Artist-Mindeststandard – FERTIGGESTELLT (`produktion/flugzeugtriebwerk-pro/`):**
  - **Finales MP4 (`1080×1920`, `30 fps`, `2760 Frames`, `92,00 s`, `103,6 MB`, H.264 High + AAC 48 kHz 192 kbps):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/Wisonaut_Flugzeugtriebwerk_FINAL_1080x1920.mp4`
  - **Animatic (Timing-Kontrolle vor Vollrender):** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/Wisonaut_Flugzeugtriebwerk_Animatic_1080x1920.mp4` (`5,4 MB`)
  - **Cover (`1080×1920`) & 12-Frame-QA-Kontaktbogen:** `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/Wisonaut_Flugzeugtriebwerk_Cover_1080x1920.jpg` · `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/Wisonaut_Flugzeugtriebwerk_12Frames_QA.jpg`
  - **Zwei vollständig bearbeitbare, persistente `.blend`-Szenen auf T7:** `airport_runway_pro.blend` (Golden-Hour-Flughafen mit `A350_nologo.glb` CC BY 4.0, 2K-PBR-Asphalt, Poly-Haven-CC0-Flutlichtmasten, Terminal & Tower) und `turbofan_cutaway_pro.blend` (Luftfahrt-Prüfstand mit mehrstufigem 3D-Turbofan-Schnittmodell, animierter Verkleidung, 22-Blatt-Fan, 7-stufigem Verdichter, 12 Einspritzdüsen, Brennkammer-Plasma, 4-stufiger Turbine & konzentrischen Antriebswellen).
  - **Stimme, Ton & Untertitel:** Kalibrierte Wisonaut-Stimme (`stickman-user-clone`, `91,45 s`, `255` Whisper.cpp-Wörter, `96 %` direkt erkannt), dynamisches Minimal-Tech-Musikbett, kausale Turbofan-SFX, wortgenaue Gold-Highlight-Untertitel + 4 dezente Physik-Callouts.
  - **Verifizierte Post-AAC-Audio-Vermessung:** LRA `2,3 LU` (`-18,6` bis `-16,4 LUFS`), **True Peak `-4,6 dBFS`** (streng `< -1,0 dBTP`).
  - **Quellen, Caption & Lizenz-Manifest:** [produktion/flugzeugtriebwerk-pro/quellen.md](produktion/flugzeugtriebwerk-pro/quellen.md) · [produktion/flugzeugtriebwerk-pro/caption.txt](produktion/flugzeugtriebwerk-pro/caption.txt) · `/Volumes/T7/Technik-Ausgaben/flugzeugtriebwerk-pro/assets/ASSETS_LICENSES.json`.
  - **Nächster Schritt:** Abnahme von Arman abwarten (kein Merge in `main`, keine automatische Veröffentlichung).

### Vorheriger Stand · 29.12.2026 (Hafen-Pro-Referenz)

- **Professional Blender Artist Workflow – Sichtbarer Qualitäts-Durchbruch an 1 voll ausgearbeiteter Hafen-Einstellung (`produktion/stahlschiff-pilot/build_hafen_pro_scene.py`):**
  - **Bearbeitbare persistente `.blend`-Datei:** `/Volumes/T7/Technik-Ausgaben/stahlschiff-hafen-pro/stahlschiff_hafen_pro.blend`
  - **Bewegtes 6,0-s-Cycles-MP4 (`1080×1920`, `30 fps`, `180 Frames`, `8,6 MB`, H.264 High + AAC 48 kHz, Post-AAC True Peak `-14,7 dBFS`):** `/Volumes/T7/Technik-Ausgaben/stahlschiff-hafen-pro/Wisonaut_Hafen_Pro_6s_1080x1920.mp4`
  - **Direkter Vorher-vs.-Nachher-Vergleich (`2160×1280`):** `/Volumes/T7/Technik-Ausgaben/stahlschiff-hafen-pro/Vorher_vs_Nachher_Hafen.jpg` (altes EEVEE-Hafenbild vs. neues Cycles-Pro-Rendering F001 & F180)
  - **Eingesetzte CC0-Assets (Poly Haven, mit Lizenz-Manifest `ASSETS_LICENSES.json` auf T7):** `alkantstrand_sunset_2k.hdr` (HDRI), `corrugated_iron` (2K PBR), `metal_plate` (2K PBR), `brushed_concrete_03` (2K PBR), `barrel_03` (2K GLTF 3D-Prop).
  - **Artist-Workflow:** 2 iterative Lookdev-Runden (`F001`/`F090`/`F180` visuell geprüft), echter Blender-`OCEAN`-Modifier, Cycles Metal GPU (`AgX - Medium High Contrast`, GPU-OIDN, Compositor `FOG_GLOW`), 3 Fachwerk-Containerbrücken, Vordergrund-Kaimauer mit Poller/Hanftau/CC0-Fässern für Tiefenstaffelung & Parallax, `TRACK_TO`-Kamera mit Bezier-F-Curves & Tiefenschärfe (`f/4.5`).
  - **Nächster Schritt:** Visuelle Rückmeldung von Arman abwarten (kein Merge in `main`, keine weiteren Vollvideos ohne Freigabe).

### Vorheriger Stand · 28.12.2026

- **Erste vollständige Folge nach Master Production System V1 – „Warum schwimmt ein riesiges Stahlschiff?“ (`produktion/stahlschiff-pilot/`) – FINAL VISUAL PRODUCTION ABGESCHLOSSEN:**
  - **Finales MP4 (`1080×1920`, `30 fps`, `69,50 s`, `121 MB`, H.264 + AAC 48 kHz):** `/Volumes/T7/Technik-Ausgaben/stahlschiff-pilot/Wisonaut_Stahlschiff_FINAL_1080x1920.mp4`.
  - **5 individuell gestaltete 3D-Welten** (Unterwasserwelt, Golden-Hour-Hafenwelt, Eichenholz-Laborwerkbank mit Messingwaage & Glas-Aquarien, offener 3D-Schiffsquerschnitt mit Spanten & Kran-Beladung, dramatisches Leck) in Blender 5.2 EEVEE Metal GPU (`2085 Frames`), kombiniert mit transparentem Remotion-Overlay (Wisonaut-Typografie, Kraftpfeile $F_G$/$F_A$, Fokus-Untertitel), Wisonaut-Stimme (`68,66 s`), dynamischer Musik & kausalen SFX.
  - **Verifizierte Post-AAC-Audio-Vermessung:** Integriert `-17,0 LUFS`, LRA `2,2 LU`, **True Peak `-1,8 dBTP`** (streng `< -1,0 dBTP`).
  - **Nächster Schritt:** Abnahme von Arman abwarten (kein Merge in `main`, keine automatische Veröffentlichung).
- **Systemkonsolidierung abgeschlossen:** Alle widersprüchlichen Einzelstandards sind in [docs/WISONAUT-MASTER-PRODUCTION.md](docs/WISONAUT-MASTER-PRODUCTION.md) zusammengeführt (`4a4cfab`).
- **Anatomy (MIT) integriert:** `src/lib/anatomy/` + `scripts/anatomy/test-anatomy-integration.mjs` (geprüft, deterministisch framebasiert für Remotion, kartenlos).
- **Sicherheitsgurt-V2-Auswertung & 3 Erzählkonzepte:** In [produktion/sicherheitsgurt-v2/ERZAEHLKONZEPTE-ABC.md](produktion/sicherheitsgurt-v2/ERZAEHLKONZEPTE-ABC.md) gesichert; alle bisherigen Produktionen bleiben geschützt erhalten.

---

## Kanalziel laut Arman · 22.12.2026

Wisonaut erklärt Technik auf Deutsch so einfach und präzise, dass Zuschauer den Vorgang anschließend selbst erklären können. Shorts dauern in der Regel 60–90 Sekunden, YouTube-Langvideos 5–10 Minuten. Die zehn Sekunden zum LS-Schalter sind ein Szenentest.

Vor dem Skript eine konkrete Zuschauerfrage und die Antwort in einem Satz formulieren. Jede Szene soll einen Teil der Antwort sichtbar machen. Je nach Thema zwischen Alltagswelt, Schnittmodell, Makroaufnahme und vereinfachter Animation wechseln. Erfolgreiche Technikvideos auf Instagram, TikTok und YouTube auf Einstieg, Bildführung, Tempo und Auflösung untersuchen. Für Wisonaut eigene Texte, Motive und Inszenierungen entwickeln.

Reichweite, echte Kommentare und langfristige Einnahmen sind Ziele. Nach Veröffentlichung Zuschauerbindung, Absprünge und Rückfragen auswerten. Fachliche Genauigkeit hat Vorrang. Beim LS-Schalter die Vorschauen auch danach beurteilen, ob Laien erkennen, warum beim Öffnen noch ein Lichtbogen entsteht und wie er erlischt.

## Bildregie für neue Themen · Vorschlag vom 22.12.2026

Aus den [drei lokalen Referenzen](produktion/ANTIGRAVITY.md) jeweils das passende Prinzip wählen. Wie beim Heizkörper die Kamera dem Vorgang folgen lassen, wie beim Akkuschrauber zwei Bewegungen direkt vergleichbar machen, wie bei der Wärmepumpe die Beschriftung mit der Erklärung abstimmen. Lokale Clips vor Ort sichten.

| Zuschauerfrage | Bildidee | Online-Beispiel zur Vorbereitung |
| --- | --- | --- |
| Wo steckt die Funktion? | Vom vertrauten Gegenstand zu den entscheidenden Schichten zoomen. Eine Ecke als Orientierung behalten. | [Branch Education · Touchscreen](https://www.youtube.com/watch?v=cFvh7qM6LdA) |
| Was blockiert oder entriegelt? | Schnittansicht halten, vor und nach der Bewegung dieselbe Kontaktstelle zeigen. | [Jared Owen · Schloss](https://www.youtube.com/watch?v=smIdInCQ-kU) |
| Was treibt die Bewegung an? | Nur die aktiven Wicklungen und Feldrichtung schematisch einblenden. Dann zur Mechanik zurückkehren. | [The Engineering Mindset · Pumpenmotor](https://theengineeringmindset.com/how-multispeed-pumps-work/) |

Die Bildideen sind eigene Ableitungen aus Beschreibungen und Fachtext. Vor der Übernahme konkreter Schnitte das Original sichten. Keine Pflicht, alle Stile pro Video zu verwenden.

LS-Pilot: Mit dem offenen Kontakt und dem leuchtenden Spalt beginnen. Frage „Die Kontakte sind schon auseinander. Warum fließt trotzdem noch Strom?“ Zurück zur Auslösung, die Spule kurz schematisch erklären, dann am gleichen Bildausschnitt die Trennung zeigen. Lichtbogen bis zur Löschkammer verfolgen. Am Schluss denselben Spalt ohne Lichtbogen zeigen. Prüfen, ob ein Laie den Unterschied erklären kann. Die V4.3-Tonabnahme bleibt offen.

## Armans Kurzvideo-Vorbilder für Instagram und TikTok · 22.12.2026

Diese vier Beispiele ergänzen @haustechnikehrlich. Titel und Accounts von Arman. Keine eigene Sichtung der Originalvideos. Die folgenden Fragen sind Prüfideen.

- @sparethoughtstudios · How do the supermarket gates work? · Instagram. Wie führt die Szene vom Alltagsgerät zum unsichtbaren Prinzip?
- @so.thats.how · Snowboard – Why faster feels easier? · TikTok. Wie werden zwei Geschwindigkeiten vergleichbar?
- @zekoshows / @zekoexplains · How do you fix a cable 4 km under the ocean? · Plattform und Alias offen. Wie bleibt die räumliche Orientierung über große Distanzen erhalten?
- @inside_decoded · 3D RECREATION – …is upside down · Instagram, F1 und Abtrieb. Wann wird das überraschende Bild erklärt?

Vor einer Stilanalyse Originale oder lokale Kopien suchen. Mit Zeitmarken Einstieg, Kamera, Erklärung, Ton und Auflösung belegen. Keine Like-Zahlen als gesichert übernehmen.

## Aktueller Produktionsstand

**26.12.2026 · Rückkehr zum ursprünglichen Wisonaut-Stil (mit gezielten Code-Only-Upgrades) bestätigt.** Branch: `feat/wisonaut-quality-upgrade` (kein Reset, kein ungeprüfter Merge in `main`, alle bisherigen Experimente erhalten).

- **Visuelle Grundlage:** Ursprüngliche erfolgreiche Videos (`Kugelschreiber-35s.mp4`, `Tuerschloss-58s.mp4`) sowie stabiler `main`-Stand **`4ce4981`** (`Zylinderschloss CAD` + 8 Blender-Pro-Module).
- **Verbindliche Grundsätze** dauerhaft in [AGENTS.md](AGENTS.md) verankert: jede Folge individuell · ausschließlich codebasierte visuelle Produktion · **keine KI-generierten Bilder oder Videos** · **0 Credits** · keine starre Farbpalette/Umgebung/Engine · Verständlichkeit, Fachlichkeit & Unterhaltungswert zuerst · kontinuierliche Verbesserung an echten Videoproduktionen.
- **Erhaltene optionale Verbesserungen auf `feat/wisonaut-quality-upgrade` (`4ce4981..HEAD`):**
  - `blender-lib/geometry_qa.py` + `blender-lib/test_phase02.py` (Geometrie-, Kontakt-, OBB/SAT- & Kinematik-Prüfungen)
  - `blender-lib/sound_library.py` (kausales prozedurales Sounddesign)
  - `blender-lib/compose.py` (erweiterte transparente Overlay-Brücke inkl. Cross-FPS-Clamping)
  - `blender-lib/electro_parts.py`, `scripts/qa-render.mjs`, `scripts/check-production.mjs`, `scripts/lib/storyboard.mjs`
  - `produktion/code-only-experiments/build_planetary.py` (Blender 5.2 Cycles, 20°-Involuten-Zahnräder, studio-lit)
  - `src/demos/Doppler3D.tsx` + `produktion/code-only-experiments/build_doppler_audio.py` (Three.js + GLSL-Wellenfeld-Shader + Remotion + Live-Oszilloskop)
- **Vergleichstafel (T7):** `/Volumes/T7/Technik-Ausgaben/fallback-vergleich/Wisonaut_Original_vs_CodeOnly_Vergleich.jpg`.
- **Nächster Schritt:** Themenfreigabe von Arman abwarten (5 neue Vorschläge im Abschlussbericht vom 26.12.2026) — **noch keine vollständige Videoproduktion starten**.

---

### Archiv: Phase 05 – Poly Haven CC0 GLTF Workflow (23.12.2026)

- **Wichtigste Erkenntnis:** Auf unserem **MacBook Air M4 (16 GB RAM)** sind lokale Image-to-3D-/Video-Modelle (`trellis2mlx`, `trellis-mac`, `mlx-video`) speicher-/zeitkritisch. Die **Poly Haven CC0 API** (`522` kostenlose, kommerziell freie GLTF-Modelle, PBR-Texturen & HDRIs) liefert dagegen sofort fotorealistische Alltagsgegenstände (`lightbulb_01`, `lightbulb_led` in `< 0,2 s` geladen!).
- **Drei echte 9,0-s-Vergleichsvorschauen (`540×960`, 30 fps, H.264/AAC) auf `/Volumes/T7/Technik-Ausgaben/phase05-workflow/`:**
  - **Test A (`test_a_remotion_r3f.mp4`, `1,3 MB`):** Three.js + React Three Fiber + Remotion + CC0-GLTF — **`11,9 s` Renderzeit** (14× schneller als Blender!), helle Editorial-Bühne + scharfe React-Motion-Design-Karten.
  - **Test B (`test_b_blender_cc0.mp4`, `1,3 MB`):** Blender 5.2 + Studio-HDRI + CC0-GLTF (`2m 42s`) — stärkste Glasreflexionen & warmes Glühen.
  - **Test C (`test_c_hybrid_cc0_manim.mp4`, `1,3 MB`):** Hybrid aus Blender CC0 + transparentem Manim-Energiefluss-Overlay (`95 % Hitze / 5 % Licht` vs. `80 % Licht / 20 % Wärme`).
  - **Vergleichstafel (`155 KB`):** `phase05_comparison_sheet.jpg` (visuell geprüft via `read_file`).
- **Doku, Recherche & Workflow-Empfehlung:** [produktion/phase05-workflow/README.md](produktion/phase05-workflow/README.md).
- **Nächster Schritt:** Feedback von Arman & ChatGPT zu Test A vs. B vs. C — Empfehlung: **Test A (Remotion + R3F + CC0-GLTF)** als schneller Hauptstack, **Test B/C** gezielt für fotorealistische Glas-/Metall-Hero-Szenen.

---

### Archiv: `@so.thats.how`-Analyse + `REISSVERSCHLUSS.` (23.12.2026)

**23.12.2026 · `@so.thats.how`-Analyse (12 Originalvideos) + neue eigenständige Kurzanimation `REISSVERSCHLUSS.` (7 s, 0 Credits).** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `14e7928`). Kein Merge in `main`, keine Induktions-Tests mehr, keine KI-Video-Credits.

- **Analyse `@so.thats.how` (12 Reels direkt im Browser geprüft):** [produktion/sothatshow-analyse.md](produktion/sothatshow-analyse.md)
  - **Zentrale Erkenntnis:** Instagram markiert die geprüften Reels offiziell als **`KI-Inhalte`**, Profil-Bio nennt **`Made on @higgsfield.ai`**.
  - **Unsere kostenlose Übertragung:** Radikale Klarheit, 3-Farben-Harmonie, ein einziger mechanischer Kern, Editorial-Titelkarte (gelbes Eyebrow + fetter weißer Titel mit gelbem Punkt + Ein-Satz-Hook) und ruhige Bewegung — **100 % deterministisch & fachlich exakt in Blender 5.2**.
- **Neue eigenständige Animation:** [produktion/reissverschluss-short/](produktion/reissverschluss-short/)
  - **MP4 (`540×960`, 30 fps, `7,00 s`, H.264/AAC, `3,3 MB`):** `/Volumes/T7/Technik-Ausgaben/reissverschluss-short/wisonaut_reissverschluss_7s.mp4`
  - **Storyboard-Strip (`205 KB`):** `/Volumes/T7/Technik-Ausgaben/reissverschluss-short/reissverschluss_storyboard_strip.jpg` (visuell geprüft via `read_file`).
  - **Ehrliche Restkritik:** Im geschlossenen Zustand ist zwischen linker und rechter Zahnreihe noch ein kleiner Spalt (besser echte Haken-/Mulden-Verzahnung); `tape_l/r`-Segmente und 3-teiliger Y-Keil können für ein Finale zu durchgehenden Bändern & einem einteiligen gefrästen Y-Körper verfeinert werden.
- **Nächster Schritt:** Feedback von Arman und ChatGPT abwarten — erst danach Verfeinerung oder Full-HD-Ausbau.

---

### Archiv: Phase 04 – Drei Produktionsansätze (A / B / C, 23.12.2026)

**23.12.2026 · Phase 04 – Drei Produktionsansätze (A: Blender 3D, B: Manim 2D-Motion-Graphics, C: Hybrid) als echte 6-s-Bewegungsproben.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `dda2f6c`). Kein Merge in `main`, keine vollständigen Videos, 0 Credits.

- **Referenzen geprüft:** `goinsidemachines/blender-shorts-agent` (MIT, GitHub), `sparethoughtstudios.com`; `Qw_G8p-e4ds` war nicht indexiert (nicht fantasiert).
- **Gemeinsamer Erklärschritt (6,0 s, `540×960`, 30 fps, H.264/AAC):** „Warum wird auf Induktion nur der Stahltopf heiß?“
  - **Ansatz A:** `/Volumes/T7/Technik-Ausgaben/phase04-approaches/approach_a_blender3d.mp4` (`1,8 MB`) — animierte Glaskeramik-Freilegung, Kupferspulen, Wechselfeld, Wirbelströme, Siedeblasen, 3-Phasen-Kamera.
  - **Ansatz B:** `/Volumes/T7/Technik-Ausgaben/phase04-approaches/approach_b_manim_mograph.mp4` (`200 KB`) — redaktionelle 2D-Motion-Graphics (A/B-Split, rotierende Wirbelströme, AC-Sinuswelle, Live-Temperaturbalken `22 °C → 100 °C`).
  - **Ansatz C:** `/Volumes/T7/Technik-Ausgaben/phase04-approaches/approach_c_hybrid.mp4` (`1,8 MB`) — Blender 3D + transparentes Manim-HUD über `compose.apply_overlays()`.
  - **Vergleichstafel:** `/Volumes/T7/Technik-Ausgaben/phase04-approaches/phase04_comparison_sheet.jpg` (`163 KB`, visuell geprüft via `read_file`).
- **Details & ehrliche Schwächen:** [produktion/phase04-approaches/README.md](produktion/phase04-approaches/README.md).
- **Nächster Schritt:** Entscheidung mit Arman und ChatGPT, welcher Ansatz (A, B, C oder gezielte Kombination) für das nächste echte Erklärvideo gewählt wird.

---

### Archiv: Phase 03c – Zwei überarbeitete Storytelling-Hero-Stills (23.12.2026)

**23.12.2026 · Phase 03c – Zwei überarbeitete Storytelling-Hero-Stills (`1080×1920`, Cycles 96 Samples).** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `2716e3c`). Noch **keine** Animationen gestartet, keine neuen Themen, kein Merge in `main`, 0 Credits.

- **Hero A – Tiefseekabel:** `/Volumes/T7/Technik-Ausgaben/phase03c-heroes/Hero_A_Tiefseekabel_Story.jpg` (`329 KB`) — fein geriffeltes Silt-Sediment, eingesunkenes Kabel mit Verdrängungswülsten & Geröll, begrenzte `VolumeScatter`-Atmosphäre, warmes ROV-Streiflicht über 18 helikalen Stahldrähten.
- **Hero B – Induktionsküche:** `/Volumes/T7/Technik-Ausgaben/phase03c-heroes/Hero_B_Induktion_Story.jpg` (`306 KB`) — geschlossener dunkler Unterschrank + Induktions-Chassis, geschnittene Glaskeramik-Kante, keine Neon-Torus-Ringe mehr, 128-Segment-Edelstahl- vs. Borosilikat-Topf, dezente Magnetfeld-Bögen.
- **Vorher-Nachher-Tafel (03b vs. 03c):** `/Volumes/T7/Technik-Ausgaben/phase03c-heroes/Phase03b_vs_03c_Vergleich.jpg` (`382 KB`).
- **Doku & ehrliche Restkritik:** [produktion/phase03c-heroes/README.md](produktion/phase03c-heroes/README.md).
- **Nächster Schritt:** Ausdrückliche visuelle Freigabe von Arman und ChatGPT abwarten.

---

### Archiv: Phase 03b – 6× Cycles-Lookdev-Stills (23.12.2026)

**23.12.2026 · Phase 03b – Zwei neue High-End-Cycles-Bildwelten (6× `1080×1920`, Lookdev vor Animation).** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `0399d67`). Phase 03 wurde vom Nutzer und ChatGPT visuell abgelehnt (Blockout-Optik). Statt Oberflächenkosmetik wurden zwei grundverschiedene Bildwelten in **Blender 5.2 Cycles Metal GPU + HDRI + prozeduralem PBR + OpenImageDenoise + AgX + DoF** neu gebaut. Keine Videos gerendert, kein Merge in `main`, 0 Credits.

- **Übersichtstafel:** `/Volumes/T7/Technik-Ausgaben/phase03b-lookdev/phase03b_overview_6x.jpg` (`501 KB`)
- **Konzept A – Tiefseekabel** ([world_a_subsea_cycles.py](produktion/phase03b-lookdev/world_a_subsea_cycles.py)): `A1_tiefsee_establishing.jpg`, `A2_querschnitt_hero.jpg` (18 massiv gefüllte helikale Stahldrähte, Bitumen-Garn, gebürstetes Kupfer, Alu-Barriere, Gel-Hülle), `A3_glasfaser_makro.jpg` (82 mm, `f/2.8`, farbcodierte Glasfasern im Bokeh).
- **Konzept B – Design-Küche Induktion** ([world_b_induction_cycles.py](produktion/phase03b-lookdev/world_b_induction_cycles.py)): `B1_kueche_establishing.jpg` (Granit, Quer-Fliesen, LED-Streifen, Edelstahl vs. Borosilikat), `B2_spulen_schnitt_vergleich.jpg` (archimedische 8,5-W.-Kupferspulen auf Ferrit), `B3_induktionsspule_makro.jpg`.
- **Doku & Selbstkritik:** [produktion/phase03b-lookdev/README.md](produktion/phase03b-lookdev/README.md).
- **Nächster Schritt:** Ausdrückliche visuelle Freigabe von Arman und ChatGPT zu den 6 Bildern abwarten — erst danach beginnt die Animation dieser Welten.

---

### Archiv: Phase 03 – Technische Restkorrekturen + 5 Stil-Prototypen (23.12.2026, visuell abgelehnt)

**23.12.2026 · Phase 03 – Technische Restkorrekturen + fünf individuelle Stil-Prototypen.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `78bfd1f`). Kein Merge in `main`, keine vollständige Videoproduktion, keine kostenpflichtigen Credits, keine Überarbeitung bestehender Videos.

### 1. Technische Restkorrekturen nach ChatGPT-Prüfung (`78bfd1f`)

- **`blender-lib/geometry_qa.py` (`run_sequence_qa`):**
  - Erkennt fehlende Frames (`missing_frame`, deaktivierbar via `allow_frame_gaps=True`).
  - Erkennt unbemerkt verschwundene Bauteile zwischen Frames (`part_disappeared`, konfigurierbar via `allow_dynamic_parts` / `allow_disappear_parts`).
- **`blender-lib/compose.py` (`resolve_overlay_local_index`):**
  - Nutzt `math.floor()` + Obergrenzen-Clamping (`source_frames` oder Fensterdauer): ein 1-sekündiges 30-FPS-Overlay auf einem 60-FPS-Video liefert am letzten Frame 60 exakt Quellframe **30** statt 31.
- **Tests:** `blender-lib/test_phase02.py` **19/19 PASS** (`0.118 s`).

### 2. Fünf individuelle Stil-Prototypen (`produktion/phase03-prototypes/`)

Alle gerendert als echte `5,00 s`-MP4-Vorschauen (`540×960`, 30 fps, H.264/AAC, 0 Credits) auf `/Volumes/T7/Technik-Ausgaben/phase03-prototypes/`:

- **P1 Supermarkt-Diebstahlsicherung** (`p1_supermarket_eas.mp4`): Helle Alltagswelt, Fliesenboden, Alu/Acryl-Tore mit Kupfer-Antenne, 8,2-MHz-Feld + Tag-Resonanz-Echo + LED-Alarmwechsel.
- **P2 Induktionskochfeld** (`p2_induction_compare.mp4`): Dunkles Labor-Studio, A/B-Direktvergleich Stahltopf (Wirbelströme + Glühen + Dampf) vs. Glastopf (kühl).
- **P3 Tiefseekabel** (`p3_subsea_cable.mp4`): Blaue Tiefsee-Miniatur + teleskopischer 5-Schicht-Kabelquerschnitt (PE, Stahlbewehrung, Kupferrohr, Gel-Hülle, Glasfasern mit Lichtpuls).
- **P4 Airbag und Gurtstraffer** (`p4_airbag_tensioner.mp4`): Graphit-Crashtest-Studio, kausale Zeitlupe (Vorverlagerung → Gurtstraffer → Airbag-Entfaltung → Abfangen).
- **P5 WLAN-Wohnung** (`p5_wifi_hybrid.mp4`): Helle Wohnungs-Isometrie + transparentes Manim-CE-v0.22.1-Overlay (`WLAN · Dämpfung durch Wand`, `compose.apply_overlays()`).
- **5er-Vergleichstafel:** `phase03_comparison_sheet.jpg` (visuell geprüft via `read_file`). Details & 7-Dimensionen-Bewertung siehe [produktion/phase03-prototypes/README.md](produktion/phase03-prototypes/README.md).

### Nächster Schritt

- ChatGPT-/Arman-Feedback zu den fünf Stil-Prototypen abwarten; anschließend gezieltes Qualitäts-Polish (z. B. `shade_smooth()`, P2-Volumendampf, P3-Framing, P5-Overlay-Position) oder erste echte 60–90-s-Produktion im stärksten ausgewählten Stil.

---

### Archiv: Phase 02b – Korrekturen nach unabhängiger ChatGPT-Prüfung (22.12.2026)

**22.12.2026 · Phase 02b – Korrekturen nach unabhängiger ChatGPT-Prüfung (Commit `d30b5ec`).** Bearbeitet auf `feat/wisonaut-quality-upgrade`. Kein Merge in `main`, keine vollständige Videoproduktion, keine LS-Schalter-Überarbeitung.

### Behobene Gegenproben & Erweiterungen

1. **`blender-lib/geometry_qa.py`:**
   - **`check_contact_gap()`:** Prüft jetzt zusätzlich die Überdeckung auf beiden **Nebenachsen** (`contact_lateral_miss`). Bauteile mit `gap_x = 0.0`, aber Y-/Z-Versatz schlagen zuverlässig fehl.
   - **`run_geometry_qa([])`:** Liefert ohne `allow_empty=True` jetzt **`FAIL` (`empty_scene`)** statt irreführendem `PASS`.
   - **`motion_paths` in `run_geometry_qa()`:** Führt konfigurierte `check_motion_path_jumps()` direkt im zentralen Runner aus.
   - **3D-OBB/SAT (`sat_obb_penetration`):** `extract_blender_parts()` liest jetzt evaluierte Welt-Ecken (`obb_corners`) und Achsen (`obb_axes`). Damit unterscheidet `check_no_penetration()` exakt zwischen **AABB-Fehlalarmen** bei gedrehten Bauteilen und **nachgewiesener 3D-Durchdringung** (`aabb_false_positives_cleared`).
   - **Sequenzprüfung (`run_sequence_qa`):** Prüft komplette Frame-Sequenzen inkl. Bewegungstrajektorien statt nur einzelner Standbilder.
   - **Live-Blender-Gegenprobe (`test1_kinematics_qa.py`, F1–F60):** `[geometry_qa] PASS (errors=0, warnings=0)`, **`aabb_false_positives_cleared: 31`** (alle 31 Eck-Fehlalarme der gedrehten Klinke mathematisch getrennt, ohne pauschale Ausnahme!).
2. **`blender-lib/compose.py`:**
   - **`resolve_overlay_local_index()`:** FPS-unabhängige Frame-Zuordnung für Overlays mit abweichender `source_fps` (z. B. 24/60 fps auf 30 fps Video).
   - **`validate_compose_config()`:** Prüft jetzt auch Overlay-Konfigurationen (`dir`, `fit`, `blend`, `on_missing`, `opacity`, `source_fps`, `start_s < end_s`, `start_frame <= end_frame`).
   - **`resolve_tracked_marker()`:** Kamerabezogene Marker-Nachführung als testbare Hilfsfunktion mit sicherem Clamping `[0..1]`.
   - **Strict-Modus:** Fehlende Overlay-Frames lösen über `on_missing_default="error"` auch ohne explizites `on_missing` im Overlay-Dict `FileNotFoundError` aus.
3. **Tests (`blender-lib/test_phase02.py`):** **18/18 PASS** (`0.040 s`) inkl. Tests für alle drei ChatGPT-Gegenproben, OBB/SAT, Sequenz-QA, Cross-FPS-Mapping, Config-Validierung, Strict-Modus, Tracking und **9:16 + 16:9**.
4. **Bekannte Grenzen:**
   - Für nicht-konvexe/gekrümmte Meshes ist OBB/SAT eine konservative Hüllprüfung (bei echten Konkavteilen wäre ein BVH/Trimesh-Abstandstest nötig).
   - Ohne OBB-Daten fällt `check_no_penetration()` auf AABB zurück (`strict_aabb=True` als Fehler, `False` als Warnung `penetration_possible`).
   - Audio der Phase-02-Vorschauen wurde technisch (`ffprobe`) geprüft, nicht manuell per Ohr abgehört.

### Nächster Schritt

- Freigabe für **Phase 03** (erste abwechslungsreiche Stil-Prototypen) abwarten.

---

### Archiv: Phase 02 – Flexible technische Animationsgrundlagen (22.12.2026)

**22.12.2026 · Phase 02 – Flexible technische Animationsgrundlagen abgeschlossen.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `ce7028d`). Kein Merge in `main`, keine bestehenden Videos oder lokalen `audio/`-Ordner verändert, kein vollständiges Video gerendert.

### Was in Phase 02 umgesetzt und geprüft wurde

1. **Restkorrekturen in Regel-Dokus:**
   - `AGENTS.md`: Wärmepumpe-Nachtwelt nicht mehr als „der Maßstab“ markiert; `cad_parts.py`, `pro_materials.py`, `180°-Motion-Blur` und `editorial_hud.py` als **optionale modulare Bausteine** (situativ pro Szene) statt pauschaler 3D-Pflicht formuliert.
   - `produktion/ANTIGRAVITY.md`: Pflicht zu gedimmten Räumen / tiefem Schwarz bei Explosionsansichten entfernt; 30-s-Heizkörper als Beispiel statt Maßstab eingeordnet.
2. **Wiederverwendbarer Geometrie- und Kinematik-Prüfer (`blender-lib/geometry_qa.py`):**
   - Pure-Python + Blender-`bpy`-Extraktor (`extract_blender_parts`) über evaluierte `matrix_world`-AABBs.
   - Prüfungen: `check_bbox_outliers()` (fängt z. B. Build123d-`.scale()`-Top-Level-Location-Bugs zuverlässig ab), `check_parent_child_scale()`, `check_contact_gap()`, `check_no_penetration()` (mit `allow_overlap_pairs`), `check_causal_sequence()` und `check_motion_path_jumps()`.
3. **Hybrid-Overlay-Brücke gehärtet (`blender-lib/compose.py`, `blender-lib/manim_overlay_template.py`):**
   - Neue Hilfsfunktionen `fit_rgba_overlay()`, `composite_overlay_rgba()`, `resolve_overlay_window()` und `apply_overlays()`.
   - Verhindert schwarze Ränder beim Resampling (prämultiplizierte Skalierung), erhält Seitenverhältnisse (`fit="contain"|"cover"|"stretch"`), unterstützt `start_s`/`end_s` (FPS-unabhängig), `blend="alpha"|"screen"|"add"` und explizite Fehlerbehandlung (`on_missing="error"|"warn"|"skip"`).
   - `manim_overlay_template.py` auf den in Manim CE v0.22.1 verifizierten Pfad `--transparent --format=mov` + `ffmpeg -pix_fmt rgba` korrigiert (`--format=png` rendert nur das letzte Einzelbild).
4. **Allgemeine Soundbibliothek (`blender-lib/sound_library.py`):**
   - Getrennt von `produktion/ls-schalter-v4/sound_lib_wisonaut.py` (unverändert funktionsfähig).
   - 16 lizenzfreie, 100 % prozedurale 48-kHz-Mono-Generatoren in 7 Kategorien: **Mechanik** (`mech_click`, `spring_release`, `gear_whir`), **Elektronik** (`relay_snap`, `hum_50hz`, `arc_crackle`), **Flüssigkeiten** (`water_flow`, `valve_hiss`), **Luft und Druck** (`air_whoosh_soft`, `pressure_release`), **Materialien** (`plastic_slide`, `metal_tap`), **Umgebung** (`room_tone_tech`, `room_tone_home`) und **Digitale Prozesse** (`ui_tick`, `data_pulse`), inkl. `mix_events()` mit Soft-Limiter und JSON-Manifest.
5. **Unit- & Integrationstests (`blender-lib/test_phase02.py`):**
   - **10/10 Tests PASS** (Positiv- und Negativfälle für Geometrie-QA, Overlay-Transparenz/Seitenverhältnis/Fehlerbehandlung und alle 7 Soundkategorien).
6. **Drei kurze praktische Validierungs-Animationen (`/Volumes/T7/Technik-Ausgaben/phase02-validation/`):**
   - `test1_kinematics_qa.mp4` (`540×960`, 30 fps, `2,00 s`, H.264/AAC): Helle Studio-Mechanik (Spule → Anker → Klinke → Kontaktarm) mit Live-`geometry_qa.py`-Auswertung (`closed`: `gap_x = 0.000`, `open`: `gap_x = 0.5983`).
   - `test2_hybrid_blender_manim.mp4` (`540×960`, 30 fps, `2,00 s`, H.264/AAC): Blender-3D-Frames + transparentes Manim-CE-v0.22.1-Overlay (`50 Hz · Magnetfeld` + `Ankerkraft →`) über `compose.apply_overlays()` — visuell geprüft: gestochen scharf, **keine schwarzen Ränder**, sauber über der Spule platziert.
   - `test3_world_b_schema.mp4` (`540×960`, 30 fps, `2,00 s`, H.264/AAC): Dieselbe Mechanik und Timeline in dunkler, stilisierter Schema-Welt (Cyan-Spule, Gold/Silber-Kontakte).
   - **Vergleichstafel:** `phase02_comparison_sheet.jpg`.
   - **Bekannte Grenzen:** (a) AABB-Prüfungen in `geometry_qa.py` sind bei gedrehten Bauteilen konservativ — im Live-Test meldete `latch_bar<->striker_plunger` eine minimale Eck-Überlappung (`0.0375` / `0.0399` vs. Toleranz `0.0300`), obwohl die Bauteile im gerenderten Bild sichtbar getrennt sind (künftige Erweiterung: optionale OBB/SAT-Prüfung); (b) Audio der Test-MP4s wurde technisch geprüft (`ffprobe`), nicht per Ohr abgehört.

### Nächster Schritt

- Freigabe von Phase 02 durch ChatGPT abwarten; danach **Phase 03** (erste abwechslungsreiche Stil-Prototypen außerhalb des LS-Schalter-Setups).

---

### Archiv: V4.3 – Professional Sound Design & Polish (22.12.2026)

**22.12.2026 · Wisonaut V4.3 – Professional Sound Design & Polish abgeschlossen.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `a999c0c` / V4.2 `4b4e1cf`). V3, V4.1, bestehende lokale Audioordner und `main` blieben unverändert. Kein Merge in `main`, kein Full-HD-Produktionsrender.

## Was in V4.3 umgesetzt und geprüft wurde

1. **Gezielte visuelle Prüfung & Lichtbogen-Fade-Fix (`produktion/ls-schalter-v4/v42_cinematic_preview.py`):**
   - `F158–F162` (`v43_polish/qa_f158_162_cut.jpg`): ChatGPT-Befund bestätigt — in `F160` ist der Kontakt bereits minimal angebrochen (Match-on-Action wirkt sauber, optional 2 Frames früher schneiden).
   - `F264–F270` (`v43_polish/qa_f264_270_fade.jpg` → `qa_v43_f260_270_fade_fixed.jpg`): ChatGPT-Befund bestätigt — `fade` regelte zuvor nur das Punktlicht, die Plasmakurven ploppten bei `F269→F270` abrupt weg. Jetzt werden **tatsächliche Emissionsstärke (`13.5 / 5.5 / 4.0 * fade`) und `bevel_depth` (`0.25 + 0.75 * fade`)** kontinuierlich ausgeblendet. Nur **`F250–F271` (22 Frames, 40 s)** neu gerendert; `278/300` bestehende V4.2-Frames wiederverwendet.
2. **Wiederverwendbare prozedurale Soundbibliothek (`produktion/ls-schalter-v4/sound_lib_wisonaut.py`):**
   - 7 lizenzfreie, 100 % eigenständig synthetisierte 48-kHz-Mono-WAVs (`room_tone_tech.wav`, `cover_slide.wav`, `solenoid_strike.wav`, `latch_spring.wav`, `breaker_snap.wav`, `arc_crackle.wav`, `metal_settle.wav`) inkl. `manifest.json` und framegenauem 10,00-s-Mix `mix_sfx_only.wav`.
   - Keine kostenpflichtigen Dienste, keine dauerhaften Whooshes, keine Hollywood-Explosionen.
3. **Wisonaut-Stimme & Untertitel (`produktion/ls-schalter-v4/build_v43_previews.py`):**
   - Generiert mit `scripts/generate-youtube-voice.mjs` (`stickman-user-clone`, natürliches Tempo `0.95x`, `164 WPM`, **Dauer `9,121 s`** — passt natürlich in `10,00 s` ohne Beschleunigung!).
   - Wort-Alignment über `scripts/short-captions.mjs` (**25 Wörter, 96 % direkt erkannt**).
   - Text leicht gestrafft (ohne „löscht … Lichtbogen“-Wortwiederholung): *„Bei einem Kurzschluss erzeugt die Spule ein starkes Magnetfeld. Der Schlaganker entriegelt den Schalter. Die Kontakte öffnen sich – und die Löschkammer erstickt den Lichtbogen.“*
   - Dezentes **`ZEITLUPE`-Label** in Shot 5–6 (`5,30–8,80 s`), ohne unbelegten Zeitlupenfaktor.
   - SFX in Version B per `sidechaincompress` dezent unter die Stimme geduckt.

## Lokale Vergleichsvorschauen auf T7 (`/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/v43_polish/`)

- **Version A (Animation + SFX, ohne Sprecher/Untertitel):** `V43_Version_A_SFX_only_10s_9x16.mp4` (`432×768`, 30 fps, `10,00 s`, `9,01 MB`, `I = -31,9 LUFS`, `LRA = 7,8 LU`, `Peak = -5,1 dBFS`)
- **Version B (Animation + geduckte SFX + Stimme + Untertitel + `ZEITLUPE`):** `V43_Version_B_Voice_SFX_Subs_10s_9x16.mp4` (`432×768`, 30 fps, `10,00 s`, `9,00 MB`, **`I = -17,9 LUFS`, `LRA = 1,6 LU`, `Peak = -0,9 dBFS`**)
- **Soundbibliothek + Manifest:** `sfx_lib/` (`7 WAVs` + `manifest.json`)
- **Prüfstreifen:** `qa_f158_162_cut.jpg`, `qa_f264_270_fade.jpg`, `qa_v43_f260_270_fade_fixed.jpg`, `qa_b_t01.jpg`..`qa_b_t04.jpg`

## Offene Punkte / Nächster Schritt

- **Manuelle Hörprüfung offen:** Beide Audiospuren wurden objektiv gemessen (`ffprobe`, `ebur128`, Whisper 96 %), aber noch nicht per Ohr angehört (Klangfarbe des synthetischen Lichtbogens, Lautstärkeverhältnis SFX vs. Stimme auf Handy-Lautsprecher).
- **Nächster Schritt:** Arman hört und vergleicht Version A und Version B. Erst nach Freigabe startet der finale `1080×1920`-Produktionsrender (höhere Samples, optional 2 Frames früherer Schnitt in Shot 5).

## Phase 01 – Visuelle & technische Neuausrichtung (22.12.2026)

- **Neu angelegt (dauerhaft im Repo):**
  - [produktion/REFERENZEN-TIKTOK-INSTAGRAM.md](produktion/REFERENZEN-TIKTOK-INSTAGRAM.md) – Konkurrenzanalyse der 8 Kern-Creator (`@sparethoughtstudios`, `@so.thats.how`, `@zekoshows`/`@zekoexplains`, `@inside_decoded`, `@baultro3d`, `Hidden By Design`, `Mildly Elsewhere`, `Simpleclub`) + 8 Qualitätsvorbilder (YouTube/3D/Manim), klar getrennt nach Screenshot-/Recherche-Status und noch offenen Video-Sichtungen.
  - [produktion/VISUELLE-NEUAUSRICHTUNG.md](produktion/VISUELLE-NEUAUSRICHTUNG.md) – Bestandsaufnahme (`19` `blender-lib`-Module, `35` `produktion/`-Ordner, installierte Tools), konkrete Schwächen & Lösungen, kostenlose Tool-Matrix (0 Credits), 5 Entwicklungsphasen, 5 bewusste Stil-Prototypen (verschiedene Welten statt Einheits-Look) und überprüfbare Qualitätskriterien.
- **Hinweis:** Beide Dateien existierten zuvor auf keinem Branch (`git fetch --all` geprüft) und wurden in Phase 01 neu erstellt. Keine vollständige Videoproduktion gestartet.
- **Nächster Schritt:** Rückmeldung von Arman / ChatGPT zu Phase 01 sowie Hörprüfung der V4.3-Vorschauen (Version A & B).

## Phase 01b – Bereinigung, origin/main-Integration & 14-Methoden-Plan (22.12.2026)

- **`origin/main` geprüft (ohne Merge!):** Konkrete TikTok-/Instagram-URLs, Plattform-KI-Markierungen & QA-Warnungen aus `origin/main:produktion/REFERENZEN-TIKTOK-INSTAGRAM.md` sowie Leitlinien aus `origin/main:produktion/VISUELLE-NEUAUSRICHTUNG.md` vollständig in die beiden Dokumente auf `feat/wisonaut-quality-upgrade` integriert.
- **Widersprüche in allen 7 Regeldokus bereinigt:** `AGENTS.md`, `docs/PRODUKTIONSSTANDARD.md`, `produktion/ANTIGRAVITY.md`, `docs/RAHMEN.md`, `PRODUKTION.md`, `docs/BILDWELT-LANGVIDEO.md` (als Legacy-Standbild-Archiv markiert) und `CLAUDE.md` — keine verpflichtende Nacht-/Schwarz-Welt, keine erzwungene Dauer-Totale, keine starre 30-Minuten-Grenze, keine reine CAD-Pflicht. Bestehende Welten bleiben als *Optionen* erhalten.
- **14-Methoden-Entscheidungssystem & 6 getrennte QA-Dimensionen** verankert; einheitliche Audio-Grenzwerte (`-16 bis -14 LUFS`, Toleranz `-20..-12`, `True Peak <= -1,0 dBTP` / Hard-Gate `<= -0,5 dBFS`, SFX-only darf leiser sein).
- **Entkoppelte Reihenfolge:** Schiene A (technische Grundlagen + 5 Starter-Stil-Prototypen, *nicht* abschließend) läuft unabhängig vor Schiene B (LS-Schalter V4.3 Hörprüfung). Keine vollständige Videoproduktion gestartet.
- **Nächster Schritt:** Rückmeldung von Arman / ChatGPT zu Phase 01b → danach Phase 02 (wiederverwendbares Hybrid-Kit: generischer `bbox`-Checker, Manim-Alpha-Overlay-Brücke, Ausbau `sound_lib_wisonaut.py`).

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten.
