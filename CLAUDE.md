# Technik-Kanal – feste Regeln für alle neuen Videos

> **Vor der Weiterarbeit an Wisonaut** zuerst den [Projektstand und nächsten Schritt](PROJEKTSTAND.md) lesen und bei der Übergabe aktualisieren.

**Jeder neue Short folgt dem einheitlichen Standard in [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md) und dem Rahmen in [docs/RAHMEN.md](docs/RAHMEN.md)** – Bausteine in `src/frame/Frame.tsx` (`Z`, `CaptionSlot`, `Mark`, `Shade`, `Heading`, `Marker`). Kurzfassung:

- **Jeder Short ist individuell.** Welt, Stil, Helligkeit und Kamera folgen dem Thema ([14-Methoden-Entscheidungssystem](produktion/VISUELLE-NEUAUSRICHTUNG.md)) – realistisch, stilisiert, Miniatur/Diorama, Schnittmodell, 2D, Charakter, Physiksimulation, Studio oder dunkel. **Keine** verpflichtende Nachtwelt, **kein** erzwungenes Schwarz.
- **Bestehende Welten** (z. B. `Waermepumpe.tsx` oder heller Sicherungskasten V4) bleiben als Vorlagen erhalten, sind aber keine Einheits-Schablone.
- **Text & Farben:** Intro-Überschrift **nur am Anfang** (0–2,5 s), danach weg – **keine** laufenden Zwischen-Überschriften im Video. Pro Video **eine einheitliche, zum Thema passende Akzentfarbe** für Titel, alle Bauteil-Callouts (`Marker`) und Untertitel-Highlight. Keine Karten, keine Merksätze, kein Fortschrittsbalken, keine Kanal-Marke.
- **Kamera-Wahl:** Passend zum Erklärziel (Totale, Halbnah, Makro, Querschnitt, Isometrie oder Split-View) – keine erzwungene Dauer-Totale.
- **Untertitel im unteren Drittel** (y 1420), immer genau eine Zeile (max. 860 px breit).
- **Unten ab y 1530 frei** (App-Bedienung).
- **Flexibler Code-Workflow (100 % kostenlos, 0 Credits, ohne starre 30-Minuten-Grenze):** Passendes Werkzeug wählen (Blender `5.2` + `Build123d` / Geometry Nodes + Manim + Remotion/R3F + `sound_lib_wisonaut.py`) → schnelle Vorschau/Keyframes prüfen → finaler Render + Export in `1080×1920` (`30 fps`) → Prüfung über alle [6 QA-Dimensionen](docs/PRODUKTIONSSTANDARD.md).
- Vorbild ist Welt und Raster von @haustechnikehrlich, **nicht** seine Marke: eigener Kanalname **„Wisonaut“** (`channel/branding/wisonaut_logo_F_video_match.svg`), Farben `#0A0E17`, `#F4F6FA`, `#2DE1C2`, `#FFD23F`, `#FF8C42`.

Bestehende Videos werden nicht automatisch umgebaut – nur auf ausdrücklichen Wunsch.
