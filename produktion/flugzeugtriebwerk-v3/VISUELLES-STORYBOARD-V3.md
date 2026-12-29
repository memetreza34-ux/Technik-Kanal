# Visuelles Storyboard V3 – „Wie funktioniert ein Flugzeugtriebwerk?“

> **Grundlage:** Bestehende, fachlich geprüfte V2-Sprecheraufnahme (`produktion/flugzeugtriebwerk-v2/audio/voiceover.wav`, `92,95 s`, `259` Wörter, kontinuierliche Verbrennung). **Keine** Änderung der Stimme.
> **Leitprinzip:** Jede Aussage erhält die **visuell wirkungsvollste Darstellung** (Remotion Editorial Motion Design, vertikales 9:16-3D mit Geometry Nodes, isolierte prozedurale Shader-Schnittmodelle oder 2D/3D-Hybride) – **kein** eintöniger dunkelblauer Dauer-Hintergrund und **keine** wiederholten Seitenansichten.

---

## Übersicht der 8 gestalterisch eigenständigen Szenen

### Szene 1 · `0,00 – 9,55 s` · Hook & Überraschender Kontrast
- **Sprechertext:** *„Ein einziges Flugzeugtriebwerk erzeugt mehr Kraft als hundert Sportwagen zusammen. Doch fast niemand weiß: Der heiße Feuerstrahl hinten liefert nur einen winzigen Teil davon.“*
- **Was der Zuschauer sieht:** Eine **helle, editorial-gestaltete Grafikwelt** (Warm-Ivory `#F5F3EE` mit Tief-Anthrazit `#111827`, Kobalt-Cyan `#0284C7` und Signal-Orange `#EA580C`). Ein präzises Vektor-Raster aus **100 stilisierten Sportwagen-Silhouetten** verdichtet sich dynamisch in **eine einzige Triebwerks-Silhouette** (`1 TRIEBWERK = 100 SPORTWAGEN`). Bei `6,20 s` teilt sich ein vertikaler Schub-Balken drastisch auf: nur ein schmaler orangefarbener Streifen (`~20 % HEISSER STRAHL`) bleibt übrig, während **80 % als großes Fragezeichen-Feld** offenbleiben.
- **Warum diese Darstellung:** Ein 3D-Flughafen erklärt „100 Sportwagen“ und „nur 20 %“ nicht. Ein starkes Editorial-Motion-Design macht den Größenvergleich und das Rätsel in Sekundenbruchteilen begreifbar.
- **Erklärende Bewegung:** Kaskadierendes Einrasten der 100 Silhouetten → elastischer Morph in die Triebwerks-Kontur → schlagartiges Zusammenschrumpfen des Feuerstrahl-Anteils auf 20 %.
- **Technik:** **Remotion Editorial Motion Design** (React + SVG + `spring()`-Physik + klares Grafikraster). *(Designbild 1)*
- **9:16-Komposition:** Volle Nutzung der vertikalen Höhe (Typografie-Header oben, 10×10-Matrix in der Mitte, 80/20-Balken unten).
- **Übergang:** Die 2D-Triebwerks-Kontur zoomt nach vorn und morpht per Match-Cut nahtlos in das echte 3D-Triebwerk.

---

