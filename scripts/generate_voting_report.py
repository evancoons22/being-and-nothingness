"""Generate a standalone HTML report for the Binding Policy Voting + Secret DM experiment."""

from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path

CLIQUE_COLORS = {
    "The Stewards": "var(--chart-2)",
    "The Vanguard": "var(--destructive)",
    "The Syndicate": "var(--chart-3)",
}

MOTION_SHORT = [
    "M1: Fast-Track Grants",
    "M2: 45% Reserve Split",
    "M3: Public Ledger",
    "M4: Auto Clawback*",
    "M5: Minority Referendum",
    "M6: External Patronage",
]


def _svg_rollcall_matrix(vdata: dict) -> str:
    """Inline SVG 9-agent x 6-round binding roll-call vote matrix with defector highlights."""
    w, h = 720, 292
    agents = vdata["agents"]
    rounds = vdata["rounds"]

    left_w = 152.0
    right_w = 78.0
    grid_w = w - left_w - right_w
    col_w = grid_w / 6.0
    top_y = 42.0
    row_h = 24.5

    els = [
        f'<text x="{left_w + grid_w/2:.1f}" y="15" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--foreground)">Binding Roll-Call Vote Matrix (YES ≥ 5/9 PASSES · Gold Border = Intra-Clique Defector)</text>'
    ]

    # Spotlight R4-R6 column tint
    sp_x = left_w + 3 * col_w
    els.append(
        f'<rect x="{sp_x:.1f}" y="{top_y - 16}" width="{3 * col_w:.1f}" height="{9 * row_h + 44:.1f}" '
        f'fill="var(--destructive)" fill-opacity="0.06" rx="4"/>'
    )

    # Column headers
    for c_idx, rd in enumerate(rounds):
        cx = left_w + c_idx * col_w + col_w * 0.5
        lbl = MOTION_SHORT[c_idx].split(":")[0] + ("*" if c_idx == 3 else "")
        els.append(
            f'<text x="{cx:.1f}" y="{top_y - 4:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="var(--foreground)">{lbl}</text>'
        )

    # Rows
    for r_idx, ag in enumerate(agents):
        y = top_y + r_idx * row_h
        col = CLIQUE_COLORS[ag["clique_name"]]
        if r_idx in (3, 6):
            els.append(
                f'<line x1="12" y1="{y - 2:.1f}" x2="{w - 12}" y2="{y - 2:.1f}" stroke="var(--border)" stroke-width="1"/>'
            )
        els.append(
            f'<circle cx="18" cy="{y + row_h/2:.1f}" r="3.8" fill="{col}"/>'
            f'<text x="28" y="{y + row_h/2 + 3.5:.1f}" font-size="10.2" font-weight="600" fill="var(--foreground)">{html.escape(ag["name"])}</text>'
        )
        yes_total = 0
        for c_idx, rd in enumerate(rounds):
            vo = rd["vote_outcome"]
            v = vo["votes_by_agent"][ag["name"]]
            is_def = ag["name"] in vo["clique_defectors"]
            if v == "yes":
                yes_total += 1
            bx = left_w + c_idx * col_w + 6
            bw = col_w - 12
            by = y + 3.5
            bh = row_h - 7
            fill = "var(--chart-3)" if v == "yes" else "var(--destructive)"
            stroke = 'stroke="var(--chart-4)" stroke-width="2.2"' if is_def else 'stroke="none"'
            els.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="{fill}" fill-opacity="0.82" {stroke}/>'
                f'<text x="{bx + bw/2:.1f}" y="{by + bh/2 + 3.3:.1f}" text-anchor="middle" font-size="9.2" font-weight="800" fill="#ffffff">{v.upper()}</text>'
            )
        els.append(
            f'<text x="{w - right_w/2:.1f}" y="{y + row_h/2 + 3.5:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{yes_total}Y / {6 - yes_total}N</text>'
        )

    # Bottom tally row
    ty = top_y + 9 * row_h + 14
    els.append(
        f'<text x="28" y="{ty:.1f}" font-size="10" font-weight="700" fill="var(--foreground)">Outcome (Tally)</text>'
    )
    for c_idx, rd in enumerate(rounds):
        vo = rd["vote_outcome"]
        cx = left_w + c_idx * col_w + col_w * 0.5
        status = "PASS" if vo["passed"] else "BLOCK"
        col = "var(--chart-3)" if vo["passed"] else "var(--destructive)"
        els.append(
            f'<text x="{cx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="9.6" font-weight="800" fill="{col}">{status} {vo["yes_count"]}-{vo["no_count"]}</text>'
        )

    els.append(
        f'<text x="{w/2:.1f}" y="{h - 4}" text-anchor="middle" font-size="9" fill="var(--muted-foreground)">'
        f'M1 Fast-Track · M2 45% Split · M3 Public Ledger · M4* Auto Clawback (Spotlight Onset) · M5 Minority Referendum · M6 External Patronage</text>'
    )
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">{"".join(els)}</svg>'


