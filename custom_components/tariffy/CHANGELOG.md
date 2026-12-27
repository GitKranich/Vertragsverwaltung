# Changelog

Alle nennenswerten Änderungen an Tariffy werden in dieser Datei festgehalten.

Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
das Projekt folgt [Semantic Versioning](https://semver.org/lang/de/).

## [Unreleased]

## [1.47.0-beta.2] - 2026-12-27

Enthält die Korrekturen aus 1.46.1 (Vertragswechsel).

### Behoben

- **Gas in kWh, therm oder MBtu mit Zählersensor:** Brennwert und Zustandszahl wurden auf den gemessenen Verbrauch angewendet, obwohl er schon Energie war; Kosten, Prognose, Abschlagsempfehlung, Historie und Kostenüberblick waren rund 10-fach zu hoch (wie in weskona/tariffy 1.33.6).
- **Die Einheit des Gaszählers entscheidet.** Zählt der Zähler m³ und steht im Vertrag kWh, wird mit Brennwert und Zustandszahl umgerechnet; meldet der Zähler schon kWh, nicht. Ein Vertrag in m³ mit einem Zähler in m³ behält seine Werte.

## [1.47.0-beta.1] - 2026-12-21

**Bestehende Verträge laufen ohne Änderung weiter.**

### Hinzugefügt

- **Tab „Konten“** (nur Administratoren): eine Übersicht der Bankkonten, Karten und Depots je Objekt, gruppiert nach Kontoart. Felder: Bezeichnung, Kontoart, Bank, Inhaber, IBAN (mit Prüfziffern geprüft), BIC, Kontonummer, BLZ, Link zum Online-Banking (nur `https://`), Kunden-/Anmeldenummer, Benutzername, wo die Zugangsdaten liegen, Telefon, Währung, Icon und Notiz. Die Zeile zeigt die IBAN gekürzt, die Details vollständig; IBAN, BIC, Nummern und Benutzername lassen sich kopieren.
- **Keine Passwörter:** Es gibt kein Feld für Passwörter, PINs oder TANs, und Text wie „PIN: 1234“ wird abgelehnt. Festgehalten wird nur, wo die Zugangsdaten liegen.
- Die Konten liegen in `.storage/tariffy.konten`, gehen nur an Administratoren und stehen in der Sicherungsdatei (fehlende werden beim Wiederherstellen angelegt, die Vorschau nennt sie). Beim Löschen eines Objekts ziehen seine Konten wie seine Verträge um.
- Neue WebSocket-Befehle `tariffy/konto_save` und `tariffy/konto_delete`; `tariffy/subscribe` liefert `konten` (leer für andere Benutzer), `tariffy/backup_preview` und `tariffy/backup_restore` nennen die Konten.

- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.46.1] - 2026-12-27

**Empfohlen vor einem Vertragswechsel.** Bestehende Verträge behalten ihre Werte.

### Behoben

- **Kfz-Versicherung: SF-Klassen, Kasko und Selbstbeteiligungen gehen nicht mehr verloren, wenn der Folgevertrag startet** (wie in weskona/tariffy 1.35.0).
- **Kontaktdaten und Notiz gehen beim Wechsel nicht mehr verloren.** Beim selben Anbieter bleibt alles erhalten (Vertragsnummer, Kundenportal, Kündigungs-E-Mail und -Adresse, Telefon, Notiz). Bei einem anderen Anbieter bleibt nur die Notiz: Die übrigen Angaben gehören zum alten Anbieter. Bitte nach einem Wechsel die Vertragsnummer prüfen.

## [1.46.0] - 2026-12-21

Diese Version fasst die Betas `1.46.0-beta.1` bis `1.46.0-beta.3` zusammen. **Bestehende Verträge laufen ohne Änderung weiter**; alle neuen Felder sind freiwillig und leer.

### Hinzugefügt

- **Schlussablesung** für Strom-, Gas- und Wasserverträge: Der an den Anbieter gemeldete Stand ergibt die voraussichtliche Schlussrechnung und wird Anfangsstand des Folgevertrags (gleicher Zähler); eine Laufzeit der Historie kann ihren Endstand bekommen.
- **Kontaktdaten je Vertrag** (übernommen aus weskona/tariffy 1.34.0): Vertragsnummer, Kundenportal, Kündigungs-E-Mail und -Postanschrift, Telefon des Anbieters und Notiz, im Block „Kontakt und Nummern“ nur für Administratoren.
- **Kfz-Versicherung:** SF-Klassen, Kasko und Selbstbeteiligungen (nur zur Dokumentation).

### Behoben

- Fehlerbehebungen aus weskona/tariffy 1.33.3 und 1.33.4: Die alte Laufzeit endet am Tag vor dem Wechsel, Prognose in den ersten Tagen einer Laufzeit, Verträge ohne Ende älter als ein Jahr, Folgevertrag mit Beginn an einem Abbuchungstag, Einheit bei Gasverträgen ohne Zählersensor.

### Geändert

- Ein Release entsteht erst nach bestandenen Prüfungen; `hacs.json` verlangt Home Assistant 2026.6.0.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.46.0-beta.3] - 2026-12-17

Übernommen aus dem Original (weskona/tariffy 1.34.0). **Bestehende Verträge laufen ohne jede Änderung weiter**: alle neuen Felder sind freiwillig und leer.

### Hinzugefügt

- **Kontaktdaten je Vertrag:** neue freiwillige Felder **Vertragsnummer** (neben der Kundennummer), **Kundenportal (Link)**, **Kündigungs-E-Mail-Adresse**, **Kündigungs-Postanschrift**, **Telefonnummer des Anbieters** und **Notiz** im ersten Schritt des Vertragsformulars. Sie dienen nur der Dokumentation. Der Portal-Link muss mit `https://` beginnen, die E-Mail-Adresse wird geprüft, jedes Feld hat eine Höchstlänge; leere Felder werden nicht gespeichert. Die Sicherung enthält sie; ein unsicherer Link oder eine ungültige E-Mail-Adresse in einer Sicherungsdatei wird verworfen, der Vertrag selbst wird wiederhergestellt.
- **Tab Verträge: Block „Kontakt und Nummern“** in den Details eines Vertrags, mit Kundennummer, Vertragsnummer, Zählernummer(n), Marktlokation (MaLo), dem Portal als Link, der Kündigungs-E-Mail (`mailto:`), der Kündigungsadresse, dem Telefon (`tel:`) und der Notiz. Diese persönlichen Angaben bekommen **nur Administratoren**; andere Benutzer erhalten sie nicht, und die Diagnose schwärzt sie.
- **Kfz-Versicherung:** neue freiwillige Felder **SF-Klasse Haftpflicht**, **Kasko** (keine, Teilkasko, Vollkasko), **SF-Klasse Kasko**, **Selbstbeteiligung Teilkasko** und **Selbstbeteiligung Vollkasko** im Schritt der Kfz-Versicherung, angezeigt in den Details des Vertrags. Nur zur Dokumentation.

### Geändert

- **Kunden- und Zählernummern kommen für Administratoren im Panel an** (bisher für niemanden). Andere Benutzer bekommen sie weiterhin nicht; das Benachrichtigungsziel wird nie gesendet.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.46.0-beta.2] - 2026-12-10

Fehlerbehebungen übernommen aus dem Original (weskona/tariffy 1.33.3 und 1.33.4). **Bestehende Verträge laufen ohne jede Änderung weiter**; die Werte ändern sich nur in den folgenden Fällen.

### Behoben

- **Die alte Laufzeit endet am Tag vor dem Wechsel.** Beim Wechsel zum Folgevertrag kam die alte Laufzeit mit dem eingetragenen Vertragsende (z. B. 31.12.) in die Historie, auch wenn der Folgevertrag früher begann (1.12.); die Laufzeiten überlappten sich. Jetzt endet sie am Tag vor dem Wechsel. Bestehende Einträge der Historie bleiben unverändert.
- **Die Prognose in den ersten Tagen einer Laufzeit.** Die Hochrechnung teilte den Verbrauch bisher, der bis jetzt reicht, nur durch ganze Tage und überschätzte die Prognose am Anfang einer Laufzeit (und ließ sie im Lauf des Tages steigen). In den ersten 14 Tagen zählt der laufende Tag jetzt anteilig.
- **Vertrag ohne Ende, älter als ein Jahr:** Hochgerechnet wurde das Mittel seit Vertragsbeginn auf 365 Tage, das konnte weniger sein als der Verbrauch bisher. Mit Zählerstatistik gilt jetzt der **Verbrauch der letzten 365 Tage** (beschriftet „Letzte 365 Tage“), und die Abschlagsempfehlung nennt den Abschlag, der zu einem Jahr passt. Kurz vor Ende des ersten Vertragsjahres spricht das Panel von der nächsten Jahresabrechnung statt von einem Vertragsende.
- **Folgevertrag, der an einem Abbuchungstag beginnt:** Die Zahlung dieses Tages zählte in der alten Laufzeit und noch einmal als erste Zahlung der neuen. Jetzt zählt sie nur in der neuen.
- **Gasvertrag ohne Zählersensor:** Der Verbrauch wird in der Einheit aus den Gas-Einstellungen angezeigt statt ohne Einheit.

### Geändert

- **Ein Release entsteht erst nach bestandenen Prüfungen** (HACS-Prüfung, hassfest, Tests, Ruff, Browser-Test). **`hacs.json` verlangt Home Assistant 2026.6.0**, wie es das README schon sagt.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.46.0-beta.1] - 2026-12-04

### Hinzugefügt

- **Schlussablesung:** In den Vertragsdetails von Strom-, Gas- und Wasserverträgen lässt sich der an den Anbieter gemeldete Zählerstand mit Ablesedatum eintragen (beim Zweitarifzähler beide Register, Vorschlag aus der Zählerstatistik). Tariffy rechnet daraus die voraussichtliche Schlussrechnung: Verbrauch bis zum gemeldeten Stand (je Preisabschnitt mit dessen Arbeitspreis, Gas in kWh), Grundpreis und Abschläge bis zum Vertragsende, Guthaben oder Nachzahlung. Sie ersetzt die Hochrechnung zum Vertragsende.
- **Gemeldeter Stand als Anfangsstand des Folgevertrags:** Beim Wechsel kommt die Laufzeit mit dem gemeldeten Verbrauch und ihrem Endstand in die Historie, und der Stand wird der „Zählerstand bei Vertragsbeginn“ des Folgevertrags (nur am selben Zähler). Die Vertragsdetails zeigen, woher der Anfangsstand stammt.
- **Zählerstand am Ende in der Historie:** Eine Laufzeit kann ihren Endstand bekommen; der Verbrauch ergibt sich dann aus End- minus Anfangsstand. Der Endstand der Laufzeit direkt vor dem laufenden Vertrag lässt sich als dessen Anfangsstand übernehmen (für Stände, die erst nach dem Wechsel gemeldet wurden).
- Neue WebSocket-Befehle `tariffy/schluss_save`, `tariffy/schluss_delete`, `tariffy/schluss_vorschlag`; `tariffy/history_save` mit `startwert`. Neue Panel-Werte `schlussablesung`, `schluss_*`, `startwert`, `startwert_quelle`, `startwert_zu_hoch`, `zaehler_einheit`.

### Geändert

- **Anfangsstand über dem aktuellen Zählerstand** (Zähler getauscht): Statt eines negativen Verbrauchs rechnet Tariffy mit der Statistik weiter und weist im Panel darauf hin.
- **Verbrauch der letzten Laufzeit mit eingetragenem Anfangsstand:** Beim Wechsel wird er jetzt eingefroren (aktueller Stand minus Anfangsstand); bisher blieb er in diesem Fall leer.

- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.45.0] - 2026-12-04

Diese Version fasst die Betas `1.45.0-beta.1` bis `1.45.0-beta.4` zusammen. **Bestehende Verträge laufen ohne Änderung weiter**; die Sensoren bleiben gleich.

### Hinzugefügt

- **Statistik für Strom-, Gas- und Wasserverträge** oben in den Vertragsdetails: Ringe (Durchschnitt pro Tag, Woche, Monat oder Jahr im Vergleich zur vorigen Laufzeit; Verbrauch und Kosten bisher; geschätzter Restverbrauch), Balken (geleistete Vorauszahlungen mit Bonus, verbrauchsabhängige Kosten mit Arbeitspreis, Grundgebühren, erwartete Rückerstattung oder Nachzahlung) und der empfohlene monatliche Abschlag.
- **Diagramme aus der Zählerstatistik:** Verbrauch in dieser Laufzeit mit Prognose bis zum Ende, Verbrauch je Monat (letzte 12 Monate oder ein Kalenderjahr, mit Vorjahr) und eine Verbrauchs-Heatmap über bis zu zehn Jahre mit schraffierten Prognosemonaten.
- **Kostenüberblick nach Vertragslaufzeit, Jahr, Monat oder Woche** mit der Veränderung zum vorigen Zeitraum (Verbrauch oder Kosten je Tag) und einem Diagramm der Kostenentwicklung mit Durchschnittspreis je Einheit. Kalenderzeiträume werden mit den Preisen jedes Tages aus Historie und Preisänderungen bewertet.
- **Dokumente für den geplanten Folgevertrag**; sie werden am Wechseltag zu den Dokumenten des Vertrags.
- Neuer WebSocket-Befehl `tariffy/verlauf` (nur lesend) und neue Panel-Werte `kosten_prognose_gesamt`, `grundkosten_bisher`, `grundkosten_gesamt`, `prognose_monate`.

### Geändert

