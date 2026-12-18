"""Generate a self-contained HTML visual research report for Le Regard."""

from __future__ import annotations

import html
import json
from pathlib import Path


def _svg_phase_transition(sweep: list[dict]) -> str:
    w, h = 660, 230
    pad_l, pad_r, pad_t, pad_b = 52, 52, 22, 38
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_x = max(r["look_weight"] for r in sweep) or 2.0

    def sx(x: float) -> float:
        return pad_l + (x / max_x) * pw

    def sy(y: float) -> float:
        return pad_t + (1.0 - max(0.0, min(1.0, y))) * ph

    lock_pts = " ".join(f"{sx(r['look_weight']):.1f},{sy(r['tail_lock_rate_mean']):.1f}" for r in sweep)
    gap_pts = " ".join(f"{sx(r['look_weight']):.1f},{sy(r['spectral_gap_mean']):.1f}" for r in sweep)
    strat_pts = " ".join(
        f"{sx(r['look_weight']):.1f},{sy(min(1.0, r['action_dispersion_mean'] / 1.2)):.1f}"
        for r in sweep
    )

    grid = []
    for tick in [0.0, 0.25, 0.5, 0.75, 1.0]:
        yy = sy(tick)
        grid.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" '
            f'stroke="var(--border)" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" '
            f'font-size="10" fill="var(--muted-foreground)">{tick:.2f}</text>'
        )

    xticks = []
    for r in sweep:
        xx = sx(r["look_weight"])
        xticks.append(
            f'<text x="{xx:.1f}" y="{h - 14}" text-anchor="middle" '
            f'font-size="10" fill="var(--muted-foreground)">{r["look_weight"]:.1f}</text>'
        )

    dots = []
    for r in sweep:
        xx = sx(r["look_weight"])
        dots.append(
            f'<circle cx="{xx:.1f}" cy="{sy(r["tail_lock_rate_mean"]):.1f}" r="3.5" fill="var(--chart-1)"/>'
        )
        dots.append(
            f'<circle cx="{xx:.1f}" cy="{sy(r["spectral_gap_mean"]):.1f}" r="3.5" fill="var(--chart-2)"/>'
        )
        dots.append(
            f'<circle cx="{xx:.1f}" cy="{sy(min(1.0, r["action_dispersion_mean"] / 1.2)):.1f}" r="3" fill="var(--chart-3)"/>'
        )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  {"".join(grid)}
  {"".join(xticks)}
  <polyline fill="none" stroke="var(--chart-1)" stroke-width="2.5" points="{lock_pts}"/>
  <polyline fill="none" stroke="var(--chart-2)" stroke-width="2.5" points="{gap_pts}"/>
  <polyline fill="none" stroke="var(--chart-3)" stroke-width="2" stroke-dasharray="5,3" points="{strat_pts}"/>
  {"".join(dots)}
  <text x="{pad_l + pw / 2:.1f}" y="{h - 1}" text-anchor="middle" font-size="11" fill="var(--muted-foreground)">Look Weight (β_look)</text>
  <g transform="translate({pad_l + 8}, 12)" font-size="10.5" fill="var(--foreground)">
    <rect x="0" y="-8" width="10" height="3" fill="var(--chart-1)"/><text x="14" y="-4">Role-Lock Rate</text>
    <rect x="115" y="-8" width="10" height="3" fill="var(--chart-2)"/><text x="129" y="-4">Spectral Gap (1−|λ₂|)</text>
    <rect x="260" y="-8" width="10" height="3" fill="var(--chart-3)"/><text x="274" y="-4">Stratification (scaled)</text>
  </g>
