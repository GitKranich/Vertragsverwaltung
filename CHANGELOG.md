# Changelog

All notable changes to Tariffy are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.47.0-beta.2] - 2026-12-27

Contains the fixes of 1.46.1 (contract switch).

### Fixed

- **Gas in kWh, therm or MBtu with a meter sensor:** calorific value and state number were applied to the measured consumption although it already was energy; costs, forecast, instalment advice, history and cost overview were about 10 times too high (as in weskona/tariffy 1.33.6).
- **The unit of the gas meter decides.** If the meter counts m³ and the contract says kWh, the consumption is converted with calorific value and state number; if the meter already reports kWh, it is not. A contract in m³ with a meter in m³ keeps its figures.

## [1.47.0-beta.1] - 2026-12-21

**Existing contracts keep working without any change.**

### Added

- **Tab "Accounts"** (administrators only): an overview of bank accounts, cards and securities accounts per property, grouped by type. Fields: name, type, bank, holder, IBAN (checked with its check digits), BIC, account number, bank code, online banking link (`https://` only), customer/login number, user name, where the login is kept, phone, currency, icon and note. The row shows the IBAN shortened, the details in full; IBAN, BIC, numbers and user name can be copied.
- **No passwords:** there is no field for passwords, PINs or TANs, and text like "PIN: 1234" is refused. Only where the login is kept is noted.
- Accounts are stored in `.storage/tariffy.konten`, sent to administrators only and are part of the backup file (missing ones are created on restore, the preview lists them). Deleting a property moves its accounts like its contracts.
- New WebSocket commands `tariffy/konto_save` and `tariffy/konto_delete`; `tariffy/subscribe` sends `konten` (empty for other users), `tariffy/backup_preview` and `tariffy/backup_restore` name the accounts.

- After the update reload the browser page once (Ctrl+F5).

## [1.46.1] - 2026-12-27

**Recommended before a contract switch.** Existing contracts keep their figures.

### Fixed

- **Car insurance: no-claims classes, cover and excess are no longer lost when the next contract takes over** (as in weskona/tariffy 1.35.0).
- **Contact data and the note are no longer lost at a switch.** With the same provider everything stays (contract number, customer portal, cancellation e-mail and address, phone, note). With another provider only the note stays: the other details belong to the old provider. Please check the contract number after a switch.

## [1.46.0] - 2026-12-21

This release brings together the betas `1.46.0-beta.1` to `1.46.0-beta.3`. **Existing contracts keep working without any change**; all new fields are optional and empty.

### Added

- **Final meter reading** for electricity, gas and water contracts: the reading reported to the provider gives the expected final bill and becomes the start reading of the next contract (same meter); a term in the history can get its end reading.
- **Contact data for every contract** (taken over from weskona/tariffy 1.34.0): contract number, customer portal, cancellation e-mail and postal address, provider phone and note, shown in the block "Contact and numbers" for administrators only.
- **Car insurance:** no-claims classes, comprehensive cover and excesses (documentation only).

### Fixed

- Fixes taken over from weskona/tariffy 1.33.3 and 1.33.4: the old term ends the day before the switch, the forecast in the first days of a term, contracts without an end older than a year, a next contract starting on a debit day, the unit of gas contracts without a meter sensor.

### Changed

- A release is only created after its checks passed; `hacs.json` requires Home Assistant 2026.6.0.
- After the update reload the browser page once (Ctrl+F5).

## [1.46.0-beta.3] - 2026-12-17

Taken over from the original (weskona/tariffy 1.34.0). **Existing contracts keep working without any change**: all new fields are optional and empty.

### Added

- **Contact data for every contract:** new optional fields **Contract number** (next to the customer number), **Customer portal (link)**, **Cancellation e-mail address**, **Cancellation postal address**, **Provider phone number** and **Note** in the first step of the contract form. They are for documentation only. The portal link must start with `https://`, the e-mail address is checked, every field has a length limit; empty fields are not stored. A backup keeps them; an unsafe link or an invalid e-mail address in a backup file is dropped, the contract itself is restored.
- **Contracts tab: block "Contact and numbers"** in the details of a contract, with customer number, contract number, meter number(s), market location (MaLo), the portal as a link, the cancellation e-mail (`mailto:`), the cancellation address, the phone (`tel:`) and the note. These personal details are sent to **administrators only**; other users do not get them, and the diagnostics redact them.
- **Car insurance:** new optional fields **No-claims class, liability**, **Comprehensive cover** (none, partial, fully comprehensive), **No-claims class, Kasko**, **Excess, partial cover** and **Excess, fully comprehensive** in the step of the car insurance, shown in the details of the contract. Documentation only.

### Changed

- **Customer and meter numbers reach the panel for administrators** (before: for nobody). Other users still do not get them; the notification target is never sent.
- After the update reload the browser page once (Ctrl+F5).

## [1.46.0-beta.2] - 2026-12-10

Fixes taken over from the original (weskona/tariffy 1.33.3 and 1.33.4). **Existing contracts keep working without any change**; the values change only in the cases below.

### Fixed

- **The old term ends the day before the switch.** At a switch to the next contract the old term went into the history with the end that was entered (for example 31 Dec) even when the next contract started earlier (1 Dec), so the terms overlapped. It now ends the day before the switch. Existing history entries are not changed.
- **The forecast in the first days of a term.** The projection divided the consumption so far, which reaches up to now, by whole days only and overestimated the forecast at the start of a term (and let it rise during the day). In the first 14 days the running day now counts in part.
- **Contract without an end, older than a year:** the projection was the mean since the start on 365 days and could be less than the consumption so far. With meter statistics it is now the **consumption of the last 365 days** (labelled "Last 365 days"), and the instalment advice recommends the instalment that fits one year. Shortly before the end of the first contract year the panel speaks of the next annual bill instead of a contract end.
- **Next contract that starts on a debit day:** the payment of that day counted in the old term and again as the first payment of the new one. It now counts only in the new term.
- **Gas contract without a meter sensor:** the consumption is shown in the unit chosen in the gas settings instead of without a unit.

### Changed

- **A release is only created after its checks passed** (HACS action, hassfest, tests, ruff, browser test). **Minimum Home Assistant version in `hacs.json` is 2026.6.0**, as the README already says.
- After the update reload the browser page once (Ctrl+F5).

## [1.46.0-beta.1] - 2026-12-04

### Added

- **Final meter reading:** in the contract details of electricity, gas and water contracts you can enter the meter reading reported to the provider with its reading date (both registers for a dual-rate meter, suggestion from the meter statistics). Tariffy works out the expected final bill from it: consumption up to the reported reading (per price period with its unit price, gas in kWh), base price and instalments up to the end of the contract, refund or back payment. It replaces the forecast to the end of the contract.
- **Reported reading as start reading of the next contract:** at the switch the term goes into the history with the reported consumption and its end reading, and the reading becomes the "meter reading at contract start" of the next contract (same meter only). The contract details show where the start reading comes from.
- **End reading in the history:** a term can get its end reading; its consumption is then end reading minus start reading. The end reading of the term right before the running contract can be taken over as its start reading (for readings reported after the switch).
- New WebSocket commands `tariffy/schluss_save`, `tariffy/schluss_delete`, `tariffy/schluss_vorschlag`; `tariffy/history_save` takes `startwert`. New panel values `schlussablesung`, `schluss_*`, `startwert`, `startwert_quelle`, `startwert_zu_hoch`, `zaehler_einheit`.

### Changed

- **Start reading above the current meter reading** (meter replaced): instead of a negative consumption Tariffy keeps calculating from the statistics and says so in the panel.
- **Consumption of the last term with an entered start reading:** it is now frozen at the switch (current reading minus start reading); before, it stayed empty in this case.

- Reload the browser page once after the update (Ctrl+F5).

## [1.45.0] - 2026-12-04

This release brings together the betas `1.45.0-beta.1` to `1.45.0-beta.4`. **Existing contracts keep working without any change**; the sensors stay the same.

### Added

- **Statistics for electricity, gas and water contracts** at the top of the contract details: rings (average per day, week, month or year compared with the term before; consumption and cost so far; estimated remaining consumption), bars (instalments paid with bonus, consumption-based costs with unit price, base fees, expected refund or back payment) and the recommended monthly instalment.
- **Charts from the meter statistics:** consumption in this term with the forecast to its end, consumption per month (last 12 months or a calendar year, with the year before) and a consumption heatmap of up to ten years with the forecast months hatched.
- **Cost overview by contract term, year, month or week** with the change against the period before (consumption or cost per day) and a chart of the cost development with the average price per unit. Calendar periods are priced with the prices of each day from the history and the price changes.
- **Documents for the planned next contract**; they become the documents of the contract on the switch date.
- New WebSocket command `tariffy/verlauf` (read only) and new panel values `kosten_prognose_gesamt`, `grundkosten_bisher`, `grundkosten_gesamt`, `prognose_monate`.

