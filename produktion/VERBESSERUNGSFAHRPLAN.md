# Verbesserungsfahrplan & 3 neue Bewegungskonzepte (Phase 01)

> **Stand:** 26.12.2026 · Branch: `feat/wisonaut-quality-upgrade`
> **Status:** Reine Planungs- und Analysephase. **Noch keine neuen Animationen gerendert**, **keine** bestehenden Regeln ohne Freigabe überschrieben, **keine** vollständige Videoproduktion gestartet.

---

## 1. Neuer 6-Stufen-Qualitätsprozess (Schluss mit „Tests grün = Video gut“)

Ab sofort bewerten wir jede Produktion **getrennt** auf sechs Dimensionen — vor allem **vor** dem teuren Vollrender:

| # | Gate | Wann prüfen? | Was genau wird geprüft? | Darf weiter bei Fail? |
| --- | --- | --- | --- | --- |
| **1** | **Technisch funktionierend** | Nach Code-Änderung | Skript läuft fehlerfrei, `npm run check`, `geometry_qa.py`, keine fehlenden Frames. | Nein (Fix zuerst). |
| **2** | **Fachlich korrekt** | Nach Skript & Blockout | Stimmen Richtung, Hebel, Kräfte, Kontaktflächen, Reihenfolge und Zahlen? | Nein. |
| **3** | **Professionell gestaltet** | **Vor Vollrender (5–8 Stills)** | Echte Profil-Geometrie (keine Box-Platzhalter!), stimmige Farben, klares Licht, Smartphone-Lesbarkeit. | Nein — erst umbauen. |
| **4** | **Flüssig animiert** | **Low-Res-Playblast / Draft (540×960, 15 fps)** | Easing, Anticipation/Settle, gekoppelte Bewegung, keine Sprünge/Kollisionen. | Nein. |
| **5** | **Spannend inszeniert** | Rohschnitt-Sichtung | Packen die ersten 2 s? Gibt es einen echten Enthüllungs- & Aha-Moment? Kein Dauer-HUD? | Nein. |
| **6** | **Verständlich erklärt** | **Stumm-Test + Ton-Test** | Versteht man das Prinzip **ohne Ton** allein aus dem Bild? Passt die Stimme sekundengenau? | Erst danach Final-Render! |

**Wichtige Zeitersparnis:** Kein 12-Minuten-Cycles-Vollrender mehr, bevor **Gate 3 (Stills)** und **Gate 4 (schneller Playblast)** ausdrücklich bestanden sind!

---

## 2. Priorisierter Umsetzungsplan (ohne Bibliotheken-Wildwuchs)

*Wir installieren **keine** neuen Pakete, bevor ihr konkreter Nutzen in einer Szene nachgewiesen ist (bereits installiert: Blender 5.2 LTS inkl. Geometry Nodes & Grease Pencil, Three.js `0.180`, R3F `9.3`, Remotion `4.0`, Manim, `sound_library.py`, `ffmpeg`).*

1. **Sofort nutzbare Architektur (0 Installationen):**
   - **Geometrie-Baukasten ausbauen:** Wiederverwendbare 2D-Profil-Extrusionshelfer (`extrude_profile_2d`) für Haken, Klinken, Nocken, C-Schalen und Euro-Profilzylinder.
   - **Schneller Stilisierungs-Pfad:** Ein sauberer **NPR-/Toon-/Grease-Pencil-Look** in Blender EEVEE für schnelle, originelle Alltagswelten (statt immer nur dunkles Studio oder langsames Cycles).
   - **Remotion als Regie-Zentrale:** Schnelle Three.js/GLSL-Szenen (Renderzeit ~6 s!) direkt mit Blender-Schnittmodellen per **Match-Cut** verknüpfen.
2. **Erst wenn eine konkrete Szene es erfordert (optional evaluieren):**
   - `pmndrs/react-three-rapier` — *nur* falls echte 3D-Kollisions-/Kettenphysik im Browser gebraucht wird.
   - `motion-canvas` — *nur* für stark vektorlastige Erklärsequenzen, falls Remotion-SVG/Manim nicht ausreicht.

---

## 3. Drei konkrete Konzepte für visuell völlig neue Bewegungsproben

*(Jeweils 8–12 Sekunden, 100 % Code, 0 KI-Assets, 0 Credits, noch **nicht** gerendert! Jedes Konzept nutzt eine bewusst andere visuelle Welt und andere Code-Pipeline als unsere bisherigen Versuche.)*

### Konzept 1 — **„SPERRKLINKE.“** *(Fahrrad-Freilauf — stilisierte 3D-Diorama-Werkstatt mit Grease-Pencil-Konturen)*
- **Engine:** Blender 5.2 EEVEE + **NPR/Toon-Shader + dezente Grease-Pencil-Kanten** + echte extrudierte `bmesh`-Zahnprofile (120 mm Makro-Präzision!).
- **Farbwelt:** Warmes Werkstatt-Sandbeige, tiefes Waldgrün (Rahmen/Nabe), gebürstetes Messing (Sperrklinken) + Korallrot-Akzent für Kraftpfeil.
- **Unterschied zu bisher:** Weg vom sterilen dunklen CAD-Raum — lebendiger, illustrativer **„Miniatur-Handbuch-Look“**, der **5× schneller rendert** als Cycles und sofort als eigenständige Wisonaut-Handschrift erkennbar ist.
- **Story (10 s):**
  - `0–2 s` *(Hook)*: Hinterrad rollt ruhig rückwärts — **klares, rhythmisches Klack-Klack-Klack**. Frage im Bild: *„Warum greift sie nur in eine Richtung?“*
  - `2–5 s` *(Enthüllung)*: Naben-Mantel gleitet axial weg → **3 echte, gekrümmte Sperrklinken auf Blattfedern** werden sichtbar, die über das Sägezahn-Profil rattern.
  - `5–8 s` *(Kontrast / Aha)*: Drehrichtung kehrt um → Klinken **keilen sich schlagartig in die steile Zahnflanke** (kurzer Feder-Bounce + knackiges *Klonk*!).
  - `8–10 s` *(Payoff)*: Rückzug auf das komplette Rad, das sofort nach vorn beschleunigt.
