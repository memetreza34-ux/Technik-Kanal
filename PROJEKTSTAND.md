# Wisonaut – Übergabe zum LS-Schalter

**22.12.2026 · Wisonaut V4.1 – Mechanik, Physik & Motion Quality abgeschlossen.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `1603f24` / V4-Produktionscommit `9216613`). V3, bestehende V4-Skripte, lokale Audioordner und `main` blieben unverändert. Kein Merge in `main`, kein vollständiger 10-Sekunden-Render.

## Was geprüft und korrigiert wurde (`produktion/ls-schalter-v4/v41_mechanics_and_motion.py`)

1. **Kontaktspalt (ChatGPT-Befund bestätigt & behoben):** In Blender an ausgewerteten Vertex-Koordinaten nachgemessen: `GAP_X = 2,200 mm` und `Z`-Versatz `0,300 mm` bei `trip_progress=0`. Durch Ausrichtung von `Fixed_AgNi` (`X = [-2,70, -0,50]`) und `Moving_AgNi` (`rivet_local = (4,7, 0,0, -11,5)`) nun exakt **`GAP_X = 0,000 mm`** und **`Z`-Versatz `0,000 mm`**.
2. **Eigener Zusatzfund – Build123d-`.scale()`-Offset:** `coil_core` lag bei `X = +650,2 mm` und `striker` bei `X = -1301,25 mm` außerhalb des Gehäuses (Top-Level-`Location` wird von `.scale()` nicht mitskaliert). Beide Teile in V4.1 direkt korrekt zentriert (`|X| < 40 mm`), Messing-Stößel und Rückholfeder sind in `04_magnetspule_makro_v41.jpg` erstmals vollständig sichtbar.
3. **Überlast-Bimetall-Durchdringung behoben:** `max_bm_pen = 1,650 mm` → **`0,000 mm`**.
4. **Getrennte kausale Zeitverläufe + Regressionstest (`--mode verify`):**
   - `short_circuit`: `closed_gap=0.000mm | max_bm_pen=0.000mm | seq=(drive=16 -> latch=24 -> arm=27)` (**PASS**)
   - `overload`: `closed_gap=0.000mm | max_bm_pen=0.000mm | seq=(drive=13 -> latch=40 -> arm=52)` (**PASS**)
   - `V41_REGRESSION_ALL_PASS` über alle 90 Frames pro Szenario.
5. **Kontinuierlicher Lichtbogen V4.1:** Diskrete `ignite`/`climb`/`split`-Sprünge ersetzt durch drei fein aufgelöste, zeitlich kohärente NURBS-Kurven (18 Kontrollpunkte), kontinuierlich zwischen den tatsächlichen AgNi-Flächen, Leitschienen und Löschblechen interpoliert.

## Lokale Vorschau- & Vergleichsdateien auf T7 (`/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/`)

- **TEST A – Kurzschluss (9:16, `432×768`, 30 fps, 3,0 s, ohne Ton/Musik/Untertitel):** `motion_v41/TEST_A_Kurzschluss_3s_9x16.mp4` (`2,02 MB`) + Kontrollblatt `motion_v41/qa_test_a_kurzschluss_sheet.jpg`
- **TEST B – Überlast (9:16, `432×768`, 30 fps, 3,0 s, ohne Ton/Musik/Untertitel):** `motion_v41/TEST_B_Ueberlast_3s_9x16.mp4` (`1,42 MB`) + Kontrollblatt `motion_v41/qa_test_b_ueberlast_sheet.jpg`
- **Korrigiertes Spulen-Makro (Stößel sichtbar):** `renders_v4/04_magnetspule_makro_v41.jpg`
- **V3-vs.-V4.1-Vergleichstafel (ohne doppelte Präfixe):** `comparison/Wisonaut_LS_V3_vs_V41_Vergleich.jpg`

## Offene Probleme / Nächster Schritt

- Auf `Wisonaut_LS_V3_vs_V41_Vergleich.jpg` berührt in Zeile 2 der linke Beschreibungstext knapp `V4.1:`.
- In Test B (`F62`) wandert das kurze Überlast-Nachglühen etwas tief zwischen die Löschbleche; sollte für das finale Video im Kontaktspalt bleiben.
- **22.12.2026 · Arman hat V4.1 als passend bewertet.** Produktionscommit d507de9. ChatGPT hat den Code geprüft, die lokalen MP4s nicht gesehen. Die Tests tolerieren bis 0,35 mm Bimetallüberschneidung. Der gemeldete Messwert von 0,000 mm ist separat zu betrachten.
- **Nächster Schritt V4.2** Claude erstellt eine stumme 10-s-Kameravorschau nur für Kurzschluss mit 300 Frames bei 30 fps in 9:16. Erst sieben Schlüsselbilder prüfen, dann günstig rendern. Globale Mechanikzeit über alle Schnitte beibehalten. Verteiler → Schnittmodell → Spule → Klinke → Kontakttrennung → Löschkammer → offene Kontakte. Fokus und Schnittanschlüsse prüfen. Kein finaler Export oder Merge.
- Test B separat korrigieren. Beide Szenarien nutzen denselben climb_u-Verlauf. Für die gewünschte Darstellung den Überlastbogen am Spalt halten und F52–63 prüfen. V4.1 als Vergleich erhalten.

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten.
