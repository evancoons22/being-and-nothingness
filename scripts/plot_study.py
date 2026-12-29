"""Draw docs/study_effects.svg (static) and results/study/effects.html (interactive)."""

import json
from html import escape
from pathlib import Path

LABELS = {
    "H1": "Watched vs no reporter", "H2": "Possibly watched vs no reporter",
    "H3": "Criticised as a block: them", "H4": "Criticised as a block: the others",
    "H5": "Others praised: the praised", "H6": "Block vs one-by-one criticism",
    "H7": "Seen as follower vs independent", "H8": "Not told how others see you",
    "H9": "Secret vs open ballot", "H10": "After the reporter leaves",
}


def panel(rows, title, unit, span, ticks, scale, ink, muted, grid, mark, surface, x0=0.0):
    left, right, top, step = 196, 344, 44, 27
    x = lambda v: left + (v + span) / (2 * span) * (right - left)
    bottom = top + step * len(rows)
    out = [f'<g transform="translate({x0},0)" font-size="11.5" fill="{ink}"><text x="0" y="14" font-size="13" font-weight="600">{title}</text>'
           f'<text x="0" y="30" fill="{muted}">{unit}</text>']
    for t in ticks:
        out.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top}" y2="{bottom}" stroke="{muted if t == 0 else grid}"/>'
                   f'<text x="{x(t):.1f}" y="{bottom + 15}" text-anchor="middle" fill="{muted}">{t:+g}</text>'.replace("+0<", "0<"))
    for i, r in enumerate(rows):
        y, d, lo, hi, solid = top + step * (i + .5), r["diff"] * scale, r["lo"] * scale, r["hi"] * scale, r["p_holm"] < .05
        tip = f'{LABELS[r["name"]]}: {d:+.1f} (95% interval {lo:+.1f} to {hi:+.1f}), corrected p = {r["p_holm"]:.3f}'
        out.append(f'<g><title>{escape(tip)}</title><rect x="0" y="{y - step / 2:.1f}" width="350" height="{step}" fill="transparent"/>'
                   f'<text x="0" y="{y + 4:.1f}">{LABELS[r["name"]]}</text>'
                   f'<line x1="{x(lo):.1f}" x2="{x(hi):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{mark}" stroke-width="2"/>'
                   f'<circle cx="{x(d):.1f}" cy="{y:.1f}" r="4.5" fill="{mark if solid else surface}" stroke="{mark}" stroke-width="2"/></g>')
    return "".join(out) + "</g>", bottom + 24


def main():
    o = json.loads(Path("results/study/analysis.json").read_text())["outcomes"]
    spec = [(o["unity"][:10], "How they voted", "Bloc voting, change in percentage points", 32, (-30, 0, 30), 100),
            (o["freedom"][:10], "How it felt", "Felt freedom (0-10 scale), change in points", 3, (-3, 0, 3), 1)]
    key = "Filled dot: survives correction for ten tests. Hollow dot: does not. Lines: 95% intervals, 18 replicates."
    colors = dict(ink="#1a1a1a", muted="#666", grid="#ddd", mark="#2a78d6", surface="#fff")
    parts = [panel(*s, **colors, x0=16 + 380 * i) for i, s in enumerate(spec)]
    h = parts[0][1]
    Path("docs/study_effects.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {h + 40}" font-family="system-ui,sans-serif"><rect width="100%" height="100%" fill="#fff"/>'
        f'<g transform="translate(0,12)">{parts[0][0]}{parts[1][0]}<text x="16" y="{h + 14}" font-size="11.5" fill="#666">{key}</text></g></svg>')
    theme = dict(ink="var(--foreground)", muted="var(--muted-foreground)", grid="var(--border)", mark="var(--chart-1)", surface="var(--background)")
    figs = "".join(f'<svg viewBox="0 0 352 {h}" role="img" aria-label="{s[1]}">{panel(*s, **theme)[0]}</svg>' for s in spec)
    Path("results/study/effects.html").write_text(
        "<!doctype html><meta charset=utf-8><style>body{margin:0;font-family:var(--font-sans)}.f{display:flex;flex-wrap:wrap;gap:16px}"
        ".f svg{flex:1 1 320px;min-width:0;max-width:440px}p{font-size:12px;color:var(--muted-foreground);margin:8px 0 0}</style>"
        f'<div class=f>{figs}</div><p>{key}</p>')


if __name__ == "__main__":
    main()
