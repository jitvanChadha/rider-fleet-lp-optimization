"""
diagrams.py
-----------
Builds the report's schematic diagrams with the "diagram-design" skill
(github.com/cathrynlavery/diagram-design): self-contained HTML + inline SVG in
its editorial design system, then rasterises each SVG to PNG for the report.

  Figure 5  Methodology    -> skill type "Steps"     (one rail, one focal stage)
  Figure 6  Big M algorithm -> skill type "Flowchart" (oval = start/end, rect = step,
                                                       diamond = decision, coral = path to optimum)

Design-system rules applied from the skill
  * default skin: paper #f5f5f5, ink #2d3142, muted #4f5d75, accent #bf4520
  * Instrument Serif title, Geist 600 names, Geist Mono sublabels / labels
  * accent on at most 2 elements, orthogonal connectors only, labels on paper masks,
    arrows drawn before boxes, every coordinate on the 4px grid
  * type ramp enlarged (above the skill's "presentation" ramp) so text stays
    readable once the figure is scaled down to A4 report width

Rendering uses Playwright with the Microsoft Edge browser that ships with Windows.

Outputs
  outputs/diagrams/fig5_methodology.html , outputs/figures/fig5_methodology.png
  outputs/diagrams/fig6_big_m_flowchart.html , outputs/figures/fig6_big_m_flowchart.png
"""

from pathlib import Path

from data import FIG_DIR, ROOT

DIAGRAM_DIR = ROOT / "outputs" / "diagrams"
DIAGRAM_DIR.mkdir(parents=True, exist_ok=True)

# ---- skill tokens (references/style-guide.md, default skin) -----------------
PAPER, INK, MUTED, SOFT = "#f5f5f5", "#2d3142", "#4f5d75", "#5a6580"
ACCENT, ACCENT_TINT = "#bf4520", "rgba(191,69,32,0.08)"
RULE, RULE_SOLID = "rgba(45,49,66,0.12)", "#bfc0c0"
SANS = "'Geist', system-ui, sans-serif"
MONO = "'Geist Mono', ui-monospace, monospace"
SERIF = "'Instrument Serif', 'Noto Serif', serif"

# ---- enlarged type ramp (px in the SVG viewBox) -----------------------------
NAME, SUB, LABEL, NUMBER, LEGEND = 24, 18, 15, 18, 16

FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1'
             '&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500;600&display=swap" '
             'rel="stylesheet">')


def page(slug, eyebrow, title, width, height, desc, body):
    """Wrap an SVG body in the skill's minimal-light template."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  {FONT_LINK}
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: {SANS}; background: {PAPER}; color: {INK}; padding: 3rem 2rem;
           display: flex; justify-content: center; }}
    .frame {{ max-width: {width + 40}px; width: 100%; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    .eyebrow {{ font-family: {MONO}; font-size: 0.72rem; font-weight: 500; letter-spacing: 0.18em;
               text-transform: uppercase; color: {MUTED}; margin-bottom: 0.5rem; }}
    h1 {{ font-family: {SERIF}; font-size: 2.2rem; font-weight: 400; letter-spacing: -0.02em;
         line-height: 1.15; margin-bottom: 1.5rem; }}
    svg {{ width: 100%; min-width: {width}px; display: block; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="frame">
    <p class="eyebrow">{eyebrow}</p>
    <h1>{title}</h1>
    <div class="diagram-container">
      <svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img"
           aria-labelledby="{slug}-title {slug}-desc">
        <title id="{slug}-title">{title}</title>
        <desc id="{slug}-desc">{desc}</desc>
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUTED}"/></marker>
          <marker id="arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACCENT}"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="{PAPER}"/>
{body}
      </svg>
    </div>
  </div>
</body>
</html>
"""


def text(x, y, s, size, fill=INK, family=SANS, weight=None, anchor="middle", extra=""):
    w = f' font-weight="{weight}"' if weight else ""
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}"{w} '
            f'font-family="{family}" text-anchor="{anchor}"{extra}>{s}</text>')