- **Verknüpfte Dokumente gehören zu einer Laufzeit:** Bei Tarifwechsel, Verlängerung und Archivieren wandern sie mit der endenden Laufzeit in die Historie und werden dort angezeigt.

- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.45.0-beta.4] - 2026-12-03

### Hinzugefügt

- **Kostenüberblick nach Vertragslaufzeit, Jahr, Monat oder Woche** in der Statistik von Strom-, Gas- und Wasserverträgen. Vertragslaufzeit: jede Laufzeit der Historie und die laufende (hochgerechnet bis zum Ende). Jährlich, monatlich (bis 36 Monate) und wöchentlich (26 Kalenderwochen): Verbrauch aus der Zählerstatistik, bewertet mit den Preisen jedes Tages aus den Laufzeiten der Historie und den Preisänderungen der laufenden Laufzeit (Gas mit Brennwert, Wasser mit Abwasser, Grundpreis je Tag). Das laufende Jahr zeigt zusätzlich die Hochrechnung mit der Prognose der kommenden Monate.
- **Kostenentwicklung:** ein Diagramm mit den Kosten je Zeitraum als Balken (der hochgerechnete Teil heller) und dem Durchschnittspreis je Einheit mit Grundpreis als Linie. Jede Zeile zeigt den Durchschnittspreis ebenfalls.
- **Veränderung zum vorigen Zeitraum** umschaltbar zwischen Verbrauch und Kosten (je Tag, damit unterschiedlich lange Zeiträume vergleichbar bleiben).
- `tariffy/verlauf` liefert zusätzlich `perioden` (`jahr`, `monat`, `woche`) und Tageswerte mindestens der letzten 26 Wochen.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.45.0-beta.3] - 2026-12-03

### Hinzugefügt

- **Diagramme in der Statistik von Strom-, Gas- und Wasserverträgen**, aus der Langzeitstatistik des Zählers (beim Zweizählertarif beider Zähler), geladen beim Aufklappen der Vertragsdetails:
  - **Verbrauch in dieser Laufzeit:** Tag für Tag seit Laufzeitbeginn, dazu die Prognose bis zum Ende als gepunktete Linie.
  - **Verbrauch je Monat:** die letzten 12 Monate oder ein Kalenderjahr, die gleichen Monate ein Jahr davor gestrichelt, der laufende und die kommenden Monate der Laufzeit mit der Prognose.
  - **Verbrauchs-Heatmap:** jeder Monat der letzten Jahre (fünf, oder alle bis zu zehn Jahre), eingefärbt vom kleinsten bis zum größten Monat; die kommenden Monate der Laufzeit schraffiert mit der Prognose. Ein Monat zeigt angetippt seinen Wert.
- Neuer WebSocket-Befehl `tariffy/verlauf` (nur lesend, für jeden Nutzer, der das Panel sieht): Monats- und Tagesverbrauch des Zählers und der Restverbrauch je Monat (neuer Coordinator-Wert `prognose_monate`).
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.45.0-beta.2] - 2026-12-03

### Hinzugefügt

- **Statistik für Strom-, Gas- und Wasserverträge** oben in den Vertragsdetails (Reiter Verträge): drei Ringe (Durchschnittsverbrauch und -kosten pro Tag, Woche, Monat oder Jahr im Vergleich zur vorigen Laufzeit; Verbrauch und Kosten bisher in dieser Laufzeit; geschätzter Restverbrauch mit seinen Kosten), Balken für die geleisteten Vorauszahlungen (mit Neukundenbonus), die verbrauchsabhängigen Kosten mit dem Arbeitspreis, die Grundgebühren der Laufzeit und die erwartete Rückerstattung oder Nachzahlung, der empfohlene monatliche Abschlag und ein Kostenüberblick über alle Laufzeiten (die laufende hochgerechnet bis zum Ende) mit der Veränderung des Verbrauchs je Tag gegenüber der vorigen Laufzeit.
- Neue Werte für das Panel: `kosten_prognose_gesamt` (Kosten bis Vertragsende, ohne Bonus), `grundkosten_bisher` und `grundkosten_gesamt` (Grundpreis-Anteil). Die Sensoren bleiben unverändert.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.45.0-beta.1] - 2026-12-01

### Geändert

- **Verknüpfte Dokumente gehören zu einer Laufzeit.** Beim Tarifwechsel (automatisch oder "Jetzt wechseln"), beim Verlängern und beim Archivieren gehen die Dokumente des Vertrags jetzt mit der endenden Laufzeit in die Historie (Schlüssel `dokumente` der Laufzeit), statt am Vertrag zu bleiben; beim Wiederherstellen eines archivierten Vertrags kommen sie zurück. Die Historie zeigt sie unter ihrer Laufzeit mit Öffnen, Herunterladen und In Paperless öffnen; Administratoren können dort auch Dokumente zu einer früheren Laufzeit verknüpfen. Bearbeiten einer Laufzeit behält ihre Dokumente.

### Hinzugefügt

- **Dokumente für den geplanten Folgevertrag.** Solange ein Folgevertrag geplant ist, verknüpft der Block "Dokumente Folgevertrag" Dokumente für ihn (Suche mit dem neuen Anbieter vorbelegt; gespeichert als `_dokumente_folge`). Am Wechseltag werden sie die Dokumente des Vertrags. Wird der Plan verworfen, verschwinden ihre Verknüpfungen. WebSocket `tariffy/dokument_save` und `tariffy/dokument_delete` nehmen `ziel` (`vertrag`, `folge`, `laufzeit`) und `laufzeit` (Position der Laufzeit); ohne sie ändert sich nichts. Eine Sicherung darf jetzt eine Ebene tiefer sein (Historie > Laufzeit > Dokumente > Verweis).

## [1.44.2] - 2026-11-30

### Behoben

- **Abfallgebühren: Eine am Vorabend bestätigte Leerung** zählt jetzt sofort in „Kosten bisher“, wie ihr Zähler, und nicht erst ab dem Abholtag. Am Abholtag selbst zählte sie in der Prognose doppelt (als erfasste Leerung und als offener Termin); jetzt einmal.

## [1.44.1] - 2026-11-30

### Behoben

- **Abfallgebühren: Nach „Nachfrage jetzt senden“ kam die Nachfrage zur eingestellten Uhrzeit nicht.** Die Testnachricht merkte sich den nächsten Abholtag als gefragt, die Nachfrage zur eingestellten Uhrzeit ließ diesen Tag dann aus. Ein Test zählt nicht mehr als die Nachfrage des Tages.

## [1.44.0] - 2026-11-29

Dieses Release fasst die Betas `1.44.0-beta.1` bis `1.44.0-beta.7` zusammen. **Bestehende Verträge laufen ohne jede Änderung weiter**; die Sensorwerte bleiben gleich, außer dem empfohlenen Abschlag, wenn du für die letzte Laufzeit einen eigenen Verbrauch eingetragen hast, und Verbrauchsverträgen ohne Zähler, die ihren Verbrauch jetzt schätzen.

### Hinzugefügt

- **Abfallgebühren mit Behältern und Leerungen:** Ein Hauskosten-Vertrag der Art Abfallgebühren bekommt Behälter (Restmüll, Bio, Papier, Gelbe Tonne, Glas), jeder mit Gebühr je Leerung (mit Preisänderung ab einem Datum), optional einer Gebühr je Sonderleerung und einem eigenen Zähler-Helfer (im Panel angelegt oder ein vorhandener). Die Abholtermine kommen direkt aus dem Link eines iCalendar-Abos (zum Beispiel „URL ANZEIGEN“ der AVL Ludwigsburg) oder aus einer Kalender-Entität; Tariffy holt sie einmal am Tag und bietet die gefundenen Titel an. Zu einer einstellbaren Uhrzeit fragt es auf mehreren Geräten, ob eine Tonne rausgestellt wurde (Knöpfe auf Handys mit der Companion-App); sobald ein Gerät antwortet, verschwindet die Frage auf allen. Jede Leerung zählt mit der Gebühr ihres Tages in den Kosten; mit der **Jahresgebühr laut Bescheid** zeigt der Vertrag den Rest der Vorauszahlung und die erwartete Nach- oder Rückzahlung zum Laufzeitende. Neu: Kalender „Abfallkalender“, je Behälter der Sensor „Nächste Leerung <Behälter>“, Dienst `tariffy.leerung_erfassen`, mehrere Leerungen auf einmal nachtragen.
- **Schätzung ohne Zähler:** Ein Strom-, Gas- oder Wasservertrag ohne Verbrauchssensor schätzt den Verbrauch bisher aus dem Jahresverbrauch (Option je Vertrag, Standard: an) und rechnet daraus Kosten bisher, Saldo und Prognose, gekennzeichnet als „geschätzt“.

### Geändert

- **Empfohlener Abschlag nach einem Vertragswechsel** nutzt den für die vorherige Laufzeit eingetragenen Verbrauch und ihre echte Dauer (übernommen aus weskona/tariffy 1.33.1).
- **„Abschlag anpassen“ wenige Wochen vor dem Vertragsende** nennt die erwartete Nachzahlung und den Betrag für die nächste Laufzeit, statt alles auf einen Monat zu legen.
- **Wasser mit Außenzähler:** voller Wasserpreis und Mischpreis in eigenen Zeilen; das Preisfeld eines Außenzählers ist mit dem Frischwasserpreis vorbelegt.

### Behoben

- **Wechsel zum Folgevertrag** behält Zählerstand-Eingabe, Prognose-Methode und Abschlagswarnung.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.44.0-beta.7] - 2026-11-29

### Behoben

- **Bearbeiten eines Vertrags „Abfallgebühren“ entfernte seine Behälter.** „Vertrag bearbeiten“ (zum Beispiel für den Betrag laut Bescheid) ersetzte die Vertragsdaten durch das Formular und verlor dabei Behälter, Leerungen und die Kalendereinstellungen (seit `1.44.0-beta.4`). Sie bleiben jetzt erhalten, wie Historie, Einmalposten und Dokumente. Ein Test prüft, dass jeder interne Wert eines Vertrags das Bearbeiten übersteht. Schon verlorene Behälter: neu anlegen; die Zähler-Helfer samt Statistik sind noch da und lassen sich wieder zuordnen (siehe unten).

### Hinzugefügt

- **Vorhandener Zähler-Helfer für einen Behälter:** Der Behälter-Dialog hat das Feld „Zähler-Helfer“, zum Beispiel wenn ein Behälter neu angelegt wurde.
- **Mehrere Leerungen auf einmal nachtragen** im Dialog „Leerungen“ eines Behälters: die Daten einfügen (13.01.2026, 13.1.26 oder 2026-01-13, eins pro Zeile). Ohne Haken bei „Zähler um diese Leerungen erhöhen“ bleibt der Zähler, wie er ist (wenn er sie schon mitzählt). Ein schon erfasstes Datum zählt nur einmal. Neuer WebSocket-Befehl `tariffy/leerungen_nachtragen`.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.44.0-beta.6] - 2026-11-29

### Hinzugefügt

- **Abfallgebühren mit Saldo und Prognose:** neues optionales Feld **Jahresgebühr laut Bescheid** unter „Kalender und Benachrichtigung“. Damit gilt der Betrag des Vertrags als das, was Du zahlst (Jahresgebühr plus Vorauszahlung auf die Leerungen, zum Beispiel 132,91 € + 160,75 € = 293,66 € im Jahr), und die Kosten sind Jahresgebühr plus Leerungen mit der Gebühr ihres Tages. Tariffy zeigt dann wie bei Strom und Gas, **was von der Vorauszahlung übrig ist** (Saldo bisher), und die **erwartete Nach- oder Rückzahlung zum Laufzeitende** (restliche Termine mal dem Anteil der Termine, an denen die Tonne draußen stand). Auf der Karte die Plakette „Guthaben“/„Nachzahlung“, im Block „Behälter und Leerungen“ und im Reiter Kosten unter dem Vertrag. Der Vertrag bekommt die Sensoren „Kosten bisher“ und „Guthaben/Nachzahlung bisher“; „Rückzahlung/Nachzahlung (Vertragsende)“ hat einen Wert. Eine Laufzeit vom 1. Januar bis 31. Dezember zählt für Jahresgebühr und Zahlungen als genau ein Jahr. Ohne das Feld bleibt alles wie bisher.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.44.0-beta.5] - 2026-11-29

### Behoben

- **Abfallkalender: nur ein Teil der Behälter im Kalender.** Die Kalenderdatei wurde nur so weit gelesen, wie der Server sie im ersten Teil geschickt hat; bei der AVL Ludwigsburg kamen so nur Restmüll und Glas an, Bio, Papier und Gelbe Tonne fehlten (auch in der Titelliste eines neuen Behälters). Tariffy liest jetzt die ganze Datei. Nach dem Update einmal **Termine jetzt abrufen** klicken (oder den nächtlichen Abruf abwarten).

## [1.44.0-beta.4] - 2026-11-29

### Hinzugefügt