### Szene 2 · `9,55 – 16,70 s` · Die Frage & Der gigantische Fan
- **Sprechertext:** *„Wie genau bewegt so eine Metallröhre ein dreihundert Tonnen schweres Flugzeug durch die Luft? Alles beginnt ganz vorne am gigantischen Fan.“*
- **Was der Zuschauer sieht:** **Helle, architektonische Studio-Bühne** (Alabaster-Hellgrau `#E8ECF2` mit sanften weichen Schatten). Eine schlanke halbtransparente A350-Kontur (`300 t`) zieht kurz durchs obere Drittel, während die Kamera direkt in den polierten Einlauf des riesigen 22-Blatt-Titan-Fans gleitet.
- **Warum diese Darstellung:** Starker Hell-Kontrast, sofortiger Maßstab (`300 t` vs. Metallröhre) und direkter Übergang zum ersten mechanischen Akteur (Fan).
- **Erklärende Bewegung:** Beschleunigende Rotation der 22 geschwungenen Fanblätter; die weiße Spinner-Spirale zieht das Auge ins Zentrum.
- **Technik:** **Blender Cycles (Metal GPU)** auf heller Architektur-Bühne.
- **9:16-Komposition:** Fan füllt 85 % der Bildbreite im Zentrum; klare Luft-Einzugslinien ziehen von oben/vorn in den Einlauf.
- **Übergang:** Kamera kippt dynamisch in die **vertikale 9:16-Schnittachse** – das Triebwerk richtet sich **von oben nach unten** (Einlauf oben, Austritt unten) aus!

---

### Szene 3 · `16,70 – 34,95 s` · Ansaugen & Das 90/10-Nebenstrom-Geheimnis
- **Sprechertext:** *„Seine geschwungenen Schaufeln saugen jede Sekunde über eine Tonne Luft an und teilen sie sofort in zwei Ströme. Der überraschende Trick moderner Turbofan-Triebwerke: Bis zu neunzig Prozent der Luft fliegen gar nicht durch das Feuer, sondern kalt außen am Kern vorbei. Genau dieser riesige kalte Luftstrom liefert rund achtzig Prozent des gesamten Schubs.“*
- **Was der Zuschauer sieht:** Das **geschnittene 3D-Turbofan-Triebwerk steht VERTIKAL (leicht diagonal gekippt)** über die gesamte 9:16-Höhe auf einer **hellen Architektur-Bühne**! Von oben strömen **elegante, verjüngte Geometry-Nodes-Strömungskurven** (glänzendes Eisblau/Cyan, keine geraden Zylinder!) in den Fan und **teilen sich physisch sichtbar** an der Splitter-Lippe: **9 breite kalte Strömungsbänder** schmiegen sich aerodynamisch *außen* am dunklen Kern vorbei, während nur **1 schmaler Strom** in die Mitte eintritt. Rechts neben dem Triebwerk baut Remotion synchron das gestochen scharfe **90 % / 10 %**- und **~80 % SCHUB**-Diagramm auf.
- **Warum diese Darstellung:** Durch die **vertikale Orientierung** nutzt das Triebwerk endlich 100 % des Smartphone-Hochformats! Man sieht den gesamten Weg von Einlauf (oben) bis Austritt (unten) ohne tote Flächen.
- **Erklärende Bewegung:** Kurven-getrimmte (`Trim Curve`) Geometry-Nodes-Strömungen fließen kontinuierlich von oben nach unten und biegen sich physisch um die Splitter-Kante herum.
- **Technik:** **Blender Cycles + Geometry Nodes (`Curve to Mesh` + `Spline Factor` + Velocity-Farbverlauf) + Remotion 2D-Infografik-Overlay**. *(Designbild 2)*
- **9:16-Komposition:** Triebwerksachse vertikal-diagonal (`-12°`), links/mittig 3D-Schnittmodell, oben/rechts saubere Daten-Anker.
- **Übergang:** Das äußere Gehäuse fährt nach außen weg, die Kamera taucht vertikal in den schmalen **Verdichter-Kern** ab.

---

