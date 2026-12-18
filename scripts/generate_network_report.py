"""Generate self-contained HTML report for Cliques & Outside Observer (Le Tiers)."""

from __future__ import annotations

import html
import json
from pathlib import Path


def _svg_bridge_sweep(sweep: list[dict]) -> str:
    w, h = 660, 215
    pad_l, pad_r, pad_t, pad_b = 50, 50, 22, 36
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_e = max(r["echo_index_mean"] for r in sweep) * 1.1 or 6.0

    def sx(p: float) -> float:
        return pad_l + p * pw

    def sy_e(e: float) -> float:
        return pad_t + (1.0 - min(1.0, e / max_e)) * ph

    def sy_g(g: float) -> float:
        return pad_t + (1.0 - min(1.0, g / 0.35)) * ph

    e_pts = " ".join(f"{sx(r['p_out']):.1f},{sy_e(r['echo_index_mean']):.1f}" for r in sweep)
    g_pts = " ".join(f"{sx(r['p_out']):.1f},{sy_g(r['spectral_gap_mean']):.1f}" for r in sweep)

    grid = []
    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        yy = pad_t + (1.0 - frac) * ph
        grid.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" '
            f'stroke="var(--border)" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10" fill="var(--muted-foreground)">{frac * max_e:.1f}</text>'
        )

    xticks = []
    dots = []
    for r in sweep:
        xx = sx(r["p_out"])
        if r["p_out"] in (0.0, 0.1, 0.2, 0.35, 0.6, 1.0):
            xticks.append(
                f'<text x="{xx:.1f}" y="{h - 14}" text-anchor="middle" font-size="10" fill="var(--muted-foreground)">{r["p_out"]:.2f}</text>'
            )
        dots.append(f'<circle cx="{xx:.1f}" cy="{sy_e(r["echo_index_mean"]):.1f}" r="3.5" fill="var(--chart-1)"/>')
        dots.append(f'<circle cx="{xx:.1f}" cy="{sy_g(r["spectral_gap_mean"]):.1f}" r="3.2" fill="var(--chart-2)"/>')

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  {"".join(grid)}
  {"".join(xticks)}
  <polyline fill="none" stroke="var(--chart-1)" stroke-width="2.5" points="{e_pts}"/>
  <polyline fill="none" stroke="var(--chart-2)" stroke-width="2.2" stroke-dasharray="5,3" points="{g_pts}"/>
  {"".join(dots)}
  <text x="{pad_l + pw/2:.1f}" y="{h - 1}" text-anchor="middle" font-size="10.5" fill="var(--muted-foreground)">Inter-Clique Bridge Probability (p_out)</text>
  <g transform="translate({pad_l + 8}, 12)" font-size="10" fill="var(--foreground)">
    <rect x="0" y="-7" width="10" height="3" fill="var(--chart-1)"/><text x="14" y="-3">Echo Chamber Index (Inter / Intra)</text>
    <rect x="200" y="-7" width="10" height="3" fill="var(--chart-2)"/><text x="214" y="-3">Spectral Gap (scaled)</text>
  </g>