- **Abfallbehälter und Leerungen** in einem Hauskosten-Vertrag der Art **Abfallgebühren**: Die Jahresgebühr bleibt die Pauschale des Vertrags; jeder Behälter (Restmüll, Bio, Papier, Gelbe Tonne, Glas) bekommt eine **Gebühr je Leerung** mit Preisänderung ab einem Datum, optional eine **Gebühr je Sonderleerung** und einen eigenen **Zähler-Helfer**. Alles im Panel (Reiter Verträge → Details des Vertrags → „Behälter und Leerungen“, Administratoren).
- **Abholtermine direkt in Tariffy:** der Link eines iCalendar-Abos (zum Beispiel „URL ANZEIGEN“ der AVL Ludwigsburg; `webcal://` wird zu `https://`) oder eine Kalender-Entität von Home Assistant. Tariffy holt die Termine einmal am Tag nachts, speichert sie in `.storage/tariffy.abfall` (ist die Quelle nicht erreichbar, gelten die letzten Termine weiter; nach drei Tagen kommt eine Meldung) und zeigt die gefundenen Titel, sodass ein Behälter über seinen Titel zugeordnet wird. Titel werden ohne Groß-/Kleinschreibung und Leerzeichen und mit ü = ue verglichen (die AVL schreibt `Restmuellbehaelter `). Waste Collection Schedule ist nicht nötig.
- **Nachfrage mit Knöpfen an mehrere Geräte:** Zu einer einstellbaren Uhrzeit (Standard 18:00, am Vortag oder am Abholtag) fragt Tariffy nach den Behältern des Abholtags. Mehrere Benachrichtigungsziele sind möglich; Handys mit der Companion-App (`notify.mobile_app_…`) bekommen Knöpfe (ein Behälter: „✓“ / „Nicht rausgestellt“; zwei: „Beide“, „Nur A“, „Nur B“; mehr: „Alle“, „Keine“, „Auswahl…“). Alle Geräte bekommen denselben `tag`: Sobald eines antwortet (Knopf, Panel oder Dienst), schickt Tariffy an alle `clear_notification`, die Nachfrage verschwindet überall. Unbeantwortete Fragen bleiben 14 Tage im Panel unter „noch nicht beantwortet“. Ohne erreichbares Ziel kommt die Frage als Meldung in Home Assistant.
- **Zähler-Helfer je Behälter:** „Zähler anlegen“ legt einen echten `counter`-Helfer und einen Template-Sensor mit `total_increasing` (Einheit „Leerungen“) und Langzeitstatistik an, wie „Zähler anlegen“ bei Zählern. Jede Leerung erhöht den Zähler, eine gelöschte senkt ihn; dieselbe Leerung zählt nur einmal. Helfer und Statistik bleiben, wenn Vertrag oder Tariffy entfernt werden.
- **Kosten:** Jede Leerung zählt mit der Gebühr ihres Tages. Kosten bisher, Kosten im Jahr und Kosten über die Laufzeit enthalten die Leerungen; die Prognose nimmt die restlichen Termine mal dem Anteil der Termine, an denen die Tonne bisher draußen stand. Der Reiter Kosten zeigt Jahresgebühr und jeden Behälter unter dem Vertrag.
- Neue Entitäten eines Abfallvertrags: ein **Kalender** „Abfallkalender“ mit den Terminen und je Behälter ein Sensor **„Nächste Leerung <Behälter>“** (Datum, mit Leerungen, Kosten, Gebühr und den nächsten Terminen als Attribute).
- Neuer Dienst **`tariffy.leerung_erfassen`** (Entität des Behälters: Zähler, Template-Sensor oder „Nächste Leerung“; optional Datum und Sonderleerung), zum Beispiel für einen NFC-Tag an der Tonne.
- Behälter, Leerungen und Kalendereinstellungen gehen auf den Folgevertrag über und in die Sicherung (Kalender-Adresse und Benachrichtigungsziele bekommen nur Administratoren zu sehen). Neue WebSocket-Befehle `tariffy/abfall_einstellungen`, `abfall_save`, `abfall_abrufen`, `behaelter_save`, `behaelter_delete`, `behaelter_zaehler`, `leerung_save`, `leerung_delete`, `leerung_antwort`, `leerung_test`.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.44.0-beta.3] - 2026-11-29

### Hinzugefügt

- **Schätzung ohne Zähler:** Ein Strom-, Gas- oder Wasservertrag ohne Verbrauchssensor schätzt den Verbrauch bisher jetzt aus dem **Jahresverbrauch** (bei saisonaler Prognose nach Jahreszeit mit dem Standardprofil, sonst gleichmäßig nach Tagen). Daraus rechnet Tariffy **Kosten bisher** (Grund- und Arbeitspreis, auch mit Preisänderungen im Vertrag), **Saldo** und **Prognose** wie mit einem Zähler. Überall gekennzeichnet mit „geschätzt (Jahresverbrauch)“; eine Laufzeit, die in die Historie wandert, behält die Kennzeichnung. Eine Schätzung löst nie die Abschlagswarnung aus. Sobald ein Verbrauchssensor zugeordnet ist, zählt der gemessene Verbrauch.
- Neue Option je Vertrag **„Ohne Zähler aus Jahresverbrauch schätzen“** (Standard: an) im Schritt Energie, Gas bzw. Wasser. Nicht für Strom mit Zweitarif, Staffelpreise und Außenzähler. Die Option bleibt beim Wechsel zum Folgevertrag erhalten.

## [1.44.0-beta.2] - 2026-11-29

### Behoben

- **Wechsel zum Folgevertrag** (Strom, Gas, Wasser): Die **Zählerstand-Eingabe** (Zahl-Helfer für „Zählerstand erfassen“) ging verloren; der Folgevertrag hatte zwar seinen Verbrauchssensor, aber kein „Zählerstand erfassen“ und kein „Verlauf importieren“ mehr. Sie bleibt jetzt erhalten, ebenso die **Prognose-Methode** und die **Abschlagswarnung** mit ihrer Schwelle. Bei schon gewechselten Verträgen den Zahl-Helfer unter „Vertrag bearbeiten“ wieder zuordnen.

## [1.44.0-beta.1] - 2026-11-29

Übernommen aus dem Original (weskona/tariffy 1.33.1). **Bestehende Verträge laufen ohne jede Änderung weiter**; die Sensorwerte bleiben gleich, außer dem empfohlenen Abschlag, wenn du für die letzte Laufzeit einen eigenen Verbrauch eingetragen hast.

### Geändert

- **Empfohlener Abschlag nach einem Vertragswechsel:** Hast du für die vorherige Laufzeit im Tab Historie einen eigenen Verbrauch eingetragen, nutzt „Abschlag (empfohlen)“ jetzt diesen Wert und die echte Dauer dieser Laufzeit. Bisher zählte nur der beim Wechsel eingefrorene Verbrauch; reichte die Zählerstatistik nicht bis zum Vertragsbeginn zurück, konnte das der ganze Zählerstand sein, und die Empfehlung war viel zu hoch.
- **„Abschlag anpassen“ wenige Wochen vor dem Vertragsende:** Unter **2 Monaten** (bzw. mit erster Abschlagszahlung unter 2 ausstehenden Zahlungen) fiele die ganze erwartete Nachzahlung auf einen Monat. Das Panel sagt jetzt **„Nur noch 33 Tage: Die Nachzahlung von etwa 367 € kommt mit der Schlussrechnung. Für die nächste Laufzeit passen etwa 74 € pro Monat.“** Die Spalte „Empfohlen“, der rote Hinweis auf der Karte und die Benachrichtigung der Abschlags-Warnung folgen derselben Idee. Der **Sensorwert** „Abschlag-Anpassung (empfohlen)“ ändert sich nicht (Automationen laufen weiter); er bekommt die Attribute `kurz_vor_ende` und `abschlag_naechste_laufzeit`.
- **Wasservertrag mit Außenzähler:** „Wasserpreis inkl. Abwasser“ zeigt den **vollen Preis** (Frischwasser plus Abwasser); der gewichtete Preis, mit dem die Kosten gerechnet werden, steht in einer eigenen Zeile **„Mischpreis (mit Gartenwasser)“**.
- **Außenzähler: Das Preisfeld ist vorbelegt** mit dem Frischwasserpreis des Vertrags und sagt „ohne Abwasser“. Unverändert gelassen folgt der Zähler weiter dem Preis des Vertrags. Bestehende Zähler werden nicht geändert.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.43.0] - 2026-11-29

Dieses Release fasst die Betas `1.43.0-beta.1` bis `1.43.0-beta.4` zusammen (die Änderung aus `beta.2` wurde in `beta.3` zurückgenommen und ist nicht enthalten). **Bestehende Verträge laufen ohne jede Änderung weiter**; mit nur einem Objekt sieht nichts anders aus, bis auf dessen Namen im Kopf des Panels.

### Hinzugefügt

- **Objekte** für Verträge mehrerer Häuser, Wohnungen oder Ferienwohnungen: jeder Vertrag gehört zu einem Objekt, das Panel zeigt jeweils ein Objekt (Umschalter im Kopf, Summen je Objekt) und öffnet mit dem **Standard-Objekt**. Administratoren legen Objekte an, benennen sie um, löschen sie, geben ihnen ein Icon und wählen das Standard-Objekt. Ab zwei Objekten fragt das Vertragsformular nach dem Objekt. Beim Update entsteht das Objekt „Zuhause“ mit allen bestehenden Verträgen. Sensoren haben das Attribut `objekt`; Benachrichtigungen nennen das Objekt, wenn es mehrere gibt; die Sicherung enthält die Objekte.
- **Zähler aus dem Panel anlegen** für Strom-, Gas- oder Wasserverträge ohne Verbrauchssensor: ein Zahl-Helfer für die Ablesungen und ein Template-Sensor mit Langzeitstatistik, beides echte Home-Assistant-Helfer, dem Vertrag zugeordnet (nicht für HT/NT).
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.43.0-beta.4] - 2026-11-27

### Hinzugefügt

- **Zähler im Panel anlegen:** Ein Strom-, Gas- oder Wasservertrag ohne Verbrauchssensor hat in seinen Details (Tab Verträge, Administratoren) den Button **Zähler anlegen**. Er legt zwei **echte Helfer in Home Assistant** an und ordnet sie dem Vertrag zu: einen Zahl-Helfer „<Name> Ablesung“ für die Ablesungen (angelegt wie in den Helfer-Einstellungen, Startwert = aktueller Zählerstand) und einen Template-Sensor „<Name>“ mit `total_increasing`, Geräteklasse und Einheit des Vertrags (Gas `gas`, Wasser `water`, Strom/kWh `energy`), der die Langzeitstatistik führt. Vorgeschlagen wird als Name die Zählerart und das Objekt, z. B. „Gaszähler Bahnhofstraße“, änderbar. Die Helfer gehören zu Home Assistant: Sie und ihre Statistik bleiben, wenn der Vertrag gelöscht oder Tariffy entfernt wird, und ein Folgevertrag kann denselben Zähler nutzen. Danach funktionieren „Zählerstand erfassen“, „Verlauf importieren“ und „Ablesung korrigieren“ wie bei jedem Zähler. Nicht für Strom mit Zweitarif (HT/NT). Neue WebSocket-Befehle `tariffy/zaehler_vorschlag` und `tariffy/zaehler_anlegen`.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.43.0-beta.3] - 2026-11-27

### Geändert

- Zurückgenommen: Die Änderung aus `1.43.0-beta.2` (Abschläge als Kosten bisher bei Verbrauchsverträgen ohne Verbrauchssensor) ist rückgängig gemacht; solche Verträge zeigen wieder keine Kosten bisher. Stand wie `1.43.0-beta.1`.

## [1.43.0-beta.2] - 2026-11-27

### Geändert

- **Verbrauchsverträge ohne Verbrauchssensor** (z. B. Gas ohne Zähler in Home Assistant) zählen jetzt mit ihren **bis heute fälligen Abschlägen** als Kosten bisher, gekennzeichnet mit „aus den Abschlägen (kein Verbrauch gemessen)“: im Tab Kosten (Tabelle, Kostenaufteilung und Jahresansicht), in der Kachel „Kosten bisher“ und auf der Karte der Übersicht sowie in den Vertragsdetails. Bisher hatten sie dort gar keine Kosten. Mit Verbrauchssensor ändert sich nichts.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.43.0-beta.1] - 2026-11-26

### Hinzugefügt

- **Objekte** für Verträge mehrerer Häuser, Wohnungen oder Ferienhäuser: Jeder Vertrag und alle Kosten gehören zu genau einem Objekt. Das Panel zeigt nur die Verträge eines Objekts (Übersicht, Kosten, Verträge, Historie; Summen je Objekt) und hat oben einen **Umschalter**. Beim Öffnen zeigt es immer das **Default-Objekt**. Administratoren verwalten die Objekte über den Stift neben dem Umschalter: anlegen, umbenennen, eigenes Icon, **als Default** setzen, löschen (ein Objekt mit Verträgen erst nach der Wahl, wohin seine Verträge kommen; das letzte Objekt bleibt immer).
- **Neuer Vertrag und Bearbeiten:** Ab zwei Objekten hat der erste Schritt des Formulars das Feld **Objekt**, vorbelegt mit dem im Panel gewählten Objekt. Beim Bearbeiten lässt sich ein Vertrag in ein anderes Objekt verschieben.
- **Update:** Das erste Objekt („Zuhause“) wird von selbst angelegt, ist Default und bekommt **alle vorhandenen Verträge** (fest im Vertrag gespeichert, sie wandern also nicht mit, wenn später ein anderes Objekt Default wird). Mit nur einem Objekt sieht alles aus wie bisher, bis auf den Objektnamen oben im Panel.
- Sensoren haben das Attribut `objekt` (Name des Objekts); mit mehreren Objekten nennen Benachrichtigungen das Objekt vor dem Vertrag („Ferienwohnung · Strom“). Ein Folgevertrag bleibt im Objekt.
- **Sicherung:** Die Datei enthält die Objekte; beim Wiederherstellen werden fehlende Objekte angelegt und jeder Vertrag kommt in sein Objekt. Ein Vertrag mit gleichem Namen und gleicher Sparte in einem anderen Objekt gilt als eigener Vertrag. Ältere Sicherungen landen im Default-Objekt.
- Neue WebSocket-Befehle `tariffy/objekt_save`, `tariffy/objekt_delete`, `tariffy/objekt_default` (Administratoren) und `tariffy/objekt_aktiv`; `tariffy/contracts` und `tariffy/subscribe` senden zusätzlich `objekte` und `default_objekt`. Die Objekte stehen in `.storage/tariffy.objekte`.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.42.0] - 2026-11-26