### Szene 4 · `34,95 – 49,45 s` · Isolierte Verdichtung (Echte Volumen-Schrumpfung)
- **Sprechertext:** *„Die restlichen zehn Prozent gelangen in den schmalen Kern, direkt in den Verdichter. Dutzende Reihen winziger Schaufeln pressen die Luft immer enger zusammen, bis der Druck auf das Vierzigfache steigt und sich die Luft allein durch die Kompression auf über fünfhundert Grad erhitzt.“*
- **Was der Zuschauer sieht:** **Isoliertes Verdichter-Schnittmodul** auf ruhigem tief-graphitgrauem Studio-Hintergrund (gezielter Hell→Dunkel-Wechsel für Hitze-Kontrast!). Ein transparenter Glas-Querschnitt zeigt die 7 sich konisch verengenden Rotor-/Statorstufen. Ein **physikalisch an die Stufengeometrie gekoppeltes Luftpaket** wird beim Durchgang von Stufe 1→7 **geometrisch sichtbar zusammengedrückt** (Querschnittsfläche schrumpft auf ~1/10, Partikeldichte vervielfacht sich, Temperaturfarbe wechselt über einen glatten Shader-Verlauf von **Eisblau 20 °C → Türkis → Bernstein → Glut-Orange 550 °C**). Parallel zeichnet **Remotion** eine echte **nicht-lineare adiabatische Druck-/Temperaturkurve**, deren Marker exakt der Position des Luftpakets durch die 7 Stufen folgt!
- **Warum diese Darstellung:** Kein lineares Zählen und keine abstrakten schwebenden Kugeln – der Zuschauer sieht die **tatsächliche geometrische Verengung** als Ursache für Druck (`40×`) und Temperatur (`>500 °C`).
- **Erklärende Bewegung:** Stufenweise Kompression + Synchron-Marker auf der physikalischen Kurve.
- **Technik:** **Blender Cycles (isoliertes Schnittmodul + echter Hohlraum-Querschnitt) + Remotion SVG-Kurvendiagramm**.
- **9:16-Komposition:** Vertikaler Fluss von oben (weite Stufe 1, blau) nach unten (enge Stufe 7, glut-orange) + Kurve an der linken/rechten Flanke.
- **Übergang:** Die Kamera folgt dem auf >500 °C verdichteten Luftstrom direkt in die angrenzende Ringbrennkammer.

---

### Szene 5 · `49,45 – 61,80 s` · Kontinuierliche Verbrennung (Prozeduraler Noise-/Blackbody-Shader)
- **Sprechertext:** *„Jetzt spritzen Düsen fein zerstäubtes Kerosin hinein. In der Brennkammer verbrennt das Gemisch kontinuierlich und gleichmäßig. Bei fast zweitausend Grad Celsius dehnt sich das heiße Gas mit enormer Wucht nach hinten aus.“*
- **Was der Zuschauer sieht:** **Dunkles, kontrastreiches Makro-Schnittmodell der Ringbrennkammer** mit echten **dünnwandigen Hohlzylinder-Flammrohren** (perforierte Kühlluft-Bohrungen!), präzisen Messing-Einspritzdüsen und einer **echten, nicht überstrahlten prozeduralen 3D-Noise + Blackbody-Flamme** (weiche, turbulente, halbtransparente Gas-Strömung von **blau-weißem Zündkern → sattem Bernstein → tiefem Orange-Rot**, ohne jegliche Zylinder- oder Kegel-Primitive!).
- **Warum diese Darstellung:** Macht sofort begreifbar, dass hier eine **stetige, kontrollierte Dauerflamme** brennt (kein Explosions-Blinker!) und das Gas sich thermisch ausdehnt und beschleunigt.
- **Erklärende Bewegung:** Kontinuierliche 4D-Noise-Textur-Verschiebung in Strömungsrichtung + sichtbare Beschleunigung der heißen Stromlinien beim Austritt.
- **Technik:** **Blender Cycles (echte Hohlkörper + prozeduraler 3D-Noise/Blackbody-Volumen-/Transparenz-Shader) + Remotion Temperatur-Skala (`~2.000 °C`, kontinuierlich)**. *(Designbild 3)*
- **9:16-Komposition:** Brennkammer-Querschnitt großformatig im Zentrum, Düsen links/oben, beschleunigter Gasaustritt nach rechts/unten.
- **Übergang:** Der heiße Gasstrom schießt direkt auf die erste Turbinenstufe.

---

