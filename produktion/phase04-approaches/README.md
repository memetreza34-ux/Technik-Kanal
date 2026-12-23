# Phase 04 – Drei Produktionsansätze im direkten Praxisvergleich (A / B / C)

Alle drei **6,0-Sekunden-Bewegungsproben** (`540×960`, 30 fps, H.264/AAC, 0 Credits) visualisieren denselben vollständigen Erklärschritt: **„Warum wird auf Induktion nur der Stahltopf heiß?“**

## Renderpfade auf der T7

Ordner: `/Volumes/T7/Technik-Ausgaben/phase04-approaches/`

- **Vergleichstafel (163 KB):** `phase04_comparison_sheet.jpg`
- **Ansatz A – Reines Blender 3D (`1,8 MB`):** `approach_a_blender3d.mp4` ([probe_a_blender3d.py](probe_a_blender3d.py))
- **Ansatz B – Reine Manim 2D-Motion-Graphics (`200 KB`):** `approach_b_manim_mograph.mp4` ([probe_b_manim_mograph.py](probe_b_manim_mograph.py))
- **Ansatz C – Hybrid: Blender 3D + Manim-HUD (`1,8 MB`):** `approach_c_hybrid.mp4` ([probe_c_manim_overlay.py](probe_c_manim_overlay.py) + `compose.apply_overlays()`)

## Auswertung der Referenz-Quellen

- **`goinsidemachines/blender-shorts-agent` (MIT, GitHub):** Open-Source Claude-Code-Plugin für vertikale 1080×1920 Blender-Erklärshorts (End-to-End-Skript/Szene/Voice/SFX/Review-Checkpoints im Browser). Gute Architektur-Inspiration für klare Stage-Gates & Selbstchecks.
- **`sparethoughtstudios.com`:** Fokus auf Short-Form-Erklärdramaturgie & Storyboard-Pacing („The Explainer Playbook“).
- **`youtube.com/watch?v=Qw_G8p-e4ds`:** In der Websuche nicht indexiert/abrufbar — ehrlich nicht analysiert oder fantasiert.

## Ehrlicher Vergleich (A vs. B vs. C)

| Kriterium | A · Reines Blender 3D | B · Manim 2D-Motion-Graphics | C · Hybrid (3D + Manim HUD) |
| --- | --- | --- | --- |
| **Renderzeit (6 s)** | `~1m 44s` (EEVEE) | **`~12 s`** | `~1m 50s` |
| **Erklär-Klarheit ohne Ton** | gut (Schnitt-Freilegung sichtbar) | **sehr hoch** (Split, Zahlen, Kurve) | **hoch** (Tiefe + Zahlen) |
| **Unsichtbare Physik** | nur über 3D-Ersatzformen | **ideal** (Wellen, Wirbelströme, Balken) | **ideal** |
| **Echte räumliche Tiefe** | **sehr hoch** | keine | **sehr hoch** |
| **Erkannte Schwächen im Test** | Keine Zahlen/Begriffe im Bild | Rechter Pfeil kreuzt Text `"läuft durch"`; vertikale Ränder nutzbar | `STAHL/100 °C` sitzt auf Topfkante; `sub_ac` zu kontrastarm; Fazit-Text bei `t=4,6 s` noch im FadeIn |

## Empfehlung für Wisonaut

Kein starrer Einheits-Ansatz! Nach Thema wählen:
- **Mechanik / Aufbau / Alltagswelt →** Ansatz **A** oder **C** (3D-Cutaway + knappe, kontrastreiche 2D-Anker).
- **Physik-Vergleiche / unsichtbare Felder / Formeln / Diagramme →** Ansatz **B** (Manim-Motion-Graphics, extrem schnell & gestochen scharf).
- **Flaggschiff-Shorts & Langvideos →** Kombination aus **B** (kurze Erklär-Einschübe) und **C** (3D-Kernmechanik mit sauber platzierten HUD-Werten).
