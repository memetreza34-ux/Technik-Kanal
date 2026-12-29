# Storyboard & Color Script – „Wie funktioniert ein Flugzeugtriebwerk?“

- **Format:** `1080 × 1920` (9:16), `30 fps`, **Dauer: `92,00 s` (`2760 Frames`)**
- **Stimme:** `stickman-user-clone` (`91,45 s`, `255` Whisper-ausgerichtete Wörter, `96 %` direkt erkannt)
- **Bildwelten:** 2 vollständig bearbeitbare, persistente Blender-5.2-Cycles-Szenen (`.blend`) auf der T7:
  1. `airport_runway_pro.blend` – Golden-Hour-Flughafen mit CC-BY-4.0-`A350_nologo.glb`, 2K-PBR-Asphalt, Poly-Haven-CC0-Flutlichtmasten, Terminal & Tower
  2. `turbofan_cutaway_pro.blend` – Heller Luftfahrt-Prüfstand (`aircraft_workshop_01_2k.hdr`) mit mehrstufigem 3D-Turbofan-Schnittmodell, animierter Verkleidung, konzentrischen Wellen, Brennkammer-Plasma & 3D-Strömungslinien

## Shot-Liste (exakt an Whisper-Zeitmarken gekoppelt)

| Shot | Zeit (`s`) | Frames | Szene | Kamera & Bewegung | Farbstimmung & Physik-Beat |
| --- | --- | --- | --- | --- | --- |
| **S1** | `0,00 – 6,20` | `1 – 186` | `airport_runway_pro` | Tiefes Parallax-Tracking an Vordergrund-Flutlichtern vorbei; A350 beschleunigt auf Startbahn | Golden-Hour-Sonnenaufgang, tiefblaue Schatten, warmes Kantenlicht |
| **S2** | `6,20 – 14,25` | `187 – 428` | `airport_runway_pro` | Dynamische Annäherung an die rechte Tragfläche & das rotierende Triebwerk | Fokus auf Fan-Spirale & leichten Abgasglanz – Übergang zur zentralen Frage |
| **S3** | `14,25 – 35,00` | `429 – 1050` | `turbofan_cutaway_pro` | Makro auf rotierenden 22-Blatt-Fan → obere Verkleidung öffnet sich → Halbtotale auf Schnittmodell | Helle Prüfhalle; kühles Cyan-Blau zeigt **90 % Nebenstrom / 80 % Schub** |
| **S4** | `35,00 – 49,50` | `1051 – 1485` | `turbofan_cutaway_pro` | Kamerafahrt in den sich verengenden 7-stufigen Axialverdichter | Komprimierte Kernluft wechselt von Cyan zu heißem Bernstein (`40× Druck / >500 °C`) |
| **S5** | `49,50 – 60,00` | `1486 – 1800` | `turbofan_cutaway_pro` | Makro in die Ringbrennkammer mit 12 Einspritzdüsen | Glühendes Orange-Weiß-Plasma (`~2000 °C`), echtes Cycles-Streulicht auf Metall |
| **S6** | `60,00 – 82,40` | `1801 – 2472` | `turbofan_cutaway_pro` | Pull-Back über glühende Turbine → goldene Energiepulse laufen über konzentrische Wellen nach vorn → Doppelschub hinten | Sichtbare mechanische Rückkopplung (Turbine → Verdichter + Fan) & Rückstoß |
| **S7** | `82,40 – 92,00` | `2473 – 2760` | `airport_runway_pro` | Rückkehr zur Startbahn: A350 rotiert (`14°` Pitch) & hebt an den Bahnlichtern vorbei in den Morgenhimmel ab | Warmer, befriedigender Abschluss mit offenem Himmel |