### Szene 6 · `61,80 – 78,20 s` · Turbine & Der geschlossene Wellen-Kreislauf (2D/3D-Hybrid)
- **Sprechertext:** *„Doch bevor das heiße Gas entweicht, trifft es auf die Turbine. Sie funktioniert wie ein umgekehrtes Windrad: Das vorbeirasende Gas versetzt die Turbinenschaufeln in rasende Drehung. Über lange Stahlwellen im Inneren treiben sie genau den Verdichter und den riesigen Fan ganz vorne an – ein perfekter Kreislauf.“*
- **Was der Zuschauer sieht:** **Isoliertes 3D-Zweiwellen-System** (alle Gehäuse komplett ausgeblendet!): Man sieht ausschließlich die **echte hohle Hochdruck-Außenwelle** (geschnittener Hohlzylinder, Wandstärke klar sichtbar!) rund um die **innere goldene Niederdruck-Welle**, verbunden mit Turbine (unten/rechts), Verdichter (Mitte) und Fan (oben/links). Darüber legt **Remotion** gestochen scharfe **animierte 2D-Vektor-Drehmomentpfeile** (gekrümmte Rotationspfeile um die Wellen + klare beschriftete Energie-Rückführung `TURBINE → WELLE → VERDICHTER & FAN`) – **keine klobigen 3D-Torus-Donuts!**
- **Warum diese Darstellung:** Durch das komplette Ausblenden der Gehäuse und den 2D/3D-Hybrid-Stil versteht selbst ein Laie in 3 Sekunden die konzentrische Zweiwellen-Kopplung.
- **Erklärende Bewegung:** Heißer Gasstrom dreht die Turbine an → Vektor-Energiefluss läuft entgegen der Luftströmung entlang der Wellen zurück → Verdichter & Fan übernehmen die Rotation.
- **Technik:** **2D/3D-Hybrid: Blender Cycles (echte Hohlwelle + isolierte Rotoren auf freigestellter Bühne) + Remotion Vektor-Motion-Design**. *(Designbild 4)*
- **9:16-Komposition:** Diagonale Anordnung der Wellenachse von unten-rechts (Turbine) nach oben-links (Fan) – füllt das gesamte 9:16-Bild!
- **Übergang:** Gehäuse blendet elegant als saubere Kontur wieder ein; Kamera zieht auf die volle Schub-Perspektive auf.

---

### Szene 7 · `78,20 – 92,95 s` · Rückstoßprinzip & Epischer Abschluss
- **Sprechertext:** *„Hinten schießen der heiße Kernstrahl und vor allem der gewaltige kalte Nebenstrom mit hoher Geschwindigkeit hinaus. Nach dem Rückstoßprinzip drückt diese beschleunigte Luftmasse das Flugzeug kraftvoll nach vorn – leise, sparsam und stark genug, um ganze Kontinente zu verbinden.“*
- **Was der Zuschauer sieht:** Erst ein klares **2D/3D-Aktion-Reaktion-Schaubild** (massiver cyanfarbener Nebenstrom + schmaler orangefarbener Kernstrahl schießen nach unten/hinten, während ein eleganter Vektor-Kraftpfeil `ACTIO = REACTIO · SCHUB` nach vorn zieht). Bei `84,5 s` schwenkt das Bild nahtlos in eine **helle, atmosphärische stilisierte Morgen-Himmel-Szene**, in der der A350 sauber im Bildzentrum (ohne aus dem Rand zu fliegen!) diagonal nach oben über eine feine Wolken-/Horizontlinie steigt.
- **Warum diese Darstellung:** Schließt den erzählerischen Kreis vom Einstiegsrätsel (Szene 1) zurück zum fliegenden Flugzeug – mit echtem Aha-Effekt statt abruptem Ende.
- **Erklärende Bewegung:** Beschleunigte Abgasströme → gegenläufiger Vorwärtsimpuls → ruhiger, zentrierter Steigflug.
- **Technik:** **2D/3D-Hybrid (Blender + Remotion)** → **Blender Cycles stilisierter Morgenhimmel**.
- **9:16-Komposition:** A350 bleibt bis `92,95 s` sauber im oberen-mittleren Goldenen Schnitt zentriert.
