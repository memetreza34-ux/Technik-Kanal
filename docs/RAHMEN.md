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
6. **Jeder Short ist individuell** – Hintergrund, Helligkeit und Stil richten sich nach dem Thema ([14-Methoden-Entscheidungssystem](../produktion/VISUELLE-NEUAUSRICHTUNG.md)): hell, Tageslicht, reale Umgebung, stilisierte Miniaturwelt, Diorama, 2D-Grafik, Studio oder gezielt dunkel/schwarz. Keine erzwungene Schwarz- oder Nacht-Pflicht und keine künstlichen Neon-/Raster-Bühnen ohne Erklärwert.
7. **Bestehende 3D-Welten bleiben als Optionen erhalten** (z. B. Nacht-Welt `Waermepumpe.tsx`, heller Technikraum LS-Schalter V4, `add_black_stage`) – sie sind Vorlagen, aber **kein** verpflichtender Maßstab für jedes Thema.
8. **Alle kostenlosen Tools kombinieren (`blender-lib/` + Manim + Remotion):** EEVEE mit 2K CC0-Studio-HDRI & OpenImageDenoise für flüssige 3D-Animationen, transparente Manim-Overlays für unsichtbare Physik (Wellen, Magnetfelder, Winkel, Graphen), `TrackRecorder` für pixelgenau mitwandernde Beschriftungen und Cycles Metal GPU für das Cover-Standbild.

Code: `src/frame/Frame.tsx` (Zonen `Z`, `CaptionSlot`, `Mark`, `Shade`, `ZoneGuide`), `blender-lib/` (`kit.py`, `parts.py`, `compose.py`, `fetch_cc0_assets.py`). `Heading` und `Marker` sind erlaubt, `CardSlot` nur für alte Videos.
