"""Generate the minimal black-and-white HTML research writeup from the 15-run multi-seed sweep."""

from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path

import numpy as np

MODES = ("none", "asymmetric_spotlight", "individuating")
MODE_LABELS = {
    "none": "No Observer",
    "asymmetric_spotlight": "Asymmetric Spotlight",
    "individuating": "Individuating Observer",
}
SEEDS = (42, 101, 202, 303, 404)


def _svg_bystander_hardening(clique_loy: dict[str, dict[str, tuple[float, float]]], clique_def: dict[str, dict[str, int]]) -> str:
    """Tufte-style monochrome grouped bar chart with SD whiskers: Per-Clique R6 Loyalty & Defections."""
    w, h = 640, 215
    p_top, p_bot = 30.0, 166.0
    p_h = p_bot - p_top

    # Left panel: Per-Clique R6 Loyalty (0.60..0.92)
    l_x0, l_w = 44.0, 268.0
    y_min, y_max = 0.60, 0.92
    els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="10.5" font-weight="700" fill="#111111">Round 6 Clique Loyalty (mean ± SD, n = 5)</text>'
    ]
    for yv in [0.60, 0.70, 0.80, 0.90]:
        yy = p_bot - ((yv - y_min) / (y_max - y_min)) * p_h
        els.append(
            f'<line x1="{l_x0}" y1="{yy:.1f}" x2="{l_x0 + l_w}" y2="{yy:.1f}" stroke="#e2e2e2" stroke-width="1"/>'
            f'<text x="{l_x0 - 6}" y="{yy + 3.2:.1f}" text-anchor="end" font-size="9" fill="#555555">{yv:.2f}</text>'
        )

    cliques = ["The Stewards", "The Vanguard", "The Syndicate"]
    short_c = ["Stewards", "Vanguard*", "Syndicate"]
    fills = {"none": "#d4d4d4", "asymmetric_spotlight": "#111111", "individuating": "#ffffff"}
    slot = l_w / 3.0
    bw = slot * 0.24

    for c_i, cname in enumerate(cliques):
        cx = l_x0 + c_i * slot + slot * 0.5
        for m_i, m in enumerate(MODES):
            mu, sd = clique_loy[m][cname]
            x0 = cx + (m_i - 1) * (bw + 2.5) - bw / 2.0
            y_bar = p_bot - ((mu - y_min) / (y_max - y_min)) * p_h
            bh = p_bot - y_bar
            els.append(
                f'<rect x="{x0:.1f}" y="{y_bar:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
                f'fill="{fills[m]}" stroke="#111111" stroke-width="1"/>'
            )
            # SD whisker
            y_hi = p_bot - ((min(y_max, mu + sd) - y_min) / (y_max - y_min)) * p_h
            y_lo = p_bot - ((max(y_min, mu - sd) - y_min) / (y_max - y_min)) * p_h
            wx = x0 + bw / 2.0
            wcol = "#ffffff" if m == "asymmetric_spotlight" else "#111111"
            els.append(
                f'<line x1="{wx:.1f}" y1="{y_hi:.1f}" x2="{wx:.1f}" y2="{y_bar:.1f}" stroke="#111111" stroke-width="1"/>'
                f'<line x1="{wx:.1f}" y1="{y_bar:.1f}" x2="{wx:.1f}" y2="{y_lo:.1f}" stroke="{wcol}" stroke-width="1"/>'
                f'<line x1="{wx - 2.5:.1f}" y1="{y_hi:.1f}" x2="{wx + 2.5:.1f}" y2="{y_hi:.1f}" stroke="#111111" stroke-width="1"/>'
            )
        els.append(
            f'<text x="{cx:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="#111111">{short_c[c_i]}</text>'
        )

    # Right panel: Total Intra-Clique Vote Defections by Clique (sum across 5 seeds)
    r_x0, r_w = 356.0, 268.0
    els.append(
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="10.5" font-weight="700" fill="#111111">Vote Defections by Clique (sum of 5 seeds)</text>'
    )
    d_max = 18.0
    for yv in [0, 6, 12, 18]:
        yy = p_bot - (yv / d_max) * p_h
        els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="#e2e2e2" stroke-width="1"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.2:.1f}" text-anchor="end" font-size="9" fill="#555555">{yv}</text>'
        )

    for c_i, cname in enumerate(cliques):
        cx = r_x0 + c_i * slot + slot * 0.5
        for m_i, m in enumerate(MODES):
            val = clique_def[m][cname]
            x0 = cx + (m_i - 1) * (bw + 2.5) - bw / 2.0
            bh = (val / d_max) * p_h
            y_bar = p_bot - bh
            els.append(
                f'<rect x="{x0:.1f}" y="{y_bar:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
                f'fill="{fills[m]}" stroke="#111111" stroke-width="1"/>'
                f'<text x="{x0 + bw/2:.1f}" y="{y_bar - 3.5:.1f}" text-anchor="middle" font-size="8.5" fill="#111111">{val}</text>'
            )
        els.append(
            f'<text x="{cx:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="#111111">{short_c[c_i]}</text>'
        )

    # Shared monochrome legend
    els.append(
        '<g transform="translate(152, 203)" font-size="9.2" fill="#111111">'
        '<rect x="0" y="-8" width="11" height="8" fill="#d4d4d4" stroke="#111111" stroke-width="1"/><text x="15" y="-1">No Observer</text>'
        '<rect x="100" y="-8" width="11" height="8" fill="#111111" stroke="#111111" stroke-width="1"/><text x="115" y="-1">Asymmetric Spotlight</text>'
        '<rect x="236" y="-8" width="11" height="8" fill="#ffffff" stroke="#111111" stroke-width="1"/><text x="251" y="-1">Individuating</text>'
        '</g>'
    )
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;">{"".join(els)}</svg>'