# =============================================================================
# Figure 5 - Methodology (type: Steps)
# =============================================================================
STEPS = [
    {"slug": "frame", "title": "Frame", "lines": ["Koramangala store", "6-10 PM peak data"],
     "icon": '<path d="M3 10a7 7 0 1 0 14 0a7 7 0 1 0 -14 0"/><path d="M21 21l-6 -6"/>'},          # search
    {"slug": "formulate", "title": "Formulate", "lines": ["Min 720x₁ + 750x₂", "4 constraints"],
     "icon": '<path d="M14 3v4a1 1 0 0 0 1 1h4"/><path d="M17 21h-10a2 2 0 0 1 -2 -2v-14a2 2 0 0 1 2 -2h7l5 5v11a2 2 0 0 1 -2 2"/>'},  # file
    {"slug": "solve", "title": "Solve", "lines": ["Graphical method", "+ Big M simplex"], "focal": True,
     "icon": '<path d="M5 7l5 5l-5 5"/><path d="M12 19l7 0"/>'},                                    # terminal
    {"slug": "verify", "title": "Verify & test", "lines": ["PuLP, SciPy and", "sensitivity runs"],
     "icon": ('<path d="M20 8.04l-12.122 12.124a2.857 2.857 0 1 1 -4.041 -4.04l12.122 -12.124"/>'
              '<path d="M7 13h8"/><path d="M19 15l1.5 1.6a2 2 0 1 1 -3 0l1.5 -1.6"/><path d="M15 3l6 6"/>')},  # test
    {"slug": "decide", "title": "Decide", "lines": ["50 petrol + 25 EV", "₹54,750 per shift"],
     "icon": ('<path d="M5 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0"/><path d="M3 21v-2a4 4 0 0 1 4 -4h4a4 4 0 0 1 4 4v2"/>'
              '<path d="M16 3.13a4 4 0 0 1 0 7.75"/><path d="M21 21v-2a4 4 0 0 0 -3 -3.85"/>')},    # users
]


def steps_diagram():
    W, H = 1220, 380
    stage_w, outer = 228, 40
    start_x = (W - stage_w * len(STEPS)) // 2          # 40
    rail_y, rail_h, r = 140, 64, 44
    cy = rail_y + rail_h // 2                           # 172
    parts = []

    # rail segments (order is shown by the rail itself: no arrows between stages)
    parts.append('<g aria-hidden="true">')
    for i, s in enumerate(STEPS):
        x = start_x + i * stage_w
        fill = ACCENT_TINT if s.get("focal") else ("rgba(45,49,66,0.05)" if i % 2 == 0 else "rgba(45,49,66,0.09)")
        extra = ' data-focal="true"' if s.get("focal") else ""
        parts.append(f'<rect x="{x}" y="{rail_y}" width="{stage_w}" height="{rail_h}" fill="{fill}" '
                     f'data-role="rail" data-step="{s["slug"]}" data-index="{i + 1}"{extra}/>')
        if s.get("focal"):
            parts.append(f'<line x1="{x}" y1="{rail_y}" x2="{x + stage_w}" y2="{rail_y}" stroke="{ACCENT}" stroke-width="1.5"/>')
            parts.append(f'<line x1="{x}" y1="{rail_y + rail_h}" x2="{x + stage_w}" y2="{rail_y + rail_h}" stroke="{ACCENT}" stroke-width="1.5"/>')
    parts.append("</g>")

    # numbers + guides
    parts.append(f'<g font-family="{MONO}" font-size="{NUMBER}" font-weight="600" letter-spacing="0.14em" text-anchor="middle">')
    for i, s in enumerate(STEPS):
        cx = start_x + i * stage_w + stage_w // 2
        col = ACCENT if s.get("focal") else MUTED
        guide = ACCENT if s.get("focal") else RULE_SOLID
        parts.append(f'<text x="{cx}" y="72" fill="{col}" data-role="number" data-step="{s["slug"]}">{i + 1:02d}</text>'
                     f'<line x1="{cx}" y1="88" x2="{cx}" y2="124" stroke="{guide}" stroke-width="1.5"/>')
    parts.append("</g>")

    # medallions (opaque paper circle first so the rail does not show through)
    parts.append('<g aria-hidden="true" stroke-width="1.5">')
    for i, s in enumerate(STEPS):
        cx = start_x + i * stage_w + stage_w // 2
        if s.get("focal"):
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PAPER}" stroke="none"/>')
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ACCENT_TINT}" stroke="{ACCENT}" '
                         f'data-role="medallion" data-step="{s["slug"]}" data-focal="true"/>')
        else:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PAPER}" stroke="{INK}" '
                         f'data-role="medallion" data-step="{s["slug"]}"/>')
    parts.append("</g>")

    # icons (Tabler line icons from primitive-icons.md), 24px scaled x1.5 = 36px
    parts.append('<g aria-hidden="true" fill="none" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">')
    for i, s in enumerate(STEPS):
        cx = start_x + i * stage_w + stage_w // 2
        col = ACCENT if s.get("focal") else INK
        parts.append(f'<g transform="translate({cx - 18} {cy - 18}) scale(1.5)" stroke="{col}">{s["icon"]}</g>')
    parts.append("</g>")

    # copy block: title + two short description lines
    for i, s in enumerate(STEPS):
        cx = start_x + i * stage_w + stage_w // 2
        tcol = ACCENT if s.get("focal") else INK
        parts.append(text(cx, 276, s["title"], 26, tcol, SANS, 600))
        for j, line in enumerate(s["lines"]):
            parts.append(text(cx, 316 + j * 28, line, SUB, MUTED, MONO))

    body = "\n".join("        " + p for p in parts)
    html = page("fig5-methodology", "Steps · OR mini project", "Project methodology", W, H,
                "Five equal stages from framing the Blinkit rider problem to the fleet decision; "
                "solving by the graphical and Big M methods is the focal stage.", body)
    return html


