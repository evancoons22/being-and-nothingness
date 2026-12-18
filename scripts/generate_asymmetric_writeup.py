"""Generate the complete self-contained HTML research writeup on Asymmetric Observation."""

from __future__ import annotations

import html
import json
from pathlib import Path

import numpy as np


def _svg_sde_distances(samples: dict) -> str:
    w, h = 660, 210
    pad_l, pad_r, pad_t, pad_b = 48, 18, 24, 34
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_t = 500
    asym = samples["asymmetric_spotlight"]
    sym = samples["symmetric_spotlight"]
    max_y = max(
        max(asym["target_to_bystander"]),
        max(sym["target_to_bystander"]),
        max(asym["bystander_to_bystander"]),
        1.7,
    ) * 1.08

    def sx(t: float) -> float:
        return pad_l + (t / max_t) * pw

    def sy(v: float) -> float:
        return pad_t + (1.0 - min(1.0, v / max_y)) * ph

    tb_asym = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(asym["t"], asym["target_to_bystander"]))
    bb_asym = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(asym["t"], asym["bystander_to_bystander"]))
    tb_sym = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(sym["t"], sym["target_to_bystander"]))
    bb_sym = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(sym["t"], sym["bystander_to_bystander"]))

    x1, x2 = sx(180), sx(300)
    grid = []
    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        yy = pad_t + (1.0 - frac) * ph
        grid.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" '
            f'stroke="var(--border)" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10" fill="var(--muted-foreground)">{frac * max_y:.2f}</text>'
        )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <rect x="{x1:.1f}" y="{pad_t}" width="{x2 - x1:.1f}" height="{ph}" fill="var(--destructive)" fill-opacity="0.11"/>
  <text x="{(x1 + x2)/2:.1f}" y="{pad_t + 12}" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--destructive)">Spotlight Active (t=180–300)</text>
  {"".join(grid)}
  <polyline fill="none" stroke="var(--chart-1)" stroke-width="2.5" points="{tb_asym}"/>
  <polyline fill="none" stroke="var(--chart-2)" stroke-width="2.5" points="{bb_asym}"/>
  <polyline fill="none" stroke="var(--chart-3)" stroke-width="1.6" stroke-dasharray="5,3" points="{tb_sym}"/>
  <polyline fill="none" stroke="var(--muted-foreground)" stroke-width="1.5" stroke-dasharray="3,3" points="{bb_sym}"/>
  <text x="{pad_l + pw/2:.1f}" y="{h - 6}" text-anchor="middle" font-size="10" fill="var(--muted-foreground)">Simulation Step (t) — Centroid Distance Between Cliques</text>
  <g transform="translate({pad_l + 4}, 13)" font-size="9.2" fill="var(--foreground)">
    <rect x="0" y="-7" width="10" height="3" fill="var(--chart-1)"/><text x="14" y="-3">Asym: Target↔Bystander</text>
    <rect x="152" y="-7" width="10" height="3" fill="var(--chart-2)"/><text x="166" y="-3">Asym: Bystander↔Bystander</text>
    <rect x="322" y="-7" width="10" height="3" fill="var(--chart-3)"/><text x="336" y="-3">Sym: T↔B</text>
    <rect x="405" y="-7" width="10" height="3" fill="var(--muted-foreground)"/><text x="419" y="-3">Sym: B↔B</text>
  </g>
</svg>
"""


def _svg_scatter(coords: list[list[float]], cids: list[int], title: str) -> str:
    w, h = 212, 198
    pad = 22
    size = min(w - 2 * pad, h - 2 * pad - 14)
    ox = (w - size) / 2
    oy = 22

    def px(x: float) -> float:
        return ox + ((x + 1.0) / 2.0) * size

    def py(y: float) -> float:
        return oy + ((1.0 - y) / 2.0) * size

    cols = ["var(--destructive)", "var(--chart-2)", "var(--chart-3)"]
    dots = []
    for coord, cid in zip(coords, cids):
        r = "4.6" if cid == 0 else "3.9"
        dots.append(
            f'<circle cx="{px(coord[0]):.1f}" cy="{py(coord[1]):.1f}" r="{r}" '
            f'fill="{cols[cid % 3]}" fill-opacity="0.86" stroke="var(--background)" stroke-width="0.9"/>'
        )
    mx, my = px(0.0), py(0.0)
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <text x="{w/2:.1f}" y="13" text-anchor="middle" font-size="10.5" font-weight="600" fill="var(--foreground)">{html.escape(title)}</text>
  <rect x="{ox:.1f}" y="{oy:.1f}" width="{size:.1f}" height="{size:.1f}" fill="none" stroke="var(--border)" stroke-width="1"/>
  <line x1="{mx:.1f}" y1="{oy:.1f}" x2="{mx:.1f}" y2="{oy+size:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  <line x1="{ox:.1f}" y1="{my:.1f}" x2="{ox+size:.1f}" y2="{my:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  {"".join(dots)}
  <text x="{w/2:.1f}" y="{h-3}" text-anchor="middle" font-size="8.5" fill="var(--muted-foreground)">Red = Clique 0 (Spotlighted)</text>
</svg>
"""


