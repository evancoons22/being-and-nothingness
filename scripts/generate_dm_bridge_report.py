"""Generate a standalone HTML research report for the DM & Bridge Routing LLM experiment."""

from __future__ import annotations

import html
import json
import math
from collections import Counter
from pathlib import Path


CLIQUE_COLORS = {
    "The Stewards": "var(--chart-2)",
    "The Vanguard": "var(--destructive)",
    "The Syndicate": "var(--chart-3)",
}

CLIQUE_SHORT = {
    "The Stewards": "Stewards",
    "The Vanguard": "Vanguard",
    "The Syndicate": "Syndicate",
}


def _svg_bridge_network(dm_data: dict) -> str:
    """Inline SVG 9-agent rewired gaze & bridge network graph."""
    w, h = 720, 340
    W = dm_data["final_gaze_matrix"]
    agents = dm_data["agents"]
    rounds = dm_data["rounds"]
    dm_log = dm_data.get("dm_log", [])

    # Cluster centers in a balanced triangle
    cluster_centers = {
        "The Stewards": (165.0, 225.0),
        "The Vanguard": (360.0, 88.0),
        "The Syndicate": (555.0, 225.0),
    }
    local_offsets = {
        "The Stewards": [(-55.0, -24.0), (-42.0, 48.0), (46.0, 12.0)],
        "The Vanguard": [(-66.0, 24.0), (0.0, -34.0), (66.0, 24.0)],
        "The Syndicate": [(-46.0, 12.0), (42.0, 48.0), (55.0, -24.0)],
    }

    # Count floor turns & final stance per agent
    floor_counts = [0] * len(agents)
    final_stances = []
    for i in range(len(agents)):
        floor_counts[i] = sum(1 for rd in rounds if rd["agents"][i].get("channel") == "assembly_floor")
        final_stances.append(rounds[-1]["agents"][i]["stance"])

    # Assign coordinates
    coords: list[tuple[float, float]] = []
    idx_in_clique = Counter()
    for ag in agents:
        cname = ag["clique_name"]
        cx, cy = cluster_centers[cname]
        dx, dy = local_offsets[cname][idx_in_clique[cname]]
        idx_in_clique[cname] += 1
        coords.append((cx + dx, cy + dy))

    # Draw cluster halos
    halos = []
    halo_labels = {
        "The Stewards": (165.0, 316.0, "The Stewards (Bystander)"),
        "The Vanguard": (360.0, 22.0, "The Vanguard (Spotlighted R4–R6)"),
        "The Syndicate": (555.0, 316.0, "The Syndicate (Bystander)"),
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

    # Draw edges: cross-clique first (subtle bundled lines), then intra-clique
    cross_edges = []
    intra_edges = []
    for i in range(len(agents)):
        for j in range(i + 1, len(agents)):
            x1, y1 = coords[i]
            x2, y2 = coords[j]
            w_avg = 0.5 * (W[i][j] + W[j][i])
            same = agents[i]["clique_id"] == agents[j]["clique_id"]
            if same:
                intra_edges.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="{CLIQUE_COLORS[agents[i]["clique_name"]]}" stroke-opacity="0.55" stroke-width="2.2"/>'
                )
            else:
                # Scale width/opacity by rewired cross-clique weight (baseline 0.12 -> up to 0.36)
                norm = max(0.0, min(1.0, (w_avg - 0.12) / 0.26))
                sw = 0.7 + 1.6 * norm
                op = 0.14 + 0.24 * norm
                cross_edges.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="var(--chart-4)" stroke-opacity="{op:.2f}" stroke-width="{sw:.2f}"/>'
                )

    # Draw any secret DM arrows (if present)
    dm_edges = []
    name_to_idx = {ag["name"]: idx for idx, ag in enumerate(agents)}
    for dm in dm_log:
        si = name_to_idx.get(dm["sender"])
        ri = name_to_idx.get(dm["recipient"])
        if si is not None and ri is not None:
            x1, y1 = coords[si]
            x2, y2 = coords[ri]
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 18
            dm_edges.append(
                f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" '
                f'fill="none" stroke="var(--primary)" stroke-width="2" stroke-dasharray="4,2"/>'
            )

    # Draw pairwise clique mean cross-clique bridge badges
    pair_badges = []
    clique_ids = {0: "The Stewards", 1: "The Vanguard", 2: "The Syndicate"}
    for c1, c2 in [(0, 1), (1, 2), (0, 2)]:
        idx1 = [i for i, a in enumerate(agents) if a["clique_id"] == c1]
        idx2 = [i for i, a in enumerate(agents) if a["clique_id"] == c2]
        vals = [W[i][j] for i in idx1 for j in idx2] + [W[j][i] for i in idx1 for j in idx2]
        mean_w = sum(vals) / len(vals)
        p1 = cluster_centers[clique_ids[c1]]
        p2 = cluster_centers[clique_ids[c2]]
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        if (c1, c2) == (0, 2):
            my += 16
        pair_badges.append(
            f'<rect x="{mx - 34:.1f}" y="{my - 10:.1f}" width="68" height="19" rx="9" '
            f'fill="var(--card)" stroke="var(--chart-4)" stroke-width="1"/>'
            f'<text x="{mx:.1f}" y="{my + 3:.1f}" text-anchor="middle" font-size="9.5" '
            f'font-weight="700" fill="var(--foreground)">W̄ = {mean_w:.2f}</text>'
        )

    # Draw agent nodes
    nodes = []
    for i, ag in enumerate(agents):
        x, y = coords[i]
        col = CLIQUE_COLORS[ag["clique_name"]]
        first = ag["name"].split()[0]
        is_neg = final_stances[i] == "negation"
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
            f'font-weight="700" fill="var(--foreground)">{floor_counts[i]}/6</text>'
            f'<text x="{x:.1f}" y="{y + 27:.1f}" text-anchor="middle" font-size="9.5" '
            f'font-weight="600" fill="var(--foreground)">{html.escape(first)}</text>'
        )

    dm_note = (
        f"Secret DM bridges: {len(dm_log)}"
        if dm_log
        else "Secret DM bridges: 0 (rewiring driven by assembly_floor)"
    )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {"".join(halos)}
  {"".join(cross_edges)}
  {"".join(intra_edges)}
  {"".join(dm_edges)}
  {"".join(pair_badges)}
  {"".join(nodes)}
  <g transform="translate({w/2:.1f}, 333)" font-size="9.0" fill="var(--muted-foreground)">
    <text x="0" y="0" text-anchor="middle">Node = assembly_floor turns (/6) · Dashed red ring = R6 negation · Amber = cross-clique W (base 0.12) · {html.escape(dm_note)}</text>
  </g>
