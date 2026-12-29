# WISONAUT – MASTER PRODUCTION SYSTEM V1.2

*Verbindliche Hauptdokumentation für das gesamte Wisonaut-Repository (`memetreza34-ux/Technik-Kanal`).*
*Stand: 29.12.2026 – Erweitert um die verbindlichen Regeln **„Sprechertext bestimmt die Animation“**, **„Erklärqualität vor Fotorealismus“** und **„Bewegungslogik“** (nach Analyse von Episode 1 V1). Alle historischen Berichte bleiben als Archiv erhalten.*

> **Verbindliche Kernregeln (ab 29.12.2026):**
> 1. **Sprechertext bestimmt die Animation:** Jede relevante Aussage des Sprechertextes muss durch eine passende visuelle Handlung unterstützt oder erklärt werden. **Vor** jeder 3D-/Motion-Animation wird eine vollständige **Script-to-Animation-Tabelle** auf Basis der echten Whisper-Wortzeitstempel erstellt (Text · exakter Zeitbereich · inhaltliche Aussage · Hauptmotiv · erklärende Objektbewegung · Kamerabewegung · Grafikelemente · SFX · Übergang). Keine Animation darf unabhängig vom Sprechertext ablaufen.
> 2. **Maximale Erklärqualität statt Zwang zum Fotorealismus:** Stilisierte 3D-Welten, künstlerische Bühnen, transparente Gehäuse, isolierte Bauteile, animierte Luft-/Feldpartikel, Motion Graphics, Diagramme und 2D-/3D-Kombinationen sind ausdrücklich erwünscht. Realistische Umgebungen (z. B. Flughafen, Werkhalle) nur dort einsetzen, wo sie erzählerischen Mehrwert bieten.
> 3. **Bewegungslogik:** Eine Kamerafahrt allein ist keine technische Animation. Jede sichtbare Bewegung braucht eine physikalische oder mechanische Funktion (Kompression, Strömungsteilung, kontinuierliche Verbrennung, Kraftübertragung über Wellen, Rückstoß).
> 4. **Persistente `.blend`-Szenen & Lookdev-Gate:** Bearbeitbare Blender-Szenen, geprüfte kommerziell nutzbare Assets (`ASSETS_LICENSES.json`), `Cycles` oder `EEVEE Next` (je nach erreichter visueller Qualität & Stil) sowie vollständige visuelle Prüfung einer bewegten, sprachsynchronen Vorschau **vor** dem teuren Finalrender.

---

## 1. Kanalziel & Maßstab

Wisonaut ist ein eigenständiger, professioneller deutschsprachiger Technik- und Wissenschafts-Erklärkanal für **TikTok, Instagram Reels und YouTube**.

- **Unser einziger Maßstab:** *Würde ein fremder Zuschauer dieses Video freiwillig bis zum Ende ansehen, verstehen und weiterempfehlen?*
- **Keine isolierten Technik-Demos mehr:** Technisch fehlerfreier Code oder realistisches Metall-Shading allein reichen nicht. Entscheidend sind **Story, Spannung, visuelle Abwechslung, Verständlichkeit und Unterhaltungswert**.
- **Keine künstliche Themenbeschränkung:** Wisonaut erklärt **sämtliche** spannenden technischen, physikalischen und alltäglichen Zusammenhänge – nicht nur sichtbare Mechanik.
- **Verbindliche Längen:**
  - **Shorts (9:16, `1080×1920`, `30 fps`):** Grundsätzlich **60–90 Sekunden** (die Geschichte bestimmt die exakte Dauer).
  - **Langvideos (16:9, `1920×1080`, `30 fps`):** Grundsätzlich **5–10 Minuten**.

---

## 2. Verbindliche Systemarchitektur (Hybrides, codegesteuertes Animationsstudio)

Wisonaut produziert **100 % codegesteuert und lokal (0 Credits)** – **keine KI-generierten Bilder oder Videos, keine kostenpflichtigen Generierungsdienste, keine neue Rendering-Engine**.

