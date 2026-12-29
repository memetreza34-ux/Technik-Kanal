# Kritische Analyse V1 & Fachlicher Faktencheck – „Wie funktioniert ein Flugzeugtriebwerk?“

## 1. Analyse der abgelehnten V1-Produktion (`produktion/flugzeugtriebwerk-pro/`)

Obwohl das 3D-Schnittmodell in V1 geometrisch und materiell deutlich besser war als frühere Versuche, verfehlte V1 das eigentliche Ziel eines modernen Erklärvideos:

| Problem in V1 | Konkrete Ursache im Video | Lösung in V2 (`flugzeugtriebwerk-v2/`) |
|---|---|---|
| **Zu lange Flughafenaufnahmen** | 14,25 s am Stück nur A350-Rollbahn + statischer Push-in, während der Text bereits „100 Sportwagen“ und „heißer Feuerstrahl = winziger Teil“ nennt | Kurzer, dynamischer Einstieg (0–10 s) mit stilisierter A350-Silhouette, sofortigem visuellen Schub-Vergleich („80 % kalt vs. 20 % heiß“) und fließendem Übergang ins Triebwerk |
| **Unmotivierter Wechsel zur Werkhalle** | Plötzlicher harter Schnitt vom Sonnenaufgang-Flughafen in eine ablenkende Werkhalle (`aircraft_workshop_01`) mit Leitern, Fenstern und gelbem Gestell | Kein Werkhallen-Ballast! Stattdessen eine **stilisierte, dunkle Wisonaut-Erklärbühne** (tiefes Nachtblau/Schiefer mit präzisem Rim-Light), auf der das Triebwerk und die Physik 100 % im Fokus stehen |
| **Unzureichende Nebenstrom-Darstellung** | Zu dünne, kaum sichtbare Cyan-Kapseln; die 90-%-vs.-10-%-Teilung war im Bild nicht unmittelbar ablesbar | **Dichte, leuchtend cyanfarbene 3D-Luftpartikel-Ströme** werden sichtbar angesaugt und teilen sich hinter dem Fan drastisch auf: **9 dicke kalte Ströme außen vorbei** (durchsichtiges Kerngehäuse!) vs. **1 schmaler Kernstrom innen** + animierte 90/10- & 80/20-Grafik |
| **Fehlende sichtbare Luftverdichtung** | Im Verdichter-Makro sah man nur drehende Schaufeln, aber keine sichtbar zusammengedrückte oder sich erwärmende Luft | Isolierter Verdichter mit transparentem Gehäuse: **Partikelpakete rücken von Stufe zu Stufe sichtbar 5× enger zusammen** und wechseln ihre Farbe kontinuierlich von **Cyan (20 °C) → Gelb → Orange (>500 °C)** + synchronisierte Live-Druck-/Temperaturanzeige (`1× → 40×`) |
| **Unverständliche Verbrennungsdarstellung** | 3 starre, überstrahlte weiße/rosa Torus-Ringe ohne sichtbaren Kerosin-Nebel oder kontinuierlichen Gasstrom | **12 Messing-Einspritzdüsen** sprühen sichtbare goldene Kerosin-Nebelkegel in das transparente Flammrohr; ein **kontinuierlicher, gleichmäßig fließender orange-gelber Plasmastrom** dehnt sich stetig nach hinten aus (keine blinkenden Explosionen!) |
| **Fehlende klare Energieübertragung über Wellen** | Die konzentrischen Wellen lagen halb verdeckt im Gehäuse; die Rückkopplung Turbine → Verdichter/Fan war im weiten Bild kaum erkennbar | **Röntgen-Modus (Gehäuse wird auf 12 % Transparenz ausgeblendet!)**: Heißes Gas treibt die glühende Turbine an, und **leuchtend goldene Drehmoment-Ringe + Richtungspfeile** laufen unübersehbar **vorwärts über beide Stahlwellen** bis in Verdichter & Fan (die dabei golden aufleuchten!) |
| **Wiederholte Triebwerksansichten** | S3 und S6 zeigten nahezu dieselbe seitliche Totalperspektive | 14 klar getrennte visuelle Zustände & Perspektiven (Silhouette → Fan-Front → Schnitt-Teilung → Verdichter-Isolation → Brennkammer-Nahaufnahme → Röntgen-Wellen-Kreislauf → Rückstoß-Vektor-Totale → Steigflug) |
| **Unzureichende Schub-Visualisierung** | Am Ende fehlte jede sichtbare Darstellung des Rückstoßprinzips (Masse nach hinten → Schub nach vorn) | Klare **Aktion-Reaktion-Darstellung**: gewaltiger kalter Cyan-Nebenstrom + schneller orangefarbener Kernstrahl schießen nach rechts hinten, während ein **kraftvoller goldener Schubvektor (`← SCHUB`)** das Triebwerk & die A350-Silhouette nach vorn schiebt |

