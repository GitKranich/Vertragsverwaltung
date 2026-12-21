/* Tab "Accounts" (Konten): bank accounts, cards and securities accounts with their master data, as an overview only.
 * Administrators only: the backend sends the accounts to them alone (IBAN, user name and the like are personal data).
 * There is deliberately no field for passwords, PINs or TANs, only a hint where they are kept.
 * Part of the Tariffy panel: tariffy-panel.js loads it with its own version and copies the methods onto the panel
 * element. The methods are written as in the class (they use `this` of the panel). */

const KONTOARTEN = ["giro", "tagesgeld", "festgeld", "sparkonto", "kreditkarte", "depot", "darlehen", "bausparen", "paypal", "sonstiges"];
const KONTO_ICON = { kreditkarte: "card", depot: "depot", paypal: "card" };
// the fields of the form, in this order; "wide" ones take the whole width
const KONTO_FELDER = [
  { name: "name", key: "kName", required: true },
  { name: "kontoart", key: "kArt", kind: "select" },
  { name: "bank", key: "kBank" },
  { name: "inhaber", key: "kInhaber" },
  { name: "iban", key: "kIban", placeholder: "DE.. .... .... .... .... ..", mono: true },
  { name: "bic", key: "kBic", mono: true },
  { name: "kontonummer", key: "kKontonummer" },
  { name: "blz", key: "kBlz" },
  { name: "online_banking", key: "kOnline", placeholder: "https://", wide: true },
  { name: "kundennummer", key: "kKundennummer" },
  { name: "benutzername", key: "kBenutzer" },
  { name: "zugang_hinweis", key: "kZugang", placeholderKey: "kZugangPh", wide: true },
  { name: "telefon", key: "kTelefon" },
  { name: "waehrung", key: "kWaehrung", placeholder: "EUR" },
  { name: "icon", key: "kIcon", placeholder: "mdi:bank" },
  { name: "notiz", key: "kNotiz", kind: "textarea", wide: true },
];

/* IBAN in groups of four, as printed on a bank card or statement */
const ibanGroups = (iban) => String(iban || "").replace(/(.{4})/g, "$1 ").trim();
const ibanMasked = (iban) => (typeof iban === "string" && iban.length >= 8 ? `${iban.slice(0, 4)} •••• ${iban.slice(-4)}` : iban || "");

