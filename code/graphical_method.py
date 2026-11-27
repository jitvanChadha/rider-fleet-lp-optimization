"""
graphical_method.py
-------------------
Graphical (corner-point) method for the Blinkit rider-fleet LPP.

Steps
  1. Draw each constraint as a straight line in the (x1, x2) plane.
  2. Find every intersection of two boundary lines (including the axes).
  3. Keep the intersections that satisfy ALL constraints -> corner points.
  4. Evaluate Z = 720 x1 + 750 x2 at every corner; the smallest Z is optimal.
  5. Confirm with iso-cost lines: slide Z = k towards the origin until it
     last touches the feasible region.

Outputs
  outputs/figures/fig1_graphical_method.png   feasible region, corners, iso-cost lines
  outputs/figures/fig2_big_m_path.png         path taken by the Big M simplex iterations
  outputs/tables/corner_points.csv            corner-point evaluation table
"""

import itertools
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon

from data import COST, CONSTRAINTS, COLORS, FIG_DIR, TAB_DIR, apply_style

TOL = 1e-9
LINE_COLORS = [COLORS["blue"], COLORS["orange"], COLORS["aqua"], COLORS["violet"]]
LINE_STYLES = ["-", "--", "-.", ":"]   # secondary encoding so lines never rely on colour alone


def is_feasible(p):
    x1, x2 = p
    if x1 < -TOL or x2 < -TOL:
        return False
    for c in CONSTRAINTS:
        lhs = c["a"][0] * x1 + c["a"][1] * x2
        if c["sense"] == ">=" and lhs < c["rhs"] - TOL:
            return False
        if c["sense"] == "<=" and lhs > c["rhs"] + TOL:
            return False
    return True


def corner_points():
    """Intersect every pair of boundary lines (constraints + both axes)."""
    lines = [(c["a"][0], c["a"][1], c["rhs"], c["label"]) for c in CONSTRAINTS]
    lines += [(1, 0, 0, "x1 = 0"), (0, 1, 0, "x2 = 0")]
    pts = []
    for (a1, b1, r1, n1), (a2, b2, r2, n2) in itertools.combinations(lines, 2):
        A = np.array([[a1, b1], [a2, b2]], dtype=float)
        if abs(np.linalg.det(A)) < TOL:
            continue                       # parallel lines never meet
        p = np.linalg.solve(A, [r1, r2])
        if is_feasible(p) and not any(np.allclose(p, q["p"]) for q in pts):
            pts.append({"p": p, "lines": f"{n1} ∩ {n2}"})
    # order the vertices around the centroid so they form a proper polygon
    centre = np.mean([q["p"] for q in pts], axis=0)
    pts.sort(key=lambda q: np.arctan2(q["p"][1] - centre[1], q["p"][0] - centre[0]))
    return pts


def draw_base(ax, xlim=(0, 95), ylim=(0, 95), aspect=True):
    """Constraint lines + shaded feasible region, shared by both figures."""
    x = np.linspace(0, 100, 400)
    for c, col, ls in zip(CONSTRAINTS, LINE_COLORS, LINE_STYLES):
        a1, a2, r = c["a"][0], c["a"][1], c["rhs"]
        sym = "≥" if c["sense"] == ">=" else "≤"
        coef = lambda k: "" if k == 1 else str(k)          # write "x₁" instead of "1x₁"
        eq = f"{coef(a1)}x₁ + {coef(a2)}x₂ {sym} {r}" if a1 and a2 else f"x₂ {sym} {r}"
        label = f"{c['label']}: {eq}"
        if a2 == 0:
            ax.axvline(r / a1, color=col, ls=ls, label=label)
        else:
            ax.plot(x, (r - a1 * x) / a2, color=col, ls=ls, label=label)

    pts = corner_points()
    poly = Polygon([q["p"] for q in pts], closed=True, facecolor=COLORS["blue"], alpha=0.14,
                   edgecolor=COLORS["blue"], linewidth=0)
    ax.add_patch(poly)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xlabel("x₁ = Petrol-bike riders")
    ax.set_ylabel("x₂ = EV-scooter riders")
    if aspect:
        ax.set_aspect("equal")
    return pts