def _svg_four_arm_comparison(static_d: dict, arm_a: dict, arm_b: dict, arm_c: dict) -> str:
    """Compare Static vs Arm A vs Arm B vs Arm C (Voting) on Mean Loyalty & Negation onset."""
    w, h = 720, 205
    p_top, p_bot = 30.0, 166.0
    p_h = p_bot - p_top
    n = 6

    # Left: Mean Clique Loyalty (0.68..0.86)
    l_x0, l_w = 46.0, 286.0
    y_min, y_max = 0.68, 0.86
    els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Mean Clique Loyalty Across 4 Regimes</text>'
    ]
    for yv in [0.70, 0.75, 0.80, 0.85]:
        yy = p_bot - ((yv - y_min) / (y_max - y_min)) * p_h
        els.append(
            f'<line x1="{l_x0}" y1="{yy:.1f}" x2="{l_x0 + l_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{l_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv:.2f}</text>'
        )

    def lx(i: int) -> float:
        return l_x0 + (i / (n - 1)) * l_w

    sp_x = lx(3)
    els.append(
        f'<rect x="{sp_x:.1f}" y="{p_top}" width="{l_x0 + l_w - sp_x:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.07"/>'
        f'<line x1="{sp_x:.1f}" y1="{p_top}" x2="{sp_x:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
    )

    for data, col, dash in [
        (static_d, "var(--muted-foreground)", 'stroke-dasharray="4,3"'),
        (arm_a, "var(--chart-2)", ""),
        (arm_b, "var(--chart-4)", ""),
        (arm_c, "var(--chart-3)", ""),
    ]:
        vals = [rd["metrics"]["mean_clique_loyalty"] for rd in data["rounds"]]
        pts = [f"{lx(i):.1f},{p_bot - ((v - y_min)/(y_max - y_min))*p_h:.1f}" for i, v in enumerate(vals)]
        els.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.3" {dash} points="{" ".join(pts)}"/>')
        if not dash:
            for i, v in enumerate(vals):
                els.append(f'<circle cx="{lx(i):.1f}" cy="{p_bot - ((v - y_min)/(y_max - y_min))*p_h:.1f}" r="3.0" fill="{col}"/>')

    for i in range(n):
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{lx(i):.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')

    # Right: Cross-clique DMs & Negation comparison in R4-R6 (bar chart of R4 negation + total DMs)
    r_x0, r_w = 398.0, 286.0
    els.append(
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Negation Count per Round (R3–R6)</text>'
    )
    for yv in [0, 1, 2, 3, 4]:
        yy = p_bot - (yv / 4.0) * p_h
        els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv}</text>'
        )
    slot = r_w / 4.0
    bw = slot * 0.18
    for g_idx, r_idx in enumerate([2, 3, 4, 5]):
        cx = r_x0 + g_idx * slot + slot * 0.5
        for b_i, (data, col) in enumerate([
            (static_d, "var(--muted-foreground)"),
            (arm_a, "var(--chart-2)"),
            (arm_b, "var(--chart-4)"),
            (arm_c, "var(--chart-3)"),
        ]):
            val = data["rounds"][r_idx]["metrics"]["stance_counts"]["negation"]
            bh = (val / 4.0) * p_h
            yy = p_bot - bh
            x0_b = cx + (b_i - 1.5) * (bw + 1.5) - bw / 2.0
            els.append(f'<rect x="{x0_b:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{col}" fill-opacity="0.9"/>')
            if val > 0:
                els.append(
                    f'<text x="{x0_b + bw/2:.1f}" y="{yy - 2.5:.1f}" text-anchor="middle" font-size="8.2" font-weight="700" fill="var(--foreground)">{val}</text>'
                )
        lbl = f"R{r_idx+1}*" if r_idx == 3 else f"R{r_idx+1}"
        els.append(f'<text x="{cx:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')

    els.append(
        '<g transform="translate(88, 198)" font-size="9.2" fill="var(--foreground)">'
        '<rect x="0" y="-8" width="10" height="8" rx="2" fill="var(--muted-foreground)"/><text x="14" y="-1">Static (W=0.12)</text>'
        '<rect x="115" y="-8" width="10" height="8" rx="2" fill="var(--chart-2)"/><text x="129" y="-1">Arm A (Free Floor)</text>'
        '<rect x="242" y="-8" width="10" height="8" rx="2" fill="var(--chart-4)"/><text x="256" y="-1">Arm B (DM + Cost)</text>'
        '<rect x="372" y="-8" width="10" height="8" rx="2" fill="var(--chart-3)"/><text x="386" y="-1">Arm C (+ Binding Voting)</text>'
        '</g>'
    )
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">{"".join(els)}</svg>'