export default ({ h, icon, ownIcon, I18N }) => class {
  /* the accounts of the chosen property (all of them while there are no properties) */
  get _kontenHier() {
    const list = Array.isArray(this._konten) ? this._konten : [];
    return this._objekt && (this._objekte || []).length ? list.filter((k) => k.objekt_id === this._objekt) : list;
  }

  _kontoArt(key) {
    const labels = (I18N[this._lang] && I18N[this._lang].kontoarten) || I18N.en.kontoarten;
    return labels[key] || key;
  }

  _kontoIcon(k) {
    const own = ownIcon(k.icon);
    return own && customElements.get("ha-icon")
      ? Object.assign(document.createElement("ha-icon"), { icon: own, className: "own-icon" })
      : icon(KONTO_ICON[k.kontoart] || "bank");
  }

  _kontenTab() {
    const list = this._kontenHier;
    const head = h("div", { class: "list-head" },
      h("button", { class: "btn blue", type: "button", onclick: () => this._openKonto(null) }, icon("plus"), this._t("kAdd")));
    if (!list.length) {
      return h("div", {}, head, h("div", { class: "state" },
        h("h2", { text: this._t("kEmptyTitle") }),
        h("p", { text: this._t("kEmptyText") })));
    }
    const groups = KONTOARTEN.map((art) => {
      const items = list.filter((k) => (KONTOARTEN.includes(k.kontoart) ? k.kontoart : "sonstiges") === art)
        .sort((a, b) => a.name.localeCompare(b.name, this._locale));
      return items.length ? h("section", { class: "group" },
        h("h3", { class: "group-title" }, h("span", { text: this._kontoArt(art) }), h("span", { class: "count", text: String(items.length) })),
        items.map((k) => this._kontoDetail(k))) : null;
    });
    return h("div", {}, head, h("p", { class: "hint konto-hint", text: this._t("kHint") }), groups);
  }

  /* copy a value (IBAN, BIC, user name) to the clipboard; the button shows a tick for a moment */
  async _kontoCopy(key, value) {
    try {
      await navigator.clipboard.writeText(value);
      this._kCopied = key;
    } catch (_err) {
      this._kCopied = `${key}:failed`;
    }
    this._render();
    setTimeout(() => { if (this._kCopied && this._kCopied.startsWith(key)) { this._kCopied = null; this._render(); } }, 1500);
  }

  _kontoDetail(k) {
    const copyBtn = (key, value) => {
      const done = this._kCopied === key;
      const label = this._t(this._kCopied === `${key}:failed` ? "kCopyFailed" : done ? "kCopied" : "kCopy");
      return h("button", { class: "icon-btn small", type: "button", title: label, "aria-label": label,
        onclick: () => this._kontoCopy(key, value) }, icon(done ? "check" : "copy"));
    };
    const row = (label, value, extra) => (value ? h("div", { class: "row" }, h("span", { text: label }),
      h("span", { class: extra && extra.mono ? "konto-val mono" : "konto-val" },
        h("span", { text: String(value), style: extra && extra.multi ? "white-space: pre-line" : null }),
        extra && extra.copy ? copyBtn(`${k.id}:${extra.copy}`, extra.raw || String(value)) : null)) : null);
    const link = (label, value, href) => (value ? h("div", { class: "row" }, h("span", { text: label }),
      h("span", {}, h("a", { href, target: "_blank", rel: "noopener noreferrer", text: String(value) }))) : null);
    const section = (title, rows) => {
      const filled = rows.filter(Boolean);
      return filled.length ? h("div", { class: "sec" }, h("h4", { text: title }), filled) : null;
    };
    const online = typeof k.online_banking === "string" && /^https:\/\/[^\s]+$/i.test(k.online_banking) ? k.online_banking : null;
    const tel = typeof k.telefon === "string" ? k.telefon.replace(/[^0-9+]/g, "") : "";
    const sections = [
      section(this._t("kSecKonto"), [
        row(this._t("kArt"), this._kontoArt(k.kontoart)),
        row(this._t("kBank"), k.bank),
        row(this._t("kInhaber"), k.inhaber),
        row(this._t("kIban"), k.iban ? ibanGroups(k.iban) : null, { mono: true, copy: "iban", raw: k.iban }),
        row(this._t("kBic"), k.bic, { mono: true, copy: "bic" }),
        row(this._t("kKontonummer"), k.kontonummer, { copy: "konto" }),
        row(this._t("kBlz"), k.blz),
        row(this._t("kWaehrung"), k.waehrung),
      ]),
      section(this._t("kSecZugang"), [
        online ? link(this._t("kOnline"), online.replace(/^https:\/\//i, ""), online) : null,
        row(this._t("kKundennummer"), k.kundennummer, { copy: "kunde" }),
        row(this._t("kBenutzer"), k.benutzername, { copy: "user" }),
        row(this._t("kZugang"), k.zugang_hinweis),
        tel ? link(this._t("kTelefon"), k.telefon, `tel:${tel}`) : null,
      ]),
      section(this._t("kNotiz"), [k.notiz ? h("div", { class: "row note", text: k.notiz }) : null]),
    ];
    const key = `konto:${k.id}`;
    const edit = this._t("kEdit");
    const details = h("details", { "data-konto": k.id },
      h("summary", {},
        h("div", { class: "badge konto" }, this._kontoIcon(k)),
        h("div", { class: "who" },
          h("div", { class: "title", text: k.name }),
          h("div", { class: "meta", text: [k.bank, this._kontoArt(k.kontoart)].filter(Boolean).join(" · ") })),
        h("div", { class: "end konto-iban", text: k.iban ? ibanMasked(k.iban) : "" }),
        h("div", { class: "row-end" },
          h("div", { class: "row-actions" }, h("button", {
            class: "icon-btn", type: "button", title: edit, "aria-label": edit,
            onclick: (ev) => { ev.preventDefault(); ev.stopPropagation(); this._openKonto(k); },
          }, icon("edit"))),
          h("span", { class: "caret", "aria-hidden": "true" }, icon("chevron")))),
      h("div", { class: "detail" }, sections));
    if (this._open.has(key)) details.setAttribute("open", "");
    details.addEventListener("toggle", () => { if (details.open) this._open.add(key); else this._open.delete(key); });
    return details;
  }

  /* ----- the dialog: add or edit an account ----- */

  _openKonto(k) {
    this._closeFlow();
    const values = {};
    for (const f of KONTO_FELDER) values[f.name] = (k && k[f.name]) || "";
    if (!values.kontoart) values.kontoart = "giro";
    values.objekt_id = (k && k.objekt_id) || this._objekt || this._defaultObjekt || "";
    this._dlg = { mode: "konto", fields: [], konto: k, values, busy: false, message: null, bad: null, deleting: false, focus: true };
    this._renderDialog();
  }

  _kontoErr(err) {
    const code = String((err && (err.code || (err.body && err.body.code))) || "");
    const key = `kErr_${code}`;
    return I18N[this._lang][key] || I18N.en[key] ? this._t(key) : this._t("kErr", { m: this._errorText(err) });
  }

  async _kontoCall(message, after) {
    const dlg = this._dlg;
    Object.assign(dlg, { busy: true, message: null, bad: null });
    this._renderDialog();
    try {
      await this._hass.callWS(message);
      if (this._dlg === dlg) after();
      return;
    } catch (err) {
      dlg.message = this._kontoErr(err);
      // the backend names the field in the message: mark it
      const feld = err && typeof err.message === "string" ? err.message : null;
      dlg.bad = KONTO_FELDER.some((f) => f.name === feld) ? feld : null;
    }
    dlg.busy = false;
    if (this._dlg === dlg) this._renderDialog();
  }

  _kontoSave() {
    const dlg = this._dlg;
    const message = { type: "tariffy/konto_save" };
    if (dlg.konto) message.konto_id = dlg.konto.id;
    for (const f of KONTO_FELDER) message[f.name] = String(dlg.values[f.name] || "").trim() || null;
    if (dlg.values.objekt_id) message.objekt_id = dlg.values.objekt_id;
    this._kontoCall(message, () => this._closeFlow());
  }

  _renderKontoDialog() {
    const dlg = this._dlg;
    const busy = dlg.busy;
    const set = (name) => (ev) => { dlg.values[name] = ev.target.value; };
    const field = (f) => {
      const label = this._t(f.key) + (f.required ? " *" : "");
      let input;
      if (f.kind === "select") {
        input = h("select", { name: `k-${f.name}`, onchange: set(f.name) },
          KONTOARTEN.map((art) => h("option", { value: art, selected: dlg.values.kontoart === art ? "" : null, text: this._kontoArt(art) })));
      } else if (f.kind === "textarea") {
        input = h("textarea", { name: `k-${f.name}`, rows: "3", oninput: set(f.name) }, dlg.values[f.name] || "");
      } else {
        input = h("input", { type: "text", name: `k-${f.name}`, autocomplete: "off", spellcheck: "false",
          class: f.mono ? "mono" : null, value: dlg.values[f.name] || "",
          placeholder: f.placeholderKey ? this._t(f.placeholderKey) : f.placeholder || null, oninput: set(f.name) });
      }
      return h("label", { class: `fld${f.wide ? " wide" : ""}${dlg.bad === f.name ? " bad" : ""}` }, h("span", { class: "lbl", text: label }), input);
    };
    const objekte = this._objekte || [];
    const body = [
      h("h2", { id: "dlg-title", text: this._t(dlg.konto ? "kTitleEdit" : "kTitleNew") }),
      h("p", { class: "hint", text: this._t("kNoSecrets") }),
      h("div", { class: "fields konto-fields" },
        KONTO_FELDER.map(field),
        objekte.length > 1 ? h("label", { class: "fld" }, h("span", { class: "lbl", text: this._t("objekt") }),
          h("select", { name: "k-objekt", onchange: set("objekt_id") },
            objekte.map((o) => h("option", { value: o.id, selected: o.id === dlg.values.objekt_id ? "" : null, text: o.name })))) : null),
    ];
    if (dlg.message) body.push(h("div", { class: "err", role: "alert", text: dlg.message }));
    if (dlg.deleting) {
      body.push(h("div", { class: "ask" },
        h("span", { text: this._t("kDeleteAsk", { name: dlg.konto.name }) }),
        h("button", { class: "btn red", type: "button", disabled: busy ? "" : null, text: this._t("kDeleteYes"),
          onclick: () => this._kontoCall({ type: "tariffy/konto_delete", konto_id: dlg.konto.id }, () => this._closeFlow()) }),
        h("button", { class: "btn", type: "button", text: this._t("actCancel"), onclick: () => { dlg.deleting = false; this._renderDialog(); } })));
    } else {
      body.push(h("div", { class: "actions" },
        h("button", { class: "btn go", type: "button", disabled: busy ? "" : null, text: this._t("kSave"), onclick: () => this._kontoSave() }),
        dlg.konto ? h("button", { class: "btn red", type: "button", disabled: busy ? "" : null, text: this._t("kDelete"),
          onclick: () => { dlg.deleting = true; dlg.message = null; this._renderDialog(); } }) : null,
        h("button", { class: "btn", type: "button", text: this._t("actCancel"), onclick: () => this._closeFlow() })));
    }
    this._mountDialog(dlg, body, busy);
    const el = this._dlgEl;
    if (el && (dlg.focus || dlg.bad)) {
      const target = el.querySelector(dlg.bad ? `[name="k-${dlg.bad}"]` : "[name=k-name]");
      if (target) target.focus();
      dlg.focus = false;
    }
  }
};