### Changed

- **Linked documents belong to a term:** at a tariff switch, a renewal and when archiving they go with the ending term into the history and are shown there.

- After the update reload the browser page once (Ctrl+F5).

## [1.45.0-beta.4] - 2026-12-03

### Added

- **Cost overview by contract term, year, month or week** in the statistics of electricity, gas and water contracts. Contract term: every term of the history and the running one (projected to its end). Yearly, monthly (up to 36 months) and weekly (26 calendar weeks): consumption from the meter statistics, priced with the prices of each day from the terms in the history and the price changes of the running term (gas with calorific value, water with waste water, base price per day). The running year also shows its projection with the forecast of the coming months.
- **Cost development:** a chart with the cost per period as bars (the projected part lighter) and the average price per unit including the base price as a line. Every row shows the average price too.
- **Change against the period before** switchable between consumption and cost (per day, so that periods of different length stay comparable).
- `tariffy/verlauf` also returns `perioden` (`jahr`, `monat`, `woche`) and daily values for at least the last 26 weeks.
- Reload the browser page once after the update (Ctrl+F5).

## [1.45.0-beta.3] - 2026-12-03

### Added

- **Charts in the statistics of electricity, gas and water contracts**, from the long-term statistics of the meter (both meters for a two-rate tariff), loaded when the contract details open:
  - **Consumption in this term:** day by day since the start of the term, and the forecast to its end as a dotted line.
  - **Consumption per month:** the last 12 months or a calendar year, the same months a year before as a dashed line, the running and the coming months of the term with the forecast.
  - **Consumption heatmap:** every month of the last years (five, or all of up to ten years) coloured from the smallest to the largest month; the coming months of the term hatched with the forecast. Tap a month for its value.
- New WebSocket command `tariffy/verlauf` (read only, for every user who sees the panel): monthly and daily consumption of the meter and the remaining consumption per month (new coordinator value `prognose_monate`).
- Reload the browser page once after the update (Ctrl+F5).

## [1.45.0-beta.2] - 2026-12-03

### Added

- **Statistics for electricity, gas and water contracts** at the top of the contract details (tab Contracts): three rings (average consumption and cost per day, week, month or year, compared with the term before; consumption and cost so far in this term; estimated remaining consumption and its cost), bars for the instalments paid (with the new-customer bonus), the consumption-based costs with the unit price, the base fees of the term and the expected refund or back payment, the recommended monthly instalment, and a cost overview of every term (the running one projected to its end) with the change of the consumption per day against the term before.
- New values for the panel: `kosten_prognose_gesamt` (costs to the end of the term, without bonus), `grundkosten_bisher` and `grundkosten_gesamt` (the base-price share). The sensors are unchanged.
- Reload the browser page once after the update (Ctrl+F5).

## [1.45.0-beta.1] - 2026-12-01

### Changed

- **Linked documents belong to a term.** At a tariff switch (automatic or "Switch now"), a renewal and when archiving, the documents of the contract now go with the ending term into the history (key `dokumente` of the term) instead of staying with the contract; restoring an archived contract brings them back. The history shows them under their term with Open, Download and Open in Paperless; administrators can link documents to an earlier term there too. Editing a term keeps its documents.

### Added

- **Documents for the planned next contract.** While a next contract is planned, the block "Documents of the next contract" links documents for it (search prefilled with the new provider; stored as `_dokumente_folge`). On the switch date they become the documents of the contract. Discarding the plan removes their links. WebSocket `tariffy/dokument_save` and `tariffy/dokument_delete` take `ziel` (`vertrag`, `folge`, `laufzeit`) and `laufzeit` (the position of the term); without them nothing changes. A backup may now be one level deeper (history > term > documents > link).

## [1.44.2] - 2026-11-30

### Fixed

- **Waste fees: a collection confirmed the evening before** now counts in "Cost so far" at once, like its counter, and no longer only from the collection day. On the collection day itself it was counted twice in the forecast (as recorded collection and as open date); it now counts once.

## [1.44.1] - 2026-11-30

### Fixed

- **Waste fees: the question at the set time did not come after "Send question now".** The test question remembered the next collection day as asked, so the question at the set time skipped that day. A test no longer counts as the question of the day.

## [1.44.0] - 2026-11-29

This release brings together the betas `1.44.0-beta.1` to `1.44.0-beta.7`. **Existing contracts keep working without any change**; the sensor values stay the same, apart from the recommended instalment when you entered your own consumption for the last term, and metered contracts without a meter that now estimate their consumption.

### Added

- **Waste fees with bins and collections:** a house-costs contract of the kind waste fees gets bins (residual waste, bio, paper, yellow bin, glass), each with a fee per collection (with price changes from a date), an optional fee per extra collection and a counter helper of its own (created from the panel, or an existing one). The collection dates come directly from the link of an iCalendar subscription (for example "URL ANZEIGEN" of the AVL Ludwigsburg) or from a calendar entity; Tariffy fetches them once a day and offers the titles it found. At a time of your choice it asks on several devices whether a bin was put out (buttons on phones with the Companion app); as soon as one device answers, the question disappears on all of them. Every collection counts with the fee of its day in the costs; with the **annual fee per notice** the contract shows the balance of the prepayment and the expected additional payment or refund at the end of the term. New: calendar "Waste calendar", sensor "Next collection <bin>" per bin, service `tariffy.leerung_erfassen`, adding several collections at once.
- **Estimate without a meter:** an electricity, gas or water contract without a consumption sensor estimates its consumption so far from the annual consumption (option per contract, on by default) and calculates cost so far, balance and forecast from it, marked "estimated".

### Changed

- **Recommended instalment after a contract switch** uses the consumption you entered for the previous term and its real length (taken over from weskona/tariffy 1.33.1).
- **"Adjust the instalment" a few weeks before the contract end** names the expected balance and the amount that fits the next term instead of putting everything on one month.
- **Water with an outdoor meter:** the full water price and the mixed price are shown in rows of their own; the price field of an outdoor meter is prefilled with the fresh-water price.

### Fixed

- **Switch to the next contract** keeps the meter reading input, the forecast method and the instalment warning.
- After the update reload the browser page once (Ctrl+F5).

## [1.44.0-beta.7] - 2026-11-29

### Fixed

- **Editing a waste-fees contract removed its bins.** "Edit contract" (for example to enter the amount of the fee notice) replaced the contract data with the form and dropped the bins, their collections and the calendar settings (since `1.44.0-beta.4`). They now stay, like history, one-off items and documents. A test checks that every internal value of a contract survives editing. Bins lost before: add them again; the counter helpers and their statistics are still there and can be chosen again (see below).

### Added

- **Existing counter helper for a bin:** the bin dialog has the field "Counter helper", for example after a bin was added again.
- **Add several collections at once** in the dialog "Collections" of a bin: paste the dates (13.01.2026, 13.1.26 or 2026-01-13, one per line). With "Raise the counter by these collections" unticked the counter stays as it is (when it already counts them). A date already recorded counts only once. New WebSocket command `tariffy/leerungen_nachtragen`.
- After the update reload the browser page once (Ctrl+F5).

## [1.44.0-beta.6] - 2026-11-29

### Added

- **Waste fees with balance and forecast:** new optional field **Annual fee per notice** in "Calendar and notification". With it, the amount of the contract counts as what you pay (annual fee plus prepayment for the collections, for example 132.91 € + 160.75 € = 293.66 € a year) and the cost is the annual fee plus the collections with the fee of their day. Tariffy then shows, as for electricity and gas, **what is left of the prepayment** (balance so far) and the **expected additional payment or refund at the end of the term** (the remaining dates times the share of dates the bin was put out). On the card the badge "Credit"/"Balance due", in the block "Bins and collections" and in the costs tab below the contract. The contract gets the sensors "Cost so far" and "Balance so far"; "Refund/balance due (contract end)" has a value. A term of 1 January to 31 December counts as exactly one year for the annual fee and the payments. Without the field everything stays as before.
- After the update reload the browser page once (Ctrl+F5).

## [1.44.0-beta.5] - 2026-11-29

### Fixed

- **Waste calendar: only some bins in the calendar.** The calendar file was read only as far as the first part the server sent; with the AVL Ludwigsburg only residual waste and glass arrived, bio, paper and yellow bin were missing (also in the title list of a new bin). Tariffy now reads the whole file. After the update click **Fetch dates now** once (or wait for the nightly fetch).

## [1.44.0-beta.4] - 2026-11-29

### Added