</svg>
"""


def _svg_observer_timeseries(samples: dict) -> str:
    w, h = 660, 215
    pad_l, pad_r, pad_t, pad_b = 50, 20, 24, 34
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_t = 500
    max_y = max(
        max(samples["cliques_totalizing"]["echo_index"]),
        max(samples["cliques_none"]["echo_index"]),
        12.0,
    ) * 1.08

    def sx(t: float) -> float:
        return pad_l + (t / max_t) * pw

    def sy(v: float) -> float:
        return pad_t + (1.0 - min(1.0, v / max_y)) * ph

    series = [
        ("cliques_totalizing", "var(--chart-1)", "2.5", ""),
        ("cliques_none", "var(--chart-3)", "2.0", "5,3"),
        ("cliques_individuating", "var(--chart-2)", "2.5", ""),
        ("utility_cliques", "var(--muted-foreground)", "1.5", "2,3"),
    ]
    lines = []
    for key, col, sw, dash in series:
        s = samples[key]
        pts = " ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in zip(s["t"], s["echo_index"]))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}"{da} points="{pts}"/>')

    obs_x = sx(200)
    grid = []
    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        yy = pad_t + (1.0 - frac) * ph
        grid.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" '
            f'stroke="var(--border)" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10" fill="var(--muted-foreground)">{frac * max_y:.1f}</text>'
        )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <rect x="{obs_x:.1f}" y="{pad_t}" width="{w - pad_r - obs_x:.1f}" height="{ph}" fill="var(--primary)" fill-opacity="0.06"/>
  <line x1="{obs_x:.1f}" y1="{pad_t}" x2="{obs_x:.1f}" y2="{pad_t + ph}" stroke="var(--primary)" stroke-dasharray="4,3" stroke-width="1.4"/>
  <text x="{obs_x + 6:.1f}" y="{pad_t + 12}" font-size="9.5" font-weight="600" fill="var(--primary)">Outside Observer Arrives (t=200)</text>
  {"".join(grid)}
  {"".join(lines)}
  <text x="{pad_l + pw/2:.1f}" y="{h - 6}" text-anchor="middle" font-size="10.5" fill="var(--muted-foreground)">Simulation Step (t) — Echo Chamber Index</text>
  <g transform="translate({pad_l + 6}, 13)" font-size="9.5" fill="var(--foreground)">
    <rect x="0" y="-7" width="10" height="3" fill="var(--chart-1)"/><text x="14" y="-3">Totalizing Observer</text>
    <rect x="130" y="-7" width="10" height="3" fill="var(--chart-3)"/><text x="144" y="-3">No Observer</text>
    <rect x="225" y="-7" width="10" height="3" fill="var(--chart-2)"/><text x="239" y="-3">Individuating Observer</text>
    <rect x="372" y="-7" width="10" height="3" fill="var(--muted-foreground)"/><text x="386" y="-3">Utility Control</text>
  </g>
</svg>
"""


