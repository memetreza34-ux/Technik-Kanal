# Wisonaut (Technik-Kanal) – Shorts & YouTube-Videos

> **Vor der Weiterarbeit an Wisonaut** zuerst den [Projektstand und nächsten Schritt](PROJEKTSTAND.md) lesen und bei der Übergabe aktualisieren.

Dieses Repository enthält **Shorts im 9:16-Hochformat** (`blender-lib/` + Manim + Remotion `TechnikShort`) und **YouTube-Videos im 16:9-Querformat** für den Kanal **Wisonaut**.

## Produktionsformat
- Full HD: **1920 × 1080**, **30 FPS**
- Deutschsprachige Technik-Erklärvideos (nicht nur Elektrotechnik)
- Als Einstieg meist **5–10 Minuten**, abhängig von Thema und Erklärqualität (verbindlicher Gesamtstandard: [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md))
- Erstes Videobild: echter Inhalt statt Cover oder Intro
- Fachlich präzise Schaubilder, Infografiken, Geräte, Schnittdarstellungen und punktuelle Prozessanimationen
- Skript, Bildaussage und Sprache müssen exakt zusammenpassen

## Struktur
- `blender-lib/`: zentrale kostenlose 3D- & Compositing-Bibliothek (`kit.py`, `parts.py`, `compose.py`, `fetch_cc0_assets.py`) mit 2K-Studio-HDRI, OpenImageDenoise, `add_live_cutaway`, Cycles-Metal-Cover, `TrackRecorder` und transparenten Manim-Overlays
- `channel/branding/`: finales Vektor-Logo (`wisonaut_logo_F_video_match.svg`) und 1:1 kopierbare Kanal-Bios (`bio_und_texte.txt`)
- `src/`: wiederverwendbare Remotion-Engine für 16:9 und 9:16
- `videos/_vorlage/`: Vorlage für neue Video-Projekte
- `videos/YYYY-MM-DD_thema/`: Recherche, Skript, Bildplanung, Audio und fertiger Export pro YouTube-Video
- `channel/audio/reference/`: kalibrierte Master-Referenzstimme (`stickman-user-clone`, 0,95× Tempo, max. 0,30 s Pausen)
- `config/voice-policy.json`: zentrale Voice-Policy (lokales `qwen-mlx` / Qwen3-TTS, 0,95× Tempo)
- `scripts/`: neues Projekt, automatisches Voice-Cloning (`voice:youtube`), Vorabprüfung, Render und technische Exportprüfung
- `PRODUKTION.md`: fachliche und visuelle Qualitätsstandards

## Schnellstart
```bash
npm install
npm run check
npm test
npm run studio
npm run smoke
```

`npm run smoke` rendert **nur ein Testbild der Layout-Vorschau**, keinen fertigen Film.

Neues Video anlegen:
```bash
npm run youtube:new -- 2026-11-01_elektromotor "Warum dreht sich ein Elektromotor?"
```

`video.json` mit Sprechertext, Szenen und Visuals ausfüllen; Quellen prüfen; vollständigen deutschen Sprechertext in `script-fliesstext.txt` pflegen und die geklonte Kanalstimme (`stickman-user-clone`, 0,95× Tempo, max. 0,30 s Pausen) unter `audio/voiceover.wav` erzeugen:
```bash
npm run voice:youtube -- --dir videos/2026-11-01_elektromotor --force
```
Dann erst nach fachlicher Freigabe `status` auf `ready` setzen:
```bash
npm run youtube:check -- videos/2026-11-01_elektromotor
npm run youtube:render -- videos/2026-11-01_elektromotor
```

Die Renderprüfung kontrolliert Bildformat, Bildrate, Laufzeit und Audiospur. Vor Veröffentlichung muss der **gesamte Film mit Ton** fachlich und visuell kontrolliert werden. Das neue System ist eine Grundlage; es ersetzt noch keine vollständige professionelle Videoredaktion.

Die früheren Dateien bleiben über den Git-Verlauf vor der YouTube-Umstellung wiederherstellbar.

## Shorts (9:16, Richtwert 60–90 s)
Reguläre Shorts richten sich nach der Erklärqualität (Richtwert **60–90 Sekunden**; siehe [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md)). Kürzere Clips dienen als ausdrücklich gewünschte Produktions- oder Stiltests.

Jeder Short ist **individuell** und nutzt die beste Methode fürs Thema:
- **Blender 3D (`kit.py` + `compose.py --hw`)** auf `/Volumes/T7/Technik-Ausgaben/blender-lib/` für neue 3D-Schnittansichten und echte Geräte in dunkler/gedimmter Umgebung (`night_industry` / gedimmter Raum).
- **Remotion (`TechnikShort`)** für Schaltplan-/2D-Shorts, bestehende 3D-Szenen in `src/short/scenes/` und als einheitlicher Rahmen (`src/frame/Frame.tsx`).

Standard-Regeln für neue Shorts ([docs/RAHMEN.md](docs/RAHMEN.md), [CLAUDE.md](CLAUDE.md)):
- **Untertitel** im unteren Drittel (`y = 1420`), immer genau **eine Zeile** (max. 860 px breit), Schlüsselwort hervorgehoben.
- Zusätzlich erlaubt: Intro-Titel nur zum Einstieg (0–2,5 s, danach aus; `headings: []`) und kurze Bauteil-Markierungen (`Marker`) direkt am Objekt. **Keine** Zwischenüberschriften im laufenden Video, keine Datenkarten, Merksätze oder Fortschrittsbalken.
- **Unten ab `y = 1530` frei** (App-Bedienung), rechts 120 px zwischen `y = 900–1700` frei.

Pro Remotion-Short ein Ordner `shorts/YYYY-MM-DD_thema/` mit `short.json` (`"style": "frame"`, `"theme": "dark"` als Standard), `script-fliesstext.txt` und `quellen.md`.

```bash
npm run voice:youtube -- --dir shorts/2026-11-12_kabellos-laden --force   # Kanalstimme
npm run short:captions -- shorts/2026-11-12_kabellos-laden                # Wortgenaue Untertitel (Whisper.cpp, lokal)
npm run short:stage -- shorts/2026-11-12_kabellos-laden && npm run studio -- --gl=angle # Vorschau
npm run short:render -- shorts/2026-11-12_kabellos-laden                  # export/short.mp4 (1080×1920)
```

*(Ältere Bestands-Shorts verwenden teilweise noch `overlays`-Karten/`Tech-Haus`/`race`-Modi in `short.json`; diese bleiben aus Kompatibilitätsgründen erhalten, werden für neue Shorts aber nicht mehr genutzt.)*