- **Waste bins and collections** in a house-costs contract of the kind **Waste fees**: the annual fee stays the flat rate of the contract; each bin (residual waste, bio, paper, yellow bin, glass) gets a **fee per collection** with price changes from a date, an optional **fee per extra collection**, and a **counter helper** of its own. Everything in the panel (tab Contracts → details of the contract → "Bins and collections", administrators).
- **Collection dates directly in Tariffy:** the link of an iCalendar subscription (for example "URL ANZEIGEN" of the AVL Ludwigsburg; `webcal://` becomes `https://`) or a calendar entity of Home Assistant. Tariffy fetches the dates once a day at night, keeps them in `.storage/tariffy.abfall` (when the source is not reachable the last dates stay in use; after three days a notification says so) and shows the titles it found, so a bin is assigned by picking its title. Titles are compared without case, spaces and with ü = ue (the AVL writes `Restmuellbehaelter `). Waste Collection Schedule is not needed.
- **Question with buttons on several devices:** at a time of your choice (default 18:00, the day before or on the day) Tariffy asks about the bins of the collection day. Several notify targets can be chosen; phones with the Companion app (`notify.mobile_app_…`) get buttons (one bin: "✓" / "Not put out"; two: "Both", "Only A", "Only B"; more: "All", "None", "Choose…"). All devices get the same `tag`: as soon as one answers (button, panel or service), Tariffy sends `clear_notification` to all of them and the question disappears everywhere. Unanswered questions stay in the panel for 14 days under "not answered yet". Without a reachable target the question is a notification in Home Assistant.
- **Counter helper per bin:** "Create counter" creates a real `counter` helper and a template sensor with `total_increasing` (unit "Leerungen"/"collections") and long-term statistics, like "Create meter" does for meters. Every collection raises the counter, a deleted one lowers it; the same collection counts only once. Helpers and statistics stay when the contract or Tariffy is removed.
- **Costs:** every collection counts with the fee of its day. Cost so far, cost per year and the cost over the term of the contract contain the collections; the forecast takes the remaining dates times the share of dates the bin was put out so far. The costs tab lists the annual fee and every bin below the contract.
- New entities for a waste contract: a **calendar** "Waste calendar" with the dates and per bin a sensor **"Next collection <bin>"** (date, with collections, cost, fee and the next dates as attributes).
- New service **`tariffy.leerung_erfassen`** (entity of the bin: counter, template sensor or "Next collection"; optional date and extra collection), for example for an NFC tag at the bin.
- Bins, collections and the calendar settings go along to the next contract and into the backup (the calendar address and the notify targets are only sent to administrators). New WebSocket commands `tariffy/abfall_einstellungen`, `abfall_save`, `abfall_abrufen`, `behaelter_save`, `behaelter_delete`, `behaelter_zaehler`, `leerung_save`, `leerung_delete`, `leerung_antwort`, `leerung_test`.
- After the update reload the browser page once (Ctrl+F5).

## [1.44.0-beta.3] - 2026-11-29

### Added

- **Estimate without a meter:** an electricity, gas or water contract without a consumption sensor now estimates its consumption so far from the **annual consumption** (with the seasonal forecast by season using the standard profile, otherwise evenly by days). From it Tariffy calculates **cost so far** (base price and energy price, including price changes in the contract), **balance** and **forecast** as with a meter. Everywhere marked "estimated (annual consumption)"; a term moved to the history keeps the mark. An estimate never triggers the instalment warning. As soon as a consumption sensor is assigned, the measured consumption counts.
- New option per contract **"Estimate from the annual consumption without a meter"** (on by default) in the energy, gas and water step. Not for two-rate electricity, tiered prices and outdoor meters. The option and the meter reading input stay when switching to the next contract.

## [1.44.0-beta.2] - 2026-11-29

### Fixed

- **Switch to the next contract** (electricity, gas, water): the **meter reading input** (number helper for "Record meter reading") was lost, so the next contract had its consumption sensor but no "Record meter reading" and "Import history". It now stays, as do the **forecast method** and the **instalment warning** with its threshold. For contracts switched before, assign the number helper again under "Edit contract".

## [1.44.0-beta.1] - 2026-11-29

Taken over from the original (weskona/tariffy 1.33.1). **Existing contracts keep working without any change**; the sensor values are the same, apart from the recommended instalment when you entered your own consumption for the last term.

### Changed

- **Recommended instalment after a contract switch:** if you entered your own consumption for the previous term in the History tab, "Instalment (recommended)" now uses that value and the real length of that term. Before, only the consumption frozen at the switch counted; if the meter statistics did not reach back to the contract start, that could be the whole meter reading and the recommendation was far too high.
- **"Adjust the instalment" a few weeks before the contract end:** under **2 months** (or, with a first instalment date, under 2 outstanding payments) the whole expected balance would fall on one month. The panel now says **"Only 33 days left: the balance due of about 367 € comes with the final bill. For the next term about 74 € per month fits."** The column "Recommended", the red note on the card and the notification of the instalment warning follow the same idea. The **sensor value** "Instalment adjustment (recommended)" does not change (automations keep working); it gets the attributes `kurz_vor_ende` and `abschlag_naechste_laufzeit`.
- **Water contract with an outdoor meter:** "Water price incl. wastewater" shows the **full price** (fresh water plus wastewater); the weighted price the costs are worked out with is a row of its own, **"Mixed price (with garden water)"**.
- **Outdoor meter: the price field is prefilled** with the fresh-water price of the contract and says "without wastewater". Left as it is, the meter keeps following the price of the contract. Existing meters are not changed.
- After the update reload the browser page once (Ctrl+F5).

## [1.43.0] - 2026-11-29

This release brings together the betas `1.43.0-beta.1` to `1.43.0-beta.4` (the change of `beta.2` was withdrawn in `beta.3` and is not part of it). **Existing contracts keep working without any change**; with only one property nothing looks different apart from its name in the head of the panel.

### Added

- **Properties ("Objekte")** for contracts of more than one house, flat or holiday home: every contract belongs to one property, the panel shows one property at a time (switcher in its head, totals per property) and opens with the **default property**. Administrators add, rename, delete properties, give them an icon and choose the default. From two properties on, the contract form asks for the property. On the update the property "Zuhause"/"Home" is created and gets all existing contracts. Sensors have the attribute `objekt`; notifications name the property when there are several; backups contain the properties.
- **Create a meter from the panel** for an electricity, gas or water contract without a consumption sensor: a number helper for the readings and a template sensor with long-term statistics, both real Home Assistant helpers assigned to the contract (not for HT/NT).
- After the update reload the browser page once (Ctrl+F5).

## [1.43.0-beta.4] - 2026-11-27

### Added

- **Create a meter from the panel:** an electricity, gas or water contract without a consumption sensor has the button **Create meter** in its details (tab Contracts, administrators). It creates two **real Home Assistant helpers** and assigns them to the contract: a number helper "<name> Ablesung" for the readings (created like the helper settings do, starting at the current reading) and a template sensor "<name>" with `total_increasing`, device class and unit of the contract (gas `gas`, water `water`, electricity/kWh `energy`) that keeps the long-term statistics. The proposed name is the meter kind and the property, e.g. "Gaszähler Bahnhofstraße", editable. The helpers belong to Home Assistant: they and their statistics stay when the contract is deleted or Tariffy is removed, and a next contract can use the same meter. Afterwards "Record meter reading", "Import history" and "Correct a reading" work as with every meter. Not for two-rate electricity (HT/NT). New WebSocket commands `tariffy/zaehler_vorschlag` and `tariffy/zaehler_anlegen`.
- After the update reload the browser page once (Ctrl+F5).

## [1.43.0-beta.3] - 2026-11-27

### Changed

- Withdrawn: the change of `1.43.0-beta.2` (instalments as cost so far for metered contracts without a consumption sensor) is undone; such contracts again show no cost so far. Same state as `1.43.0-beta.1`.

## [1.43.0-beta.2] - 2026-11-27

### Changed

- **Metered contracts without a consumption sensor** (for example gas without a meter in Home Assistant) now count with their **instalments due so far** as cost so far, marked "from the instalments (no consumption measured)": in the costs tab (table, cost split and year view), in the overview tile "Cost so far" and card, and in the contract details. Before, they showed no cost at all. With a consumption sensor nothing changes.
- After the update reload the browser page once (Ctrl+F5).

## [1.43.0-beta.1] - 2026-11-26

### Added

