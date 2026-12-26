# Animationsregie V2 – Flexibles Regiesystem für Wisonaut (100 % Code)

> **Stand:** 26.12.2026 · Branch: `feat/wisonaut-quality-upgrade`
> **Grundregel:** *Jede Kamera- und Objektbewegung braucht einen erzählerischen oder erklärenden Zweck.* Keine feste Einheitswelt, keine Dauer-HUDs, keine KI-Bilder oder KI-Videos, **0 Credits**.

---

## 1. Die 5-Beat-Dramaturgie für moderne Erklär-Shorts

Statt einer linearen Produktdemo folgt jedes neue Video einer dynamischen Spannungskurve:

1. **Hook / Paradox (0–2,5 s):** Vertrauter Alltag oder überraschendes Bild (*„Warum hält ein winziger Metallhaken 50 kg?“*). **Sofort in Bewegung ab Frame 1.** Kein Logo, kein langes Einblenden.
2. **Enthüllung / Cutaway (2,5–10 s):** Die Hülle öffnet sich gezielt (animierte Schnittmaske, Gleit-Schale, Röntgen-Transparenz). Die Kamera fährt *in* den Kontext hinein — der Zuschauer verliert nie die Orientierung.
3. **Mechanismus im Kontrast (10–35 s):** Zeige **immer Ursache + Vergleich**: *Falsch vs. Richtig*, *Gesperrt vs. Frei*, *Zu langsam vs. Zu schnell*, *Mit Trick vs. Ohne Trick*.
4. **Unsichtbare Ebene (bei Bedarf):** Strom, Druck, Magnetfeld, Schall oder Kraftfluss werden **direkt im Objekt** sichtbar (GLSL-Shader, Geometry-Nodes-Röhren, Vektorlinien) — keine abgetrennte PowerPoint-Grafik.
5. **Aha-Payoff (letzte 5–10 s):** Rückkehr zur Alltagsebene oder plötzliche Auflösung in Echtzeit, **mit genau dem sichtbaren Effekt**, den der Zuschauer am Anfang rätselhaft fand.

---

## 2. Kameraregie: Wann welche Bewegung?

| Erzählzweck | Kameramittel | Code-Umsetzung |
| --- | --- | --- |
| **Raum & Maßstab zeigen** | Ruhige Establishing-Fahrt (max. 2–3 s) | `cam.location` mit `ease_in_out` entlang kurzer Parabel, leichtes Parallax. |
| **Aufmerksamkeit umlenken** | **Focus Pull** + sanfte Neigung | `dof.focus_distance` synchron zur Schärfeverschiebung zwischen Vorder- und Hintergrund. |
| **Mechanismus beweisen** | **Stehende Makro-Kamera** | Bewusst *keine* Kamerafahrt! Wenn sich kleine Bauteile schnell bewegen, muss die Kamera ruhig stehen. |
| **Ebene wechseln (Außen ↔ Innen)** | **Match-Cut** oder **Axial-Durchflug** | Identische Bauteil-Silhouette am Schnittpunkt zwischen Blender-Cutaway und Three.js/Manim-Ebene. |
| **Spannung / Aufprall** | Kurze Beschleunigung + Mikro-Dämpfung | `spring()` mit kleinem *Overshoot* beim Einrasten (z. B. Sperrklinke, Schalter, Keil). |

**Anti-Muster (künftig verboten):**
- Dauer-Orbits um statische Objekte.
- Permanenter Zoom über 10 Sekunden ohne neuen Informationsgewinn.
- Kameradrehungen, die dem Zuschauer die Links-/Rechts-Orientierung rauben.

---

## 3. Modellierungs- & Stil-Werkzeugkasten (100 % Code, nach Bedarf wählbar)

| Stilrichtung | Beste Code-Pipeline | Wann einsetzen? |
| --- | --- | --- |
| **Präzises 3D-Schnittmodell** | Blender 5.2 `bmesh` (echte 2D-Extrusionsprofile!) oder `Build123d` | Mechanik, Schlösser, Ventile, Getriebe, Werkzeuge, Haushaltsgeräte. |
| **Stilisierte Miniatur-/Diorama-Welt** | Blender EEVEE + **Grease Pencil / Toon-Shader** + reduzierte 3-Farben-Palette | Infrastruktur, Gebäude, Stadt, Verkehr, „Hidden By Design“-Schnitte — **rendert 5–10× schneller als Cycles!** |
| **Physik- & Feldvisualisierung** | **Three.js + React Three Fiber + Custom GLSL / TSL** (über Remotion) | Wellen, Felder, Optik, Akustik, Funk, Strömungen, Temperaturprofile. |
| **Animierte Vektorillustration** | **Motion Canvas** (oder **Manim** für Formeln/Diagramme) | Kompakte Funktionsprinzipien, visuelle Metaphern, Übergangskarten (2–5 s). |
| **2D/3D-Hybrid** | Blender-Render (Cutaway) + transparente Remotion/Manim-Ebene | Wenn sowohl körperliche Mechanik als auch unsichtbare Kräfte gleichzeitig lesbar sein müssen. |
| **Physiksimulation** | `react-three-rapier` / Blender Rigid Body (gebacken) | Kipp-, Fall-, Kollisions- und Federketten, bei denen man „Gewicht“ spüren soll. |

---

## 4. Reduziertes Overlay- & Typo-Prinzip

- **Titelkarte:** Nur im Einstieg (0–2,4 s) — danach komplett weg.
- **Dauerhafte HUD-Karten / Balken / Dashboards:** **Nein**, außer eine Zahl verändert sich *gerade live als Kernbeweis*.
- **Untertitel:** Maximal **1 Zeile**, ruhige Position, genau **ein** Akzentwort.
- **Bauteil-Hinweise:** Kurze Pfeil-/Punkt-Markierung direkt am bewegten Teil (1–2 Wörter), erscheint nur solange das Teil erklärt wird.

---

## 5. Sounddesign als Qualitäts-Multiplikator

Jeder sichtbaren mechanischen Aktion wird ein passender, lokaler Sound (`sound_library.py` / synthetische WebAudio-/Python-Wellenformen) zugeordnet:
- **Vorbereitung (*Anticipation*):** subtiles Spannungs-/Federziehen.
- **Ereignis (*Impact*):** knackiges metallisches Einrasten, Druckzischen, Relais-Klick.
- **Übergang:** nur gezielter Luftimpuls bei *großem* Maßstabssprung — **keine** Whooshes bei jedem kleinen Schnitt.
- **Stimm-Raum:** `sidechaincompress`-Ducking, damit die deutsche Erklärung auf Smartphone-Lautsprechern glasklar bleibt.

---

## 6. Verbindliche Regel für echte Profil-Geometrie

Keine abgerundeten Würfel mehr für charakteristische Hauptbauteile:
- Zahnräder → mathematische Konturpunkte (`involute` / saubere Profil-Extrusion).
- Reißverschlusszähne → echtes **Haken-und-Mulde-2D-Profil** mit `bmesh`/Extrusion.
- Schlösser, Ventile, Gehäuse → **echte Querschnitts-Profile** mit realer Wandstärke und Fasen.
- Federn, Drähte, Kabel → **Helix-Kurven / Bevel-Curves**.
- Schläuche, Luftströme, Bänder → **Curve-Modifier / Geometry Nodes**.