</svg>
"""


def _svg_phase_plane(sample: dict, title: str) -> str:
    w, h = 315, 250
    pad = 34
    size = min(w - 2 * pad, h - 2 * pad - 14)
    ox = (w - size) / 2
    oy = 26

    def px(x: float) -> float:
        return ox + ((x + 1.0) / 2.0) * size

    def py(y: float) -> float:
        return oy + ((1.0 - y) / 2.0) * size

    colors = [
        "var(--chart-1)",
        "var(--chart-2)",
        "var(--chart-3)",
        "var(--chart-4)",
        "var(--chart-5)",
        "var(--chart-6)",
    ]
    a = sample["a"][::3]
    paths = []
    endpoints = []
    n_ag = len(a[0])
    for i in range(n_ag):
        pts = " ".join(f"{px(step[i][0]):.1f},{py(step[i][1]):.1f}" for step in a)
        c = colors[i % len(colors)]
        paths.append(f'<polyline fill="none" stroke="{c}" stroke-width="1.3" stroke-opacity="0.72" points="{pts}"/>')
        ex, ey = px(a[-1][i][0]), py(a[-1][i][1])
        endpoints.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.2" fill="{c}" stroke="var(--background)" stroke-width="1.2"/>')

    mid_x, mid_y = px(0.0), py(0.0)
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <text x="{w/2:.1f}" y="15" text-anchor="middle" font-size="12" font-weight="600" fill="var(--foreground)">{html.escape(title)}</text>
  <rect x="{ox:.1f}" y="{oy:.1f}" width="{size:.1f}" height="{size:.1f}" fill="none" stroke="var(--border)" stroke-width="1"/>
  <line x1="{mid_x:.1f}" y1="{oy:.1f}" x2="{mid_x:.1f}" y2="{oy+size:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  <line x1="{ox:.1f}" y1="{mid_y:.1f}" x2="{ox+size:.1f}" y2="{mid_y:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>
  <text x="{ox+5:.1f}" y="{oy+12:.1f}" font-size="9" fill="var(--muted-foreground)">Conformist</text>
  <text x="{ox+size-5:.1f}" y="{oy+12:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">Visionary</text>
  <text x="{ox+5:.1f}" y="{oy+size-5:.1f}" font-size="9" fill="var(--muted-foreground)">Opportunist</text>
  <text x="{ox+size-5:.1f}" y="{oy+size-5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">Iconoclast</text>
  {"".join(paths)}
  {"".join(endpoints)}
  <text x="{w/2:.1f}" y="{h-4}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">Conformity (−1) ↔ Autonomy (+1)</text>
</svg>
"""


def _svg_transition_matrix(P: list[list[float]], roles: list[str], title: str) -> str:
    w, h = 315, 225
    ox, oy = 84, 34
    cell = 40
    cells = []
    short = ["Conf", "Oppo", "Vis", "Icon"]
    for i in range(4):
        cells.append(
            f'<text x="{ox - 8}" y="{oy + i*cell + 24}" text-anchor="end" font-size="10" fill="var(--muted-foreground)">{short[i]}</text>'
        )
        cells.append(
            f'<text x="{ox + i*cell + 20}" y="{oy - 8}" text-anchor="middle" font-size="10" fill="var(--muted-foreground)">{short[i]}</text>'
        )
        for j in range(4):
            val = P[i][j]
            alpha = 0.08 + 0.82 * val
            fill = "var(--chart-1)" if i == j else "var(--chart-2)"
            cells.append(
                f'<rect x="{ox + j*cell}" y="{oy + i*cell}" width="{cell-2}" height="{cell-2}" rx="4" '
                f'fill="{fill}" fill-opacity="{alpha:.2f}"/>'
            )
            txt_color = "var(--foreground)"
            cells.append(
                f'<text x="{ox + j*cell + 19}" y="{oy + i*cell + 24}" text-anchor="middle" '
                f'font-size="10.5" font-weight="{"700" if i==j else "400"}" fill="{txt_color}">{val:.2f}</text>'
            )
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <text x="{w/2:.1f}" y="15" text-anchor="middle" font-size="12" font-weight="600" fill="var(--foreground)">{html.escape(title)}</text>
  {"".join(cells)}
