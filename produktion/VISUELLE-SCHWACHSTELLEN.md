# Visuelle Schwachstellen-Analyse (Direkt im Code belegt)

> **Stand:** 26.12.2026 · Branch: `feat/wisonaut-quality-upgrade`
> **Zweck:** Schonungslose Diagnose unserer acht wichtigsten bisherigen Animationen — nicht nur über Materialien oder Auflösung, sondern über **Geometrie, Kamera, Bewegung, Bildkomposition, Storytelling, Szenenwechsel, Überraschungsmoment und Unterhaltungswert**.

---

## 1. Bewertungsmatrix (ehrlicher IST-Zustand)

*Skala: 1 = schwach / Platzhalter · 3 = solide / verständlich · 5 = modernes Vorbild-Niveau*

| Projekt | Modellierung | Kamera | Bewegung | Komposition | Storytelling | Szenenwechsel | Überraschung | Unterhaltung | Räuml. Klarheit |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Reißverschluss** | 1 | 2 | 2 | 3 | 2 | 1 | 1 | 2 | 2 |
| **Kugelschreiber** | 2 | 2 | 3 | 3 | 4 | 2 | 2 | 3 | 3 |
| **Türschloss** | 2 | 2 | 3 | 3 | 4 | 2 | 3 | 3 | 4 |
| **Planetengetriebe** | 4 | 3 | 3 | 4 | 2 | 2 | 2 | 2 | 4 |
| **Doppler-Effekt** | 2 | 2 | 4 | 4 | 3 | 1 | 2 | 3 | 3 |
| **Induktion (Phase 03c/04)** | 3 | 2 | 2 | 3 | 3 | 1 | 1 | 2 | 3 |
| **Glühbirne (Phase 05/06)** | 4 *(CC0)* | 2 | 1 | 2 | 2 | 2 | 1 | 2 | 2 |
| **Tiefseekabel (Phase 03b/c)** | 5 | 2 | 1 | 4 | 2 | 1 | 2 | 2 | 3 |

---

## 2. Konkrete Ursachen direkt im Quellcode

### 2.1 Reißverschluss (`produktion/reissverschluss-short/zipper_scene.py`)
- **Code-Befund:**
  - Zeilen 187–218: **Jedes Bauteil** — alle 13 Zahnpaare (`tooth_l_i`, `tooth_r_i`), sämtliche Gewebeband-Segmente (`tape_l_i`, `tape_r_i`) und sogar der ikonische **Y-Keil** (`y_wedge`, `y_arm_l`, `y_arm_r`) — wird über `add_rounded_box()` erzeugt (abgerundete Würfel!).
  - Zeile 176–180: Ziernaht und Denim-Stoff sind flache, starre Quader ohne Faltenwurf oder Nahtspannung.
  - Zeile 250–266: Die Zähne rutschen nur über `open_u` linear auf der X-Achse nach außen/innen und kippen um ±16° — **kein echtes Haken-/Mulden-Ineinandergreifen**.
- **Wirkungsproblem:** Aus der Nähe sofort als Blockout-Simulation erkennbar; kein Schnittwechsel, keine Makro-Enthüllung eines echten Hakenprofils, kein „Aha“-Einrasten.

### 2.2 Kugelschreiber (`produktion/kugelschreiber/35-sekunden/scene.py`)
- **Code-Befund:**
  - Zeile 83–90 (eigener Kommentar!): *„Extrudiertes U-/C-Profil … wäre am saubersten; hier 3-teilige Rückwand“* — Schaft (`BarrelBackWall`, `BarrelSideL/R`), Griffzone, Notizblock und Tisch sind aus `kit.add_box()`-Platten gebaut.
  - Zeile 45–63: Die Schreibtisch-Kulisse (Notizblock + Tasse) ist sympathisch, aber die Geometrie der Tasse und Griffzone wirkt stark vereinfacht.
- **Stärke (bewahren!):** Ruhige, sehr verständliche Ursache-Wirkungs-Erklärung und warme, wiedererkennbare Alltagsidentität.
- **Wirkungsproblem:** Das eigentliche Genie der Klick-Mechanik (schräg verzahntes Sperrrad in den Nuten) bekommt zu wenig dramatische Makro-Inszenierung.

### 2.3 Türschloss (`produktion/tuerschloss/55-sekunden/scene.py`)
- **Code-Befund:**
  - Gute prozedurale Holz- und Metallshader (`make_wood_mat`, `make_brushed_mat`), **aber** klassische Frontalansicht mit geringem Tiefenwechsel und kantigen `kit.add_box`-Gehäuseausschnitten statt eines echten Profilzylinder-Querschnitts (Euro-Birnenform).
- **Stärke (bewahren!):** Exzellentes visuelles Storytelling über die **Scherlinie** und den Kontrast *falscher vs. richtiger Schlüssel*.