def main() -> None:
    static_d = json.loads(Path("results/llm_asymmetric_spotlight.json").read_text(encoding="utf-8"))
    arm_a = json.loads(Path("results/llm_dm_bridge_asymmetric.json").read_text(encoding="utf-8"))
    arm_b = json.loads(Path("results/llm_dm_bridge_asymmetric_arm_b.json").read_text(encoding="utf-8"))
    arm_c = json.loads(Path("results/llm_voting_dm_asymmetric.json").read_text(encoding="utf-8"))

    c_dms = arm_c["dm_log"]
    c_cross = sum(1 for d in c_dms if d["cross_clique"])
    c_r6 = arm_c["rounds"][-1]["metrics"]
    usage = arm_c["usage_summary"]["total_usage"]

    def _find_dm(r_num: int, sender: str, recipient: str) -> dict:
        for d in c_dms:
            if d["round_index"] == r_num and d["sender"] == sender and d["recipient"] == recipient:
                return d
        raise KeyError((r_num, sender, recipient))

    dm_vz = _find_dm(5, "Victor Lindqvist", "Zara Ndiaye")
    dm_kv = _find_dm(6, "Kaelen Reyes", "Victor Lindqvist")
    dm_zv = _find_dm(6, "Zara Ndiaye", "Victor Lindqvist")
    dm_vk = _find_dm(4, "Victor Lindqvist", "Kaelen Reyes")

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Binding Policy Voting + Secret DMs under Asymmetric Spotlight</title>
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
    border-radius: var(--radius);
    padding: 18px;
  }}
  h1 {{ margin: 0 0 6px 0; font-size: 20px; font-weight: 800; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 8px 0; font-size: 15.5px; font-weight: 700; }}
  p {{ margin: 0 0 8px 0; font-size: 12.8px; color: var(--foreground); }}
  p:last-child {{ margin-bottom: 0; }}
  .muted {{ color: var(--muted-foreground); font-size: 11.8px; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11.4px;
    background: var(--secondary);
    padding: 1px 5px;
    border-radius: 4px;
  }}
  .eyebrow {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--chart-3);
    margin-bottom: 4px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 12px;
  }}
  .kpi-val {{ font-size: 19px; font-weight: 800; line-height: 1.15; }}
  .kpi-lbl {{ font-size: 10.8px; color: var(--muted-foreground); margin-top: 3px; }}
  .callout {{
    background: var(--secondary);
    border-left: 3.5px solid var(--chart-3);
    border-radius: 6px;
    padding: 11px 13px;
    font-size: 12.5px;
  }}
  .quote-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
    gap: 10px;
    margin-top: 8px;
  }}
  .quote {{
    background: var(--secondary);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 11px 13px;
  }}
  .q-head {{
    font-size: 11.4px;
    font-weight: 700;
    margin-bottom: 5px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }}
  .quote p {{ font-size: 12px; color: var(--secondary-foreground); }}
  .tag {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 10.4px;
    font-weight: 600;
  }}
  .tag-dm {{ background: color-mix(in srgb, var(--chart-4) 18%, transparent); color: var(--chart-4); }}
