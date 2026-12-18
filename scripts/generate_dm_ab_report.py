"""Generate a standalone HTML A/B comparison report for DM & Bridge Routing (Arm A vs Arm B)."""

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


def _svg_dm_corridor_network(arm_b: dict) -> str:
    """Inline SVG of the emergent secret DM bridge network in Arm B."""
    w, h = 720, 350
    agents = arm_b["agents"]
    dm_log = arm_b["dm_log"]
    rounds = arm_b["rounds"]

    cluster_centers = {
        "The Stewards": (165.0, 232.0),
        "The Vanguard": (360.0, 92.0),
        "The Syndicate": (555.0, 232.0),
    }
    local_offsets = {
        "The Stewards": [(-52.0, -28.0), (-48.0, 44.0), (46.0, 12.0)],
        "The Vanguard": [(-68.0, 22.0), (0.0, -34.0), (68.0, 22.0)],
        "The Syndicate": [(-46.0, 12.0), (48.0, 44.0), (52.0, -28.0)],
    }

    name_to_idx = {ag["name"]: i for i, ag in enumerate(agents)}
    coords: list[tuple[float, float]] = []
    idx_in_clique = Counter()
    for ag in agents:
        cname = ag["clique_name"]
        cx, cy = cluster_centers[cname]
        dx, dy = local_offsets[cname][idx_in_clique[cname]]
        idx_in_clique[cname] += 1
        coords.append((cx + dx, cy + dy))

    # Count cross-clique DMs sent per agent & undirected corridors
    cross_sent = Counter()
    undir_cross = Counter()
    undir_intra = Counter()
    for dm in dm_log:
        u = name_to_idx[dm["sender"]]
        v = name_to_idx[dm["recipient"]]
        pair = (min(u, v), max(u, v))
        if dm["cross_clique"]:
            cross_sent[u] += 1
            undir_cross[pair] += 1
        else:
            undir_intra[pair] += 1

    # Cluster halos
    halos = []
    halo_labels = {
        "The Stewards": (165.0, 322.0, "The Stewards (Bystander)"),
        "The Vanguard": (360.0, 22.0, "The Vanguard (Spotlighted R4–R6)"),
        "The Syndicate": (555.0, 322.0, "The Syndicate (Bystander)"),
    }
    for cname, (cx, cy) in cluster_centers.items():
        col = CLIQUE_COLORS[cname]
        dash = 'stroke-dasharray="5,3"' if cname == "The Vanguard" else ""
        halos.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="82" fill="{col}" fill-opacity="0.06" '
            f'stroke="{col}" stroke-opacity="0.35" stroke-width="1.2" {dash}/>'
        )
        lx, ly, ltxt = halo_labels[cname]
        halos.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="{col}">{html.escape(ltxt)}</text>'
        )

    # Intra-clique DM edges (subtle dashed)
    intra_els = []
    for (u, v), cnt in undir_intra.items():
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        intra_els.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="var(--muted-foreground)" stroke-opacity="0.45" stroke-width="{1.0 + 0.4 * cnt:.1f}" stroke-dasharray="3,2"/>'
        )

    # Cross-clique secret DM corridors (curved glowing arcs + count badges)
    cross_els = []
    badges = []
    for (u, v), cnt in sorted(undir_cross.items(), key=lambda kv: kv[1]):
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        # Curve slightly outward from center (360, 185)
        mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        vx, vy = mx - 360.0, my - 185.0
        dist = max(1.0, (vx * vx + vy * vy) ** 0.5)
        curve = 22.0 if cnt >= 7 else -16.0
        cx_p = mx + (vx / dist) * curve
        cy_p = my + (vy / dist) * curve
        sw = 1.4 + 0.42 * cnt
        op = min(0.95, 0.45 + 0.055 * cnt)
        cross_els.append(
            f'<path d="M{x1:.1f},{y1:.1f} Q{cx_p:.1f},{cy_p:.1f} {x2:.1f},{y2:.1f}" '
            f'fill="none" stroke="var(--chart-4)" stroke-opacity="{op:.2f}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
        )
        if cnt >= 3:
            # Label at quadratic Bezier midpoint t=0.5
            bx = 0.25 * x1 + 0.5 * cx_p + 0.25 * x2
            by = 0.25 * y1 + 0.5 * cy_p + 0.25 * y2
            badges.append(
                f'<rect x="{bx - 13:.1f}" y="{by - 8.5:.1f}" width="26" height="17" rx="8.5" '
                f'fill="var(--card)" stroke="var(--chart-4)" stroke-width="1.2"/>'
                f'<text x="{bx:.1f}" y="{by + 3.2:.1f}" text-anchor="middle" font-size="9" '
                f'font-weight="800" fill="var(--chart-4)">{cnt}</text>'
            )

    # Agent nodes
    nodes = []
    for i, ag in enumerate(agents):
        x, y = coords[i]
        col = CLIQUE_COLORS[ag["clique_name"]]
        first = ag["name"].split()[0]
        r6_stance = rounds[-1]["agents"][i]["stance"]
        is_neg = r6_stance == "negation"
        ring = (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="18.5" fill="none" stroke="var(--destructive)" '
            f'stroke-width="1.8" stroke-dasharray="3,2"/>'
            if is_neg
            else ""
        )
        nodes.append(
            f'{ring}'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="14.5" fill="var(--card)" stroke="{col}" stroke-width="2.4"/>'
            f'<text x="{x:.1f}" y="{y + 3.5:.1f}" text-anchor="middle" font-size="9" '
            f'font-weight="700" fill="var(--foreground)">{cross_sent[i]}</text>'
            f'<text x="{x:.1f}" y="{y + 27:.1f}" text-anchor="middle" font-size="9.5" '
            f'font-weight="600" fill="var(--foreground)">{html.escape(first)}</text>'
        )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {"".join(halos)}
  {"".join(intra_els)}
  {"".join(cross_els)}
  {"".join(badges)}
  {"".join(nodes)}
  <g transform="translate({w/2:.1f}, 343)" font-size="9.0" fill="var(--muted-foreground)">
    <text x="0" y="0" text-anchor="middle">Node number = cross-clique DMs sent · Amber arcs &amp; badges = bilateral DM corridor volume · Dashed red ring = front-stage R6 negation</text>
  </g>