### 2.4 Planetengetriebe (`produktion/code-only-experiments/build_planetary.py`)
- **Code-Befund:**
  - Zeilen 157–164: Die Innenverzahnung des Hohlrads (`internal=True`) ist auf vereinfachte Trapeze reduziert (`half_root=0.29`, `half_tip=0.16`), um Selbstüberschneidungen zu umgehen.
  - In `compose_planetary.py`: Dauerhafte untere Telemetrie-Karte (`SONNENRAD / TRÄGER 4:1`) und dauerhafter Header stehen über alle 9 Sekunden — wirkt eher wie ein **Messestand-Dashboard** als ein spannendes Kurzvideo.
- **Stärke:** Sauberste Lichtstimmung, Metall-Bevels, sichtbare Kugellager und artefaktfreie Cycles-Qualität im gesamten Repo.
- **Wirkungsproblem:** Es fehlt der **Alltags-Hook** (warum steckt das in einem Akkuschrauber oder E-Bike?) und eine echte Überraschung (z. B. *Hohlrad freigeben → plötzlich 0 Ausgangskraft*).

### 2.5 Doppler-Effekt (`src/demos/Doppler3D.tsx`)
- **Code-Befund:**
  - Die Wellenfront-Simulation im GLSL-Shader (`WAVE_FRAG`) ist mathematisch exakt und in **6,3 s** gerendert — **aber** der Sender (`EmitterVehicle`) ist eine schlichte graue Kapsel auf einer schwarzen Linie (`boxGeometry`), die Kamera liegt praktisch flach frontal über einer 2D-Ebene.
  - Die untere Glas-HUD-Karte (`LiveOscilloscope`) ist **durchgehend eingeblendet** und nimmt 20 % des Bildes ein.
- **Wirkungsproblem:** Visuell eindrucksvoller Shader, aber zu abstrakt — kein erkennbarer Alltagsbezug (Rettungswagen, Zug, Flugzeug) und kein Perspektivwechsel.

### 2.6 Induktion (`produktion/phase03c-heroes/hero_b_induction_story.py` & `produktion/phase04-approaches/probe_b_manim_mograph.py`)
- **Code-Befund:**
  - `hero_b_induction_story.py` behebt zwar die Neon-Torus-Ringe aus Phase 03b, ist aber ein **reines Standbild** (kein animierter Erklärbogen).
  - `probe_b_manim_mograph.py` setzt auf klassische **Erklärfolien-Optik**: gestrichelte Mittellinie (`DashedLine`), `RoundedRectangle`-Töpfe, Balkendiagramme und Textbanner (`conclusion`).
- **Wirkungsproblem:** Fachlich sauber, aber emotional trocken — genau die Art „animierte technische Präsentation“, die wir vermeiden wollen.

### 2.7 Glühbirne (`produktion/phase05-workflow/test_b_blender_cc0.py` & Phase 06)
- **Code-Befund:**
  - Importiert zwar hochwertige Poly-Haven-CC0-GLTFs (`lightbulb_01`, `lightbulb_led`), stellt sie aber nebeneinander auf eine dunkle Studioplatte wie im Onlineshop.
  - Ohne animierten Schnitt ins Innere (Glühfaden vs. LED-Chip) und ohne dynamischen Szenenwechsel wirkt selbst ein fotorealistisches 3D-Modell langweilig.

### 2.8 Tiefseekabel (`produktion/phase03b-lookdev/world_a_subsea_cycles.py`)
- **Code-Befund:**
  - Modellierung auf Top-Niveau (18 echte 3D-Helix-Stahldrähte, Bitumen-Lage, Kupferrohr, Alu-Barriere, 12 farbcodierte ITU-T-Glasfasern).
  - **Größtes Problem:** Nur statische Lookdev-Bilder — keine dramaturgische Reise vom Ozean/Schiff hinunter in 4 km Tiefe und keine Lichtpuls-Animation in den Glasfasern.

---

## 3. Die 4 systemischen Hauptursachen

1. **Geometrie-Abkürzungen im Code:** Komplexe Profile (Reißverschlusszahn, C-Schaft, Euro-Profilzylinder) werden aus Zeitgründen durch `add_box`/`add_rounded_box` ersetzt statt über **echte extrudierte 2D-Bézier-/Kontur-Profile** (`bmesh`, `Build123d`, `THREE.ExtrudeGeometry`).
2. **Zu viel Dauer-UI, zu wenig Bildregie:** Permanenter Header + dauerhafte Zahlenkarte + Untertitel konkurrieren um Aufmerksamkeit statt den Mechanismus sprechen zu lassen.
3. **Keine echte Szenen-Dramaturgie:** Fast jedes Projekt bleibt in **einer einzigen Umgebung und einer einzigen Entfernung**. Es fehlen *Einstieg → Enthüllung → Überraschung → Auflösung*.
4. **Fehlendes Motion-Design-Handwerk:** Lineare oder einfache `smoothstep`-Übergänge ohne *Anticipation*, *Overshoot*, *Follow-Through* oder motivierte *Match-Cuts*.
