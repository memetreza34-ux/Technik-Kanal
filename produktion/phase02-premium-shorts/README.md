# Phase 02 – Premium Short-Form Animation (Konzept A: Fahrrad-Freilauf & Konzept B: Siphon)

> **Stand:** 26.12.2026 · Branch: `feat/wisonaut-quality-upgrade` · **100 % codebasiert (0 KI-Bilder, 0 KI-Videos, 0 Stock-Assets, 0 Credits).**
> **Status:** Storyboards, 6× `1080×1920` Keyframes (Cycles Metal GPU) & vollständige `540×960` Playblasts (EEVEE + synchronisierte prozedurale SFX) erstellt — **warten auf visuelle Freigabe von Arman.**

---

## 1. Verwendete codebasierte Methoden

| Konzept | Modellierung & Technik | Audio & Schnitt |
| --- | --- | --- |
| **A · Fahrrad-Freilauf** ([scene_a_freilauf.py](scene_a_freilauf.py)) | Lathe-Spin-Laufrad & Reifen (`bmesh`), 24 gekreuzte Speichen, konifizierte Kurven-Rahmenrohre (`CURVE` Bevel), parametrischer **36-Zahn-Sägezahnring** (monotone Polarkontur ohne Z-Fighting), 3 echte **gekrümmte Messing-Sperrklinken + Blattfedern**, echte Kassetten- & Kettenblatt-Profile, animierte axiale Freilegung von Kassette & rechter Rahmenstrebe. | **142 framegenaue Klinken-Klicks** direkt aus der Zahndurchgangs-Phase (`pawl_clicks.json`), einzelnes mechanisches **Einrast-Klonk** bei `9,25 s`, danach stilles Treten. |
| **B · Siphon** ([scene_b_siphon.py](scene_b_siphon.py)) | Helles Tageslicht-Bad (prozedurale Keramikfliesen mit echten Fugen, geölte Eichenplatte), **gedrechseltes ovales Porzellan-Aufsatzbecken** (`bmesh.ops.spin`), geschwungener Chrom-Schwanenhals-Wasserhahn, **doppelwandiger parametrischer U-Bogen-Siphon** mit echter Rohrwandstärke & animierter Vorderhälften-Freilegung, bündiges Sperrwasser-Volumen, abprallende Kanalgas-Schwaden. | Prozedurales Wasserrauschen (`0,1–4,2 s`), sanfter Rohrschnitt, subtiles tiefes Kanal-Brummen an der Sperre (`8,2–11,8 s`). |

---

## 2. Konkrete Verbesserungen nach eigener Bildprüfung (noch vor Präsentation behoben)

1. **Konzept A (Freilauf):** In den ersten Keyframes verdeckte die antriebsseitige Rahmenstrebe (`Dropout_R` / `Chainstay_-1`) 65 % des Makros → als eigene `DriveSideCutaway`-Gruppe gemeinsam mit der Kassette ausgefahren; dazu satteres British Racing Green und ausgewogene Sonnen-Belichtung (`-0.45`).
2. **Konzept B (Siphon):** Erste Keyframes waren zu hell (überbelichtete weiße Fliesen), die Waschtischplatte hatte vorn einen offenen Spalt und das rechte Sperrwasser-Ende ragte minimal über die Rohrwand → Belichtung auf `-0.65`, wärmerer Fliesen-/Fugenkontrast, geschlossene Vorderkante, Sperrwasser exakt bündig auf `z <= WEIR_Z - 0.014` begrenzt und feinere Kanalgas-Schwaden.

---

## 3. Ehrliche verbleibende Schwächen (für Final-Render nach Freigabe)

1. **Konzept A (Makro-Schärfe & Nabenkern):** Im Makro (`kf04`/`kf05`) ist der silberne `DriverCore` noch etwas zu groß/glatt und die Schärfentiefe (`f/4.0`) weicht den oberen Zahnring leicht auf → für den Final-Render `DriverCore`-Radius um 3 mm reduzieren (gibt volle Sicht auf Klinken-Drehpunkt & Blattfeder) und Makro-Blende auf `f/8.0` schließen.
2. **Konzept A (Kette):** Die Kette besteht aktuell aus zwei gespannten Rohren (`ChainTop`/`ChainBot`); für den Final-Render animierte Kettenglieder (Geometry Nodes *Instance on Curve*) ergänzen, damit die Kettenbewegung beim Treten sofort ins Auge springt.
3. **Konzept B (Eichenplatte Unterseite):** An der Stoßkante zwischen `c_f` und `c_l`/`c_r` entstehen in `kf02`/`kf03`/`kf06` zwei kleine schwarze Überlappungs-Rechtecke (koplanare Flächen) → 1-Zeilen-Fix (`c_f` Breite von `0.14` auf `0.058` kürzen).
4. **Konzept B (Kanalgas):** Die Gas-Schwaden sind im Playblast noch als weiche Kugeln erkennbar → im Final-Render durch einen echten `Principled Volume`-Noise-Shader ersetzen.
5. **Audio:** Prozedural erzeugt & per `ffprobe` vorhanden, aber noch nicht manuell abgehört.

---

## 4. Ausgabedateien auf der T7 (`/Volumes/T7/Technik-Ausgaben/phase02-premium-shorts/`)

- `Konzept_A_Fahrrad_Freilauf_Playblast_540x960.mp4` (`13,5 s`, `4,2 MB`, 142 synchronisierte Klicks)
- `Konzept_A_Freilauf_Keyframes_6x.jpg` (+ 6 Einzel-PNGs in `1080×1920`)
- `Konzept_B_Siphon_Playblast_540x960.mp4` (`13,5 s`, `3,6 MB`)
- `Konzept_B_Siphon_Keyframes_6x.jpg` (+ 6 Einzel-PNGs in `1080×1920`)
- `Phase02_Vergleich_Bisher_vs_Neu.jpg`
