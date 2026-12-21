# Panel

Das **Tariffy-Panel** ist eine eigene Seite in der Seitenleiste von Home Assistant. Es zeigt alle Verträge auf einen Blick und lässt Administratoren Verträge direkt dort pflegen. Es ersetzt keine Funktion der Integration: Gespeichert wird immer über die vorhandenen Dialoge von Home Assistant, die Sensoren und Buttons bleiben unverändert.

Screenshots: [docs/panel-preview](https://github.com/weskona/tariffy/tree/main/docs/panel-preview)

## Nach dem Update

Das Panel gehört seit `1.27.0` zur Integration, es gibt nichts zu installieren oder einzurichten. Nach dem Update Home Assistant neu starten und die Browserseite einmal **hart neu laden** (Strg+F5, am Handy: Seite neu laden oder App-Cache leeren), damit die neue Panel-Datei geladen wird.

## Öffnen

In der Seitenleiste erscheint der Eintrag **Tariffy** (Symbol `mdi:cash-multiple`), sobald mindestens ein Vertrag geladen ist. Das Panel sehen alle Benutzer. Wer ihn nicht in der Seitenleiste möchte, kann ihn im eigenen Profil ausblenden.

Das Panel folgt der Sprache von Home Assistant (Deutsch, sonst Englisch) und passt sich der Breite an: Auf dem Handy werden die Karten zu aufklappbaren Zeilen.

**Hell oder dunkel:** Das Panel folgt dem Design von Home Assistant (hell, dunkel oder automatisch, im eigenen Profil eingestellt); eine eigene Einstellung gibt es nicht. Ohne Vorgabe von Home Assistant gilt die Einstellung des Systems.

**Eigenes Symbol:** Im Vertragsformular lässt sich ein **Icon** eintragen, zum Beispiel `mdi:car` oder `mdi:router-wireless`; das Feld zeigt eine Vorschau. Das Symbol erscheint im Panel und bei den Sensoren des Vertrags. Sensoren mit einem Status-Symbol (Daumen hoch/runter bei Guthaben und Nachzahlung) behalten ihres. Leer = das Symbol der Sparte. Das Symbol bleibt beim Tarifwechsel erhalten und steht in der Sicherung.

## Objekte

Verträge lassen sich **Objekten** zuordnen, zum Beispiel „Zuhause“, „Ferienwohnung“ und „Garage“. Jeder Vertrag und alle seine Kosten gehören zu genau einem Objekt.

- **Umschalter:** Oben im Panel steht das gewählte Objekt. Mit mehreren Objekten wählst du dort ein anderes; Übersicht, Kosten, Verträge und Historie zeigen dann nur dessen Verträge, alle Summen gelten für dieses Objekt. Die Sicherung gilt immer für alle Objekte.
- **Default-Objekt:** Beim Öffnen zeigt das Panel immer das Default-Objekt (im Umschalter mit ★). Ein Wechsel gilt, bis du das Panel verlässt.
- **Verwalten** (nur Administratoren, Stift neben dem Umschalter): Objekt **anlegen** (Name, nach Wunsch ein Icon wie `mdi:beach`), **bearbeiten**, **als Default** setzen und **löschen**. Hat ein Objekt noch Verträge, wählst du beim Löschen, in welches Objekt sie kommen. Das letzte Objekt lässt sich nicht löschen.
- **Neuer Vertrag:** Ab zwei Objekten fragt das Formular nach dem **Objekt**, vorbelegt mit dem im Panel gewählten. Über **Vertrag bearbeiten** ziehst du einen Vertrag in ein anderes Objekt um.
- **Nach dem Update:** Tariffy legt das erste Objekt („Zuhause“) selbst an, macht es zum Default und ordnet ihm alle vorhandenen Verträge fest zu. Mit nur einem Objekt ändert sich sonst nichts.
- **Sensoren und Meldungen:** Jeder Sensor hat das Attribut `objekt` mit dem Namen des Objekts (für Vorlagen und Karten). Mit mehreren Objekten steht das Objekt in den Benachrichtigungen vor dem Vertrag, z. B. „Kündigung: Ferienwohnung · Strom“.

## Die sechs Ansichten

| Ansicht | Inhalt |
|---|---|
| **Übersicht** | Oben vier Kacheln: die **Abschläge pro Monat** (mit Jahreswert und einem Balken, der Verbrauchs- und Pauschalverträge aufteilt), die **Kosten bisher** (mit den bis heute fälligen Abschlägen und dem Saldo), die **Prognose zum Vertragsende** (mit der Prognose je Vertrag, die schlechteste zuerst; nur Verträge mit Verbrauchsmessung) und die **nächsten Termine** (Kündigungsfrist, Wechsel, Vertragsende). Darunter zwei Gruppen mit je einer Karte pro Vertrag: **Verbrauchsverträge** (Strom, Gas, Wasser) und **Pauschalverträge** (Internet, Mobilfunk, Versicherung, Sonstiges). Die Karten sind nach dem Zustand getönt (grün Guthaben, rot Nachzahlung, orange Kündigung fällig). Eine Verbrauchskarte zeigt die Prognose zum Vertragsende als große Zahl neben dem Laufzeit-Ring, höchstens drei Zahlen (Kosten bisher, Saldo heute, Verbrauch), die gezahlten Abschläge gegen die Kosten, die Restlaufzeit und Hinweise. Zeigen der Saldo heute und die Prognose in verschiedene Richtungen (Rückstand heute, Guthaben zum Vertragsende), steht darunter, warum. Eine Pauschalkarte zeigt den Abschlag pro Monat, die Kosten bisher und das Vertragsende samt Laufzeit-Balken, ohne Ring und ohne Verbrauch. In der Übersicht gibt es keine Bearbeitungs-Aktionen. |
| **Kosten** | Oben die **Kostenaufteilung**: ein Ringdiagramm mit dem Anteil jeder **Sparte** (Verträge gleicher Sparte werden zusammengezählt, der Umschalter **Je Vertrag** zeigt jeden einzeln; umschaltbar zwischen **Kosten bisher** und **Pro Jahr**; die **Jahresauswahl** zeigt die Kosten eines Kalenderjahres für alle Jahre mit Daten, auch aus der Historie und von archivierten Verträgen, wobei eine Laufzeit über mehrere Jahre anteilig nach Tagen zählt) und ein Balken für die Aufteilung zwischen Verbrauchs- und Pauschalverträgen. Darunter zwei Tabellen wie in der Übersicht. **Verbrauchsverträge:** Kosten bisher, Saldo heute, Saldo zum Vertragsende, Abschlag und empfohlener Abschlag. **Pauschalverträge:** Kosten bisher (die bis heute fälligen Abschläge), Restlaufzeit, Vertragsende und Abschlag; Saldo und Prognose gibt es dort nicht. Beide Tabellen haben dasselbe Spaltenraster, „Kosten bisher“ und „Abschlag“ stehen also untereinander. Jede Tabelle hat eine Summenzeile, darunter steht die Gesamtsumme. |
| **Verträge** | In denselben zwei Gruppen pro Vertrag aufklappbare Details: Vertragsdaten, Preise, Verbrauch, Empfehlungen. Hier stehen auch **alle Aktionen, die einen Vertrag ändern**, als Symbole in jeder Zeile (Kalender: Folgevertrag planen oder bearbeiten, Stift: Vertrag bearbeiten) und oben der Button **Neuer Vertrag** (nur Administratoren). |
| **Konten** | Nur für Administratoren: die **Stammdaten deiner Konten** des gewählten Objekts, gruppiert nach Kontoart (siehe unten). |
| **Historie** | Die **früheren Laufzeiten** jedes Vertrags (Zeitraum, Anbieter, Tarif, Abschlag, Kosten, Verbrauch und Saldo am Ende) und die **archivierten Verträge**. Wer keinen Folgevertrag hatte und keinen Vertrag archiviert hat, sieht hier zunächst nur einen kurzen Hinweis. |
| **Sicherung** | Nur für Administratoren: **Sicherung herunterladen**, **aus Datei wiederherstellen** und die **gelöschten Verträge** der letzten 30 Tage zurückholen (siehe unten). |

Vorzeichen: **Plus** ist Guthaben, **Minus** ist Nachzahlung. „Zum Vertragsende" ist aus dem bisherigen Verbrauch hochgerechnet. Deckt ein Guthaben die Kosten bis zum Vertragsende schon ab, steht beim empfohlenen Abschlag „0,00 €" mit dem Hinweis „Guthaben deckt die Kosten", nie ein negativer Betrag. Alle Werte sind dieselben wie bei den Sensoren und aktualisieren sich von selbst.

## Wer sieht und darf was

- **Alle Benutzer** sehen die Verträge, aber nur ausgewählte Werte. Den Tab **Konten** sehen nur Administratoren. Kundennummer, Zählernummern, Marktlokations-ID, Benachrichtigungs-Ziel und interne Markierungen werden **nicht** ans Panel geschickt.
- **Nur Administratoren** sehen die Buttons und Dialoge zum Bestätigen, Bearbeiten, Anlegen und Löschen. Das prüft zusätzlich das Backend: Ein Nicht-Administrator kann die Aktionen auch über die Schnittstelle nicht auslösen.

## Bestätigen

Die Übersicht ist nur zum Ansehen und hat keine Buttons. Planen, Bearbeiten, Anlegen und Löschen findest du im Tab **Verträge** (Symbole in der Zeile, Button oben). Die beiden Bestätigungen stehen dort in den aufgeklappten Details des Vertrags, je nach Lage; die Karte in der Übersicht zeigt weiter den Hinweis mit dem Grund:

- **Warnung bestätigen**: quittiert die Abschlag-Warnung (wie der Button „Abschlag-Warnung bestätigen"). Der Button erscheint nur, wenn die Warnung in den Vertragsdaten eingeschaltet ist und die Prognose die Schwelle unterschreitet.
- **Kündigung bestätigen**: quittiert die Kündigungs-Erinnerung (wie der Button „Kündigung bestätigen").

Beide fragen **ein zweites Mal** nach („Ja, bestätigen" / „Abbrechen"), damit nichts aus Versehen ausgelöst wird.

## Historie und Archiv

- **Frühere Laufzeiten:** Wenn der Folgevertrag am geplanten Datum übernimmt, überschreibt Tariffy die Vertragsdaten (das war schon immer so). Neu: Die alte Laufzeit wird vorher als Eintrag gesichert, mit Zeitraum, Anbieter, Tarif, Preisen, Abschlag, den Kosten, dem Verbrauch und dem Saldo zum Ende. Sie steht dann im Tab **Historie** unter dem Vertrag. Für Laufzeiten, die schon vorbei sind, gibt es keine Einträge; die Historie beginnt mit dem ersten Wechsel nach dem Update. Es werden höchstens 50 Laufzeiten je Vertrag gespeichert. Kunden- und Zählernummern stehen nicht darin.
- **Alte Verträge von Hand eintragen:** Im Tab **Historie** (nur Administratoren) legt der Button **Alten Vertrag hinzufügen** eine frühere Laufzeit an, zum Beispiel einen Vertrag von vor zwei Jahren, und der Stift in der Zeile bearbeitet sie (dort lässt sie sich auch löschen). Du wählst den Vertrag, zu dem die Laufzeit gehört (Zähler und Sparte kommen von ihm), und trägst Beginn und Ende ein, dazu nach Wunsch Anbieter, Tarif, Arbeitspreis je Einheit, Grundpreis, Abschlag. **Verbrauch, Kosten, gezahlte Abschläge und Saldo werden automatisch ermittelt**, soweit es geht: der Verbrauch aus den Langzeitstatistiken des Zählers von Home Assistant (zwischen Beginn und Ende; gibt es für den Zeitraum keine Statistik, trägst du ihn selbst ein), die Kosten aus Verbrauch, Arbeitspreis und Grundpreis (Gas mit Brennwert und Zustandszahl des Vertrags), die gezahlten Abschläge aus Abschlag und Dauer, der Saldo aus beidem. Bei Pauschalverträgen sind die Kosten die gezahlten Abschläge. Die grau hinterlegten Felder zeigen den berechneten Wert und woher er kommt; **in jedes Feld kannst du selbst einen Wert eintragen**, er hat dann Vorrang und der Rest richtet sich danach. Beim Bearbeiten werden die Werte, die du nicht selbst eingetragen hast, neu berechnet. Der Dialog speichert nichts, bis du auf **Speichern** klickst. Heißt der Tarif im alten Vertrag anders oder waren die Preise andere, trägst du sie einfach ein; Staffelpreise, dynamische Preise und getrennte Preise für Hoch- und Niedertarif werden nicht berechnet (dort trägst du die Kosten selbst ein).
- **Archivieren:** Ein Vertrag, dessen Ende vorbei ist und für den kein Folgevertrag geplant ist, bekommt in der Übersicht das Badge **Abgelaufen** und den Hinweis, dass er sich archivieren lässt. Im Tab **Verträge** steht in den Details der Button **Archivieren** (mit Rückfrage, nur Administratoren). Danach verschwindet der Vertrag aus Übersicht, Kosten und Verträgen und aus den Summen, steht in der **Historie**, und seine Erinnerungen und Warnungen sind aus. Es wird nichts gelöscht: Die Sensoren und ihre Statistik bleiben, der Vertrag lässt sich in der Historie mit **Zurückholen** wieder in die Übersicht holen. Nichts wird von allein archiviert.

## Konten

Der Tab **Konten** (nur Administratoren) ist eine **Übersicht** deiner Bankkonten, Karten und Depots, ohne Berechnung und ohne Sensoren.

- **Konto hinzufügen:** Bezeichnung (Pflicht), Kontoart (Girokonto, Tagesgeld, Festgeld, Sparkonto, Kreditkarte, Depot, Darlehen, Bausparen, PayPal & Co., Sonstige), Bank, Inhaber, IBAN, BIC, Kontonummer, BLZ, Link zum Online-Banking (`https://`), Kunden- bzw. Anmeldenummer, Benutzername, **wo die Zugangsdaten liegen**, Telefon, Währung, Icon und Notiz. Ab zwei Objekten wählst du das Objekt; ein Konto gehört wie ein Vertrag zu genau einem Objekt.
- **Prüfung:** Die IBAN wird mit ihren Prüfziffern geprüft und ohne Leerzeichen gespeichert, die BIC muss 8 oder 11 Zeichen haben, der Link muss mit `https://` beginnen. Ein Fehler markiert das Feld.
- **Keine Passwörter:** Es gibt **kein Feld für Passwörter, PINs oder TANs**, und Eingaben wie „PIN: 1234“ oder „Passwort: …“ werden abgelehnt. Home Assistant speichert seine Daten unverschlüsselt (`.storage/tariffy.konten`), und sie stehen in jeder Sicherung. Trag stattdessen ein, wo die Zugangsdaten liegen, zum Beispiel den Eintrag im Passwortmanager.
- **Anzeige:** In der Zeile steht die IBAN gekürzt (`DE89 •••• 3000`), aufgeklappt vollständig in Vierergruppen. IBAN, BIC, Kontonummer, Kundennummer und Benutzername lassen sich mit einem Knopf kopieren.
- **Wer sieht was:** Die Konten bekommen nur Administratoren; anderen Benutzern schickt das Backend sie nicht, und sie sehen den Tab nicht. Die Diagnose eines Vertrags enthält keine Konten.
- **Objekt löschen:** Hat ein Objekt Konten, ziehen sie wie seine Verträge in das gewählte Objekt um.
- **Sicherung:** Die Konten stehen in der Sicherungsdatei. Beim Wiederherstellen werden fehlende angelegt; ein Konto mit gleicher Id oder gleichem Namen im gleichen Objekt bleibt unverändert.

## Sicherung und Wiederherstellung

Die normalen Backups von Home Assistant sichern Tariffy schon vollständig mit. Der Tab **Sicherung** (nur Administratoren) ergänzt das um eine Sicherung nur für Tariffy:

- **Sicherung herunterladen:** Speichert alle Verträge in einer Datei `tariffy-backup-<Datum>.json`: Vertragsdaten, Historie, archivierte Verträge, geplanten Folgevertrag und den internen Zustand (zum Beispiel bestätigte Erinnerungen). **Die Datei enthält persönliche Daten** (Kundennummer, Zählernummer, Marktlokations-ID, Benachrichtigungsziel). Bewahre sie sicher auf und gib sie nicht weiter.
- **Aus Datei wiederherstellen:** Du wählst die Datei und siehst zuerst, was passieren würde: Verträge, die es noch nicht gibt, werden **angelegt**, Verträge mit gleichem Namen und gleicher Sparte (im gleichen Objekt) werden **übersprungen** und nie verändert. Die Objekte stehen mit in der Datei; fehlende werden angelegt, ältere Sicherungen ohne Objekte landen im Default-Objekt. Erst nach einer Rückfrage wird angelegt. Die Datei wird streng geprüft (nur bekannte Einstellungen, nur einfache Werte, höchstens 1 MB und 200 Verträge); eine kaputte Datei legt nichts an. Wiederhergestellte Verträge sind neue Verträge mit neuen Sensoren; Statistiken des alten Vertrags bleiben bei dessen Sensoren in Home Assistant.
- **Gelöschte Verträge:** Wird ein Vertrag gelöscht (im Panel oder in Home Assistant), merkt sich Tariffy ihn **30 Tage lang** (höchstens die letzten 20) und bietet ihn im Tab **Sicherung** zum **Zurückholen** an, mit Rückfrage. Das geht nicht, wenn es inzwischen einen Vertrag mit gleichem Namen und gleicher Sparte gibt. Die Daten liegen in Home Assistants Speicher (`.storage/tariffy.deleted`) und werden nach 30 Tagen entfernt; mit **Jetzt vergessen** (mit Rückfrage) verschwindet ein Eintrag sofort, auch seine persönlichen Daten.
- **Grenze:** Das Panel gibt es erst, wenn mindestens ein Vertrag existiert. Wurde der letzte Vertrag gelöscht, legst du zuerst irgendeinen neuen Vertrag an, dann steht das Panel wieder zur Verfügung.

## Ohne Zähler: Schätzung aus dem Jahresverbrauch

Hat ein Strom-, Gas- oder Wasservertrag keinen Verbrauchssensor, schätzt Tariffy den Verbrauch bisher aus dem **Jahresverbrauch** des Vertrags: bei der Prognose „saisonal“ nach Jahreszeit (Standardprofil, Winter mehr), sonst gleichmäßig nach Tagen. Daraus entstehen Kosten bisher (Grundpreis plus Arbeitspreis, auch mit Preisänderungen), Saldo und Prognose. Alle diese Werte sind mit **„geschätzt (Jahresverbrauch)“** gekennzeichnet; die Abschlagswarnung reagiert nicht auf eine Schätzung. Beim Gas gilt der Jahresverbrauch in der Gaseinheit des Vertrags (meist m³).

Abschalten lässt sich das je Vertrag mit **„Ohne Zähler aus Jahresverbrauch schätzen“** unter „Vertrag bearbeiten“. Sobald ein Zähler zugeordnet ist (z. B. über „Zähler anlegen“), rechnet Tariffy wieder mit dem gemessenen Verbrauch.

## Zähler anlegen

Ein Strom-, Gas- oder Wasservertrag ohne Verbrauchssensor hat im Tab **Verträge** in den Details den Button **Zähler anlegen** (nur Administratoren). Du gibst den Namen (vorgeschlagen: Zählerart und Objekt, z. B. „Gaszähler Bahnhofstraße“) und den heutigen Zählerstand ein. Tariffy legt dann zwei echte Helfer in Home Assistant an und ordnet sie dem Vertrag zu:

| Helfer | Beispiel | Wofür |
|---|---|---|
| Zahl-Helfer | „Gaszähler Bahnhofstraße Ablesung“ (`input_number.gaszahler_bahnhofstrasse_ablesung`) | die Ablesungen, über „Zählerstand erfassen“ |
| Template-Sensor | „Gaszähler Bahnhofstraße“ (`sensor.gaszahler_bahnhofstrasse`) | Zählerstand mit `total_increasing`, Geräteklasse und Einheit; führt die Langzeitstatistik (auch fürs Energie-Dashboard) |

Die Helfer gehören zu Home Assistant (Einstellungen → Helfer): Sie und ihre Statistik bleiben, wenn der Vertrag gelöscht oder Tariffy entfernt wird, und ein Folgevertrag nutzt denselben Zähler weiter. Ältere Ablesungen holst du danach mit **Verlauf importieren** nach. Für Strom mit Zweitarif (HT/NT) gibt es den Button nicht.

## Behälter und Leerungen (Abfallgebühren)

Bei einem Hauskosten-Vertrag der Art **Abfallgebühren** zeigen die Details im Reiter **Verträge** den Block **Behälter und Leerungen**. Die Jahresgebühr bleibt der Betrag des Vertrags; dazu kommen die Leerungen jeder Tonne.

1. **Kalender und Benachrichtigung** (Stift neben „Abfallkalender“): den Link des Abfallkalenders einfügen (bei der AVL Ludwigsburg: Adresse wählen, auf „URL ANZEIGEN“ klicken, den Link kopieren; `webcal://` geht auch) oder eine Kalender-Entität wählen. Dazu die Uhrzeit der Nachfrage (am Vortag oder am Abholtag) und die Geräte, die gefragt werden. Tariffy holt die Termine einmal am Tag; **Termine jetzt abrufen** holt sie sofort.
2. **Behälter hinzufügen**: Name, Art, Größe, der **Titel im Kalender** (die Liste schlägt die gefundenen Titel vor) und die **Gebühr je Leerung**, bei Bedarf mit einer neuen Gebühr ab einem Datum. Für Bio gibt es zusätzlich die Gebühr je Sonderleerung. Bei Papier, Gelber Tonne und Glas bleibt die Gebühr leer und die Nachfrage meist aus.
3. **Zähler anlegen** beim Behälter legt einen Zähler-Helfer und einen Template-Sensor mit Statistik an. Beide sind echte Helfer von Home Assistant und bleiben auch ohne Tariffy.

Zur eingestellten Uhrzeit fragt Tariffy auf allen gewählten Geräten, ob die Tonne rausgestellt wurde. Auf Handys mit der Companion-App gibt es Knöpfe; sobald ein Gerät antwortet, verschwindet die Nachricht auf allen anderen. Jede bestätigte Leerung erhöht den Zähler des Behälters und zählt mit der Gebühr ihres Tages in den Kosten. Nicht beantwortete Fragen stehen im Block unter **Beantworten**; mit dem Zählersymbol beim Behälter lassen sich Leerungen nachtragen oder löschen. **Nachfrage jetzt senden** schickt die Frage zum nächsten Abholtag sofort, zum Ausprobieren.

Der Dienst `tariffy.leerung_erfassen` trägt eine Leerung aus einer Automation ein (zum Beispiel mit einem NFC-Tag an der Tonne). Dazu gibt es je Vertrag den Kalender „Abfallkalender“ und je Behälter den Sensor „Nächste Leerung“.

## Pauschalvertrag verlängern

Bei Verträgen ohne Verbrauch (Versicherung, Internet, Mobilfunk, Streaming, Sonstiges), die ein **Vertragsende** haben, steht in jeder Zeile des Tabs **Verträge** ein Symbol **Vertrag verlängern** (zwei Pfeile im Kreis, nur Administratoren). Der Dialog schlägt vor: Beginn am Tag nach dem bisherigen Ende, neues Ende ein Jahr später, Zahlweise und Betrag wie bisher. Du trägst zum Beispiel den neuen Beitrag ein, und der Dialog zeigt sofort, um wie viel Prozent der Vertrag teurer oder günstiger wird (verglichen pro Monat). Mit **Verlängern** passiert Folgendes:

- Die bisherige Laufzeit kommt in die **Historie** (Zeitraum, Anbieter, Tarif, Abschlag, gezahlte Abschläge). So entsteht pro Jahr ein Eintrag und man sieht, wie der Beitrag steigt.
- Der Vertrag läuft mit dem neuen Beginn, Ende und Betrag weiter. Anbieter, Tarif, Kundennummer und alles andere bleiben.
- Bestätigte Kündigungs-Erinnerungen und der Zeitpunkt einer früheren Abschlagsänderung gelten nur für die alte Laufzeit und beginnen neu; die Erinnerung richtet sich nach dem neuen Ende.

Verbrauchsverträge (Strom, Gas, Wasser) haben dafür den **Folgevertrag**, der am geplanten Datum von selbst übernimmt. Erhöhungen mitten in der Laufzeit trägst du über **Vertrag bearbeiten** ein (der neue Abschlag gilt ab dem Tag des Speicherns).

## Kosten bisher bei Pauschalverträgen

Bei Pauschalverträgen (Internet, Mobilfunk, Versicherung, Abos, ...) sind die **Kosten bisher** die **gebuchten Raten**: Bei monatlicher Zahlung zählt die Rate eines Monats **ab dem ersten Tag dieses Monats**, egal an welchem Tag abgebucht wird (Beginn 1. April, Rate 17,99 €: am 13. November sind es acht Raten = 143,92 €, auch wenn die Abbuchung am 27. ist). Bei quartalsweiser, halbjährlicher und jährlicher Zahlung zählt jede Abbuchung am Tag der Zahlung (mit dem Feld „Erste Abbuchung“ legst du ihren Tag fest). Eine Abschlagsänderung gilt für die Raten ab ihrem Datum.

## Gesamtkosten über alle Laufzeiten

Hat ein Vertrag eine **Historie** (zum Beispiel weil du ihn jährlich **verlängerst** oder weil der Folgevertrag übernommen hat), zeigt Tariffy die **Kosten gesamt** über alle Laufzeiten: die früheren Laufzeiten aus der Historie plus die laufende. Bei Pauschalverträgen ist das eine eigene Kachel auf der Karte, bei Verbrauchsverträgen eine Zeile unter der Restlaufzeit; dazu stehen sie in den Vertragsdetails und im Tab **Historie** unter den früheren Laufzeiten, jeweils mit „seit <Datum> · n Laufzeiten“. Für eine frühere Laufzeit zählen ihre Kosten, wenn es sie gibt, sonst die gezahlten Abschläge. Fehlt bei einer Laufzeit beides, steht „mindestens …“, weil die Summe dann nicht vollständig ist. Bei einem archivierten Vertrag steht seine letzte Laufzeit schon in der Historie und wird nicht doppelt gezählt. Ohne Historie und ohne Einmalposten gibt es keine zusätzliche Anzeige. Einmalposten (siehe unten) fließen in die Kosten gesamt ein.

## Einmalposten (Bonus und Rechnung)

Im Tab **Verträge** hat jeder Vertrag in den Details den Block **Einmalposten** (nur Administratoren können ihn ändern). Dort trägst du einmalige Beträge ein, die nicht zum Abschlag gehören, mit **Bezeichnung**, **Betrag** und **Datum**:

- ein **positiver** Betrag ist eine **Gutschrift**, zum Beispiel ein Wechselbonus,
- ein **negativer** Betrag ist eine **Rechnung**, zum Beispiel das Honorar eines Maklers, der sich um die Verträge kümmert.

Ein Posten zählt ab seinem Datum (ohne Datum sofort). Er verändert den **Saldo bisher** (der Posten gehört zur Laufzeit, in der sein Datum liegt) und die **Kosten gesamt** über alle Laufzeiten: ein Bonus senkt die Kosten, eine Rechnung erhöht sie. **Prognose zum Vertragsende und die Warnung bei zu niedrigem Abschlag hängen weiter nur vom Verbrauch ab.** Die Einmalposten gelten für jede Art von Vertrag, bleiben beim Verlängern und beim Tarifwechsel erhalten und stehen in der Sicherung. Für einen Bonus des Anbieters gibt es zusätzlich die Felder **Neukundenbonus** (wird mit der Jahresrechnung verrechnet und zählt in Prognose und Abschlag-Empfehlung) und **Sofortbonus** (schon ausgezahlt, senkt nur die Gesamtkosten) im Vertragsformular.

## Dokumente aus Paperless-ngx

Mit der Integration [Paperless-ngx Insights](https://github.com/VexMex/paperless-ngx-Insights) (HACS) lassen sich Dokumente aus Paperless-ngx mit einem Vertrag verknüpfen, zum Beispiel der Stromvertrag, die Auftragsbestätigung oder ein Preisbrief. Der Block **Dokumente** in den Vertragsdetails zeigt die verknüpften Dokumente mit Bezeichnung, Titel und Datum:

- **Öffnen** zeigt das PDF in einem neuen Tab,
- **Herunterladen** lädt es herunter,
- **In Paperless öffnen** springt zum Dokument in der Paperless-Oberfläche.

Administratoren verknüpfen ein Dokument über **Dokument verknüpfen**: Das Suchfeld ist mit dem Anbieter vorbelegt, gesucht wird im Volltext oder im Titel; einen Treffer anklicken, optional eine **Bezeichnung** vergeben (z. B. „Vertrag“, „Preisbrief 2026“), speichern. Über den Stift lässt sich die Bezeichnung ändern oder die Verknüpfung entfernen.

Tariffy speichert nur den Verweis (Dokument-ID, Titel, Datum, Bezeichnung), nie das Dokument. Suche, Vorschau und Download laufen über Paperless-ngx Insights mit dessen eigener Rechteprüfung: Wer dort keinen Zugriff hat, sieht die Verknüpfungen, kann die Dokumente aber nicht öffnen. Die Verknüpfungen stehen in der Sicherung und sind im Diagnose-Download geschwärzt. Ohne Paperless-ngx Insights gibt es den Block nicht.

**Dokumente gehören zu einer Laufzeit.** Beim Tarifwechsel (automatisch oder „Jetzt wechseln“), beim Verlängern und beim Archivieren gehen die Dokumente des Vertrags mit der endenden Laufzeit in die **Historie**. Dort stehen sie unter ihrer Laufzeit und lassen sich weiter öffnen und herunterladen; Administratoren können über das Dokument-Symbol einer Laufzeit auch nachträglich Dokumente zu ihr verknüpfen (etwa die Jahresabrechnung). Beim Wiederherstellen eines archivierten Vertrags kommen seine Dokumente zurück. Beim Bearbeiten des Vertrags bleibt alles, wie es ist.

**Dokumente für den Folgevertrag:** Ist ein Folgevertrag geplant, steht neben ihm der Block **Dokumente Folgevertrag** mit **Dokument für Folgevertrag verknüpfen** (die Suche ist mit dem neuen Anbieter vorbelegt). Diese Dokumente werden am Wechseltag die Dokumente des Vertrags. Wird der Plan verworfen (Formular ohne Wechseldatum gespeichert), verschwinden auch ihre Verknüpfungen; in Paperless bleiben die Dokumente unberührt.

## Folgevertrag planen

**Folgevertrag planen** (bzw. **Folgevertrag bearbeiten**, wenn schon einer eingetragen ist) öffnet dasselbe Formular wie „Konfigurieren" in Home Assistant. Felder, die du leer lässt, behalten den aktuellen Wert. Zum Wechseldatum übernimmt Home Assistant den Folgevertrag von selbst (siehe [Tarifwechsel und Erinnerungen](Tarifwechsel-und-Erinnerungen)).

- Ist eine Kündigungs-Erinnerung fällig, gibt es das Häkchen **Kündigung als erledigt markieren** (standardmäßig an). Es bestätigt die Kündigung im selben Schritt, in dem du den Folgevertrag speicherst.
- **Geplanten Vertrag entfernen** löscht nur den Plan, nicht den aktuellen Vertrag. Es fragt vorher nach.
- Einen Wechsel „jetzt" gibt es im Panel absichtlich nicht: Er würde den aktuellen Vertrag sofort ersetzen, obwohl der neue erst am geplanten Datum beginnt. Der Wechsel passiert zum Datum automatisch.

## Vertrag bearbeiten

**Vertrag bearbeiten** zeigt die zwei Formulare von „Neu konfigurieren": erst die allgemeinen Daten, dann die Daten der Sparte. Alles, was die Formulare enthalten, wird durch das ersetzt, was du speicherst. Vor dem Speichern fragt das Panel noch einmal nach.

- Bestätigte Erinnerungen, „Benachrichtigung gesendet" und der eingefrorene Verbrauch der letzten Laufzeit bleiben beim Bearbeiten erhalten. Die Kündigungs-Erinnerung beginnt nur dann neu, wenn sich das Vertragsende oder die Vorlaufzeit ändert.
- Ändert sich der Abschlag, merkt sich Tariffy wie bisher das Änderungsdatum, damit die Berechnung für die Zeit davor mit dem alten Abschlag weiterläuft.
- **Pauschalverträge (Internet, Mobilfunk, Streaming, Versicherung, Sonstiges):** Im Kosten-Schritt wählst du die **Zahlweise** (monatlich, vierteljährlich, halbjährlich, jährlich) und trägst den **Betrag pro Zahlung** ein, bei einer Versicherung also zum Beispiel den Jahresbeitrag. Tariffy rechnet intern weiter mit dem Betrag pro Monat (600 € jährlich sind 50 € im Monat); bestehende Verträge sind monatlich und bleiben unverändert. Eine Änderung nur der Zahlweise gilt nicht als Preisänderung. Steigt der Beitrag, trägst du den neuen Betrag ein (gilt ab dem Tag des Speicherns) oder verlängerst den Vertrag.
- **Kosten bisher bei Zahlung im Voraus:** Wird nicht monatlich gezahlt (vierteljährlich, halbjährlich, jährlich), zählen die **Abbuchungen**, nicht ein monatlicher Anteil: Eine Versicherung, die kurz nach Beginn mit 896,63 € bezahlt wurde, zeigt 896,63 € bei „Kosten bisher“, nach einem Jahr die zweite Abbuchung dazu. Die erste Abbuchung nimmt Tariffy am **Vertragsbeginn** an; das tatsächliche Datum trägst du im Feld **Erste Abbuchung am** ein, die weiteren folgen im Abstand der Zahlweise. Die Vertragsdetails zeigen die erste und die **nächste Zahlung**. Abbuchungen nach dem Vertragsende gehören schon zur nächsten Laufzeit. Bei monatlicher Zahlweise bleibt alles wie bisher.
- **Der Name** des Vertrags steht als erstes Feld im ersten Schritt und lässt sich ändern (leer lassen = der Name bleibt). Er ändert den Namen des Vertrags und seines Geräts; Sensoren, Entity-IDs und Vertragsdaten bleiben.
- Ein leeres optionales Feld entfernt den Wert.

## Neuer Vertrag

**Neuer Vertrag** (oben im Tab Verträge) startet den Einrichtungs-Dialog von Home Assistant: erst Bezeichnung, Sparte und Anbieter, dann die Daten der Sparte. Der Vertrag erscheint danach von selbst im Panel. Die Felder sind dieselben wie bei der Einrichtung unter Einstellungen → Integrationen, siehe [Konfiguration](Konfiguration).

## Vertrag löschen

**Vertrag löschen** steht im Bearbeiten-Dialog. Weil das nicht rückgängig zu machen ist, wird der Button **Endgültig löschen** erst aktiv, wenn du den **Namen des Vertrags** eintippst.

- Sensoren, Buttons und Gerät des Vertrags werden entfernt, ebenso offene Benachrichtigungen zu Kündigung und Abschlag.
- Die **Langzeit-Statistiken**, die Home Assistant schon aufgezeichnet hat, bleiben in der Datenbank. Sie lassen sich in den Entwicklerwerkzeugen unter Statistiken entfernen.
- Löschst du den **letzten** Vertrag, verschwindet das Panel aus der Seitenleiste. Einen neuen Vertrag legst du dann unter Einstellungen → Integrationen → Tariffy → Hinzufügen an.

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Kein Eintrag „Tariffy" in der Seitenleiste | Version in HACS prüfen (ab 1.27.0 gibt es das Panel), Home Assistant neu starten, Seite hart neu laden. Im Profil prüfen, ob der Eintrag ausgeblendet ist. Im Log nach Meldungen „Tariffy: panel" suchen: Das Panel kann ausfallen, ohne die Verträge zu stören. |
| Panel zeigt alte Oberfläche oder fehlende Buttons | Seite hart neu laden, der Browser hat die alte Datei zwischengespeichert. |
| Keine Buttons zu sehen | Die Aktionen gibt es nur für Administratoren. |
| „Das Formular konnte nicht geladen werden" | Home Assistant war kurz nicht erreichbar oder der Vertrag ist gerade nicht geladen. Dialog schließen und neu öffnen. |
| Einen Fehler melden | Mit dem [Fehlerformular](https://github.com/weskona/tariffy/issues/new/choose) und der genauen Version. |

## Was das Panel nicht tut

- Es rechnet nichts selbst, sondern zeigt die Werte der Integration.
- Es schreibt nur über die Dialoge von Home Assistant. Diese bleiben unter Einstellungen → Integrationen → Tariffy unverändert verfügbar.
- Es gibt keine Funktion „Jetzt wechseln" (siehe oben).