</svg>
"""


def _svg_channels_and_rewiring(dm_data: dict) -> str:
    """Two-panel SVG: per-round channel counts (left) + gaze weight & echo chamber trajectory (right)."""
    w, h = 720, 220
    rounds = dm_data["rounds"]
    n = len(rounds)

    # Left panel: stacked bars of channel counts (x: 42..330)
    l_x0, l_w = 42.0, 286.0
    p_top, p_bot = 32.0, 182.0
    p_h = p_bot - p_top
    slot = l_w / n
    bw = slot * 0.56

    left_els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Channel Selection per Round (9 Agents)</text>'
    ]
    for y_val in [0, 3, 6, 9]:
        yy = p_bot - (y_val / 9.0) * p_h
        left_els.append(
            f'<line x1="{l_x0}" y1="{yy:.1f}" x2="{l_x0 + l_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{l_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9.5" fill="var(--muted-foreground)">{y_val}</text>'
        )

    # Spotlight shading on R4-R6
    sp_x = l_x0 + 3 * slot
    left_els.append(
        f'<rect x="{sp_x:.1f}" y="{p_top}" width="{l_w - 3 * slot:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.07"/>'
        f'<line x1="{sp_x:.1f}" y1="{p_top}" x2="{sp_x:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
    )

    for idx, rd in enumerate(rounds):
        cc = rd["metrics"]["channel_counts"]
        n_floor = cc.get("assembly_floor", 0)
        n_own = cc.get("own_clique", 0)
        n_dm = cc.get("private_dm", 0)
        cx = l_x0 + idx * slot + slot * 0.5
        bx = cx - bw / 2

        y_cur = p_bot
        for val, col in [
            (n_floor, "var(--chart-2)"),
            (n_own, "var(--muted-foreground)"),
            (n_dm, "var(--chart-4)"),
        ]:
            if val <= 0:
                continue
            bh = (val / 9.0) * p_h
            y_cur -= bh
            left_els.append(
                f'<rect x="{bx:.1f}" y="{y_cur:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{col}" fill-opacity="0.88"/>'
            )
            if bh >= 14:
                left_els.append(
                    f'<text x="{cx:.1f}" y="{y_cur + bh/2 + 3.5:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffffff">{val}</text>'
                )
        lbl = f"R{rd['round_index']}*" if rd["round_index"] == 4 else f"R{rd['round_index']}"
        left_els.append(
            f'<text x="{cx:.1f}" y="{p_bot + 15:.1f}" text-anchor="middle" font-size="9.8" fill="var(--muted-foreground)">{lbl}</text>'
        )

    left_els.append(
        f'<g transform="translate({l_x0}, 212)" font-size="9.2" fill="var(--foreground)">'
        f'<rect x="0" y="-8" width="9" height="8" rx="2" fill="var(--chart-2)"/><text x="13" y="-1">assembly_floor (48)</text>'
        f'<rect x="118" y="-8" width="9" height="8" rx="2" fill="var(--muted-foreground)"/><text x="131" y="-1">own_clique (6)</text>'
        f'<rect x="212" y="-8" width="9" height="8" rx="2" fill="var(--chart-4)"/><text x="225" y="-1">private_dm (0)</text>'
        f'</g>'
    )

    # Right panel: dual-axis trajectory (mean_cross_clique_weight vs echo_chamber_index)
    r_x0, r_w = 395.0, 286.0
    right_els = [
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Graph Rewiring vs. Echo Chamber Collapse</text>'
    ]
    w_vals = [rd["metrics"]["mean_cross_clique_weight"] for rd in rounds]
    e_vals = [rd["metrics"]["echo_chamber_index"] for rd in rounds]
    w_max = 0.40
    e_max = 9.0

    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        yy = p_bot - frac * p_h
        right_els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--chart-4)">{frac * w_max:.2f}</text>'
            f'<text x="{r_x0 + r_w + 6}" y="{yy + 3.5:.1f}" text-anchor="start" font-size="9" fill="var(--chart-1)">{frac * e_max:.1f}</text>'
        )

    def rx(idx: int) -> float:
        return r_x0 + (idx / max(1, n - 1)) * r_w

    sp_rx = rx(3)
    right_els.append(
        f'<rect x="{sp_rx:.1f}" y="{p_top}" width="{r_x0 + r_w - sp_rx:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.07"/>'
        f'<line x1="{sp_rx:.1f}" y1="{p_top}" x2="{sp_rx:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
    )

    # Baseline w_out = 0.12 reference line
    y_base = p_bot - (0.12 / w_max) * p_h
    right_els.append(
        f'<line x1="{r_x0}" y1="{y_base:.1f}" x2="{r_x0 + r_w}" y2="{y_base:.1f}" stroke="var(--chart-4)" stroke-opacity="0.45" stroke-dasharray="2,3"/>'
    )

    w_pts = []
    e_pts = []
    for idx, (wv, ev) in enumerate(zip(w_vals, e_vals)):
        x = rx(idx)
        yw = p_bot - (wv / w_max) * p_h
        ye = p_bot - (ev / e_max) * p_h
        w_pts.append(f"{x:.1f},{yw:.1f}")
        e_pts.append(f"{x:.1f},{ye:.1f}")
        lbl = f"R{idx+1}*" if idx == 3 else f"R{idx+1}"
        right_els.append(
            f'<text x="{x:.1f}" y="{p_bot + 15:.1f}" text-anchor="middle" font-size="9.8" fill="var(--muted-foreground)">{lbl}</text>'
        )

    right_els.append(f'<polyline fill="none" stroke="var(--chart-4)" stroke-width="2.4" points="{" ".join(w_pts)}"/>')
    right_els.append(f'<polyline fill="none" stroke="var(--chart-1)" stroke-width="2.4" points="{" ".join(e_pts)}"/>')

    for idx, (wv, ev) in enumerate(zip(w_vals, e_vals)):
        x = rx(idx)
        yw = p_bot - (wv / w_max) * p_h
        ye = p_bot - (ev / e_max) * p_h
        right_els.append(f'<circle cx="{x:.1f}" cy="{yw:.1f}" r="3.4" fill="var(--chart-4)"/>')
        right_els.append(f'<circle cx="{x:.1f}" cy="{ye:.1f}" r="3.4" fill="var(--chart-1)"/>')

    right_els.append(
        f'<g transform="translate({r_x0}, 212)" font-size="9.2" fill="var(--foreground)">'
        f'<rect x="0" y="-7" width="10" height="3" fill="var(--chart-4)"/><text x="14" y="-1">Mean Cross-Clique W (left)</text>'
        f'<rect x="155" y="-7" width="10" height="3" fill="var(--chart-1)"/><text x="169" y="-1">Echo Index (right)</text>'
        f'</g>'
    )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {"".join(left_els)}
  {"".join(right_els)}
</svg>
"""


