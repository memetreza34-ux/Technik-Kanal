# Produktion auf diesem Mac

## Projekt und Referenzen

Öffne das Repository unter `/Volumes/Mac-Projekte/Home/Technik`. Dort stehen die Projektregeln in `AGENTS.md` sowie das Hochformat und die Beschriftungsregeln in `docs/RAHMEN.md`. Produktionsmaterial und fertige Dateien liegen auf der SSD.

- [Wärmepumpen-Short](/Volumes/Mac-Projekte/Home/Technik/shorts/2026-11-15_waermepumpe/export/short.mp4) für Kamera, Nachtlicht und mitwandernde Markierungen.
- [Akkuschrauber mit freigegebener Stimme](/Volumes/T7/Technik-Ausgaben/Akkuschrauber-Kanalversion.mp4) als 15-Sekunden-Test für den sichtbaren Einstieg, die verständliche Bewegungskette und den synchronen Drehzahlvergleich.
- [Freigegebene Stimmprobe](/Volumes/T7/Technik-Ausgaben/Akkuschrauber-Stimmprobe.mp3) als Hörmaßstab. Wird ein Satz aus einer freigegebenen Aufnahme übernommen, verwende die tatsächliche Aufnahme als Schnittquelle.

- [Heizkörper mit durchgehender Kamerafahrt](/Volumes/T7/Technik-Ausgaben/heizkoerper-luftstrom.7THKsk/30-sekunden/flussfassung/Heizkoerper-30s-Fliessende-Kamerafahrt.mp4) für Fließtext, Kameratempi und sichtbare Aktionen über Satzgrenzen hinweg.
- [Produktionsübergabe zu Shorts, Langvideos und Bildwelt](../../../../../ANTIGRAVITY.md).

## Stimme

Das Projekt nutzt Armans lokale Qwen3-TTS-Referenz (`stickman-user-clone`, 0,95× Tempo, max. 0,30 s Pausen, automatisch Offline-Cache via `HF_HUB_OFFLINE=1`, wenn lokal vorhanden):

```bash
npm run voice:youtube -- --dir <ordner>          # schreibt <ordner>/audio/voiceover.wav
npm run voice:youtube -- --dir <ordner> --dry-run  # nur Satzaufteilung + Längenschätzung
```

Die Ausgabe ist PCM-WAV mit 48 kHz und einer Spur. Danach erzeugt `npm run short:captions -- <ordner>` die wortgenaue `audio/captions.json`. Erzeuge für den regulären Short den gesamten Sprechertext in einem Durchgang und miss die WAV-Laufzeit mit FFprobe. Richte Bildwechsel und Animationen an den tatsächlichen Zeitstempeln aus. Hole die Zustimmung für Anbieter und konkreten Inhalt ein, falls Skript oder Stimmaufnahme an einen externen Dienst gehen soll.

## Bild, Schnitt und Prüfung

Wähle pro Thema die beste Methode und baue jede Bühne individuell:
- **Blender EEVEE (`kit.py` + `compose.py --hw`)** auf `/Volumes/T7/Technik-Ausgaben/blender-lib/` für neue 3D-Schnittansichten, echte Mechanik und flüssige Kamerafahrten (Standard: dunkle/gedimmte Welt für hohen Kontrast). Erst 5–8 Keyframe-Stills mit `--test` prüfen, danach 1× Vollrender.
- **Remotion (`short:captions`, `short:stage`, `short:render`)** für 2D-/Schaltplan-Shorts, bestehende `TechnikShort`-Kompositionen und 16:9-Langvideos (`Bildfolge` / `Illustration`).

FFprobe prüft Format, Bildrate, Laufzeit und Tonspur; zusätzlich mindestens 4 Export-Frames per `ffmpeg` sichtbar gegenprüfen.

Nutze bei freigegebener unabhängiger Prüfung den Antigravity-Agenten `short-zuschauercheck` mit `invoke_subagent`. Gib ihm den Rohschnitt und die beabsichtigte Zielgruppe. Seine Beobachtungen zur Erklärung, zum Einstieg und zur Blickführung fließen vor dem Vollrender ein.

## Google Flow

Der MCP-Server `flow` ist in Antigravity eingetragen. `flow_status` prüft Chrome-Anmeldung und geöffnetes Projekt. Flow kann Referenzbilder und ergänzende Clips beitragen. Bilder werden mit `max_credits: 0` und in 9:16 für Shorts beziehungsweise 16:9 für Langvideos angefordert. Melde die erwarteten Kosten eines Videorenders vorab und hole dafür die Freigabe ein. Verfolge einen eingereihten Auftrag mit `flow_wait` bis zum Abschluss und prüfe das heruntergeladene Material.
