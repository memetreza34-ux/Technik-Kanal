# Phase 05 – Neuer Produktionsworkflow für Wisonaut (CC0-Assets + 3 Engines im Direktvergleich)

## 1. Hardware- & Technologie-Auswertung (Apple Silicon MacBook Air M4, 16 GB RAM)

- **Mac-Spezifikation:** MacBook Air · Apple M4 · 10 Kerne · **16 GB Unified Memory** · `/Volumes/T7` 560 GB frei · `/Volumes/Mac-Projekte` 537 GB frei.
- **Untersuchte Quellen & Projekte:**
  - **`sothatshow3d.com` / `@so.thats.how` (IG/TikTok):** Domain in Websuche nicht indexiert; im Browser direkt 12 Reels geprüft (siehe [sothatshow-analyse.md](../sothatshow-analyse.md)). Offizielles Instagram-Label **`KI-Inhalte`**, Bio **`Made on @higgsfield.ai`** (bezahlte KI-Videogenerierung).
  - **`sparethoughtstudios.com`:** Short-Form-Explainer-Workflow & Storyboard-Pacing („The Explainer Playbook“).
  - **`nafay3d.com`:** Workflows mit Blender, Remotion & Claude Code / MCP für automatisierte 3D-/Motion-Pipelines.
  - **`goinsidemachines/blender-shorts-agent` (MIT):** Open-Source Claude-Code-Plugin für vertikale 1080×1920 Blender-Shorts mit Browser-Approval-Gates.
  - **`Hmzbo/animation-skills`:** Skill-Monorepo für Manim, Motion Canvas, Three.js, Remotion und GSAP.
  - **`manoletre/explainer-video`:** Skill für erzählte 3b1b-artige Erklärvideos (dynamische Engine-Wahl + Kokoro-TTS).
  - **`yusqohid/remotion-3d-skill`:** Community-Skill-Muster für 3D-Kamera-Rigs & WebGL in Remotion.
  - **`lyonsno/trellis2mlx`, `shivampkumar/trellis-mac`, `Blaizzy/mlx-video`:** Lokale Image-to-3D- (TRELLIS.2 4B) und Video-Modelle (LTX-2/Wan2.1) für Apple Silicon. **Bewertung für 16 GB RAM:** Zu hoher Speicherbedarf (Standard-Präzision >16–24 GB → Swap/OOM-Risiko, sehr lange Generierungszeiten). Deshalb nicht als Haupt-Pipeline geeignet.
  - **`polyhaven.com/our-api` (CC0, kostenlos, kommerziell frei):** **522 sofort nutzbare 3D-GLTF/GLB-Modelle**, PBR-Texturen & HDRIs — lädt in `< 0,2 s` direkt in **Three.js/Remotion** und **Blender 5.2**!
  - *(YouTube-IDs `Qw_G8p-e4ds`, `WD1SF9tdEsQ`, `OtbLL6OBNE4` wurden nicht ohne Verifikation zusammengefasst.)*

## 2. Drei echte 9,0-s-Vergleichsvorschauen (`540×960`, 30 fps, H.264/AAC, 0 Credits)

Neues Alltagsthema: **„GLÜHBIRNE vs. LED.“** (*Wohin fließt der Strom?*) mit den echten CC0-Modellen **`lightbulb_01.gltf`** und **`lightbulb_led.gltf`** von Poly Haven.

Ordner: `/Volumes/T7/Technik-Ausgaben/phase05-workflow/`

- **Vergleichstafel (155 KB):** `phase05_comparison_sheet.jpg`
- **Test A – Three.js + React Three Fiber + Remotion (`1,3 MB`):** `test_a_remotion_r3f.mp4` ([Phase05BulbCompare.tsx](../../src/short/Phase05BulbCompare.tsx))
  - **Renderzeit:** **`~11,9 s`** (zzgl. ~12 s Webpack-Bundle) — **14× schneller als Blender!**
  - **Stärke:** Helle Studio-Ästhetik, echte CC0-3D-Modelle (sichtbarer Glühfaden, LED-Kühlrippen, E27-Metallgewinde) + gestochen scharfe React-Motion-Design-Vergleichskarten (`95 % Hitze` vs. `80 % Licht`).
- **Test B – Blender 5.2 + Studio-HDRI + CC0 (`1,3 MB`):** `test_b_blender_cc0.mp4` ([test_b_blender_cc0.py](test_b_blender_cc0.py))
  - **Renderzeit:** `~2m 42s` (EEVEE 24 Samples + AgX)
  - **Stärke:** Fotorealistischste Glasreflexionen, echtes warmes Filament-Glühen, Schlagschatten & Wärmepartikel.
- **Test C – Hybrid: Blender CC0 + Manim-Energiefluss-HUD (`1,3 MB`):** `test_c_hybrid_cc0_manim.mp4` ([test_c_manim_energy.py](test_c_manim_energy.py) + `compose.apply_overlays()`)
  - **Renderzeit:** `~2m 45s` (Blender) + `3 s` (270 Manim-RGBA-Frames)
  - **Stärke:** Fotorealistische 3D-Qualität + präzise Infografik-Balken (`95 % Hitze / 5 % Licht` vs. `80 % Licht / 20 % Wärme`).

## 3. Empfehlung für den zukünftigen Wisonaut-Workflow

1. **Haupt-Engine für schnelle Shorts & Motion-Design-Erklärvideos:** **Test A (`Remotion + React Three Fiber + Three.js + Poly Haven CC0-Assets`)** — extrem schnell zu iterieren, perfekte Synchronisation mit React/SVG/Untertiteln.
2. **Hero-Szenen mit Glas, Metall & komplexer Lichtphysik:** **Test B/C (`Blender 5.2 + CC0-Assets` + `Manim`/`Remotion`-Overlay)**.
3. **Alte primitive `add_box`-Blockouts nicht mehr für erkennbare Alltagsgegenstände nutzen** — erst Poly Haven CC0 / echte CAD- oder GLB-Assets prüfen!