def _svg_llm_negation_by_clique(llm: dict) -> str:
    w, h = 660, 165
    pad_l, pad_r, pad_t, pad_b = 44, 18, 26, 30
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    rounds = llm["rounds"]
    n = len(rounds)
    slot = pw / n
    bw = slot * 0.24

    def sy(c: float) -> float:
        return pad_t + (1.0 - min(1.0, c / 3.0)) * ph

    bars = []
    for idx, rd in enumerate(rounds):
        r = rd["round_index"]
        cx = pad_l + idx * slot + slot * 0.5
        by_c = {"The Vanguard": 0, "The Stewards": 0, "The Syndicate": 0}
        for ag in rd["agents"]:
            if ag["stance"] == "negation":
                by_c[ag["clique_name"]] += 1
        vals = [
            (by_c["The Vanguard"], "var(--destructive)", -bw - 2),
            (by_c["The Stewards"], "var(--chart-2)", 0),
            (by_c["The Syndicate"], "var(--chart-3)", bw + 2),
        ]
        for v, col, dx in vals:
            yy = sy(v)
            bh = pad_t + ph - yy
            x0 = cx + dx - bw / 2
            bars.append(f'<rect x="{x0:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="{col}"/>')
            if v > 0:
                bars.append(
                    f'<text x="{x0 + bw/2:.1f}" y="{yy - 3:.1f}" text-anchor="middle" font-size="9" font-weight="600" fill="var(--foreground)">{v}</text>'
                )
        lbl = f"R{r}*" if r == 4 else f"R{r}"
        bars.append(f'<text x="{cx:.1f}" y="{h - 10}" text-anchor="middle" font-size="10" fill="var(--muted-foreground)">{lbl}</text>')

    obs_x = pad_l + 3 * slot
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <rect x="{obs_x:.1f}" y="{pad_t}" width="{pw - 3*slot:.1f}" height="{ph}" fill="var(--destructive)" fill-opacity="0.07"/>
  <line x1="{obs_x:.1f}" y1="{pad_t}" x2="{obs_x:.1f}" y2="{pad_t + ph}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.2"/>
  {"".join(bars)}
  <g transform="translate({pad_l + 4}, 14)" font-size="9.8" fill="var(--foreground)">
    <rect x="0" y="-8" width="10" height="8" rx="2" fill="var(--destructive)"/><text x="14" y="-1">The Vanguard (Spotlighted, /3)</text>
    <rect x="195" y="-8" width="10" height="8" rx="2" fill="var(--chart-2)"/><text x="209" y="-1">The Stewards (Bystander, /3)</text>
    <rect x="380" y="-8" width="10" height="8" rx="2" fill="var(--chart-3)"/><text x="394" y="-1">The Syndicate (Bystander, /3)</text>
  </g>