## 2. Vollständiger fachlicher Faktencheck aller Zahlen & Aussagen

| Aussage im Skript | Fachliche Prüfung (Quellen: NASA Glenn, MTU AEROREPORT, Airbus/Rolls-Royce) | Urteil |
|---|---|---|
| *„mehr Kraft als hundert Sportwagen zusammen“* | Moderne Großtriebwerke (z. B. GE9X / Trent XWB: ~430–470 kN Startschub) liefern im Reiseflug bei ~850 km/h rund 25–35 MW Vortriebsleistung (≈ 34.000–47.000 PS), entsprechend ~85–120 Sportwagen à ~400 PS. | **Plausibel & korrekt** |
| *„dreihundert Tonnen schweres Flugzeug“* | Airbus A350-900 / A350-1000 MTOW: **280–319 Tonnen**; Boeing 777-300ER: **351 Tonnen**. | **Korrekt** |
| *„jede Sekunde über eine Tonne Luft“* | Ansaugmassenstrom großer High-Bypass-Turbofans beim Start (GE90 / Trent XWB / GE9X): **1.200–1.400 kg/s** (> 1,2 t/s). | **Korrekt** |
| *„Bis zu neunzig Prozent der Luft ... kalt außen am Kern vorbei“* | Bypass-Verhältnis (BPR) moderner Triebwerke: **9:1 bis 12:1** → `9/(9+1) = 90 %` bis `12/(12+1) = 92,3 %` kalter Nebenstrom. | **Korrekt** |
| *„rund achtzig Prozent des gesamten Schubs“* | NASA Glenn Research Center bestätigt **75–85 %** Schubanteil aus dem kalten Fan-Nebenstrom bei High-Bypass-Turbofans. | **Korrekt** |
| *„Druck auf das Vierzigfache ... über fünfhundert Grad“* | Gesamtdruckverhältnis (OPR) moderner Triebwerke: **40:1 bis 50:1** (LEAP ~40:1, Trent XWB ~50:1); Verdichteraustrittstemperatur **~550–650 °C** allein durch Kompression. | **Korrekt** |
| *„verbrennt das Gemisch kontinuierlich und gleichmäßig ... fast zweitausend Grad Celsius“* | **Korrigiert gegenüber V1!** Das missverständliche Wort *„explosionsartig“* wurde entfernt. Im offenen Joule-/Brayton-Prozess eines Turbofans ist die Verbrennung **kontinuierlich bei nahezu konstantem Druck** (lokale Flammzone ~1.800–2.000 °C). | **Korrigiert & fachlich präzise** |
| *„Turbine wie ein umgekehrtes Windrad ... treibt Verdichter und Fan über Stahlwellen an“* | Exakte Beschreibung der mechanischen Rückkopplung über konzentrische Hochdruck- und Niederdruckwellen (Twin-Spool-Prinzip). | **Korrekt** |