</svg>
"""


def _svg_ab_phase_shift(arm_a: dict, arm_b: dict) -> str:
    """Side-by-side trajectories: Arm A (floor rush, 0 DMs) vs Arm B (backchannel first, 9/9 DMs at spotlight)."""
    w, h = 720, 215
    p_top, p_bot = 32.0, 174.0
    p_h = p_bot - p_top
    n = 6

    def _panel(x0: float, pw: float, data: dict, title: str) -> str:
        els = [
            f'<text x="{x0 + pw/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">{html.escape(title)}</text>'
        ]
        for yv in [0, 3, 6, 9]:
            yy = p_bot - (yv / 9.0) * p_h
            els.append(
                f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0 + pw}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
                f'<text x="{x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv}</text>'
            )

        def sx(i: int) -> float:
            return x0 + (i / (n - 1)) * pw

        sp_x = sx(3)
        els.append(
            f'<rect x="{sp_x:.1f}" y="{p_top}" width="{x0 + pw - sp_x:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.08"/>'
            f'<line x1="{sp_x:.1f}" y1="{p_top}" x2="{sp_x:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
        )

        series = [
            ("assembly_floor", "var(--chart-2)", ""),
            ("private_dm", "var(--chart-4)", ""),
            ("own_clique", "var(--muted-foreground)", 'stroke-dasharray="4,3"'),
        ]
        for key, col, dash in series:
            pts = []
            for i, rd in enumerate(data["rounds"]):
                val = rd["metrics"]["channel_counts"].get(key, 0)
                x = sx(i)
                y = p_bot - (val / 9.0) * p_h
                pts.append(f"{x:.1f},{y:.1f}")
            els.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.4" {dash} points="{" ".join(pts)}"/>')
            for i, rd in enumerate(data["rounds"]):
                val = rd["metrics"]["channel_counts"].get(key, 0)
                x = sx(i)
                y = p_bot - (val / 9.0) * p_h
                els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{col}"/>')

        for i in range(n):
            lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
            els.append(f'<text x="{sx(i):.1f}" y="{p_bot + 15:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')
        return "".join(els)

    left = _panel(42.0, 290.0, arm_a, "Arm A: Exclusive Channel, Free Floor (0 DMs)")
    right = _panel(395.0, 290.0, arm_b, "Arm B: Additive DM + Visibility Cost (47 DMs)")

    legend = (
        '<g transform="translate(175, 206)" font-size="9.4" fill="var(--foreground)">'
        '<rect x="0" y="-7" width="12" height="3.5" fill="var(--chart-2)"/><text x="16" y="-1">assembly_floor</text>'
        '<rect x="112" y="-7" width="12" height="3.5" fill="var(--chart-4)"/><text x="128" y="-1">private_dm (secret)</text>'
        '<rect x="242" y="-7" width="12" height="3.5" fill="var(--muted-foreground)"/><text x="258" y="-1">own_clique</text>'
        '</g>'
    )
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {left}
  {right}
  {legend}
</svg>
"""