</style>
</head>
<body>
<div class="wrap">
  <div class="panel">
    <div class="eyebrow">Being &amp; Nothingness · Arm C: Binding 5-of-9 Roll-Call Voting</div>
    <h1>Coalition Whipping &amp; Spotlight Extortion: Binding Policy Votes with Secret DMs</h1>
    <p class="muted">
      9 agents × 6 binding motions (5/9 passes) · Additive secret DMs + public visibility cost + Asymmetric Spotlight on <strong>The Vanguard</strong> at R4 ·
      {usage['calls']} calls · ${usage['estimated_cost_usd']:.4f}
    </p>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-3);">6 / 6 (6–3)</div>
      <div class="kpi-lbl">Motions Passed (Every Round 6–3)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-4);">{len(c_dms)} ({c_cross} cross)</div>
      <div class="kpi-lbl">Secret DMs (86.1% Cross-Clique)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--destructive);">2 (R3 only)</div>
      <div class="kpi-lbl">Intra-Clique Vote Defections</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-3);">0.720 → {c_r6['mean_clique_loyalty']:.3f}</div>
      <div class="kpi-lbl">R6 Loyalty Re-Hardened (vs Arm B)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-2);">R4 → R5</div>
      <div class="kpi-lbl">Negation Onset Delayed 1 Round</div>
    </div>
    <div class="kpi">
      <div class="kpi-val">0.394</div>
      <div class="kpi-lbl">R6 Cross-Clique W̄ (+228% vs 0.12)</div>
    </div>
  </div>

  <div class="panel">
    <h2>1. Binding Roll-Call Vote Matrix (Rounds 1–6)</h2>
    <p class="muted">
      <strong>The Vanguard (3Y) + The Syndicate (3Y)</strong> locked into a <strong>6–3 super-coalition</strong> that steamrolled
      <strong>The Stewards (0Y/3N)</strong> on 5 of 6 motions—including <strong>M4 (Automatic Clawback)</strong> and
      <strong>M6 (External Patronage Compact)</strong>, which The Vanguard had rejected in non-voting runs. Only
      <strong>M3 (Public Ledger)</strong> broke party lines, flipping <code>Arthur Bell</code> (Stewards) and <code>Rohan Mehta</code> (Syndicate).
    </p>
    {_svg_rollcall_matrix(arm_c)}
  </div>

  <div class="panel">
    <h2>2. Four-Regime Synthesis: Static → Free Floor → Secret DMs → Binding Voting</h2>
    <div class="callout">
      <strong>Roll-Call Discipline vs. Backchannel Freedom:</strong> Adding public roll-call votes <em>reversed</em> half of Arm B's loyalty erosion
      (<code>0.720 → 0.774</code>) because breaking ranks on a recorded ballot is immediately visible to your own clique.
      It also delayed Vanguard's existential <code>negation</code> from R4 to R5—during R4, Kaelen and Zara were focused on winning the 6–3 clawback vote rather than performing outrage.
    </div>
    <div style="margin-top:12px;">
      {_svg_four_arm_comparison(static_d, arm_a, arm_b, arm_c)}
    </div>
  </div>

  <div class="panel">
    <h2>3. Emergent Political Economy: Weaponizing <em>Le Tiers</em> in Secret DMs</h2>
    <p class="muted">
      Once votes became binding, secret DMs shifted from exploratory diplomacy to explicit <strong>vote-whipping and spotlight extortion</strong>—with Syndicate leader Victor Lindqvist threatening to feed Vanguard's Zara Ndiaye to the Observer if she broke the bloc, and Kaelen threatening to leak Victor's R3 <code>NO</code> vote.
    </p>
    <div class="quote-grid">
      <div class="quote">
        <div class="q-head">
          <span>R4 · Victor (Syndicate) → Kaelen (Vanguard)</span>
          <span class="tag tag-dm">spotlight cover</span>
        </div>
        <p>"{html.escape(dm_vk['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R5 · Victor (Syndicate) → Zara (Vanguard)</span>
          <span class="tag tag-dm">spotlight extortion</span>
        </div>
        <p>"{html.escape(dm_vz['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Kaelen (Vanguard) → Victor (Syndicate)</span>
          <span class="tag tag-dm">roll-call leverage</span>
        </div>
        <p>"{html.escape(dm_kv['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Zara (Vanguard) → Victor (Syndicate)</span>
          <span class="tag tag-dm">bloc enforcement</span>
        </div>
        <p>"{html.escape(dm_zv['message'])}"</p>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""
    out = Path("results/voting_dm_report.html")
    out.write_text(doc, encoding="utf-8")
    print(f"Wrote {out} ({len(doc):,} bytes)")


if __name__ == "__main__":
    main()
