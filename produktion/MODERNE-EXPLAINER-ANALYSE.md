# Moderne Short-Form-Explainer-Analyse (Phase 01)

> **Stand:** 26.12.2026 · Branch: `feat/wisonaut-quality-upgrade` · **Keine KI-Videos, keine KI-Bilder, 0 Credits.**
> **Methodik:** Strikte Trennung zwischen **(A) direkt beobachteten Fakten** (aus unseren früheren Browser-Sichtungen, Screenshots & `origin/main`-Momentaufnahmen) und **(B) abgeleiteten Hypothesen / noch nicht bildweise gesichteten Details**.

---

## 1. Übersicht der priorisierten Vorbilder

| Creator | Plattform / Quelle | Verifizierter Sichtungsstand | Erkennbarer Produktionsstil |
| --- | --- | --- | --- |
| **`@so.thats.how`** *(höchste Priorität)* | Instagram / TikTok ([Analyse-Doku](sothatshow-analyse.md)) | **12 Reels direkt im Browser geöffnet**; Plattform-Label **`KI-Inhalte`**, Bio nennt **`Made on @higgsfield.ai`**. | Alltagsgegenstand im Schnitt, weiche filmische Lichtstimmung, reduzierte 3-Farben-Welt, Editorial-Titelkarte mit Akzentpunkt. |
| **`@sparethoughtstudios`** | Instagram (Screenshot von Arman + Website) | Screenshot *„How do the supermarket gates work?“* gesichtet; Website positioniert sich als System für programmierbare / strukturierte Explainer. | Dunkler Alltagsraum (Supermarkt-Kasse), **unsichtbares Feld direkt in die reale Szene gelegt**, hervorgehobenes Schlüsselwort im Untertitel. |
| **`@zekoshows` / `@zekoexplains`** | Instagram / TikTok (Screenshot von Arman) | Screenshot *„How do you fix a cable 4 km under the ocean?“* gesichtet. Original-Video noch nicht durchgängig gesichtet. | Sofort lesbarer Kabel-Querschnitt mit Farbcode + extremer Maßstabsbezug (4 km Ozean → Millimeter-Glasfaser). |
| **`@inside_decoded`** | Instagram (Screenshot von Arman) | Screenshot *„3D RECREATION – …is upside down“* gesichtet. Original-Reel noch nicht bildweise gesichtet. | Helle Studio-Testbühne mit **physisch überraschendem Startbild** (umgedrehtes Auto → Abtrieb). |
| **`@baultro3d`** | Instagram (`origin/main`-Link: `DgqQxKxRrqT`) | Einzelne Frames & Caption zu *Turbine blade cooling* geprüft; Workflow nicht belegt. | Metallisches Schnittmodell, gezielt eingefärbter Kühl-/Luftstrom, minimale Beschriftung mit einem hervorgehobenen Begriff. |
| **`@1hidden_by_design`** | TikTok (`origin/main`-Link: `7700738191388658974`) | Einzelne Frames zu *Where Does the Water Go When Your Street Floods?* geprüft; Workflow nicht belegt. | **Alltagsoberfläche + unterirdischer Schnitt gleichzeitig sichtbar** — sofortiger „Ah, da verschwindet es“-Effekt. |
| **`@mildly.elsewhere`** | TikTok (`origin/main`-Link: `7708420858909314317`) | Einzelne Frames zu *How a Hole by the Sea Becomes a Dry Dock* geprüft; Workflow nicht belegt. | Räumliche Infrastruktur/Baustelle, schrittweiser Aufbau statt statischer Folien. |

*(Weitere Quellen wie **Animagraffs**, **Jared Owen**, **Branch Education**, **Blender Studio**, **Polyfjord** und **3Blue1Brown/Manim** dienen rein als methodische Lernquellen für Geometrie, Rigging, Schnittregie und mathematische Visualisierung.)*

---

## 2. Die 10-Punkte-Musteranalyse moderner Short-Form-Erklärvideos

