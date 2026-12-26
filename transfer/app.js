(function () {
  'use strict';

  const FROZEN = 50; // Threshold in hundredths. Integers avoid drift across slider steps.
  const BIN_COUNT = 20;
  const DOTS_PER_ROW = 20;

  const MODELS = [
    { id: 'rank_logistic', label: 'Within-sample rank + logistic', short: 'Rank' },
    { id: 'deposited_logistic', label: 'Deposited scale + logistic', short: 'Deposited' },
    { id: 'esr1_logistic', label: 'ESR1-only logistic', short: 'ESR1 only' },
    { id: 'source_prevalence', label: 'Source-prevalence baseline', short: 'Prevalence' }
  ];
  const STUDIES = [
    { accession: 'GSE3494', role: 'First external cohort' },
    { accession: 'GSE2034', role: 'Second external cohort' }
  ];
  const METRIC_GROUPS = [
    { title: 'Ranking', rows: [
      ['auc', 'AUROC', 'Higher is better'],
      ['average_precision', 'Average precision', 'Depends on prevalence']
    ] },
    { title: 'Probability scale', rows: [
      ['brier', 'Brier score', 'Lower is better'],
      ['gap', 'Calibration gap', 'Mean score minus prevalence'],
      ['mean', 'Mean score', ''],
      ['prevalence', 'Observed prevalence', 'Same for every model']
    ] },
    { title: 'Calls at the frozen threshold of 0.50', rows: [
      ['accuracy', 'Accuracy', ''],
      ['sensitivity', 'Sensitivity', ''],
      ['specificity', 'Specificity', ''],
      ['balanced_accuracy', 'Balanced accuracy', ''],
      ['fp_fraction', 'False positives', 'Share of all specimens'],
      ['fn_fraction', 'False negatives', 'Share of all specimens']
    ] }
  ];
  const PAIR_METRICS = [
    ['auc', 'AUROC', 'Above zero, the rank model orders the classes better.'],
    ['brier', 'Brier score', 'Below zero, the rank model has the lower error.'],
    ['gap', 'Calibration gap', 'A signed difference of gaps. Compare it with the gaps in Table 1.'],
    ['balanced_accuracy', 'Balanced accuracy at 0.50', 'Above zero, the rank model is higher.']
  ];

  const state = { model: 'deposited_logistic', cents: FROZEN, fit: false, keys: true, binsOpen: false };
  let data = null;
  let slots = null;
  let lastWidth = 0;
  let queued = 0;
  let liveTimer = 0;

  /* ---------- Small helpers ---------- */

  const byId = (id) => document.getElementById(id);
  const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
  const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
  const pick = (obj, key) => (isObj(obj) && Object.prototype.hasOwnProperty.call(obj, key) ? obj[key] : undefined);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const cutText = () => (state.cents / 100).toFixed(2);
  const modelInfo = (id) => MODELS.find((m) => m.id === id);

  function fill(node, attrs, children) {
    Object.keys(attrs || {}).forEach((key) => {
      if (attrs[key] !== null && attrs[key] !== undefined) node.setAttribute(key, String(attrs[key]));
    });
    children.forEach((child) => {
      if (child === null || child === undefined) return;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    });
    return node;
  }
  const el = (tag, attrs, ...children) => fill(document.createElement(tag), attrs, children);
  const sv = (tag, attrs, ...children) => fill(document.createElementNS('http://www.w3.org/2000/svg', tag), attrs, children);

  function fmt(v, digits) {
    if (!isNum(v)) return '–';
    const text = Math.abs(v).toFixed(digits === undefined ? 3 : digits);
    return (v < 0 && Number(text) !== 0 ? '−' : '') + text;
  }
  function fmtScore(v) {
    if (!isNum(v)) return '–';
    if (v > 0 && v < 0.0001) return '<0.0001';
    if (v < 1 && v > 0.9999) return '>0.9999';
    return v.toFixed(4);
  }
  const fmtPercent = (part, whole) => (whole > 0 ? (100 * part / whole).toFixed(1) + '%' : '–');

  function ticks(lo, hi, count) {
    if (!(hi > lo)) return { step: 1, values: [lo] };
    const raw = (hi - lo) / count;
    const power = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map((f) => f * power).find((s) => s >= raw * 0.999) || 10 * power;
    const values = [];
    for (let i = Math.ceil(lo / step - 1e-9); i * step <= hi + step * 1e-9; i += 1) values.push(i * step);
    return { step, values };
  }
  function tickText(v, step) {
    let digits = 0;
    while (digits < 6 && Math.abs(step * Math.pow(10, digits) - Math.round(step * Math.pow(10, digits))) > 1e-6) digits += 1;
    return fmt(v, digits);
  }

  function widthOf(node) {
    const width = Math.floor(node.getBoundingClientRect().width);
    return width > 0 ? Math.max(200, width) : 460;
  }
  const empty = (text) => el('p', { class: 'empty' }, text);

  /* ---------- Reading the local data ---------- */

  function readData() {
    const raw = window.TRANSFER;
    if (raw === undefined || raw === null) {
      return { problem: ['The data file did not load', 'This page reads data.js from its own folder. Check that the file sits beside index.html and defines window.TRANSFER, then reload.'] };
    }
    if (!isObj(raw) || !Array.isArray(raw.studies)) {
      return { problem: ['The data file has an unexpected layout', 'window.TRANSFER needs a list named studies. Rebuild data.js and reload.'] };
    }
    if (raw.schema_version !== 1) {
      return { problem: ['The data file uses another version', 'This page reads schema_version 1. Rebuild data.js for that version and reload.'] };
    }

    const notices = [];
    const studies = STUDIES.map((known) => {
      const found = raw.studies.filter((s) => pick(s, 'accession') === known.accession);
      if (found.length === 0) notices.push(known.accession + ' is absent from the data file. Its panels are empty.');
      if (found.length > 1) notices.push(known.accession + ' appears more than once. The first entry is shown.');
      const source = found[0] || {};
      const records = Array.isArray(source.records) ? source.records : [];
      if (found.length && records.length === 0) notices.push(known.accession + ' has no specimen records. Frozen results are shown where supplied.');

      const scores = {};
      MODELS.forEach((model) => {
        const usable = [];
        records.forEach((record) => {
          const er = pick(record, 'er');
          const p = pick(record, model.id);
          if ((er === 0 || er === 1) && isNum(p) && p >= 0 && p <= 1) usable.push({ er, p, sample: pick(record, 'sample') });
        });
        scores[model.id] = usable;
        const omitted = records.length - usable.length;
        if (omitted > 0) {
          notices.push(known.accession + ', ' + model.label + ': ' + omitted + ' of ' + records.length + ' records lack a valid ER code or score and are left out of the counts.');
        }
      });
      return {
        accession: known.accession,
        role: known.role,
        present: found.length > 0,
        total: records.length,
        scores,
        models: isObj(source.models) ? source.models : {},
        comparisons: isObj(source.comparisons) ? source.comparisons : {}
      };
    });

    if (!studies.some((s) => s.present)) {
      return { problem: ['No recognized cohort in the data file', 'The page expects the accessions GSE3494 and GSE2034. Rebuild data.js and reload.'] };
    }
    return { studies, notices };
  }

  function count(list, cents) {
    const cut = cents / 100;
    const c = { tp: 0, fn: 0, fp: 0, tn: 0 };
    list.forEach((r) => {
      const called = r.p >= cut;
      if (r.er === 1) c[called ? 'tp' : 'fn'] += 1;
      else c[called ? 'fp' : 'tn'] += 1;
    });
    c.pos = c.tp + c.fn;
    c.neg = c.fp + c.tn;
    c.n = c.pos + c.neg;
    c.sens = c.pos ? c.tp / c.pos : null;
    c.spec = c.neg ? c.tn / c.neg : null;
    c.balanced = c.pos && c.neg ? (c.sens + c.spec) / 2 : null;
    return c;
  }

  /* ---------- Panels ---------- */

  function buildPair(hostId) {
    const host = byId(hostId);
    host.replaceChildren();
    return data.studies.map((study, index) => {
      const plot = el('div', { class: 'plot' });
      const info = el('div', { class: 'info' });
      const head = el('header', { class: 'panel-head' },
        el('h4', null, study.accession),
        el('span', null, study.role),
        el('span', null, study.total ? study.total + ' specimens' : 'No records'));
      host.append(el('section', { class: 'panel panel-' + (index ? 'b' : 'a'), 'aria-label': study.accession },
        el('div', { class: 'panel-in' }, head, plot, info)));
      return { study, plot, info };
    });
  }

  function noScores(slot) {
    const text = slot.study.present
      ? 'No usable scores for this model in ' + slot.study.accession + '.'
      : slot.study.accession + ' is absent from the data file.';
    slot.plot.replaceChildren(empty(text));
    slot.info.replaceChildren();
  }

  /* ---------- Figure 1: score distributions ---------- */

  function scoreDomain(study) {
    if (!state.fit) return { lo: 0, hi: 1, width: 1 / BIN_COUNT };
    const values = study.scores[state.model].map((r) => r.p);
    if (!values.length) return { lo: 0, hi: 1, width: 1 / BIN_COUNT };
    const min = values.reduce((a, b) => Math.min(a, b), 1);
    const max = values.reduce((a, b) => Math.max(a, b), 0);
    const widths = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05];
    for (const width of widths) {
      const lo = clamp(Math.floor(min / width + 1e-9) * width, 0, 1 - BIN_COUNT * width);
      if (lo + BIN_COUNT * width >= max) return { lo, hi: lo + BIN_COUNT * width, width };
    }
    return { lo: 0, hi: 1, width: 1 / BIN_COUNT };
  }

  function histogram(list, domain) {
    const cut = state.cents / 100;
    const bins = Array.from({ length: BIN_COUNT }, () => ({ tp: 0, fn: 0, fp: 0, tn: 0 }));
    list.forEach((r) => {
      const index = clamp(Math.floor((r.p - domain.lo) / domain.width + 1e-9), 0, BIN_COUNT - 1);
      const called = r.p >= cut;
      bins[index][r.er === 1 ? (called ? 'tp' : 'fn') : (called ? 'fp' : 'tn')] += 1;
    });
    return bins;
  }

  function summary(values) {
    if (!values.length) return { min: null, median: null, max: null };
    const s = values.slice().sort((a, b) => a - b);
    const mid = Math.floor(s.length / 2);
    return { min: s[0], median: s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2, max: s[s.length - 1] };
  }

  function renderDistributions() {
    const domains = data.studies.map(scoreDomain);
    const histograms = data.studies.map((s, i) => histogram(s.scores[state.model], domains[i]));
    let up = 1;
    let down = 1;
    histograms.forEach((bins) => bins.forEach((b) => {
      up = Math.max(up, b.tp + b.fn);
      down = Math.max(down, b.fp + b.tn);
    }));
    slots.dist.forEach((slot, i) => drawDistribution(slot, histograms[i], domains[i], up, down));
    const widths = state.fit
      ? 'Each cohort has its own score axis. Bin widths: ' + data.studies.map((s, i) => s.accession + ' ' + tickText(domains[i].width, domains[i].width)).join(', ') + '.'
      : 'Both score axes run from 0 to 1. Bin width: ' + tickText(domains[0].width, domains[0].width) + '.';
    byId('dist-note').textContent = widths + ' A bar crossed by the threshold is divided by specimen count.';
  }

  function drawDistribution(slot, bins, domain, up, down) {
    const list = slot.study.scores[state.model];
    if (!list.length) { noScores(slot); return; }
    const c = count(list, state.cents);
    const cut = state.cents / 100;
    const W = widthOf(slot.plot);
    const H = 290;
    const m = { l: 34, r: 8, t: 40, b: 48 };
    const iw = W - m.l - m.r;
    const ih = H - m.t - m.b;
    const scale = ih / (up + down);
    const base = m.t + up * scale;
    const bottom = m.t + ih;
    const x = (v) => m.l + iw * (v - domain.lo) / (domain.hi - domain.lo);
    const svg = sv('svg', {
      viewBox: '0 0 ' + W + ' ' + H, role: 'img',
      'aria-label': slot.study.accession + ' score distribution. At or above ' + cutText() + ': ' + c.tp + ' of ' + c.pos + ' ER-positive specimens and ' + c.fp + ' of ' + c.neg + ' ER-negative specimens.'
    });

    if (cut <= domain.hi + 1e-9) {
      const left = x(Math.max(cut, domain.lo));
      svg.append(sv('rect', { class: 'zone', x: left, y: m.t, width: Math.max(0, m.l + iw - left), height: ih }));
    }
    const yTicks = ticks(0, up + down, 5);
    yTicks.values.forEach((v) => {
      if (!Number.isInteger(Math.round(v * 1e6) / 1e6)) return;
      [1, -1].forEach((sign) => {
        if ((sign < 0 && v === 0) || v > (sign > 0 ? up : down)) return;
        const y = base - sign * v * scale;
        svg.append(
          sv('path', { class: 'grid', d: 'M' + m.l + ' ' + y + 'H' + (m.l + iw) }),
          sv('text', { class: 'ax', x: m.l - 6, y: y + 4, 'text-anchor': 'end' }, String(Math.round(v))));
      });
    });

    const barWidth = Math.max(1, iw / BIN_COUNT - 1.5);
    bins.forEach((b, i) => {
      const lo = domain.lo + i * domain.width;
      const left = x(lo) + 0.75;
      const label = tickText(lo, domain.width) + ' to ' + tickText(lo + domain.width, domain.width) + ': ' + (b.tp + b.fn) + ' ER-positive, ' + (b.fp + b.tn) + ' ER-negative';
      const group = sv('g', null, sv('title', null, label));
      let y = base;
      [['tp', -1], ['fn', -1], ['fp', 1], ['tn', 1]].forEach(([key, direction], order) => {
        if (order === 2) y = base;
        if (!b[key]) return;
        const h = Math.max(1, b[key] * scale);
        group.append(sv('rect', { class: 'm-' + key, 'stroke-width': 0.8, x: left, y: direction < 0 ? y - h : y, width: barWidth, height: h }));
        y += direction * h;
      });
      if (group.childNodes.length > 1) svg.append(group);
    });
    svg.append(sv('path', { class: 'base', d: 'M' + m.l + ' ' + base + 'H' + (m.l + iw) }));

    const xTicks = ticks(domain.lo, domain.hi, 4);
    xTicks.values.forEach((v) => {
      const px = x(v);
      const anchor = px > m.l + iw - 14 ? 'end' : px < m.l + 14 ? 'start' : 'middle';
      svg.append(
        sv('path', { class: 'base', d: 'M' + px + ' ' + bottom + 'v5' }),
        sv('text', { class: 'ax', x: px, y: bottom + 18, 'text-anchor': anchor }, tickText(v, xTicks.step)));
    });

    if (cut > domain.hi + 1e-9) {
      svg.append(sv('text', { class: 'ax strong', x: m.l + iw, y: 12, 'text-anchor': 'end' }, cutText() + ' is beyond this axis ›'));
    } else if (cut < domain.lo - 1e-9) {
      svg.append(sv('text', { class: 'ax strong', x: m.l, y: 12 }, '‹ ' + cutText() + ' is below this axis'));
    } else {
      const px = x(cut);
      const anchor = px < m.l + 55 ? 'start' : px > m.l + iw - 55 ? 'end' : 'middle';
      svg.append(
        sv('path', { class: 'cut', d: 'M' + px + ' 17V' + bottom }),
        sv('text', { class: 'ax strong', x: px, y: 12, 'text-anchor': anchor }, '≥ ' + cutText() + ' called'));
    }
    svg.append(
      sv('text', { class: 'ax halo', x: m.l + 4, y: 31 }, '▲ ER-positive count'),
      sv('text', { class: 'ax', x: m.l, y: H - 6 }, '▼ ER-negative count'),
      sv('text', { class: 'ax strong', x: m.l + iw, y: H - 6, 'text-anchor': 'end' }, 'Score'));
    slot.plot.replaceChildren(svg);

    const rows = [['ER+', 1, c.tp, c.pos], ['ER−', 0, c.fp, c.neg]].map(([name, er, called, total]) => {
      const s = summary(list.filter((r) => r.er === er).map((r) => r.p));
      return el('tr', null, el('th', { scope: 'row' }, name),
        el('td', null, called + ' of ' + total),
        el('td', null, fmtScore(s.min)), el('td', null, fmtScore(s.median)), el('td', null, fmtScore(s.max)));
    });
    slot.info.replaceChildren(el('table', { class: 'data' },
      el('caption', { class: 'sr' }, slot.study.accession + ' scores by deposited ER code'),
      el('thead', null, el('tr', null, ...['Code', 'Called ER+', 'Lowest', 'Median', 'Highest'].map((h) => el('th', { scope: 'col' }, h)))),
      el('tbody', null, ...rows)));
    if (list.length > 1 && list.every((r) => r.p === list[0].p)) {
      slot.info.append(el('p', { class: 'note' }, 'All ' + list.length + ' scores are equal. Every positive and negative pair is a tie.'));
    }
  }

  /* ---------- Figure 2: confusion matrices ---------- */

  function dots(key, total, rows) {
    const r = 3.5;
    let d = '';
    for (let i = 0; i < total; i += 1) {
      const cx = 5 + 10 * (i % DOTS_PER_ROW);
      const cy = 5 + 10 * Math.floor(i / DOTS_PER_ROW);
      d += 'M' + (cx - r) + ' ' + cy + 'a' + r + ' ' + r + ' 0 1 0 ' + 2 * r + ' 0a' + r + ' ' + r + ' 0 1 0 ' + -2 * r + ' 0';
    }
    const svg = sv('svg', { viewBox: '0 0 ' + 10 * DOTS_PER_ROW + ' ' + 10 * rows, 'aria-hidden': 'true' });
    if (d) svg.append(sv('path', { class: 'm-' + key, 'stroke-width': 1, d }));
    return svg;
  }

  function renderMatrices() {
    const all = data.studies.map((s) => count(s.scores[state.model], state.cents));
    const posRows = Math.max(1, ...all.map((c) => Math.ceil(c.pos / DOTS_PER_ROW)));
    const negRows = Math.max(1, ...all.map((c) => Math.ceil(c.neg / DOTS_PER_ROW)));

    slots.matrix.forEach((slot, i) => {
      const list = slot.study.scores[state.model];
      if (!list.length) { noScores(slot); return; }
      const c = all[i];
      const frozen = count(list, FROZEN);
      const cell = (key, name, total, className, rows) => {
        const delta = c[key] - frozen[key];
        const change = state.cents === FROZEN ? '' : delta === 0 ? 'same as 0.50' : (delta > 0 ? '+' : '−') + Math.abs(delta) + ' from 0.50';
        return el('td', null,
          el('span', { class: 'cell-name' }, name),
          el('span', { class: 'cell-count' }, c[key]),
          el('span', { class: 'cell-share' }, total ? fmtPercent(c[key], total) + ' of ' + className : 'No ' + className),
          el('span', { class: 'cell-delta' }, change),
          dots(key, c[key], rows));
      };
      slot.plot.replaceChildren(el('table', { class: 'matrix' },
        el('caption', { class: 'sr' }, slot.study.accession + ' confusion matrix at threshold ' + cutText()),
        el('thead', null, el('tr', null, el('td', { class: 'corner' }),
          el('th', { scope: 'col' }, 'Called ER+', el('small', null, c.tp + c.fp)),
          el('th', { scope: 'col' }, 'Called ER−', el('small', null, c.fn + c.tn)))),
        el('tbody', null,
          el('tr', null, el('th', { scope: 'row' }, 'Coded ER+', el('small', null, c.pos)),
            cell('tp', 'True positive', c.pos, 'ER+', posRows), cell('fn', 'False negative', c.pos, 'ER+', posRows)),
          el('tr', null, el('th', { scope: 'row' }, 'Coded ER−', el('small', null, c.neg)),
            cell('fp', 'False positive', c.neg, 'ER−', negRows), cell('tn', 'True negative', c.neg, 'ER−', negRows)))));

      const rate = (name, part, whole) => el('div', null, el('dt', null, name),
        el('dd', { class: 'frac' }, part + ' of ' + whole), el('dd', null, whole ? fmt(part / whole) : '–'));
      slot.info.replaceChildren(
        el('dl', { class: 'rates' },
          rate('Sensitivity', c.tp, c.pos),
          rate('Specificity', c.tn, c.neg),
          rate('Accuracy', c.tp + c.tn, c.n),
          el('div', null, el('dt', null, 'Balanced accuracy'), el('dd', { class: 'frac' }, 'mean of two'), el('dd', null, fmt(c.balanced))),
          rate('False positives, all', c.fp, c.n),
          rate('False negatives, all', c.fn, c.n)),
        receipt(slot.study, frozen));
    });
  }

  function receipt(study, recount) {
    const saved = pick(pick(study.models, state.model), 'counts');
    const keys = ['tp', 'fn', 'fp', 'tn'];
    if (!keys.every((k) => isNum(pick(saved, k)))) {
      return el('p', { class: 'receipt' }, 'Frozen counts at 0.50 were not supplied.');
    }
    const line = 'Frozen at 0.50: ' + keys.map((k) => k.toUpperCase() + ' ' + saved[k]).join(' · ') + '. ';
    const agrees = keys.every((k) => saved[k] === recount[k]);
    return el('p', { class: agrees ? 'receipt' : 'receipt warn' }, line + (agrees
      ? 'Recount from the scores agrees.'
      : 'Recount from the scores differs: ' + keys.map((k) => k.toUpperCase() + ' ' + recount[k]).join(' · ') + '.'));
  }

  /* ---------- Figure 3: all models at one threshold ---------- */

  function renderModels() {
    slots.models.forEach((slot) => {
      const results = MODELS.map((model) => ({ model, c: count(slot.study.scores[model.id], state.cents) }));
      if (!results.some((r) => r.c.n)) {
        slot.plot.replaceChildren(empty('No usable scores in ' + slot.study.accession + '.'));
        slot.info.replaceChildren();
        return;
      }
      const W = widthOf(slot.plot);
      const rowHeight = 32;
      const m = { l: 78, r: 14, t: 6, b: 24 };
      const H = m.t + MODELS.length * rowHeight + m.b;
      const x = (v) => m.l + (W - m.l - m.r) * v;
      const end = H - m.b;
      const svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': slot.study.accession + ' sensitivity and specificity of four models at threshold ' + cutText() + '. Values are in the table below.' });
      [0, 0.25, 0.5, 0.75, 1].forEach((v) => svg.append(
        sv('path', { class: 'grid', d: 'M' + x(v) + ' ' + m.t + 'V' + end }),
        sv('text', { class: 'ax', x: x(v), y: H - 7, 'text-anchor': 'middle' }, v === 0 || v === 1 ? String(v) : fmt(v, 2))));
      results.forEach(({ model, c }, i) => {
        const y = m.t + rowHeight * (i + 0.5);
        const current = model.id === state.model;
        if (current) svg.append(sv('rect', { class: 'zone', x: 0, y: y - rowHeight / 2, width: W, height: rowHeight }));
        svg.append(sv('text', { class: current ? 'ax strong' : 'ax', x: 4, y: y + 4 }, model.short));
        if (!c.n) {
          svg.append(sv('text', { class: 'ax halo', x: x(0) + 6, y: y + 4 }, 'no scores'));
          return;
        }
        if (isNum(c.spec)) svg.append(
          sv('path', { class: 'm-fp', 'stroke-width': 1.5, d: 'M' + x(0) + ' ' + (y + 6) + 'H' + x(c.spec) }),
          sv('rect', { class: 'm-fp', x: x(c.spec) - 4.5, y: y + 1.5, width: 9, height: 9 }));
        if (isNum(c.sens)) svg.append(
          sv('path', { class: 'm-tp', 'stroke-width': 1.5, d: 'M' + x(0) + ' ' + (y - 6) + 'H' + x(c.sens) }),
          sv('circle', { class: 'm-tp', cx: x(c.sens), cy: y - 6, r: 5 }));
      });
      slot.plot.replaceChildren(svg);

      slot.info.replaceChildren(el('table', { class: 'data' },
        el('caption', { class: 'sr' }, slot.study.accession + ', all models at threshold ' + cutText()),
        el('thead', null, el('tr', null, ...['Model', 'Called ER+', 'Sens.', 'Spec.', 'Balanced'].map((h) => el('th', { scope: 'col' }, h)))),
        el('tbody', null, ...results.map(({ model, c }) => {
          const current = model.id === state.model;
          return el('tr', { class: current ? 'current' : null },
            el('th', { scope: 'row' }, model.short, current ? el('span', { class: 'sr' }, ' (selected)') : null),
            el('td', null, c.n ? (c.tp + c.fp) + ' of ' + c.n : '–'),
            el('td', null, fmt(c.sens)), el('td', null, fmt(c.spec)), el('td', null, fmt(c.balanced)));
        }))));
    });
  }

  /* ---------- Figure 4: calibration ---------- */

  function renderCalibration() {
    const sets = data.studies.map((study) => {
      const bins = pick(pick(study.models, state.model), 'bins');
      return Array.isArray(bins) ? bins.filter((b) => isNum(pick(b, 'lower')) && isNum(pick(b, 'upper')) && isNum(pick(b, 'n'))) : [];
    });
    const largest = Math.max(1, ...sets.map((bins) => Math.max(0, ...bins.map((b) => b.n))));
    slots.calibration.forEach((slot, i) => {
      const bins = sets[i];
      if (!bins.length) {
        slot.plot.replaceChildren(empty('Calibration bins were not supplied for this model in ' + slot.study.accession + '.'));
        slot.info.replaceChildren();
        return;
      }
      const W = widthOf(slot.plot);
      const m = { l: 44, r: 16, t: 42, b: 46 };
      const side = Math.min(W - m.l - m.r, 400);
      const H = m.t + side + m.b;
      const x = (v) => m.l + side * v;
      const y = (v) => m.t + side * (1 - v);
      const drawable = bins.filter((b) => b.n > 0 && isNum(b.mean) && isNum(b.observed));
      const svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': slot.study.accession + ' calibration plot. ' + drawable.length + ' of ' + bins.length + ' score bins contain specimens. Bin values are listed below the plot.' });
      [0, 0.2, 0.4, 0.6, 0.8, 1].forEach((v) => svg.append(
        sv('path', { class: 'grid', d: 'M' + x(v) + ' ' + (m.t - 20) + 'V' + (m.t + side) + 'M' + m.l + ' ' + y(v) + 'H' + (m.l + side) }),
        sv('text', { class: 'ax', x: x(v), y: m.t + side + 17, 'text-anchor': 'middle' }, v === 0 || v === 1 ? String(v) : fmt(v, 1)),
        sv('text', { class: 'ax', x: m.l - 7, y: y(v) + 4, 'text-anchor': 'end' }, v === 0 || v === 1 ? String(v) : fmt(v, 1))));
      bins.forEach((b) => svg.append(sv('text', { class: b.n ? 'ax strong' : 'ax', x: x((b.lower + b.upper) / 2), y: m.t - 7, 'text-anchor': 'middle' }, String(b.n))));
      svg.append(
        sv('text', { class: 'ax', x: m.l, y: 13 }, 'Specimens per score bin'),
        sv('path', { class: 'base', d: 'M' + m.l + ' ' + m.t + 'V' + (m.t + side) + 'H' + (m.l + side) }),
        sv('path', { class: 'diag', d: 'M' + x(0) + ' ' + y(0) + 'L' + x(1) + ' ' + y(1) }),
        sv('text', { class: 'ax strong', x: m.l + side, y: H - 8, 'text-anchor': 'end' }, 'Mean score'),
        sv('text', { class: 'ax strong', x: 11, y: m.t + side / 2, transform: 'rotate(-90 11 ' + (m.t + side / 2) + ')', 'text-anchor': 'middle' }, 'Observed fraction ER+'));
      drawable.slice().sort((a, b) => b.n - a.n).forEach((b) => svg.append(
        sv('path', { class: 'drop', d: 'M' + x(b.mean) + ' ' + y(b.mean) + 'V' + y(b.observed) }),
        sv('circle', { class: 'bubble', cx: x(b.mean), cy: y(b.observed), r: Math.max(1.5, 9.5 * Math.sqrt(b.n / largest)) },
          sv('title', null, b.n + ' specimens, mean score ' + fmt(b.mean) + ', observed fraction ' + fmt(b.observed)))));
      slot.plot.replaceChildren(svg);

      const details = el('details', state.binsOpen ? { open: '' } : null, el('summary', null, 'Bin values'),
        el('table', { class: 'data' },
          el('caption', { class: 'sr' }, slot.study.accession + ' calibration bins'),
          el('thead', null, el('tr', null, ...['Score bin', 'n', 'Mean score', 'Observed'].map((h) => el('th', { scope: 'col' }, h)))),
          el('tbody', null, ...bins.map((b) => el('tr', null,
            el('th', { scope: 'row' }, fmt(b.lower, 1) + ' to ' + fmt(b.upper, 1)), el('td', null, b.n),
            el('td', null, b.n ? fmt(b.mean) : 'empty'), el('td', null, b.n ? fmt(b.observed) : 'empty'))))));
      details.addEventListener('toggle', () => {
        if (!details.isConnected) return;
        state.binsOpen = details.open;
        slots.calibration.forEach((other) => {
          const twin = other.info.querySelector('details');
          if (twin && twin.open !== state.binsOpen) twin.open = state.binsOpen;
        });
      });
      slot.info.replaceChildren(details);
    });
  }

  /* ---------- Table 1: frozen metrics ---------- */

  const hasInterval = (e) => isNum(pick(e, 'low')) && isNum(pick(e, 'high')) && e.low <= e.high && e.valid !== false && e.valid !== 0;
  const intervalText = (e) => (hasInterval(e) ? '[' + fmt(e.low) + ', ' + fmt(e.high) + ']' : 'no interval');
  const mostDraws = (entries) => entries.reduce((most, e) => (isNum(pick(e, 'valid')) ? Math.max(most, e.valid) : most), 0);
  function drawsNote(most) {
    return most > 0
      ? 'Intervals rest on ' + most.toLocaleString('en-US') + ' valid resampling draws unless marked otherwise.'
      : 'The number of valid resampling draws was not supplied.';
  }

  function estimateCell(entry, metric, index, most) {
    if (!isNum(pick(entry, 'value'))) return el('td', null, el('span', { class: 'none' }, 'Not supplied'));
    const lo = metric === 'gap' ? -1 : 0;
    const x = (v) => 6 + 138 * (clamp(v, lo, 1) - lo) / (1 - lo);
    const letter = index ? 'b' : 'a';
    const svg = sv('svg', { viewBox: '0 0 150 16', 'aria-hidden': 'true' },
      sv('path', { class: 'grid', d: 'M6 8H144M6 4v8M75 4v8M144 4v8' }));
    if (hasInterval(entry)) svg.append(sv('path', { class: 'int-' + letter, d: 'M' + x(entry.low) + ' 8H' + x(entry.high) }));
    svg.append(index
      ? sv('rect', { class: 'pt-b', x: x(entry.value) - 3.5, y: 4.5, width: 7, height: 7 })
      : sv('circle', { class: 'pt-a', cx: x(entry.value), cy: 8, r: 4 }));
    const short = isNum(entry.valid) && entry.valid < most;
    return el('td', null, el('div', { class: 'est' },
      el('b', null, fmt(entry.value)), el('span', null, intervalText(entry)), svg,
      short ? el('span', { class: 'flag' }, entry.valid.toLocaleString('en-US') + ' valid draws') : null));
  }

  function renderMetrics() {
    const sources = data.studies.map((s) => pick(pick(s.models, state.model), 'metrics'));
    const entries = [];
    METRIC_GROUPS.forEach((g) => g.rows.forEach(([key]) => sources.forEach((s) => entries.push(pick(s, key)))));
    const most = mostDraws(entries);
    const bodies = METRIC_GROUPS.map((group) => el('tbody', null,
      el('tr', { class: 'group' }, el('th', { colspan: 3, scope: 'rowgroup' }, group.title)),
      ...group.rows.map(([key, name, hint]) => el('tr', null,
        el('th', { scope: 'row' }, name, hint ? el('small', null, hint) : null),
        ...sources.map((s, i) => estimateCell(pick(s, key), key, i, most))))));
    byId('metrics').replaceChildren(
      el('caption', { class: 'sr' }, 'Frozen estimates for ' + modelInfo(state.model).label),
      el('colgroup', null, el('col', { class: 'c-name' }), el('col'), el('col')),
      el('thead', null, el('tr', null, el('th', { scope: 'col' }, modelInfo(state.model).short),
        ...data.studies.map((s) => el('th', { scope: 'col' }, s.accession)))),
      ...bodies);
    byId('metrics-note').textContent = 'Interval strips run from 0 to 1. The calibration gap strip runs from −1 to 1. ' + drawsNote(most);
  }

  /* ---------- Figure 5: paired differences ---------- */

  function renderPairs() {
    const comparators = MODELS.filter((m) => m.id !== 'rank_logistic');
    const all = [];
    const host = byId('pairs');
    host.replaceChildren();
    const panels = PAIR_METRICS.map(([metric, title, hint]) => {
      const rows = comparators.map((model) => ({
        model,
        entries: data.studies.map((s) => pick(pick(s.comparisons, model.id), metric))
      }));
      rows.forEach((r) => all.push(...r.entries));
      const plot = el('div', { class: 'plot' });
      host.append(el('article', null, el('h4', null, title), el('p', null, hint), plot));
      return { title, rows, plot };
    });
    const most = mostDraws(all);
    panels.forEach((panel) => drawPairs(panel, most));
    byId('pairs-note').textContent = 'Circles show GSE3494 and squares show GSE2034. Each panel has its own scale. ' + drawsNote(most);
  }

  function drawPairs(panel, most) {
    const edges = [0];
    panel.rows.forEach((r) => r.entries.forEach((e) => {
      if (!isNum(pick(e, 'value'))) return;
      edges.push(e.value);
      if (hasInterval(e)) edges.push(e.low, e.high);
    }));
    if (edges.length === 1) {
      panel.plot.replaceChildren(empty('These differences were not supplied.'));
      return;
    }
    let lo = Math.min(...edges);
    let hi = Math.max(...edges);
    const pad = Math.max((hi - lo) * 0.06, 0.005);
    lo -= pad;
    hi += pad;

    const W = widthOf(panel.plot);
    const left = 20;
    const right = W - 20;
    const headHeight = 24;
    const rowHeight = 36;
    const blockGap = 8;
    const blockHeight = headHeight + rowHeight * data.studies.length + blockGap;
    const end = blockHeight * panel.rows.length;
    const H = end + 28;
    const x = (v) => left + (right - left) * (v - lo) / (hi - lo);
    const svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'group', 'aria-label': panel.title + ', rank model minus each comparator' });
    const axis = ticks(lo, hi, W < 340 ? 3 : 5);
    axis.values.forEach((v) => svg.append(
      sv('path', { class: 'grid', d: 'M' + x(v) + ' 0V' + end }),
      sv('text', { class: 'ax', x: x(v), y: end + 18, 'text-anchor': 'middle' }, tickText(v, axis.step))));
    svg.append(sv('path', { class: 'base', d: 'M' + x(0) + ' 0V' + (end + 4) }));

    panel.rows.forEach((row, r) => {
      const top = r * blockHeight;
      svg.append(sv('text', { class: 'ax strong halo', x: 0, y: top + 15, 'font-weight': 700 }, 'minus ' + row.model.short));
      row.entries.forEach((entry, i) => {
        const y = top + headHeight + rowHeight * i;
        const known = isNum(pick(entry, 'value'));
        const short = known && isNum(entry.valid) && entry.valid < most;
        const text = data.studies[i].accession + '  ' + (known ? fmt(entry.value) + ' ' + intervalText(entry) : 'not supplied') + (short ? ' *' : '');
        svg.append(sv('text', { class: 'ax halo', x: 0, y: y + 11 }, text,
          short ? sv('title', null, entry.valid.toLocaleString('en-US') + ' valid draws') : null));
        if (!known) return;
        const line = y + 22;
        if (hasInterval(entry)) svg.append(sv('path', { class: i ? 'int-b' : 'int-a', d: 'M' + x(entry.low) + ' ' + line + 'H' + x(entry.high) + 'M' + x(entry.low) + ' ' + (line - 4) + 'v8M' + x(entry.high) + ' ' + (line - 4) + 'v8' }));
        svg.append(i
          ? sv('rect', { class: 'pt-b', x: x(entry.value) - 4, y: line - 4, width: 8, height: 8 })
          : sv('circle', { class: 'pt-a', cx: x(entry.value), cy: line, r: 4.5 }));
      });
    });
    const marked = panel.rows.some((r) => r.entries.some((e) => isNum(pick(e, 'value')) && isNum(e.valid) && e.valid < most));
    panel.plot.replaceChildren(svg);
    if (marked) panel.plot.append(el('p', { class: 'note' }, '* Fewer valid draws than the other intervals.'));
  }

  /* ---------- State and controls ---------- */

  function syncControls() {
    const frozen = state.cents === FROZEN;
    const slider = byId('threshold');
    slider.value = cutText();
    slider.setAttribute('aria-valuetext', cutText() + (frozen ? ', frozen value' : ', exploratory'));
    byId('threshold-value').textContent = cutText();
    const label = byId('threshold-state');
    label.textContent = frozen ? 'Frozen value' : 'Exploratory';
    label.classList.toggle('exploring', !frozen);
    byId('less').disabled = state.cents === 0;
    byId('more').disabled = state.cents === 100;
    byId('model').value = state.model;
    byId('fit').checked = state.fit;
    byId('print-state').textContent = 'Model: ' + modelInfo(state.model).label + '. Threshold: ' + cutText() + (frozen ? ' (frozen value).' : ' (exploratory).');
  }

  const cells = { tp: 'True positive', fn: 'False negative', fp: 'False positive', tn: 'True negative' };

  function renderTrace() {
    if (!byId('trace').open) return;
    const study = data.studies[byId('trace-cohort').selectedIndex];
    const list = study.scores[state.model];
    const selected = byId('trace-outcome').value;
    const counts = count(list, state.cents);
    const label = (key) => (cells[key] || 'All cells') + ' (' + (key ? counts[key] : list.length) + ')';
    for (const option of byId('trace-outcome').options) option.textContent = label(option.value);

    const rows = [];
    for (const { sample, er, p } of list) {
      const positive = p >= state.cents / 100;
      const cell = er ? (positive ? 'tp' : 'fn') : (positive ? 'fp' : 'tn');
      if (selected && cell !== selected) continue;
      rows.push(el('tr', null, el('th', { scope: 'row' }, sample || 'Missing ID'),
        el('td', null, String(p)), el('td', null, er ? 'ER+' : 'ER−'), el('td', null, positive ? 'ER+' : 'ER−')));
    }
    const match = selected ? counts[selected] : list.length;
    if (rows.length !== match) throw new Error('Trace differs from matrix');
    byId('trace-count').textContent = study.accession + ' · ' + modelInfo(state.model).short +
      ' at ' + cutText() + ' · ' + rows.length + ' of ' + list.length + ' specimens';
    byId('trace-rows').replaceChildren(...rows);
    byId('trace-rows').parentNode.parentNode.scrollTop = 0;
  }

  function setupTrace() {
    const cohort = byId('trace-cohort');
    const outcome = byId('trace-outcome');
    data.studies.forEach((study, i) => cohort.add(new Option(study.accession, String(i))));
    for (const key of ['', ...Object.keys(cells)]) outcome.add(new Option(cells[key] || 'All cells', key));
    cohort.addEventListener('change', renderTrace);
    outcome.addEventListener('change', renderTrace);
    byId('trace').addEventListener('toggle', renderTrace);
  }

  function renderThreshold() {
    renderTrace();
    renderDistributions();
    renderMatrices();
    renderModels();
  }
  function renderAll() {
    renderThreshold();
    renderCalibration();
    renderMetrics();
    renderPairs();
  }

  function announce() {
    window.clearTimeout(liveTimer);
    liveTimer = window.setTimeout(() => {
      byId('live').textContent = modelInfo(state.model).label + ' at ' + cutText() + '. ' + data.studies.map((s) => {
        const c = count(s.scores[state.model], state.cents);
        return s.accession + ': ' + (c.n ? (c.tp + c.fp) + ' of ' + c.n + ' called ER-positive.' : 'no usable scores.');
      }).join(' ');
    }, 450);
  }

  function setThreshold(cents) {
    if (!Number.isFinite(cents)) return;
    state.cents = clamp(Math.round(cents), 0, 100);
    syncControls();
    announce();
    if (queued) return;
    queued = window.requestAnimationFrame(() => { queued = 0; renderThreshold(); });
  }
  function setModel(id) {
    if (!modelInfo(id)) return;
    state.model = id;
    syncControls();
    renderThreshold();
    renderCalibration();
    renderMetrics();
    announce();
  }
  function setFit(on) {
    state.fit = on;
    syncControls();
    renderDistributions();
  }

  function isDark() {
    const chosen = document.documentElement.getAttribute('data-theme');
    return chosen ? chosen === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function labelTheme() { byId('theme').textContent = isDark() ? 'Light mode' : 'Dark mode'; }
  function toggleTheme() {
    const next = isDark() ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { window.localStorage.setItem('transfer-theme', next); } catch (error) { /* The choice lasts for this visit. */ }
    labelTheme();
  }
  function openGuide() {
    byId('h-guide').scrollIntoView();
    byId('h-guide').focus({ preventScroll: true });
  }

  function onKey(event) {
    const altGraph = event.getModifierState && event.getModifierState('AltGraph');
    if (!state.keys || event.defaultPrevented || event.isComposing) return;
    if ((event.ctrlKey || event.altKey || event.metaKey) && !altGraph) return;
    if (event.target instanceof Element && event.target.closest('select, textarea, [contenteditable]')) return;
    const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
    const actions = { t: toggleTheme, '?': openGuide };
    if (data) {
      Object.assign(actions, {
        '[': () => setThreshold(state.cents - 1),
        ']': () => setThreshold(state.cents + 1),
        '{': () => setThreshold(state.cents - 10),
        '}': () => setThreshold(state.cents + 10),
        r: () => setThreshold(FROZEN),
        f: () => setFit(!state.fit)
      });
      MODELS.forEach((model, i) => { actions[String(i + 1)] = () => setModel(model.id); });
    }
    if (!Object.prototype.hasOwnProperty.call(actions, key)) return;
    event.preventDefault();
    actions[key]();
  }

  function showProblem(title, text) {
    data = null;
    byId('content').hidden = true;
    byId('problem-title').textContent = title;
    byId('problem-text').textContent = text;
    byId('problem').hidden = false;
  }

  function start() {
    labelTheme();
    byId('theme').addEventListener('click', toggleTheme);
    byId('print').addEventListener('click', () => window.print());
    byId('reload').addEventListener('click', () => window.location.reload());
    byId('shortcuts').addEventListener('change', (e) => { state.keys = e.target.checked; });
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', labelTheme);
    document.addEventListener('keydown', onKey);

    const result = readData();
    if (result.problem) {
      showProblem(result.problem[0], result.problem[1]);
      return;
    }
    data = result;
    setupTrace();
    byId('model').replaceChildren(...MODELS.map((m) => el('option', { value: m.id }, m.label)));
    if (data.notices.length) {
      byId('notices').replaceChildren(...data.notices.map((text) => el('li', null, text)));
      byId('notices').hidden = false;
    }
    byId('content').hidden = false;

    slots = {
      dist: buildPair('dist'),
      matrix: buildPair('matrix'),
      models: buildPair('models'),
      calibration: buildPair('calibration')
    };
    syncControls();
    renderAll();
    lastWidth = Math.round(byId('content').getBoundingClientRect().width);

    byId('model').addEventListener('change', (e) => setModel(e.target.value));
    byId('threshold').addEventListener('input', (e) => setThreshold(Number(e.target.value) * 100));
    byId('less').addEventListener('click', () => setThreshold(state.cents - 1));
    byId('more').addEventListener('click', () => setThreshold(state.cents + 1));
    byId('reset').addEventListener('click', () => setThreshold(FROZEN));
    byId('fit').addEventListener('change', (e) => setFit(e.target.checked));

    if ('ResizeObserver' in window) {
      new ResizeObserver(() => {
        const width = Math.round(byId('content').getBoundingClientRect().width);
        if (!data || width === lastWidth || width === 0 || window.matchMedia('print').matches) return;
        lastWidth = width;
        window.requestAnimationFrame(renderAll);
      }).observe(byId('content'));
    }
  }

  try {
    start();
  } catch (error) {
    console.error(error);
    showProblem('The figures could not be drawn', 'The data file loaded but a value in it could not be read. Check data.js against the expected layout and reload.');
  }
}());