</svg>
"""


def _svg_shock_hysteresis(sample_util: dict, sample_reg: dict) -> str:
    w, h = 660, 210
    pad_l, pad_r, pad_t, pad_b = 50, 20, 24, 34
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    ts = sample_reg["t"]
    max_t = max(ts)

    def sx(t: float) -> float:
        return pad_l + (t / max_t) * pw

    def sy(y: float) -> float:
        # y in [-1, 1] (solidarity axis of target agents' mean action)
        return pad_t + ((1.0 - max(-1.0, min(1.0, y))) / 2.0) * ph

    u_pts = " ".join(f"{sx(t):.1f},{sy(v[1]):.1f}" for t, v in zip(sample_util["t"][::2], sample_util["target_a"][::2]))
    r_pts = " ".join(f"{sx(t):.1f},{sy(v[1]):.1f}" for t, v in zip(sample_reg["t"][::2], sample_reg["target_a"][::2]))
    l_pts = " ".join(f"{sx(t):.1f},{sy(v[1]):.1f}" for t, v in zip(sample_reg["t"][::2], sample_reg["target_L_bar"][::2]))

    sh_x1, sh_x2 = sx(150), sx(220)
    grid = []
    for tick in [-1.0, -0.5, 0.0, 0.5, 1.0]:
        yy = sy(tick)
        grid.append(
            f'<line x1="{pad_l}" y1="{yy:.1f}" x2="{w - pad_r}" y2="{yy:.1f}" '
            f'stroke="var(--border)" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        grid.append(
            f'<text x="{pad_l - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="10" fill="var(--muted-foreground)">{tick:+.1f}</text>'
        )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:{h}px;display:block;">
  <rect x="{sh_x1:.1f}" y="{pad_t}" width="{sh_x2 - sh_x1:.1f}" height="{ph}" fill="var(--destructive)" fill-opacity="0.14"/>
  <text x="{(sh_x1 + sh_x2)/2:.1f}" y="{pad_t + 12}" text-anchor="middle" font-size="9.5" font-weight="600" fill="var(--destructive)">Look Shock</text>
  {"".join(grid)}
  <polyline fill="none" stroke="var(--chart-2)" stroke-width="2" points="{u_pts}"/>
  <polyline fill="none" stroke="var(--chart-1)" stroke-width="2.4" points="{r_pts}"/>
  <polyline fill="none" stroke="var(--chart-4)" stroke-width="1.8" stroke-dasharray="4,3" points="{l_pts}"/>
  <text x="{pad_l + pw/2:.1f}" y="{h - 6}" text-anchor="middle" font-size="10.5" fill="var(--muted-foreground)">Simulation Step (t) — Target Agents' Solidarity Axis (y)</text>
  <g transform="translate({pad_l + 6}, 13)" font-size="10" fill="var(--foreground)">
    <rect x="0" y="-7" width="10" height="3" fill="var(--chart-2)"/><text x="14" y="-3">Utility Action (rebounds)</text>
    <rect x="165" y="-7" width="10" height="3" fill="var(--chart-1)"/><text x="179" y="-3">Le Regard Action (trapped)</text>
    <rect x="340" y="-7" width="10" height="3" fill="var(--chart-4)"/><text x="354" y="-3">Le Regard Perceived Look</text>
  </g>
</svg>
"""