def figure_graphical(pts, table):
    """(a) full view of all constraints, (b) zoom on the feasible region with corners + iso-cost lines."""
    fig, (axf, axz) = plt.subplots(1, 2, figsize=(14, 7.8), gridspec_kw={"width_ratios": [1, 1.15]})
    z_opt = table["Z (Rs)"].min()
    x = np.linspace(0, 100, 300)

    # ---------- (a) Full view -------------------------------------------------
    draw_base(axf)
    axf.plot(x, (z_opt - COST["x1"] * x) / COST["x2"], color=COLORS["red"], ls=(0, (6, 3)), lw=2,
             label=f"Iso-cost line Z = {z_opt:,.0f} (optimal)")
    best = table.loc[table["Z (Rs)"].idxmin()]
    axf.scatter(best["x1"], best["x2"], s=90, color=COLORS["red"], zorder=6,
                edgecolor=COLORS["surface"], linewidth=2)
    zx, zy = (30, 62), (18, 46)
    axf.add_patch(plt.Rectangle((zx[0], zy[0]), zx[1] - zx[0], zy[1] - zy[0], fill=False,
                                ec=COLORS["text2"], lw=1, ls="--"))
    axf.text(3, zy[0] - 5, "dashed box = panel (b)", fontsize=12, color=COLORS["text2"])
    axf.set_title("(a) All constraints, full view", loc="left", fontsize=15)
    handles, labels = axf.get_legend_handles_labels()

    # ---------- (b) Zoom on the feasible region ------------------------------
    draw_base(axz, xlim=zx, ylim=zy)
    for k, alpha, lw in [(57_000, 0.55, 1.3), (59_500, 0.3, 1.3)]:
        axz.plot(x, (k - COST["x1"] * x) / COST["x2"], color=COLORS["red"], ls=(0, (6, 3)),
                 lw=lw, alpha=alpha)
    axz.plot([], [], color=COLORS["red"], ls=(0, (6, 3)), lw=1.3, alpha=0.45,
             label="Higher iso-cost lines (Z = 57,000 and 59,500)")
    axz.plot(x, (z_opt - COST["x1"] * x) / COST["x2"], color=COLORS["red"], ls=(0, (6, 3)), lw=2)
    axz.annotate("", xy=(37.5, 31.5), xytext=(42.5, 36.3),
                 arrowprops=dict(arrowstyle="-|>", color=COLORS["red"], lw=1.4))
    axz.text(31.2, 26.5, "Iso-cost line slides toward\nthe origin; last feasible\ncontact = corner A",
             fontsize=12, color=COLORS["text2"])

    cx, cy = np.mean([q["p"] for q in pts], axis=0)
    axz.annotate("Feasible\nregion", xy=(cx, cy), xytext=(54.5, 33), ha="left", va="center",
                 fontsize=14, color=COLORS["blue"], fontweight="bold",
                 arrowprops=dict(arrowstyle="-", color=COLORS["blue"], lw=1.2))

    offsets = {"A": (-11, -3.0), "B": (1.2, 1.4), "C": (0.8, 0.9), "D": (-8, -3.4)}
    for _, row in table.iterrows():
        x1, x2 = row["x1"], row["x2"]
        optimal = row["Optimal?"] == "Yes"
        axz.scatter(x1, x2, s=120 if optimal else 60, zorder=6,
                    color=COLORS["red"] if optimal else COLORS["text"],
                    edgecolor=COLORS["surface"], linewidth=2)
        dx, dy = offsets[row["Point"]]
        tag = "  OPTIMAL" if optimal else ""
        axz.text(x1 + dx, x2 + dy, f"{row['Point']} ({x1:g}, {x2:g}){tag}\nZ = ₹{row['Z (Rs)']:,.0f}",
                 fontsize=12.5, color=COLORS["text"], fontweight="bold" if optimal else "normal")
    axz.set_title("(b) Zoom: feasible region and corner points", loc="left", fontsize=15)

    fig.suptitle("Graphical method: Blinkit evening-peak rider fleet", x=0.01, ha="left",
                 fontweight="bold", fontsize=17)
    h2, l2 = axz.get_legend_handles_labels()
    extra = [(h, l) for h, l in zip(h2, l2) if l.startswith("Higher")]
    handles += [h for h, _ in extra]
    labels += [l for _, l in extra]
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=13, bbox_to_anchor=(0.5, 0.005))
    fig.tight_layout(rect=(0, 0.125, 1, 0.97))
    fig.savefig(FIG_DIR / "fig1_graphical_method.png")
    plt.close(fig)