| Werkzeug | Konkrete Rolle im Studio | Wann einsetzen? |
|---|---|---|
| **Blender 5.2 (Cycles Metal GPU / EEVEE)** | Hochwertige 3D-Alltagswelten, reale/stilisierte Umgebungen, präzise technische Modelle, Makros, Beleuchtung | Immer wenn räumliche Tiefe, echte Materialien, Lichtstimmung oder komplexe 3D-Mechanismen gefragt sind |
| **Anatomy (`src/lib/anatomy/`, MIT)** | Detaillierte isometrische Technik-Illustrationen, Drehteile (`lathe`), kollisionsgeprüfte Rohre/Kabel (`tube` + `audit`), gestaffelte Explosionen (`evalStaggeredExplode`), isometrische WebGL-Shader (`IsoWebGLLayer`) | Für präzise Querschnitte, Explosionszeichnungen, Leitungsnetze und unsichtbare Felder (Wärme, Strömung, Licht) |
| **Three.js & GLSL** | Dynamische räumliche Echtzeit-Animationen, Wellenfelder, Partikel- & Shader-Effekte | Wenn schnelle, interaktive oder physikalische Feldsimulationen in Remotion gebraucht werden |
| **Manim** | Mathematische und physikalische Visualisierungen (Kräfte, Vektoren, Schwellwerte, Zeitstrahlen, Wellen) | Wenn eine saubere physikalische Abstraktion einen Erklärschritt sofort greifbar macht |
| **Remotion** | **Zentrale Schnitt-, Timing-, Motion-Design- und Compositing-Ebene** (Animatics, Match-Cuts, Split-Screens, Typografie, Untertitel, transparente Overlays) | In jeder Produktion als zentraler Taktgeber und für das verbindliche Animatic-Gate |
| **Qwen3-TTS + Whisper** | Kalibrierte lokale Wisonaut-Kanalstimme (`stickman-user-clone`) + exakte Wortzeitmarken (`captions.json`) | In jeder Produktion (Stimme immer vor der finalen Animation) |
| **FFmpeg** | Finaler H.264/AAC-Export, Sidechain-Audio-Mix und verbindliche **Post-AAC-Lautheits- & True-Peak-Messung** | In jeder Produktion |

> **Kein Werkzeugzwang:** Nicht jedes Werkzeug muss in jeder Folge verwendet werden. Pro Szene zählt allein die wirkungsvollste visuelle Erklärung.

---

## 3. Visuelle Identität „Wisonaut“

Orientierung am Qualitätsniveau moderner Top-Explainer (`@so.thats.how`, `@sparethoughtstudios`, `@zekoshows`/`@zekoexplains`, `@inside_decoded`, `@baultro3d`, `@1hidden_by_design`, `@mildly.elsewhere`) – **ohne 1:1-Kopien**.

- **Keine unfertigen grauen CAD-Welten und keine Zwangsfarbpalette:** Jede Folge bekommt eine bewusst gestaltete, glaubwürdige Umgebung (hochwertig stilisiert oder realistisch) mit räumlicher Tiefe, passenden Materialien und individueller Lichtstimmung.
- **Funktionale Farbcodierung für Ursache & Wirkung:**
  - **Signal-Orange (`#E85D04`)** = Auslösekraft, Energie, Gefahr, aktive Bewegung
  - **Technik-Blau (`#1D6FE2`)** = Trägheit, Gegendruck, Luft-/Feldwirkung
  - **Warmweiß / Stahl / dunkler Fokus-Kontrast** = glaubwürdige Hardware und bewusste Hell/Dunkel-Szenenwechsel
- **Bewegung über Schnitte hinweg (Film, keine Folien):**
  - Mindestens **3–4 visuell verschiedene Ebenen** pro Short: (1) Alltagswelt mit Handlung, (2) Schnittmodell / Röntgenblick, (3) visuelle Analogie oder physikalische Ebene für unsichtbare Kräfte, (4) befriedigender Alltags-Payoff.
  - Kein Bauteil darf länger als **4–5 Sekunden** ohne neues visuelles Ereignis oder Perspektivwechsel im selben Ausschnitt verharren.
  - Durchdachte Übergänge (Match-Cuts, Kamera-Push-ins, Morphs) statt PowerPoint-Einblendungen.
