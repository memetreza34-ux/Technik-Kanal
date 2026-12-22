# Technik-Kanal – feste Regeln für alle neuen Videos

> **Vor der Weiterarbeit an Wisonaut** zuerst den [Projektstand und nächsten Schritt](PROJEKTSTAND.md) lesen und bei der Übergabe aktualisieren.

**Jeder neue Short folgt dem einheitlichen Standard in [docs/PRODUKTIONSSTANDARD.md](docs/PRODUKTIONSSTANDARD.md) und dem Rahmen in [docs/RAHMEN.md](docs/RAHMEN.md)** – Bausteine in `src/frame/Frame.tsx` (`Z`, `CaptionSlot`, `Mark`, `Shade`, `Heading`, `Marker`). Kurzfassung:

- **Jeder Short ist individuell.** Welt, Farben und Bühne passen zum Thema (2D-Zeichnung, Schaltplan, 3D-Modell) – **Alltag/Raumbezug → echte, gedimmte Umgebung; komplexe Einzelteile/Explosion in der Luft → reines Schwarz (nichts anderes im Bild)**. Bei komplexen Themen bewusst **wechseln** (Umgebung → isolierte Explosionsansicht auf Schwarz → zurück in die Umgebung), statt künstlicher Sci-Fi-/Raster-Hintergründe oder abstrakter Kästen.
- **Wenn es eine richtige 3D-Animation wird, ist die Nacht-Welt der Maßstab** (Vorlage `src/short/scenes/Waermepumpe.tsx`): eine Welt drumherum (z. B. aufgeschnittenes Haus wie ein Puppenhaus), Kamerafahrt ins Gerät, aufschneiden, Ströme als leuchtende Teilchen, am Ende zurück in die Totale. Licht, Atmosphäre und Detailgrad mindestens auf diesem Niveau.
- **Text & Farben:** Intro-Überschrift **nur am Anfang** (0–2,5 s), danach weg – **keine** laufenden Zwischen-Überschriften im Video. Pro Video **eine einheitliche, zum Thema passende Akzentfarbe** für Titel, alle Bauteil-Callouts (`Marker`) und Untertitel-Highlight. Keine Karten, keine Merksätze, kein Fortschrittsbalken, keine Kanal-Marke.
- **Bildabstand:** Standard-Ansicht ist immer eine saubere **Totale mit Luft rundherum** (nichts abgeschnitten); nur kurze, gezielte Detail-Zooms und danach zurück.
- **Untertitel im unteren Drittel** (y 1420), immer genau eine Zeile (max. 860 px breit).
- **Unten ab y 1530 frei** (App-Bedienung).
- **30-Minuten-Standard (100 % kostenlos, 0 Credits):** Detailreiche 3D-Szene über `blender-lib/` (2D-Profile, `add_live_cutaway` Boolean-Schnitt, CC0-Studio-HDRI + PBRs, `TrackRecorder`) → EEVEE-Rohschnitt + `short-zuschauercheck` → finaler EEVEE+HDRI+Denoise-Render (plus transparente **Manim**-Overlays für unsichtbare Physik) → **Cycles Metal GPU** fürs Fotostudio-Cover (~4 s) → Export in 1080×1920.
- Vorbild ist Welt und Raster von @haustechnikehrlich, **nicht** seine Marke: eigener Kanalname **„Wisonaut“** (`channel/branding/wisonaut_logo_F_video_match.svg`), Farben `#0A0E17`, `#F4F6FA`, `#2DE1C2`, `#FFD23F`, `#FF8C42`.

Bestehende Videos werden nicht automatisch umgebaut – nur auf ausdrücklichen Wunsch.
