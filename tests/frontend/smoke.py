"""Browser smoke test of the Tariffy panel (Playwright, headless Chromium).

Loads tests/frontend/preview.html (a mock `hass` fed with fixtures.json) and checks that the panel draws without a
single browser error: every tab in German and English, wide and narrow, dark and light, the states loading / empty /
error, the element getting `hass` before it is defined, the property switcher and its dialog, and every button in the contract rows and in the contract
details that opens a dialog.

Run it from the repository root:

    pip install playwright && python -m playwright install --with-deps chromium
    python tests/frontend/smoke.py

It is a script and not part of `pytest`, because the Home Assistant test plugin blocks sockets and threads that a
browser needs. CI runs it in its own job (see .github/workflows/validate.yml).
"""

from __future__ import annotations

import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
TABS = 6  # overview, costs, contracts, accounts, history, backup
FAILURES: list[str] = []


def check(ok: bool, what: str) -> None:
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILURES.append(what)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def log_message(self, *args):  # noqa: D102
        pass


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(_Quiet, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/tests/frontend/preview.html"


def open_page(browser, url: str, width: int = 1280) -> tuple[Page, list[str]]:
    page = browser.new_page(viewport={"width": width, "height": 900})
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.clock.set_fixed_time("2026-07-12T12:00:00Z")
    page.goto(url)
    page.wait_for_function("() => window.__panel && window.__panel.shadowRoot && window.__panel.shadowRoot.querySelector('.wrap')", timeout=10_000)
    return page, errors


def shadow_count(page: Page, selector: str) -> int:
    return page.evaluate("(s) => window.__panel.shadowRoot.querySelectorAll(s).length", selector)


def click_tab(page: Page, index: int) -> None:
    page.evaluate("(i) => window.__panel.shadowRoot.querySelectorAll('.tab')[i].click()", index)
    page.wait_for_timeout(150)


def tabs_and_variants(browser, base: str) -> None:
    for lang in ("de", "en"):
        for narrow in (False, True):
            for theme in ("dark", "light"):
                name = f"{lang} {'narrow' if narrow else 'wide'} {theme}"
                url = f"{base}?lang={lang}&theme={theme}" + ("&narrow=1" if narrow else "")
                page, errors = open_page(browser, url, 390 if narrow else 1280)
                check(shadow_count(page, ".tab") == TABS, f"{name}: {TABS} tabs")
                check(shadow_count(page, "style") == 1, f"{name}: styles loaded")
                light = page.evaluate("() => window.__panel.classList.contains('light')")
                check(light == (theme == "light"), f"{name}: follows the design of Home Assistant")
                for index in range(TABS):
                    click_tab(page, index)
                    check(shadow_count(page, ".wrap *") > 10, f"{name}: tab {index + 1} has content")
                # every contract opened in the list
                click_tab(page, 2)
                page.evaluate("() => window.__panel.shadowRoot.querySelectorAll('details').forEach((d) => { d.open = true; })")
                page.wait_for_timeout(150)
                check(not errors, f"{name}: no browser error {errors}")
                page.close()


def states(browser, base: str) -> None:
    for query, text in (("state=loading", "geladen"), ("state=empty", "Noch keine"), ("state=error", "Unknown command")):
        page, errors = open_page(browser, f"{base}?lang=de&{query}")
        shown = page.evaluate("() => window.__panel.shadowRoot.textContent")
        check(text in shown, f"{query}: shows '{text}'")
        check(not errors, f"{query}: no browser error {errors}")
        page.close()
    page, errors = open_page(browser, f"{base}?lang=de&late=1")
    check(shadow_count(page, ".tab") == TABS, "hass given before the element is defined: the panel draws itself")
    check(not errors, f"late definition: no browser error {errors}")
    page.close()
    page, errors = open_page(browser, f"{base}?lang=de&admin=0")
    click_tab(page, 2)
    check(shadow_count(page, ".row-actions") == 0, "without administrator rights there are no buttons to change a contract")
    check(shadow_count(page, ".tab") == TABS - 2, "without administrator rights: no tabs for accounts and backup")
    check(not errors, f"no administrator: no browser error {errors}")
    page.close()


OVERLAP_JS = """() => { const r = window.__panel.shadowRoot; const bad = [];
  r.querySelectorAll('summary').forEach((s) => {
    const who = s.querySelector('.who'), end = s.querySelector(':scope > .end, :scope > .row-end');
    if (!who || !end) return;
    const box = end.getBoundingClientRect();
    const walker = document.createTreeWalker(who, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const range = document.createRange(); range.selectNodeContents(node);
      for (const k of range.getClientRects()) {
        if (k.right > box.left + 1 && k.left < box.right && k.bottom > box.top && k.top < box.bottom) {
          bad.push(who.textContent.slice(0, 40)); return;
        }
      }
    }
  });
  return bad; }"""

LONG_NAMES_JS = """() => { const p = window.__panel;
  p._contracts.filter((c) => !['loan'].includes(c.sparte)).forEach((c, i) => {
    c.title = ['Gebäudeversicherung', 'Mici Handyvertrag', 'Rechtsschutzversicherung'][i % 3];
    c.anbieter = 'Sparkassenversicherung'; c.tarif = 'Gebäude Feuer-/Elementarschadenversicherung';
  });
  p._render(); }"""


def long_names(browser, base: str) -> None:
    """Long names and tariffs must never run under the amount next to them (phones, large fonts)."""
    for width in (320, 390, 430, 760, 1280):
        for tab in (0, 2):
            page, errors = open_page(browser, f"{base}?lang=de&theme=light", width)
            page.evaluate(LONG_NAMES_JS)
            click_tab(page, tab)
            bad = page.evaluate(OVERLAP_JS)
            check(not bad, f"long names, {width} px, tab {tab + 1}: no text under the amount {bad}")
            check(not errors, f"long names, {width} px: no browser error {errors}")
            page.close()


# buttons of the details that open a dialog (not the cells of the heatmap and the switches of the statistics)
DETAIL_BUTTONS = ".detail button:not(.hm-c):not(.stat-more):not(.stat-ctl button)"


def dialogs(browser, base: str) -> None:
    """Every button in the contract rows and in the opened contract details: a fresh page each time, so that one
    dialog cannot hide a problem of the next one."""
    url = f"{base}?lang=de"
    page, _ = open_page(browser, url)
    click_tab(page, 2)
    rows = shadow_count(page, ".row-actions button")
    page.evaluate("() => window.__panel.shadowRoot.querySelectorAll('details').forEach((d) => { d.open = true; })")
    page.wait_for_timeout(300)  # the statistics load the history of the meter and draw again
    details = shadow_count(page, DETAIL_BUTTONS)
    page.close()
    check(rows > 0 and details > 0, f"buttons to try: {rows} in the rows, {details} in the details")
    opened = 0
    for where, count in ((".row-actions button", rows), (DETAIL_BUTTONS, details)):
        for i in range(count):
            page, errors = open_page(browser, url)
            click_tab(page, 2)
            page.evaluate("() => window.__panel.shadowRoot.querySelectorAll('details').forEach((d) => { d.open = true; })")
            page.wait_for_timeout(300)
            label = page.evaluate(
                "([s, i]) => { const b = window.__panel.shadowRoot.querySelectorAll(s)[i];"
                " const l = b.getAttribute('aria-label') || b.textContent.trim(); b.click(); return l; }",
                [where, i],
            )
            page.wait_for_timeout(250)
            dialog = shadow_count(page, ".overlay .dialog")
            opened += 1 if dialog else 0
            if dialog:  # the first button of the dialog's own row ("Cancel", "Close") must close it again
                page.keyboard.press("Escape")
                page.wait_for_timeout(100)
            check(not errors, f"{where} #{i} '{label}': no browser error {errors}")
            page.close()
    check(opened > 0, f"{opened} buttons opened a dialog")


def properties(browser, base: str) -> None:
    """The property switcher, the "no contracts here" state and the dialog that manages the properties."""
    root = "window.__panel.shadowRoot"
    page, errors = open_page(browser, f"{base}?lang=de")
    check(shadow_count(page, ".objsel-in option") == 2, "two properties in the switcher")
    selected = page.evaluate(f"() => {root}.querySelector('.objsel-in').value")
    check(selected == "haus", "the default property is shown when the panel opens")
    page.evaluate(f"() => {{ const s = {root}.querySelector('.objsel-in'); s.value = 'ferienwohnung';"
                  " s.dispatchEvent(new Event('change')); }")
    page.wait_for_timeout(150)
    shown = page.evaluate(f"() => {root}.textContent")
    check("Für Ferienwohnung gibt es noch keine Verträge" in shown, "another property shows only its own contracts")
    check(any(c["type"] == "tariffy/objekt_aktiv" for c in page.evaluate("() => window.__calls")),
          "the chosen property is told to the backend (preselection for a new contract)")
    for index in range(TABS - 1):  # every tab of the empty property (the backup tab stays the same)
        click_tab(page, index)
        check(shadow_count(page, ".wrap *") > 3, f"empty property: tab {index + 1} draws")
    # manage: add a property, make it the default, delete it again with its contracts moved
    page.evaluate(f"() => {root}.querySelector('.objsel-btn').click()")
    page.wait_for_timeout(150)
    check(shadow_count(page, ".overlay .obj-row") == 2, "the dialog lists the properties")
    page.evaluate(f"() => {{ const i = {root}.querySelector('[name=obj-new-name]'); i.value = 'Garage';"
                  " i.dispatchEvent(new Event('input')); }")
    page.evaluate(f"() => [...{root}.querySelectorAll('.overlay .actions .btn.go')].pop().click()")
    page.wait_for_timeout(250)
    check(shadow_count(page, ".overlay .obj-row") == 3, "a new property is added")
    check(shadow_count(page, ".objsel-in option") == 3, "and offered in the switcher")
    page.evaluate(f"() => [...{root}.querySelectorAll('.overlay .obj-row')][0].querySelector('.btn.red').click()")
    page.wait_for_timeout(150)
    check(shadow_count(page, ".overlay [name=obj-ziel]") == 1, "deleting a property with contracts asks where they go")
    page.keyboard.press("Escape")
    page.wait_for_timeout(100)
    check(shadow_count(page, ".overlay .dialog") == 0, "Escape closes the dialog")
    check(not errors, f"properties: no browser error {errors}")
    page.close()

    page, errors = open_page(browser, f"{base}?lang=en&objekt=ferienwohnung&narrow=1", 390)
    shown = page.evaluate(f"() => {root}.textContent")
    check("No contracts for Ferienwohnung yet" in shown, "the default property is chosen when the panel opens (narrow)")
    check(not errors, f"default property: no browser error {errors}")
    page.close()

    page, errors = open_page(browser, f"{base}?lang=de&admin=0")
    check(shadow_count(page, ".objsel-in") == 1 and shadow_count(page, ".objsel-btn") == 0,
          "without administrator rights: switch, but not manage")
    check(not errors, f"properties, no administrator: no browser error {errors}")
    page.close()


def create_meter(browser, base: str) -> None:
    """A metered contract without a meter: "Create meter" creates a number helper and a template sensor."""
    root = "window.__panel.shadowRoot"
    for variant in ("ok", "fail"):
        page, errors = open_page(browser, f"{base}?lang=de&zaehler={variant}")
        # the fixtures have no live metered contract without a meter: take the gas contract's meter away
        page.evaluate("""() => { const p = window.__panel; const c = p._all.find((x) => x.sparte === 'gas' && !x.archiviert);
          Object.assign(c, { hat_zaehler: false, zaehlerstand_eingabe: null }); p._open = new Set(p._all.map((x) => x.entry_id)); }""")
        click_tab(page, 2)
        buttons = page.evaluate(f"() => [...{root}.querySelectorAll('.once-add .btn')].filter((b) => b.textContent.includes('Zähler anlegen')).length")
        check(buttons == 1, f"{variant}: only the contract without a meter offers \"Zähler anlegen\"")
        page.evaluate(f"() => [...{root}.querySelectorAll('.once-add .btn')].find((b) => b.textContent.includes('Zähler anlegen')).click()")
        page.wait_for_timeout(200)
        shown = page.evaluate(f"() => {root}.querySelector('.overlay').textContent")
        check("Stromzähler Haus Ablesung" in shown, f"{variant}: the dialog names both helpers")
        check(page.evaluate(f"() => {root}.querySelector('.overlay [name=name]').value") == "Stromzähler Haus",
              f"{variant}: the name is proposed")
        page.evaluate(f"() => [...{root}.querySelectorAll('.overlay .actions .btn.go')].pop().click()")
        page.wait_for_timeout(150)
        check(shadow_count(page, ".overlay .bad") == 1, f"{variant}: the current reading is required")
        page.evaluate(f"() => {{ const i = {root}.querySelector('.overlay [name=stand]'); i.value = '12345,6';"
                      " i.dispatchEvent(new Event('input')); }")
        page.evaluate(f"() => [...{root}.querySelectorAll('.overlay .actions .btn.go')].pop().click()")
        page.wait_for_timeout(300)
        calls = [c for c in page.evaluate("() => window.__calls") if "zaehler" in c["type"] or "input_number" in c["type"]]
        create = next((c for c in calls if c["type"] == "input_number/create"), {})
        check(create.get("initial") == 12345.6 and create.get("unit_of_measurement") == "kWh",
              f"{variant}: the number helper starts at the current reading")
        shown = page.evaluate(f"() => {root}.querySelector('.overlay').textContent")
        if variant == "ok":
            check("angelegt und zugeordnet" in shown, "the meter is created and assigned")
        else:
            check("Template-Sensor nicht angelegt" in shown, "a failure is shown")
            check(any(c["type"] == "input_number/delete" for c in calls), "and the number helper is removed again")
        check(not errors, f"create meter ({variant}): no browser error {errors}")
        page.close()


def estimated(browser, base: str) -> None:
    """A metered contract without a meter: consumption, cost so far and balance are marked as estimated."""
    root = "window.__panel.shadowRoot"
    page, errors = open_page(browser, f"{base}?lang=de")
    page.evaluate("""() => { const p = window.__panel; const c = p._all.find((x) => x.sparte === 'gas' && !x.archiviert);
      Object.assign(c, { verbrauch_geschaetzt: true, hat_zaehler: false, zaehlerstand_eingabe: null });
      p._open = new Set([c.entry_id]); p._render(); }""")
    page.wait_for_timeout(100)
    check("geschätzt (Jahresverbrauch)" in page.evaluate(f"() => {root}.textContent"), "overview: marked as estimated")
    click_tab(page, 1)
    check("geschätzt (Jahresverbrauch)" in page.evaluate(f"() => {root}.textContent"), "costs: marked as estimated")
    click_tab(page, 2)
    shown = page.evaluate(f"() => {root}.textContent")
    check("aus dem Jahresverbrauch geschätzt" in shown, "contract details: the meter section says it is an estimate")
    check(not errors, f"estimated: no browser error {errors}")
    page.close()


ONE = '[data-id="contract-1"]'


def statistik(browser, base: str) -> None:
    """The statistics of a metered contract: rings, bars, the charts from tariffy/verlauf and the heatmap."""
    root = "window.__panel.shadowRoot"
    for query, width in (("?lang=de", 1280), ("?lang=en", 1280), ("?lang=de&narrow=1", 400)):
        page, errors = open_page(browser, f"{base}{query}", width)
        click_tab(page, 2)
        page.evaluate(f"() => {root}.querySelector('details[data-id=\"contract-1\"] summary').click()")
        page.wait_for_timeout(400)
        check(shadow_count(page, f"{ONE} .stat-sec .sring") == 3, f"statistics {query}: three rings")
        check(shadow_count(page, f"{ONE} .stat-charts .stat-plot") == 2, f"statistics {query}: two charts")
        cells = shadow_count(page, f"{ONE} .stat-sec .hm-c:not(.none)")
        check(cells > 12, f"statistics {query}: heatmap with {cells} months")
        page.evaluate(f"() => {root}.querySelectorAll('[data-id=\"contract-1\"] .stat-sec .hm-c:not(.none)')[2].click()")
        page.wait_for_timeout(100)
        check(shadow_count(page, f"{ONE} .stat-sec .hm-c.on") == 1, f"statistics {query}: a month can be picked")
        page.evaluate(f"""() => {{ const s = {root}.querySelector('[data-id="contract-1"] .stat-sec .stat-head select');
          s.value = '2025'; s.dispatchEvent(new Event('change')); }}""")
        page.wait_for_timeout(100)
        check(shadow_count(page, f"{ONE} .stat-charts .stat-plot") == 2, f"statistics {query}: a year can be picked")
        check(shadow_count(page, f"{ONE} .stat-sec .st-row") >= 2, f"statistics {query}: cost overview per term")
        for kind, least in (("jahr", 2), ("monat", 12), ("woche", 12), ("laufzeit", 2)):
            page.evaluate(f"""() => {{ const s = {root}.querySelector('[data-id="contract-1"] .stat-terms select');
              s.value = '{kind}'; s.dispatchEvent(new Event('change')); }}""")
            page.wait_for_timeout(80)
            rows = shadow_count(page, f"{ONE} .stat-terms .st-row")
            check(rows >= least, f"statistics {query}: cost overview '{kind}' with {rows} rows")
            check(shadow_count(page, f"{ONE} .stat-terms .stat-plot") == 1, f"statistics {query}: cost development '{kind}'")
        page.evaluate(f"() => {root}.querySelectorAll('[data-id=\"contract-1\"] .stat-ctl .seg button')[1].click()")
        page.wait_for_timeout(80)
        check(shadow_count(page, f"{ONE} .stat-ctl .seg button.on") == 1, f"statistics {query}: change of the cost can be chosen")
        check(not errors, f"statistics {query}: no browser error {errors}")
        page.close()
    page, errors = open_page(browser, f"{base}?lang=de&verlauf=none")
    click_tab(page, 2)
    page.evaluate(f"() => {root}.querySelector('details[data-id=\"contract-1\"] summary').click()")
    page.wait_for_timeout(300)
    check("noch keine Langzeitstatistik" in page.evaluate(f"() => {root}.textContent"), "statistics: says when there is no history")
    check(not errors, f"statistics without history: no browser error {errors}")
    page.close()


def accounts(browser, base: str) -> None:
    """The tab "Accounts": groups, details with copy buttons, the dialog with its checks, add, edit, delete."""
    root = "window.__panel.shadowRoot"
    for narrow in (False, True):
        page, errors = open_page(browser, f"{base}?lang=de" + ("&narrow=1" if narrow else ""), 390 if narrow else 1280)
        click_tab(page, 3)
        check(shadow_count(page, "details[data-konto]") == 3, f"accounts {narrow=}: three accounts")
        check(shadow_count(page, ".group") == 3, f"accounts {narrow=}: grouped by type")
        text = page.evaluate(f"() => {root}.textContent")
        check("DE89 •••• 3000" in text, f"accounts {narrow=}: the IBAN is masked in the row")
        summary = page.evaluate(f"() => {root}.querySelector('details[data-konto=\"k1\"] summary').textContent")
        check("DE89 3704" not in summary, f"accounts {narrow=}: the full IBAN only in the details")
        page.evaluate(f"() => {root}.querySelector('details[data-konto=\"k1\"] summary').click()")
        page.wait_for_timeout(150)
        check("DE89 3704 0044 0532 0130 00" in page.evaluate(f"() => {root}.textContent"), f"accounts {narrow=}: details show the IBAN")
        check(shadow_count(page, "details[data-konto=\"k1\"] .icon-btn.small") >= 3, f"accounts {narrow=}: copy buttons")
        check(not errors, f"accounts {narrow=}: no browser error {errors}")
        page.close()

    page, errors = open_page(browser, f"{base}?lang=de")
    click_tab(page, 3)
    page.evaluate(f"() => {root}.querySelector('.list-head .btn').click()")
    page.wait_for_timeout(150)
    check(shadow_count(page, ".overlay .dialog") == 1, "accounts: the button opens the dialog")
    check("Keine Passwörter" in page.evaluate(f"() => {root}.querySelector('.overlay').textContent"), "accounts: the dialog warns about passwords")
    check(page.evaluate(f"() => {root}.querySelectorAll('.overlay input[type=password]').length") == 0, "accounts: no password field")
    # a bad IBAN: the field is marked and the dialog stays open
    page.evaluate(f"""() => {{
        const set = (n, v) => {{ const el = {root}.querySelector(`[name=k-${{n}}]`); el.value = v; el.dispatchEvent(new Event('input')); }};
        set('name', 'Neues Konto'); set('iban', 'XX');
        {root}.querySelector('.overlay .btn.go').click();
    }}""")
    page.wait_for_timeout(200)
    check(shadow_count(page, ".overlay .fld.bad [name=k-iban]") == 1, "accounts: a bad IBAN marks its field")
    check(shadow_count(page, ".overlay .err") == 1, "accounts: and says why")
    page.evaluate(f"""() => {{
        const el = {root}.querySelector('[name=k-iban]'); el.value = 'DE02 1203 0000 0000 2020 51'; el.dispatchEvent(new Event('input'));
        {root}.querySelector('.overlay .btn.go').click();
    }}""")
    page.wait_for_timeout(300)
    check(shadow_count(page, ".overlay .dialog") == 0, "accounts: saving closes the dialog")
    check(shadow_count(page, "details[data-konto]") == 4, "accounts: the new account is listed")
    # edit and delete
    page.evaluate(f"() => {root}.querySelector('details[data-konto=\"k2\"] .row-actions .icon-btn').click()")
    page.wait_for_timeout(150)
    check(page.evaluate(f"() => {root}.querySelector('[name=k-name]').value") == "Tagesgeld", "accounts: edit fills the form")
    page.evaluate(f"() => {root}.querySelector('.overlay .btn.red').click()")
    page.wait_for_timeout(100)
    page.evaluate(f"() => {root}.querySelector('.overlay .ask .btn.red').click()")
    page.wait_for_timeout(300)
    check(shadow_count(page, "details[data-konto]") == 3, "accounts: deleting removes the account")
    check(not errors, f"accounts dialog: no browser error {errors}")
    page.close()

    page, errors = open_page(browser, f"{base}?lang=en&konten=none")
    click_tab(page, 3)
    check("No accounts yet" in page.evaluate(f"() => {root}.textContent"), "accounts: empty state")
    check(not errors, f"accounts empty: no browser error {errors}")
    page.close()


def main() -> int:
    server, base = serve()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            tabs_and_variants(browser, base)
            states(browser, base)
            long_names(browser, base)
            dialogs(browser, base)
            properties(browser, base)
            create_meter(browser, base)
            estimated(browser, base)
            statistik(browser, base)
            accounts(browser, base)
            browser.close()
    finally:
        server.shutdown()
    if FAILURES:
        print(f"\n{len(FAILURES)} check(s) failed")
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