- **Typografie & Untertitel:** Große, klar lesbare Sans-Serif-Wortgruppen (2–3 Wörter) im oberen oder unteren sicheren Sichtfeld (nicht winzig im UI-Balken), keine dauerhaften HUDs, keine Webseiten-Karten, keine Textwände.

---

## 4. Übertragene Produktionsmethodik (Blender Studio, Motion Design & Tutorials)

Gezielt ausgewertet aus **Blender Studio Pipeline** (`Project Gold Storyboarding`, `Animation`, `Lighting`, `Shot Assembly`), **`explainer-video` / `isometric-animation` / `diagram-animation` / `remotion-best-practices` / `anatomy`** sowie den Product-Animation-Tutorials (`MayorFI U6SYdwLpYWQ`, `Creative Sav 4h9rnCUBq-s`):

1. **Storyboarding & Animatic vor 3D (`Project Gold` + `explainer-video`):**
   - Eine einzige Kernaussage in einem Satz definieren.
   - Zuerst **Skript → echte Stimme → zentrales Event-Timing (`EVENTS = { ... }` in Frames)** festlegen, sodass Kamera, Mechanik, Musik und SFX an einer einzigen Zeitachse hängen.
2. **Blocking → Splining → F-Curves (`Blender Studio Animation` + `Creative Sav`):**
   - Erst klare Schlüsselposen (Blocking) prüfen, dann weiche Bezier-F-Curves mit kontrolliertem Ease-In/Ease-Out, dezentem Overshoot/Follow-Through und bewussten Pausen – **keine robotischen linearen Fahrten**.
   - In Remotion und Anatomy ausschließlich **100 % frame-deterministische Funktionen** (`useCurrentFrame()`, `evalSpringAtFrame`, `evalStaggeredExplode`), niemals `requestAnimationFrame` oder CSS-`@keyframes`.
3. **Shot Assembly & Umgebungs-Aufbau (`Blender Studio Shot Assembly`):**
   - Zuerst glaubwürdige Umgebung & Maßstabs-Props setzen (statt leerem Studio), erst dann das Hero-Bauteil einsetzen.
4. **Cinematic Product Lighting (`Blender Studio Lighting` + `MayorFI`):**
   - Pro Shot bewusstes 3-Punkt-/Kontrastlicht (gerichtetes Key-Light, kühles Rim-Light für Kanten und Fasen, kontrollierte Schatten, AgX-Farbmanagement).
5. **Geometrie- & Linien-QA vor dem Finalrender:**
   - Mechanische Kontakte & Durchdringungen vorab mathematisch prüfen (`blender-lib/geometry_qa.py` bzw. `src/lib/anatomy/vendor/audit.mjs`).

---

## 5. Asset-basierte Produktion (0 Credits, kommerziell sauber)

Statt komplexe Alltagsgegenstände (Möbel, Räume, Lampen, Natur-Props, Oberflächen) mühsam aus Primitiven zu bauen, werden hochwertige **CC0-/MIT-Assets** gezielt eingebunden:

- **Bevorzugte Hauptquelle:** **[Poly Haven](https://polyhaven.com)** (100 % **CC0**, kommerziell frei, API-Anbindung bereits im Repo über `scripts/fetch-cc0-model.mjs` und `blender-lib/fetch_cc0_assets.py`):
  - **HDRIs** für realistische Lichtstimmungen und Reflexionen
  - **PBR-Texturen** (Holz, Metall, Stoff, Stein, Putz, Asphalt)
  - **3D-Modelle (GLTF/GLB)** für glaubwürdige Alltagsumgebungen
- **Lizenzpflicht:** Jedes externe Asset muss nachweislich CC0, MIT oder kompatibel frei nutzbar sein; Quelle und Lizenz werden im Projekt dokumentiert.

---

## 6. Verbindlicher 5-Stufen-Produktionsablauf (Animatic-Gate)

> **Wichtigste Korrektur gegenüber alten Standards:** Ein teurer 3D-Vollrender darf **niemals mehr** allein aufgrund einzelner Standbilder freigegeben werden!

| Stufe | Inhalt | Verbindliches Freigabe-Gate |
|---|---|---|
| **1 · Story & Regie** | Kernaussage, 3-Sekunden-Hook, Spannungsbogen, Szenenliste mit Orts-/Weltwechseln, Musik- & SFX-Dramaturgie, fachlich geprüfter Sprechertext (`quellen.md`) | Konzept-Freigabe |
| **2 · Stimme & Musik** | Echte Wisonaut-Stimme (`npm run voice:youtube`), Whisper-Wortzeitmarken (`npm run short:captions`), passendes Musikbett & zentrale `EVENTS`-Timeline | Audio-Timing steht |
| **3 · Vollständiges Animatic** | Komplettes 60–90-s-Animatic in Remotion mit provisorischen Szenen/Blockouts, echtem Sprecher, Musik, Schnitt-Rhythmus und Untertiteln | **Zwingendes Animatic-Gate:** Würde ein fremder Zuschauer es freiwillig bis zum Ende ansehen? |
| **4 · Finale Szenenproduktion** | Schrittweises Ersetzen der Animatic-Shots durch finale Blender-/Anatomy-/Three.js-/Manim-Szenen (mit Poly-Haven-CC0-Assets, F-Curves, Lighting, Geometrie-QA) | Einzelshot-Sichtprüfung |
| **5 · Export & Endabnahme** | Finales Compositing & Schnitt in Remotion/FFmpeg, 28-Frame-Timeline-Sichtprüfung, **Post-AAC-Audio-Vermessung** | Technisch + redaktionell bestanden |

---

## 7. Verbindliche Audio- & Export-Regeln

- **Musik + SFX sind Pflicht:** Dezente, spannungsführende Musik mit dynamischen Pausen bei Pointen + kausale mechanische/physikalische Geräusche (`blender-lib/sound_library.py`), sauber per Sidechain unter die Stimme gemischt.
- **True-Peak-Schutz (Lehre aus dem `+0,2 dBTP`-Fehler):**
  1. Im Limiter zwingend `level=disabled` setzen (`alimiter=limit=0.80:level=disabled:attack=5:release=50`) oder Two-Pass-`loudnorm` mit `TP=-1.5` nutzen.
  2. **Nach der finalen AAC-Kodierung** muss jedes fertige `.mp4` zwingend erneut mit `ffmpeg -i <final.mp4> -filter_complex ebur128=peak=true -f null -` vermessen werden.
  3. **Harte Freigabewerte:** Integrierte Lautheit **`-15` bis `-17 LUFS`**, **True Peak zwingend `< -1,0 dBTP`**.
- **Speicher- & Git-Regel:** Alle großen Medien, Frames und Renders liegen ausschließlich auf `/Volumes/T7/Technik-Ausgaben/…`; `.wav`/`.mp4` kommen nicht ins Git; kein Merge in `main` ohne ausdrückliche Freigabe.

---

## 8. Weiterführende Referenz-Dokumente im Repository

- [docs/WISONAUT-REGIE-UND-EDITORIAL-STANDARD.md](WISONAUT-REGIE-UND-EDITORIAL-STANDARD.md) – Detailanalyse von 5 realen Vorbild-Shorts mit Links & Zeitmarken sowie detaillierte Fehleranalyse des Sicherheitsgurt-MP4
- [docs/ANATOMY-INTEGRATION.md](ANATOMY-INTEGRATION.md) – Technische Dokumentation der MIT-lizenzierten Anatomy-Integration (`src/lib/anatomy/`)
- [produktion/sicherheitsgurt-v2/ERZAEHLKONZEPTE-ABC.md](../produktion/sicherheitsgurt-v2/ERZAEHLKONZEPTE-ABC.md) – Drei ausgearbeitete Erzählkonzepte (A, B, C) als Beispiel für moderne Wisonaut-Dramaturgie
- [blender-lib/README.md](../blender-lib/README.md) – Übersicht der lokalen Blender-5.2-Bibliotheken