# =============================================================================
# Figure 6 - Big M algorithm (type: Flowchart)
# =============================================================================
def box(x, y, w, h, name, subs, kind="step", focal=False):
    """kind: 'step' (rect rx=6) or 'term' (oval rx=24)."""
    rx = 24 if kind == "term" else 6
    if focal:
        fill, stroke = ACCENT_TINT, ACCENT
    elif kind == "term":
        fill, stroke = "rgba(45,49,66,0.03)", "rgba(45,49,66,0.45)"
    else:
        fill, stroke = "#ffffff", INK
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{PAPER}"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>']
    cx = x + w // 2
    block = NAME + len(subs) * 28
    top = y + (h - block) // 2 + NAME - 4
    out.append(text(cx, top, name, NAME, INK, SANS, 600))
    for j, sline in enumerate(subs):
        out.append(text(cx, top + 30 + j * 26, sline, SUB, MUTED, MONO))
    return out


def diamond(cx, cy, hw, hh, lines):
    pts = f"{cx},{cy - hh} {cx + hw},{cy} {cx},{cy + hh} {cx - hw},{cy}"
    out = [f'<polygon points="{pts}" fill="#ffffff" stroke="{INK}" stroke-width="1.5"/>']
    for j, line in enumerate(lines):
        out.append(text(cx, cy - 6 + j * 30, line, NAME, INK, SANS, 600))
    return out


def label(x, y, s, w, color=MUTED, anchor="middle"):
    """Arrow label on an opaque paper mask (x, y = text anchor point)."""
    mx = x - w // 2 if anchor == "middle" else (x - w if anchor == "end" else x)
    return [f'<rect x="{mx - 4}" y="{y - 16}" width="{w + 8}" height="22" rx="2" fill="{PAPER}"/>',
            text(x, y, s, LABEL, color, MONO, 500, anchor, ' letter-spacing="0.12em"')]