- **Properties ("Objekte")** for contracts of more than one house, flat or holiday home: every contract and every cost belongs to exactly one property. The panel shows the contracts of one property only (overview, costs, contracts, history; totals per property) and has a **switcher** in its head. When the panel opens it always shows the **default property**. Administrators manage the properties with the pencil next to the switcher: add, rename, own icon, **make default**, delete (a property with contracts only after choosing where its contracts go; the last property always stays).
- **New contract and editing:** from two properties on, the first step of the form has a field **Property**, preselected with the property chosen in the panel. Editing a contract moves it to another property.
- **Update:** the first property ("Zuhause"/"Home") is created by itself, becomes the default and gets **all existing contracts** (stored in the contract, so they do not move along when another property becomes the default later). With only one property nothing looks different, apart from the property's name in the head of the panel.
- Sensors have the attribute `objekt` (name of the property); with several properties notifications name it before the contract ("Ferienwohnung · Strom"). A next contract stays in its property.
- **Backup:** the file contains the properties; restoring creates missing properties and puts each contract into its property. A contract with the same name and kind in another property counts as another contract. Older backups go into the default property.
- New WebSocket commands `tariffy/objekt_save`, `tariffy/objekt_delete`, `tariffy/objekt_default` (administrators) and `tariffy/objekt_aktiv`; `tariffy/contracts` and `tariffy/subscribe` also send `objekte` and `default_objekt`. The properties are stored in `.storage/tariffy.objekte`.
- After the update reload the browser page once (Ctrl+F5).

## [1.42.0] - 2026-11-26

This release brings together the betas `1.42.0-beta.1` to `1.42.0-beta.4`. **Existing contracts keep working without any change.**

### Added

- **New category "House costs"** (taken over from the original, weskona/tariffy 1.33.0): waste fees, street cleaning, rainwater, property tax, chimney sweep, winter service and the like as a flat-rate contract with an optional type (from the list or typed), with price changes, counting in the totals, in a group of their own with a house icon.

### Fixed

- **Long names no longer run under the amount** on phones: long words are hyphenated in the language of the panel.

### Changed (internal)

- The panel is split into the element, its texts, icons, styles and one module per tab or area, all loaded with the panel's version.
- Calculations in their own modules without Home Assistant (`werte.py`, `preise.py`, `prognose.py`, `abschlaege.py`); the panel's WebSocket commands in `websocket.py`.
- Browser test in CI (every tab, every dialog, long names); `UPSTREAM.md` records the comparison with the original.
- After the update reload the browser page once (Ctrl+F5).

## [1.42.0-beta.4] - 2026-11-26

### Fixed

- **Long names no longer run under the amount** in the overview and the contracts list on phones (for example "Elementarschadenversicherung" or a name in capitals next to "28,21 € / Monat"). Long words are now hyphenated in the language of the panel and, if that is not enough, broken. The browser test in CI checks this with long names at 320 to 1280 px. After the update reload the browser page once (Ctrl+F5).

## [1.42.0-beta.3] - 2026-11-25

### Added

- **New category "House costs"** (taken over from the original, weskona/tariffy 1.33.0) for the running costs around the house that have no meter: waste fees, street cleaning, rainwater (stormwater fee), property tax, chimney sweep, winter service and the like. It is a normal **flat-rate contract** (payment interval, amount per payment, start, end, reminder, one-time items, renew, plan next contract) with an additional, optional **type**: choose it from the list **or type your own** (for example "Garden waste"). In this version house costs also take **price changes** (for example the new waste fees from 1 January). House costs **count in the totals** and have a group of their own in the overview and in the contracts list, with a house icon; the type is shown under the name and in the details. A water contract that already has the rainwater fee does not need a separate house-cost contract for it (it would count twice).
- After the update reload the browser page once (Ctrl+F5).

## [1.42.0-beta.2] - 2026-11-25

### Changed

Internal restructuring; nothing changes in what Tariffy shows or calculates. Checked with the full test suite, the unchanged panel fixtures from the real backend and a comparison of the drawn panel (every tab and every dialog) with 1.42.0-beta.1.

- **Panel: one module per tab or area** (overview, costs, contracts, history, backup, forms, contract changes, meter readings, documents), loaded with the panel's version like the texts and styles. After the update reload the browser page once (Ctrl+F5).
- **Calculations in their own modules** without Home Assistant: `werte.py`, `preise.py` (price changes), `prognose.py` (seasonal forecast), `abschlaege.py` (instalments, one-time items, bonuses). The coordinator calls them.
- **WebSocket commands of the panel in `websocket.py`**; `panel.py` only registers the panel.
- **Browser test in CI**: every tab in German and English, wide and narrow, light and dark, and every dialog of the panel; any browser error fails the build.
- **`UPSTREAM.md`** records up to which version of the original (weskona/tariffy) was compared, what was taken over and what is still open.

## [1.42.0-beta.1] - 2026-11-25

### Changed

- **The panel is split into several files** (internal, nothing changes in what it shows or does): the code (`tariffy-panel.js`), the texts in German and English (`tariffy-i18n.js`), the icons (`tariffy-icons.js`) and the styles (`tariffy-style.js`). The parts are loaded with the version of the panel in the address, so a browser never mixes new code with old texts after an update; the panel is defined at once and draws itself when its parts have arrived, and if a part cannot be loaded it shows an error instead of staying empty. Same structure as in the original (weskona/tariffy 1.32.0), which makes taking over later changes from it easier.
- After the update reload the browser page once (Ctrl+F5).

## [1.41.1] - 2026-11-25

### Added

- The **Wasserpreis (Gesamt)** sensor carries the individual fees as attributes: `frischwasser`, `abwasser`, `grundpreis_monat`, `niederschlag_gebuehr`, `niederschlag_flaeche`, so automations can use them, for example to compare them with the municipality's fee page.

## [1.41.0] - 2026-11-25

This release brings together what was tested in the betas `1.40.0-beta.1` and `1.41.0-beta.1`. **Existing contracts keep working without any change.** Both new functions are optional or only change the look.

### Added

- **Light design.** The panel follows the design of Home Assistant (light, dark or automatic); the dark design is unchanged. Taken over from the original (weskona/tariffy 1.32.0) and extended to the parts that only this version has (documents, charts, price changes).
- **Own icon for every contract.** Optional field **Icon** (for example `mdi:car`) in the contract form, used in the panel and for the sensors of the contract. Empty = the icon of the category. Taken over from the original (weskona/tariffy 1.32.0).
- After the update reload the browser page once (Ctrl+F5).

## [1.41.0-beta.1] - 2026-11-25

### Added

- Includes everything from 1.40.0 (correct a reading) on top of 1.40.0-beta.1 (light theme, own icon per contract). Needed because 1.40.0 was released as stable before these beta features.

## [1.40.0] - 2026-11-25

### Added

- **Correct a reading** entered wrongly ("Correct reading" in the "Meter reading" block, administrators; WebSocket `tariffy/ablesungen` and `tariffy/ablesung_korrigieren`): pick a reading from the statistics, enter the right value, check the preview, correct. The statistics are rewritten from that reading on (reading and sum) without a meter change, so consumption continues seamlessly; real meter changes stay. If it is the current reading, the helper is set as well and the statistics are recalculated within a few minutes, once Home Assistant has recorded the new value.

## [1.40.0-beta.1] - 2026-11-25

### Added

