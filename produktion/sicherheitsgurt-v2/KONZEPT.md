# Short-Konzept: Warum blockiert dein Sicherheitsgurt beim Ruck?

- **Format:** 9:16 Hochformat (`1080×1920`, `30 fps`), Ziel-Laufzeit ca. **48–52 Sekunden**
- **Kernfrage:** Warum kannst du den Autogurt ganz entspannt herausziehen – aber sobald du ruckartig ziehst oder bremst, blockiert er wie Beton?
- **Visualisierungs-Stil:** Realistische, sauber beleuchtete Fahrzeug-/Technik-Schnittmodell-Ästhetik in Blender Cycles (Metal GPU, AgX, OIDN). Verzinkter Stahlrahmen, mattschwarzes Spritzguss-Gehäuse, gebürsteter Sägezahnkranz, gehärtete Sperrklinke, polierte Stahlkugel in roter/orangefarbener Sensor-Mulde, realistisch gewebtes Gurtband.
- **Keine HUDs, keine Textwände, keine KI-Bilder.**

---

## Dramaturgie & 6 Einstellungen

| Shot | Zeit (ca.) | Kamera & Bildausschnitt | Sichtbare Ursache & Wirkung |
|---|---|---|---|
| **1 · Alltags-Hook** | `0–7 s` | 35 mm Halbtotale: Sicherheitsgurt an der B-Säulen-Verkleidung. Gurt wird ruhig herausgezogen – plötzlich ein kurzer Ruck: das Band spannt sich und stoppt ruckartig. | Sofort erkennbares Alltagsphänomen; Neugier wecken ohne Erklärungstext. |
| **2 · Gehäuse-Freilegung** | `7–15 s` | 50 mm 3/4-Perspektive: Die schwarze Kunststoff-Abdeckung des Gurtaufrollers fährt sauber weg und gibt den verzinkten Stahlrahmen, die aufgewickelte Gurtspule und das seitliche Zahnrad frei. | Räumliche Orientierung: Wo steckt eigentlich die Bremse? |
| **3 · Normales Ziehen** | `15–23 s` | 65 mm Nahaufnahme seitlich auf Zahnkranz und Sperrklinke: Spule und Zahnkranz drehen sich gleichmäßig, die Sperrklinke bleibt unten – nichts greift ein. | Kontrast aufbauen: Solange die Bewegung gleichmäßig ist, bleibt alles frei. |
| **4 · Aha-Moment 1: Der Brems-Sensor (Stahlkugel)** | `23–34 s` | **85 mm Makro** mit flacher Tiefenschärfe direkt auf die polierte Stahlkugel in ihrer konischen Mulde: Beim Bremsen rollt die schwere Kugel durch ihre Trägheit nach vorn die Rampe hoch → drückt den orangefarbenen Sensorhebel nach oben → der Hebel hebt die gehärtete Stahl-Sperrklinke → sie rastet mit einem klaren *KLACK* in den Sägezahnkranz ein! | Greifbarste, verblüffendste Lösung im ganzen Auto: reine Schwerkraft & Trägheit statt Elektronik. |
| **5 · Aha-Moment 2: Der Ruck-Sensor (Trägheitsscheibe)** | `34–43 s` | 75 mm Schräg-Makro auf die andere Seite / koaxiale Trägheitsscheibe mit Rückholfeder: Beim schnellen Ruck beschleunigt die Spule, aber die federnd gelagerte Trägheitsscheibe bleibt einen Moment zurück → ein Mitnehmernocken drückt dieselbe Sperrklinke in den Zahnkranz. | Erklärt auch das lästige Blockieren beim schnellen Anschnallen im Stand! |
| **6 · Payoff & Abschluss** | `43–50 s` | Ruhige 50 mm 3/4-Fahrt zurück: Gurt entspannt sich minimal, die Feder zieht die Sperrklinke aus dem Zahnkranz, die Kugel rollt in die Mulde zurück – der Gurt läuft wieder frei. | Zufriedenstellender Abschluss mit vollständig verstandenem Mechanismus. |

---

## Qualitäts-Gate (aktueller Schritt)

Bevor animiert oder eingesprochen wird, prüfen wir exakt **zwei 1080×1920 Cycles-Hero-Szenenbilder**:
1. **Hero 1 (Alltags-Kontext & Cutaway):** Gurtaufroller an der B-Säulen-Stahlhalterung mit gewebtem Gurtband, geschnittenem Spritzgussgehäuse, Stahlrahmen, Spule und seitlichem Sperrkranz.
2. **Hero 2 (Makro-Aha-Moment):** 85 mm Makro auf die polierte Stahlkugel auf ihrer gekippten Rampe, den gehobenen Sensorhebel, die gespannte Feder und die im Sägezahnkranz verriegelte Sperrklinke.
