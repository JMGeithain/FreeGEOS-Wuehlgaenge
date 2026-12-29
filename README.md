# Wühlgänge für FreeGEOS

Ein Schiebe-Labyrinth unter der Wiese: Maulwurf, Hamster, Kaninchen und Dachs
sammeln Vorräte für den Winter. Wer dran ist, schiebt ein Erdstück in eine Reihe,
dadurch ändern sich die Gänge, und läuft dann los. Zwei bis vier Spieler, jeder
ein Mensch oder der Computer.

Ein eigenständiges Spiel mit eigenen Regeln, Figuren und Bildern.

![Spiel in FreeGEOS](bilder/wuehlgaenge.gif)

## Installation

`fertig/wuehl.geo` in den Ordner `WORLD` kopieren und **Wühlgänge** öffnen.
`wuehlec.geo` ist die Fehlerprüf-Version.

Hilfe: `fertig/WUEHLH.000` in den Ordner `USERDATA\HELP` kopieren. F1 oder das
Fragezeichen in der Titelleiste öffnet sie.

![Hilfe](bilder/hilfe.png)

## Regeln

1. **Schieben:** Das freie Erdstück (rechts oben) drehen und auf einen Pfeil am
   Rand klicken. Die ganze Reihe rückt ein Feld weiter; was am anderen Ende
   herausfällt, ist das nächste freie Stück. Alle 15 Reihen lassen sich von beiden
   Seiten schieben, nur nicht sofort wieder zurück (grauer Stein).
2. **Laufen:** Ein leuchtendes Feld anklicken. Alles auf dem Weg wird eingesammelt.
   Stehen bleiben ist erlaubt.
3. Tiere auf der Reihe fahren mit. Wer herausfällt, springt vorn wieder hinein.
4. Immer liegen fünf Vorräte bereit, und jeder darf jeden nehmen. Die goldene Nuss
   zählt drei.
5. Nach jeder Runde dreht der **Regenwurm** irgendwo ein Erdstück (abschaltbar).
6. Wer zuerst 8, 12 oder 18 Vorräte hat, gewinnt.

## Bedienung

| Eingabe | Wirkung |
|---|---|
| Klick auf das freie Stück, rechte Maustaste, D, Leertaste | drehen |
| Klick auf einen Pfeil, dann auf ein Feld | schieben, laufen |
| Pfeiltasten und Eingabe | Pfeil oder Feld auswählen und bestätigen |
| B, Esc | stehen bleiben |
| H | Tipp |
| N, F2 | neues Spiel: Mitspieler, Stärke, Ziel, Regenwurm |
| V / T | volle Fenstergröße / Töne ein, aus |
| F1, Fragezeichen | Hilfe |

Ein angefangenes Spiel wird beim Beenden gesichert. Spielstand steht in `USERDATA\WUEHL.DAT`, die Optionen in `GEOS.INI` unter `[Wuehlgaenge]`.

## Quelltext

| Datei | Inhalt |
|---|---|
| `wuehl.goc` | Klassen, Menüs, Dialoge, Zustand, Nachrichten – **hier anfangen** |
| `wglogik.goh` | Spielablauf und Eingaben |
| `wgregel.goh` | Regeln und Computergegner |
| `wgbeweg.goh` | alles, was sich bewegt |
| `wgbild.goh` | Wiese, Gänge, Tiere und was sich geändert hat |
| `wgtafel.goh` | Leiste, Knöpfe, Schilder, Tafel |
| `wgmal.goh`, `wgasm.h` | Bilder im Speicher zusammensetzen und drehen |
| `wgton.goh` | Klänge |
| `wgsprite.goh`, `wgicon.goh` | erzeugt von `tools/make_sprites.py`, `make_icon.py` |
| `datei.goh` | Datenblöcke in `USERDATA\WUEHL.DAT`; in mehreren Programmen gleich |

Die Hilfe entsteht aus `hilfe/wuehlgaenge.txt`:
`python3 tools/hilfe.py hilfe/wuehlgaenge.txt "Wühlgänge Hilfe" fertig/WUEHLH.000`

Alle Texte liegen in Ressourcen (ResEdit), Schrift ist die Systemschrift.
Kennung `WUEH`, Hersteller-ID 16506.

## Bauen

```
copy Wuehl %LOCAL_ROOT%\Appl\Wuehl
cd %LOCAL_ROOT%\Appl\Wuehl
mkmf
pmake depend
pmake wuehlec.geo
pmake wuehl.geo
```

Regeln auf dem PC prüfen: `gcc -O2 -w tools/pruefe_regeln.c -o pruefe && ./pruefe`

## Geprüft

In FreeGEOS (CI-latest, Dezember 2026) unter DOSBox 0.74 mit 60 000 Zyklen, 1024 x 768
mit 64K Farben und VGA 640 x 480 mit 16 Farben: Maus und Tastatur, Tipp, Regenwurm,
ein ganzes Spiel mit vier Computern auf dem Fehlerprüf-Kernel, Beenden und
Fortsetzen. Die Klänge sind noch nicht angehört.

## Änderungen

- 1.1.1: Hilfedatei mit Inhaltsverzeichnis und Verweisen. F1 öffnet sie auf demselben Weg
  wie das Fragezeichen; der alte Aufruf konnte bei installierter Hilfe abstürzen (KR-09).
  Endemarke im Info-Logo ergänzt, KI-Zeile im Info-Fenster.
- 1.1: Spielstand steht nicht mehr in der `GEOS.INI`, sondern in `USERDATA\WUEHL.DAT`. Die
  `GEOS.INI` darf höchstens 25 000 Bytes groß werden, sonst startet FreeGEOS nicht.
  Alte Einträge ziehen beim ersten Start von selbst um.

2026 © Johannes Möller, Syhra – Apache-Lizenz 2.0