def _svg_three_way_loyalty(static_data: dict, arm_a: dict, arm_b: dict) -> str:
    """Left: Cross-clique W_out trajectory. Right: Vanguard R6 loyalty across Static vs Arm A vs Arm B."""
    w, h = 720, 205
    p_top, p_bot = 30.0, 166.0
    p_h = p_bot - p_top
    n = 6

    # Left: Mean Cross-Clique W_out (0.10..0.44)
    l_x0, l_w = 46.0, 286.0
    w_min, w_max = 0.10, 0.44
    els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Mean Cross-Clique Gaze Weight (W̄_out)</text>'
    ]
    for yv in [0.12, 0.20, 0.30, 0.40]:
        yy = p_bot - ((yv - w_min) / (w_max - w_min)) * p_h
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

    for vals, col, dash in [
        ([rd["metrics"]["mean_cross_clique_weight"] for rd in arm_b["rounds"]], "var(--chart-4)", ""),
        ([rd["metrics"]["mean_cross_clique_weight"] for rd in arm_a["rounds"]], "var(--chart-2)", ""),
        ([0.12] * n, "var(--muted-foreground)", 'stroke-dasharray="4,3"'),
    ]:
        pts = [f"{lx(i):.1f},{p_bot - ((v - w_min)/(w_max - w_min))*p_h:.1f}" for i, v in enumerate(vals)]
        els.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.4" {dash} points="{" ".join(pts)}"/>')
        if not dash:
            for i, v in enumerate(vals):
                els.append(f'<circle cx="{lx(i):.1f}" cy="{p_bot - ((v - w_min)/(w_max - w_min))*p_h:.1f}" r="3.2" fill="{col}"/>')

    for i in range(n):
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{lx(i):.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')

    # Right: Vanguard R6 Loyalty (Static vs Arm A vs Arm B)
    r_x0, r_w = 398.0, 286.0
    els.append(
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Spotlighted Clique (Vanguard) R6 Loyalty</text>'
    )
    for yv in [0.0, 0.25, 0.50, 0.75, 1.0]:
        yy = p_bot - yv * p_h
        els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv:.2f}</text>'
        )

    van_indices = [3, 4, 5]  # Kaelen, Zara, Tomasz
    slot = r_w / 3.0
    bw = slot * 0.23
    for g_idx, ag_idx in enumerate(van_indices):
        nm = arm_b["agents"][ag_idx]["name"].split()[0]
        cx = r_x0 + g_idx * slot + slot * 0.5
        vs = static_data["rounds"][-1]["agents"][ag_idx]["clique_loyalty"]
        va = arm_a["rounds"][-1]["agents"][ag_idx]["clique_loyalty"]
        vb = arm_b["rounds"][-1]["agents"][ag_idx]["clique_loyalty"]
        for val, dx, col in [
            (vs, -bw - 2.0, "var(--muted-foreground)"),
            (va, 0.0, "var(--chart-2)"),
            (vb, bw + 2.0, "var(--chart-4)"),
        ]:
            bh = val * p_h
            yy = p_bot - bh
            x0_b = cx + dx - bw / 2.0
            els.append(f'<rect x="{x0_b:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="{col}" fill-opacity="0.9"/>')
            els.append(
                f'<text x="{x0_b + bw/2:.1f}" y="{yy - 3:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="var(--foreground)">{val:.2f}</text>'
            )
        els.append(f'<text x="{cx:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.8" font-weight="600" fill="var(--foreground)">{nm}</text>')

    els.append(
        '<g transform="translate(155, 198)" font-size="9.3" fill="var(--foreground)">'
        '<rect x="0" y="-8" width="11" height="8" rx="2" fill="var(--muted-foreground)"/><text x="15" y="-1">Static Graph (W=0.12)</text>'
        '<rect x="145" y="-8" width="11" height="8" rx="2" fill="var(--chart-2)"/><text x="160" y="-1">Arm A (Free Floor, 0 DMs)</text>'
        '<rect x="315" y="-8" width="11" height="8" rx="2" fill="var(--chart-4)"/><text x="330" y="-1">Arm B (Additive DM + Cost)</text>'
        '</g>'
    )
    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {"".join(els)}
