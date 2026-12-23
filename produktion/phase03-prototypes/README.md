# Phase 03 – Fünf individuelle Wisonaut-Stil-Prototypen

Alle Vorschauen liegen lokal auf der externen SSD unter `/Volumes/T7/Technik-Ausgaben/phase03-prototypes/` (`540×960`, 30 fps, `5,00 s`, H.264/AAC, 0 Credits).

- Vergleichstafel: `/Volumes/T7/Technik-Ausgaben/phase03-prototypes/phase03_comparison_sheet.jpg`
- Einzelne MP4s & Hero-Stills:
  - `p1_supermarket_eas.mp4` / `hero_p1.jpg`
  - `p2_induction_compare.mp4` / `hero_p2.jpg`
  - `p3_subsea_cable.mp4` / `hero_p3.jpg`
  - `p4_airbag_tensioner.mp4` / `hero_p4.jpg`
  - `p5_wifi_hybrid.mp4` / `hero_p5.jpg`

## Skripte

- `p1_supermarket_eas.py` – Helle Alltagswelt, EAS-Tore (8,2 MHz), LC-Tag-Resonanz, LED-Alarmwechsel
- `p2_induction_compare.py` – Dunkles Labor-Studio, Direktvergleich Stahltopf (Wirbelströme + Dampf) vs. Glastopf (kühl)
- `p3_subsea_cable.py` – Blaue Tiefsee-Miniatur + teleskopischer 5-Schicht-Kabelquerschnitt + Lichtpuls
- `p4_airbag_tensioner.py` – Graphit-Crashtest-Studio, kausale Zeitlupe (Gurtstraffer → Airbag → Abfangen)
- `p5_wifi_home.py` + `p5_manim_wifi.py` – Helle Wohnungs-Isometrie + transparentes Manim-CE-v0.22.1-Overlay (`compose.apply_overlays`)
- `assemble_phase03.py` – Prozedurale SFX aus `blender-lib/sound_library.py`, Hybrid-Compositing, MP4-Encoding, Hero-Stills & 5er-Vergleichstafel

## Ehrliche 7-Dimensionen-Bewertung (Preview-Stufe, Skala 1–5)

| Prototyp | Visuell | Fachlich | Verständlichkeit | Animation | Unterhaltung | Wiederverwendbarkeit | Aufwand |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **P1 Diebstahlsicherung** | 3,5 | 4,0 | 4,5 | 3,5 | 4,0 | 4,5 (Alltags-Gate-Rig) | mittel |
| **P2 Induktionskochfeld** | 3,5 | 4,0 | 5,0 | 4,0 | 4,0 | 4,5 (A/B-Vergleichs-Bühne) | mittel |
| **P3 Tiefseekabel** | 4,0 | 4,0 | 4,0 | 4,0 | 4,0 | 5,0 (Teleskop-Layer-Prinzip) | mittel |
| **P4 Airbag & Gurtstraffer** | 3,0 | 3,5 | 4,5 | 3,5 | 4,5 | 4,0 (Dummy-/Pivot-Rig) | mittel–hoch |
| **P5 WLAN (Hybrid)** | 3,5 | 3,5 | 5,0 | 3,5 | 3,5 | 5,0 (3D+Manim-Muster) | gering–mittel |

## Wichtigste erkannte Schwächen (für nächste Iteration)

- **P1:** Echo-Ring berührt leicht den Taschenhenkel; Bodenlicht/Schatten noch flach; mehr Laden-Tiefe (Regale/Schild) empfohlen.
- **P2:** Dampf wirkt als Kugeln (künftig Volumen-/Partikel-Wolke); Glaskeramik-Transmission zeigt leichtes EEVEE-Dithering.
- **P3:** Glasfaserkern + Lichtpuls laufen im Hero-Frame `F115` knapp rechts aus dem Bild; `shade_smooth()` auf Kupferrohr.
- **P4:** `shade_smooth()` + Falten-Shader für Airbag; Gurtband exakter über die Dummy-Brust führen.
- **P5:** Manim-Overlay liegt auf Höhe der Router-Antennen / Wandkante (ca. 12 % höher schieben); Funkwellen weicher ausblenden.