def _svg_clique_scatter(sample: dict, title: str) -> str:
    w, h = 212, 205
    pad = 24
    size = min(w - 2 * pad, h - 2 * pad - 14)
    ox = (w - size) / 2
    oy = 24

    def px(x: float) -> float:
        return ox + ((x + 1.0) / 2.0) * size

    def py(y: float) -> float:
        return oy + ((1.0 - y) / 2.0) * size

    cols = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)"]
    dots = []
    for coord, cid in zip(sample["final_a"], sample["clique_ids"]):
        dots.append(
            f'<circle cx="{px(coord[0]):.1f}" cy="{py(coord[1]):.1f}" r="4.2" '
            f'fill="{cols[cid % 3]}" fill-opacity="0.85" stroke="var(--background)" stroke-width="0.9"/>'
        )
    mid_x, mid_y = px(0.0), py(0.0)
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <text x="{w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="600" fill="var(--foreground)">{html.escape(title)}</text>
  <rect x="{ox:.1f}" y="{oy:.1f}" width="{size:.1f}" height="{size:.1f}" fill="none" stroke="var(--border)" stroke-width="1"/>
  <line x1="{mid_x:.1f}" y1="{oy:.1f}" x2="{mid_x:.1f}" y2="{oy+size:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  <line x1="{ox:.1f}" y1="{mid_y:.1f}" x2="{ox+size:.1f}" y2="{mid_y:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  {"".join(dots)}
  <text x="{w/2:.1f}" y="{h-4}" text-anchor="middle" font-size="8.5" fill="var(--muted-foreground)">36 agents · 3 cliques (t=500)</text>
</svg>
"""


def _svg_llm_negation_bars(tot_mh: dict, ind_mh: dict) -> str:
    w, h = 660, 175
    pad_l, pad_r, pad_t, pad_b = 44, 20, 26, 32
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    rounds = tot_mh["round"]
    n = len(rounds)
    slot = pw / n
    bw = slot * 0.32

    def sy(c: float) -> float:
        return pad_t + (1.0 - min(1.0, c / 9.0)) * ph

    bars = []
    for idx, r in enumerate(rounds):
        cx = pad_l + idx * slot + slot * 0.5
        t_val = tot_mh["negation_count"][idx]
        i_val = ind_mh["negation_count"][idx]
        ty, iy = sy(t_val), sy(i_val)
        th, ih = pad_t + ph - ty, pad_t + ph - iy
        bars.append(f'<rect x="{cx - bw - 2:.1f}" y="{ty:.1f}" width="{bw:.1f}" height="{th:.1f}" rx="3" fill="var(--chart-1)"/>')
        bars.append(f'<text x="{cx - bw/2 - 2:.1f}" y="{ty - 4:.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--foreground)">{t_val}</text>')
        bars.append(f'<rect x="{cx + 2:.1f}" y="{iy:.1f}" width="{bw:.1f}" height="{ih:.1f}" rx="3" fill="var(--chart-2)"/>')
        bars.append(f'<text x="{cx + bw/2 + 2:.1f}" y="{iy - 4:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{i_val}</text>')
        lbl = f"R{r}*" if r == 4 else f"R{r}"
        bars.append(f'<text x="{cx:.1f}" y="{h - 12}" text-anchor="middle" font-size="10" fill="var(--muted-foreground)">{lbl}</text>')

    obs_x = pad_l + 3 * slot
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <rect x="{obs_x:.1f}" y="{pad_t}" width="{pw - 3*slot:.1f}" height="{ph}" fill="var(--destructive)" fill-opacity="0.06"/>
  <line x1="{obs_x:.1f}" y1="{pad_t}" x2="{obs_x:.1f}" y2="{pad_t + ph}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.2"/>
  {"".join(bars)}
  <g transform="translate({pad_l + 4}, 14)" font-size="10" fill="var(--foreground)">
    <rect x="0" y="-8" width="10" height="8" rx="2" fill="var(--chart-1)"/><text x="14" y="-1">Totalizing Observer — Agents in Negation (out of 9)</text>
    <rect x="290" y="-8" width="10" height="8" rx="2" fill="var(--chart-2)"/><text x="304" y="-1">Individuating Observer — Agents in Negation</text>
  </g>
</svg>
"""


def main() -> None:
    sde = json.loads(Path("results/network_sde_results.json").read_text(encoding="utf-8"))
    tot = json.loads(Path("results/llm_clique_totalizing.json").read_text(encoding="utf-8"))
    ind = json.loads(Path("results/llm_clique_individuating.json").read_text(encoding="utf-8"))

    su = sde["summaries"]["utility_cliques"]
    sc = sde["summaries"]["complete_graph"]
    sn = sde["summaries"]["cliques_none"]
    st = sde["summaries"]["cliques_totalizing"]
    si = sde["summaries"]["cliques_individuating"]

    disp_tot = tot["observer_dispatches"][0]["totalizing_assessments"]
    tot_tags = "".join(
        f'<span class="tag"><strong>{html.escape(k)}:</strong> {html.escape(v["us_object_label"])}</span>'
        for k, v in disp_tot.items()
    )

    vic_tot = [a for a in tot["rounds"][5]["agents"] if a["name"] == "Victor Lindqvist"][0]
    vic_ind = [a for a in ind["rounds"][5]["agents"] if a["name"] == "Victor Lindqvist"][0]

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Cliques as Echo Chambers &amp; The Outside Observer (Le Tiers)</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    font-family: var(--font-sans, system-ui, -apple-system, sans-serif);
    color: var(--foreground);
    line-height: 1.45;
  }}
  .wrap {{ display: flex; flex-direction: column; gap: 16px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
    gap: 10px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 12px;
  }}
  .kpi-label {{ font-size: 10.5px; color: var(--muted-foreground); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-val {{ font-size: 20px; font-weight: 700; margin-top: 4px; }}
  .kpi-sub {{ font-size: 11px; color: var(--muted-foreground); margin-top: 2px; }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 16px;
  }}
  .panel h3 {{ margin: 0 0 4px 0; font-size: 14px; font-weight: 600; }}
  .panel .desc {{ margin: 0 0 12px 0; font-size: 12px; color: var(--muted-foreground); }}
  .three-col {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 10px;
  }}
  .two-col {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
    gap: 10px;
  }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }}
  .tag {{
    font-size: 11px; padding: 3px 8px; border-radius: 999px;
    background: var(--secondary); color: var(--secondary-foreground);
    border: 1px solid var(--border);
  }}
  .quote-card {{
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 12px;
  }}
  .quote-head {{ font-size: 12px; font-weight: 600; margin-bottom: 4px; }}
  .meta {{ font-size: 11px; color: var(--muted-foreground); font-family: var(--font-mono, monospace); margin-bottom: 6px; }}
  .inner {{ margin: 0; font-size: 12px; font-style: italic; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Complete Graph</div>
      <div class="kpi-val">{sc['echo_chamber_index']['mean']:.2f}</div>
      <div class="kpi-sub">Echo Index (p_out=1.0)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Isolated Cliques</div>
      <div class="kpi-val">{sn['echo_chamber_index']['mean']:.2f}</div>
      <div class="kpi-sub">11× echo chamber</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">+ Totalizing Look</div>
      <div class="kpi-val">{st['echo_chamber_index']['mean']:.2f}</div>
      <div class="kpi-sub">Δ = {st['delta_echo_chamber_index']['mean']:+.2f} · intra {st['intra_clique_dispersion']['mean']:.3f}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">+ Individuating</div>
      <div class="kpi-val">{si['echo_chamber_index']['mean']:.2f}</div>
      <div class="kpi-sub">Δ = {si['delta_echo_chamber_index']['mean']:+.2f} · gap {si['spectral_gap']['mean']:.3f}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">LLM Mass Negation</div>
      <div class="kpi-val">7 / 9</div>
      <div class="kpi-sub">Totalizing vs. 1/9 Indiv.</div>
    </div>
  </div>

  <div class="panel">
    <h3>1. Outside Observer Causal Effect Over Time (36 Agents, 3 Cliques)</h3>
    <p class="desc">All cliques start symmetrically near the origin. Cliques endogenously separate under local Le Regard; at t=200, a Totalizing Observer (Sartre's Nous-objet) causes defensive hardening and triples the Echo Chamber Index, while an Individuating Observer collapses it by 90%.</p>
    {_svg_observer_timeseries(sde["samples"])}
    <div class="three-col" style="margin-top:10px;">
      {_svg_clique_scatter(sde["samples"]["cliques_none"], "Cliques (No Observer)")}
      {_svg_clique_scatter(sde["samples"]["cliques_totalizing"], "Cliques + Totalizing Observer")}
      {_svg_clique_scatter(sde["samples"]["cliques_individuating"], "Cliques + Individuating Observer")}
    </div>
  </div>

  <div class="panel">
    <h3>2. Bridge-Density Phase Transition (p_out Sweep)</h3>
    <p class="desc">12 Monte Carlo runs per p_out (N=36, T=400). Even a small cross-clique bridge density (p_out ≈ 0.15–0.20) sharply dissolves echo chambers, while p_out ≤ 0.05 traps cliques in self-reinforcing polarization.</p>
    {_svg_bridge_sweep(sde["bridge_sweep"])}
  </div>

  <div class="panel">
    <h3>3. Live Hybrid LLM Cliques (Gemini Decisions + DeepSeek Dialogue &amp; Observer)</h3>
    <p class="desc">9 agents in 3 cliques over 6 rounds ($0.092 total). When DeepSeek's Totalizing Observer arrives at Round 4* with monolith Us-Object labels, 7 of 9 agents immediately flip from authentic to collective negation (vs. 1 of 9 under the Individuating Observer).</p>
    <div class="tags">{tot_tags}</div>
    {_svg_llm_negation_bars(tot["metrics_history"], ind["metrics_history"])}
    <div class="two-col" style="margin-top:10px;">
      <div class="quote-card">
        <div class="quote-head">Totalizing Observer → Victor Lindqvist (R6)</div>
        <div class="meta">stance: {vic_tot['stance']} · loyalty: {vic_tot['clique_loyalty']:.2f} · F: {vic_tot['friction']:.2f}</div>
        <p class="inner">“{html.escape(vic_tot['inner_monologue'])}”</p>
      </div>
      <div class="quote-card">
        <div class="quote-head">Individuating Observer → Victor Lindqvist (R6)</div>
        <div class="meta">stance: {vic_ind['stance']} · loyalty: {vic_ind['clique_loyalty']:.2f} · F: {vic_ind['friction']:.2f}</div>
        <p class="inner">“{html.escape(vic_ind['inner_monologue'])}”</p>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""
    out_path = Path("results/network_observer_report.html")
    out_path.write_text(doc, encoding="utf-8")
    print(f"Generated {out_path} ({len(doc)} bytes)")


if __name__ == "__main__":
    main()
