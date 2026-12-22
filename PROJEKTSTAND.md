# Wisonaut – Übergabe zum LS-Schalter

## Kanalziel laut Arman · 22.12.2026

Wisonaut erklärt Technik auf Deutsch so einfach und präzise, dass Zuschauer den Vorgang anschließend selbst erklären können. Shorts dauern in der Regel 60–90 Sekunden, YouTube-Langvideos 5–10 Minuten. Die zehn Sekunden zum LS-Schalter sind ein Szenentest.

Vor dem Skript eine konkrete Zuschauerfrage und die Antwort in einem Satz formulieren. Jede Szene soll einen Teil der Antwort sichtbar machen. Je nach Thema zwischen Alltagswelt, Schnittmodell, Makroaufnahme und vereinfachter Animation wechseln. Erfolgreiche Technikvideos auf Instagram, TikTok und YouTube auf Einstieg, Bildführung, Tempo und Auflösung untersuchen. Für Wisonaut eigene Texte, Motive und Inszenierungen entwickeln.

Reichweite, echte Kommentare und langfristige Einnahmen sind Ziele. Nach Veröffentlichung Zuschauerbindung, Absprünge und Rückfragen auswerten. Fachliche Genauigkeit hat Vorrang. Beim LS-Schalter die Vorschauen auch danach beurteilen, ob Laien erkennen, warum beim Öffnen noch ein Lichtbogen entsteht und wie er erlischt.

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

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten.