def flowchart_diagram():
    W, H = 1184, 904
    sx, sw = 180, 300                # spine boxes: x 180-480, centre 330
    scx = sx + sw // 2
    d1 = (scx, 512)                  # decision 1 centre
    d2 = (720, 512)                  # decision 2 centre
    hw, hh = 160, 88
    arrows, nodes = [], []

    def line(x1, y1, x2, y2, accent=False):
        col, m = (ACCENT, "arrow-accent") if accent else (MUTED, "arrow")
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2" marker-end="url(#{m})"/>'

    # ---- arrows first (behind nodes) ----
    arrows.append(line(scx, 144, scx, 178))                       # start -> initial tableau
    arrows.append(line(scx, 264, scx, 298))                       # initial -> compute
    arrows.append(line(scx, 384, scx, 422))                       # compute -> decision 1
    arrows.append(line(scx, d1[1] + hh, scx, 650))                # D1 NO -> pivot
    arrows.append(line(d1[0] + hw, d1[1], d2[0] - hw - 2, d2[1])) # D1 YES -> D2
    arrows.append(line(d2[0] + hw, d2[1], 934, d2[1]))            # D2 YES -> infeasible
    arrows.append(line(d2[0], d2[1] + hh, d2[0], 650, accent=True))  # D2 NO -> optimal (path to optimum)
    # loop: pivot left edge -> left gutter -> up -> compute left edge (orthogonal, r = 8 corners)
    arrows.append(f'<path d="M{sx} 708 H144 Q136 708 136 700 V350 Q136 342 144 342 H{sx - 2}" fill="none" '
                  f'stroke="{MUTED}" stroke-width="2" marker-end="url(#arrow)"/>')

    # ---- arrow labels on paper masks ----
    labels = []
    labels += label(scx + 14, 632, "NO", 26, MUTED, "start")
    labels += label((d1[0] + hw + d2[0] - hw) // 2, d1[1] - 12, "YES", 36)
    labels += label((d2[0] + hw + 934) // 2, d2[1] - 12, "YES", 36)
    labels += label(d2[0] + 14, 632, "NO", 26, ACCENT, "start")
    labels += label(124, 530, "REPEAT", 66, MUTED, "end")

    # ---- nodes ----
    nodes += box(sx, 32, sw, 112, "Standard form", ["add slack + surplus", "artificial A₁ A₂ (+M)"], "term")
    nodes += box(sx, 180, sw, 84, "Initial tableau", ["basis A₁ A₂ s₃ s₄"])
    nodes += box(sx, 300, sw, 84, "Compute Cj − Zj", ["kept as a + bM"])
    nodes += diamond(*d1, hw, hh, ["All Cj − Zj", "≥ 0 ?"])
    nodes += box(sx, 652, sw, 112, "Pivot", ["enter: most negative", "leave: minimum ratio"])
    nodes += diamond(*d2, hw, hh, ["Artificial in", "basis > 0 ?"])
    nodes += box(936, 472, 208, 80, "Infeasible", ["no feasible plan"], "term")
    nodes += box(560, 652, 320, 112, "Optimal solution", ["x₁ = 50, x₂ = 25", "Z = ₹54,750 per shift"],
                 "term", focal=True)

    # ---- legend: horizontal strip at the bottom ----
    lg = [f'<line x1="40" y1="804" x2="{W - 40}" y2="804" stroke="{RULE}" stroke-width="1"/>',
          text(40, 836, "LEGEND · SHAPE CARRIES TYPE", 14, MUTED, MONO, 500, "start", ' letter-spacing="0.18em"')]
    ly = 872
    lg.append(f'<rect x="40" y="{ly - 14}" width="36" height="20" rx="10" fill="rgba(45,49,66,0.03)" stroke="rgba(45,49,66,0.45)" stroke-width="1.5"/>')
    lg.append(text(88, ly + 2, "Start / end", LEGEND, MUTED, SANS, None, "start"))
    lg.append(f'<rect x="232" y="{ly - 14}" width="36" height="20" rx="3" fill="#ffffff" stroke="{INK}" stroke-width="1.5"/>')
    lg.append(text(280, ly + 2, "Step", LEGEND, MUTED, SANS, None, "start"))
    lg.append(f'<polygon points="360,{ly - 4} 380,{ly - 16} 400,{ly - 4} 380,{ly + 8}" fill="#ffffff" stroke="{INK}" stroke-width="1.5"/>')
    lg.append(text(412, ly + 2, "Decision", LEGEND, MUTED, SANS, None, "start"))
    lg.append(f'<line x1="520" y1="{ly - 4}" x2="560" y2="{ly - 4}" stroke="{ACCENT}" stroke-width="2" marker-end="url(#arrow-accent)"/>')
    lg.append(text(572, ly + 2, "Path to the optimum", LEGEND, MUTED, SANS, None, "start"))
    lg.append(text(W - 40, ly + 2, "Blinkit LPP: optimum reached after 2 pivots", LEGEND, MUTED, SERIF, None, "end",
                   ' font-style="italic"'))

    body = "\n".join("        " + p for p in arrows + labels + nodes + lg)
    html = page("fig6-big-m", "Flowchart · Big M method", "Big M simplex algorithm", W, H,
                "The Big M algorithm: build the tableau with artificial variables, test Cj − Zj, pivot until "
                "optimal, then check that no artificial variable remains positive.", body)
    return html


# =============================================================================
# Render to PNG (skill: export the <svg> node only, via a headless browser)
# =============================================================================
def render(html_path: Path, png_path: Path, scale=3):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge")
        except Exception:
            browser = p.chromium.launch()
        page_ = browser.new_page(device_scale_factor=scale, viewport={"width": 1400, "height": 1000})
        page_.goto(html_path.resolve().as_uri(), wait_until="domcontentloaded")
        try:
            page_.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            print("warning: web fonts slow to load; rendering with fallback fonts")
        page_.evaluate("document.fonts.ready")
        page_.locator("svg").first.screenshot(path=str(png_path))
        browser.close()


def main():
    for name, builder in [("fig5_methodology", steps_diagram), ("fig6_big_m_flowchart", flowchart_diagram)]:
        html_path = DIAGRAM_DIR / f"{name}.html"
        html_path.write_text(builder(), encoding="utf-8")
        png_path = FIG_DIR / f"{name}.png"
        render(html_path, png_path)
        print(f"Saved {html_path.name} and {png_path}")


if __name__ == "__main__":
    main()
