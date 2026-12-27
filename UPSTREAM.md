# Abgleich mit dem Original

Diese Version ist eine eigene Weiterentwicklung von [weskona/tariffy](https://github.com/weskona/tariffy)
(abgezweigt bei **1.30.0**, ohne gemeinsame Git-Historie). Änderungen aus dem Original werden gezielt und meist
von Hand übernommen. Diese Datei hält fest, bis wohin verglichen wurde und was mit jeder Änderung geschehen ist,
damit der nächste Vergleich dort weitermacht.

## Stand

| | Version | Commit | Datum |
|---|---|---|---|
| Zuletzt verglichen (stabil) | 1.37.0 | `56b8ddf` | 2026-12-27 |
| Zuletzt verglichen (beta) | 1.38.0-rc.2 | `5ac7dd1` | 2026-12-27 |

Nächster Vergleich: alles im Original nach `56b8ddf` (main) bzw. `5ac7dd1` (beta).
Seit 1.34.0 hat das Original nur noch das Glow-Panel; Panel-Änderungen von dort lassen sich hier nicht übernehmen,
nur Backend-Logik.

```bash
git remote add upstream https://github.com/weskona/tariffy.git   # einmalig
git fetch upstream --tags
git log --oneline --no-merges 56b8ddf..upstream/main -- custom_components
```

## Übernommen

| Original | Was | Hier in |
|---|---|---|
| 1.32.0 | Zahlweise eines Pauschalvertrags bleibt beim Tarifwechsel erhalten | 1.39.1 |
| 1.32.0 (#102) | Offenes Panel blieb nach Anlegen/Ändern eines Vertrags leer | 1.39.1 |
| 1.32.0 | Helles Design (folgt Home Assistant), erweitert auf Dokumente, Diagramme, Preisänderungen | 1.40.0-beta.1 / 1.41.0 |
| 1.32.0 (#93) | Eigenes Icon pro Vertrag | 1.40.0-beta.1 / 1.41.0 |
| 1.32.0 | Panel aufgeteilt in Code, Texte, Icons, Styles; Laden mit `?v=`, kein top-level await | 1.42.0-beta.1 |
| 1.33.0 (#122) | Sparte Hauskosten mit Art aus Liste oder frei getippt; hier zusätzlich mit Preisänderungen | 1.42.0-beta.3 |
| 1.33.1 (#126) + `4237976` | Empfohlener Abschlag: eigener Verbrauch der letzten Laufzeit aus der Historie gilt (mit ihrer echten Dauer) | 1.44.0-beta.1 |
| 1.33.1 | Abschlagsempfehlung kurz vor Vertragsende (< 2 Monate): Schlussrechnung + Abschlag der nächsten Laufzeit; Sensor-Attribute `kurz_vor_ende`, `abschlag_naechste_laufzeit`; hier auch mit erster Abschlagszahlung (ausstehende Zahlungen) | 1.44.0-beta.1 |
| 1.33.1 | Wasser mit Außenzähler: voller Wasserpreis und eigene Zeile „Mischpreis“ | 1.44.0-beta.1 |
| 1.33.1 | Außenzähler: Preisfeld mit Frischwasserpreis vorbelegt, „ohne Abwasser“ | 1.44.0-beta.1 |
| 1.33.3 (#140) | Alte Laufzeit endet am Tag vor dem Wechsel | 1.46.0-beta.2 |
| 1.33.3 (#141) | Hochrechnung in den ersten 14 Tagen zählt den laufenden Tag anteilig | 1.46.0-beta.2 |
| 1.33.3/1.33.4 (#141) | Vertrag ohne Ende, älter als ein Jahr: Verbrauch der letzten 365 Tage, „Letzte 365 Tage“, Abschlagsempfehlung für ein Jahr; Hinweis „Vertragsjahr fast um“ | 1.46.0-beta.2 |
| 1.33.3 | Folgevertrag am Abbuchungstag: Zahlung nicht doppelt | 1.46.0-beta.2 |
| 1.33.4 (#169) | Gas ohne Sensor: Einheit aus den Einstellungen | 1.46.0-beta.2 |
| 1.33.3 | Release erst nach bestandener Prüfung (hier inkl. Browser-Test); `hacs.json` ab Home Assistant 2026.6 | 1.46.0-beta.2 |
| 1.34.0 (#187) | Kontaktdaten je Vertrag (Vertragsnummer, Kundenportal, Kündigungs-E-Mail/-Adresse, Telefon, Notiz) mit Prüfung, Diagnose-Schwärzung, Sicherung; persönliche Angaben (auch Kunden-/Zählernummer, MaLo) im Panel nur für Admins, hier in eigenem Block „Kontakt und Nummern“ | 1.46.0-beta.3 |
| 1.34.0 (#189) | Kfz-Versicherung: SF-Klassen, Kasko, Selbstbeteiligung | 1.46.0-beta.3 |
| 1.32.0 | Kundennummer, Zählernummer, MaLo-ID in den Details (Admins) | 1.46.0-beta.3 |
| 1.35.0 | Kfz-Angaben bleiben beim Wechsel erhalten; hier zusätzlich Kontaktdaten (gleicher Anbieter) und Notiz | 1.46.1 |
| 1.33.6 (#186) | Gas: Brennwert × Zustandszahl nur bei Volumen; hier entscheidet zusätzlich die Einheit des Zählers | 1.47.0-beta.2 |

## Offen (noch nicht übernommen)

| Original | Was | Einschätzung |
|---|---|---|
| 1.31.0 (#86) | PV-Autarkie in der Prognose (`autarkie.py`) | eigenes Modul, gut übernehmbar; mit der saisonalen Prognose dieser Version abzustimmen |
| 1.32.0 (#90) | Sparte Leasing mit Kilometern (`leasing.py`, 3 Sensoren) | eigenes Modul, gut übernehmbar |
| 1.32.0 | Abschläge je Zahlung korrigieren, auch für frühere Laufzeiten (`tariffy/abschlag_verlauf_save`) | überschneidet sich mit Abschlags-Korrektur und erster Abschlagszahlung (1.33.0 hier); zuerst entscheiden, welche Logik gilt |
| 1.32.0 | Gesamtverbrauch und PV-Anteil im Block Verbrauch | hängt an der PV-Autarkie |
| 1.32.0 (#103) | Pauschalvertrag ohne Enddatum verlängern | klein |
| 1.32.0 | Kurzes Folgevertrag-Formular für Streaming, "Preis" statt "Abschlag" | klein, Formular und Texte |
| 1.32.0 | Pauschal-Formular nur noch mit einem Betrag | prüfen gegen Preisänderungen bei Pauschalverträgen (1.35.0 hier) |
| 1.32.0 | Panel stand schwarz beim Öffnen | mit 1.42.0-beta.1 enthalten (Ladeverfahren) |
| 1.32.0 (#103) / Hauskosten | Verlängern ohne Enddatum (Hauskosten ohne Ende sind hier wie alle Pauschalverträge erst mit Ende verlängerbar) | klein |
| 1.33.0 (#123) | Ausgefallene Zahlung im Abschlagsverlauf als 0 € | nur zusammen mit „Abschläge je Zahlung korrigieren“ |
| 1.33.0 | Hauskosten: „Betrag“ statt „Abschlag“ in den Texten (`_tc`, Varianten `_hauskosten`) | hängt am Abschlagsverlauf je Zahlung, der hier fehlt |
| 1.33.0 | Neues Logo und Icon | bewusst offen: eigene Version, eigenes Erscheinungsbild |
| 1.35.0 | Sensoren Kundennummer, Kennzeichen, Zählernummer(n) entfernt (für jeden HA-Benutzer lesbar) | Datenschutz; bricht Automationen, die sie nutzen |
| 1.35.0 | Kfz-Angaben im Formular des Folgevertrags änderbar | klein; erhalten bleiben sie seit 1.46.1 |
| 1.37.0 (#200) | Sparte Einspeisung mit Jahresablesung | nur mit PV sinnvoll, groß |
| 1.37.0 (#214) | Kredit: Sondertilgungen, geplante Sondertilgung pro Jahr, Ende der Zinsbindung | mittel, `loan.py` |
| 1.37.0 (#215) | Strom: Gutschrift je kWh aus einem Sensor | nur bei passendem Tarif |
| 1.34.0 (#187) | HT/NT: Jahresverbrauch je Tarif und Jahreskosten-Schätzung | nur bei HT/NT-Tarif |
| 1.34.0 | Historie: Laufzeit in ganzen Kalendermonaten | hier `history.py` mit 30,44 Tagen; Cent-Beträge |
| 1.33.2 (#133) | Kündigungsfrist in Tagen, eigener Titel/Text und Uhrzeit der Kündigungserinnerung | mittel |
| 1.33.3 (#141) | Saldo in den Folgevertrag übertragen; Einmalposten „In die Prognose einrechnen“; Vermerk in der Historie | mittel |
| 1.33.2 (#130) | Strom ohne Abschlag (Monatsrechnung), Arbeitspreis aus der Kostenstatistik des Anbieters, dynamischer Tarif verbrauchsgewichtet | nur bei dynamischem Tarif sinnvoll |
| 1.33.3 (#147) | Gruppen (Summen über mehrere Verträge) | quer zu den Objekten dieser Version, geringer Mehrwert |
| 1.33.3/1.33.4 (#155) | Prognose aus der Zählerhistorie: Vorjahr, Durchschnitt 2/3 Jahre, Monatsprofil | teilweise vorhanden (saisonal, 30 Tage, Durchschnitt); Vorjahr/Mehrjahresmittel als weitere Methode möglich |

## Bewusst nicht übernommen

| Original | Was | Grund |
|---|---|---|
| 1.32.0 ff. | Neues Wiki (69 Seiten) mit Prüfskript und Sync-Workflow | Doku dieser Version ist eigenständig (`docs/wiki`) |
| 1.33.4 ff. | Tariffy Glow (zweites Panel, Community-Karte, soll das klassische Panel ersetzen) | auf das Datenmodell des Originals gebaut, kennt die eigenen Funktionen dieser Version nicht |
| 1.33.3 (#149) | Preisentwicklung je Laufzeit/Kalenderjahr in der Historie | abgedeckt durch den Kostenüberblick (1.45.0 hier) |
| 1.33.3 | Preiserhöhung im Voraus planen | abgedeckt durch Preisänderungen ab einem Datum |
| 1.33.4 (#168) | Einmalposten bei Streaming | hier nie versteckt |
| 1.33.3 | Benachrichtigungsziel als Auswahlliste | hier schon vorhanden (Auswahl der Notify-Dienste mit freier Eingabe) |
| 1.35.0–1.38.0-rc.2 | Glow: Schritte beim Anlegen/Bearbeiten, Design „Home Assistant“, kompaktere Details, ±-Taste | nur Glow |
| 1.33.5 ff. | Glow-Dashboard-Karte, eigener Name in der Seitenleiste, Anlege-Assistent, Bearbeiten in Schritten, Entfernen des Standard-Panels (1.34.0) | nur Glow |
| 1.34.0 (#169) | Gezahlte Abschläge früherer Laufzeiten als Summe der eingetragenen Zahlungen | hängt an der Abschlagsliste je Zahlung, die es hier nicht gibt |
| 1.34.0/1.35.0 (#183) | Preisverlauf (Preise mit Datum, Kosten je Zeitraum, Prognose und Empfehlung) | abgedeckt durch die Preisänderungen dieser Version |

## Unterschiede im Aufbau

Diese Version weicht seit 1.42.0 auch im Aufbau ab, damit ihre eigenen Funktionen getrennt bleiben. Übernahmen aus
dem Original gehen deshalb nicht als Patch, sondern von Hand an diese Stellen:

| Im Original | Hier |
|---|---|
| `coordinator.py` (alle Rechnungen) | `coordinator.py` plus reine Rechenmodule (siehe `custom_components/tariffy/README.md`) |
| WebSocket-Befehle in `panel.py` | `websocket.py`; `panel.py` registriert nur das Panel |
| `frontend/tariffy-panel.js` (alle Tabs) | `tariffy-panel.js` plus ein Modul je Tab / Bereich unter `frontend/` |
