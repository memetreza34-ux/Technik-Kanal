# Storyboard & Kameraregie — Konzept A: Fahrrad-Freilauf (3-Klinken-Sperrklinkenfreilauf)

> **Erklärfrage:** *Warum klackert ein Fahrrad beim Rollen, aber nicht beim Treten?*
> **Laufzeit:** `13,5 s` (`405 Frames @ 30 fps`) · **Format:** `9:16` (`1080×1920` Keyframes / `540×960` Playblast)
> **Gewählte Bauart:** Klassischer **3-Klinken-Sperrklinkenfreilauf** mit **36-Zahn-Sägezahnring** (wie in Shimano-/DT-Swiss-Klinkennaben).
> **Visuelle Welt:** Spätnachmittags-Sonne auf warmem Stadt-Radweg (feiner Asphalt, niedriger Beton-/Klinker-Bordstein, warmes Streiflicht), tiefgrüner Fahrrad-Hinterbau (konifizierte Rohre), Aluminium-Speichenrad, polierte Kassette, Messing-Sperrklinken. **Keine permanente HUD, keine Titelkarte, kein Neon.**

---

## Mechanische Funktionsweise (fachlich geprüft)

1. **Rollen (Freilauf, `0,0–9,5 s`):**
   - **Pedale, Kettenblatt, Kette & Freilaufkörper stehen still.**
   - **Hinterrad, Speichen, Nabenkörper & 36-Zahn-Sägezahnring drehen sich vorwärts** (im Uhrzeigersinn von der Antriebsseite gesehen).
   - Die flachen Rampen der 36 Sägezähne drücken die 3 gefederten Messing-Sperrklinken nacheinander nach innen; hinter jeder Zahnkante schnappt die Klinke durch die Blattfeder zurück → **framegenaues, rhythmisches Klack-Klack-Klack**.
2. **Treten (Kraftschluss, `9,5–13,5 s`):**
   - **Kurbel, Kette, Kassette & Freilaufkörper drehen vorwärts** und überholen/treiben den Zahnring.
   - Die steilen Stirnflächen aller 3 Sperrklinken verkeilen sich formschlüssig gegen die steilen Zahnflanken des Rings → **Hinterrad dreht synchron mit, das Klackern verstummt sofort!**

---

## Zeitliche Shot- & Kameraregie

| Beat | Zeit / Frames | Kamera & Brennweite | Sichtbare Handlung & Enthüllung | Sounddesign |
| --- | --- | --- | --- | --- |
| **1 · Alltag-Hook** | `0,0–3,0 s` (F1–90) | Seitliche Mitfahrt (`38 mm`), tief auf Radweg-Höhe, leichtes Parallax | Hinterbau, Kette, stehendes Pedal & schnell drehendes Speichenrad rollen im warmen Sonnenlicht. | Weiches Abrollgeräusch + **sofort hörbares Freilauf-Klackern**. |
| **2 · Annäherung Nabe** | `3,0–5,2 s` (F91–156) | Gezielter Push-In (`38 → 65 mm`) auf Hinterradnabe & Kassette | Kamera fokussiert die Nabe; äußerer Nabenflansch & Kassettenritzel gleiten axial nach rechts weg (Enthüllung!). | Dezenter Luftzug beim Öffnen + lauter werdendes Klackern. |
| **3 · Makro Rollen** | `5,2–9,2 s` (F157–276) | **Stehende Makro-Kamera (`85 mm`, `f/4.0`)** auf den offenen 36-Zahn-Ring | Zeitlupen-Blick auf die **3 gekrümmten Messing-Klinken**: jede Klinke wird von der Zahnrampe eingedrückt und schnappt hörbar zurück. | **Framegenaue metallische Einzel-Klicks** (exakt pro Zahndurchgang!). |
| **4 · Kontrast Treten** | `9,2–11,8 s` (F277–354) | Leichter Schwenk (`72 mm`) mit Blick auf einrastende Klinke + anziehende Kette | Freilaufkörper dreht an → Klinken **verkeilen sich mit kurzem mechanischem Anschlag** im Zahnring; **sofortige Stille beim Klackern**! | Ein einzelnes sattes **Einrast-Klonk**, danach nur noch leises Kettensurren. |
| **5 · Payoff** | `11,8–13,5 s` (F355–405) | Ruhiger Pull-Back (`48 mm`) | Nabe schließt sich nicht künstlich — man sieht gleichzeitig Pedal, Kette und Hinterrad kraftvoll synchron vorwärts drehen. | Sattes, ruhiges Rollen & Kettenlauf. |

---

## 6 Pflicht-Keyframes (`1080×1920`, Cycles Metal GPU)
1. `kf01_establishing.png` (F25) — Fahrrad-Hinterbau auf sonnigem Radweg, stehendes Pedal, drehendes Rad
2. `kf02_hub_approach.png` (F115) — Annäherung an Kassette & Nabe
3. `kf03_cutaway_reveal.png` (F150) — Axiale Freilegung von Kassette & Nabenflansch
4. `kf04_macro_ratchet.png` (F215) — Makro: Klinke wird von Sägezahnrampe eingedrückt (Rollen)
5. `kf05_macro_lock.png` (F305) — Makro: Klinke formschlüssig an steiler Zahnflanke verkeilt (Treten)
6. `kf06_payoff.png` (F385) — Synchrones Treten & Beschleunigen im Gesamtkontext
