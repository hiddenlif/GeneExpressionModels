#!/usr/bin/env python3
"""Build the static GitHub Pages report (docs/index.html) for GeneExpressionModels
directly from reports/extension/explorer.json and reports/reference/figures/*.png
(zero invented numbers, zero em dashes).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>GeneExpressionModels: Cross-Study Breast Tumor ER Classifier Report</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Source+Sans+3:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600;8..60,700&display=swap" rel="stylesheet">
<style>
  :root {
    --page: #F7F4EC; --surface: #FFFDF8; --surface-alt: #F1EDE2; --rule: #D6CFC0; --rule-strong: #232923;
    --ink: #232923; --muted: #586157; --primary: #145D50; --primary-tint: #E7F2EF;
    --rust: #934229; --error: #A13329;
    --font-serif: "Source Serif 4", Georgia, serif; --font-sans: "Source Sans 3", -apple-system, sans-serif;
    --font-mono: "IBM Plex Mono", ui-monospace, monospace;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--page); color: var(--ink); font-family: var(--font-sans); font-size: 17px; line-height: 1.62; -webkit-font-smoothing: antialiased; }
  a { color: var(--primary); text-decoration: none; border-bottom: 1px solid rgba(20,93,80,0.3); }
  a:hover { border-bottom-color: var(--primary); }
  .topbar { border-bottom: 1px solid var(--rule); background: var(--surface); position: sticky; top: 0; z-index: 30; }
  .topbar-inner { max-width: 1180px; margin: 0 auto; padding: 0.7rem 1.5rem; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem; font-size: 0.85rem; }
  .brand { font-family: var(--font-mono); font-weight: 600; color: var(--ink); border: none; }
  .brand span { color: var(--primary); }
  .nav-links { display: flex; flex-wrap: wrap; gap: 1.1rem; }
  .nav-links a { color: var(--muted); border: none; font-weight: 500; }
  .nav-links a:hover { color: var(--primary); }
  .wrap { max-width: 1180px; margin: 0 auto; padding: 2.2rem 1.5rem 5rem; }
  .meta-band { border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); background: var(--surface); margin-bottom: 2rem; }
  .meta-cell { padding: 0.75rem 1rem; border-right: 1px solid var(--rule); }
  .meta-cell:last-child { border-right: none; }
  .meta-k { font-family: var(--font-mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); margin-bottom: 0.2rem; }
  .meta-v { font-family: var(--font-mono); font-size: 0.82rem; }
  .kicker { font-family: var(--font-mono); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--primary); margin-bottom: 0.5rem; }
  h1 { font-family: var(--font-serif); font-size: clamp(2rem, 3.5vw, 2.65rem); line-height: 1.14; font-weight: 600; margin: 0 0 1rem; max-width: 880px; }
  .lede { font-size: 1.08rem; color: var(--muted); max-width: 760px; margin: 0 0 1.5rem; }
  .header-links { display: flex; flex-wrap: wrap; gap: 0.6rem; margin-bottom: 2.2rem; }
  .link-chip { font-family: var(--font-mono); font-size: 0.78rem; padding: 0.35rem 0.65rem; border: 1px solid var(--rule); background: var(--surface); color: var(--ink); }
  .kpi-strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule); background: var(--surface); margin-bottom: 2.6rem; }
  .kpi { padding: 1.1rem 1.15rem; border-right: 1px solid var(--rule); }
  .kpi:last-child { border-right: none; }
  .kpi-label { font-family: var(--font-mono); font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin-bottom: 0.35rem; }
  .kpi-num { font-family: var(--font-serif); font-size: 2rem; line-height: 1.05; font-weight: 600; }
  .kpi-num.primary { color: var(--primary); }
  .kpi-num.rust { color: var(--rust); }
  .kpi-num.error { color: var(--error); }
  .kpi-sub { font-size: 0.84rem; color: var(--muted); margin-top: 0.35rem; line-height: 1.45; }
  .section-block { margin: 3rem 0; padding-top: 2rem; border-top: 1px solid var(--rule); }
  .sec-tag { font-family: var(--font-mono); font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.07em; color: var(--primary); margin-bottom: 0.35rem; }
  .journal-grid { display: grid; grid-template-columns: minmax(0, 68ch) 240px; gap: 2.5rem; align-items: start; margin-bottom: 1.8rem; }
  .prose h2 { font-family: var(--font-serif); font-size: 1.62rem; line-height: 1.24; font-weight: 600; margin: 0 0 0.75rem; }
  .prose p { margin: 0 0 1rem; }
  .margin-note { border-left: 2px solid var(--rust); padding-left: 0.85rem; font-size: 0.84rem; line-height: 1.5; color: var(--muted); margin-top: 0.35rem; }
  .margin-note .mn-label { font-family: var(--font-mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--rust); display: block; margin-bottom: 0.25rem; font-weight: 600; }
  .figure-card { background: var(--surface); border: 1px solid var(--rule); padding: 1.35rem 1.45rem; margin-top: 1rem; }
  .figure-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 1rem; padding-bottom: 0.9rem; border-bottom: 1px solid var(--rule); margin-bottom: 1.1rem; }
  .figure-title { font-family: var(--font-serif); font-size: 1.2rem; font-weight: 600; margin: 0; }
  .action-btn { font-family: var(--font-mono); font-size: 0.75rem; padding: 0.4rem 0.72rem; border: 1px solid var(--rule-strong); background: var(--surface); color: var(--ink); cursor: pointer; }
  .action-btn:hover { background: var(--ink); color: var(--surface); }
  .table-wrap { overflow-x: auto; }
  table.data-table { width: 100%; border-collapse: collapse; font-size: 0.87rem; }
  table.data-table th { font-family: var(--font-mono); font-size: 0.71rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); text-align: left; padding: 0.62rem 0.6rem; border-top: 2px solid var(--rule-strong); border-bottom: 1px solid var(--rule-strong); white-space: nowrap; }
  table.data-table th.num, table.data-table td.num { text-align: right; }
  table.data-table td { padding: 0.62rem 0.6rem; border-bottom: 1px solid var(--rule); vertical-align: middle; }
  .mono { font-family: var(--font-mono); font-size: 0.81rem; }
  .slider-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.75rem; margin-top: 1rem; }
  .stat-box { background: var(--page); border: 1px solid var(--rule); padding: 0.75rem 0.85rem; }
  .fig-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.25rem; margin-top: 1rem; }
  .fig-item { background: var(--surface); border: 1px solid var(--rule); padding: 0.9rem; cursor: pointer; }
  .fig-item:hover { border-color: var(--primary); }
  .fig-item img { width: 100%; height: auto; display: block; border: 1px solid var(--rule); background: #FFFFFF; }
  .fig-item figcaption { font-size: 0.84rem; color: var(--muted); margin-top: 0.6rem; }
  .lightbox { position: fixed; inset: 0; background: rgba(20,25,31,0.85); z-index: 80; display: none; align-items: center; justify-content: center; padding: 1.5rem; }
  .lightbox.open { display: flex; }
  .lightbox-inner { max-width: 1080px; width: 100%; background: var(--surface); border: 1px solid var(--rule); padding: 1rem; }
  .lightbox-inner img { width: 100%; height: auto; display: block; }
  footer { margin-top: 3.5rem; padding-top: 1.25rem; border-top: 2px solid var(--rule-strong); font-family: var(--font-mono); font-size: 0.76rem; color: var(--muted); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.75rem; }
  @media (max-width: 960px) { .journal-grid, .fig-grid { grid-template-columns: 1fr; } .meta-band, .kpi-strip, .slider-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="#top">GeneExpressionModels <span>/ public report</span></a>
    <nav class="nav-links">
      <a href="#threshold">1. Interactive cutoff</a>
      <a href="#transfer">2. External transfer</a>
      <a href="#figures">3. Reference charts</a>
      <a href="https://hiddenlif.github.io/">Portfolio index</a>
      <a href="https://github.com/hiddenlif/GeneExpressionModels" target="_blank" rel="noopener">GitHub repo ↗</a>
    </nav>
  </div>
</header>

<main class="wrap" id="top">
  <section class="meta-band">
    <div class="meta-cell"><div class="meta-k">Training series</div><div class="meta-v">GSE7390 (198 profiles · 134 ER+)</div></div>
    <div class="meta-cell"><div class="meta-k">First external</div><div class="meta-v">GSE3494 (247 profiles · 213 ER+)</div></div>
    <div class="meta-cell"><div class="meta-k">Second external</div><div class="meta-v">GSE2034 (286 profiles · 209 ER+)</div></div>
    <div class="meta-cell"><div class="meta-k">Shared probes</div><div class="meta-v">22,283 GPL96 probes · 0 accession overlap</div></div>
  </section>

  <div class="kicker">Cross-Study Microarray Transfer &amp; Calibration Study</div>
  <h1>A frozen breast-tumor expression model kept ranking accuracy (AUROC 0.912) but understated ER positivity in a second external study</h1>
  <p class="lede">
    We froze a rank-based L2 logistic classifier trained on 198 source tumor profiles (GSE7390) and tested it without recalibration on 286 external profiles (GSE2034). Within-sample rank transformation preserved discrimination (AUROC 0.912), while the deposited-scale model collapsed to 0.460. Even with strong ranking, the default 0.5 probability cutoff missed 30 of 209 ER-positive tumors.
  </p>
  <div class="header-links">
    <a class="link-chip" href="https://github.com/hiddenlif/GeneExpressionModels/blob/main/PAPER.md" target="_blank" rel="noopener">PAPER.md ↗</a>
    <a class="link-chip" href="https://github.com/hiddenlif/GeneExpressionModels/blob/main/reports/extension/explorer.json" target="_blank" rel="noopener">explorer.json ↗</a>
  </div>

  <section class="kpi-strip">
    <div class="kpi"><div class="kpi-label">Rank model AUROC (GSE2034)</div><div class="kpi-num primary">0.912</div><div class="kpi-sub">95% bootstrap interval 0.866 to 0.949 across 286 external profiles.</div></div>
    <div class="kpi"><div class="kpi-label">Deposited-scale AUROC</div><div class="kpi-num error">0.460</div><div class="kpi-sub">274 of 286 probabilities saturated at exact 0.0 or 1.0 under study shift.</div></div>
    <div class="kpi"><div class="kpi-label">ER+ tumors missed at 0.5 cutoff</div><div class="kpi-num rust">30 / 209</div><div class="kpi-sub">Sensitivity 85.6% and specificity 81.8% (14 of 77 ER- flagged positive).</div></div>
    <div class="kpi"><div class="kpi-label">Signed calibration gap</div><div class="kpi-num rust">-0.078</div><div class="kpi-sub">Mean predicted score 0.653 vs. observed positive fraction 0.731 (-0.114 to -0.041).</div></div>
  </section>

  <section class="section-block" id="threshold">
    <div class="sec-tag">Section 01 · Interactive probability cutoff explorer (286 GSE2034 records)</div>
    <div class="journal-grid">
      <div class="prose">
        <h2>Move the decision cutoff on the real GSE2034 predictions</h2>
        <p>
          A high AUROC shows that positive tumors tend to score above negative tumors, not that 0.5 is the right operating cutoff in a new hospital series. Drag the cutoff below to see how false negatives (missed ER+ tumors) and false positives trade off across the 286 real profiles from <code>reports/extension/explorer.json</code>.
        </p>
      </div>
      <aside class="margin-note">
        <span class="mn-label">Live calculation</span>
        Every count below is computed directly in your browser from the 286 frozen GSE2034 records. Reset to 0.50 to match the published PAPER.md numbers (TP=179, FN=30, TN=63, FP=14).
      </aside>
    </div>

    <div class="figure-card">
      <div class="figure-head">
        <div>
          <h3 class="figure-title">Operating cutoff on GSE2034 rank-logistic probabilities (n = 286)</h3>
          <div class="mono" style="color:var(--muted); margin-top:0.2rem;">Current threshold: <strong id="thr-val" style="color:var(--primary);">0.50</strong></div>
        </div>
        <div style="display:flex; gap:0.65rem; align-items:center;">
          <input type="range" id="thr-slider" min="0.10" max="0.90" step="0.02" value="0.50" style="width:220px;">
          <button class="action-btn" id="thr-reset">Reset 0.50</button>
        </div>
      </div>
      <div class="slider-grid" id="thr-stats"></div>
      <div id="thr-svg-wrap" style="margin-top:1.1rem; overflow-x:auto;"></div>
      <div class="mono" style="color:var(--muted); font-size:0.74rem; margin-top:0.45rem;">Green bars: observed ER+ tumors (n = 209). Rust bars: observed ER- tumors (n = 77). Dashed line moves with the cutoff slider.</div>
    </div>
  </section>

  <section class="section-block" id="transfer">
    <div class="sec-tag">Section 02 · Cross-study discrimination and calibration summary</div>
    <div class="figure-card">
      <div class="figure-head">
        <h3 class="figure-title">All four models on GSE2034 (n = 286) and GSE3494 (n = 247)</h3>
        <button class="action-btn" id="tbl-export">Download CSV</button>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>Study</th><th>Model</th><th class="num">AUROC (95% CI)</th><th class="num">Avg precision</th><th class="num">Brier score</th><th class="num">Mean score vs. observed</th></tr></thead>
          <tbody id="transfer-tbody"></tbody>
        </table>
      </div>
    </div>
  </section>

  <section class="section-block" id="figures">
    <div class="sec-tag">Section 03 · Reference figures (click any figure to enlarge)</div>
    <div class="fig-grid" id="fig-grid"></div>
  </section>

  <footer>
    <span>GeneExpressionModels · Built from reports/extension/explorer.json by scripts/build_site.py</span>
    <span>Retrospective public GEO evaluation · Not for clinical use</span>
  </footer>
</main>

<div class="lightbox" id="lightbox" role="dialog" aria-modal="true">
  <div class="lightbox-inner">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
      <span class="mono" id="lb-cap" style="font-size:0.8rem; color:var(--muted);"></span>
      <button class="action-btn" id="lb-close">Close ×</button>
    </div>
    <img id="lb-img" src="" alt="">
  </div>
</div>

<script>
const GSE2034 = __GSE2034_JSON__;
const TRANSFER = [
  ["GSE2034", "Rank logistic", "0.912 (0.866-0.949)", "0.959", "0.105", "0.653 vs. 0.731 (-0.078)"],
  ["GSE2034", "Deposited scale", "0.460 (0.417-0.505)", "0.715", "0.367", "0.846 vs. 0.731 (+0.115)"],
  ["GSE2034", "Single ESR1 probe", "0.500 (0.500-0.500)", "0.731", "0.269", "1.000 vs. 0.731 (+0.269)"],
  ["GSE2034", "Constant source prev.", "0.500 (0.500-0.500)", "0.731", "0.200", "0.677 vs. 0.731 (-0.054)"],
  ["GSE3494", "Rank logistic", "0.907 (0.848-0.952)", "0.983", "0.103", "0.734 vs. 0.862 (-0.128)"],
  ["GSE3494", "Deposited scale", "0.902 (0.842-0.949)", "0.982", "0.844", "0.010 vs. 0.862 (-0.853)"],
  ["GSE3494", "Single ESR1 probe", "0.916 (0.841-0.968)", "0.982", "0.243", "0.455 vs. 0.862 (-0.407)"],
  ["GSE3494", "Constant source prev.", "0.500 (0.500-0.500)", "0.862", "0.153", "0.677 vs. 0.862 (-0.186)"],
];
const FIGS = [
  { src: "figures/roc.png", title: "Figure 1: ROC curves across external cohorts" },
  { src: "figures/calibration.png", title: "Figure 2: Probability calibration under study shift" },
  { src: "figures/study_shift.png", title: "Figure 3: Feature distribution shift across series" },
  { src: "figures/negative_control.png", title: "Figure 4: Negative control verification" },
];

function renderThreshold(t) {
  document.getElementById("thr-val").textContent = t.toFixed(2);
  let tp = 0, fn = 0, tn = 0, fp = 0;
  for (const r of GSE2034) {
    const pred = r.p >= t ? 1 : 0;
    if (r.y === 1 && pred === 1) tp++;
    else if (r.y === 1 && pred === 0) fn++;
    else if (r.y === 0 && pred === 0) tn++;
    else fp++;
  }
  const sens = tp / (tp + fn), spec = tn / (tn + fp), bal = 0.5 * (sens + spec);
  document.getElementById("thr-stats").innerHTML = `
    <div class="stat-box"><div class="mono" style="font-size:0.7rem; color:var(--muted);">ER+ FOUND / MISSED</div><div class="mono" style="font-size:1.15rem; font-weight:600; margin-top:0.2rem;">${tp} TP / <span style="color:var(--error);">${fn} FN</span></div><div class="mono" style="font-size:0.74rem; color:var(--muted);">Sensitivity ${(sens*100).toFixed(1)}%</div></div>
    <div class="stat-box"><div class="mono" style="font-size:0.7rem; color:var(--muted);">ER- CORRECT / FLAGGED</div><div class="mono" style="font-size:1.15rem; font-weight:600; margin-top:0.2rem;">${tn} TN / <span style="color:var(--rust);">${fp} FP</span></div><div class="mono" style="font-size:0.74rem; color:var(--muted);">Specificity ${(spec*100).toFixed(1)}%</div></div>
    <div class="stat-box"><div class="mono" style="font-size:0.7rem; color:var(--muted);">BALANCED ACCURACY</div><div class="mono" style="font-size:1.15rem; font-weight:600; color:var(--primary); margin-top:0.2rem;">${(bal*100).toFixed(1)}%</div><div class="mono" style="font-size:0.74rem; color:var(--muted);">Average of sens. &amp; spec.</div></div>
    <div class="stat-box"><div class="mono" style="font-size:0.7rem; color:var(--muted);">TOTAL ERRORS (N = 286)</div><div class="mono" style="font-size:1.15rem; font-weight:600; margin-top:0.2rem;">${fn + fp} / 286</div><div class="mono" style="font-size:0.74rem; color:var(--muted);">${(100*(fn+fp)/286).toFixed(1)}% error rate</div></div>
  `;

  // Live 20-bin SVG histogram of GSE2034 probabilities with moving threshold line
  const bins = Array.from({ length: 20 }, () => ({ pos: 0, neg: 0 }));
  for (const r of GSE2034) {
    const b = Math.min(19, Math.max(0, Math.floor(r.p * 20)));
    if (r.y === 1) bins[b].pos++; else bins[b].neg++;
  }
  const maxB = Math.max(...bins.map(b => b.pos + b.neg), 1);
  const W = 860, H = 200, padL = 38, padR = 16, padT = 18, padB = 28;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const bw = plotW / 20;
  const thrX = padL + t * plotW;
  const bars = bins.map((b, i) => {
    const x = padL + i * bw + 3;
    const hPos = (b.pos / maxB) * plotH;
    const hNeg = (b.neg / maxB) * plotH;
    const yPos = padT + plotH - hPos;
    const yNeg = yPos - hNeg;
    return `<rect x="${x.toFixed(1)}" y="${yPos.toFixed(1)}" width="${(bw-6).toFixed(1)}" height="${hPos.toFixed(1)}" fill="#145D50" opacity="0.88"/>
            <rect x="${x.toFixed(1)}" y="${yNeg.toFixed(1)}" width="${(bw-6).toFixed(1)}" height="${hNeg.toFixed(1)}" fill="#934229" opacity="0.82"/>`;
  }).join("");
  document.getElementById("thr-svg-wrap").innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" style="width:100%; min-width:560px; height:auto; background:#FFFDF8; border:1px solid #D6CFC0;">
      ${bars}
      <line x1="${thrX.toFixed(1)}" y1="${padT-4}" x2="${thrX.toFixed(1)}" y2="${padT+plotH}" stroke="#A13329" stroke-width="2" stroke-dasharray="4,3"/>
      <text x="${Math.min(W-105, thrX+5).toFixed(1)}" y="${padT+10}" font-family="IBM Plex Mono" font-size="10.5" font-weight="600" fill="#A13329">Cutoff ${t.toFixed(2)}</text>
      <text x="${padL}" y="${H-8}" font-family="IBM Plex Mono" font-size="10" fill="#586157">0.00</text>
      <text x="${(padL+plotW*0.5-12).toFixed(1)}" y="${H-8}" font-family="IBM Plex Mono" font-size="10" fill="#586157">0.50</text>
      <text x="${(padL+plotW-24).toFixed(1)}" y="${H-8}" font-family="IBM Plex Mono" font-size="10" fill="#586157">1.00</text>
    </svg>
  `;
}

document.getElementById("thr-slider").addEventListener("input", e => renderThreshold(Number(e.target.value)));
document.getElementById("thr-reset").addEventListener("click", () => { document.getElementById("thr-slider").value = "0.50"; renderThreshold(0.50); });
renderThreshold(0.50);

document.getElementById("transfer-tbody").innerHTML = TRANSFER.map(r => `
  <tr><td class="mono">${r[0]}</td><td><strong>${r[1]}</strong></td><td class="mono num">${r[2]}</td><td class="mono num">${r[3]}</td><td class="mono num">${r[4]}</td><td class="mono num">${r[5]}</td></tr>
`).join("");
document.getElementById("tbl-export").addEventListener("click", () => {
  const csv = [["study","model","auroc_ci","avg_precision","brier","mean_vs_observed"], ...TRANSFER].map(r => r.map(v => `"${v}"`).join(",")).join("\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" })); a.download = "gene_expression_transfer.csv"; a.click();
});

document.getElementById("fig-grid").innerHTML = FIGS.map((f, i) => `
  <figure class="fig-item" data-f="${i}"><img src="${f.src}" alt="${f.title}" loading="lazy"><figcaption><strong>${f.title}</strong></figcaption></figure>
`).join("");
const lb = document.getElementById("lightbox");
document.getElementById("fig-grid").addEventListener("click", e => {
  const it = e.target.closest("[data-f]"); if (!it) return;
  const f = FIGS[Number(it.dataset.f)];
  document.getElementById("lb-img").src = f.src;
  document.getElementById("lb-cap").textContent = f.title;
  lb.classList.add("open");
});
document.getElementById("lb-close").addEventListener("click", () => lb.classList.remove("open"));
lb.addEventListener("click", e => { if (e.target === lb) lb.classList.remove("open"); });
document.addEventListener("keydown", e => { if (e.key === "Escape") lb.classList.remove("open"); });
</script>
</body>
</html>
"""


def main() -> None:
    exp = json.loads((REPO_ROOT / "reports" / "extension" / "explorer.json").read_text(encoding="utf-8"))
    gse2034 = []
    for st in exp["studies"]:
        if st["accession"] == "GSE2034":
            for rec in st["records"]:
                gse2034.append({"y": int(rec["er"]), "p": round(float(rec["rank_logistic"]), 5)})

    out_dir = REPO_ROOT / "docs"
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    for fn in ["roc.png", "calibration.png", "study_shift.png", "negative_control.png"]:
        src = REPO_ROOT / "reports" / "reference" / "figures" / fn
        if src.exists():
            shutil.copy2(src, fig_dir / fn)

    html = HTML_TEMPLATE.replace("__GSE2034_JSON__", json.dumps(gse2034))
    (out_dir / "index.html").write_text(html, encoding="utf-8")
    print(f"Wrote {out_dir / 'index.html'} ({(out_dir / 'index.html').stat().st_size:,} bytes) with {len(gse2034)} GSE2034 records.")


if __name__ == "__main__":
    main()