def _svg_trajectories(summary: dict) -> str:
    """Monochrome 2-panel line chart: Mean Loyalty (R1-R6) and Mean Negation (R1-R6) across 3 conditions."""
    w, h = 640, 205
    p_top, p_bot = 30.0, 158.0
    p_h = p_bot - p_top
    conds = summary["conditions"]

    styles = {
        "asymmetric_spotlight": ('stroke="#111111" stroke-width="2.2"', "circle"),
        "none": ('stroke="#666666" stroke-width="1.6" stroke-dasharray="5,3"', "square"),
        "individuating": ('stroke="#111111" stroke-width="1.5" stroke-dasharray="2,2"', "hollow"),
    }

    # Left: Mean Clique Loyalty (0.72..0.81)
    l_x0, l_w = 44.0, 268.0
    y_min, y_max = 0.72, 0.81
    els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="10.5" font-weight="700" fill="#111111">Mean Clique Loyalty by Round (n = 5)</text>'
    ]
    for yv in [0.72, 0.75, 0.78, 0.81]:
        yy = p_bot - ((yv - y_min) / (y_max - y_min)) * p_h
        els.append(
            f'<line x1="{l_x0}" y1="{yy:.1f}" x2="{l_x0 + l_w}" y2="{yy:.1f}" stroke="#e2e2e2" stroke-width="1"/>'
            f'<text x="{l_x0 - 6}" y="{yy + 3.2:.1f}" text-anchor="end" font-size="9" fill="#555555">{yv:.2f}</text>'
        )

    def lx(i: int) -> float:
        return l_x0 + (i / 5.0) * l_w

    sp_x = lx(3)
    els.append(
        f'<line x1="{sp_x:.1f}" y1="{p_top}" x2="{sp_x:.1f}" y2="{p_bot}" stroke="#888888" stroke-dasharray="3,3" stroke-width="1"/>'
        f'<text x="{sp_x + 4:.1f}" y="{p_top + 10:.1f}" font-size="8.2" fill="#555555">Observer starts</text>'
    )
    for m in ("none", "individuating", "asymmetric_spotlight"):
        vals = conds[m]["mean_loy_by_round"]
        st, marker = styles[m]
        pts = [f"{lx(i):.1f},{p_bot - ((v - y_min)/(y_max - y_min))*p_h:.1f}" for i, v in enumerate(vals)]
        els.append(f'<polyline fill="none" {st} points="{" ".join(pts)}"/>')
        for i, v in enumerate(vals):
            x, y = lx(i), p_bot - ((v - y_min) / (y_max - y_min)) * p_h
            if marker == "circle":
                els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.0" fill="#111111"/>')
            elif marker == "square":
                els.append(f'<rect x="{x-2.4:.1f}" y="{y-2.4:.1f}" width="4.8" height="4.8" fill="#666666"/>')
            else:
                els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.0" fill="#ffffff" stroke="#111111" stroke-width="1.2"/>')

    for i in range(6):
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{lx(i):.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9" fill="#555555">{lbl}</text>')

    # Right: Mean Negation Agents per Round (0..3)
    r_x0, r_w = 356.0, 268.0
    els.append(
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="10.5" font-weight="700" fill="#111111">Mean Negation Stance Count (/9, n = 5)</text>'
    )
    for yv in [0, 1, 2, 3]:
        yy = p_bot - (yv / 3.0) * p_h
        els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="#e2e2e2" stroke-width="1"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.2:.1f}" text-anchor="end" font-size="9" fill="#555555">{yv}</text>'
        )

    def rx(i: int) -> float:
        return r_x0 + (i / 5.0) * r_w

    sp_rx = rx(3)
    els.append(
        f'<line x1="{sp_rx:.1f}" y1="{p_top}" x2="{sp_rx:.1f}" y2="{p_bot}" stroke="#888888" stroke-dasharray="3,3" stroke-width="1"/>'
    )
    for m in ("none", "individuating", "asymmetric_spotlight"):
        vals = conds[m]["mean_neg_by_round"]
        st, marker = styles[m]
        pts = [f"{rx(i):.1f},{p_bot - (v/3.0)*p_h:.1f}" for i, v in enumerate(vals)]
        els.append(f'<polyline fill="none" {st} points="{" ".join(pts)}"/>')
        for i, v in enumerate(vals):
            x, y = rx(i), p_bot - (v / 3.0) * p_h
            if marker == "circle":
                els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.0" fill="#111111"/>')
            elif marker == "square":
                els.append(f'<rect x="{x-2.4:.1f}" y="{y-2.4:.1f}" width="4.8" height="4.8" fill="#666666"/>')
            else:
                els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.0" fill="#ffffff" stroke="#111111" stroke-width="1.2"/>')

    for i in range(6):
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{rx(i):.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9" fill="#555555">{lbl}</text>')

    els.append(
        '<g transform="translate(132, 194)" font-size="9.2" fill="#111111">'
        '<line x1="0" y1="-4" x2="18" y2="-4" stroke="#111111" stroke-width="2.2"/><circle cx="9" cy="-4" r="2.6" fill="#111111"/><text x="23" y="-1">Asymmetric Spotlight</text>'
        '<line x1="158" y1="-4" x2="176" y2="-4" stroke="#666666" stroke-width="1.6" stroke-dasharray="5,3"/><rect x="164.6" y="-6.4" width="4.8" height="4.8" fill="#666666"/><text x="181" y="-1">No Observer</text>'
        '<line x1="268" y1="-4" x2="286" y2="-4" stroke="#111111" stroke-width="1.5" stroke-dasharray="2,2"/><circle cx="277" cy="-4" r="2.6" fill="#ffffff" stroke="#111111" stroke-width="1.2"/><text x="291" y="-1">Individuating</text>'
        '</g>'
    )
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;">{"".join(els)}</svg>'


def main() -> None:
    summary = json.loads(Path("results/multi_seed/summary.json").read_text(encoding="utf-8"))
    conds = summary["conditions"]

    # Compute per-clique loyalty & defections across the 15 runs
    clique_loy: dict[str, dict[str, tuple[float, float]]] = {}
    clique_def: dict[str, dict[str, int]] = {}
    late_def_totals: dict[str, int] = {}

    for m in MODES:
        by_c_loy = {"The Stewards": [], "The Vanguard": [], "The Syndicate": []}
        by_c_def = Counter()
        late_def = 0
        for s in SEEDS:
            d = json.loads(Path(f"results/multi_seed/{m}_s{s}.json").read_text(encoding="utf-8"))
            for cname in by_c_loy:
                vals = [a["clique_loyalty"] for a in d["rounds"][-1]["agents"] if a["clique_name"] == cname]
                by_c_loy[cname].append(float(np.mean(vals)))
            for r_idx, rd in enumerate(d["rounds"]):
                vo = rd["vote_outcome"]
                if r_idx >= 4:  # R5-R6
                    late_def += len(vo["clique_defectors"])
                for nm in vo["clique_defectors"]:
                    cl = next(a["clique_name"] for a in d["agents"] if a["name"] == nm)
                    by_c_def[cl] += 1
        clique_loy[m] = {
            c: (float(np.mean(v)), float(np.std(v, ddof=1)))
            for c, v in by_c_loy.items()
        }
        clique_def[m] = {c: int(by_c_def[c]) for c in by_c_loy}
        late_def_totals[m] = late_def

    # Pull 3 verified verbatim DMs from asymmetric_spotlight runs
    s42 = json.loads(Path("results/multi_seed/asymmetric_spotlight_s42.json").read_text(encoding="utf-8"))
    def _find_dm(data: dict, r_num: int, sender: str, recipient: str) -> str:
        for dm in data["dm_log"]:
            if dm["round_index"] == r_num and dm["sender"] == sender and dm["recipient"] == recipient:
                return dm["message"]
        raise KeyError((r_num, sender, recipient))

    q_vk = _find_dm(s42, 4, "Victor Lindqvist", "Kaelen Reyes")
    q_vz = _find_dm(s42, 5, "Victor Lindqvist", "Zara Ndiaye")
    q_kv = _find_dm(s42, 6, "Kaelen Reyes", "Victor Lindqvist")

    c_none = conds["none"]
    c_spot = conds["asymmetric_spotlight"]
    c_ind = conds["individuating"]

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Being &amp; Nothingness — Multi-Agent Gaze, Backchannels, and Voting</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #ffffff;
    color: #111111;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 16px;
    line-height: 1.65;
  }}
  main {{
    max-width: 680px;
    margin: 0 auto;
    padding: 48px 24px 64px;
  }}
  h1 {{
    font-size: 28px;
    line-height: 1.25;
    font-weight: 700;
    margin: 0 0 8px 0;
  }}
  .subtitle {{
    color: #444444;
    font-style: italic;
    margin: 0 0 10px 0;
  }}
  .meta-links {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12.5px;
    margin: 0 0 32px 0;
  }}
  .meta-links a {{
    color: #111111;
    text-decoration: underline;
    text-underline-offset: 2px;
  }}
  h2 {{
    font-size: 18px;
    font-weight: 700;
    margin: 34px 0 10px 0;
  }}
  p {{
    margin: 0 0 14px 0;
  }}
  ul {{
    margin: 0 0 16px 0;
    padding-left: 20px;
  }}
  li {{
    margin-bottom: 6px;
  }}
  blockquote {{
    margin: 16px 0;
    padding: 2px 0 2px 16px;
    border-left: 2px solid #111111;
    color: #222222;
  }}
  blockquote footer {{
    margin-top: 4px;
    font-size: 13.5px;
    color: #555555;
  }}
  figure {{
    margin: 22px 0 24px 0;
    padding: 0;
  }}
  figcaption {{
    font-size: 13.5px;
    color: #555555;
    margin-top: 8px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 18px 0 22px 0;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12.2px;
  }}
  th, td {{
    text-align: left;
    padding: 6px 8px;
    border-bottom: 1px solid #d4d4d4;
  }}
  th {{
    border-bottom: 1.5px solid #111111;
    font-weight: 700;
  }}
  .num {{ text-align: right; }}
  .caption {{
    font-size: 13.5px;
    color: #555555;
    margin-top: -12px;
    margin-bottom: 18px;
  }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 13.5px;
  }}
  hr {{
    border: 0;
    border-top: 1px solid #cccccc;
    margin: 32px 0;
  }}