- **Warum kein Dauer-HUD?** Nur ein einziger dynamischer Richtungspfeil (rot = blockiert, grün = frei), sonst reine Mechanik!

### Konzept 2 — **„LICHT-GITTER.“** *(Wie ein LCD-Pixel ohne bunte Lampe einfach Schwarz erzeugt — Three.js + Custom GLSL + 3D-Kamerafahrt)*
- **Engine:** **Three.js + React Three Fiber + Custom-GLSL-Polarisationsshader + Remotion** (Renderzeit ~10–15 s für volle `1080×1920`!).
- **Farbwelt:** Architektonisches Hellgrau/Graphit, reines warmweißes Lichtband und **tiefschwarzer Blockier-Effekt** — kein billiges Neon.
- **Unterschied zu bisher:** Kein flaches 2D-Diagramm wie bei `Doppler3D`, sondern eine **echte räumliche 3D-Schicht-Explosion** mit fliegender Kamera *durch* die Lichtwelle hindurch!
- **Story (10 s):**
  - `0–2 s` *(Hook)*: Ein weißer Lichtstrahl trifft auf zwei durchsichtige Glasplatten → sobald die hintere Platte sich um **90° dreht**, wird es **schlagartig pechschwarz**.
  - `2–5 s` *(Enthüllung)*: Die Kamera schwenkt seitlich in 3D → man sieht echte **3D-Sinuswellen in allen Richtungen** schwingen; das erste Polarisationsgitter schneidet sie sauber auf **eine** Ebene zu.
  - `5–8 s` *(Aha)*: Zwischen die beiden Gitter schiebt sich eine **verdrehte Flüssigkristall-Schicht** — sie *dreht* die Welle elegant um 90°, sodass sie plötzlich **doch durch das zweite Gitter schlüpft**!
  - `8–10 s` *(Payoff)*: Spannung an → Kristalle richten sich gerade aus → Licht wird wieder blockiert. *Ein Pixel ist ein elektrischer Lichtschalter.*

### Konzept 3 — **„GERUCHSVERSCHLUSS.“** *(Warum es im Bad nicht stinkt — Hybrid aus echtem Blender-Schnitt + prozeduraler Wasser-/Gas-Physik)*
- **Engine:** **Blender 5.2 (realer transparenter Bogen-Siphon im hellen Tageslicht-Bad, echte Glas-/Keramik-Kurven)** + **Geometry-Nodes-Flüssigkeitswellen** + feine **GLSL/Manim-Gasströmung**.
- **Farbwelt:** Helles, freundliches Tageslicht-Badezimmer (matte weiße Fliesen, gebürstetes Chrom, klares Wasserblau, dezentes olivgrünes Warngas *nur* hinter der Wassersperre).
- **Unterschied zu bisher:** Zeigt **Alltagsumgebung + unterirdisches Schnittmodell gleichzeitig** (inspiriert vom Prinzip hinter `@1hidden_by_design`, aber komplett eigene deutsche Bad-Szene & 100 % Code).
- **Story (10 s):**
  - `0–2 s` *(Hook)*: Waschbecken läuft leer → Schnitt fährt direkt in den Schrank darunter: *„Warum stinkt die Wohnung nicht, obwohl dieses Rohr offen zur Kanalisation ist?“*
  - `2–5 s` *(Enthüllung)*: Kamera folgt dem Wasserbogen → das Rohr bleibt **am tiefsten Punkt randvoll mit Wasser stehen**.
  - `5–8 s` *(Kontrast / Aha)*: Von rechts steigen dezente Kanalgas-Schwaden auf → sie **prallen sichtbar an der Wasserwand ab**. Dann kurzer *Negativ-Test*: Wasser verdunstet (Zeitraffer) → Gas strömt sofort durch!
  - `8–10 s` *(Payoff)*: Kurzer Wasserstoß aus dem Hahn füllt die Sperre sofort wieder — dicht.

---

## 4. Nächster Schritt (wartet auf Freigabe)

1. Arman wählt **1–2 der drei Konzepte** (Empfehlung: **Konzept 1 *Sperrklinke*** als Test für den neuen stilisierten 3D-Look + **Konzept 2 *Licht-Gitter*** als superschnellen räumlichen Three.js/GLSL-Test).
2. Erst nach Freigabe erstellen wir dafür **Gate 3 (Stills)** + **Gate 4 (kurzen Playblast)** — noch **keine** vollständige Videoproduktion und **kein** teurer Cycles-Vollrender!
