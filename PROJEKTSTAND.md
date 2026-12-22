# Wisonaut – Übergabe zum LS-Schalter

**22.12.2026 · Wisonaut V4.2 – Cinematic Camera & Editing abgeschlossen.** Bearbeitet auf `feat/wisonaut-quality-upgrade` (bisheriger Stand: `8ec8e94` / V4.1 `d507de9`). V3, bestehende V4-Stills, lokale Audioordner und `main` blieben unverändert. Kein Merge in `main`, kein finaler Produktionsrender.

## Was in V4.2 umgesetzt und geprüft wurde

1. **Überlast-Lichtbogen-Fix (`produktion/ls-schalter-v4/v41_mechanics_and_motion.py`):**
   - `climb_u` sauber getrennt: bei `scenario="overload"` gilt `climb_u = 0.0`, das kurze Abreiß-Nachglühen bleibt im Kontaktspalt statt in die Löschbleche zu wandern.
   - `_vtx_bounds_mm()` um `CURVE`-Objekte erweitert; Regressionstest `--mode verify` prüft nun zusätzlich F52–F63 bei Überlast (`Xmin >= -10,5 mm`, `Zmin >= -16,5 mm`) → **`V41_REGRESSION_ALL_PASS`**.
2. **Vergleichstafel-Beschriftung korrigiert:** `comparison/Wisonaut_LS_V3_vs_V41_Vergleich.jpg` ohne doppelte Präfixe und ohne Textüberlappung in Zeile 2.
3. **Zusammenhängende 10-s-Kameravorschau (`produktion/ls-schalter-v4/v42_cinematic_preview.py`):**
   - Nur Kurzschluss-Szenario, **300 Frames @ 30 FPS**, **9:16 (`432×768`)**, ohne Stimme, Musik und Untertitel (`motion_blur = False` gegen Blur-Ghosting über Schnitte).
   - **Globale Mechanikzeit über alle 7 Einstellungen** (kein Reset an Schnitten; Bimetall kalt & gerade).
   - 7 Shots: `S1 Sicherungskasten (38 mm)` → `S2 Freilegung (50 mm)` → `S3 Spule/Focus Pull (80 mm, f/3.2)` → `S4 Entriegelung Match Cut (76 mm, f/4.0)` → `S5 Kontakttrennung Makro (88 mm, f/4.5)` → `S6 Löschkammer (78 mm, f/5.0)` → `S7 Abschluss Offen (54 mm, f/8.0)`.
   - `arm_deg` von `22°` auf `18°` reduziert → sauberer Luftspalt über dem obersten Deion-Blech.
   - **Alle 6 Schnittübergänge** (`F39/40`, `F78/79`, `F120/121`, `F159/160`, `F210/211`, `F264/265`) und alle 7 Shots bildweise auf T7 geprüft.

## Lokale Vorschau- & QA-Dateien auf T7 (`/Volumes/T7/Technik-Ausgaben/ls-schalter-v4/`)

- **V4.2 Vorschauvideo (`432×768`, 30 fps, 10,00 s, `8,79 MB`, stumm):** `v42_cinematic/V42_Kurzschluss_10s_9x16.mp4`
- **7 Schlüsselbilder (`540×960`):** `v42_cinematic/keyframes/shot01_*.jpg` .. `shot07_*.jpg`
- **Schnitt-QA (alle 6 Schnitte davor/danach):** `v42_cinematic/qa_v42_cuts_sheet.jpg`
- **Timeline-QA (14 Frames über alle 7 Shots):** `v42_cinematic/qa_v42_timeline_sheet.jpg`
- **3-Wege-Evolution (V3 vs. V4.1 vs. V4.2):** `comparison/Wisonaut_LS_V3_vs_V41_vs_V42_Vergleich.jpg`
- **Überarbeitete V3/V4.1-Tafel:** `comparison/Wisonaut_LS_V3_vs_V41_Vergleich.jpg`

## Offene Schwächen / Nächster Schritt

1. In Shot 4 (`F121–F159`) liegt der Kipphebel links teilweise außerhalb des engen 9:16-Makro-Ausschnitts (Fokus liegt bewusst auf Klinke & Feder).
2. `F210/211` (Shot 5 → Shot 6) teilt zwei ähnliche Nahwinkel auf den Kontaktspalt — ein leicht deutlicherer Winkelwechsel Richtung Löschbleche wäre filmisch noch stärker.
3. In `S3` (`F90–F120`) bleibt der obere weiße Schnittkanten-Steg leicht im Bildhintergrund vor dem oberen Spulenrand.
4. `V42_Kurzschluss_10s_9x16.mp4` ist eine Vorschau (`432×768`, `10 Samples`) — leichter OIDN-Glättungscharakter auf feinen Metallkanten.
5. `audio/` (Stimme/SFX) und Untertitel sind im Kameratest bewusst noch nicht eingebunden.

- 22.12.2026 · Arman bewertet V4.2 (4b4e1cf) als besser. Keine finale Renderfreigabe. ChatGPT hat den Code geprüft, die lokale MP4 nicht gesehen.
- Vorschlag V4.3: F158–162 und F264–270 prüfen. Kontaktarm bewegt sich ab 5,22 s vor dem Schnitt bei 5,30 s. In apply_v42_frame regelt fade nur das Zusatzlicht. Sichtbare Kurven auf abruptes Erlöschen prüfen. Bei Bedarf betroffene Frames korrigieren. Den 18°-Arm in der V4.2-Zeitlinie separat testen.
- Danach vorhandene Vorschau mit deutscher Stimme, synchronen mechanischen Geräuschen und Untertiteln testen. Erst nach Sichtung über Full HD entscheiden.

## Bei jeder Übergabe aktualisieren

Wer einen Arbeitsschritt abschließt, aktualisiert diese Datei im selben Branch. Datum, Bearbeiter, letzter geprüfter Produktionscommit, tatsächlich getestete Ergebnisse, lokale Arbeit, offene Probleme und genau den nächsten Schritt festhalten.
