# Wisonaut Blender- & Compositing-Bibliothek (`blender-lib`)

Zentrale, 100 % kostenlose Produktions-Bibliothek für 9:16-Technik-Shorts (**max. 30 Minuten pro Short**, 0 Credits):

## Bausteine
- **`kit.py`**:
  - `setup_scene(..., quality="draft"|"final"|"cover", engine="EEVEE"|"CYCLES")`: AgX-Farbmanagement, Raum-HDRI, OpenImageDenoise & Bloom (`draft`: `540×960`, `final`: `864×1536` @ 14 Samples + Denoise, `cover`: `1080×1920`).
  - `add_synced_tube(name, pts, ...)` & `sample_smooth_path`: Erzeugt glatte Catmull-Rom-Rohre und liefert dichte Punktlisten zurück, damit Partikel über `eval_curve` mit 0 mm Abdrift exakt mittig laufen.
  - `enable_cycles_metal(...)` & `render_cycles_cover(...)`: Apple Silicon Metal GPU für 4-Sekunden-Fotostudio-Cover (oder Hero-Closeups).
  - `setup_hero_lights()`: Produktfotografie-Lichtregie (weiches Key + Cyan-Rim + warmes Top-Rim).
  - `make_pbr_mat(...)` & `import_glb(...)`: Kostenlose CC0-PBR-Texturen (Box-Projektion ohne UV-Zwang, automatische Entsättigung beim Einfärben) und CC0-3D-Modelle.
  - `add_extruded_profile(...)` & `add_live_cutaway(...)`: Echte 2D→3D-Profile und animierte Boolean-Schnittebenen zum Live-Aufschneiden von Gehäusen.
  - `TrackRecorder` & `project_point(...)`: Exportiert pro Frame die exakten 2D-Pixelpositionen bewegter 3D-Bauteile nach `tracks.json`.
- **`worlds.py`**: 6 vollständige reale 9:16-Räume plus `WORLD_HDRIS` & `recommended_hdri(world_name)` für abgestimmte Lichtstimmung.
- **`parts.py`**: Wiederverwendbare 3D-Bauteile (`add_curved_pawl`, `add_contoured_lever`, `add_hex_bolt`, `add_ergo_buckle`, `add_ls_breaker`, `add_schuko_outlet`, `add_kettle`, `add_toaster`, `add_flow_pulses`).
- **`physics_fx.py`**: Animierbare Physik- & Unsichtbar-Bausteine – Wasser-/Flüssigkeitsströme im Glasrohr (`add_water_stream`), Gleich- & Wechselstrom-Elektronen im Leiter (`add_electron_stream`), 3D-Magnetfeldlinien (`add_magnetic_field`), Atome mit Protonen/Neutronen & 3D-Elektronen-Orbitalen (`add_atom`) sowie Kalt→Warm-Luftströme (`add_thermal_airflow`).
- **`manim_overlay_template.py`**: Transparente 9:16- & 16:9-Manim-Vorlage für Schaltpläne, Kurven, Winkel und Live-Zähler über Blender-Frames.
- **`compose.py`**: Post-Compositing mit mitwandernden Magazin-Callouts (`tracks.json`), transparenten **Manim-Physik-Overlays** (`overlays`), `--check-frames` Vorabprüfung inkl. Callouts/Untertiteln, `--strict` Regel-Check, sauberem Cover-Export (`cover.export_jpg`), 1-Zeilen-Untertiteln, automatischem Raum-Ambient-Teppich (`ambient-bed-soft.wav`), lokalen SFX und Apple-Silicon-Export (`--upscale-1080 --hw`).
- **`fetch_cc0_assets.py`**: Lädt die kostenlosen Poly-Haven-Studio-HDRIs & PBR-Texturen auf `/Volumes/T7/Technik-Ausgaben/blender-lib/assets/`.

## 30-Minuten-Standard-Workflow
1. **Min. 0–4**: Fließtext einfrieren → lokale Qwen-Stimme (`kanalstimme.mjs`) + Wort-Zeitmarken (`npm run short:captions`).
2. **Min. 4–14**: Detailreiche 3D-Szene (echte Umgebung + `add_live_cutaway` / `animate_explode` auf Studio-Schwarz) + 3–4 Prüfbilder abnehmen.
3. **Min. 14–19**: EEVEE-Rohschnitt (`540×960`) → unabhängige Prüfung per `short-zuschauercheck` → Schwachstellen beheben.
4. **Min. 19–27**: Finaler Render in **EEVEE + 2K Studio-HDRI + OpenImageDenoise** (`864×1536`, 12–16 Samples) + optionale transparente **Manim-Overlays** für unsichtbare Physik (Wellen, Magnetfelder, Winkel, Graphen).
5. **Min. 27–30**: **Cycles Metal Cover** (`render_cycles_cover`, ~4 s) + `compose.py --upscale-1080 --hw` + `ffprobe`-Check → Ablage in `/Volumes/T7/Technik-Ausgaben/Upload-Pakete/Paket-XX/`.