- **Light design.** The panel follows the design of Home Assistant (light, dark or automatic, no setting of its own; without one from Home Assistant the system's applies). The dark design is unchanged; all colours of the panel now live in variables with a light counterpart. Taken over from the original (weskona/tariffy 1.32.0) and extended to the parts that only this version has (documents, charts, price changes).
- **Own icon for every contract.** Optional field **Icon** (for example `mdi:car`) in the contract form, in the panel with a preview. Used in the panel and for the sensors of the contract; sensors with a status icon (thumb up/down) keep theirs. Empty = the icon of the category. Kept at a tariff switch, part of the backup. Taken over from the original (weskona/tariffy 1.32.0).

## [1.39.1] - 2026-11-25

### Fixed

- **A flat-rate contract with a quarterly, half-yearly or yearly payment fell back to monthly at a tariff switch** (automatic or "Switch now"). The payment interval is now kept for the new term; the date of the first debit belonged to the old term and is dropped as before. Energy contracts still have no payment interval. Taken over from the original (weskona/tariffy 1.32.0).
- **The open panel stayed empty after a contract was created or changed** until another contract was reloaded: a contract that is being set up is now part of the list sent to the panel. Taken over from the original (weskona/tariffy 1.32.0, issue #102).

## [1.39.0] - 2026-11-25

### Added

- **Link documents from Paperless-ngx to a contract** (with the integration [Paperless-ngx Insights](https://github.com/VexMex/paperless-ngx-Insights)): new block "Documents" in the contract details with **Open** (PDF preview in a new tab), **Download** and **Open in Paperless**. Administrators link a document with "Link document" (search in full text or title, prefilled with the provider; optional label such as "contract" or "price letter") and can change the label or remove the link (WebSocket `tariffy/dokument_save`, `tariffy/dokument_delete`). Only the link is stored in the contract data (`_dokumente`: document id, title, date, label, address of the Paperless web interface), never the document; search, preview and download go through Paperless-ngx Insights with its own access check per user. The links are kept when editing, renewing and on a tariff switch, are part of the backup and are redacted in the diagnostics. Without Paperless-ngx Insights nothing changes.

## [1.38.2] - 2026-11-19

### Fixed

- No more negative consumption when the meter's statistics sum starts over at a smaller value mid-contract (for example after the consumption sensor was recreated): Tariffy then rebuilds the consumption row by row from the statistics and bridges the break with the meter reading. The new attribute `statistik_brueche` on "Verbrauch (Bisher)" counts the bridged breaks, and the log says once how to fix the statistics for good.

## [1.38.1] - 2026-11-18

### Fixed

- Consumption so far is also found when the meter's last statistics row is older than three days (a meter read by hand whose sensor was unavailable in between, or imported readings): the last existing row is used.
- The meter-reading import also reads timestamps with seconds and fractions and a trailing separator (for example the EHW+ export `2026-11-09T17:55:55.043936;33,000;`).

## [1.38.0] - 2026-11-18

### Added

- **Import historical meter readings** into the long-term statistics of the consumption sensor ("Import history" in the "Meter reading" block, administrators; WebSocket `tariffy/zaehler_import`): paste lines "date;reading" or choose a CSV file, check the preview, import. Only readings before the sensor's existing statistics are imported, with sums set so that consumption continues seamlessly; a lower reading counts as a meter change. History, energy dashboard and Tariffy (consumption, key dates, seasonal forecast) then use the readings.

## [1.37.0] - 2026-11-18

### Added

- **Record meter readings by hand** for meters without a digital connection: new optional field "Meter reading input" (a number helper) in the water, electricity and gas forms. The panel then shows a block "Meter reading" with the last reading and its date, plus "Record meter reading" (also as a button in the contract row). A reading lower than the last one is refused unless "New meter" is ticked, so a typo does not count as a meter change. The consumption sensor is a template sensor with state class total increasing on that helper.

## [1.36.0] - 2026-11-18

### Added

- **Stormwater fee for water contracts**: two optional fields in the water form, sealed area (m²) and fee per m² and year. Area × fee counts as a fixed monthly amount like the standing charge in cost so far, balance, forecast, cost per year and the recommended instalment. The panel shows it under "Prices".

## [1.35.0] - 2026-11-18

### Added

- **Price changes also for flat-rate contracts** (insurance, internet, mobile, streaming, other; not loans): in the panel block "Price changes in this contract" a new amount per payment applies from a date, the contract keeps running. Payments made, the next payment amount, the total over the term and the total cost use the amount valid on each payment date.

## [1.34.1] - 2026-11-18

### Fixed

- Seasonal forecast: the running, still incomplete month is no longer part of the monthly profile (Home Assistant returns it together with the complete months), which lowered that month's share.

## [1.34.0] - 2026-11-18

### Added

- **Consumption forecast setting for electricity and gas contracts** ("Consumption forecast" in the contract form): **seasonal** distributes the remaining consumption by the meter's own monthly values (average per calendar month over the years in the long-term statistics, scaled to this term's consumption so far), so winter months count with their higher consumption; without a full year of statistics a standard profile is used (electricity: household profile, gas: degree days). **Last 30 days** extrapolates the consumption of the last 30 days linearly; **average** keeps the daily average since the contract start (the previous behaviour). Forecast, cost at contract end, recommended instalment and the warning use it; with price changes each month of the remaining consumption is charged at the price valid then. New contracts start with seasonal; existing contracts keep the average until it is changed. The panel shows the method used under "Consumption".

## [1.33.0] - 2026-11-17

### Added

- **First instalment payment for electricity and gas contracts** (optional field in the contract form). When set, the instalments are counted as monthly debits from that day (a rate counts from the start of its month, with the instalment valid then, price changes included) until the contract end, instead of pro rata by day from the contract start. Instalments paid, balance, forecast, instalment over the term and the recommended instalment (spread over the open rates) use these debits.
- **An instalment change remembered while editing can be treated as a correction** in the panel (block "Price changes in this contract"): the current instalment then applies from the contract start.

## [1.32.0] - 2026-11-17

### Added

- **Sign-up bonus and instant bonus are calculated.** The existing field "sign-up bonus" now means a bonus credited with the annual bill: it raises the forecast at contract end and lowers the recommended instalment for the rest of the term (and counts for the low-instalment warning); the balance today is unchanged. The new field **instant bonus** is a bonus already paid out: it lowers only the total cost of the contract. On a tariff switch both go into the history entry of the term (cost lowered, balance including the sign-up bonus) and do not carry over to the next contract. The panel shows both under "Prices".

## [1.31.0] - 2026-11-17

Own version (fork of weskona/tariffy 1.30.0).

### Added

- **Price changes within a running electricity or gas contract.** In the panel (block "Price changes in this contract", administrators) new unit price, standing charge and/or instalment can be entered from a date; the contract keeps running with the same start, end and meter. Cost so far, balance, instalments paid, the forecast at contract end and the recommended instalment are calculated per period with its prices. The consumption up to the date comes from the long-term statistics (or an optional meter reading on that date). A future change counts in the forecast right away. The price sensors show the value valid today; the unit price sensor lists the changes as attributes. Contracts without price changes are unchanged.

## [1.30.0] - 2026-11-16

This release brings together everything that was tested in the betas `1.30.0-beta.1` and `1.30.0-beta.2`. **Existing contracts keep working without any change.** The new category is optional; new sensors exist only for loans.

### Added

- **New category "Loan / financing"** (requested in #61) for annuity loans, instalment loans and car financing. A loan is kept **apart from the contracts**: it has a group of its own in the panel (overview, costs, contracts) and does not count in the totals of the contracts or in the cost split. In the form you enter the loan amount, the **nominal interest rate** and/or the **effective annual rate**, the term in months, the payment interval (monthly to yearly) and, optionally, the **rate** (empty = Tariffy calculates the annuity; a rate that does not fit the interest is reported), a **final payment / residual value** and the **date of the first payment** (empty = one interval after the start, a monthly loan: the end of the first month).
- Tariffy works out the **repayment plan**: the **remaining debt**, **paid so far** (interest and principal), the **remaining payments** until the end, interest so far and over the whole term, the payments made, the next rate split into interest and principal and the progress of the repayment. A loan has four sensors (**Remaining debt**, **Paid so far**, **Remaining payments**, **Interest paid so far**); other contracts get none.
- **Follow-up financing** with the existing "Renew contract" icon: the remaining debt is suggested as the new amount, with a new interest rate and term; the current term goes to the history. Not included: special repayments and an interest rate that changes during the term.

### Changed

- **The block "Outdoor meters" of a water contract** stands below the other blocks, over the whole width, with the meters in several columns next to each other (up to ten fit). The split of the water (outdoor water, wastewater-liable consumption and the two costs) is shown in the block "Consumption", next to "so far" and "cost so far".

### Fixed

- **Outdoor meters and one-time items stuck out of their column in the contract details.** A long entity id of an outdoor meter pushed the figures out of the block and over the neighbouring block. Names and entity ids now wrap, and a long description of a one-time item wraps as well.

## [1.29.1] - 2026-11-16

### Fixed

- **Editing a contract removed its one-time items and its outdoor meters.** Saving the form "Edit contract" (in the panel or in Home Assistant under "Reconfigure") dropped the one-time items (bonus, bill) and the outdoor meters of a water contract, because they were not on the list of values that an edit keeps. They are kept now. A tariff switch also keeps the one-time items of the contract. Contracts that never had one-time items or outdoor meters are not affected. If you added items or meters with 1.29.0 and then edited the contract, enter them again.

## [1.29.0] - 2026-11-16

This release brings together everything that was tested in the betas `1.28.0-beta.1` to `1.28.0-rc.9` and `1.29.0-beta.1` to `1.29.0-beta.3` (there is no stable 1.28.0; the numbering continued at 1.29.0 because GitHub lists numbers above 9 in the wrong order, see "Beta releases" in the documentation). **Existing contracts keep working without any change.** Everything new is optional and stored in the contract data; new sensors exist only where stated below. A few numbers change for existing contracts, they are listed under "Changed" and "Fixed".

### Added

- **Contract history and archive.** When the next contract takes over, the old term is saved (term, provider, tariff, prices, instalment, cost, consumption and balance at the end; up to 50 terms). The new **History** tab shows the terms under each contract. An expired contract without a next contract is marked **Expired** and can be **archived** (and restored) in the "Contracts" tab; nothing is deleted and nothing is archived automatically.
- **Add old contracts by hand** in the History tab (administrators): consumption, cost, instalments paid and balance are worked out automatically from the long-term statistics of the meter, and every value can be typed in.
- **Backup and restore.** The new **Backup** tab downloads all contracts as a file and restores contracts from such a file (only contracts that do not exist yet; the file is checked strictly; it contains personal data). **Deleted contracts are kept for 30 days** and can be brought back.
- **The name of a contract can be changed** when editing it.
- **Payment interval and yearly values for flat-rate contracts** (monthly, quarterly, half-yearly, yearly) and an optional **date of the first debit**. Internally the amount per month stays the basis, so existing contracts stay exactly as they are.
- **Renew flat-rate contracts** (insurance, internet, mobile, streaming, other) with a new start, end and amount; the old term goes to the history. Meant for a premium that rises every year.
- **Total cost over all terms** of a contract (tile, line, details, History tab).
- **One-time items per contract** (bonus for switching positive, broker's fee negative): they change the balance so far and the total cost.
- **Cost split in the "Costs" tab**: a ring chart per category (or per contract), switchable between "Cost so far" and "Per year", with a year selection and a bar for consumption against flat-rate contracts.
- **Notice period and minimum term** per contract (optional, in months). With a notice period the cancellation reminder counts from the last day to cancel: notice period 3 months and reminder "3 months before" means the message comes 6 months before the contract end. Without a notice period nothing changes.
- **More details for insurance contracts**: type of insurance and, for a car insurance, licence plate, odometer and allowed kilometres. The form asks only for what fits the type.
- **New category "Streaming"** for subscriptions (a flat-rate category with its own icon).
- **Outdoor meters for a water contract** (garden, pool, irrigation): water through such a meter is not charged wastewater (wastewater-liable consumption = main meter − outdoor meters, optional own price). The cost, the forecast and the recommended instalment use the weighted price. A contract **with** an outdoor meter gets four more sensors; **contracts without one get no new sensor and no other number**.
- The sidebar panel shows the flat-rate cards four per row on wide screens.

### Changed

- **"Cost so far" of flat-rate contracts counts the rates booked** instead of a share of the days: every rate counts on its payment day, a monthly rate from the first day of its month (17.99 € a month since 1 April shows 143.92 € on 13 November, eight rates). The yearly values, the instalment and everything about consumption contracts are unchanged.

### Fixed

- **A meter that reports in Wh or MWh gave a consumption that was 1000 times too high** (or too low). The unit of the consumption sensor is now read and the consumption is calculated in kWh (Wh ÷ 1000, MWh × 1000); kWh and every other unit stay exactly as they are. A template sensor as a workaround is no longer needed. Reported in #74.
- **"Cost so far" was 0.00 € when the instalment was filled in after the contract was created.** Contracts that were affected are corrected on their own.
- The list of a drop-down in the panel's dialogs was unreadable in some browsers, and date fields stuck out of the dialog on an iPhone.

## [1.27.3] - 2026-11-11

### Fixed

- **The sidebar panel was empty if you only have contracts of one kind** (for example only an electricity, gas or water contract, or only flat-rate contracts such as internet or mobile). The overview failed with "Failed to execute 'appendChild' on 'Node'" because it tried to add a group without contracts. The panel now skips empty groups. Reported in #50.

## [1.27.2] - 2026-11-10

### Added

- **Diagnostics download.** In Home Assistant under Settings > Devices & services > Tariffy > the contract's menu > "Download diagnostics" you get a file with the settings, the last calculated values, whether the last update succeeded, how the consumption was determined (manual start value or statistics, with the raw values) and the state of the meter sensor. Customer number, meter number, market location (MaLo-ID) and notification target are masked. Attach this file to a bug report.
- **A log line when the consumption becomes unknown.** When "Consumption so far" cannot be calculated, Tariffy writes one warning to the Home Assistant log with the reason (no debug logging needed), and one info line when it is known again. Nothing is logged while the state stays the same, so the log does not fill up.

## [1.27.1] - 2026-11-10

### Fixed

- **Consumption and balance sensors briefly turned "Unknown" when a "Meter reading at contract start" was entered and the meter was temporarily unavailable** (water, gas, electricity, including the low-tariff register of a dual-tariff contract). With a manual start value only the live state of the meter was read. When it is `unavailable` or `unknown`, the last recorded statistics value is now used. Without any reading the sensors stay unknown as before. Reported in #46.

## [1.27.0] - 2026-11-07

### Added

- **Sidebar panel "Tariffy".** A new entry in the sidebar shows all contracts at a glance, with live values, in German and English (dark, card based design, compact expandable layout on phones). It has three views: the **overview** (four header tiles with the instalments per month, the cost so far, the forecast at contract end and the next dates; below, the metered contracts and the flat-rate contracts with one card each), the **costs** (two tables with totals) and the **contracts** (list with all details). The panel is delivered by the integration, uses the system font, needs no build step and no extra entities. Everyone who can use Home Assistant sees the values; customer numbers, meter numbers, MaLo-ID and notification target are never sent to the panel. If the panel cannot be set up, a warning is logged and the integration works as before. See `docs/wiki/Panel.md` (German) and `docs/wiki/English.md`.
- **Administrators can work on contracts in the panel**, in the "Contracts" tab: acknowledge the low-instalment warning and the cancellation reminder, plan, edit or remove the next contract, edit a contract, create a new contract and delete one. Everything runs through the existing dialogs of Home Assistant (options flow, reconfigure flow, setup flow), so validation and storage are unchanged, and every action asks a second time (deleting needs the contract name typed). The panel offers no "Switch now": the contract switches itself on its planned date. Non-administrators only see the values; the backend checks the rights again.
- The contract data contains the instalments due until today (`abschlag_bisher_gezahlt`; stops at the contract end and respects an instalment change). It is only a value for the panel: no new sensor, existing installations get no new entities.

### Changed

- When the credit already covers the costs until the end of the contract, the panel shows "No instalment needed: the credit covers the costs until the contract ends" instead of a negative recommendation; otherwise it says "Raise the instalment to ... per month" or "Instalment could drop to ... per month". The sensor "Instalment adjustment (recommended)" itself is unchanged.
- The panel calls "Balance so far" "Balance today" and explains when the balance today and the forecast point in different directions (for example behind today, credit at the end).
- Flat-rate contracts (internet, mobile, insurance, other) have their own cards and their own table. Their cost so far is the instalments due until today.
- CI: the release workflow also runs on the `beta` branch and publishes pre-releases like `1.27.0-rc.1` (never marked as latest, so HACS only offers them to users who enabled beta versions). Stable releases from `main` work as before. See `docs/beta-releases.md`.

### Fixed

- Deleting a contract (in the panel or in Home Assistant) now also dismisses its open cancellation and low-instalment notifications. Until now they stayed in the notification list for good.
- The "Cancellation reminder" drop-down shows "3 months before" instead of a bare "3" (the texts already existed but were not connected). The stored values are unchanged.

## [1.26.7] - 2026-11-06

### Fixed

- **Reconfiguring a contract no longer loses the state the integration keeps itself.** The "Reconfigure" dialog of Home Assistant replaces the stored contract data with what its forms contain. The forms do not contain the integration's own values, so after every reconfiguration an acknowledged cancellation reminder or low-instalment warning came back, a push notification that was already sent could be sent again, and the consumption of the last contract term (the basis of the recommended instalment after a tariff switch) was lost. These values are now kept. The cancellation reminder starts over only when the contract end or the reminder lead time changes. Nothing else changes: all fields of the forms are stored exactly as before.

## [1.26.6] - 2026-11-05

### Fixed

- **"Refund/balance due (contract end)" (and with it the low-instalment warning) was too optimistic after an instalment change during the contract.** The forecast assumed the current instalment for the whole term, although "Refund/balance due (so far)" and the instalment recommendation correctly counted the older, different instalment up to the change date. Example: instalment raised from 40 € to 100 € in July, the sensor showed a credit at contract end while the balance so far was negative. The forecast now uses the instalments actually paid so far plus the current instalment for the remaining term. For contracts whose instalment was never changed the value is exactly the same as before. "Installment total (contract term)" stays the plain payment plan (instalment × term).

### Changed

- CI: the release workflow now also runs on the `beta` branch and publishes versions like `1.27.0-beta.1` as GitHub pre-releases (never marked as latest), so HACS only offers them to users who enabled beta versions. Stable releases from `main` work as before. See `docs/beta-releases.md`.

## [1.26.5] - 2026-11-05

### Fixed

- If a tariff switch fell into the very first refresh after a Home Assistant start, the consumption of the ended contract period was not frozen, so the new contract had no "Consumption (last period)" and no recommended monthly payment. The contract-start meter value is now read in that case too. Contracts with a manually entered start value are unchanged.
- After a tariff switch (automatic on the switch date or via the "Switch now" button) the integration reloads again, as it did before 1.26.3. Since 1.26.3 the sensor set (night rate, tiered pricing) was no longer rebuilt after a switch, so a next contract with different features did not get its sensors until Home Assistant was restarted.

### Changed

- Added automated tests for the cost and forecast calculation, tariff switch, cancellation reminder and instalment warning, including a regression test for the missing sensors after a tariff switch. CI runs them on every push and pull request.

## [1.26.4] - 2026-11-05

### Changed

- `manifest.json` now declares `recorder` in `after_dependencies`, since the integration reads Long-Term Statistics.
- The coordinator now passes its config entry to `DataUpdateCoordinator` (`config_entry=`), as newer Home Assistant versions expect.
- Removed an unused variable and two unused imports.
- CI: added `ruff` (correctness rules only) and the official `hassfest` check.

## [1.26.3] - 2026-11-05

### Fixed

- **HA Core warning "custom integration 'tariffy' has an update listener and should use it for scheduling a reload"** (will stop working in Home Assistant 2026.12.0, [#2](https://github.com/weskona/tariffy/issues/2)): the manual update listener was replaced by `OptionsFlowWithReload`, so saving the options flow still reloads the entry. Internal data changes (manual switch, confirming cancellation/instalment warning) now trigger a coordinator refresh instead of a full reload. Minimum Home Assistant version raised to 2025.8.0 in `hacs.json`.

## [1.26.2] - 2026-08-25

### Fixed

- **Price fields silently ignored their configured step size**: the internal `_preis()` helper used by roughly two dozen config-flow price fields (unit prices, base price, instalment, low-instalment warning threshold) accepted a `step` argument but never actually passed it to the underlying number selector — every price field always used the generic `step="any"` regardless of what precision it was meant to have (e.g. 0.0001 for unit prices, 0.01 for base price/instalment, 1.0 for the warning threshold). Fixed to use the given step — except for the eight unit-price fields requesting 0.0001: Home Assistant's `NumberSelector` hard-rejects any step below 0.001 (throws when the form is built, it doesn't just round), so those keep `"any"` since no valid finer step exists; the base price/instalment/warning-threshold fields (0.01/1.0) now correctly get a real spinner step.
- **"Plan next contract" was missing the low-tariff (NT) fields for dual-tariff (HT/NT) contracts**: the options flow for scheduling an upcoming tariff switch only exposed a single "Unit price new" field, even for the dual-tariff meter category which tracks high and low tariff independently — there was no way to plan a rate change for the NT register alongside the HT one. Added "Unit price new, low tariff / NT", "Consumption sensor new, low tariff / NT", and "Meter number new, low tariff / NT", shown only for HT/NT contracts, right after the existing unit price field.
- **English translations were massively incomplete — 311 of 470 keys missing**: `translations/en.json` was never kept in sync with `strings.json` (the German file, `translations/de.json`, had full parity). Missing entirely: the whole "Water" and "Electricity (dual tariff, HT/NT)" setup steps, most config-flow field labels for tiered/block pricing and day/night rates, every single field-hint description (`data_description`) across all steps, and two dropdown option labels (the HT/NT category itself, and all three wastewater-pricing-model options) — all of these showed their raw internal key instead of readable English text. Filled from `strings.json` (the authoritative English source) without touching any of the 159 keys that were already correct; both files now have identical structure and matching key sets. Also removed two orphaned translation keys (`prognose`, `geschaetzte_jahreskosten`) from `strings.json` — no sensor in the code references them anymore.

## [1.26.1] - 2026-08-07

### Added

- **Dual-tariff meter category (HT/NT — high tariff / low tariff)**: a new "Electricity (dual tariff, HT/NT)" category for a real two-register electricity meter. Adds a second unit price, second consumption sensor, second manual meter-reading override and second meter number for the low-tariff register, tracked completely independently from the high-tariff one (its own Long-Term Statistics offset, its own manual-override fallback). The existing combined sensors (Cost/Refund/Forecast so far, etc.) keep working exactly as for any other electricity contract — the two registers' consumption is summed, and the unit price used by all downstream formulas becomes an automatically weighted average of both tariffs' prices. Four new dedicated sensors expose the per-register breakdown: Consumption (high/low tariff, so far) and Cost (high/low tariff, so far) — the latter is the pure usage-based cost of that register, without a base-fee share.

## [1.25.1] - 2026-07-30

### Fixed

- **"Consumption (so far)" could suddenly show an implausibly high value due to an anomaly in
  Home Assistant's own recorder `sum` long-term statistic**, even though the sensor's raw meter
  reading stayed perfectly continuous and correct (observed: after a Home Assistant restart, the
  `sum` statistic jumped to roughly double within a single hour, while the actual meter reading
  changed by only 0.1 kWh in that same hour). The calculation now also reads the sensor's raw
  `state` value alongside the `sum` statistic and cross-checks both: if the current reading
  hasn't dropped below the value at contract start (the normal case — no real meter reset), it
  uses the simpler, more robust state difference instead of the potentially glitched `sum`
  statistic. A genuine meter reset (common for some gas meters) is still correctly handled via
  the reset-safe `sum` statistic. This automatically resolves the issue reported in #1 without
  needing the manual meter-reading override added in 1.25.0 — that option remains available for
  the rarer case where a sensor's statistics history genuinely doesn't reach back to the contract
  start date.

## [1.25.0] - 2026-07-26

### Added

- **Optional manual meter reading at contract start** (Electricity/Gas/Water): a new "Meter
  reading at contract start" field overrides the automatically detected reference value from
  Home Assistant's recorder long-term statistics as soon as it is set. Covers the case where the
  consumption sensor's statistics history does not reach back to the contract start date (e.g.
  because the sensor was renamed or recreated at some point, even if the plain state history
  looks continuous) — previously this led to an incorrect calculation ("Consumption (so far)"
  showed the full meter reading instead of the delta since contract start).

## [1.24.4] - 2026-07-26

### Fixed

- **"Unable to remove unknown job listener" error on every reload after Home Assistant startup**:
  the one-time `EVENT_HOMEASSISTANT_STARTED` listener was tracked via `entry.async_on_unload()`
  even though it already removes itself once it fires — any reload happening after that point
  tried to remove it a second time. Now checks `hass.is_running`: if HA is already running, the
  refresh happens immediately instead of waiting for an event that will never fire again, and the
  listener is no longer redundantly tracked for removal.

## [1.24.3] - 2026-07-14

### Fixed

- **1.24.2's `zip_release` broke HACS's ability to see/install the release entirely**: the release zip wrapped everything under `custom_components/tariffy/` (plus `hacs.json`/`README.md`/`LICENSE` at the root), but HACS's `zip_release` mode expects the integration's files directly at the zip root (verified byte-for-byte against HACS's own `hacs.zip` release asset, which has `manifest.json` etc. at the top level, no `custom_components/hacs/` wrapper). The release workflow now zips the *contents* of `custom_components/tariffy/` directly.

## [1.24.2] - 2026-07-14

### Fixed

- **HACS download counter always showed 0**: `hacs.json` didn't set `zip_release`/`filename`, so HACS silently fell back to GitHub's auto-generated source archive for each release instead of the `tariffy.zip` asset our release workflow uploads — and GitHub only tracks download counts for actual uploaded release assets, not auto-generated source archives. Added `"zip_release": true, "filename": "tariffy.zip"` so HACS fetches the tracked asset.

## [1.24.1] - 2026-07-14

### Fixed

- **Units showed "€/kWh" instead of "EUR/kWh"**: the 1.23.0 code-to-symbol fix (`hass.config.currency` → "€") was a misinterpretation and exactly backwards — the raw ISO 4217 code (e.g. "EUR/kWh") was wanted throughout, not the symbol. The symbol conversion has been removed entirely; all cost sensors show the unit as the plain currency code again.

## [1.24.0] - 2026-07-14

### Added

- **Dynamic tariff for electricity (spot price)**: new optional fields "Dynamic tariff price sensor" and "Dynamic tariff markup" on electricity contracts. Instead of a fixed unit price, you can now reference an existing HA sensor providing a live spot-market price (e.g. from Tibber, aWATTar, Nordpool) — the unit price is then calculated as that sensor's statistical average over the contract-to-date (+ fixed markup) and automatically feeds into all existing calculations (cost so far, refund/balance due, instalment adjustment recommendation, real billing forecast). The manually entered unit price remains as a fallback while no sufficient statistics history exists yet for the sensor. The current live price (sensor + markup) is additionally exposed as the `arbeitspreis_aktuell` attribute on the "Unit price" sensor, which also gets its own icon while a dynamic tariff is active.

## [1.23.0] - 2026-07-14

### Added

- **New sensor "Instalment adjustment (recommended)"**: continuously calculates what the instalment should be from now until contract end to break even exactly — unlike "Monthly payment (recommended)" (only available after a tariff switch, based on the frozen last-period consumption). The low-instalment warning notification now also states this concrete recommendation instead of just "consider raising your instalment".

### Fixed

- **Units showed "EUR" instead of "€"**: `hass.config.currency` returns the ISO 4217 code ("EUR"), not a symbol. All cost sensors (unit price, base price, instalment, costs, refund/balance due, ...) showed e.g. "EUR/kWh" instead of "€/kWh". Now converted to the proper symbol for common currencies (EUR, USD, GBP, JPY, CNY, KRW, INR, RUB, BRL, TRY, ILS, MYR, NGN, PHP, THB, TWD, VND); unknown codes still fall back to the raw code.
- **Instalment changes were applied retroactively to the entire elapsed contract period**: raising or lowering the instalment mid-contract made "Refund/balance due (so far)" and "Instalment adjustment (recommended)" incorrectly calculate as if the NEW instalment had applied since day one. Tariffy now automatically remembers the date and previous value on every instalment change and applies the old instalment correctly only up to that date, the new one from then on. Multiple corrections on the same day count as a single change (no retroactive intermediate state).

## [1.22.0] - 2026-07-14

### Added

- **Optional low-instalment warning** (per contract, electricity/gas/water with a consumption sensor): warns via persistent notification (+ optional push notification) when the contract-end forecast (`prognose_real`) projects a balance due beyond a configurable threshold (default 50 €). New "Confirm low-instalment warning" button to dismiss — if the forecast worsens again afterwards, it fires again automatically (no permanent mute). Raw state also exposed as the `abschlag_warnung_aktiv` attribute on the "Refund/balance due (contract end)" sensor.

## [1.21.0] - 2026-07-14

### Fixed

- **"Expected str" error on calorific value/state number when editing an existing gas contract**: the schema default for these fields was a `float` (the stored value), but `TextSelector` strictly requires a string. Submitting the pre-filled form unchanged sent a raw float instead of a string, so validation failed with "expected str" — before the comma/dot normalization logic even ran. Only actively editing the value (e.g. to a comma) produced a genuine string, which then worked. Schema defaults for these fields are now always declared as strings.
- **Calorific value/state number/gas unit were missing entirely when planning a successor gas contract**: an automatic tariff switch would silently carry over the old contract's values with no way to correct them for the new provider. These fields are now available in the options flow for gas contracts.

## [1.20.0] - 2026-07-12

### Fixed

- **README.md was missing the "four cost sensors" explanation entirely**: the detailed 2×2 grid and worked numeric example for `jahreskosten`/`kosten_bisher`/`guthaben_bisher`/`prognose_real` had only been added to a separate documentation copy, never to this repo's actual README.md (the one HACS/GitHub display). Added to both the English and German sections now.

## [1.19.0] - 2026-07-12

### Fixed

- **README.md/CHANGELOG.md kept getting deleted from installations by HACS**: both files previously lived only at the repo root, not inside `custom_components/tariffy/`. HACS syncs that folder 1:1 from the repo, so any local file not part of the official package got removed on every update. Both files now also live inside `custom_components/tariffy/` so they're retained as part of the package.

## [1.18.0] - 2026-07-12

### Fixed

- **Wrong unit on "Consumption (so far)"/"Consumption (contract term projected)" for gas/water**: these sensors displayed the unit from the `gas unit`/`water unit` setting (which actually only describes the unit of the manually entered annual consumption estimate), even though the displayed value is the raw meter delta of the real consumption sensor — with an m³ meter and `gas unit: kWh`, it incorrectly showed "kWh" over an m³ value (off by a factor of ~18x in one observed case). Now shows the actual unit of the configured consumption sensor, falling back to the config field if the sensor is unavailable.

### Changed

- README substantially reworked: every sensor explanation now includes a worked example from real live contracts (electricity, gas) instead of only abstract formulas; water/TOU/tiered sections use clearly labeled illustrative numbers (no live contracts of those types available).

## [1.17.0] - 2026-07-12

### Changed

- **Renamed two cost sensors** to clarify how the four balance/cost sensors relate (display name only, `entity_id`/`unique_id` unchanged):
  - "Cost (contract term)" → "Installment total (contract term)" (`jahreskosten`) — makes clear this is just the payment plan, not a cost forecast based on real consumption.
  - "Cost (refund/balance due)" → "Refund/balance due (contract end)" (`prognose_real`) — parallel naming with "Refund/balance due (so far)".
- README substantially reworked: a 2×2 grid (so-far/contract-end × raw amount/balance) plus a fully worked numeric example for all four sensors.

## [1.16.0] - 2026-07-12

### Fixed

- **Manual "Switch now" button didn't freeze the ending period's consumption**: the button called `_switch_now()` without the actually measured consumption, unlike the automatic date-based switch — `verbrauch_letzte_laufzeit` stayed empty or stale, which would have skewed `empfohlener_abschlag` at the next switch. Both paths now share the same calculation (`_verbrauch_letzte_laufzeit_jetzt()`).

## [1.15.0] - 2026-07-12

### Changed

- **Tariff switch now triggers exactly on date change**: previously the switch date was only checked on the next regular 6-hour poll, so the switch could take effect up to almost 6 hours late. Added a daily trigger at 00:00:01 (`async_track_time_change`) that checks and performs the switch exactly when the date changes. The existing 6h poll and HA-start refresh remain as fallback.

## [1.14.0] - 2026-07-11

### Added

- **New sensor "Refund/balance due (so far)"** (`guthaben_bisher`): `abschlag × vergangene_monate − kosten_bisher`. Answers "am I currently ahead or behind on my installment payments?" — unlike `prognose_real`, no projection onto the full contract term, just today's exact standing. Same dynamic thumb-up/thumb-down icon as `prognose_real`. Energy contracts only, requires a configured `verbrauch_sensor`.

## [1.13.0] - 2026-07-11

### Changed

- **Sensor renamed**: "Cost (forecast real)" → "Cost (refund/balance due)" / German: "Kosten (Prognose Real)" → "Kosten (Guthaben/Nachzahlung)" — clearer about what the sensor actually answers. `entity_id`/`unique_id` unchanged.
- **Dynamic icon for `prognose_real`**: now shows `mdi:thumb-up` when in credit (value ≥ 0), `mdi:thumb-down` when a balance is due (value < 0), falling back to `mdi:calculator-variant` when the value is unknown (e.g. no `verbrauch_sensor` configured).
- README updated with an overview table comparing the three cost sensors (`jahreskosten`, `kosten_bisher`, `prognose_real`).

## [1.12.0] - 2026-07-09

### Changed

- **Consumption projection now uses the actual contract term, not a fixed calendar year**: `verbrauch_hochgerechnet` used to always project onto 365 days regardless of the real contract duration. Now projects onto `(contract end − contract start)` days — important for contracts that switch mid-year. Falls back to 365 for contracts without an end date.
- **Recommended monthly payment** now uses the actual duration of the expiring contract period (frozen at tariff switch) instead of assuming a flat 12 months.
- **Sensor renamed**: "Annual consumption (projected)" → "Consumption (contract term projected)" / German: "Jahresverbrauch (Hochgerechnet)" → "Verbrauch (Vertragslaufzeit hochgerechnet)".
- **Sensor renamed**: "Billing forecast (real)" → "Cost (forecast real)" / German: "Prognose (Real)" → "Kosten (Prognose Real)".
- **Consumption tracking switched to the recorder's cumulative `sum` statistic** instead of the raw sensor state, for both the contract-start offset and the current value. Required for sensors with `state_class: total_increasing` that legitimately reset periodically (some smart-meter integrations reset their raw counter on every reading cycle) — the previous state-based subtraction could produce negative "consumption so far" values for such sensors.
- For meters that reset periodically, configure a true never-resetting cumulative sensor as the consumption sensor where available (e.g. a separate utility meter with `cycle: none`), rather than relying solely on the `sum` statistic.

### Fixed

- **Crash (500 Internal Server Error) when creating/editing a gas contract**: an initial attempt to accept decimal-comma input (`11,2`) for calorific value / state number used a schema validator that `voluptuous_serialize` could not convert to JSON for the frontend. Calorific value and state number are now plain text fields in the schema; comma/dot normalization happens after form submission, with a clean validation error instead of a crash on invalid input.
- **Calorific value / state number now accept decimal commas** (`11,2` as well as `11.2`) — the native HTML5 number field didn't reliably handle commas depending on browser/locale.

## Before 1.12.0

No structured changelog prior to this version.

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