def figure_big_m_path(pts):
    path_file = TAB_DIR / "big_m_path.json"
    if not path_file.exists():
        print("Run big_m_method.py first to create big_m_path.json")
        return
    path = json.loads(path_file.read_text(encoding="utf-8"))

    fig, ax = plt.subplots(figsize=(9.6, 8.6))
    draw_base(ax)
    xs = [p["x1"] for p in path]
    ys = [p["x2"] for p in path]
    for i in range(len(path) - 1):
        ax.annotate("", xy=(xs[i + 1], ys[i + 1]), xytext=(xs[i], ys[i]),
                    arrowprops=dict(arrowstyle="-|>", color=COLORS["red"], lw=2,
                                    shrinkA=6, shrinkB=6))
    notes = {
        0: "Tableau 0: (0, 0)\nA₁, A₂ basic, Z = 1275M\n(penalty active)",
        1: "Tableau 1: (69.44, 0)\nx₁ replaces A₁\nZ = 50000 + 25M\nA₂ still basic",
        2: "Tableau 2: (50, 25)  OPTIMAL\nx₂ replaces A₂\nZ = ₹54,750\nall artificials removed",
    }
    offsets = {0: (2, 3), 1: (-36, 3), 2: (8, 4)}
    for p in path:
        i = p["iteration"]
        last = i == len(path) - 1
        ax.scatter(p["x1"], p["x2"], s=110 if last else 70, zorder=6,
                   color=COLORS["red"] if last else COLORS["text"],
                   edgecolor=COLORS["surface"], linewidth=2, clip_on=False)
        dx, dy = offsets.get(i, (3, 3))
        ax.text(p["x1"] + dx, p["x2"] + dy, notes.get(i, f"Tableau {i}"), fontsize=12,
                color=COLORS["text"], fontweight="bold" if last else "normal")

    ax.set_title("Path of the Big M simplex iterations", loc="left")
    ax.legend(loc="upper right", fontsize=12)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_big_m_path.png")
    plt.close(fig)


def main():
    apply_style()
    pts = corner_points()
    names = ["A", "B", "C", "D"]
    # name corners in a fixed, readable order: A = optimum region first by Z
    rows = []
    for q in pts:
        x1, x2 = q["p"]
        rows.append({"x1": round(x1, 2), "x2": round(x2, 2), "Formed by": q["lines"],
                     "Z (Rs)": round(COST["x1"] * x1 + COST["x2"] * x2, 2)})
    table = pd.DataFrame(rows)
    # Label corners A, B, C, D anticlockwise starting from the bottom-left (optimal) corner
    table = table.sort_values(["x2", "x1"]).reset_index(drop=True)
    order = [0, 1]  # bottom two corners (x2 = 25)
    top = table.iloc[2:].sort_values("x1", ascending=False).index.tolist()
    table = table.loc[order + top].reset_index(drop=True)
    table.insert(0, "Point", names[:len(table)])
    table["Optimal?"] = np.where(table["Z (Rs)"] == table["Z (Rs)"].min(), "Yes", "No")

    print("CORNER-POINT EVALUATION (Graphical Method)")
    print(table.to_string(index=False))
    best = table.loc[table["Z (Rs)"].idxmin()]
    print(f"\nOptimal corner {best['Point']}: x1 = {best['x1']:g}, x2 = {best['x2']:g}, "
          f"Z = Rs {best['Z (Rs)']:,.0f}")
    table.to_csv(TAB_DIR / "corner_points.csv", index=False)

    figure_graphical(pts, table)
    figure_big_m_path(pts)
    print(f"Saved figures to {FIG_DIR}")


if __name__ == "__main__":
    main()