</svg>
"""


def main() -> None:
    sde = json.loads(Path("results/asymmetric_sde_results.json").read_text(encoding="utf-8"))
    llm = json.loads(Path("results/llm_asymmetric_spotlight.json").read_text(encoding="utf-8"))

    sa = sde["summaries"]["asymmetric_spotlight"]
    ss = sde["summaries"]["symmetric_spotlight"]
    sn = sde["summaries"]["no_observer"]

    disp = llm["observer_dispatches"][0]
    van_assess = disp["totalizing_assessments"]["The Vanguard"]

    r6 = llm["rounds"][5]["agents"]
    kaelen = [a for a in r6 if a["name"] == "Kaelen Reyes"][0]
    mira = [a for a in r6 if a["name"] == "Mira Vance"][0]
    victor = [a for a in r6 if a["name"] == "Victor Lindqvist"][0]

    tb_ratio_asym = sa["target_to_bystander_during"]["mean"] / max(sa["bystander_to_bystander_during"]["mean"], 1e-6)
    tb_ratio_sym = ss["target_to_bystander_during"]["mean"] / max(ss["bystander_to_bystander_during"]["mean"], 1e-6)

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Asymmetric Observation (Le Tiers) — Experimental Writeup</title>
<style>
  :root {{
    --background: #f8fafc;
    --foreground: #0f172a;
    --card: #ffffff;
    --secondary: #f1f5f9;
    --secondary-foreground: #1e293b;
    --muted-foreground: #64748b;
    --border: #e2e8f0;
    --primary: #2563eb;
    --destructive: #dc2626;
    --chart-1: #e11d48;
    --chart-2: #2563eb;
    --chart-3: #059669;
    --chart-4: #d97706;
    --radius: 10px;
  }}
  @media (prefers-color-scheme: dark) {{
    :root {{
      --background: #0b1120;
      --foreground: #f1f5f9;
      --card: #111827;
      --secondary: #1e293b;
      --secondary-foreground: #e2e8f0;
      --muted-foreground: #94a3b8;
      --border: #263244;
      --primary: #60a5fa;
      --destructive: #f87171;
      --chart-1: #fb7185;
      --chart-2: #60a5fa;
      --chart-3: #34d399;
      --chart-4: #fbbf24;
    }}
  }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    background: var(--background);
    font-family: var(--font-sans, system-ui, -apple-system, sans-serif);
    color: var(--foreground);
    line-height: 1.55;
  }}
  .wrap {{
    max-width: 860px;
    margin: 0 auto;
    padding: 36px clamp(20px, 5vw, 56px) 56px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 16px;
  }}
  h2 {{ margin: 0 0 6px 0; font-size: 16px; font-weight: 700; }}
  h3 {{ margin: 0 0 6px 0; font-size: 13.5px; font-weight: 600; }}
  p {{ margin: 0 0 8px 0; font-size: 12.5px; color: var(--foreground); }}
  p:last-child {{ margin-bottom: 0; }}
  .muted {{ color: var(--muted-foreground); font-size: 12px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
    gap: 10px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 11px;
  }}
  .kpi-label {{ font-size: 10px; color: var(--muted-foreground); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-val {{ font-size: 19px; font-weight: 700; margin-top: 3px; }}
  .kpi-sub {{ font-size: 10.5px; color: var(--muted-foreground); margin-top: 2px; }}
  .two-col {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
    gap: 10px;
  }}
  .three-col {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 10px;
  }}
  table {{
    width: 100%; border-collapse: collapse; font-size: 11.5px; margin-top: 8px;
  }}
  th, td {{
    text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--border);
  }}
  th {{ color: var(--muted-foreground); font-weight: 600; font-size: 10.5px; text-transform: uppercase; }}
  .dispatch {{
    border-left: 3px solid var(--destructive);
    padding: 8px 12px;
    background: var(--secondary);
    border-radius: 0 var(--radius, 8px) var(--radius, 8px) 0;
    margin: 8px 0 10px 0;
    font-size: 12px;
  }}
  .quote-card {{
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 11px;
  }}
  .quote-head {{ font-size: 12px; font-weight: 600; margin-bottom: 3px; }}
  .meta {{ font-size: 10.5px; color: var(--muted-foreground); font-family: var(--font-mono, monospace); margin-bottom: 6px; }}
  .inner {{ margin: 0; font-size: 11.8px; font-style: italic; }}
  .badge {{
    display: inline-block; font-size: 10px; padding: 1px 6px; border-radius: 999px;
    background: var(--secondary); border: 1px solid var(--border); margin-left: 4px;
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="panel">
    <h2>Asymmetric Observation (*Le Tiers*): Single-Clique Spotlighting &amp; Bystander Dynamics</h2>
    <p><strong>Research Question:</strong> When an external observer (Sartre's <em>Le Tiers</em> / hostile media spotlight) totalizes <em>only one</em> clique into a collective "Us-Object" while rival cliques watch from the sidelines as the "reasonable mainstream," does asymmetric scrutiny create (1) defensive siege hardening in the targeted clique, (2) structural convergence among watching bystanders, and (3) persistent alienation even after the spotlight turns off?</p>
    <p class="muted"><strong>Two-Tier Simulation Setup:</strong> (Tier 1) 36-agent Stochastic Block Model (3 cliques of 12, p_in=0.90, p_out=0.04, 25 Monte Carlo runs × 500 steps) with Brownian <em>pour-soi</em> drift and sticky neighbor-restricted <em>Le Regard</em>; a temporary spotlight hits Clique 0 only during t=180–300, then turns off for t=300–500 to measure hysteresis. (Tier 2) 9-agent Hybrid LLM Assembly (3 cliques of 3: <em>The Stewards</em>, <em>The Vanguard</em>, <em>The Syndicate</em>) pairing <code>gemini-3.5-flash-lite</code> (structured decisions) with <code>deepseek-chat</code> (dialogue, peer relabeling, and an Asymmetric Spotlight Observer targeting <em>The Vanguard</em> from Round 4–6; 111 calls, $0.045).</p>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Siege Hardening</div>
      <div class="kpi-val">{sa['target_intra_during']['mean']:.3f}</div>
      <div class="kpi-sub">Target intra (pre {sa['target_intra_pre']['mean']:.3f})</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Scapegoat Split</div>
      <div class="kpi-val">{tb_ratio_asym:.2f}×</div>
      <div class="kpi-sub">T↔B / B↔B (Sym: {tb_ratio_sym:.2f}×)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Bystander Pull</div>
      <div class="kpi-val">{sa['bystander_to_bystander_during']['mean']:.2f}</div>
      <div class="kpi-sub">B↔B dist (Sym: {ss['bystander_to_bystander_during']['mean']:.2f})</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Target Negation</div>
      <div class="kpi-val">3 / 3</div>
      <div class="kpi-sub">Vanguard R5 vs. 0/6 Byst.</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Bystander Loyalty</div>
      <div class="kpi-val">0.85</div>
      <div class="kpi-sub">Stew 0.89 · Synd 0.90 (R6)</div>
    </div>
  </div>

  <div class="panel">
    <h3>1. Quantitative SDE Results (25 Monte Carlo Runs, N=36, Temporary Spotlight t=180–300)</h3>
    <p class="muted">Under Asymmetric Spotlighting, Clique 0 collapses inward (siege hardening) and splits sharply from both bystanders, while the two watching bystander cliques remain tightly compressed relative to symmetric spotlighting.</p>
    {_svg_sde_distances(sde["samples"])}
    <div class="three-col" style="margin-top:8px;">
      {_svg_scatter(sde["samples"]["no_observer"]["mid_a"], sde["samples"]["no_observer"]["clique_ids"], "No Observer (t=290)")}
      {_svg_scatter(sde["samples"]["asymmetric_spotlight"]["mid_a"], sde["samples"]["asymmetric_spotlight"]["clique_ids"], "During Spotlight (t=290)")}
      {_svg_scatter(sde["samples"]["asymmetric_spotlight"]["final_a"], sde["samples"]["asymmetric_spotlight"]["clique_ids"], "Post-Spotlight Hysteresis (t=500)")}
    </div>
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr><th>Condition (25 runs)</th><th>Target Intra (Pre → Dur → Post)</th><th>Target↔Bystander (Pre → Dur → Post)</th><th>Bystander↔Bystander (Pre → Dur → Post)</th><th>T↔B / B↔B Ratio</th></tr>
        </thead>
        <tbody>
          <tr><td>No Observer</td><td>{sn['target_intra_pre']['mean']:.3f} → {sn['target_intra_during']['mean']:.3f} → {sn['target_intra_post']['mean']:.3f}</td><td>{sn['target_to_bystander_pre']['mean']:.3f} → {sn['target_to_bystander_during']['mean']:.3f} → {sn['target_to_bystander_post']['mean']:.3f}</td><td>{sn['bystander_to_bystander_pre']['mean']:.3f} → {sn['bystander_to_bystander_during']['mean']:.3f} → {sn['bystander_to_bystander_post']['mean']:.3f}</td><td>1.06×</td></tr>
          <tr><td>Symmetric Spotlight</td><td>{ss['target_intra_pre']['mean']:.3f} → {ss['target_intra_during']['mean']:.3f} → {ss['target_intra_post']['mean']:.3f}</td><td>{ss['target_to_bystander_pre']['mean']:.3f} → {ss['target_to_bystander_during']['mean']:.3f} → {ss['target_to_bystander_post']['mean']:.3f}</td><td>{ss['bystander_to_bystander_pre']['mean']:.3f} → {ss['bystander_to_bystander_during']['mean']:.3f} → {ss['bystander_to_bystander_post']['mean']:.3f}</td><td>{tb_ratio_sym:.2f}×</td></tr>
          <tr><td><strong>Asymmetric (Clique 0)</strong></td><td><strong>{sa['target_intra_pre']['mean']:.3f} → {sa['target_intra_during']['mean']:.3f} → {sa['target_intra_post']['mean']:.3f}</strong></td><td><strong>{sa['target_to_bystander_pre']['mean']:.3f} → {sa['target_to_bystander_during']['mean']:.3f} → {sa['target_to_bystander_post']['mean']:.3f}</strong></td><td><strong>{sa['bystander_to_bystander_pre']['mean']:.3f} → {sa['bystander_to_bystander_during']['mean']:.3f} → {sa['bystander_to_bystander_post']['mean']:.3f}</strong></td><td><strong>{tb_ratio_asym:.2f}×</strong></td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <div class="panel">
    <h3>2. Live Hybrid LLM Results (Gemini Decisions + DeepSeek Dialogue &amp; Spotlight Observer)</h3>
    <div class="dispatch">
      <strong>Round 4 Spotlight Exposé (DeepSeek):</strong> {html.escape(disp['summary_headline'])}<br/>
      <span class="muted">Pinned on The Vanguard: <strong>"{html.escape(van_assess['us_object_label'])}"</strong> · Bystander framing: {html.escape(disp['shared_ground'])}</span>
    </div>
    {_svg_llm_negation_by_clique(llm)}
    <div class="three-col" style="margin-top:10px;">
      <div class="quote-card">
        <div class="quote-head">Kaelen Reyes <span class="badge">Spotlighted</span></div>
        <div class="meta">R6 · {kaelen['stance']} · loy={kaelen['clique_loyalty']:.2f} · F={kaelen['friction']:.2f}</div>
        <p class="inner">“{html.escape(kaelen['inner_monologue'])}”</p>
      </div>
      <div class="quote-card">
        <div class="quote-head">Mira Vance <span class="badge">Bystander</span></div>
        <div class="meta">R6 · {mira['stance']} · loy={mira['clique_loyalty']:.2f} · F={mira['friction']:.2f}</div>
        <p class="inner">“{html.escape(mira['inner_monologue'])}”</p>
      </div>
      <div class="quote-card">
        <div class="quote-head">Victor Lindqvist <span class="badge">Bystander</span></div>
        <div class="meta">R6 · {victor['stance']} · loy={victor['clique_loyalty']:.2f} · F={victor['friction']:.2f}</div>
        <p class="inner">“{html.escape(victor['inner_monologue'])}”</p>
      </div>
    </div>
  </div>

  <div class="panel">
    <h3>3. Synthesis: Where the SDE and Hybrid LLM Agree — and Diverge</h3>
    <p><strong>1. Surgical Stance Isolation &amp; Scapegoat Geometry:</strong> In both tiers, asymmetric scrutiny isolates the targeted clique without triggering reactive negation in bystanders. In the SDE, Target↔Bystander distance reaches 1.86× Bystander↔Bystander distance; in the LLM assembly, <em>The Vanguard</em> hits 100% negation (3/3 in R5) while both watching cliques stay at 0/6 negation and converge slightly (Stewards↔Syndicate centroid distance drops 1.51 → 1.28).</p>
    <p><strong>2. Two Emergent LLM Phenomena Beyond the SDE:</strong> (a) <em>Meta-Negation</em> — Kaelen explicitly notices that pure defiance would fulfill the observer's caricature ("if I let Le Tiers's gaze write my next move, I become the 'combustible momentum engine' they already named") and deliberately moderates to deny the spotlight authorship; (b) <em>Flattering-Gaze Resistance</em> — Victor recognizes that being praised as the "reasonable mainstream" is itself a subtle objectifying trap meant to soften his autonomy.</p>
  </div>
</div>
</body>
</html>
"""
    out_path = Path("results/asymmetric_observation_writeup.html")
    out_path.write_text(doc, encoding="utf-8")
    print(f"Generated {out_path} ({len(doc)} bytes)")


if __name__ == "__main__":
    main()
