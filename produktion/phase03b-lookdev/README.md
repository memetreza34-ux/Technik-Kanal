# Phase 03b – Neue visuelle Strategie (Cycles Metal GPU Lookdev, 6× 1080×1920)

Nach der berechtigten visuellen Ablehnung von Phase 03 (primitive EEVEE-Blockouts) wurden **keine** alten Prototypen umgefärbt, sondern zwei grundverschiedene Bildwelten in **Blender 5.2 Cycles Metal GPU + lokalem HDRI + prozeduralem PBR (AO, Noise-Roughness, Micro-Bump) + OpenImageDenoise + AgX + echtem DoF** neu aufgebaut.

## Renderpfade auf der T7

Ordner: `/Volumes/T7/Technik-Ausgaben/phase03b-lookdev/`

- **2×3-Übersichtstafel (501 KB):** `phase03b_overview_6x.jpg`
- **Konzept A – Tiefseekabel (`concept_a/`):**
  - `A1_tiefsee_establishing.jpg` (`156 KB`, `1080×1920`) – Kabel auf gewelltem Meeresboden-Relief im dunklen Ozean
  - `A2_querschnitt_hero.jpg` (`214 KB`, `1080×1920`) – 7 Schichten: PE-Mantel, Bitumen-Garn, **18 massiv gefüllte helikale Stahldrähte**, Dielektrikum, gebürstetes Kupferrohr, Alu-Barriere, Gel-Rohr
  - `A3_glasfaser_makro.jpg` (`187 KB`, `1080×1920`) – 82-mm-Makro (`f/2.8`) auf farbcodierte Glasfasern im Gel-Rohr mit echtem Bokeh
- **Konzept B – Design-Küche Induktion (`concept_b/`):**
  - `B1_kueche_establishing.jpg` (`352 KB`, `1080×1920`) – Geaderte Granit-Arbeitsplatte, Quer-Fliesen-Rückwand, warmer LED-Streifen, schwarze Glaskeramik, Edelstahl- vs. Borosilikat-Glastopf
  - `B2_spulen_schnitt_vergleich.jpg` (`323 KB`, `1080×1920`) – Architektonischer Schnitt mit **archimedischen 8,5-Windungs-Kupferspulen** auf Ferrit-Magnetstäben unter beiden Töpfen
  - `B3_induktionsspule_makro.jpg` (`293 KB`, `1080×1920`) – 46-mm-Makro (`f/3.2`) der Kupfer-Flachspule, Ferrit-Kerne und des glühenden Sandwich-Topfbodens

## Warum der Unterschied zu Phase 03 so groß ist

1. **Cycles Metal GPU + HDRI + OpenImageDenoise + AgX** statt flachem EEVEE-Standardlicht.
2. **Echte Industrie-/Alltags-Geometrie** (`bmesh`-Hohlzylinder mit Bevels, `CURVE`-Helices mit `use_fill_caps`, archimedische 8,5-Windungs-Spiralen, gebogene Topfgriffe, Relief-Meeresboden) statt unstrukturierter Würfel und Tori.
3. **Prozedurale PBR-Knoten** (AO-Fugenverdunklung, Roughness-Variation, Micro-Bump, Glas-Transmission IOR 1.33/1.47/1.52) statt einfarbiger Principled-BSDFs.
4. **Echtes DoF und Lichtpath-Trennung** (`Is Camera Ray` für tiefen Ozean-Hintergrund bei gleichzeitig knackigen Studio-HDRI-Metallreflexionen).

## Ehrliche verbleibende Kritikpunkte (vor Animationsstart)

- **A1:** Meeresboden-Steine sind noch zu glatt/spärlich; für eine finale Animation würden leichte Partikel/Volumen-Lichtkegel von oben noch mehr Tiefe bringen.
- **A2:** Stahldraht-Stirnflächen sind sauber gefüllt, könnten im Makro noch leichte Drehriefen/Fasen erhalten.
- **B1/B2:** Unterhalb der Arbeitsplatte schaut man in `B2` auf den unscharfen Studio-HDRI-Boden — für den finalen Schnitt sollte dort eine saubere Küchen-Unterschrank-Front / dunkle Gehäusewand stehen. Auch der Glas-Topf könnte im Schnitt noch einen feinen Wasser-Meniskus / leichtere Siedeperlen-Differenzierung bekommen.
- **B3:** Die Glüh-Reflexion am Topfboden ist leicht bandartig (höhere Radial-Segmente am Topf `128` oder glattere Normalen).
