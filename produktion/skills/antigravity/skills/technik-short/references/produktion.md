# Produktion auf diesem Mac

## Projekt und Referenzen

Öffne das Repository unter `/Volumes/Mac-Projekte/Home/Technik`. Dort stehen die Projektregeln in `AGENTS.md` sowie das Hochformat und die Beschriftungsregeln in `docs/RAHMEN.md`. Produktionsmaterial und fertige Dateien liegen auf der SSD.

- [Wärmepumpen-Short](/Volumes/Mac-Projekte/Home/Technik/shorts/2026-11-15_waermepumpe/export/short.mp4) für Kamera, Nachtlicht und mitwandernde Markierungen.
- [Akkuschrauber mit freigegebener Stimme](/Volumes/T7/Technik-Ausgaben/Akkuschrauber-Kanalversion.mp4) als 15-Sekunden-Test für den sichtbaren Einstieg, die verständliche Bewegungskette und den synchronen Drehzahlvergleich.
- [Freigegebene Stimmprobe](/Volumes/T7/Technik-Ausgaben/Akkuschrauber-Stimmprobe.mp3) als Hörmaßstab. Wird ein Satz aus einer freigegebenen Aufnahme übernommen, verwende die tatsächliche Aufnahme als Schnittquelle.

## Stimme

`scripts/kanalstimme.mjs` verwendet Armans lokale Qwen-Referenz mit der Temperatur 0,60 und dem Kanal-Mastering des Projekts. Jede Eingabe bis 32 Wörter kann als zusammenhängender Take entstehen. Die Satzpausen kommen aus der Synthese. Die Ausgabe ist PCM-WAV mit 48 kHz und einer Spur.

```bash
node ~/.gemini/config/skills/technik-short/scripts/kanalstimme.mjs --check
node ~/.gemini/config/skills/technik-short/scripts/kanalstimme.mjs \
  --script /Volumes/T7/Technik-Ausgaben/folge/sprechertext.txt \
  --out /Volumes/T7/Technik-Ausgaben/folge/audio/voiceover.wav
```

Verwende denselben Aufruf mit `--from-wav` für vorhandene Rohaufnahmen, die das Kanal-Mastering erhalten sollen. Erzeuge für den regulären Short den gesamten Sprechertext und miss die WAV-Laufzeit mit FFprobe. Höre Anfang, Übergänge zwischen erzeugten Abschnitten und Schluss auf Tempo, Pausen und Lautstärke ab. Richte den Bildschnitt an den hörbaren Satzanfängen aus. Hole die Zustimmung für Anbieter und konkreten Inhalt ein, falls Skript oder Stimmaufnahme an einen externen Dienst gehen soll.

## Bild, Schnitt und Prüfung

Nutze für bestehende Shorts die Einstiegspunkte `short:captions`, `short:stage` und `short:render` aus `package.json`. Für eigene Mechanik und Kamerafahrten steht Blender bereit. FFmpeg übernimmt Schnitt und Zusammenführung, FFprobe prüft Bildrate, Hochformat, Laufzeit und Tonspur. Prüfe den Unterschied zwischen Quellmaterial und Export vor der Übergabe.

Nutze bei freigegebener unabhängiger Prüfung den Antigravity-Agenten `short-zuschauercheck` mit `invoke_subagent`. Gib ihm den Rohschnitt und die beabsichtigte Zielgruppe. Seine Beobachtungen zur Erklärung, zum Einstieg und zur Blickführung fließen vor dem Vollrender ein.

## Google Flow

Der MCP-Server `flow` ist in Antigravity eingetragen. `flow_status` prüft Chrome-Anmeldung und geöffnetes Projekt. Flow kann Referenzbilder und ergänzende Clips beitragen. Bilder für den Short werden im Format 9:16 und mit `max_credits: 0` angefordert. Melde die erwarteten Kosten eines Videorenders vorab und hole dafür die Freigabe ein. Verfolge einen eingereihten Auftrag mit `flow_wait` bis zum Abschluss und prüfe das heruntergeladene Material.
