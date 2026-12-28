# Storyboard & Color Script – „Warum schwimmt ein riesiges Stahlschiff?“

- **Format:** 9:16 Hochformat (`1080×1920`, `30 fps`), Ziel-Laufzeit: **~65–72 Sekunden**
- **Standard:** `docs/WISONAUT-MASTER-PRODUCTION.md` (V1, Animatic-Gate vor jedem teuren 3D-Render)
- **Kernaussage in einem Satz:** *Ein Stahlschiff schwimmt, weil seine hohle Form riesige Mengen Luft einschließt und dadurch so viel Wasser verdrängt, dass die Auftriebskraft sein gesamtes Gewicht ausgleicht.*

---

## Color Script & Visuelle Welten (Bewusste Kontraste statt Einheitsgrau)

| Welt / Phase | Grundstimmung & Palette | Zweck in der Geschichte |
|---|---|---|
| **Welt 1 · Hafen-Morgenlicht** (Shot 1 & Shot 8) | Warmes Morgen-Gold (`#F2B880`), tiefes Atlantik-Blau (`#13344C`), Rostrot-Rumpf (`#B5382A`), bunte Container | Glaubwürdige Alltagswelt; sofortige Faszination und rahmenschließender Payoff |
| **Welt 2 · Unterwasser-Fall** (Shot 1b) | Kühles Tiefsee-Petrol (`#0C2333`), metallisches Graphit (`#5A636E`), helle Luftblasen | Sofortiger visueller Kontrast zum riesigen Schiff – der Stahlblock rauscht ab |
| **Welt 3 · Helles Labor / Vergleich** (Shot 2, 3, 4) | Warmes Editorial-Offwhite (`#F5F3EE`), Stahl-Graphit (`#3C424B`), Signal-Orange (`#E85D04`, Auftrieb), Technik-Blau (`#1D6FE2`, Gewicht/Wasser) | Maximale didaktische Klarheit (Spare-Thought-Kontrast): Waage, Stahl-zu-Schale-Morph, Überlauf-Tank |
| **Welt 4 · Röntgen-Querschnitt & Beladung** (Shot 5 & 6) | Tiefes Marine-Dunkel (`#101D2A`), leuchtende warme Luftkammern (`#F4A261`), klare Plimsoll-Marke & Kraftpfeile | Sichtbar machen des Unsichtbaren: eingeschlossene Luft, Tiefgang, Kräftegleichgewicht $F_G = F_A$ |
| **Welt 5 · Dramatisches Leck** (Shot 7) | Kontrastreiches Nacht-Marine (`#0A131C`), einströmendes kaltes Wasser (`#1B5E8A`), Warn-Rot (`#E63946`) | Kurzer Spannungs-Beweis durch das Gegenteil: Luft weg → Schiff sinkt |

---

## 8-Shot-Regieplan & Werkzeugplanung für das Finale

| Shot | Inhalt & Regie | Perspektive / Bewegung | Geplante Final-Engine | Musik & SFX |
|---|---|---|---|---|
| **S01 · Hook & Paradoxon** | Stahlwürfel platscht ins Wasser und sinkt schnell zum Grund → harter Match-Cut auf ein gigantisches 200.000-t-Containerschiff im goldenen Morgen-Hafen. | Unterwasser-Follow nach unten → harter Cut auf weite 28-mm-Hafentotale | Blender Cycles (Hafen + Wasser) | Ruhiger Puls + *Platsch/Blubbern* + tiefes Schiffshorn |
| **S02 · Dichte-Paradoxon** | Harter Hell-Cut aufs Labor: Stahlblock (`7,85 t/m³`) knallt eine Waage gegen Wasser (`1,0 t/m³`) hart nach unten; Schmelz-Vision eines massiven Klotzes, der absackt. | Frontal-Isometrie auf hellem Grund | Anatomy / Remotion Motion Design | Kurzer perkussiver Takt + metallisches *Klunk* |
| **S03 · Form-Verwandlung** | Derselbe Stahlblock wird flüssig zu einer breiten, hohlen Metallschale gepresst/geformt — sie senkt sich ins Wasser und **schwimmt**! | Dynamische 3/4-Ansicht mit flüssigem Form-Morph | Blender Shape-Key-Morph + Remotion | Elastisches Metall-Verformen + sanftes Aufschwimmen |
| **S04 · Archimedisches Prinzip (Überlauftank)** | Split-Vergleich im transparenten Wassertank: Links sinkt der massive Würfel (Wasser steigt kaum, `1,3 t` Auftrieb); rechts drückt die hohle Schale das Wasser hoch (`10 t` verdrängt = `10 t` Auftrieb!). | Sauberer 2-Spalten-Querschnitt mit animiertem Wasserpegel & Kraftpfeilen | Remotion + Manim-Kraftpfeile | Wasser-Verdrängungs-Glucksen + sauberer Gleichgewichts-Ton |
| **S05 · Röntgen-Querschnitt im Riesenschiff** | Rückkehr ans echte Containerschiff → die stählerne Bordwand gleitet im Schnitt auf und zeigt riesige hohle Luftkammern & Laderäume. | 3/4-Kamerafahrt am Rumpf entlang + Cutaway-Wisch | Blender Cycles + Anatomy-Schnitt | Sattes mechanisches Gleiten + offener Musik-Aufbau |
| **S06 · Beladung, Tiefgang & Plimsoll-Marke** | Hafenkran setzt schwere Container aufs Deck → blauer Pfeil ($F_G$) wächst → Rumpf taucht tiefer bis zur Plimsoll-Marke → verdrängtes Wasser & oranger Pfeil ($F_A$) wachsen exakt mit! | Seitliche Profil-Nahaufnahme auf Wasserlinie & Lademarke | Blender + Remotion-Kraftpfeile | Kran-Klick + dumpfes Container-Aufsetzen + Wasser-Welle |
| **S07 · Der Beweis: Das Leck** | Kurzer dramatischer Kontrast: Riss im Rumpf, dunkles Wasser flutet die Luftkammer, Luftblasen entweichen nach oben → mittlere Dichte kippt → Rumpf neigt sich abwärts. | Enge Querschnitt-Nahaufnahme (Musik pausiert kurz für Spannung!) | Blender / Remotion-Shader | Musik-Stopp + Wassereinbruch-Rauschen + Blasen |
| **S08 · Hafen-Payoff** | Befreiender Schnitt zurück in die helle goldene Hafenwelt: Das beladene Containerschiff gleitet ruhig über das Meer, kurzes Aufleuchten der „Luft-Seele“ im Rumpf, starker Schlusssatz. | Ruhiger Pull-back in die weite Hafentotale | Blender Cycles | Warmer, runder Schlussakkord + sanfte Wellen |
