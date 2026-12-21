# Rahmen für alle Shorts (1080 × 1920)

Vorlage: Aufbau der Reels von @haustechnikehrlich (Bild für Bild ausgemessen, Nov. 2026) –
übernommen ist nur das **Raster**, nicht Name, Logo oder Farben. Seitdem nach Armans Wünschen vereinfacht.

## Zonen (von oben nach unten)

| Zone | y (px) | Inhalt | Regel |
|---|---|---|---|
| Rand oben | 0–410 | nichts | Inhalt sitzt **mittig**, nicht oben |
| Bühne | 420–1185 | das Objekt / die Animation | Objekt füllt 50–70 % der Zone |
| Untertitel | 1420–1510 | **Haupttext**, immer genau eine Zeile, im unteren Drittel, 58 px | max. 860 px breit; zu lang → wird kleiner, nie zweizeilig |
| Ruhezone | 1530–1920 | nichts | App-Beschreibung + Knöpfe liegen hier |

Seitenränder: 80 px links, 120 px rechts zwischen y 900–1700 (Like/Kommentar-Knöpfe).

## Regeln

1. **Untertitel = Haupttext; Überschrift nur am Anfang.** Der Titel erscheint nur im Einstieg (0–2,5 s) und verschwindet dann komplett – keine Zwischen-Überschriften mitten im Video. Zusätzlich erlaubt: kurze, mitwandernde Bauteil-Markierungen (`Marker` / `TrackRecorder`). Keine Datenkarten, kein Merksatz.
2. **Einheitliche Farbe pro Video (themen-individuell):** Pro Video wird eine passende Akzentfarbe gewählt und konsequent für Titel-Akzent, alle Callouts und die aktive Untertitel-Markierung genutzt (kein wilder Farbwechsel im selben Video).
3. **Zahlen stehen im Untertitel**, wenn sie gesagt werden – nicht als extra Karte.
4. **Kein Fortschrittsbalken, keine Marke oben.**
5. **Übergang zwischen Kapiteln**: Fachlich motiviert – entweder fließende Kamerafahrt / Aufschneiden / Scan innerhalb eines Vorgangs oder begründeter Schnitt bei Ebenen-/Ortswechsel (nie willkürlicher Timer-Schnitt und nie Text-Trennfolien). Siehe [docs/PRODUKTIONSSTANDARD.md](PRODUKTIONSSTANDARD.md).
6. **Jeder Short ist individuell** – Hintergrund ist immer **entweder reines Schwarz (für komplexe Einzelteile / Explosionsansicht in der Luft) oder eine echte, gedimmte Umgebung** (für Alltag & Raumbezug: Küche, Werkbank, Wohnung, Schiene). Bei komplexen Geräten gezielt wechseln: Umgebung → Teil auf Schwarz auseinandernehmen & beschriften → zurück. Keine künstlichen Neon-/Raster-Bühnen oder grauen Säulen.
7. **Bei richtiger 3D-Animation ist die Nacht-Welt der Maßstab** (Vorlage `src/short/scenes/Waermepumpe.tsx`): Welt → Kamerafahrt ins Gerät, live aufschneiden (`add_live_cutaway`) → zurück in die Totale; leuchtende Teilchen, warmes Licht, Atmosphäre.
8. **Alle kostenlosen Tools kombinieren (`blender-lib/` + Manim + Remotion):** EEVEE mit 2K CC0-Studio-HDRI & OpenImageDenoise für flüssige 3D-Animationen, transparente Manim-Overlays für unsichtbare Physik (Wellen, Magnetfelder, Winkel, Graphen), `TrackRecorder` für pixelgenau mitwandernde Beschriftungen und Cycles Metal GPU für das Cover-Standbild.

Code: `src/frame/Frame.tsx` (Zonen `Z`, `CaptionSlot`, `Mark`, `Shade`, `ZoneGuide`), `blender-lib/` (`kit.py`, `parts.py`, `compose.py`, `fetch_cc0_assets.py`). `Heading` und `Marker` sind erlaubt, `CardSlot` nur für alte Videos.