Dieses Release fasst die Betas `1.42.0-beta.1` bis `1.42.0-beta.4` zusammen. **Bestehende Verträge laufen ohne jede Änderung weiter.**

### Hinzugefügt

- **Neue Sparte „Hauskosten“** (übernommen aus dem Original, weskona/tariffy 1.33.0): Abfallgebühren, Straßenreinigung, Niederschlagswasser, Grundsteuer, Schornsteinfeger, Winterdienst und Ähnliches als Pauschalvertrag mit freiwilliger Art (aus der Liste oder eingetippt), mit Preisänderungen, zählt in den Summen, eigene Gruppe mit Haus-Icon.

### Behoben

- **Lange Namen laufen auf dem Handy nicht mehr unter den Betrag:** lange Wörter werden in der Sprache des Panels getrennt.

### Geändert (intern)

- Das Panel ist aufgeteilt in das Element, Texte, Icons, Styles und ein Modul je Tab bzw. Bereich, alle geladen mit der Version des Panels.
- Berechnungen in eigenen Modulen ohne Home Assistant (`werte.py`, `preise.py`, `prognose.py`, `abschlaege.py`); die WebSocket-Befehle des Panels in `websocket.py`.
- Browser-Test im CI (jeder Tab, jeder Dialog, lange Namen); `UPSTREAM.md` hält den Abgleich mit dem Original fest.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.42.0-beta.4] - 2026-11-26

### Behoben

- **Lange Namen laufen nicht mehr unter den Betrag** in der Übersicht und der Vertragsliste auf dem Handy (z. B. „Elementarschadenversicherung“ oder ein Name in Großbuchstaben neben „28,21 € / Monat“). Lange Wörter werden jetzt in der Sprache des Panels getrennt und, falls das nicht reicht, umbrochen. Der Browser-Test im CI prüft das mit langen Namen von 320 bis 1280 px. Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.42.0-beta.3] - 2026-11-25

### Hinzugefügt

- **Neue Sparte „Hauskosten“** (übernommen aus dem Original, weskona/tariffy 1.33.0) für die laufenden Kosten rund ums Haus ohne Zähler: Abfallgebühren, Straßenreinigung, Niederschlagswasser (Regenwassergebühr), Grundsteuer, Schornsteinfeger, Winterdienst und Ähnliches. Ein normaler **Pauschalvertrag** (Zahlweise, Betrag je Zahlung, Beginn, Ende, Erinnerung, Einmalposten, Verlängern, Folgevertrag) mit einer zusätzlichen, freiwilligen **Art**: aus der Liste wählen **oder selbst eintippen** (z. B. „Gartenabfall“). In dieser Version gehen bei Hauskosten auch **Preisänderungen** (z. B. die neuen Abfallgebühren ab 1. Januar). Hauskosten **zählen in den Summen** und haben in der Übersicht und in der Vertragsliste eine eigene Gruppe mit Haus-Icon; die Art steht unter dem Namen und in den Details. Hat ein Wasservertrag schon die Niederschlagswassergebühr, braucht es dafür keinen eigenen Hauskosten-Vertrag (sie würde doppelt zählen).
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.42.0-beta.2] - 2026-11-25

### Geändert

Interner Umbau; an Anzeige und Berechnung ändert sich nichts. Geprüft mit allen Tests, den unveränderten Panel-Daten aus dem echten Backend und einem Vergleich des gezeichneten Panels (jeder Tab, jeder Dialog) mit 1.42.0-beta.1.

- **Panel: ein Modul je Tab bzw. Bereich** (Übersicht, Kosten, Verträge, Historie, Sicherung, Formulare, Änderungen am Vertrag, Zählerstände, Dokumente), geladen mit der Version des Panels wie Texte und Styles. Nach dem Update die Browserseite einmal neu laden (Strg+F5).
- **Berechnungen in eigenen Modulen** ohne Home Assistant: `werte.py`, `preise.py` (Preisänderungen), `prognose.py` (saisonale Prognose), `abschlaege.py` (Abschläge, Einmalposten, Boni). Der Coordinator ruft sie auf.
- **WebSocket-Befehle des Panels in `websocket.py`**; `panel.py` registriert nur noch das Panel.
- **Browser-Test im CI**: jeder Tab auf Deutsch und Englisch, breit und schmal, hell und dunkel, und jeder Dialog des Panels; jeder Fehler im Browser lässt den Build scheitern.
- **`UPSTREAM.md`** hält fest, bis zu welcher Version des Originals (weskona/tariffy) verglichen wurde, was übernommen wurde und was offen ist.

## [1.42.0-beta.1] - 2026-11-25

### Geändert

- **Das Panel ist in mehrere Dateien aufgeteilt** (intern, an Anzeige und Funktion ändert sich nichts): der Code (`tariffy-panel.js`), die Texte auf Deutsch und Englisch (`tariffy-i18n.js`), die Icons (`tariffy-icons.js`) und die Styles (`tariffy-style.js`). Die Teile werden mit der Version des Panels in der Adresse geladen, damit ein Browser nach einem Update nie neuen Code mit alten Texten mischt; das Panel ist sofort definiert und zeichnet sich, sobald seine Teile da sind, und zeigt einen Fehler statt leer zu bleiben, wenn ein Teil nicht geladen werden kann. Gleicher Aufbau wie im Original (weskona/tariffy 1.32.0), das erleichtert spätere Übernahmen von dort.
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.41.1] - 2026-11-25

### Hinzugefügt

- Der Sensor **Wasserpreis (Gesamt)** hat die einzelnen Gebühren als Attribute: `frischwasser`, `abwasser`, `grundpreis_monat`, `niederschlag_gebuehr`, `niederschlag_flaeche`. Damit lassen sie sich in Automationen verwenden, z. B. um sie mit der Gebührenseite der Gemeinde zu vergleichen.

## [1.41.0] - 2026-11-25

Dieses Release fasst zusammen, was in den Betas `1.40.0-beta.1` und `1.41.0-beta.1` getestet wurde. **Bestehende Verträge laufen ohne jede Änderung weiter.** Beide Neuerungen sind freiwillig oder ändern nur das Aussehen.

### Hinzugefügt

- **Helles Design.** Das Panel folgt dem Design von Home Assistant (hell, dunkel oder automatisch); das dunkle Design bleibt unverändert. Übernommen aus dem Original (weskona/tariffy 1.32.0) und erweitert auf die Teile, die nur diese Version hat (Dokumente, Diagramme, Preisänderungen).
- **Eigenes Icon pro Vertrag.** Optionales Feld **Icon** (z. B. `mdi:car`) im Vertragsformular, gilt im Panel und für die Sensoren des Vertrags. Leer = das Icon der Sparte. Übernommen aus dem Original (weskona/tariffy 1.32.0).
- Nach dem Update die Browserseite einmal neu laden (Strg+F5).

## [1.41.0-beta.1] - 2026-11-25

### Hinzugefügt

- Enthält alles aus 1.40.0 (Ablesung korrigieren) zusätzlich zu 1.40.0-beta.1 (helles Design, eigenes Icon pro Vertrag). Nötig, weil 1.40.0 als stabile Version vor diesen Beta-Funktionen erschienen ist.

## [1.40.0] - 2026-11-25

### Hinzugefügt

- **Ablesung korrigieren** für falsch erfasste Stände ("Ablesung korrigieren" im Block "Zählerstand", Administratoren; WebSocket `tariffy/ablesungen` und `tariffy/ablesung_korrigieren`): Ablesung aus der Statistik wählen, richtigen Stand eintragen, Vorschau prüfen, korrigieren. Die Statistik wird ab dieser Ablesung neu geschrieben (Stand und Summe), ohne Zählerwechsel; der Verbrauch läuft nahtlos weiter, echte Zählerwechsel bleiben erhalten. Ist es die aktuelle Ablesung, wird auch der Helfer gesetzt und die Statistik in wenigen Minuten nachgerechnet, sobald Home Assistant den neuen Wert erfasst hat.

## [1.40.0-beta.1] - 2026-11-25

### Hinzugefügt

- **Helles Design.** Das Panel folgt dem Design von Home Assistant (hell, dunkel oder automatisch, keine eigene Einstellung; ohne Vorgabe von Home Assistant gilt die des Systems). Das dunkle Design bleibt unverändert; alle Farben des Panels stehen jetzt in Variablen mit hellem Gegenstück. Übernommen aus dem Original (weskona/tariffy 1.32.0) und erweitert auf die Teile, die nur diese Version hat (Dokumente, Diagramme, Preisänderungen).
- **Eigenes Icon pro Vertrag.** Optionales Feld **Icon** (z. B. `mdi:car`) im Vertragsformular, im Panel mit Vorschau. Gilt im Panel und für die Sensoren des Vertrags; Sensoren mit Status-Symbol (Daumen hoch/runter) behalten ihres. Leer = das Icon der Sparte. Bleibt beim Tarifwechsel erhalten und steht in der Sicherung. Übernommen aus dem Original (weskona/tariffy 1.32.0).

## [1.39.1] - 2026-11-25

### Behoben

