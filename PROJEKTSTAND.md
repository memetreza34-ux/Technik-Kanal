# Wisonaut – Übergabe zum LS-Schalter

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
