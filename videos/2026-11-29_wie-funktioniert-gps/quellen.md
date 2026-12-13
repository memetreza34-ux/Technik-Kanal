# Quellen – Wie findet GPS dich auf den Meter genau?

- **GPS.gov / U.S. Space Force (Space Segment & Control Segment):** Konstellation (mind. 24 aktive Satelliten, typischerweise 31 im Betrieb), Bahnhöhe ca. 20.200 km, Bahngeschwindigkeit ca. 3,87 km/s (~14.000 km/h), Umlaufzeit 11 h 58 min, L1-Trägerfrequenz 1575,42 MHz, Rubidium-/Cäsium-Atomuhren.
- **Laufzeitmessung & Lichtgeschwindigkeit:** c = 299.792.458 m/s (~300.000 km/s), 1 µs ≈ 300 m, 1 ns ≈ 0,30 m, Signallaufzeit Orbit–Erde ≈ 67 ms (Zenit) bis ~86 ms (Horizont).
- **Trilateration & 4 Satelliten:** Gleichungssystem für 4 Unbekannte (X, Y, Z, Empfänger-Uhrenfehler Δt).
- **Relativität (Ashby, Living Reviews in Relativity, 2003):** Spezielle Relativität −7,2 µs/Tag, Allgemeine Relativität +45,9 µs/Tag, Netto-Drift +38,6 µs/Tag ≈ 11,4 km/Tag Positionsdrift ohne Korrektur (werkseitige Frequenzanpassung von 10,23 MHz auf 10,22999999543 MHz).
- **Atmosphäre & Mehrwege-Effekt:** Ionosphärische Dispersion (Korrektur über Zweifrequenz-Empfang L1/L5), troposphärische Verzögerung, Multipath-Reflexionen in Häuserschluchten, Multi-GNSS (GPS + Galileo + GLONASS).
