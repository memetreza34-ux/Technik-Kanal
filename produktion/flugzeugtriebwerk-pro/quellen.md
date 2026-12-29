# Quellen & Asset-Lizenzen – „Wie funktioniert ein Flugzeugtriebwerk?“

## Fachliche Quellen (Turbofan-Physik)
1. **NASA Glenn Research Center – Beginner's Guide to Propulsion: Turbofan Engine**
   - URL: https://www.grc.nasa.gov/www/k-12/airplane/aturbf.html
   - Belegt: Aufbau (Fan, Bypass-Kanal, Verdichter, Brennkammer, Turbine, Düse), Bypass-Verhältnis $\text{BPR} = \dot{m}_f / \dot{m}_c$, Schubgleichung und hohe Antriebseffizienz durch große Luftmasse mit moderater Geschwindigkeitszunahme.
2. **NASA Glenn Research Center – Turbofan Thrust & Propulsion Efficiency**
   - URL: https://www.grc.nasa.gov/www/k-12/airplane/turbfan.html
   - Belegt: Bei modernen High-Bypass-Verkehrstriebwerken (z. B. BPR 9:1 bis 12:1) stammen rund 75–85 % des Gesamtschubs aus dem kalten Fan-Nebenstrom und nur ~15–25 % aus dem heißen Kernstrahl.
3. **MTU Aero Engines / AEROREPORT – Turbofan & Verdichterverhältnis**
   - URL: https://www.aeroreport.de/
   - Belegt: Druckverhältnisse moderner Hochdruckverdichter von ~35:1 bis >45:1, Verdichteraustrittstemperaturen >500 °C, Brennkammer-Flammtemperaturen ~1800–2000 °C sowie konzentrische Mehrwellen-Architektur (Niederdruck- und Hochdruckwelle).

## 3D-Assets, HDRIs & PBR-Texturen (alle kommerziell nutzbar)
1. **Commercial Airliner `A350_nologo.glb`**
   - Quelle: https://github.com/amvlab/aircraft-models
   - Urheber: `amvlab`
   - Lizenz: **Creative Commons Attribution 4.0 International (CC BY 4.0)** — https://creativecommons.org/licenses/by/4.0/
   - Änderungshinweis: Importiert in Blender 5.2, erweitert um Cycles-PBR-Materialien, Positionslichter und animierte Startbahn-/Steigflug-Choreografie.
2. **HDRIs (`alkantstrand_sunrise_2k.hdr`, `aircraft_workshop_01_2k.hdr`)**
   - Quelle: https://polyhaven.com/
   - Lizenz: **CC0 1.0 Universal (Public Domain)**
3. **2K PBR-Texturen (`asphalt_04`, `metal_plate`, `brushed_concrete_03`)**
   - Quelle: https://polyhaven.com/
   - Lizenz: **CC0 1.0 Universal (Public Domain)**
4. **3D-Vordergrund-Prop (`flood_lights_2k.gltf`)**
   - Quelle: https://polyhaven.com/a/flood_lights
   - Lizenz: **CC0 1.0 Universal (Public Domain)**
5. **Turbofan-Schnittmodell (Fan, Verdichter, Brennkammer, Turbine, konzentrische Wellen, Luftströmungen)**
   - Eigenentwicklung in Blender Python (100 % codebasiert, persistente `.blend`-Datei).
