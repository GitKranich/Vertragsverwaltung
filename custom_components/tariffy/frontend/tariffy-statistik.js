/* Statistics of a metered contract (electricity, gas, water) in its details: rings for the average consumption, the
 * consumption so far and the estimated rest, bars for instalments, unit-price and base costs and the expected
 * settlement, and the cost overview of every term with the change against the term before.
 * Part of the Tariffy panel: tariffy-panel.js loads it with its own version and copies the methods onto the
 * panel element. The methods are written as in the class (they use `this` of the panel). */

const DAY = 86400000;
const PER = { day: 1, week: 7, month: 30.44, year: 365.25 };

export default ({ h, svg, isNum, METERED }) => class {
  _statSection(c) {
    if (!METERED.has(c.sparte) || c.archiviert || !isNum(c.verbrauch_bisher)) return null;
    const rings = this._statRings(c);
    const bars = this._statBars(c);
    const terms = this._statTerms(c);
    if (!rings && !bars && !terms) return null;
    return h("div", { class: "sec stat-sec" }, h("h4", { text: this._t("secStats") }),
      c.verbrauch_geschaetzt ? h("div", { class: "hint", text: this._t("estimated") }) : null,
      rings, bars, terms);
  }

  /* days between two ISO dates, both counted */
  _statDays(from, to) {
    const a = this._parse(from);
    const b = this._parse(to);
    return a && b && b >= a ? Math.round((b - a) / DAY) + 1 : null;
  }

  _statShortDate(iso) {
    const d = this._parse(iso);
    return d ? new Intl.DateTimeFormat(this._locale, { day: "2-digit", month: "2-digit", year: "2-digit" }).format(d) : "–";
  }

  /* one ring: `frac` of the circle filled, the amount and the cost in the middle, a caption below */
  _statRing(frac, amount, cost, caption, tone, extra) {
    const radius = 42;
    const circ = 2 * Math.PI * radius;
    const part = Math.max(0, Math.min(1, isNum(frac) ? frac : 1));
    return h("div", { class: "stat-ring" },
      h("div", { class: "sring" },
        svg("svg", { viewBox: "0 0 100 100", "aria-hidden": "true" },
          svg("circle", { class: "track", cx: 50, cy: 50, r: radius, fill: "none", "stroke-width": 7 }),
          part > 0 ? svg("circle", {
            class: `arc ${tone || ""}`, cx: 50, cy: 50, r: radius, fill: "none", "stroke-width": 7,
            "stroke-dasharray": `${(circ * part).toFixed(2)} ${circ.toFixed(2)}`,
          }) : null),
        h("div", { class: "c" }, h("b", { text: amount }), h("span", { text: cost }))),
      extra || null,
      caption ? h("div", { class: "cap", text: caption }) : null);
  }

  _statRings(c) {
    const unit = this._unit(c);
    const begin = this._parse(c.beginn);
    if (!begin) return null;
    const end = this._parse(c.ende);
    const today = this._today();
    const until = end && end < today ? end : today;
    const days = (until - begin) / DAY; // as the backend counts the days so far
    const money = (v) => this._money(v, c.currency, { digits: 2 });
    // large amounts without decimals, so that they fit into the ring on a phone
    const amount = (v, digits) => `${this._num(v, digits ?? (Math.abs(v) >= 100 ? 0 : 2))} ${unit}`;
    const rings = [];

    if (days > 0) {
      const per = PER[this._statPer] ? this._statPer : "day";
      const f = PER[per] / days;
      const avg = c.verbrauch_bisher * f;
      // compared with the average of the term before (per day), if there is one
      const prev = this._statRows(c).find((r) => !r.current && isNum(r.verbrauch) && r.days);
      const prevAvg = prev ? (prev.verbrauch / prev.days) * PER[per] : null;
      const labels = this._t("statPer");
      const pick = h("select", {
        class: "stat-pick", "aria-label": this._t("statPick"),
        onchange: (ev) => { this._statPer = ev.target.value; this._render(); },
      }, Object.keys(PER).map((key) => h("option", { value: key, text: labels[key] || key, selected: key === per ? "" : null })));
      rings.push(this._statRing(
        prevAvg ? avg / prevAvg : 1, amount(avg), isNum(c.kosten_bisher) ? money(c.kosten_bisher * f) : "",
        prevAvg ? this._t("statPrev", { v: amount(prevAvg) }) : null,
        prevAvg && avg > prevAvg * 1.005 ? "over" : "", pick));
    }

    const total = c.verbrauch_hochgerechnet;
    rings.push(this._statRing(
      isNum(total) && total > 0 ? c.verbrauch_bisher / total : null, amount(c.verbrauch_bisher), money(c.kosten_bisher),
      this._t("statSoFar", { from: this._statShortDate(c.beginn), to: this._statShortDate(c.ende) })));

    if (isNum(total) && total > c.verbrauch_bisher) {
      const rest = total - c.verbrauch_bisher;
      const restCost = isNum(c.kosten_prognose_gesamt) && isNum(c.kosten_bisher) ? c.kosten_prognose_gesamt - c.kosten_bisher : null;
      rings.push(this._statRing(rest / total, amount(rest), isNum(restCost) ? money(restCost) : "", this._t("statRest"), "rest"));
    }
    return h("div", { class: "stat-rings" }, rings);
  }

  /* one bar: label and value on top, an optional note below the value, then the track with its parts */
  _statBar(label, value, note, parts, scale) {
    const width = (v) => (scale > 0 ? Math.max(0, Math.min(100, (v / scale) * 100)) : 0);
    return h("div", { class: "bar stat-bar" },
      h("span", { text: label }), h("b", { text: value }),
      note ? h("span", { class: "note2", text: note }) : null,
      h("span", { class: "tr multi" }, parts.filter((p) => isNum(p.v) && p.v > 0)
        .map((p) => h("span", { class: `fl ${p.cls}`, style: `width:${width(p.v).toFixed(1)}%` }))));
  }

  _statBars(c) {
    const money = (v) => this._money(v, c.currency, { digits: 2 });
    const bars = [];

    // instalments paid so far (and the new-customer bonus, credited with the bill) against all of the term
    const total = c.jahreskosten;
    if (isNum(c.abschlag_bisher_gezahlt) && isNum(total) && total > 0) {
      const bonus = isNum(c.bonus) && c.bonus > 0 ? c.bonus : 0;
      bars.push(this._statBar(
        this._t(bonus ? "statBonusPaid" : "statPaid"),
        `${bonus ? `${money(bonus)} + ` : ""}${money(c.abschlag_bisher_gezahlt)} / ${money(total)}`, null,
        [{ v: bonus, cls: "bonus" }, { v: c.abschlag_bisher_gezahlt, cls: "paid" }], total + bonus));
    }

    // consumption-based costs: so far against the forecast to the end of the term
    const base = c.grundkosten_bisher;
    const baseTotal = c.grundkosten_gesamt;
    if (isNum(c.kosten_bisher) && isNum(base) && isNum(c.kosten_prognose_gesamt) && isNum(baseTotal)) {
      const usage = c.kosten_bisher - base;
      const usageTotal = c.kosten_prognose_gesamt - baseTotal;
      const price = c.sparte === "water" && isNum(c.arbeitspreis_gesamt_wasser) ? c.arbeitspreis_gesamt_wasser : c.arbeitspreis;
      if (usageTotal > 0) {
        bars.push(this._statBar(this._t("statUsage"), `${money(usage)} / ${money(usageTotal)}`,
          isNum(price) ? this._statPrice(price, c) : null, [{ v: usage, cls: "usage" }], usageTotal));
      }
      if (baseTotal > 0) {
        bars.push(this._statBar(this._t("statBase"), `${money(base)} / ${money(baseTotal)}`, null, [{ v: base, cls: "base" }], baseTotal));
      }
    }

    // the expected settlement at the end of the term
    if (isNum(c.prognose_real) && isNum(total) && total > 0) {
      const refund = c.prognose_real >= 0;
      bars.push(this._statBar(this._t(refund ? "statRefund" : "statDue"), money(Math.abs(c.prognose_real)), null,
        [{ v: Math.abs(c.prognose_real), cls: refund ? "refund" : "due" }], total));
    }

    const rec = c.abschlag_anpassung_empfohlen;
    const advice = isNum(rec) && rec >= 0 && isNum(c.abschlag) && !this._late(c) && Math.abs(rec - c.abschlag) >= 0.5
      ? h("div", { class: "stat-advice", text: this._t("statAdvice", { v: money(rec), a: money(c.abschlag) }) })
      : null;
    return bars.length ? h("div", { class: "stat-bars" }, bars, advice) : null;
  }

  /* unit price: cent for kWh prices below one euro, else the money with four digits */
  _statPrice(price, c) {
    const unit = this._priceUnit(c);
    return price < 1 && (c.currency || "EUR") === "EUR"
      ? `${this._num(price * 100, 2)} ${this._t("cent")}/${unit}`
      : this._price(price, c.currency, unit);
  }

  /* the running term (projected to its end) and the earlier terms, newest first */
  _statRows(c) {
    const rows = [];
    if (c.beginn) {
      const projected = isNum(c.verbrauch_hochgerechnet) && c.ende;
      rows.push({
        current: true, beginn: c.beginn, ende: c.ende,
        verbrauch: projected ? c.verbrauch_hochgerechnet : c.verbrauch_bisher,
        kosten: projected && isNum(c.kosten_prognose_gesamt) ? c.kosten_prognose_gesamt : c.kosten_bisher,
        bisher: c.verbrauch_bisher, projected: Boolean(projected),
        days: projected ? this._statDays(c.beginn, c.ende) : this._statDays(c.beginn, new Date(this._today() - DAY).toISOString().slice(0, 10)),
      });
    }
    const own = (t) => !t.sparte || t.sparte === c.sparte || (METERED.has(t.sparte) && METERED.has(c.sparte));
    const earlier = (c.historie || []).filter((t) => t && t.beginn && own(t))
      .slice().sort((a, b) => String(b.beginn).localeCompare(String(a.beginn)))
      .map((t) => ({
        current: false, beginn: t.beginn, ende: t.ende, verbrauch: isNum(t.verbrauch) ? t.verbrauch : null,
        kosten: isNum(t.kosten) ? t.kosten : null, days: this._statDays(t.beginn, t.ende),
      }));
    return rows.concat(earlier);
  }

  _statTerms(c) {
    const rows = this._statRows(c);
    if (rows.length < 2 && !(rows[0] && rows[0].projected)) return null;
    const unit = this._unit(c);
    const max = Math.max(0, ...rows.map((r) => (isNum(r.verbrauch) ? r.verbrauch : 0)));
    const list = rows.map((r, i) => {
      // change of the consumption per day against the term before (terms of different length stay comparable)
      const before = rows.slice(i + 1).find((o) => isNum(o.verbrauch) && o.days);
      let change = null;
      if (before && isNum(r.verbrauch) && r.days) {
        const a = r.verbrauch / r.days;
        const b = before.verbrauch / before.days;
        if (b > 0) change = (a / b - 1) * 100;
      }
      const dir = change === null ? null : change > 0.5 ? "up" : change < -0.5 ? "down" : "same";
      const pct = (v) => (max > 0 && isNum(v) ? Math.max(0, Math.min(100, (v / max) * 100)) : 0);
      const solid = r.current && r.projected ? r.bisher : r.verbrauch;
      return h("div", { class: `st-row${r.current ? " cur" : ""}` },
        h("div", { class: "per" }, h("span", { text: `${this._statShortDate(r.beginn)} –` }), h("span", { text: r.ende ? this._statShortDate(r.ende) : "…" })),
        h("div", {
          class: `chg ${dir || ""}`, title: change === null ? null : this._t("statChange"),
        }, dir ? h("span", { class: "arr", text: dir === "up" ? "↗" : dir === "down" ? "↘" : "→" }) : null,
        change === null ? null : h("span", { text: `${change > 0 ? "+" : ""}${this._num(change, 0)} %` })),
        h("div", { class: "tr" },
          h("span", { class: "fl", style: `width:${pct(solid).toFixed(1)}%` }),
          r.current && r.projected ? h("span", { class: "fl proj", style: `width:${Math.max(0, pct(r.verbrauch) - pct(solid)).toFixed(1)}%` }) : null),
        h("div", { class: "val" },
          h("b", { text: isNum(r.verbrauch) ? `${this._num(r.verbrauch, 0)} ${unit}` : "–" }),
          h("span", { text: isNum(r.kosten) ? this._money(r.kosten, c.currency, { digits: 2 }) : "–" }),
          r.current && r.projected ? h("span", { class: "t2", text: this._t("statProjected") }) : null));
    });
    return h("div", { class: "stat-terms" }, h("div", { class: "stat-sub", text: this._t("statTerms") }), list);
  }
};