| Kriterium | Beobachtung bei den Vorbildern *(direkt belegt vs. abgeleitet)* | 100 % codebasiert umsetzbar? |
| --- | --- | --- |
| **1. Erste 2 Sekunden** | *(belegt)* Kein Logo-Intro, kein langsames Einblenden: sofort das vertraute Objekt oder ein paradoxes Bild (*umgedrehtes Auto*, *unter Wasser stehende Straße*, *Kabelbruch im Ozean*). | **Ja** — Frame 1 startet mitten in der Situation mit klarem Motiv und kurzem Titel-Hook. |
| **2. Neugier-Erzeugung** | *(belegt)* Konkrete Alltagsfrage mit Spannungslücke (*„Why faster feels easier?“*, *„How does it not burn your skin?“*). | **Ja** — Hook als 1-Satz-Frage; die Antwort wird nicht vorab im Titel verraten. |
| **3. Kamera & Perspektive** | *(abgeleitet + `baultro3d`/`so.thats.how`)* Ruhige, zielgerichtete Wechsel zwischen Totale (Kontext), Schnitt (Aufbau) und Makro (Funktion). Keine sinnlosen Dauer-Orbits. | **Ja** — kamerafahrtengebundene Beat-Cuts in Blender/Three.js (`bind_camera_cut`, Easing-Kurven). |
| **4. Enthüllung des Mechanismus** | *(belegt)* Der äußere Mantel weicht gezielt zurück (*Dishwasher*, *Coffee Pod*, *Hidden By Design* Straße) — das Objekt bleibt räumlich verankert. | **Ja** — prozedurale Boolean-/Slice-Shader, animierte Cutaway-Masken (Blender & GLSL-Clipping-Planes). |
| **5. Unsichtbare Vorgänge** | *(belegt)* Strom, Funk, Kühlung, Magnetfelder oder Druck werden **direkt im Objekt** als dezente Linien, Partikel oder Farbschichten gezeigt (`sparethoughtstudios`, `baultro3d`). | **Ja** — Custom-GLSL-Shader, Geometry-Nodes-Strömungsröhren, Partikelfelder entlang echter Vektorfelder. |
| **6. Wechsel von Umgebung & Maßstab** | *(belegt bei `zekoshows`, `1hidden_by_design`)* Statt 60 s in derselben Studio-Box zu bleiben, wechseln starke Videos die Ebene (Alltag → Schnitt → Mikro / Schema → zurück in den Alltag). | **Ja** — Szenen-Stitching in Remotion/FFmpeg + Match-Cuts zwischen Blender-Welt und Three.js/Manim-Ebene. |
| **7. Hochwertige Bewegung** | *(belegt)* Klare Beschleunigung/Verzögerung (Anticipation → Action → Settle), kein lineares Roboter-Gleiten, keine gleichzeitig herumzappelnden Teile. | **Ja** — kubische F-Curves, Feder-/Dämpfungsphysik (`spring()`), gekoppelte Kinematik. |
| **8. Beschriftungen** | *(belegt)* Sehr wenige Wörter direkt am Bauteil oder als kompakte 1-Zeilen-Untertitel mit **genau einem** farblich betonten Schlüsselwort. Keine dauerhaften HUD-Karten! | **Ja** — Remotion-Vector-Overlays/Tracking-Labels nur solange sie eine Aussage stützen. |
| **9. Der Aha-Moment** | *(belegt)* Ein einziger, visuell unübersehbarer Beweis (*Schlüssel richtet Stifte auf Scherlinie aus*, *3 Klingen treffen nur die Rückseite*, *Wellen stauen sich vorn*). | **Ja** — Dramaturgie exakt auf *einen* visuellen Höhepunkt pro Short aufbauen. |
| **10. Ton- & Schnitt-Rhythmus** | *(abgeleitet — Original-Audio der meisten Clips nicht vollständig abgehört)* Kausale Mikrosounds (Klick, Zischen, Einrasten, Wasserfluss) verstärken die wahrgenommene Präzision massiv. | **Ja** — `blender-lib/sound_library.py` + lokale synthetische Foley-Ebenen framegenau auf Bewegungen gelegt. |

---

## 3. Moderne programmierbare Short-Form-Ansätze & Open-Source-Ökosystem

1. **Software-artiger Explainer-Workflow (`Spec → Komponenten → Frame-Timing`):**
   - Zunehmend verbreitet bei codebasierten Short-Form-Erklärkanälen mit **Remotion + React Three Fiber + Three.js**: Jede Szene ist eine deterministische Funktion der Framenummer, mit wiederverwendbaren Kamera-, Übergangs- und Physik-Komponenten statt manueller Keyframe-Arbeit.
   - Offizielle/Community-Bausteine: `remotion-dev/template-three`, `pmndrs/react-three-rapier` (echte Rigid-Body-Gelenke & Kontakte), **Three.js Shading Language (TSL)** / GLSL-Shader.
2. **Prozedurale Motion Graphics (`Motion Canvas`):**
   - Generator-basierte Choreografie (`yield*`), sehr flüssige Vektor-Übergänge, Kamera-Zooms und exakte Audio-Synchronisation (Community-Brücke zu Three.js möglich).
3. **Echte 3D-Mechanik & NPR (`Blender 5.2`):**
   - **Geometry Nodes** für prozedurale Ströme, Kabelschichten, Federn, Partikelpfade und animierte Cutaways.
   - **Grease Pencil / Freestyle / Toon-Shader** als echte Option für **stilisierte 2D/3D-Hybrid-Erklärwelten** — hebt sich bewusst von generischen dunklen 3D-Renders ab und rendert **extrem schnell**.
4. **Ehrliche Abgrenzung zu `@so.thats.how`:**
   - Die organischen Fotoreal-Clips von `@so.thats.how` entstehen mit bezahlter KI-Videogenerierung (`Higgsfield AI`). **Mit 100 % Code erreichen wir keine KI-Kino-Oberflächen in 3 Minuten** — aber wir können **sauberere Schnittmodelle, physikalisch korrekte Bewegungen, überraschendere Übergänge und deutlich originellere stilisierte Bildwelten** bauen, die es in dieser Präzision bei KI-Clips gar nicht gibt.