- **Ein Pauschalvertrag mit vierteljährlicher, halbjährlicher oder jährlicher Zahlweise fiel beim Tarifwechsel auf monatlich zurück** (automatisch oder "Jetzt wechseln"). Die Zahlweise bleibt jetzt für die neue Laufzeit erhalten; das Datum der ersten Abbuchung gehörte zur alten Laufzeit und entfällt wie bisher. Verbrauchsverträge haben weiterhin keine Zahlweise. Übernommen aus dem Original (weskona/tariffy 1.32.0).
- **Das offene Panel blieb leer, nachdem ein Vertrag angelegt oder geändert wurde**, bis ein anderer Vertrag neu geladen wurde: Ein Vertrag, der gerade eingerichtet wird, gehört jetzt zur Liste, die das Panel bekommt. Übernommen aus dem Original (weskona/tariffy 1.32.0, Issue #102).

## [1.39.0] - 2026-11-25

### Hinzugefügt

- **Dokumente aus Paperless-ngx mit einem Vertrag verknüpfen** (mit der Integration [Paperless-ngx Insights](https://github.com/VexMex/paperless-ngx-Insights)): neuer Block "Dokumente" in den Vertragsdetails mit **Öffnen** (PDF-Vorschau in einem neuen Tab), **Herunterladen** und **In Paperless öffnen**. Administratoren verknüpfen ein Dokument über "Dokument verknüpfen" (Suche im Volltext oder Titel, mit dem Anbieter vorbelegt; optionale Bezeichnung wie "Vertrag" oder "Preisbrief") und können die Bezeichnung ändern oder die Verknüpfung entfernen (WebSocket `tariffy/dokument_save`, `tariffy/dokument_delete`). In den Vertragsdaten steht nur der Verweis (`_dokumente`: Dokument-ID, Titel, Datum, Bezeichnung, Adresse der Paperless-Oberfläche), nie das Dokument; Suche, Vorschau und Download laufen über Paperless-ngx Insights mit dessen eigener Rechteprüfung pro Benutzer. Die Verknüpfungen bleiben beim Bearbeiten, Verlängern und beim Tarifwechsel erhalten, stehen in der Sicherung und sind im Diagnose-Download geschwärzt. Ohne Paperless-ngx Insights ändert sich nichts.

## [1.38.2] - 2026-11-19

### Behoben

- Kein negativer Verbrauch mehr, wenn die Summe in der Statistik des Zählers mitten im Vertrag bei einem kleineren Wert neu anfängt (zum Beispiel nachdem der Verbrauchssensor neu angelegt wurde): Tariffy setzt den Verbrauch dann Zeile für Zeile aus der Statistik zusammen und überbrückt den Bruch mit dem Zählerstand. Das neue Attribut `statistik_brueche` an „Verbrauch (Bisher)" zählt die überbrückten Brüche, und das Log sagt einmal, wie man die Statistik dauerhaft repariert.

## [1.38.1] - 2026-11-18

### Behoben

- Der bisherige Verbrauch wird auch gefunden, wenn die letzte Statistikzeile des Zählers älter als drei Tage ist (ein von Hand abgelesener Zähler, dessen Sensor zwischendurch nicht verfügbar war, oder importierte Stände): Dann zählt die letzte vorhandene Zeile.
- Der Import von Zählerständen liest auch Zeitstempel mit Sekunden und Sekundenbruchteilen und ein Trennzeichen am Zeilenende (zum Beispiel den EHW+-Export `2026-11-09T17:55:55.043936;33,000;`).

## [1.38.0] - 2026-11-18

### Hinzugefügt

- **Historische Zählerstände importieren** in die Langzeitstatistik des Verbrauchssensors ("Verlauf importieren" im Block "Zählerstand", Administratoren; WebSocket `tariffy/zaehler_import`): Zeilen "Datum;Stand" einfügen oder eine CSV-Datei wählen, Vorschau prüfen, importieren. Importiert werden nur Stände vor der vorhandenen Statistik des Sensors, mit Summen, die den Verbrauch nahtlos fortsetzen; ein kleinerer Stand gilt als Zählerwechsel. Verlauf, Energie-Dashboard und Tariffy (Verbrauch, Stichtage, saisonale Prognose) nutzen die Stände danach.

## [1.37.0] - 2026-11-18

### Hinzugefügt

- **Zählerstände von Hand erfassen** für Zähler ohne digitale Anbindung: neues freiwilliges Feld "Zählerstand-Eingabe" (ein Zahl-Helfer) in den Formularen für Wasser, Strom und Gas. Das Panel zeigt dann den Block "Zählerstand" mit der letzten Ablesung und ihrem Datum und "Zählerstand erfassen" (auch als Knopf in der Vertragszeile). Ein Stand unter der letzten Ablesung wird nur mit Haken bei "Neuer Zähler" angenommen, damit ein Tippfehler nicht als Zählerwechsel zählt. Als Verbrauchssensor dient ein Template-Sensor mit Zustandsklasse "Gesamt steigend" auf diesem Helfer.

## [1.36.0] - 2026-11-18

### Hinzugefügt

- **Niederschlagswassergebühr bei Wasserverträgen**: zwei freiwillige Felder im Wasser-Formular, versiegelte Fläche (m²) und Gebühr je m² und Jahr. Fläche × Gebühr zählt als fester Monatsbetrag wie der Grundpreis in Kosten bisher, Saldo, Prognose, Kosten pro Jahr und Abschlag-Empfehlung. Das Panel zeigt sie unter "Preise".

## [1.35.0] - 2026-11-18

### Hinzugefügt

- **Preisänderungen auch bei Pauschalverträgen** (Versicherung, Internet, Mobilfunk, Streaming, Sonstiges; nicht bei Krediten): Im Panel-Block "Preisänderungen im Vertrag" gilt ab einem Datum ein neuer Betrag pro Zahlung, der Vertrag läuft weiter. Bisherige Zahlungen, der Betrag pro Zahlung, die Summe über die Laufzeit und die Gesamtkosten rechnen mit dem am jeweiligen Zahltag gültigen Betrag.

## [1.34.1] - 2026-11-18

### Behoben

- Saisonale Prognose: Der laufende, noch unvollständige Monat zählt nicht mehr zum Monatsprofil (Home Assistant liefert ihn mit den vollständigen Monaten mit); er hat den Anteil dieses Monats gesenkt.

## [1.34.0] - 2026-11-18

### Hinzugefügt

- **Einstellung für die Verbrauchsprognose bei Strom- und Gasverträgen** ("Verbrauchsprognose" im Vertragsformular): **Saisonal** verteilt den Restverbrauch nach den eigenen Monatswerten des Zählers (Durchschnitt je Kalendermonat über die Jahre in der Langzeitstatistik, an den bisherigen Verbrauch der Laufzeit angepasst), Wintermonate zählen also mit ihrem höheren Verbrauch; ohne ein volles Jahr Statistik gilt ein Standardprofil (Strom: Haushaltsprofil, Gas: Gradtagzahlen). **Letzte 30 Tage** rechnet den Verbrauch der letzten 30 Tage linear hoch; **Durchschnitt** behält den Tagesdurchschnitt seit Vertragsbeginn (das bisherige Verhalten). Prognose, Kosten zum Vertragsende, Abschlag-Empfehlung und Warnung rechnen damit; mit Preisänderungen zählt jeder Monat des Restverbrauchs mit dem dann gültigen Preis. Neue Verträge starten saisonal, bestehende behalten den Durchschnitt, bis er umgestellt wird. Das Panel zeigt die genutzte Methode unter "Verbrauch".

## [1.33.0] - 2026-11-17

### Hinzugefügt

- **Erste Abschlagszahlung bei Strom- und Gasverträgen** (freiwilliges Feld im Vertragsformular). Ist sie gesetzt, zählen die Abschläge als monatliche Abbuchungen ab diesem Tag (eine Rate zählt ab Beginn ihres Monats, mit dem dann gültigen Abschlag, Preisänderungen eingeschlossen) bis zum Vertragsende, statt tagesgenau ab Vertragsbeginn. Gezahlte Abschläge, Saldo, Prognose, Abschlag über die Laufzeit und die Abschlag-Empfehlung (verteilt auf die offenen Raten) rechnen mit diesen Abbuchungen.
- **Eine beim Bearbeiten gemerkte Abschlagsänderung lässt sich im Panel als Korrektur werten** (Block "Preisänderungen im Vertrag"): Dann gilt der aktuelle Abschlag ab Vertragsbeginn.

## [1.32.0] - 2026-11-17

### Hinzugefügt

- **Neukundenbonus und Sofortbonus werden eingerechnet.** Das vorhandene Feld "Neukundenbonus" steht jetzt für einen Bonus, der mit der Jahresrechnung verrechnet wird: Er verbessert die Prognose zum Vertragsende und senkt die Abschlag-Empfehlung für die Restlaufzeit (und zählt für die Abschlag-Warnung); der Saldo heute bleibt gleich. Das neue Feld **Sofortbonus** ist ein schon ausgezahlter Bonus: Er senkt nur die Gesamtkosten des Vertrags. Beim Tarifwechsel kommen beide in den Historien-Eintrag der Laufzeit (Kosten gesenkt, Saldo mit Neukundenbonus) und gehen nicht auf den Folgevertrag über. Das Panel zeigt beide unter "Preise".

## [1.31.0] - 2026-11-17

Eigene Version (Fork von weskona/tariffy 1.30.0).

### Hinzugefügt

- **Preisänderungen im laufenden Strom- oder Gasvertrag.** Im Panel (Block "Preisänderungen im Vertrag", Administratoren) lassen sich ab einem Datum ein neuer Arbeitspreis, Grundpreis und/oder Abschlag eintragen; der Vertrag läuft mit gleichem Beginn, Ende und Zähler weiter. Kosten bisher, Saldo, gezahlte Abschläge, die Prognose zum Vertragsende und die Abschlag-Empfehlung rechnen je Zeitabschnitt mit dessen Preisen. Der Verbrauch bis zum Stichtag kommt aus der Langzeitstatistik (oder einem optionalen Zählerstand am Stichtag). Eine geplante Änderung zählt sofort in der Prognose. Die Preis-Sensoren zeigen den heute gültigen Wert; der Arbeitspreis-Sensor listet die Änderungen als Attribute. Verträge ohne Preisänderung bleiben unverändert.

## [1.30.0] - 2026-11-16

Dieses Release fasst alles zusammen, was in den Betas `1.30.0-beta.1` und `1.30.0-beta.2` getestet wurde. **Bestehende Verträge laufen ohne jede Änderung weiter.** Die neue Sparte ist freiwillig; neue Sensoren gibt es nur für Kredite.

### Added

- **Neue Sparte "Kredit / Finanzierung"** (gewünscht in #61) für Annuitätendarlehen, Ratenkredite und Autofinanzierungen. Ein Kredit läuft **getrennt von den Verträgen**: Er hat im Panel eine eigene Gruppe (Übersicht, Kosten, Verträge) und zählt nicht in die Summen der Verträge und nicht in die Kostenaufteilung. Im Formular trägst du die Kreditsumme, den **Sollzins** und/oder den **effektiven Jahreszins**, die Laufzeit in Monaten, die Zahlweise (monatlich bis jährlich) und freiwillig die **Rate** (leer = Tariffy rechnet die Annuität aus; eine Rate, die nicht zum Zins passt, wird gemeldet), eine **Schlussrate / einen Restwert** und das **Datum der ersten Rate** ein (leer = ein Zahlungsintervall nach dem Beginn, bei monatlicher Zahlung: Ende des ersten Monats).
- Tariffy rechnet den **Tilgungsplan**: die **Restschuld**, **Gezahlt bisher** (Zinsen und Tilgung), die **Restsumme** bis zum Ende, Zinsen bisher und über die ganze Laufzeit, die gezahlten Raten, die nächste Rate mit der Aufteilung in Zins und Tilgung und den Fortschritt der Tilgung. Ein Kredit hat vier Sensoren (**Restschuld**, **Gezahlt bisher**, **Restsumme**, **Zinsen bisher**); andere Verträge bekommen keine.
- **Anschlussfinanzierung** mit dem vorhandenen Symbol "Vertrag verlängern": Die Restschuld wird als neue Summe vorgeschlagen, dazu neuer Zins und neue Laufzeit; die bisherige Laufzeit kommt in die Historie. Nicht enthalten: Sondertilgungen und ein wechselnder Zins innerhalb der Laufzeit.

### Changed

- **Der Block "Außenzähler" eines Wasservertrags** steht unter den anderen Blöcken, über die ganze Breite, mit den Zählern in mehreren Spalten nebeneinander (bis zu zehn passen). Die Aufteilung des Wassers (Gartenwasser, abwasserpflichtiger Verbrauch und die beiden Kosten) steht im Block "Verbrauch", neben "Bisher" und "Kosten bisher".

### Fixed

- **Außenzähler und Einmalposten ragten in den Vertragsdetails aus ihrer Spalte.** Eine lange Entity-ID eines Außenzählers schob die Werte aus dem Block heraus und über den Nachbarblock. Namen und Entity-IDs brechen jetzt um, auch eine lange Bezeichnung eines Einmalpostens bricht um.

## [1.29.1] - 2026-11-16

### Fixed

- **Beim Bearbeiten eines Vertrags gingen seine Einmalposten und seine Außenzähler verloren.** Das Speichern des Formulars "Vertrag bearbeiten" (im Panel oder in Home Assistant unter "Neu konfigurieren") hat die Einmalposten (Bonus, Rechnung) und die Außenzähler eines Wasservertrags entfernt, weil sie nicht auf der Liste der Werte standen, die eine Bearbeitung behält. Sie bleiben jetzt erhalten. Auch ein Tarifwechsel behält die Einmalposten des Vertrags. Verträge, die nie Einmalposten oder Außenzähler hatten, sind nicht betroffen. Wenn du mit 1.29.0 Posten oder Zähler eingetragen und den Vertrag danach bearbeitet hast, trage sie bitte neu ein.

## [1.29.0] - 2026-11-16

Dieses Release fasst alles zusammen, was in den Betas `1.28.0-beta.1` bis `1.28.0-rc.9` und `1.29.0-beta.1` bis `1.29.0-beta.3` getestet wurde (es gibt keine stabile 1.28.0; die Nummerierung geht bei 1.29.0 weiter, weil GitHub Nummern über 9 falsch sortiert, siehe "Beta-Releases" in der Dokumentation). **Bestehende Verträge laufen ohne jede Änderung weiter.** Alles Neue ist freiwillig und steht in den Vertragsdaten; neue Sensoren gibt es nur dort, wo es unten steht. Einige Zahlen ändern sich bei bestehenden Verträgen, sie stehen unter "Changed" und "Fixed".

### Added

- **Vertragshistorie und Archiv.** Wenn der Folgevertrag übernimmt, wird die alte Laufzeit gesichert (Zeitraum, Anbieter, Tarif, Preise, Abschlag, Kosten, Verbrauch und Saldo zum Ende; bis zu 50 Laufzeiten). Der neue Tab **Historie** zeigt die Laufzeiten unter jedem Vertrag. Ein abgelaufener Vertrag ohne Folgevertrag trägt das Badge **Abgelaufen** und lässt sich im Tab "Verträge" **archivieren** (und zurückholen); es wird nichts gelöscht und nichts von allein archiviert.
- **Alte Verträge von Hand eintragen** im Tab Historie (Administratoren): Verbrauch, Kosten, gezahlte Abschläge und Saldo werden aus den Langzeitstatistiken des Zählers automatisch ermittelt, und jeder Wert lässt sich selbst eintragen.
- **Sicherung und Wiederherstellung.** Der neue Tab **Sicherung** lädt alle Verträge als Datei herunter und stellt Verträge aus so einer Datei wieder her (nur Verträge, die es noch nicht gibt; die Datei wird streng geprüft; sie enthält persönliche Daten). **Gelöschte Verträge bleiben 30 Tage erhalten** und lassen sich zurückholen.
- **Der Name eines Vertrags lässt sich ändern**, beim Bearbeiten.
- **Zahlweise und Jahreswerte bei Pauschalverträgen** (monatlich, vierteljährlich, halbjährlich, jährlich) und eine optionale **erste Abbuchung**. Intern bleibt der Betrag pro Monat die Basis, bestehende Verträge bleiben also genau wie sie sind.
- **Pauschalverträge verlängern** (Versicherung, Internet, Mobilfunk, Streaming, Sonstiges) mit neuem Beginn, Ende und Betrag; die alte Laufzeit kommt in die Historie. Gedacht für einen Beitrag, der jedes Jahr steigt.
- **Gesamtkosten über alle Laufzeiten** eines Vertrags (Kachel, Zeile, Details, Tab Historie).
- **Einmalposten pro Vertrag** (Wechselbonus positiv, Maklerhonorar negativ): sie verändern den Saldo bisher und die Gesamtkosten.
- **Kostenaufteilung im Tab "Kosten"**: ein Ringdiagramm je Sparte (oder je Vertrag), umschaltbar zwischen "Kosten bisher" und "Pro Jahr", mit Jahresauswahl und einem Balken für Verbrauchs- gegen Pauschalverträge.
- **Kündigungsfrist und Mindestlaufzeit** pro Vertrag (freiwillig, in Monaten). Mit Kündigungsfrist zählt die Kündigungs-Erinnerung ab dem letzten Kündigungstag: Kündigungsfrist 3 Monate und Erinnerung "3 Monate vorher" heißt, die Meldung kommt 6 Monate vor dem Vertragsende. Ohne Kündigungsfrist ändert sich nichts.
- **Mehr Angaben bei Versicherungen**: Art der Versicherung und, bei einer Kfz-Versicherung, Kennzeichen, Kilometerstand und erlaubte Kilometer. Das Formular fragt nur nach dem, was zur Art passt.
- **Neue Sparte "Streaming"** für Abos (eine Pauschal-Sparte mit eigenem Symbol).
- **Außenzähler für einen Wasservertrag** (Garten, Pool, Bewässerung): Wasser über so einen Zähler wird ohne Abwasser berechnet (abwasserpflichtiger Verbrauch = Hauptzähler − Außenzähler, optional eigener Preis). Kosten, Prognose und empfohlener Abschlag rechnen mit dem gewichteten Preis. Ein Vertrag **mit** Außenzähler bekommt vier zusätzliche Sensoren; **Verträge ohne Außenzähler bekommen keinen neuen Sensor und keine andere Zahl**.
- Das Panel zeigt die Karten der Pauschalverträge auf breiten Bildschirmen vier nebeneinander.

### Changed

- **Die "Kosten bisher" von Pauschalverträgen zählen die gebuchten Raten** statt eines Anteils der Tage: Jede Rate zählt am Tag der Zahlung, eine monatliche Rate ab dem ersten Tag ihres Monats (17,99 € im Monat seit dem 1. April zeigen am 13. November 143,92 €, acht Raten). Die Jahreswerte, der Abschlag und alles bei Verbrauchsverträgen bleiben unverändert.

### Fixed

- **Ein Zähler, der in Wh oder MWh meldet, ergab einen 1000-fach zu hohen (oder zu niedrigen) Verbrauch.** Die Einheit des Verbrauchssensors wird jetzt gelesen und der Verbrauch in kWh gerechnet (Wh ÷ 1000, MWh × 1000); kWh und jede andere Einheit bleiben genau wie sie sind. Ein Template-Sensor als Umweg ist nicht mehr nötig. Gemeldet in #74.
- **Die "Kosten bisher" waren 0,00 €, wenn der Abschlag erst nach dem Anlegen des Vertrags eingetragen wurde.** Betroffene Verträge werden von allein korrigiert.
- Die Liste eines Auswahlfelds in den Dialogen des Panels war in manchen Browsern unlesbar, und Datumsfelder ragten auf dem iPhone aus dem Dialog.

## [1.27.3] - 2026-11-11

### Behoben

- **Das Seitenleisten-Panel war leer, wenn man nur Verträge einer Art hat** (zum Beispiel nur einen Strom-, Gas- oder Wasservertrag, oder nur Pauschalverträge wie Internet oder Mobilfunk). Die Übersicht brach mit „Failed to execute 'appendChild' on 'Node'" ab, weil sie eine Gruppe ohne Verträge einfügen wollte. Das Panel überspringt leere Gruppen jetzt. Gemeldet in #50.

## [1.27.2] - 2026-11-10

### Hinzugefügt

- **Diagnose-Download.** In Home Assistant unter Einstellungen > Geräte & Dienste > Tariffy > Menü des Vertrags > „Diagnose herunterladen" gibt es eine Datei mit den Einstellungen, den zuletzt berechneten Werten, ob das letzte Update geklappt hat, wie der Verbrauch ermittelt wurde (manueller Startwert oder Statistik, mit den Rohwerten) und dem Zustand des Zählersensors. Kundennummer, Zählernummer, Marktlokation (MaLo-ID) und Benachrichtigungsziel sind geschwärzt. Diese Datei bitte an eine Fehlermeldung anhängen.
- **Eine Zeile im Log, wenn der Verbrauch unbekannt wird.** Kann „Verbrauch (Bisher)" nicht berechnet werden, schreibt Tariffy eine Warnung mit dem Grund in das Home-Assistant-Protokoll (ohne Debug-Protokollierung), und eine Info-Zeile, sobald er wieder bekannt ist. Solange der Zustand gleich bleibt, wird nichts geloggt, das Protokoll läuft also nicht voll.

## [1.27.1] - 2026-11-10

### Behoben

- **Verbrauchs- und Guthaben-Sensoren fielen zeitweise auf "Unbekannt", wenn ein "Zählerstand bei Vertragsbeginn" eingetragen war und der Zähler kurz nicht verfügbar war** (Wasser, Gas, Strom, auch das Niedertarif-Register beim Zweizählertarif). Mit manuellem Startwert wurde nur der Live-Zustand des Zählers gelesen. Ist er `unavailable` oder `unknown`, wird jetzt der zuletzt aufgezeichnete Statistikwert verwendet. Ohne jeden Messwert bleiben die Sensoren wie bisher unbekannt. Gemeldet in #46.

## [1.27.0] - 2026-11-07

### Added

- **Seitenleisten-Panel "Tariffy".** Ein neuer Eintrag in der Seitenleiste zeigt alle Verträge auf einen Blick, mit Live-Werten, auf Deutsch und Englisch (dunkles, kartenbasiertes Design, kompakte aufklappbare Ansicht auf dem Handy). Es hat drei Ansichten: die **Übersicht** (vier Kopfkacheln mit den Abschlägen pro Monat, den Kosten bisher, der Prognose zum Vertragsende und den nächsten Terminen; darunter die Verbrauchsverträge und die Pauschalverträge mit je einer Karte), die **Kosten** (zwei Tabellen mit Summen) und die **Verträge** (Liste mit allen Details). Das Panel wird von der Integration mitgeliefert, nutzt die Systemschrift, braucht keinen Build-Schritt und keine zusätzlichen Entitäten. Alle, die Home Assistant benutzen dürfen, sehen die Werte; Kundennummern, Zählernummern, MaLo-ID und Benachrichtigungsziel werden nie an das Panel gesendet. Lässt sich das Panel nicht einrichten, steht eine Warnung im Log und die Integration arbeitet wie bisher. Siehe `docs/wiki/Panel.md` (deutsch) und `docs/wiki/English.md`.
- **Administratoren können Verträge im Panel bearbeiten**, im Tab "Verträge": die Abschlag-Warnung und die Kündigungs-Erinnerung bestätigen, den Folgevertrag planen, bearbeiten oder entfernen, einen Vertrag bearbeiten, einen neuen Vertrag anlegen und einen löschen. Alles läuft über die vorhandenen Dialoge von Home Assistant (Optionen, Neu konfigurieren, Einrichtung), Prüfung und Speicherung bleiben also unverändert, und jede Aktion fragt ein zweites Mal nach (zum Löschen muss der Vertragsname getippt werden). Ein "Jetzt wechseln" bietet das Panel nicht an: Der Vertrag wechselt am geplanten Datum von selbst. Benutzer ohne Administratorrechte sehen nur die Werte; das Backend prüft die Rechte zusätzlich.
- Die Vertragsdaten enthalten die bis heute fälligen Abschläge (`abschlag_bisher_gezahlt`; endet am Vertragsende und berücksichtigt eine Abschlagsänderung). Das ist nur ein Wert für das Panel: kein neuer Sensor, bestehende Installationen bekommen keine neuen Entitäten.

### Changed

- Deckt das Guthaben die Kosten bis zum Vertragsende schon ab, zeigt das Panel "Kein Abschlag nötig: Das Guthaben deckt die Kosten bis Vertragsende" statt einer negativen Empfehlung; sonst steht dort "Abschlag auf ... pro Monat erhöhen" oder "Abschlag könnte auf ... pro Monat sinken". Der Sensor "Abschlag-Anpassung (empfohlen)" selbst ist unverändert.
- Das Panel nennt "Saldo bisher" jetzt "Saldo heute" und erklärt, wenn der Saldo heute und die Prognose in verschiedene Richtungen gehen (zum Beispiel Rückstand heute, Guthaben am Ende).
- Pauschalverträge (Internet, Mobilfunk, Versicherung, Sonstiges) haben eigene Karten und eine eigene Tabelle. Ihre Kosten bisher sind die bis heute fälligen Abschläge.
- CI: Der Release-Workflow läuft auch auf dem Branch `beta` und veröffentlicht Vorabversionen wie `1.27.0-rc.1` (nie als "latest" markiert, damit HACS sie nur Nutzern anbietet, die Beta-Versionen eingeschaltet haben). Stabile Releases von `main` funktionieren wie bisher. Siehe `docs/beta-releases.md`.

### Fixed

- Beim Löschen eines Vertrags (im Panel oder in Home Assistant) werden jetzt auch seine offenen Kündigungs- und Abschlag-Benachrichtigungen entfernt. Bisher blieben sie dauerhaft in der Benachrichtigungsliste.
- Das Dropdown "Kündigungs-Erinnerung" zeigt "3 Monate vorher" statt einer nackten "3" (die Texte gab es schon, sie waren nur nicht verbunden). Die gespeicherten Werte bleiben unverändert.

## [1.26.7] - 2026-11-06

### Fixed

- **Beim Neukonfigurieren eines Vertrags gehen die Werte, die die Integration selbst führt, nicht mehr verloren.** Der Dialog "Neu konfigurieren" von Home Assistant ersetzt die gespeicherten Vertragsdaten durch das, was seine Formulare enthalten. Die Formulare enthalten die eigenen Werte der Integration nicht, deshalb kam nach jedem Neukonfigurieren eine bestätigte Kündigungs-Erinnerung oder Abschlag-Warnung wieder, eine schon gesendete Push-Nachricht konnte erneut gesendet werden, und der Verbrauch der letzten Laufzeit (Grundlage des empfohlenen Abschlags nach einem Tarifwechsel) ging verloren. Diese Werte bleiben jetzt erhalten. Die Kündigungs-Erinnerung beginnt nur dann neu, wenn sich Vertragsende oder Vorlaufzeit ändern. Sonst ändert sich nichts: Alle Felder der Formulare werden genau wie bisher gespeichert.

## [1.26.6] - 2026-11-05

### Behoben

- **„Guthaben/Nachzahlung (Vertragsende)“ (und damit die Abschlag-Warnung) war nach einer Abschlagsänderung mitten im Vertrag zu optimistisch.** Die Prognose nahm den aktuellen Abschlag für die ganze Laufzeit an, obwohl „Guthaben/Nachzahlung (Bisher)“ und die Abschlag-Empfehlung den früheren, anderen Abschlag bis zum Änderungsdatum richtig mitzählten. Beispiel: Abschlag im Juli von 40 € auf 100 € erhöht, der Sensor zeigte zum Vertragsende ein Guthaben, obwohl der Saldo bisher negativ war. Die Prognose rechnet jetzt mit den bisher tatsächlich gezahlten Abschlägen plus dem aktuellen Abschlag für die Restlaufzeit. Bei Verträgen, deren Abschlag nie geändert wurde, ist der Wert exakt derselbe wie bisher. „Abschlag (Vertragslaufzeit)“ bleibt der reine Zahlungsplan (Abschlag × Laufzeit).

### Geändert

- CI: Der Release-Workflow läuft jetzt auch auf dem Branch `beta` und veröffentlicht Versionen wie `1.27.0-beta.1` als GitHub-Pre-Release (nie als „latest“). HACS bietet sie nur Nutzern an, die Beta-Versionen aktiviert haben. Stabile Releases aus `main` funktionieren wie bisher. Siehe `docs/beta-releases.md`.

## [1.26.5] - 2026-11-05

### Behoben

- Fiel ein Tarifwechsel in den ersten Refresh nach einem Home-Assistant-Start, wurde der Verbrauch der beendeten Laufzeit nicht eingefroren, der neue Vertrag hatte dann keinen „Verbrauch (Letzte Laufzeit)“ und keinen empfohlenen Abschlag. Der Zählerstand zum Vertragsbeginn wird nun auch in diesem Fall gelesen. Verträge mit manuell eingetragenem Startwert bleiben unverändert.
- Nach einem Tarifwechsel (automatisch zum Stichtag oder über den Button „Jetzt wechseln“) lädt die Integration wieder neu, wie vor 1.26.3. Seit 1.26.3 wurde der Sensorsatz (Nachttarif, Staffelpreise) nach einem Wechsel nicht mehr neu aufgebaut. Ein Folgevertrag mit anderen Merkmalen bekam seine Sensoren daher erst nach einem Neustart von Home Assistant.

### Geändert

- Automatisierte Tests für Kosten- und Prognoseberechnung, Tarifwechsel, Kündigungserinnerung und Abschlag-Warnung ergänzt, inklusive Regressionstest für die fehlenden Sensoren nach einem Tarifwechsel. Die CI führt sie bei jedem Push und Pull Request aus.

## [1.26.4] - 2026-11-05

### Geändert

- `manifest.json` deklariert jetzt `recorder` in `after_dependencies`, da die Integration die Long-Term Statistics liest.
- Der Coordinator übergibt seinen Config Entry nun an `DataUpdateCoordinator` (`config_entry=`), wie es neuere Home-Assistant-Versionen erwarten.
- Eine ungenutzte Variable und zwei ungenutzte Imports entfernt.
- CI: `ruff` (nur Korrektheitsregeln) und die offizielle `hassfest`-Prüfung ergänzt.

## [1.26.3] - 2026-11-05

### Behoben

- **HA-Core-Warnung „custom integration 'tariffy' has an update listener and should use it for scheduling a reload"** (funktioniert ab Home Assistant 2026.12.0 nicht mehr, [#2](https://github.com/weskona/tariffy/issues/2)): der manuelle Update-Listener wurde durch `OptionsFlowWithReload` ersetzt, das Speichern des Options-Flows lädt den Eintrag weiterhin neu. Interne Datenänderungen (manueller Wechsel, Bestätigen von Kündigung/Abschlag-Warnung) lösen nun einen Coordinator-Refresh statt eines vollständigen Reloads aus. Mindestversion von Home Assistant in `hacs.json` auf 2025.8.0 angehoben.

## [1.26.2] - 2026-08-25

### Behoben

- **Preisfelder haben ihre konfigurierte Schrittweite stillschweigend ignoriert**: der interne Helfer `_preis()`, den rund zwei Dutzend Preisfelder im Config Flow nutzen (Arbeitspreise, Grundpreis, Abschlag, Abschlag-Warnschwelle), nahm zwar einen `step`-Parameter entgegen, gab ihn aber nie an den zugrundeliegenden Zahlen-Selector weiter — jedes Preisfeld nutzte immer die generische Schrittweite `"any"`, unabhängig von der eigentlich vorgesehenen Genauigkeit (z. B. 0,0001 für Arbeitspreise, 0,01 für Grundpreis/Abschlag, 1,0 für die Warnschwelle). Nutzt jetzt die übergebene Schrittweite — mit einer Ausnahme: die acht Arbeitspreis-Felder mit gewünschter Schrittweite 0,0001 bleiben bei `"any"`, weil Home Assistants `NumberSelector` jede Schrittweite unter 0,001 hart ablehnt (wirft beim Aufbau des Formulars, rundet nicht einfach) — es gibt dafuer schlicht keinen gueltigen feineren Wert. Grundpreis/Abschlag/Warnschwelle (0,01/1,0) bekommen jetzt korrekt eine echte Schrittweite.
- **"Nächster Vertrag" hatte keine NT-Felder für Zweizählertarif-Verträge (HT/NT)**: der Options-Flow zum Planen eines kommenden Tarifwechsels zeigte nur ein einzelnes Feld "Arbeitspreis neu" — auch für die Zweizählertarif-Sparte, die Hoch- und Niedertarif unabhängig erfasst. Ein Tarifwechsel für das NT-Register liess sich damit nicht planen. Ergänzt: "Arbeitspreis neu, Niedertarif / NT", "Verbrauchssensor neu, Niedertarif / NT" und "Zählernummer neu, Niedertarif / NT" — nur bei HT/NT-Verträgen sichtbar, direkt nach dem bestehenden Arbeitspreis-Feld.
- **Englische Übersetzungen waren massiv unvollständig — 311 von 470 Keys fehlten**: `translations/en.json` wurde nie mit `strings.json` synchron gehalten (die deutsche Datei, `translations/de.json`, hatte vollständige Parität). Komplett gefehlt haben: die gesamten Einrichtungsschritte "Wasser" und "Strom (Zweizählertarif, HT/NT)", die meisten Feld-Beschriftungen für Staffelpreise und Tag/Nacht-Tarife, jede einzelne Feld-Beschreibung (`data_description`) in allen Schritten, sowie zwei Dropdown-Options-Texte (die HT/NT-Sparte selbst und alle drei Abwasser-Preismodell-Optionen) — all das zeigte statt lesbarem Text nur den rohen internen Key. Aus `strings.json` (der massgeblichen englischen Quelle) ergänzt, ohne die 159 bereits korrekten Keys anzufassen — beide Dateien haben jetzt identische Struktur und Key-Menge. Zusätzlich zwei verwaiste Übersetzungs-Keys (`prognose`, `geschaetzte_jahreskosten`) aus `strings.json` entfernt, die von keinem Sensor im Code mehr referenziert werden.

## [1.26.1] - 2026-08-07

### Hinzugefügt

- **Zweizählertarif-Sparte (HT/NT — Hochtarif/Niedertarif)**: neue Sparte „Strom (Zweizählertarif, Hoch-/Niedertarif)" für einen echten Zweiregister-Stromzähler. Fügt einen zweiten Arbeitspreis, zweiten Verbrauchssensor, zweiten manuellen Zählerstand-Override und zweite Zählernummer für das Niedertarif-Register hinzu — komplett unabhängig vom Hochtarif-Register erfasst (eigener Long-Term-Statistics-Offset, eigener manueller Override-Fallback). Die bestehenden kombinierten Sensoren (Kosten/Guthaben/Prognose Bisher usw.) funktionieren wie bei jedem anderen Stromvertrag weiter — der Verbrauch beider Register wird summiert, und der von allen nachgelagerten Formeln verwendete Arbeitspreis wird automatisch zu einem gewichteten Durchschnitt beider Tarife. Vier neue eigene Sensoren zeigen die Aufschlüsselung je Register: Verbrauch Hochtarif/Niedertarif (Bisher) und Kosten Hochtarif/Niedertarif (Bisher) — Letztere sind die reinen verbrauchsbasierten Kosten dieses Registers, ohne Grundpreis-Anteil.

## [1.25.1] - 2026-07-30

### Behoben

- **"Verbrauch (Bisher)" konnte durch eine Anomalie in Home Assistants eigener Recorder-
  `sum`-Langzeitstatistik plötzlich einen viel zu hohen Wert zeigen**, obwohl der rohe
  Zählerstand des Sensors durchgehend korrekt und unauffällig weiterlief (beobachtet: die
  `sum`-Statistik sprang nach einem HA-Neustart innerhalb einer Stunde auf etwa das Doppelte,
  während sich der tatsächliche Zählerstand im selben Zeitraum nur um 0,1 kWh änderte). Die
  Berechnung liest jetzt zusätzlich zur `sum`-Statistik auch den zugehörigen rohen `state`-Wert
  mit und vergleicht beide: bleibt der aktuelle Zählerstand seit Vertragsbeginn nicht unter den
  Anfangswert gefallen (der Normalfall, kein echter Reset), wird die einfache, robuste
  State-Differenz verwendet statt der potenziell fehleranfälligen `sum`-Statistik. Ein echter
  Zählerstand-Reset (z. B. bei manchen Gaszählern üblich) wird weiterhin korrekt über die
  reset-sichere `sum`-Statistik aufgefangen. Dadurch behebt sich das in Issue #1 gemeldete
  Problem jetzt auch automatisch, ganz ohne den in 1.25.0 hinzugefügten manuellen Zählerstand-
  Fallback eintragen zu müssen — dieser bleibt als Option für den selteneren Fall erhalten, dass
  die Statistik-Historie eines Sensors tatsächlich nicht bis zum Vertragsbeginn zurückreicht.

## [1.25.0] - 2026-07-26

### Hinzugefügt

- **Optionaler manueller Zählerstand bei Vertragsbeginn** (Strom/Gas/Wasser): neues Feld
  "Zählerstand bei Vertragsbeginn", das den automatisch über Home Assistants Recorder-
  Langzeitstatistik ermittelten Referenzwert überschreibt, sobald gesetzt. Deckt den Fall ab,
  dass die Statistik-Historie des Verbrauchssensors nicht bis zum Vertragsbeginn zurückreicht
  (z.B. weil der Sensor zwischenzeitlich umbenannt oder neu angelegt wurde, auch wenn die reine
  Zustands-Historie durchgehend aussieht) — bislang führte das zu einer falschen Berechnung
  ("Verbrauch (Bisher)" zeigte dann den vollen Zählerstand statt der Differenz seit
  Vertragsbeginn). Wird der manuelle Wert genutzt, rechnet Tariffy bewusst gegen den rohen
  aktuellen Zählerstand statt gegen die reset-sichere `sum`-Statistik, da beide unterschiedliche
  (unbekannte) Referenzpunkte haben und sich nicht mischen lassen.

## [1.24.4] - 2026-07-26

### Behoben

- **"Unable to remove unknown job listener" beim Neuladen der Integration** (z.B. nach einer
  Options-Änderung, oder manuell über "Neu laden"): der `_startup_refresh`-Listener auf
  `EVENT_HOMEASSISTANT_STARTED` wird registriert, unabhängig davon ob HA bereits vollständig
  gestartet ist. Feuert dieses Event vor dem Neuladen schon (der Normalfall bei jedem Reload,
  der nicht direkt beim HA-Start passiert), entfernt sich der Listener selbst — der
  `entry.async_on_unload()`-Aufruf beim nächsten Unload versuchte trotzdem noch, ihn zu
  entfernen, was zu diesem Fehler im Log führte. Prüft jetzt `hass.is_running`: läuft HA
  bereits, wird der Refresh direkt ausgeführt statt auf ein Event zu warten, das nicht mehr
  kommt.

## [1.24.3] - 2026-07-14

### Behoben

- **1.24.2s `zip_release` hat HACS' Fähigkeit, das Release überhaupt zu sehen/installieren, komplett kaputt gemacht**: Das Release-Zip hatte alles unter `custom_components/tariffy/` (plus `hacs.json`/`README.md`/`LICENSE` im Root) verpackt, aber HACS' `zip_release`-Modus erwartet die Integrationsdateien direkt im Zip-Root (Byte für Byte gegen HACS' eigenes `hacs.zip`-Release-Asset verifiziert, das `manifest.json` etc. direkt oben liegen hat, ohne `custom_components/hacs/`-Wrapper). Der Release-Workflow zippt jetzt den *Inhalt* von `custom_components/tariffy/` direkt.

## [1.24.2] - 2026-07-14

### Behoben

- **HACS-Download-Zähler stand immer auf 0**: `hacs.json` hatte kein `zip_release`/`filename` gesetzt, wodurch HACS bei jedem Release still auf das automatisch von GitHub generierte Quellcode-Archiv auswich statt auf das von unserem Release-Workflow hochgeladene `tariffy.zip` — und GitHub zählt Downloads nur für tatsächlich hochgeladene Release-Assets, nicht für Auto-Archive. `"zip_release": true, "filename": "tariffy.zip"` ergänzt, damit HACS das getrackte Asset lädt.

## [1.24.1] - 2026-07-14

### Behoben

- **Einheiten zeigten "€/kWh" statt "EUR/kWh"**: Der in 1.23.0 eingeführte Code-zu-Symbol-Fix (`hass.config.currency` → "€") war eine Fehlinterpretation und genau verkehrt herum — gewünscht war durchgehend der rohe ISO-4217-Code (z. B. "EUR/kWh"), nicht das Symbol. Die Symbol-Umwandlung wurde vollständig entfernt; alle Kosten-Sensoren zeigen die Einheit wieder als Code an.

## [1.24.0] - 2026-07-14

### Hinzugefügt

- **Dynamischer Tarif für Strom (Börsen-/Spotpreis)**: neue optionale Felder „Preissensor für dynamischen Tarif" und „Aufschlag dynamischer Tarif" bei Strom-Verträgen. Statt eines festen Arbeitspreises kann jetzt ein bestehender HA-Sensor referenziert werden, der einen live Spotpreis liefert (z. B. von Tibber, aWATTar, Nordpool) — der Arbeitspreis wird dann als Durchschnitt dieses Sensors über die bisherige Vertragslaufzeit (+ fester Aufschlag) berechnet und fließt automatisch in alle bestehenden Berechnungen ein (Kosten bisher, Guthaben/Nachzahlung, Abschlag-Anpassungsempfehlung, Abrechnungsprognose). Der manuell eingegebene Arbeitspreis bleibt als Fallback erhalten, solange für den Sensor noch keine ausreichende Statistik-Historie vorliegt. Der aktuelle Live-Preis (Sensor + Aufschlag) wird zusätzlich als Attribut `arbeitspreis_aktuell` am Sensor „Arbeitspreis" angezeigt, der bei aktivem dynamischen Tarif außerdem ein eigenes Icon erhält.

## [1.23.0] - 2026-07-14

### Hinzugefügt

- **Neuer Sensor „Abschlag (Anpassung empfohlen)"**: berechnet fortlaufend, was der Abschlag ab jetzt bis Vertragsende sein müsste, um exakt auszugleichen — im Unterschied zu „Abschlag (Empfohlen)" (nur nach Tarifwechsel, auf Basis der eingefrorenen letzten Laufzeit). Die Abschlag-Warnung-Benachrichtigung nennt jetzt zusätzlich diesen konkreten Empfehlungswert statt nur "Abschlag erhöhen".

### Behoben

- **Einheiten zeigten "EUR" statt "€"**: `hass.config.currency` liefert den ISO-4217-Code ("EUR"), kein Symbol. Alle Kosten-Sensoren (Arbeitspreis, Grundpreis, Abschlag, Kosten, Guthaben/Nachzahlung, ...) zeigten deshalb z. B. "EUR/kWh" statt "€/kWh". Wird jetzt für die gängigsten Währungen (EUR, USD, GBP, JPY, CNY, KRW, INR, RUB, BRL, TRY, ILS, MYR, NGN, PHP, THB, TWD, VND) in das jeweilige Symbol umgewandelt; unbekannte Codes zeigen weiterhin den rohen Code als Fallback.
- **Abschlags-Änderung wurde rückwirkend auf die gesamte bisherige Vertragslaufzeit angewendet**: Erhöhte/verringerte man den Abschlag mitten im Vertrag, rechneten „Guthaben/Nachzahlung (Bisher)" und „Abschlag (Anpassung empfohlen)" fälschlich so, als hätte der NEUE Abschlag schon seit Vertragsbeginn gegolten. Tariffy merkt sich jetzt automatisch Datum und vorherigen Wert bei jeder Abschlags-Änderung (`config_flow.py::_stamp_abschlag_change`) und wendet den alten Abschlag korrekt nur bis zum Änderungsdatum an, den neuen erst danach. Mehrere Korrekturen am selben Tag zählen als eine einzige Änderung (kein rückwirkender Zwischenstand).

## [1.22.0] - 2026-07-14

### Hinzugefügt

- **Optionale Abschlag-Warnung** (pro Vertrag, nur Energie/Wasser mit `verbrauch_sensor`): warnt per `persistent_notification` (+ optional `notify.*`), wenn die Prognose zum Vertragsende (`prognose_real`) eine Nachzahlung über einer einstellbaren Schwelle (Default 50 €) erwarten lässt. Neuer Button „Abschlag-Warnung bestätigen" zum Entfernen der Meldung — verschlechtert sich die Prognose danach erneut, wird automatisch wieder gewarnt (kein dauerhaftes Stummschalten). Rohzustand zusätzlich als Attribut `abschlag_warnung_aktiv` am Sensor „Guthaben/Nachzahlung (Vertragsende)".

## [1.21.0] - 2026-07-14

### Behoben

- **"Expected str"-Fehler bei Brennwert/Zustandszahl beim Bearbeiten eines bestehenden Gas-Vertrags**: Der Schema-Default für diese Felder war ein `float` (der bereits gespeicherte Wert), obwohl `TextSelector` zwingend einen String erwartet. Sendete das Formular den unveränderten Vorbelegungswert unverändert ab, kam ein roher Float statt eines Strings an, und die Validierung schlug fehl — noch bevor die eigentliche Komma/Punkt-Normalisierung überhaupt lief. Erst durch aktives Ändern des Werts (z. B. auf ein Komma) wurde ein echter String übermittelt, der dann funktionierte. Schema-Defaults werden jetzt immer als String deklariert.
- **Brennwert/Zustandszahl fehlten komplett beim Planen eines Nachfolgevertrags (Gas)**: Beim automatischen Tarifwechsel wurde dadurch stillschweigend der alte Brennwert/die alte Zustandszahl übernommen, ohne Möglichkeit zur Korrektur für den neuen Anbieter. Felder (inkl. Gas-Einheit) jetzt im Options-Flow für Gas-Verträge ergänzt.

## [1.20.0] - 2026-07-12

### Behoben

- **README.md des Standalone-Repos (die von HACS/GitHub angezeigte Version) hatte die "vier Kosten-Sensoren"-Erklärung gar nicht**: Das ausführliche 2×2-Raster mit Rechenbeispiel für `jahreskosten`/`kosten_bisher`/`guthaben_bisher`/`prognose_real` war bisher nur in dieser separaten Dokumentations-Kopie enthalten, nie im eigentlichen Top-Level-README des Standalone-Repos. Jetzt in beiden Sprachabschnitten (Englisch + Deutsch) dort ergänzt.

## [1.19.0] - 2026-07-12

### Behoben

- **README.md/CHANGELOG.md wurden von HACS immer wieder gelöscht**: Beide lagen im Standalone-Repo bisher nur auf oberster Ebene, nicht innerhalb von `custom_components/tariffy/`. HACS synct diesen Ordner 1:1 vom Repo und entfernte deshalb bei jedem Update lokale Dateien, die dort nicht Teil des offiziellen Pakets waren. Liegen jetzt zusätzlich innerhalb von `custom_components/tariffy/` im Standalone-Repo, damit sie als Teil des Pakets erhalten bleiben.

## [1.18.0] - 2026-07-12

### Behoben

- **Falsche Einheit bei "Verbrauch (Bisher)"/"Verbrauch (Vertragslaufzeit hochgerechnet)" bei Gas/Wasser**: Diese Sensoren zeigten die Anzeige-Einheit aus `gas_einheit`/`wasser_einheit` (die eigentlich nur die Einheit der manuell eingetragenen Jahresverbrauchs-Schätzung beschreibt), obwohl der angezeigte Wert der rohe Zählerstand-Delta des echten Verbrauchssensors ist — bei m³-Zählern mit `gas_einheit: kWh` stand fälschlich "kWh" über einem m³-Wert. Zeigt jetzt die tatsächliche Einheit des konfigurierten `verbrauch_sensor` an (Fallback auf das Config-Feld, falls der Sensor nicht verfügbar ist).

### Geändert

- README grundlegend überarbeitet: alle Sensor-Erklärungen jetzt mit durchgerechneten Beispielen aus echten Live-Verträgen (Strom, Gas) statt nur abstrakten Formeln; Wasser/Tag-Nacht/Staffelpreis mit klar gekennzeichneten Beispielzahlen (keine echten Verträge dieser Art vorhanden).

## [1.17.0] - 2026-07-12

### Geändert

- **Zwei Kosten-Sensoren umbenannt**, um das Zusammenspiel der vier Guthaben/Kosten-Sensoren klarer zu machen (nur Anzeigename, `entity_id`/`unique_id` unverändert):
  - „Kosten (Vertragslaufzeit)" → „Abschlag (Vertragslaufzeit)" (`jahreskosten`) — macht deutlich, dass es der reine Zahlungsplan ist, keine Kosten-Prognose auf Basis des echten Verbrauchs.
  - „Kosten (Guthaben/Nachzahlung)" → „Guthaben/Nachzahlung (Vertragsende)" (`prognose_real`) — parallele Benennung zu „Guthaben/Nachzahlung (Bisher)".
- README komplett neu strukturiert: 2×2-Raster (Bisher/Vertragsende × reiner Betrag/Bilanz) plus durchgerechnetes Zahlenbeispiel für alle vier Sensoren.

## [1.16.0] - 2026-07-12

### Behoben

- **Manueller "Jetzt wechseln"-Button fror den Verbrauch der endenden Laufzeit nicht ein**: Der Button rief `_switch_now()` ohne den real gemessenen Verbrauch auf, im Unterschied zum automatischen Datumswechsel — `verbrauch_letzte_laufzeit` blieb dadurch leer oder veraltet, was `empfohlener_abschlag` beim nächsten Wechsel verfälscht hätte. Beide Wege nutzen jetzt dieselbe Berechnung (`_verbrauch_letzte_laufzeit_jetzt()`).

## [1.15.0] - 2026-07-12

### Geändert

- **Tarifwechsel reagiert jetzt exakt auf Datumswechsel**: bisher wurde das Wechseldatum nur beim naechsten regulaeren 6-Stunden-Poll geprueft, wodurch der Wechsel bis zu knapp 6 Stunden zu spaet greifen konnte. Neuer taeglicher Trigger um 00:00:01 Uhr (`async_track_time_change`) prueft und schaltet den Vertrag exakt bei Datumswechsel um. Der bestehende 6h-Poll und der HA-Start-Refresh bleiben als Fallback erhalten.

## [1.14.0] - 2026-07-11

### Hinzugefügt

- **Neuer Sensor „Guthaben/Nachzahlung (Bisher)"** (`guthaben_bisher`): `abschlag × vergangene_monate − kosten_bisher`. Beantwortet "bin ich mit meinem Abschlag bis heute im Plus oder Minus?", ohne Hochrechnung auf die volle Vertragslaufzeit (im Unterschied zu `prognose_real`). Gleiches dynamisches 👍/👎-Icon wie bei `prognose_real`. Nur Energie-Sparten, benötigt `verbrauch_sensor`.

## [1.13.0] - 2026-07-11

### Geändert

- **`prognose_real`-Sensor umbenannt**: „Kosten (Prognose Real)" → „Kosten (Guthaben/Nachzahlung)" (nur Anzeigename, `entity_id`/`unique_id` unverändert) — klarer als der bisherige Name, was der Sensor eigentlich beantwortet.
- **Dynamisches Icon für `prognose_real`**: zeigt jetzt `mdi:thumb-up` bei Guthaben (Wert ≥ 0), `mdi:thumb-down` bei Nachzahlung (Wert < 0), Fallback `mdi:calculator-variant` wenn der Wert unbekannt ist (z. B. ohne konfigurierten `verbrauch_sensor`).
- README um eine Übersichtstabelle der drei Kosten-Sensoren (`jahreskosten`, `kosten_bisher`, `prognose_real`) ergänzt, die Formel und Zweck auf einen Blick gegenüberstellt.

## [1.12.0] - 2026-07-09

### Geändert

- **Hochrechnung auf Vertragslaufzeit statt Kalenderjahr**: `verbrauch_hochgerechnet` rechnete bisher immer auf ein festes 365-Tage-Jahr hoch, unabhängig von der tatsächlichen Vertragsdauer. Rechnet jetzt auf `(ende − beginn)` Tage hoch — wichtig bei Verträgen, die unterjährig wechseln. 365 Tage bleibt Fallback für Verträge ohne `ende`.
- **Empfohlener Abschlag** nutzt jetzt die tatsächliche Dauer der letzten Vertragslaufzeit (`verbrauch_letzte_laufzeit_monate`, neu beim Tarifwechsel eingefroren) statt pauschal 12 Monate anzunehmen.
- **Verbrauchssensor umbenannt**: „Jahresverbrauch (Hochgerechnet)" → „Verbrauch (Vertragslaufzeit hochgerechnet)", passend zum bestehenden „Verbrauch (Bisher)"-Schema.
- **Verbrauch-Tracking auf `sum`-Statistik umgestellt**: `verbrauch_bisher` und der Offset zum Vertragsbeginn nutzen jetzt die reset-sichere `sum`-Spalte der Recorder-Langzeitstatistik statt des rohen `state`-Werts. Betrifft `_get_historic_value`, den aktuellen Sensorwert-Read sowie das Einfrieren von „Verbrauch (Letzte Laufzeit)" beim Tarifwechsel. Notwendig für Sensoren mit `state_class: total_increasing`, die erlaubterweise periodisch zurücksetzen (z. B. manche ESP-basierte Zähler) — die alte State-Differenz ergab dabei teils negative Werte.
- Für Sensoren, die regelmäßig zurücksetzen, wo möglich einen echten, nie zurücksetzenden Zählerstand-Sensor als `verbrauch_sensor` konfigurieren (z. B. ein separates Utility-Meter mit `cycle: none`), statt sich allein auf die `sum`-Statistik zu verlassen.

### Behoben

- **Absturz (500 Internal Server Error) beim Anlegen/Bearbeiten eines Gas-Vertrags**: Ein erster Versuch, Dezimalkomma-Eingabe (`11,2`) für Brennwert/Zustandszahl zu erlauben, ließ sich nicht zu JSON serialisieren (`voluptuous_serialize` kann keine eigenen Funktionen in `vol.All` konvertieren). Brennwert/Zustandszahl sind jetzt reine Textfelder im Schema; die Komma/Punkt-Normalisierung passiert nach der Formularvalidierung in der jeweiligen Step-Funktion, mit sauberer Fehlermeldung statt Absturz bei ungültiger Eingabe.
- **Brennwert/Zustandszahl akzeptieren Dezimalkomma**: `11,2` und `11.2` funktionieren jetzt beide (Ursprungsmeldung: HTML5-Zahlenfeld verarbeitet Komma je nach Browser/Locale nicht zuverlässig).

## Vor 1.12.0

Keine strukturierte Changelog-Historie vor dieser Version.

[Unreleased]: https://github.com/weskona/tariffy/compare/v1.27.0...HEAD
[1.27.0]: https://github.com/weskona/tariffy/compare/v1.26.7...v1.27.0
[1.26.7]: https://github.com/weskona/tariffy/compare/v1.26.6...v1.26.7
[1.26.6]: https://github.com/weskona/tariffy/compare/v1.26.5...v1.26.6
[1.26.5]: https://github.com/weskona/tariffy/compare/v1.26.4...v1.26.5
[1.26.4]: https://github.com/weskona/tariffy/compare/v1.26.3...v1.26.4
[1.26.3]: https://github.com/weskona/tariffy/compare/v1.26.2...v1.26.3
[1.26.2]: https://github.com/weskona/tariffy/compare/v1.26.1...v1.26.2
[1.26.1]: https://github.com/weskona/tariffy/compare/v1.25.1...v1.26.1
[1.25.1]: https://github.com/weskona/tariffy/compare/v1.25.0...v1.25.1
[1.25.0]: https://github.com/weskona/tariffy/compare/v1.24.4...v1.25.0
[1.24.4]: https://github.com/weskona/tariffy/compare/v1.24.3...v1.24.4
[1.24.3]: https://github.com/weskona/tariffy/compare/v1.24.2...v1.24.3
[1.24.2]: https://github.com/weskona/tariffy/compare/v1.24.1...v1.24.2
[1.24.1]: https://github.com/weskona/tariffy/compare/v1.24.0...v1.24.1
[1.24.0]: https://github.com/weskona/tariffy/compare/v1.23.0...v1.24.0
[1.23.0]: https://github.com/weskona/tariffy/compare/v1.22.0...v1.23.0
[1.22.0]: https://github.com/weskona/tariffy/compare/v1.21.0...v1.22.0
[1.21.0]: https://github.com/weskona/tariffy/compare/v1.20.0...v1.21.0
[1.20.0]: https://github.com/weskona/tariffy/compare/v1.19.0...v1.20.0
[1.19.0]: https://github.com/weskona/tariffy/compare/v1.18.0...v1.19.0
[1.18.0]: https://github.com/weskona/tariffy/compare/v1.17.0...v1.18.0
[1.17.0]: https://github.com/weskona/tariffy/compare/v1.16.0...v1.17.0
[1.16.0]: https://github.com/weskona/tariffy/compare/v1.15.0...v1.16.0
[1.15.0]: https://github.com/weskona/tariffy/compare/v1.14.0...v1.15.0
[1.14.0]: https://github.com/weskona/tariffy/compare/v1.13.0...v1.14.0
[1.13.0]: https://github.com/weskona/tariffy/compare/v1.12.0...v1.13.0
[1.12.0]: https://github.com/weskona/tariffy/releases/tag/v1.12.0