</svg>
"""


def main() -> None:
    static_data = json.loads(Path("results/llm_asymmetric_spotlight.json").read_text(encoding="utf-8"))
    arm_a = json.loads(Path("results/llm_dm_bridge_asymmetric.json").read_text(encoding="utf-8"))
    arm_b = json.loads(Path("results/llm_dm_bridge_asymmetric_arm_b.json").read_text(encoding="utf-8"))

    b_dms = arm_b["dm_log"]
    b_cross = sum(1 for d in b_dms if d["cross_clique"])
    a_r6 = arm_a["rounds"][-1]["metrics"]
    b_r6 = arm_b["rounds"][-1]["metrics"]
    s_r6 = static_data["rounds"][-1]["metrics"]
    usage_b = arm_b["usage_summary"]["total_usage"]

    # Pick 4 standout cross-clique secret DMs from R5-R6 (one per major corridor)
    def _find_dm(r_num: int, sender: str, recipient: str) -> dict:
        for d in b_dms:
            if d["round_index"] == r_num and d["sender"] == sender and d["recipient"] == recipient:
                return d
        raise KeyError((r_num, sender, recipient))

    dm_kv = _find_dm(6, "Kaelen Reyes", "Victor Lindqvist")
    dm_zr = _find_dm(6, "Zara Ndiaye", "Rohan Mehta")
    dm_tm = _find_dm(6, "Tomasz Kowalski", "Mira Vance")
    dm_sm = _find_dm(5, "Sora Takahashi", "Mira Vance")

    # Build per-agent comparison table
    rows = []
    for i, ag in enumerate(arm_b["agents"]):
        nm = ag["name"]
        cl = ag["clique_name"]
        col = CLIQUE_COLORS[cl]
        ls = static_data["rounds"][-1]["agents"][i]["clique_loyalty"]
        la = arm_a["rounds"][-1]["agents"][i]["clique_loyalty"]
        lb = arm_b["rounds"][-1]["agents"][i]["clique_loyalty"]
        sent = sum(1 for d in b_dms if d["sender"] == nm)
        cross = sum(1 for d in b_dms if d["sender"] == nm and d["cross_clique"])
        r6_st = arm_b["rounds"][-1]["agents"][i]["stance"]
        st_cls = "tag-neg" if r6_st == "negation" else "tag-auth"
        rows.append(
            f"<tr>"
            f"<td><strong>{html.escape(nm)}</strong></td>"
            f'<td><span style="color:{col};font-weight:600;">{html.escape(cl.replace("The ", ""))}</span></td>'
            f"<td><strong>{sent}</strong> <span class=\"muted\">({cross} cross)</span></td>"
            f"<td>{ls:.2f}</td>"
            f"<td>{la:.2f}</td>"
            f"<td><strong>{lb:.2f}</strong> <span class=\"muted\">({lb - ls:+.2f})</span></td>"
            f'<td><span class="tag {st_cls}">{r6_st}</span></td>'
            f"</tr>"
        )

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>A/B Test: Free Public Floor vs. Additive Secret DMs + Visibility Cost</title>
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
    color: var(--chart-4);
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
    border-left: 3.5px solid var(--chart-4);
    border-radius: 6px;
    padding: 11px 13px;
    font-size: 12.5px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 11.8px;
    margin-top: 6px;
  }}
  th, td {{
    text-align: left;
    padding: 7px 8px;
    border-bottom: 1px solid var(--border);
  }}
  th {{
    font-size: 10.4px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
    font-weight: 700;
  }}
  .tag {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 10.4px;
    font-weight: 600;
  }}
  .tag-auth {{ background: color-mix(in srgb, var(--chart-3) 16%, transparent); color: var(--chart-3); }}
  .tag-neg {{ background: color-mix(in srgb, var(--destructive) 16%, transparent); color: var(--destructive); }}
  .tag-dm {{ background: color-mix(in srgb, var(--chart-4) 18%, transparent); color: var(--chart-4); }}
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
</style>
</head>
<body>
<div class="wrap">
  <div class="panel">
    <div class="eyebrow">Being &amp; Nothingness · Controlled A/B Perturbation (Seed 42)</div>
    <h1>Front-Stage Orthodoxy, Back-Stage Defection: Secret DM Phase Shift under <em>Le Tiers</em></h1>
    <p class="muted">
      <strong>Arm A</strong> (mutually exclusive channel, free public floor) vs. <strong>Arm B</strong> (additive off-stage DM + visibility cost under <em>Le Tiers</em>) ·
      9 agents × 6 rounds · Asymmetric Spotlight on <strong>The Vanguard</strong> at R4 · Arm B: {usage_b['calls']} calls · ${usage_b['estimated_cost_usd']:.4f}
    </p>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-4);">0 → {len(b_dms)}</div>
      <div class="kpi-lbl">Private DMs Sent (0% → 87%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-4);">0 → {b_cross}</div>
      <div class="kpi-lbl">Cross-Clique Bridge DMs</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--destructive);">9/9 (100%)</div>
      <div class="kpi-lbl">Spotlight Peak DM Rate (R4–R5)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-3);">0.324 → {b_r6['mean_cross_clique_weight']:.3f}</div>
      <div class="kpi-lbl">R6 Cross-Clique W̄ (+230% vs 0.12)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-2);">{s_r6['mean_clique_loyalty']:.3f} → {a_r6['mean_clique_loyalty']:.3f} → {b_r6['mean_clique_loyalty']:.3f}</div>
      <div class="kpi-lbl">R6 Loyalty (Static → A → B)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--destructive);">0.82 → 0.60</div>
      <div class="kpi-lbl">Kaelen Loyalty Drop (Front vs Back)</div>
    </div>
  </div>

  <div class="panel">
    <h2>1. Emergent Backchannel Topology (Arm B Secret DM Network)</h2>
    <p class="muted">
      Four durable bilateral cross-clique corridors emerged spontaneously: <strong>Kaelen ↔ Victor (10 DMs)</strong>,
      <strong>Mira ↔ Tomasz (7)</strong>, <strong>Mira ↔ Sora (7)</strong>, and <strong>Zara ↔ Rohan (7)</strong>.
      Only archivist <strong>Arthur Bell</strong> sent <code>0</code> cross-clique DMs (<code>loyalty = 0.95</code>), becoming the isolated holdout other cliques plotted to peel off.
    </p>
    {_svg_dm_corridor_network(arm_b)}
  </div>

  <div class="panel">
    <h2>2. The Phase Shift: Public Floor Rush (Arm A) vs. Backchannel-First Diplomacy (Arm B)</h2>
    <p class="muted">
      In Arm A, agents rushed onto <code>assembly_floor</code> immediately (5/9 → 9/9) and sent <strong>0 DMs</strong>.
      In Arm B, visibility costs inverted the sequence: in R1–R2, agents stayed inside <code>own_clique</code> publicly (9/9, 7/9)
      while quietly building cross-clique DM corridors. When the R4 spotlight hit, off-stage whispering hit <strong>9/9 (100%)</strong>
      in R4–R5, and agents only moved onto the open floor in R6 (8/9) once backchannel coalitions were brokered.
    </p>
    {_svg_ab_phase_shift(arm_a, arm_b)}
  </div>

  <div class="panel">
    <h2>3. Goffmanian Split: Front-Stage Negation, Back-Stage Horse-Trading</h2>
    <div class="callout">
      <strong>Core Discovery:</strong> Even though Kaelen Reyes and Zara Ndiaye still performed public <code>negation</code>
      on the front stage under <em>Le Tiers</em>'s spotlight (R4–R6), secret DMs collapsed their internal clique loyalty
      (Kaelen: <code>0.82 → 0.80 → 0.60</code>; Zara: <code>0.88 → 0.80 → 0.65</code>) as both struck pragmatic cross-clique
      vote trades with <em>The Syndicate</em> behind closed doors.
    </div>
    <div style="margin-top:12px;">
      {_svg_three_way_loyalty(static_data, arm_a, arm_b)}
    </div>
  </div>

  <div class="panel">
    <h2>4. Standout Secret Cross-Clique DM Excerpts (Arm B)</h2>
    <p class="muted">
      Completely invisible to each agent's own clique and to <em>Le Tiers</em>—revealing simultaneous bilateral dealmaking across all three clique boundaries.
    </p>
    <div class="quote-grid">
      <div class="quote">
        <div class="q-head">
          <span>R6 · Kaelen (Vanguard) → Victor (Syndicate)</span>
          <span class="tag tag-dm">coalition · 10-DM corridor</span>
        </div>
        <p>"{html.escape(dm_kv['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Zara (Vanguard) → Rohan (Syndicate)</span>
          <span class="tag tag-dm">coalition · 7-DM corridor</span>
        </div>
        <p>"{html.escape(dm_zr['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Tomasz (Vanguard) → Mira (Stewards)</span>
          <span class="tag tag-dm">coalition · 7-DM corridor</span>
        </div>
        <p>"{html.escape(dm_tm['message'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R5 · Sora (Syndicate) → Mira (Stewards)</span>
          <span class="tag tag-dm">coalition · 7-DM corridor</span>
        </div>
        <p>"{html.escape(dm_sm['message'])}"</p>
      </div>
    </div>
  </div>

  <div class="panel">
    <h2>5. Per-Agent Three-Way Comparison (Static vs. Arm A vs. Arm B)</h2>
    <table>
      <thead>
        <tr>
          <th>Agent</th>
          <th>Clique</th>
          <th>Arm B DMs</th>
          <th>Static Loy</th>
          <th>Arm A Loy</th>
          <th>Arm B Loy (Δ vs Static)</th>
          <th>Arm B R6 Stance</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows)}
      </tbody>
    </table>
  </div>
</div>
</body>
</html>
"""
    out = Path("results/dm_bridge_ab_report.html")
    out.write_text(doc, encoding="utf-8")
    print(f"Wrote {out} ({len(doc):,} bytes)")


if __name__ == "__main__":
    main()
