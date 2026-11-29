/* Waste fees: the bins of a contract "Abfallgebühren", their collections, the waste calendar and the questions.
 * Part of the Tariffy panel: tariffy-panel.js loads it with its own version and copies the methods onto the
 * panel element. The methods are written as in the class (they use `this` of the panel). */

export default ({ h, icon, isNum, I18N }) => class {
  /* ----- the block in the details of a contract ----- */
  _abfallSection(c) {
    if (!c.abfall_moeglich) return null;
    const a = c.abfall || { behaelter: [], offen: [] };
    const bins = a.behaelter || [];
    if (!bins.length && !a.quelle && !this._isAdmin) return null;
    const money = (v, digits = 2) => this._money(v, c.currency, { digits });
    const byId = Object.fromEntries(bins.map((b) => [b.id, b]));

    const source = a.quelle === "url" ? this._t("abSourceUrl") : a.quelle === "kalender" ? a.kalender : this._t("abSourceNone");
    const fetched = a.abgerufen ? this._t("abFetched", { d: this._date(String(a.abgerufen).slice(0, 10)), n: String(a.termine_anzahl || 0) }) : null;
    const status = h("div", { class: "row once-row" },
      h("span", {}, this._t("abCalendar"), h("span", { class: "t2", text: [source, fetched].filter(Boolean).join(" · ") }),
        a.fehler ? h("span", { class: "t2 red-t", text: this._abError(a.fehler) }) : null),
      h("span", { text: this._t(a.vortag ? "abAskBefore" : "abAskSameDay", { t: a.uhrzeit || "18:00" }) }),
      this._isAdmin ? h("button", { class: "icon-btn", type: "button", title: this._t("abSettings"), "aria-label": this._t("abSettings"),
        onclick: () => this._openAbfallCfg(c) }, icon("edit")) : null);

    // questions nobody answered yet (also when the notification was swiped away)
    const open = (a.offen || []).map((o) => h("div", { class: "row once-row ab-open" },
      h("span", {}, h("b", { text: this._abDay(o.datum) }),
        h("span", { class: "t2", text: o.behaelter.map((id) => (byId[id] ? byId[id].name : id)).join(", ") })),
      h("span", { class: "t2", text: this._t("abOpen") }),
      this._isAdmin ? h("button", { class: "btn", type: "button", onclick: () => this._openAntwort(c, o) }, this._t("abAnswer")) : null));

    const rows = bins.map((b) => {
      const next = b.naechste_leerung ? this._t("abNext", { d: this._abDay(b.naechste_leerung) }) : this._t("abNoDates");
      const fee = isNum(b.preis) ? this._t("abPerCollection", { v: money(b.preis) }) : this._t("abNoFee");
      const counted = this._t(b.leerungen_bisher === 1 ? "abCollection" : "abCollections", { n: String(b.leerungen_bisher) });
      const extra = b.sonder_bisher ? ` + ${this._t("abExtraN", { n: String(b.sonder_bisher) })}` : "";
      const cost = isNum(b.preis) || b.kosten_bisher ? ` · ${money(b.kosten_bisher)}` : "";
      const forecast = isNum(b.prognose_laufzeit) && b.prognose_laufzeit > b.kosten_bisher
        ? ` · ${this._t("abForecast", { v: money(b.prognose_laufzeit) })}` : "";
      const counter = b.zaehler
        ? h("span", { class: "t2", text: `${this._t("abCounter")}: ${b.zaehler}${this._abCounterState(b.zaehler)}` })
        : this._isAdmin ? h("button", { class: "linkish", type: "button", onclick: () => this._openBZaehler(c, b) }, this._t("abCounterCreate")) : null;
      return h("div", { class: "aussen-row ab-row" },
        h("div", { class: "an" }, h("span", { class: "ab-ico" }, icon(`waste_${b.art}`)), b.name,
          h("span", { class: "t2", text: `${next} · ${fee}${b.nachfragen ? "" : ` · ${this._t("abNoAsk")}`}` })),
        this._isAdmin ? h("div", { class: "ab-btns" },
          h("button", { class: "icon-btn", type: "button", title: this._t("abCollectionsEdit"), "aria-label": this._t("abCollectionsEdit"),
            onclick: () => this._openLeerungen(c, b) }, icon("meter")),
          h("button", { class: "icon-btn", type: "button", title: this._t("abBinEdit"), "aria-label": this._t("abBinEdit"),
            onclick: () => this._openBehaelter(c, b) }, icon("edit"))) : null,
        h("div", { class: "av", text: `${counted}${extra}${cost}${forecast}` }),
        h("div", { class: "av" }, counter));
    });

    const total = bins.length ? h("div", { class: "row" },
      h("span", { text: this._t("abTotal") }),
      h("span", { text: `${money(a.kosten_bisher)} · ${this._t("abNextYear", { v: money(a.kosten_jahr) })}` })) : null;
    // with the annual fee of the notice: what is left of the prepayment, and the expected settlement at the end of the term
    const tone = (v) => (v < 0 ? "red-t" : v > 0 ? "green-t" : "");
    const balance = isNum(a.jahresgebuehr) && isNum(c.guthaben_bisher) ? [
      h("div", { class: "row" }, h("span", { text: this._t("abAnnualFee") }),
        h("span", { text: `${money(a.jahresgebuehr)}${isNum(c.abschlag_jahr) ? ` · ${this._t("abPrepaid", { v: money(Math.max(0, c.abschlag_jahr - a.jahresgebuehr)) })}` : ""}` })),
      h("div", { class: "row" }, h("span", { text: this._t("abLeft") }),
        h("span", { class: tone(c.guthaben_bisher), text: this._money(c.guthaben_bisher, c.currency, { sign: true, digits: 2 }) })),
      isNum(c.prognose_real) ? h("div", { class: "row" }, h("span", { text: this._t("abSettlement") }),
        h("span", { class: tone(c.prognose_real), text: `${this._money(c.prognose_real, c.currency, { sign: true, digits: 2 })} · ${this._t(c.prognose_real < 0 ? "abDue" : "abRefund")}` })) : null,
    ] : null;

    return h("div", { class: "sec aussen-sec ab-sec" }, h("h4", { text: this._t("abSec") }),
      status, open,
      rows.length ? h("div", { class: "aussen-list" }, rows) : h("p", { class: "hint", text: this._t("abNoBins") }),
      total, balance,
      this._isAdmin ? h("div", { class: "once-add" },
        h("button", { class: "btn", type: "button", onclick: () => this._openBehaelter(c, null) }, icon("plus"), this._t("abBinAdd")),
        a.quelle ? h("button", { class: "btn", type: "button", onclick: () => this._abfallFetch(c) }, icon("renew"), this._t("abFetchNow")) : null,
        a.quelle && bins.length && a.ziele_anzahl ? h("button", { class: "btn", type: "button", onclick: () => this._abfallTest(c) }, icon("plan"), this._t("abTest")) : null) : null,
      this._abNote && this._abNote.id === c.entry_id ? h("p", { class: this._abNote.bad ? "err" : "hint", role: "status", text: this._abNote.text }) : null);
  }

  _abDay(iso) {
    const d = this._parse(iso);
    if (!d) return "–";
    const day = new Intl.DateTimeFormat(this._locale, { weekday: "short" }).format(d);
    return `${day}, ${this._date(iso)}`;
  }

  _abCounterState(entity) {
    const st = this._hass && this._hass.states[entity];
    return st && st.state !== "unavailable" && st.state !== "unknown" ? ` (${st.state})` : "";
  }

  _abError(code) {
    const key = `abErr_${code}`;
    return I18N[this._lang][key] || I18N.en[key] ? this._t(key) : this._t("abErr", { c: String(code) });
  }

  _abErrorOf(err) {
    const code = String((err && (err.code || (err.body && err.body.code))) || "");
    return code ? this._abError(code) : this._errorText(err);
  }

  /* fetch the dates now / send the question for the next collection day now (administrators) */
  async _abfallFetch(c) {
    this._abNote = { id: c.entry_id, text: this._t("abFetching"), bad: false };
    this._render();
    try {
      const r = await this._hass.callWS({ type: "tariffy/abfall_abrufen", entry_id: c.entry_id });
      this._abNote = { id: c.entry_id, text: this._t("abFetchedNow", { n: String(r.anzahl) }), bad: false };
    } catch (err) {
      this._abNote = { id: c.entry_id, text: this._abErrorOf(err), bad: true };
    }
    this._render();
  }

  async _abfallTest(c) {
    try {
      const r = await this._hass.callWS({ type: "tariffy/leerung_test", entry_id: c.entry_id });
      this._abNote = { id: c.entry_id, text: r.behaelter.length ? this._t("abTestSent", { d: this._abDay(r.datum) }) : this._t("abTestNothing"), bad: false };
    } catch (err) {
      this._abNote = { id: c.entry_id, text: this._abErrorOf(err), bad: true };
    }
    this._render();
  }

  _abSpec(name, kind, label, extra = {}) {
    return { name, kind, label, required: false, min: null, domains: [], custom: false, options: [], initial: "", ...extra };
  }

  _abFields(dlg) {
    return h("div", { class: "fields" }, dlg.fields.map((f) => {
      const error = dlg.fieldErrors[f.name];
      const text = h("span", { class: "lbl", text: f.label });
      return h("label", { class: `fld${f.kind === "boolean" ? " bool" : ""}${error ? " bad" : ""}`, for: `f-${f.name}` },
        f.kind === "boolean" ? [this._fieldInput(dlg, f), text] : [text, this._fieldInput(dlg, f)],
        error ? h("div", { class: "ferr", text: error }) : null);
    }));
  }

  async _abCall(dlg, message, render) {
    dlg.stage = "saving";
    dlg.message = null;
    render();
    try {
      const result = await this._hass.callWS(message);
      return result === undefined ? {} : result;
    } catch (err) {
      if (this._dlg !== dlg) return null;
      dlg.stage = "form";
      dlg.asking = null;
      dlg.message = this._abErrorOf(err);
      render();
      return null;
    }
  }

  /* ----- settings: calendar address or calendar entity, time of the question, the devices ----- */
  async _openAbfallCfg(c) {
    this._closeFlow();
    const dlg = { mode: "abfallCfg", stage: "loading", id: c.entry_id, name: c.title, fields: [], values: {}, fieldErrors: {}, message: null, asking: null, dienste: [], ziele: [] };
    this._dlg = dlg;
    this._renderAbfallCfg();
    try {
      const r = await this._hass.callWS({ type: "tariffy/abfall_einstellungen", entry_id: c.entry_id });
      if (this._dlg !== dlg) return;
      dlg.dienste = r.dienste || [];
      dlg.ziele = [...(r.ziele || [])];
      for (const z of dlg.ziele) if (!dlg.dienste.includes(z)) dlg.dienste.push(z);
      dlg.fields = [
        this._abSpec("url", "text", this._t("abUrl")),
        this._abSpec("kalender", "entity", this._t("abCalendarEntity"), { domains: ["calendar"] }),
        this._abSpec("uhrzeit", "text", this._t("abTime")),
        this._abSpec("vortag", "select", this._t("abWhen"), { options: [
          { value: "1", label: this._t("abWhenBefore") }, { value: "0", label: this._t("abWhenSameDay") }] }),
        this._abSpec("jahresgebuehr", "number", this._t("abAnnualFeeField"), { min: 0 }),
      ];
      dlg.values = { url: r.url || "", kalender: r.kalender || "", uhrzeit: r.uhrzeit || "18:00", vortag: r.vortag ? "1" : "0",
        jahresgebuehr: isNum(r.jahresgebuehr) ? String(r.jahresgebuehr) : "" };
      dlg.stage = "form";
    } catch (err) {
      if (this._dlg !== dlg) return;
      dlg.stage = "form";
      dlg.message = this._abErrorOf(err);
    }
    this._renderAbfallCfg();
  }

  async _saveAbfallCfg() {
    const dlg = this._dlg;
    const values = { ...dlg.values, vortag: dlg.values.vortag !== "0", ziele: dlg.ziele,
      jahresgebuehr: String(dlg.values.jahresgebuehr ?? "").trim().replace(",", ".") || null };
    const ok = await this._abCall(dlg, { type: "tariffy/abfall_save", entry_id: dlg.id, values }, () => this._renderAbfallCfg());
    if (ok === null) return;
    if (this._dlg === dlg) this._closeFlow();
    this._render();
  }

  _renderAbfallCfg() {
    const dlg = this._dlg;
    if (!dlg) return;
    const busy = dlg.stage === "saving" || dlg.stage === "loading";
    const body = [h("h2", { id: "dlg-title", text: this._t("abSettings") }), h("p", { class: "hint", text: dlg.name })];
    if (dlg.stage === "loading") body.push(h("p", { class: "hint", text: this._t("dlgLoading") }));
    else {
      body.push(h("p", { class: "hint", text: this._t("abSettingsHint") }), this._abFields(dlg),
        h("p", { class: "hint", text: this._t("abAnnualFeeHint") }));
      body.push(h("div", { class: "fld" }, h("span", { class: "lbl", text: this._t("abTargets") }),
        dlg.dienste.length ? h("div", { class: "ab-checks" }, dlg.dienste.map((name) => h("label", { class: "check" },
          h("input", { type: "checkbox", checked: dlg.ziele.includes(name) ? "" : null, onchange: (ev) => {
            dlg.ziele = ev.target.checked ? [...dlg.ziele, name] : dlg.ziele.filter((z) => z !== name);
          } }),
          h("span", { text: `notify.${name}` })))) : h("p", { class: "hint", text: this._t("abNoTargets") }),
        h("p", { class: "hint", text: this._t("abTargetsHint") })));
    }
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    body.push(h("div", { class: "actions" },
      dlg.stage === "loading" ? null : h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "dlgSave"), onclick: () => this._saveAbfallCfg() }),
      h("button", { class: "btn", type: "button", disabled: dlg.stage === "saving" ? "" : null, text: this._t("actCancel"), onclick: () => this._closeFlow() })));
    this._mountDialog(dlg, body, busy);
  }

  /* ----- a bin: name, kind, size, the title in the calendar, the fee per collection with price changes ----- */
  _openBehaelter(c, b) {
    this._closeFlow();
    const found = ((c.abfall && c.abfall.titel_gefunden) || []).map((t) => ({ value: t.titel, label: t.titel }));
    const prices = Object.entries((b && b.preise) || {});
    const extra = Object.entries((b && b.sonder_preise) || {});
    const kinds = I18N[this._lang].abfallArt || I18N.en.abfallArt;
    const fields = [
      this._abSpec("name", "text", this._t("abName"), { required: true }),
      this._abSpec("art", "select", this._t("abKind"), { options: Object.entries(kinds).map(([value, label]) => ({ value, label })) }),
      this._abSpec("groesse", "number", this._t("abSize")),
      this._abSpec("titel", "select", this._t("abTitle"), { custom: true, options: found }),
    ];
    const values = {
      name: (b && b.name) || "", art: (b && b.art) || "rest", groesse: b && isNum(b.groesse) ? String(b.groesse) : "",
      titel: ((b && b.titel) || []).join("; "), nachfragen: b ? b.nachfragen !== false : true,
    };
    for (let i = 0; i < 3; i += 1) {
      fields.push(this._abSpec(`ab${i}`, "date", this._t("abPriceFrom")), this._abSpec(`preis${i}`, "number", this._t("abPrice")));
      values[`ab${i}`] = prices[i] ? prices[i][0] : i === 0 && !b ? `${new Date().getFullYear()}-01-01` : "";
      values[`preis${i}`] = prices[i] ? String(prices[i][1]) : "";
    }
    for (let i = 0; i < 2; i += 1) {
      fields.push(this._abSpec(`sab${i}`, "date", this._t("abPriceFrom")), this._abSpec(`sonder${i}`, "number", this._t("abExtraPrice")));
      values[`sab${i}`] = extra[i] ? extra[i][0] : "";
      values[`sonder${i}`] = extra[i] ? String(extra[i][1]) : "";
    }
    fields.push(this._abSpec("nachfragen", "boolean", this._t("abAskThis")));
    fields.push(this._abSpec("zaehler", "entity", this._t("abCounterExisting"), { domains: ["counter"] }));
    values.zaehler = (b && b.zaehler) || "";
    this._dlg = { mode: "behaelter", stage: "form", id: c.entry_id, name: c.title, bid: b ? b.id : null, fields, values, fieldErrors: {}, message: null, asking: null };
    this._renderBehaelter();
  }

  async _saveBehaelter() {
    const dlg = this._dlg;
    const v = dlg.values;
    const list = (keyFrom, keyValue, n) => [...Array(n).keys()]
      .map((i) => ({ ab: v[`${keyFrom}${i}`] || "", betrag: String(v[`${keyValue}${i}`] ?? "").trim() }))
      .filter((p) => p.ab || p.betrag)
      .map((p) => ({ ab: p.ab || `${new Date().getFullYear()}-01-01`, betrag: p.betrag }));
    const values = {
      name: String(v.name || "").trim(), art: v.art, groesse: String(v.groesse || "").trim() || null,
      titel: String(v.titel || "").split(";").map((t) => t.trim()).filter(Boolean),
      preise: list("ab", "preis", 3), sonder_preise: list("sab", "sonder", 2), nachfragen: Boolean(v.nachfragen),
      zaehler: String(v.zaehler || "").trim(),
    };
    dlg.fieldErrors = {};
    if (!values.name) { dlg.fieldErrors.name = this._t("abErr_invalid_name"); this._renderBehaelter(); return; }
    const message = { type: "tariffy/behaelter_save", entry_id: dlg.id, values, ...(dlg.bid ? { behaelter: dlg.bid } : {}) };
    if (await this._abCall(dlg, message, () => this._renderBehaelter()) === null) return;
    if (this._dlg === dlg) this._closeFlow();
    this._render();
  }

  async _deleteBehaelter() {
    const dlg = this._dlg;
    if (await this._abCall(dlg, { type: "tariffy/behaelter_delete", entry_id: dlg.id, behaelter: dlg.bid }, () => this._renderBehaelter()) === null) return;
    if (this._dlg === dlg) this._closeFlow();
    this._render();
  }

  _renderBehaelter() {
    const dlg = this._dlg;
    if (!dlg) return;
    const busy = dlg.stage === "saving";
    const pick = (names) => ({ ...dlg, fields: dlg.fields.filter((f) => names.includes(f.name)) });
    const body = [
      h("h2", { id: "dlg-title", text: this._t(dlg.bid ? "abBinEdit" : "abBinAdd") }),
      h("p", { class: "hint", text: dlg.name }),
      this._abFields(pick(["name", "art", "groesse", "titel"])),
      h("p", { class: "hint", text: this._t("abTitleHint") }),
      h("h3", { class: "ab-sub", text: this._t("abPrices") }),
      h("div", { class: "ab-pairs" }, this._abFields(pick(["ab0", "preis0", "ab1", "preis1", "ab2", "preis2"]))),
      h("p", { class: "hint", text: this._t("abPricesHint") }),
      h("h3", { class: "ab-sub", text: this._t("abExtraPrices") }),
      h("div", { class: "ab-pairs" }, this._abFields(pick(["sab0", "sonder0", "sab1", "sonder1"]))),
      this._abFields(pick(["nachfragen"])),
      this._abFields(pick(["zaehler"])),
      h("p", { class: "hint", text: this._t("abCounterExistingHint") }),
    ];
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    const buttons = [];
    if (dlg.asking === "delete") {
      buttons.push(h("div", { class: "ask" }, h("span", { text: this._t("abBinDeleteAsk") }),
        h("button", { class: "btn red", type: "button", disabled: busy ? "" : null, text: this._t("onceDeleteYes"), onclick: () => this._deleteBehaelter() }),
        h("button", { class: "btn", type: "button", text: this._t("actCancel"), onclick: () => { dlg.asking = null; this._renderBehaelter(); } })));
    } else {
      buttons.push(h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "dlgSave"), onclick: () => this._saveBehaelter() }));
      buttons.push(h("button", { class: "btn", type: "button", disabled: busy ? "" : null, text: this._t("actCancel"), onclick: () => this._closeFlow() }));
      if (dlg.bid) buttons.push(h("button", { class: "btn red", type: "button", disabled: busy ? "" : null, text: this._t("abBinDelete"), onclick: () => { dlg.asking = "delete"; this._renderBehaelter(); } }));
    }
    body.push(h("div", { class: "actions" }, buttons));
    this._mountDialog(dlg, body, busy);
  }

  /* ----- the counter helper of a bin: a real helper of Home Assistant plus a template sensor with statistics ----- */
  _openBZaehler(c, b) {
    this._closeFlow();
    const name = this._t("abCounterName", { name: b.name });
    this._dlg = { mode: "bzaehler", stage: "form", id: c.entry_id, name: c.title, bid: b.id, art: b.art,
      fields: [this._abSpec("name", "text", this._t("zName"), { required: true })], values: { name }, fieldErrors: {}, message: null, asking: null };
    this._renderBZaehler();
  }

  async _saveBZaehler() {
    const dlg = this._dlg;
    const name = String(dlg.values.name || "").trim();
    if (!name || name.length > 60) { dlg.fieldErrors = { name: this._t("zErr_name") }; this._renderBZaehler(); return; }
    dlg.stage = "saving";
    dlg.message = null;
    this._renderBZaehler();
    let helper = null;
    try {
      // the counter helper, the same way the helper settings of Home Assistant create it
      helper = await this._hass.callWS({ type: "counter/create", name, initial: 0, step: 1, minimum: 0, restore: true, icon: "mdi:delete-empty" });
      await this._hass.callWS({ type: "tariffy/behaelter_zaehler", entry_id: dlg.id, behaelter: dlg.bid, zaehler: helper.id, name });
    } catch (err) {
      if (helper && helper.id) { // do not leave half a counter behind
        try { await this._hass.callWS({ type: "counter/delete", counter_id: helper.id }); } catch (_e) { /* stays a helper */ }
      }
      if (this._dlg !== dlg) return;
      dlg.stage = "form";
      dlg.message = err && err.code === "unknown_command" ? this._t("abErr_counter") : this._zError(err);
      this._renderBZaehler();
      return;
    }
    if (this._dlg !== dlg) return;
    dlg.stage = "done";
    this._renderBZaehler();
  }

  _renderBZaehler() {
    const dlg = this._dlg;
    if (!dlg) return;
    const busy = dlg.stage === "saving";
    if (dlg.stage === "done") {
      this._mountDialog(dlg, [
        h("h2", { id: "dlg-title", text: this._t("abCounterCreate") }),
        h("p", { class: "zok", role: "status", text: this._t("zDone", { name: dlg.values.name }) }),
        h("div", { class: "actions" }, h("button", { class: "btn go", type: "button", text: this._t("dlgClose"), onclick: () => this._closeFlow() })),
      ], false);
      return;
    }
    const body = [
      h("h2", { id: "dlg-title", text: this._t("abCounterCreate") }),
      h("p", { class: "hint", text: dlg.name }),
      h("p", { class: "hint", text: this._t("abCounterHint") }),
      this._abFields(dlg),
    ];
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    body.push(h("div", { class: "actions" },
      h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "zCreateGo"), onclick: () => this._saveBZaehler() }),
      h("button", { class: "btn", type: "button", disabled: busy ? "" : null, text: this._t("actCancel"), onclick: () => this._closeFlow() })));
    this._mountDialog(dlg, body, busy);
  }

  /* ----- the collections of a bin: add one later (or an extra collection), delete a wrong one ----- */
  _openLeerungen(c, b) {
    this._closeFlow();
    const today = new Date();
    const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    this._dlg = { mode: "leerungen", stage: "form", id: c.entry_id, name: `${c.title} · ${b.name}`, bid: b.id, entry: c.entry_id,
      fields: [this._abSpec("datum", "date", this._t("abDate"), { required: true }), this._abSpec("sonder", "boolean", this._t("abExtra"))],
      values: { datum: iso, sonder: false }, fieldErrors: {}, message: null, asking: null };
    this._renderLeerungen();
  }

  _abBin(dlg) {
    const c = (this._contracts || []).find((x) => x.entry_id === dlg.entry);
    return ((c && c.abfall && c.abfall.behaelter) || []).find((x) => x.id === dlg.bid) || null;
  }

  async _saveLeerung() {
    const dlg = this._dlg;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(dlg.values.datum || ""))) { dlg.fieldErrors = { datum: this._t("abErr_invalid_datum") }; this._renderLeerungen(); return; }
    const r = await this._abCall(dlg, { type: "tariffy/leerung_save", entry_id: dlg.id, behaelter: dlg.bid, datum: dlg.values.datum, sonder: Boolean(dlg.values.sonder) }, () => this._renderLeerungen());
    if (r === null || this._dlg !== dlg) return;
    dlg.stage = "form";
    dlg.note = null;
    dlg.message = r.neu ? null : this._t("abAlready");
    this._renderLeerungen();
  }

  /* dates as the user pastes them: 13.01.2026, 13.1.26 or 2026-01-13, one per line or separated by commas or spaces */
  _abDates(text) {
    const dates = [];
    const bad = [];
    for (const part of String(text || "").split(/[\s,;]+/).filter(Boolean)) {
      let m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(part);
      let y; let mo; let d;
      if (m) { [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])]; }
      else if ((m = /^(\d{1,2})\.(\d{1,2})\.(\d{2}|\d{4})$/.exec(part))) {
        [d, mo, y] = [Number(m[1]), Number(m[2]), Number(m[3])];
        if (y < 100) y += 2000;
      } else { bad.push(part); continue; }
      const dt = new Date(y, mo - 1, d);
      if (dt.getFullYear() !== y || dt.getMonth() !== mo - 1 || dt.getDate() !== d) { bad.push(part); continue; }
      dates.push(`${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
    }
    return { dates: [...new Set(dates)].sort(), bad };
  }

  async _saveLeerungenListe() {
    const dlg = this._dlg;
    const { dates, bad } = this._abDates(dlg.bulk);
    if (bad.length || !dates.length) {
      dlg.message = bad.length ? this._t("abBulkBad", { v: bad.slice(0, 5).join(", ") }) : this._t("abBulkEmpty");
      this._renderLeerungen();
      return;
    }
    const r = await this._abCall(dlg, { type: "tariffy/leerungen_nachtragen", entry_id: dlg.id, behaelter: dlg.bid, daten: dates, zaehlen: dlg.bulkCount !== false },
      () => this._renderLeerungen());
    if (r === null || this._dlg !== dlg) return;
    dlg.stage = "form";
    dlg.bulk = "";
    dlg.message = null;
    dlg.note = this._t("abBulkDone", { n: String(r.neu), m: String(dates.length - r.neu) });
    this._renderLeerungen();
  }

  async _deleteLeerung(datum, sonder) {
    const dlg = this._dlg;
    const r = await this._abCall(dlg, { type: "tariffy/leerung_delete", entry_id: dlg.id, behaelter: dlg.bid, datum, sonder }, () => this._renderLeerungen());
    if (r === null || this._dlg !== dlg) return;
    dlg.stage = "form";
    this._renderLeerungen();
  }

  _renderLeerungen() {
    const dlg = this._dlg;
    if (!dlg) return;
    const busy = dlg.stage === "saving";
    const b = this._abBin(dlg) || { letzte: [], letzte_sonder: [] };
    const item = (datum, sonder) => h("div", { class: "row once-row" },
      h("span", { text: `${this._abDay(datum)}${sonder ? ` · ${this._t("abExtra")}` : ""}` }), h("span", {}),
      h("button", { class: "icon-btn", type: "button", disabled: busy ? "" : null, title: this._t("abDelete"), "aria-label": this._t("abDelete"),
        onclick: () => this._deleteLeerung(datum, sonder) }, icon("close")));
    const list = [...(b.letzte || []).map((d) => item(d, false)), ...(b.letzte_sonder || []).map((d) => item(d, true))];
    const body = [
      h("h2", { id: "dlg-title", text: this._t("abCollectionsEdit") }),
      h("p", { class: "hint", text: dlg.name }),
      list.length ? h("div", { class: "ab-list" }, list) : h("p", { class: "hint", text: this._t("abNone") }),
      h("h3", { class: "ab-sub", text: this._t("abAddLater") }),
      this._abFields(dlg),
      h("p", { class: "hint", text: this._t("abAddHint") }),
      h("div", { class: "actions" },
        h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "abAddGo"), onclick: () => this._saveLeerung() })),
      h("h3", { class: "ab-sub", text: this._t("abBulk") }),
    ];
    const area = h("textarea", { id: "f-bulk", rows: "5", spellcheck: "false", placeholder: "13.01.2026\n27.01.2026\n10.02.2026",
      style: "font-family:monospace", oninput: (ev) => { dlg.bulk = ev.target.value; } });
    area.value = dlg.bulk || "";
    body.push(h("label", { class: "fld", for: "f-bulk" }, h("span", { class: "lbl", text: this._t("abBulkDates") }), area));
    body.push(h("label", { class: "check" },
      h("input", { type: "checkbox", checked: dlg.bulkCount !== false ? "" : null, onchange: (ev) => { dlg.bulkCount = ev.target.checked; } }),
      h("span", { text: this._t("abBulkCount") })));
    body.push(h("p", { class: "hint", text: this._t("abBulkHint") }));
    if (dlg.note) body.push(h("p", { class: "zok", role: "status", text: dlg.note }));
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    body.push(h("div", { class: "actions" },
      h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "abBulkGo"), onclick: () => this._saveLeerungenListe() }),
      h("button", { class: "btn", type: "button", disabled: busy ? "" : null, text: this._t("dlgClose"), onclick: () => this._closeFlow() })));
    this._mountDialog(dlg, body, busy);
  }

  /* ----- answer an open question in the panel ----- */
  _openAntwort(c, o) {
    this._closeFlow();
    const bins = ((c.abfall && c.abfall.behaelter) || []).filter((b) => o.behaelter.includes(b.id));
    this._dlg = { mode: "antwort", stage: "form", id: c.entry_id, name: c.title, datum: o.datum,
      fields: bins.map((b) => this._abSpec(`b_${b.id}`, "boolean", b.name)),
      values: Object.fromEntries(bins.map((b) => [`b_${b.id}`, true])), fieldErrors: {}, message: null, asking: null };
    this._renderAntwort();
  }

  async _saveAntwort(none) {
    const dlg = this._dlg;
    const chosen = none ? [] : dlg.fields.filter((f) => dlg.values[f.name]).map((f) => f.name.slice(2));
    if (await this._abCall(dlg, { type: "tariffy/leerung_antwort", entry_id: dlg.id, datum: dlg.datum, behaelter: chosen }, () => this._renderAntwort()) === null) return;
    if (this._dlg === dlg) this._closeFlow();
    this._render();
  }

  _renderAntwort() {
    const dlg = this._dlg;
    if (!dlg) return;
    const busy = dlg.stage === "saving";
    const body = [
      h("h2", { id: "dlg-title", text: this._t("abAnswerTitle", { d: this._abDay(dlg.datum) }) }),
      h("p", { class: "hint", text: dlg.name }),
      h("p", { class: "hint", text: this._t("abAnswerHint") }),
      this._abFields(dlg),
    ];
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    body.push(h("div", { class: "actions" },
      h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t(busy ? "dlgSaving" : "abAnswerGo"), onclick: () => this._saveAntwort(false) }),
      h("button", { class: "btn", type: "button", disabled: busy ? "" : null, text: this._t("abAnswerNone"), onclick: () => this._saveAntwort(true) }),
      h("button", { class: "btn", type: "button", disabled: busy ? "" : null, text: this._t("actCancel"), onclick: () => this._closeFlow() })));
    this._mountDialog(dlg, body, busy);
  }
};
