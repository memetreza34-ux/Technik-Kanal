# Phase 03c – Zwei überarbeitete Storytelling-Hero-Stills (`1080×1920`, Cycles 96 Samples)

Nach dem Feedback zu Phase 03b wurden genau **zwei** einzelne Hero-Stills erstellt — keine neuen Themen, keine Animationen, kein Merge in `main`, 0 Credits.

## Renderpfade auf der T7

Ordner: `/Volumes/T7/Technik-Ausgaben/phase03c-heroes/`

- **Hero A – Tiefseekabel:** `Hero_A_Tiefseekabel_Story.jpg` (`329 KB`, `1080×1920`, Cycles Metal GPU, `96` Samples + `VolumeScatter` + `OpenImageDenoise` + `AgX`, Renderzeit `4m 38s`)
- **Hero B – Induktionsküche:** `Hero_B_Induktion_Story.jpg` (`306 KB`, `1080×1920`, Cycles Metal GPU, `96` Samples + `OpenImageDenoise` + `AgX`, Renderzeit `1m 30s`)
- **Vorher-Nachher-Tafel (03b vs. 03c):** `Phase03b_vs_03c_Vergleich.jpg` (`382 KB`)

## Sichtbare Verbesserungen gegenüber Phase 03b

### Hero A – Tiefseekabel (`hero_a_subsea_story.py`)
- **Meeresboden:** Von glatter Fläche zu fein geriffeltem Silt-Sediment (`120×100` Relief-Mesh + Voronoi-/Noise-Doppel-Bump + AO-Verdunklung).
- **Kabel-Integration:** Das gepanzerte Kabel sinkt auf `x < -0,35` physikalisch in eine Mulde mit seitlichen Verdrängungswülsten ein; Geröll/Steine flankieren den Saum als Maßstabs-Anker.
- **Unterwasser-Atmosphäre:** Begrenzte `ShaderNodeVolumeScatter`-Box (Dichte `0.028`, Anisotropie `0.68`) + kühles Overhead-Spotlicht + **warmes ROV-Inspektions-Streiflicht** über den 18 gefüllten helikalen Stahldrähten und dem gebürsteten Kupfer.
- **Erzählmoment:** Kontrast zwischen massivem Tiefsee-Schutzpanzer und haarfeinem, leuchtendem Glasfaser-Kern.

### Hero B – Induktionsküche (`hero_b_induction_story.py`)
- **Architektur statt HDRI-Loch:** Geschlossener dunkler Küchen-Unterschrank und metallisches Induktions-Chassis unterhalb des Schnitts.
- **Realistische Glaskeramik-Kante:** Die geschnittene Glasplatte zeigt jetzt ihre echte grünliche Glasstärke statt einer schwebenden Lücke.
- **Keine künstlichen Neon-Torus-Ringe mehr:** Ersetzt durch dezente, glaubwürdige **Magnetfeld-Bögen** von der Spule zum Boden (warm-aktiv links am ferromagnetischen Sandwich-Boden, kühl-schwach rechts wirkungslos am Borosilikat-Glas).
- **128-Segment-Kochgeschirr:** Gebürsteter anisotroper Edelstahltopf (glüht nur in der Bodenplatte) vs. lichtbrechender Borosilikat-Glastopf.

## Ehrliche verbleibende Detail-Kritik (vor Animationsfreigabe)

- **Hero A:** Einzelne nahe Marine-Snow-Pünktchen wirken durch `subdivisions=1` noch leicht sechseckig/scharf (künftig `subdivisions=2` + feineres Bokeh); die vorderen 3 dunklen Steine haben leicht zackige Silhouette (besser sanfte Noise-Verformung).
- **Hero B:** Große ruhige dunkle Unterschrank-Front im unteren Drittel (für 9:16-Untertitel gut nutzbar, im reinen Standbild jedoch etwas leer); rechte Glasbrechung zeigt eine leichte Rechteck-Spiegelung des Area-Lights.