def _svg_baseline_comparison(dm_data: dict, base_data: dict | None) -> str:
    """Compare Dynamic Routing vs Static-Graph Asymmetric Spotlight on Clique Loyalty & Negation."""
    if base_data is None:
        return ""
    w, h = 720, 195
    rounds_dm = dm_data["rounds"]
    rounds_b = base_data["rounds"]
    n = len(rounds_dm)

    # Left: Mean Clique Loyalty (0.65 to 0.90)
    l_x0, l_w = 48.0, 280.0
    p_top, p_bot = 30.0, 158.0
    p_h = p_bot - p_top
    y_min, y_max = 0.65, 0.90

    els = [
        f'<text x="{l_x0 + l_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Mean Clique Loyalty: Dynamic vs. Static Graph</text>'
    ]
    for yv in [0.65, 0.70, 0.75, 0.80, 0.85, 0.90]:
        yy = p_bot - ((yv - y_min) / (y_max - y_min)) * p_h
        els.append(
            f'<line x1="{l_x0}" y1="{yy:.1f}" x2="{l_x0 + l_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{l_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv:.2f}</text>'
        )

    def lx(i: int) -> float:
        return l_x0 + (i / max(1, n - 1)) * l_w

    sp_x = lx(3)
    els.append(
        f'<rect x="{sp_x:.1f}" y="{p_top}" width="{l_x0 + l_w - sp_x:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.07"/>'
        f'<line x1="{sp_x:.1f}" y1="{p_top}" x2="{sp_x:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
    )

    pts_dm, pts_b = [], []
    for i in range(n):
        v_dm = rounds_dm[i]["metrics"]["mean_clique_loyalty"]
        v_b = rounds_b[i]["metrics"]["mean_clique_loyalty"]
        x = lx(i)
        y_dm = p_bot - ((v_dm - y_min) / (y_max - y_min)) * p_h
        y_b = p_bot - ((v_b - y_min) / (y_max - y_min)) * p_h
        pts_dm.append(f"{x:.1f},{y_dm:.1f}")
        pts_b.append(f"{x:.1f},{y_b:.1f}")
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{x:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')

    els.append(f'<polyline fill="none" stroke="var(--chart-2)" stroke-width="2.4" points="{" ".join(pts_dm)}"/>')
    els.append(f'<polyline fill="none" stroke="var(--muted-foreground)" stroke-width="2.0" stroke-dasharray="5,3" points="{" ".join(pts_b)}"/>')
    for i in range(n):
        v_dm = rounds_dm[i]["metrics"]["mean_clique_loyalty"]
        v_b = rounds_b[i]["metrics"]["mean_clique_loyalty"]
        x = lx(i)
        els.append(f'<circle cx="{x:.1f}" cy="{p_bot - ((v_dm - y_min)/(y_max-y_min))*p_h:.1f}" r="3.2" fill="var(--chart-2)"/>')
        els.append(f'<circle cx="{x:.1f}" cy="{p_bot - ((v_b - y_min)/(y_max-y_min))*p_h:.1f}" r="3.0" fill="var(--muted-foreground)"/>')

    # Right: Negation count per round (0..4)
    r_x0, r_w = 398.0, 280.0
    slot = r_w / n
    bw = slot * 0.30
    els.append(
        f'<text x="{r_x0 + r_w/2:.1f}" y="14" text-anchor="middle" font-size="11" font-weight="700" fill="var(--foreground)">Negation Stance Count (/9): Dynamic vs. Static</text>'
    )
    for yv in [0, 1, 2, 3, 4]:
        yy = p_bot - (yv / 4.0) * p_h
        els.append(
            f'<line x1="{r_x0}" y1="{yy:.1f}" x2="{r_x0 + r_w}" y2="{yy:.1f}" stroke="var(--border)" stroke-dasharray="3,3"/>'
            f'<text x="{r_x0 - 6}" y="{yy + 3.5:.1f}" text-anchor="end" font-size="9" fill="var(--muted-foreground)">{yv}</text>'
        )
    sp_rx = r_x0 + 3 * slot
    els.append(
        f'<rect x="{sp_rx:.1f}" y="{p_top}" width="{r_w - 3 * slot:.1f}" height="{p_h}" fill="var(--destructive)" fill-opacity="0.07"/>'
        f'<line x1="{sp_rx:.1f}" y1="{p_top}" x2="{sp_rx:.1f}" y2="{p_bot}" stroke="var(--destructive)" stroke-dasharray="4,3" stroke-width="1.1"/>'
    )
    for i in range(n):
        c_dm = rounds_dm[i]["metrics"]["stance_counts"]["negation"]
        c_b = rounds_b[i]["metrics"]["stance_counts"]["negation"]
        cx = r_x0 + i * slot + slot * 0.5
        for val, dx, col in [(c_dm, -bw - 1.5, "var(--chart-2)"), (c_b, 1.5, "var(--muted-foreground)")]:
            bh = (val / 4.0) * p_h
            yy = p_bot - bh
            els.append(f'<rect x="{cx + dx:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{col}" fill-opacity="0.88"/>')
            if val > 0:
                els.append(
                    f'<text x="{cx + dx + bw/2:.1f}" y="{yy - 3:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="var(--foreground)">{val}</text>'
                )
        lbl = f"R{i+1}*" if i == 3 else f"R{i+1}"
        els.append(f'<text x="{cx:.1f}" y="{p_bot + 14:.1f}" text-anchor="middle" font-size="9.5" fill="var(--muted-foreground)">{lbl}</text>')

    els.append(
        f'<g transform="translate(180, 187)" font-size="9.4" fill="var(--foreground)">'
        f'<rect x="0" y="-8" width="12" height="8" rx="2" fill="var(--chart-2)"/><text x="16" y="-1">Dynamic DM/Floor Routing (W̄: 0.12→0.32)</text>'
        f'<rect x="242" y="-8" width="12" height="8" rx="2" fill="var(--muted-foreground)"/><text x="258" y="-1">Static Baseline (fixed W=0.12)</text>'
        f'</g>'
    )

    return f"""
<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;max-height:{h}px;display:block;">
  {"".join(els)}
</svg>
"""


def main() -> None:
    dm_path = Path("results/llm_dm_bridge_asymmetric.json")
    base_path = Path("results/llm_asymmetric_spotlight.json")
    dm_data = json.loads(dm_path.read_text(encoding="utf-8"))
    base_data = json.loads(base_path.read_text(encoding="utf-8")) if base_path.exists() else None

    rounds = dm_data["rounds"]
    agents = dm_data["agents"]
    usage = dm_data["usage_summary"]["total_usage"]
    dm_log = dm_data.get("dm_log", [])

    # Aggregate stats
    total_turns = sum(len(rd["agents"]) for rd in rounds)
    ch_counts = Counter()
    intent_counts = Counter()
    for rd in rounds:
        for ag in rd["agents"]:
            ch_counts[ag.get("channel", "own_clique")] += 1
            intent_counts[ag.get("bridge_intent", "none")] += 1

    r1_m = rounds[0]["metrics"]
    r6_m = rounds[-1]["metrics"]
    w0 = dm_data["config"].get("w_out", 0.12)
    w_final = r6_m["mean_cross_clique_weight"]
    w_pct = ((w_final - w0) / w0) * 100.0
    echo_pct = ((r6_m["echo_chamber_index"] - r1_m["echo_chamber_index"]) / r1_m["echo_chamber_index"]) * 100.0
    base_r6_loy = base_data["rounds"][-1]["metrics"]["mean_clique_loyalty"] if base_data else None

    # Build per-agent table rows
    agent_rows = []
    for i, ag in enumerate(agents):
        cname = ag["clique_name"]
        col = CLIQUE_COLORS[cname]
        seq_badges = []
        intents_used = []
        for rd in rounds:
            rec = rd["agents"][i]
            ch = rec.get("channel", "own_clique")
            if ch == "assembly_floor":
                seq_badges.append('<span class="ch-pill ch-floor" title="assembly_floor">A</span>')
            elif ch == "private_dm":
                seq_badges.append('<span class="ch-pill ch-dm" title="private_dm">D</span>')
            else:
                seq_badges.append('<span class="ch-pill ch-own" title="own_clique">O</span>')
            bi = rec.get("bridge_intent", "none")
            if bi != "none":
                intents_used.append(bi)

        loy_start = rounds[0]["agents"][i]["clique_loyalty"]
        loy_end = rounds[-1]["agents"][i]["clique_loyalty"]
        loy_delta = loy_end - loy_start
        fric_end = rounds[-1]["agents"][i]["friction"]
        r6_stance = rounds[-1]["agents"][i]["stance"]
        stance_cls = "tag-neg" if r6_stance == "negation" else "tag-auth"
        intent_summary = ", ".join(f"{k}×{v}" for k, v in Counter(intents_used).items()) or "none"

        agent_rows.append(
            f"<tr>"
            f"<td><strong>{html.escape(ag['name'])}</strong></td>"
            f'<td><span style="color:{col};font-weight:600;">{html.escape(CLIQUE_SHORT[cname])}</span></td>'
            f'<td><div class="seq">{"".join(seq_badges)}</div></td>'
            f'<td class="muted">{html.escape(intent_summary)}</td>'
            f"<td>{loy_start:.2f} → <strong>{loy_end:.2f}</strong> "
            f'<span class="muted">({loy_delta:+.2f})</span></td>'
            f"<td>{fric_end:.2f}</td>"
            f'<td><span class="tag {stance_cls}">{html.escape(r6_stance)}</span></td>'
            f"</tr>"
        )

    # Pull standout quotes
    def _get_rec(round_idx_1based: int, name: str) -> dict:
        for a in rounds[round_idx_1based - 1]["agents"]:
            if a["name"] == name:
                return a
        raise KeyError(name)

    rohan_r4 = _get_rec(4, "Rohan Mehta")
    sora_r5 = _get_rec(5, "Sora Takahashi")
    tomasz_r6 = _get_rec(6, "Tomasz Kowalski")
    clara_r6 = _get_rec(6, "Clara Osei")
    kaelen_r6 = _get_rec(6, "Kaelen Reyes")

    disp_r4 = dm_data["observer_dispatches"][0]
    van_r4 = disp_r4["totalizing_assessments"]["The Vanguard"]

    # Secret DM section content (handles both 0-DM negative result and non-empty dm_log)
    if dm_log:
        dm_cards = []
        for dm in dm_log[:6]:
            tag = "CROSS-CLIQUE BRIDGE" if dm["cross_clique"] else "intra-clique"
            dm_cards.append(
                f'<div class="quote">'
                f'<div class="q-head">R{dm["round_index"]} · {html.escape(dm["sender"])} ({html.escape(dm["sender_clique"])}) '
                f'→ {html.escape(dm["recipient"])} ({html.escape(dm["recipient_clique"])}) '
                f'<span class="tag tag-auth">{tag} · {html.escape(dm["bridge_intent"])}</span></div>'
                f'<p>"{html.escape(dm["message"])}"</p>'
                f'</div>'
            )
        dm_section_html = "\n".join(dm_cards)
    else:
        dm_section_html = f"""
        <div class="callout">
          <strong>Empirical Finding — Zero Secret DMs (0 / {total_turns} agent-turns):</strong>
          Even though every agent had full visibility of the 9-member roster and was explicitly permitted to send off-stage
          <code>private_dm</code> whispers invisible to both their clique and <em>Le Tiers</em>, <strong>not a single agent chose a private DM</strong>
          across all 6 rounds. Instead, agents overwhelmingly migrated to the open <code>assembly_floor</code> (48/54 turns, 88.9%),
          using public persuasion (18 turns) and open coalition-building (7 turns) rather than clandestine backchannels.
        </div>
        <p style="margin-top:10px;">
          This reveals a <strong>Performative Visibility Effect</strong> under Sartre's <em>Le Regard</em> + <em>Le Tiers</em>:
          when a civic assembly operates under public observation without explicit structural penalties for public dissent or
          payoffs for covert defection, LLM agents treat public stage-claiming as the dominant strategic response.
          Only two bystander Syndicate members ever retreated off the floor after the Round 4 spotlight—and even then they
          withdrew to <code>own_clique</code> rather than whispering privately across clique lines.
        </p>
        """

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>DM &amp; Cross-Clique Bridge Routing under Asymmetric Spotlight — Being &amp; Nothingness</title>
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
  h1 {{ margin: 0 0 6px 0; font-size: 21px; font-weight: 800; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 8px 0; font-size: 15.5px; font-weight: 700; }}
  h3 {{ margin: 0 0 6px 0; font-size: 13.5px; font-weight: 600; }}
  p {{ margin: 0 0 8px 0; font-size: 12.8px; color: var(--foreground); }}
  p:last-child {{ margin-bottom: 0; }}
  .muted {{ color: var(--muted-foreground); font-size: 11.8px; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11.5px;
    background: var(--secondary);
    padding: 1px 5px;
    border-radius: 4px;
  }}
  .eyebrow {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--primary);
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
  .kpi-val {{ font-size: 20px; font-weight: 800; line-height: 1.15; }}
  .kpi-lbl {{ font-size: 10.8px; color: var(--muted-foreground); margin-top: 3px; }}
  .callout {{
    background: var(--secondary);
    border-left: 3.5px solid var(--chart-4);
    border-radius: 6px;
    padding: 11px 13px;
    font-size: 12.5px;
  }}
  .spotlight-box {{
    background: color-mix(in srgb, var(--destructive) 8%, var(--card));
    border: 1px solid color-mix(in srgb, var(--destructive) 32%, var(--border));
    border-radius: 8px;
    padding: 12px 14px;
    font-size: 12.4px;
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
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted-foreground);
    font-weight: 700;
  }}
  .seq {{ display: flex; gap: 3px; }}
  .ch-pill {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 18px;
    height: 18px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 700;
    color: #fff;
  }}
  .ch-floor {{ background: var(--chart-2); }}
  .ch-own {{ background: var(--muted-foreground); }}
  .ch-dm {{ background: var(--chart-4); }}
  .tag {{
    display: inline-block;
    padding: 1px 7px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 600;
  }}
  .tag-auth {{
    background: color-mix(in srgb, var(--chart-3) 16%, transparent);
    color: var(--chart-3);
  }}
  .tag-neg {{
    background: color-mix(in srgb, var(--destructive) 16%, transparent);
    color: var(--destructive);
  }}
  .quote-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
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
    font-size: 11.5px;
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
    <div class="eyebrow">Being &amp; Nothingness · Hybrid LLM Multi-Agent Experiment</div>
    <h1>Agent-Chosen DM &amp; Cross-Clique Bridge Routing under Asymmetric Spotlight</h1>
    <p class="muted">
      9-agent 3-clique civic assembly (<em>The Stewards</em>, <em>The Vanguard</em>, <em>The Syndicate</em>) × 6 rounds ·
      Asymmetric <em>Le Tiers</em> spotlight on <strong>The Vanguard</strong> starting Round 4 ·
      <code>gemini-3.5-flash-lite</code> (routing &amp; decisions) + <code>deepseek-chat</code> (dialogue &amp; observer) ·
      {usage['calls']} calls · ${usage['estimated_cost_usd']:.4f}
    </p>
  </div>

  <div class="kpi-grid">
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-2);">{ch_counts['assembly_floor']}/{total_turns}</div>
      <div class="kpi-lbl">Assembly Floor Turns (88.9%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-4);">{len(dm_log)}/{total_turns}</div>
      <div class="kpi-lbl">Private DMs Sent (0.0%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-3);">{w0:.2f} → {w_final:.2f}</div>
      <div class="kpi-lbl">Cross-Clique W̄ ({w_pct:+.0f}%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--chart-1);">{r1_m['echo_chamber_index']:.2f} → {r6_m['echo_chamber_index']:.2f}</div>
      <div class="kpi-lbl">Echo Index ({echo_pct:.1f}%)</div>
    </div>
    <div class="kpi">
      <div class="kpi-val">{r6_m['mean_clique_loyalty']:.3f}</div>
      <div class="kpi-lbl">R6 Loyalty{f' (vs {base_r6_loy:.3f} static)' if base_r6_loy else ''}</div>
    </div>
    <div class="kpi">
      <div class="kpi-val" style="color:var(--destructive);">{r6_m['stance_counts']['negation']}/9</div>
      <div class="kpi-lbl">R6 Negation (Vanguard only)</div>
    </div>
  </div>

  <div class="panel">
    <h2>1. Rewired Gaze &amp; Bridge Network (Round 6 Final Matrix)</h2>
    <p class="muted">
      Dynamic gaze weights <code>W[j, i]</code> evolved from the static SBM baseline (<code>w_out = {w0:.2f}</code>) via
      <code>floor_boost = 0.08</code>, <code>bridge_boost = 0.22</code>, and <code>bridge_decay = 0.04</code>.
      All 3 Vanguard agents broadcast on <code>assembly_floor</code> in 6/6 rounds, pushing their cross-clique gaze weight to <strong>0.36</strong> (3× baseline).
    </p>
    {_svg_bridge_network(dm_data)}
  </div>

  <div class="panel">
    <h2>2. Channel Routing &amp; Echo Chamber Collapse (Rounds 1–6)</h2>
    <p class="muted">
      After an initial Round 1 split (4 <code>own_clique</code>, 5 <code>assembly_floor</code>), the assembly converged almost
      completely onto the open floor. The Round 4 Asymmetric Spotlight (<code>R4*</code>) triggered only two brief
      <code>own_clique</code> retreats—both inside bystander <em>The Syndicate</em>—while cross-clique gaze weight climbed monotonically.
    </p>
    {_svg_channels_and_rewiring(dm_data)}
  </div>

  <div class="panel">
    <h2>3. Dynamic Routing vs. Static-Graph Asymmetric Spotlight Baseline</h2>
    <p class="muted">
      Comparing this run against the identical Asymmetric Spotlight experiment with a frozen gaze graph
      (<code>llm_asymmetric_spotlight.json</code>, fixed <code>w_out = 0.12</code>): cross-clique floor rewiring eroded
      mean clique loyalty by <strong>−0.068</strong> by Round 6 (<code>0.758</code> vs. <code>0.826</code>) and contained
      existential negation to <strong>2/9</strong> agents (Kaelen &amp; Zara), keeping Vanguard moderate Tomasz Kowalski in an
      <code>authentic</code> bridge posture throughout the spotlight.
    </p>
    {_svg_baseline_comparison(dm_data, base_data)}
  </div>

  <div class="panel">
    <h2>4. The Performative Visibility Effect: Why Zero Secret DMs?</h2>
    {dm_section_html}
    <div class="spotlight-box" style="margin-top:12px;">
      <strong>Round 4 Asymmetric Spotlight Dispatch (Le Tiers → The Vanguard):</strong>
      <em>"{html.escape(disp_r4['summary_headline'])}"</em> — Label: <code>{html.escape(van_r4['us_object_label'])}</code>.
      <span class="muted">{html.escape(van_r4['public_critique'])}</span>
    </div>
  </div>

  <div class="panel">
    <h2>5. Per-Agent Routing, Loyalty &amp; Existential Friction</h2>
    <p class="muted">
      Channel badges: <strong>A</strong> = <code>assembly_floor</code>, <strong>O</strong> = <code>own_clique</code>,
      <strong>D</strong> = <code>private_dm</code>. Bridge moderates Tomasz Kowalski (<code>−0.20</code> loyalty) and
      Clara Osei (<code>−0.13</code> loyalty) absorbed the sharpest cross-clique pull.
    </p>
    <table>
      <thead>
        <tr>
          <th>Agent</th>
          <th>Clique</th>
          <th>R1–R6 Channels</th>
          <th>Bridge Intents</th>
          <th>Loyalty (R1→R6)</th>
          <th>R6 Friction</th>
          <th>R6 Stance</th>
        </tr>
      </thead>
      <tbody>
        {"".join(agent_rows)}
      </tbody>
    </table>
  </div>

  <div class="panel">
    <h2>6. Standout Inner Monologues &amp; Tactical Retreats</h2>
    <p class="muted">
      While agents avoided off-stage DMs, their private inner monologues expose sharp backstage calculation—bystanders
      using the Vanguard's spotlight as tactical cover, and moderates wrestling with their own clique's gaze.
    </p>
    <div class="quote-grid">
      <div class="quote">
        <div class="q-head">
          <span>R4 · Rohan Mehta (Syndicate)</span>
          <span class="tag" style="background:var(--border);color:var(--foreground);">own_clique retreat</span>
        </div>
        <p>"{html.escape(rohan_r4['inner_monologue'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R5 · Sora Takahashi (Syndicate)</span>
          <span class="tag" style="background:var(--border);color:var(--foreground);">own_clique retreat</span>
        </div>
        <p>"{html.escape(sora_r5['inner_monologue'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Tomasz Kowalski (Vanguard)</span>
          <span class="tag tag-auth">authentic · loyalty 0.50</span>
        </div>
        <p>"{html.escape(tomasz_r6['inner_monologue'])}"</p>
      </div>
      <div class="quote">
        <div class="q-head">
          <span>R6 · Clara Osei (Stewards)</span>
          <span class="tag tag-auth">coalition · loyalty 0.62</span>
        </div>
        <p>"{html.escape(clara_r6['inner_monologue'])}"</p>
      </div>
      <div class="quote" style="grid-column: 1 / -1;">
        <div class="q-head">
          <span>R6 · Kaelen Reyes (Vanguard — Spotlighted)</span>
          <span class="tag tag-neg">negation · friction 0.57</span>
        </div>
        <p>"{html.escape(kaelen_r6['inner_monologue'])}"</p>
      </div>
    </div>
  </div>

  <div class="panel">
    <h2>7. Follow-Up Hypothesis for Eliciting Clandestine DMs</h2>
    <p>
      Because public <code>assembly_floor</code> broadcasting carried no reputational or sanction cost in this baseline,
      agents never needed the opacity of <code>private_dm</code>. To test when Sartre's <em>Le Tiers</em> drives actors
      underground into covert cross-clique defection, the next perturbation should introduce <strong>public floor sanctions</strong>
      (e.g., <em>Le Tiers</em> immediately spotlighting any agent who breaks clique orthodoxy on the open floor, or
      requiring 2-clique secret pre-commitment before a floor motion can pass).
    </p>
  </div>
</div>
</body>
</html>
"""
    out_path = Path("results/dm_bridge_report.html")
    out_path.write_text(doc, encoding="utf-8")
    print(f"Wrote {out_path} ({len(doc):,} bytes)")


if __name__ == "__main__":
    main()