def main() -> None:
    sde = json.loads(Path("results/sde_results.json").read_text(encoding="utf-8"))
    llm_reg = json.loads(Path("results/llm_hybrid_gemini_deepseek.json").read_text(encoding="utf-8"))

    su = sde["summaries"]["utility"]
    sr = sde["summaries"]["le_regard"]
    sus = sde["summaries"]["utility_shock"]
    srs = sde["summaries"]["le_regard_shock"]

    # Pull Mira Vance's key rounds from LLM Le Regard run
    mira_cards = []
    for r_idx in (3, 4, 7):
        rd = llm_reg["rounds"][r_idx]
        ag = [a for a in rd["agents"] if a["name"] == "Mira Vance"][0]
        tags_html = "".join(
            f'<span class="tag">{html.escape(t)}</span>' for t in ag["peer_tags"][-4:]
        )
        badge = "SHOCK ROUND" if rd["round_index"] == 4 else f"Round {rd['round_index']}"
        mira_cards.append(
            f"""
            <div class="quote-card">
              <div class="quote-head">
                <strong>{badge}</strong>
                <span class="meta">F = {ag['friction']:.2f} · Self-label: <code>{ag['stance']}</code> · Action: ({ag['action'][0]:+.2f}, {ag['action'][1]:+.2f})</span>
              </div>
              <div class="tags">{tags_html}</div>
              <p class="inner">“{html.escape(ag['inner_monologue'])}”</p>
            </div>
            """
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Le Regard as a Non-Markovian Trap — Experimental Results</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: var(--font-sans, system-ui, -apple-system, sans-serif);
    color: var(--foreground);
    line-height: 1.45;
  }}
  .wrap {{
    display: flex;
    flex-direction: column;
    gap: 16px;
  }}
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
  .kpi-label {{
    font-size: 11px;
    color: var(--muted-foreground);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .kpi-val {{
    font-size: 20px;
    font-weight: 700;
    margin-top: 4px;
    color: var(--foreground);
  }}
  .kpi-sub {{
    font-size: 11px;
    color: var(--muted-foreground);
    margin-top: 2px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 16px;
  }}
  .panel h3 {{
    margin: 0 0 4px 0;
    font-size: 14px;
    font-weight: 600;
  }}
  .panel .desc {{
    margin: 0 0 12px 0;
    font-size: 12px;
    color: var(--muted-foreground);
  }}
  .two-col {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
    gap: 12px;
  }}
  .quote-card {{
    border: 1px solid var(--border);
    border-radius: var(--radius, 8px);
    padding: 12px;
    margin-top: 8px;
  }}
  .quote-head {{
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px;
    font-size: 12px;
    margin-bottom: 6px;
  }}
  .meta {{ color: var(--muted-foreground); font-family: var(--font-mono, monospace); font-size: 11px; }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }}
  .tag {{
    font-size: 10.5px;
    padding: 2px 7px;
    border-radius: 999px;
    background: var(--secondary);
    color: var(--secondary-foreground);
    border: 1px solid var(--border);
  }}
  .inner {{
    margin: 0;
    font-size: 12.5px;
    font-style: italic;
    color: var(--foreground);
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-label">Role-Lock Rate</div>
      <div class="kpi-val">{sr['tail_lock_rate']['mean']*100:.1f}%</div>
      <div class="kpi-sub">Utility: {su['tail_lock_rate']['mean']*100:.1f}%</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Spectral Gap</div>
      <div class="kpi-val">{sr['spectral_gap']['mean']:.3f}</div>
      <div class="kpi-sub">Utility: {su['spectral_gap']['mean']:.3f} (5.9× faster)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Stratification</div>
      <div class="kpi-val">{sr['action_dispersion']['mean']:.2f}</div>
      <div class="kpi-sub">Utility: {su['action_dispersion']['mean']:.2f} (14.9× lower)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Non-Markovianity</div>
      <div class="kpi-val">{sr['excess_bits_per_step']['mean']:.3f} b</div>
      <div class="kpi-sub">Utility: {su['excess_bits_per_step']['mean']:.3f} b (9.3×)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Shock Hysteresis</div>
      <div class="kpi-val">{srs['role_l1_distance']['mean']:.2f}</div>
      <div class="kpi-sub">Utility: {sus['role_l1_distance']['mean']:.2f} (9.4× scar)</div>
    </div>
  </div>

  <div class="panel">
    <h3>1. Phase Transition into Role-Lock as Look Intensity (β_look) Increases</h3>
    <p class="desc">15 Monte Carlo runs per β_look (N=12, T=400). As peer objectification crosses β_look ≈ 0.4–0.6, the spectral gap collapses and agents freeze into absorbing social roles.</p>
    {_svg_phase_transition(sde["phase_sweep"])}
  </div>

  <div class="panel">
    <h3>2. 2D Identity Phase Plane &amp; Empirical Markov Transition Matrices</h3>
    <p class="desc">Under pure Utility (left), Brownian trajectories mix ergodically around the interior cooperative Nash equilibrium. Under Le Regard (right), trajectories stratify into sticky corner attractors with heavy diagonal self-transitions.</p>
    <div class="two-col">
      {_svg_phase_plane(sde["samples"]["utility"], "Utility Baseline (Ergodic Mixing)")}
      {_svg_phase_plane(sde["samples"]["le_regard"], "Le Regard (Role-Lock & Stratification)")}
    </div>
    <div class="two-col" style="margin-top:8px;">
      {_svg_transition_matrix(sde["transition_matrices"]["utility"], sde["role_names"], "Empirical Markov P — Utility")}
      {_svg_transition_matrix(sde["transition_matrices"]["le_regard"], sde["role_names"], "Empirical Markov P — Le Regard")}
    </div>
  </div>

  <div class="panel">
    <h3>3. Look Stigma Shock &amp; Permanent Hysteresis</h3>
    <p class="desc">A temporary Look Stigma Shock is applied during steps 150–220 and then removed. Utility agents rebound cleanly (L1 = {sus['role_l1_distance']['mean']:.2f}); Le Regard agents remain permanently scarred by peers' sticky objectification (L1 = {srs['role_l1_distance']['mean']:.2f}).</p>
    {_svg_shock_hysteresis(sde["samples"]["utility_shock"], sde["samples"]["le_regard_shock"])}
  </div>

  <div class="panel">
    <h3>4. Live Hybrid LLM Commons Council (Gemini Decision + DeepSeek Dialogue)</h3>
    <p class="desc">6-agent hybrid simulation (8 rounds, $0.029 total: Gemini 3.5 Flash Lite decisions + DeepSeek dialogue &amp; peer objectification). After a Round 4 audit pins "corrupt gatekeeper" onto Mira Vance, friction spikes to 1.25, triggering a Round 5 Sartrean negation response—yet peers keep objectifying her as a "gatekeeper" / "bylaw literalist" through Round 8.</p>
    {"".join(mira_cards)}
  </div>
</div>
</body>
</html>
"""
    out_path = Path("results/le_regard_report.html")
    out_path.write_text(doc, encoding="utf-8")
    print(f"Generated {out_path} ({len(doc)} bytes)")


if __name__ == "__main__":
    main()
