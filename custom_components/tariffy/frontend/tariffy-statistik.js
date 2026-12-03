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
      rings, bars, c.verbrauch_geschaetzt ? null : this._statCharts(c), terms);
  }

  /* ----- the history of the meter (tariffy/verlauf): asked for when the details of a contract open ----- */

  _statOpened(c) {
    if (!METERED.has(c.sparte) || c.archiviert || c.verbrauch_geschaetzt) return;
    this._statLoad(c);
  }

  _statLoad(c) {
    this._vl = this._vl || {};
    const have = this._vl[c.entry_id];
    if (have && (have.state === "loading" || Date.now() - have.at < 3600000)) return; // once an hour is enough
    this._vl[c.entry_id] = { state: "loading", at: Date.now(), data: have ? have.data : null };
    Promise.resolve(this._hass.callWS({ type: "tariffy/verlauf", entry_id: c.entry_id })).then((data) => {
      this._vl[c.entry_id] = { state: "ok", at: Date.now(), data: data || {} };
      this._render();
    }, () => {
      this._vl[c.entry_id] = { state: "err", at: Date.now(), data: null };
      this._render();
    });
  }

  _statCharts(c) {
    if (this._open.has(c.entry_id)) this._statLoad(c);
    const vl = (this._vl || {})[c.entry_id];
    if (!vl || (vl.state === "loading" && !vl.data)) return h("div", { class: "hint stat-wait", text: this._t("statLoading") });
    const data = vl.data;
    if (!data || !data.zaehler) return null;
    if (!(data.monate || []).length && !(data.tage || []).length) return h("div", { class: "hint", text: this._t("statNoData") });
    return h("div", { class: "stat-charts" }, this._statCurve(c, data), this._statMonthly(c, data), this._statHeatmap(c, data));
  }

  /* months as "YYYY-MM" */
  _statMonthKey(y, m) {
    const d = new Date(y, m, 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
  }

  _statMonthName(key, withYear) {
    const d = new Date(Number(key.slice(0, 4)), Number(key.slice(5, 7)) - 1, 1);
    return new Intl.DateTimeFormat(this._locale, withYear ? { month: "long", year: "numeric" } : { month: "short" }).format(d);
  }

  /* a "nice" step for an axis from 0 to max with about four lines */
  _statTicks(max) {
    if (!(max > 0)) return [0, 1];
    const raw = max / 4;
    const p = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 2.5, 5, 10].map((f) => f * p).find((s) => s >= raw);
    const ticks = [];
    for (let v = 0; v <= max + step * 0.999; v += step) ticks.push(v);
    return ticks;
  }

  /* a line chart: x from 0 to 1, series of points ({x, y} or null for a gap), y axis with lines and labels */
  _statPlot(series, xLabels, max, unit, label) {
    // narrower drawing on a phone, so that the labels keep a readable size
    const W = this._compact ? 380 : 640;
    const H = this._compact ? 200 : 220;
    const L = 56;
    const R = 10;
    const T = 10;
    const B = 26;
    const ticks = this._statTicks(max);
    const top = ticks[ticks.length - 1];
    const X = (x) => L + x * (W - L - R);
    const Y = (y) => T + (1 - y / top) * (H - T - B);
    const kids = [];
    for (const v of ticks) {
      kids.push(svg("line", { class: "grid", x1: L, x2: W - R, y1: Y(v).toFixed(1), y2: Y(v).toFixed(1) }));
      kids.push(svg("text", { class: "ax", x: L - 6, y: (Y(v) + 4).toFixed(1), "text-anchor": "end" }, document.createTextNode(this._num(v, 0))));
    }
    for (const [x, text] of xLabels) {
      kids.push(svg("text", { class: "ax", x: X(x).toFixed(1), y: H - 6, "text-anchor": "middle" }, document.createTextNode(text)));
    }
    for (const s of series) {
      let d = "";
      let pen = false;
      for (const p of s.points) {
        if (!p || !isNum(p.y)) { pen = false; continue; }
        d += `${pen ? "L" : "M"}${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)} `;
        pen = true;
      }
      if (s.area && d) {
        const pts = s.points.filter((p) => p && isNum(p.y));
        kids.push(svg("path", { class: "area", d: `${d}L${X(pts[pts.length - 1].x).toFixed(1)} ${Y(0)} L${X(pts[0].x).toFixed(1)} ${Y(0)} Z` }));
      }
      if (d) kids.push(svg("path", { class: `ln ${s.cls}`, d }));
      if (s.dots) {
        for (const p of s.points) {
          if (!p || !isNum(p.y)) continue;
          kids.push(svg("circle", { class: `dot ${s.cls}${p.hollow ? " hollow" : ""}`, cx: X(p.x).toFixed(1), cy: Y(p.y).toFixed(1), r: 3.5 },
            svg("title", {}, document.createTextNode(`${p.label || ""} ${this._num(p.y, 1)} ${unit}`.trim()))));
        }
      }
    }
    return svg("svg", { class: "stat-plot", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label }, kids);
  }

  _statLegend(items) {
    return h("div", { class: "stat-leg" }, items.filter(Boolean).map(([cls, text]) => h("span", {}, h("i", { class: cls }), text)));
  }

  /* consumption since the start of the term, day by day, and the forecast to its end */
  _statCurve(c, data) {
    const begin = this._parse(c.beginn);
    const end = this._parse(c.ende);
    const days = (data.tage || []).filter((t) => t && isNum(t.verbrauch));
    if (!begin || !end || end <= begin || days.length < 2) return null;
    const span = end - begin;
    const pos = (date) => Math.max(0, Math.min(1, (date - begin) / span));
    let sum = 0;
    const actual = [{ x: 0, y: 0 }];
    for (const t of days) {
      sum += t.verbrauch;
      const d = this._parse(t.tag);
      actual.push({ x: pos(new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1)), y: sum });
    }
    const last = actual[actual.length - 1];
    const forecast = [last];
    let fsum = sum;
    for (const m of data.prognose || []) {
      if (!m || !isNum(m.verbrauch)) continue;
      fsum += m.verbrauch;
      const monthEnd = new Date(Number(m.monat.slice(0, 4)), Number(m.monat.slice(5, 7)), 1);
      forecast.push({ x: monthEnd > end ? 1 : pos(monthEnd), y: fsum });
    }
    const labels = [];
    for (let d = new Date(begin.getFullYear(), begin.getMonth() + 1, 1); d < end; d = new Date(d.getFullYear(), d.getMonth() + 2, 1)) {
      labels.push([pos(d), this._statMonthName(this._statMonthKey(d.getFullYear(), d.getMonth()))]);
    }
    const unit = this._unit(c);
    return h("div", { class: "stat-chart" },
      h("div", { class: "stat-sub", text: this._t("statCurve") }),
      this._statPlot([
        { points: actual, cls: "now", area: true },
        forecast.length > 1 ? { points: forecast, cls: "fc" } : null,
      ].filter(Boolean), labels, Math.max(fsum, sum), unit, this._t("statCurve")),
      this._statLegend([["now", `${this._t("statSoFarShort")} ${this._num(sum, 0)} ${unit}`],
        forecast.length > 1 ? ["fc", `${this._t("statForecastShort")} ${this._num(fsum, 0)} ${unit}`] : null]));
  }

  /* the months as a map "YYYY-MM" -> {v, teil, fc}; the running month and the coming ones of the term with the forecast */
  _statMonths(data) {
    const map = new Map();
    for (const m of data.monate || []) if (m && isNum(m.verbrauch)) map.set(m.monat, { v: m.verbrauch, teil: Boolean(m.teil), fc: false });
    for (const m of data.prognose || []) {
      if (!m || !isNum(m.verbrauch)) continue;
      const old = map.get(m.monat);
      map.set(m.monat, old ? { v: old.v + m.verbrauch, teil: false, fc: true, part: old.v } : { v: m.verbrauch, teil: false, fc: true, part: 0 });
    }
    return map;
  }

  /* consumption per month: the last 12 months or a calendar year, with the same months a year before */
  _statMonthly(c, data) {
    const months = this._statMonths(data);
    if (!months.size) return null;
    const years = [...new Set([...months.keys()].map((k) => Number(k.slice(0, 4))))].sort((a, b) => b - a);
    const today = this._today();
    const pick = years.includes(this._statYear) ? this._statYear : null;
    const first = pick === null ? [today.getFullYear(), today.getMonth() - 11] : [pick, 0];
    const keys = Array.from({ length: 12 }, (_, i) => this._statMonthKey(first[0], first[1] + i));
    const prevKey = (k) => this._statMonthKey(Number(k.slice(0, 4)) - 1, Number(k.slice(5, 7)) - 1);
    const x = (i) => i / 11;
    const actual = keys.map((k, i) => {
      const m = months.get(k);
      return m && !(m.fc && !m.part) ? { x: x(i), y: m.v, hollow: m.teil || m.fc, label: this._statMonthName(k, true) } : null;
    });
    // the forecast: from the last month with a measurement through the coming months
    const fc = keys.map((k, i) => {
      const m = months.get(k);
      if (m && m.fc) return { x: x(i), y: m.v, hollow: true, label: `${this._statMonthName(k, true)} · ${this._t("statForecastShort")}` };
      const next = months.get(keys[i + 1]);
      return m && next && next.fc && !next.part ? { x: x(i), y: m.v } : null;
    });
    const prev = keys.map((k, i) => {
      const m = months.get(prevKey(k));
      return m && !m.fc ? { x: x(i), y: m.v, label: this._statMonthName(prevKey(k), true) } : null;
    });
    const values = [...actual, ...fc, ...prev].filter(Boolean).map((p) => p.y);
    if (!values.length) return null;
    const unit = this._unit(c);
    const select = h("select", {
      class: "stat-pick", "aria-label": this._t("statPick"),
      onchange: (ev) => { this._statYear = ev.target.value ? Number(ev.target.value) : null; this._render(); },
    }, [h("option", { value: "", text: this._t("stat12") })].concat(
      years.map((y) => h("option", { value: String(y), text: String(y), selected: y === pick ? "" : null }))));
    return h("div", { class: "stat-chart" },
      h("div", { class: "stat-head" }, h("span", { class: "stat-sub", text: this._t("statMonthly") }), select),
      this._statPlot([
        { points: prev, cls: "prev", dots: true },
        { points: fc, cls: "fc", dots: true },
        { points: actual, cls: "now", dots: true },
      ], keys.map((k, i) => [x(i), this._statMonthName(k)]).filter((_, i) => i % 2 === (pick === null ? 1 : 0)),
      Math.max(...values), unit, this._t("statMonthly")),
      this._statLegend([["now", this._t(pick === null ? "statLast12" : "statYearN").replace("{y}", String(pick))],
        ["prev", this._t("statPrevYear")], fc.some(Boolean) ? ["fc", this._t("statForecastShort")] : null]));
  }

  /* every month of the last years as a coloured cell; the coming months of the term hatched with the forecast */
  _statHeatmap(c, data) {
    const months = this._statMonths(data);
    if (!months.size) return null;
    const years = [...new Set([...months.keys()].map((k) => Number(k.slice(0, 4))))].sort((a, b) => b - a);
    const shown = this._statAllYears ? years : years.slice(0, 5);
    // the colour spreads from the smallest to the largest complete month, so that the seasons stand out
    const full = [...months.values()].filter((m) => !m.teil).map((m) => m.v);
    const all = full.length ? full : [...months.values()].map((m) => m.v);
    const max = Math.max(...all);
    const min = all.length > 1 ? Math.min(...all) : 0;
    const today = this._today();
    const lastFull = this._statMonthKey(today.getFullYear(), today.getMonth() - 1);
    const sel = this._statCell && this._statCell.id === c.entry_id && months.has(this._statCell.key) ? this._statCell.key
      : months.has(lastFull) ? lastFull : [...months.keys()].filter((k) => !months.get(k).fc).sort().pop();
    const unit = this._unit(c);
    const m = sel ? months.get(sel) : null;
    const note = m ? (m.fc ? this._t("statForecastShort") : m.teil ? this._t("statPartial") : null) : null;
    const rows = shown.map((y) => h("div", { class: "hm-row" },
      h("span", { class: "hm-y", text: String(y) }),
      Array.from({ length: 12 }, (_, i) => {
        const key = this._statMonthKey(y, i);
        const cell = months.get(key);
        if (!cell) return h("span", { class: "hm-c none" });
        const level = max > min ? Math.max(0, Math.min(1, (cell.v - min) / (max - min))) : 1;
        return h("button", {
          type: "button", class: `hm-c${cell.fc ? " fc" : ""}${cell.teil ? " teil" : ""}${key === sel ? " on" : ""}`,
          style: `--lv:${(0.12 + 0.88 * level).toFixed(3)}`, title: `${this._statMonthName(key, true)}: ${this._num(cell.v, 1)} ${unit}`,
          "aria-label": `${this._statMonthName(key, true)}: ${this._num(cell.v, 1)} ${unit}`,
          onclick: () => { this._statCell = { id: c.entry_id, key }; this._render(); },
        });
      })));
    const names = Array.from({ length: 12 }, (_, i) => h("span", { text: this._statMonthName(this._statMonthKey(2001, i)) }));
    return h("div", { class: "stat-chart" },
      h("div", { class: "stat-head" }, h("span", { class: "stat-sub", text: this._t("statHeatmap") }),
        m ? h("span", { class: "hm-val" }, h("b", { text: `${this._num(m.v, 1)} ${unit}` }),
          h("span", { text: `${this._statMonthName(sel, true)}${note ? ` · ${note}` : ""}` })) : null),
      h("div", { class: "hm" }, rows, h("div", { class: "hm-row hm-names" }, h("span", { class: "hm-y" }), names)),
      years.length > 5 ? h("button", {
        type: "button", class: "linkish stat-more", text: this._t(this._statAllYears ? "statFewerYears" : "statAllYears"),
        onclick: () => { this._statAllYears = !this._statAllYears; this._render(); },
      }) : null);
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
