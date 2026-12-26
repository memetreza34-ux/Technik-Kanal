# Storyboard & Kameraregie — Konzept B: Siphon (Röhrensiphon / Geruchsverschluss)

> **Erklärfrage:** *Warum riecht es aus einem Waschbecken nicht nach Kanalisation?*
> **Laufzeit:** `13,5 s` (`405 Frames @ 30 fps`) · **Format:** `9:16` (`1080×1920` Keyframes / `540×960` Playblast)
> **Visuelle Welt:** Helles, architektonisch warmes Tageslicht-Badezimmer — matte keramische Wandfliesen mit echten Fugen, geölte Eichen-Waschtischplatte, **gedrechseltes Porzellan-Aufsatzbecken** (`bmesh.ops.spin`), geschwungener Chrom-Wasserhahn, gebürsteter Chrom-Röhrensiphon zur Wand. **Keine HUD-Balken, keine Diagramme, kein Neon.**

---

## Fachliche Funktionsweise (geprüft)

1. Frischwasser fließt aus dem Hahn durch das Ablaufventil in das **U-förmige Tauchrohr** (Röhrensiphon).
2. Sobald der Wasserhahn schließt, läuft überschüssiges Wasser rechts über den **Überlaufbogen** in das Wand-Abflussrohr ab — aber im tiefen U-Bogen bleibt dauerhaft eine **Sperrwassersäule** (Sperrwasserhöhe typ. 50 mm) stehen.
3. Aus dem rechten Kanalisationsrohr aufsteigende **Kanalgase** treffen auf die luftdichte Wasseroberfläche im rechten Schenkel, prallen ab und gelangen **nicht** nach oben ins Waschbecken.

---

## Zeitliche Shot- & Kameraregie

| Beat | Zeit / Frames | Kamera & Brennweite | Sichtbare Handlung & Enthüllung | Sounddesign |
| --- | --- | --- | --- | --- |
| **1 · Alltag-Hook** | `0,0–3,0 s` (F1–90) | Ruhige 3/4-Ansicht (`42 mm`) auf Waschbecken & geschwungenen Chrom-Hahn | Wasserstrahl strömt klar ins weiße Porzellanbecken und verschwindet im Chrom-Abfluss. | Natürliches Wasserrauschen & leichtes Plätschern. |
| **2 · Fahrt unters Becken** | `3,0–5,5 s` (F91–165) | Fließende vertikale Kamerafahrt (`42 → 52 mm`) unter die Eichenplatte | Blick senkt sich direkt unter den Waschtisch: der geschwungene Chrom-Siphon und das Wand-Abflussrohr kommen ins Bild. | Gedämpftes Rohrgurgeln, sauberer Übergang. |
| **3 · Schnitt-Enthüllung** | `5,5–8,2 s` (F166–246) | Kontrollierter Push-In (`52 → 68 mm`) auf den U-Bogen | Die vordere Rohrhälfte des Siphons gleitet/schneidet sauber auf (echte Wandstärke sichtbar!) → das **eingeschlossene Sperrwasser** beruhigt sich im Bogen mit feiner Wellenbewegung. | Ruhiges Auslaufen, letzter Tropfen. |
| **4 · Gasbarriere (Aha)** | `8,2–11,6 s` (F247–348) | **Stehende Makro-Kamera (`72 mm`, `f/4.5`)** auf rechten Schenkel & Sperrwasser | Dezente, halbtransparente oliv-gelbliche **Kanalgas-Schwaden** (prozedurale Strömungspartikel) steigen aus dem Wandrohr hoch, treffen auf den Wasserspiegel und wirbeln abprallend zurück. | Ganz subtiles tiefes Kanal-Brummen rechts, das an der Sperre stoppt. |
| **5 · Ruhiger Abschluss** | `11,6–13,5 s` (F349–405) | Sanfter Pull-Back (`56 mm`) | Klarer Überblick: Waschbecken oben, luftdichter Wasserverschluss im Bogen, blockiertes Gas rechts — selbsterklärend ohne ein einziges Diagramm. | Stille Raum-Atmosphäre. |

---

## 6 Pflicht-Keyframes (`1080×1920`, Cycles Metal GPU)
1. `kf01_sink_water.png` (F35) — Helles Bad, Chrom-Hahn & fließender Wasserstrahl ins Porzellanbecken
2. `kf02_under_vanity.png` (F140) — Kamerafahrt unter die Eichenplatte zum geschlossenen Chrom-Siphon
3. `kf03_cutaway_open.png` (F195) — Animierter Rohrschnitt öffnet die vordere Wand des U-Bogens
4. `kf04_water_seal.png` (F235) — Klares Sperrwasser füllt den tiefen U-Bogen vollständig aus
5. `kf05_gas_blocked.png` (F305) — Makro: Kanalgas-Schwaden prallen an der rechten Wasseroberfläche ab
6. `kf06_payoff.png` (F385) — Ruhige Gesamtansicht des luftdichten Wasserverschlusses unter dem Becken