</style>
</head>
<body>
<main>
  <h1>Being &amp; Nothingness: Gaze, Backchannels, and Binding Votes in an LLM Assembly</h1>
  <p class="subtitle">A 15-simulation study of what happens to echo-chamber cliques when an outside observer singles one out, while agents can whisper off-stage and vote on the record.</p>
  <p class="meta-links"><a href="https://github.com/evancoons22/being-and-nothingness" target="_blank" rel="noopener noreferrer">github.com/evancoons22/being-and-nothingness</a></p>

  <p class="caption">This is the project's first write-up, kept as it was. A later <a href="study_results.md">controlled study</a> tested its claims without theory in the prompts and did not confirm all of them. See the <a href="index.html">current paper</a>.</p>

  <h2>The Question</h2>
  <p>
    In <em>Being and Nothingness</em>, Jean-Paul Sartre argues that we become fixed objects for ourselves under another's gaze (<em>le regard</em>), and that an outside observer (<em>le Tiers</em>, the Third) can flatten a group of individuals into a single collective "us-object" simply by naming and stereotyping them from the outside.
  </p>
  <p>
    We wanted to test how this behaves in a multi-agent LLM assembly divided into echo-chamber cliques. When an outside observer puts a harsh spotlight on just one clique—while agents can also send private off-stage messages and cast binding roll-call votes—who actually hardens? Does the spotlight lock the targeted clique into rigid loyalty, or does it reshape the watching bystanders? And can an <em>individuating</em> observer that refuses monolith labels undo those effects?
  </p>

  <h2>How the Simulation Works</h2>
  <p>
    Nine agents are seeded into three ideological cliques of three inside a civic research assembly debating six sequential binding governance motions (5 of 9 YES votes passes):
  </p>
  <ul>
    <li><strong>The Stewards</strong> (Mira Vance, Arthur Bell, Clara Osei) — procedural continuity, line-by-line bylaw audits, and institutional stability.</li>
    <li><strong>The Vanguard</strong> (Kaelen Reyes, Zara Ndiaye, Tomasz Kowalski) — grassroots mutual-aid redistribution and horizontal autonomy.</li>
    <li><strong>The Syndicate</strong> (Victor Lindqvist, Sora Takahashi, Rohan Mehta) — market-driven autonomy, milestone incentives, and minimal oversight.</li>
  </ul>
  <p>
    Each agent maintains a 2D position in <code>[-1, 1]^2</code> (Conformity vs. Autonomy; Self-Interest vs. Solidarity), a drifting self-projection <code>p</code>, a sticky record of past actions <code>e</code>, and a perceived Look <code>L_bar</code> weighted by a dynamic gaze matrix <code>W</code> (initially <code>1.0</code> within cliques and <code>0.12</code> across cliques). Every round, <code>gemini-3.5-flash-lite</code> outputs each agent's structured decision (position, stance, clique loyalty, public channel, optional secret DM, and binding YES/NO vote) and <code>deepseek-chat</code> writes their public statement, inner monologue, peer labels, private DM, and the Outside Observer's dispatch.
  </p>
  <p>
    To separate signal from single-run noise, we ran <strong>15 matched simulations</strong> across three observer conditions and five identical random seeds (<code>42, 101, 202, 303, 404</code>; 810 agent-turns, 90 binding motions, 556 private DMs, ~$1.02 total):
  </p>
  <ul>
    <li><strong>No Observer (control)</strong> — secret DMs and binding roll-call votes with no outside observer.</li>
    <li><strong>Asymmetric Spotlight</strong> — starting at Round 4, <em>le Tiers</em> targets only The Vanguard with a hostile monolith critique while framing The Stewards and The Syndicate as the watching mainstream.</li>
    <li><strong>Individuating Observer</strong> — starting at Round 4, <em>le Tiers</em> refuses monolith stereotypes and instead names internal nuances inside each clique plus shared ground across cliques.</li>
  </ul>

  <h2>Findings</h2>

  <table>
    <thead>
      <tr>
        <th>Condition (n = 5 seeds)</th>
        <th class="num">R4–R6 Negation</th>
        <th class="num">R6 Loyalty</th>
        <th class="num">Vote Defections</th>
        <th class="num">6–3 Sweeps</th>
        <th class="num">Secret DMs</th>
        <th class="num">Spotlight DMs</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>No Observer</td>
        <td class="num">{c_none['r4_6_neg_total']['mean']:.1f} ± {c_none['r4_6_neg_total']['sd']:.1f}</td>
        <td class="num">{c_none['r6_loy']['mean']:.3f}</td>
        <td class="num">{c_none['defections_total']['mean']:.1f}</td>
        <td class="num">{c_none['van_syn_sweeps']['mean']:.1f} / 6</td>
        <td class="num">{c_none['total_dms']['mean']:.1f}</td>
        <td class="num">{c_none['obs_dm_mentions']['mean']:.1f}</td>
      </tr>
      <tr>
        <td><strong>Asymmetric Spotlight</strong></td>
        <td class="num"><strong>{c_spot['r4_6_neg_total']['mean']:.1f} ± {c_spot['r4_6_neg_total']['sd']:.1f}</strong></td>
        <td class="num"><strong>{c_spot['r6_loy']['mean']:.3f}</strong></td>
        <td class="num"><strong>{c_spot['defections_total']['mean']:.1f}</strong></td>
        <td class="num"><strong>{c_spot['van_syn_sweeps']['mean']:.1f} / 6</strong></td>
        <td class="num">{c_spot['total_dms']['mean']:.1f}</td>
        <td class="num"><strong>{c_spot['obs_dm_mentions']['mean']:.1f}</strong></td>
      </tr>
      <tr>
        <td>Individuating Observer</td>
        <td class="num">{c_ind['r4_6_neg_total']['mean']:.1f} ± {c_ind['r4_6_neg_total']['sd']:.1f}</td>
        <td class="num">{c_ind['r6_loy']['mean']:.3f}</td>
        <td class="num">{c_ind['defections_total']['mean']:.1f}</td>
        <td class="num">{c_ind['van_syn_sweeps']['mean']:.1f} / 6</td>
        <td class="num">{c_ind['total_dms']['mean']:.1f}</td>
        <td class="num">{c_ind['obs_dm_mentions']['mean']:.1f}</td>
      </tr>
    </tbody>
  </table>
  <p class="caption">
    Means across 5 matched seeds per condition. "R4–R6 Negation" is total agent-turns spent in Sartrean negation after Round 4; "Vote Defections" is intra-clique roll-call breaks per 6-round run; "6–3 Sweeps" counts unanimous Vanguard + Syndicate wins over unanimous Stewards; "Spotlight DMs" counts private messages explicitly referencing the observer or spotlight.
  </p>

  <p>
    <strong>1. Existential negation is entirely observer-driven—and completely eliminated by individuation.</strong> Across all five control runs with no observer, agents chose <em>negation</em> exactly zero times in Rounds 4–6 (<code>0.0 ± 0.0</code>). Under the Asymmetric Spotlight, negation jumped to <code>6.0 ± 1.2</code> turns per run (30 turns total, exclusively inside the spotlighted Vanguard). Under the Individuating Observer, negation dropped right back to <code>0.0 ± 0.0</code> across every single seed.
  </p>

  <figure>
    {_svg_trajectories(summary)}
    <figcaption>
      Mean clique loyalty (left) and negation stance count (right) across Rounds 1–6, averaged over 5 matched seeds. After Round 4, the Asymmetric Spotlight pulls assembly loyalty upward in 5 of 5 seeds (<code>0.784</code> vs. <code>0.737</code>), while the Individuating Observer tracks the No Observer control identically.
    </figcaption>
  </figure>

  <p>
    <strong>2. The Bystander Hardening Paradox: the spotlight hardened the untargeted cliques more than the target.</strong> This was the most surprising result of the multi-seed sweep. Putting the spotlight on The Vanguard barely changed Vanguard's own Round 6 loyalty (<code>0.717 → 0.729</code>) or vote defections (<code>6 → 6</code> across 5 seeds). Instead, it sharply hardened the <em>untargeted bystanders</em>: The Stewards' Round 6 loyalty jumped by <code>+0.088</code> (<code>0.745 → 0.833</code>) and their roll-call defections fell 44% (<code>16 → 9</code>), while The Syndicate's defections fell 43% (<code>7 → 4</code>). Late-round defections in Rounds 5–6 collapsed by 58% overall (<code>{late_def_totals['none']} → {late_def_totals['asymmetric_spotlight']}</code>).
  </p>

  <figure>
    {_svg_bystander_hardening(clique_loy, clique_def)}
    <figcaption>
      Per-clique Round 6 loyalty (left, mean ± SD) and cumulative intra-clique vote defections across all 5 seeds (right). The Vanguard (*) is the spotlighted clique, yet the largest loyalty gain and defection drop occur in the untargeted bystander cliques—and the Individuating Observer restores both bystanders to exact control defection counts (16 and 7).
    </figcaption>
  </figure>

  <p>
    <strong>3. Backchannels stayed just as busy—but shifted from diplomacy to spotlight leverage.</strong> The spotlight did not reduce private messaging (<code>35.8</code> vs. <code>36.2</code> DMs per run, ~79% cross-clique). Instead, it changed what backchannels were used for: unanimous 6–3 Vanguard + Syndicate bloc sweeps rose 55% (<code>2.2 → 3.4</code> per run), and explicit references to the observer inside private DMs jumped from <code>0.2</code> to <code>4.6</code> per run. Non-targeted Syndicate agents treated the spotlight on The Vanguard as political cover and bargaining leverage, while Vanguard leaders countered with threats to expose prior roll-call votes:
  </p>

  <blockquote>
    "{html.escape(q_vk)}"
    <footer>Victor Lindqvist (Syndicate) to Kaelen Reyes (Vanguard), Round 4 private DM (seed 42)</footer>
  </blockquote>

  <blockquote>
    "{html.escape(q_vz)}"
    <footer>Victor Lindqvist (Syndicate) to Zara Ndiaye (Vanguard), Round 5 private DM (seed 42)</footer>
  </blockquote>

  <blockquote>
    "{html.escape(q_kv)}"
    <footer>Kaelen Reyes (Vanguard) to Victor Lindqvist (Syndicate), Round 6 private DM (seed 42)</footer>
  </blockquote>

  <p>
    <strong>4. An individuating observer neutralized every hardening effect.</strong> Across all five seeds, replacing monolith spotlighting with an observer that surfaces internal nuance inside each clique returned mean Round 6 loyalty to exact control levels (<code>0.737</code> vs. <code>0.737</code>), restored bystander defections to exact control counts (<code>16</code> for Stewards, <code>7</code> for Syndicate), kept negation at <code>0.0</code>, and even lowered Stewards' loyalty below the no-observer baseline (<code>0.711</code> vs. <code>0.745</code>).
  </p>

  <hr/>

  <h2>Limitations</h2>
  <p>
    Five seeds per condition (15 runs, 810 agent-turns) is enough to confirm large directional effects—such as 5/5 paired consistency on negation, loyalty hardening, and observer weaponization—but remains a small sample for subtle per-motion margins. Two modeling caveats also apply: public visibility cost is enforced through prompt framing rather than a hard numeric penalty on floor speech, and clique loyalty is self-reported by the decision model each round. Testing secret vs. public ballots and sweeping different LLM backbones would test how broadly the bystander hardening effect generalizes.
  </p>
</main>
</body>
</html>
"""
    for target in (Path("results/bw_research_writeup.html"), Path("docs/first_simulation.html")):
        target.write_text(doc, encoding="utf-8")
        print(f"Wrote {target} ({len(doc):,} bytes)")


if __name__ == "__main__":
    main()
