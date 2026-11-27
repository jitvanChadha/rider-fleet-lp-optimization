"""
sensitivity_analysis.py
-----------------------
Post-optimality (what-if) analysis for the Blinkit rider-fleet LPP.
Every scenario re-solves the LPP with PuLP, so results are exact, not approximations.

  1. Ranging of the objective coefficients  (how far can costs move before the plan changes?)
  2. Ranging of the right-hand sides        (demand and EV commitment)
  3. EV productivity                         (orders per EV rider per shift)
  4. Managerial scenarios                    (rain surge, fuel price rise, cheaper swaps, policy changes)

Outputs
  outputs/figures/fig3_sensitivity.png
  outputs/figures/fig4_scenarios.png
  outputs/tables/sensitivity_ranges.csv
  outputs/tables/scenarios.csv
"""

import copy

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data import (COST, CONSTRAINTS, ORDERS_PER_SHIFT, COLORS, FIG_DIR, TAB_DIR, apply_style)
from lp_model_pulp import solve


def with_rhs(name, value, base=None):
    """Return a copy of the constraints with one right-hand side changed."""
    cons = copy.deepcopy(base or CONSTRAINTS)
    for c in cons:
        if c["name"] == name:
            c["rhs"] = value
    return cons


def with_coef(name, a, base=None):
    cons = copy.deepcopy(base or CONSTRAINTS)
    for c in cons:
        if c["name"] == name:
            c["a"] = a
    return cons


def sweep(values, make_problem):
    """Solve the LPP for every value; make_problem(v) -> (cost, constraints)."""
    rows = []
    for v in values:
        cost, cons = make_problem(v)
        r = solve(cost, cons)
        rows.append({"value": v, "status": r["status"],
                     "x1": r.get("x1", np.nan), "x2": r.get("x2", np.nan), "Z": r.get("Z", np.nan)})
    return pd.DataFrame(rows)


def optimal_range(df, base_x1, base_x2):
    """Range of the swept parameter over which the base plan (50, 25) stays optimal."""
    ok = df[(df["status"] == "Optimal") & np.isclose(df["x1"], base_x1) & np.isclose(df["x2"], base_x2)]
    return ok["value"].min(), ok["value"].max()


def main():
    apply_style()
    base = solve()
    bx1, bx2, bZ = base["x1"], base["x2"], base["Z"]
    print(f"Base plan: x1 = {bx1:g}, x2 = {bx2:g}, Z = Rs {bZ:,.0f}\n")

    # ------------------------------------------------------------------ 1. cost ranging
    c2_vals = np.round(np.arange(450, 1001, 1), 2)
    df_c2 = sweep(c2_vals, lambda v: ({"x1": COST["x1"], "x2": v}, CONSTRAINTS))
    c1_vals = np.round(np.arange(500, 1101, 1), 2)
    df_c1 = sweep(c1_vals, lambda v: ({"x1": v, "x2": COST["x2"]}, CONSTRAINTS))
    lo2, hi2 = optimal_range(df_c2, bx1, bx2)
    lo1, hi1 = optimal_range(df_c1, bx1, bx2)

    # analytical check at corner A (binding: demand and EV minimum)
    #   c must lie in the cone of (18, 14) and (0, 1):  c2 >= (14/18) * c1
    c2_break = 14 / 18 * COST["x1"]
    c1_break = 18 / 14 * COST["x2"]

    # ------------------------------------------------------------------ 2. RHS ranging
    d_vals = np.arange(400, 1461, 5)
    df_d = sweep(d_vals, lambda v: (COST, with_rhs("C1_Demand", v)))
    feas_d = df_d[df_d["status"] == "Optimal"]
    max_demand = feas_d["value"].max()
    e_vals = np.arange(0, 51, 1)
    df_e = sweep(e_vals, lambda v: (COST, with_rhs("C2_EV_Min", v)))

    # Shadow-price validity range for demand: plan keeps the same binding set while x1 + x2 <= 80
    #   x1 = (D - 14*25)/18 >= 0  and  x1 + 25 <= 80  ->  350 <= D <= 1340
    d_lo, d_hi = 14 * 25, 18 * 55 + 14 * 25

    # ------------------------------------------------------------------ 3. EV productivity
    q_vals = np.round(np.arange(12, 24.001, 0.05), 2)
    df_q = sweep(q_vals, lambda v: (COST, with_coef("C1_Demand", (ORDERS_PER_SHIFT["x1"], v))))
    q_break = COST["x2"] / (COST["x1"] / ORDERS_PER_SHIFT["x1"])   # EV cost/order = petrol cost/order

    ranges = pd.DataFrame([
        {"Parameter": "Petrol rider cost c1 (Rs/shift)", "Current": COST["x1"],
         "Plan (50, 25) stays optimal for": f"up to Rs {c1_break:,.2f}",
         "Found by sweep": f"{lo1:g} - {hi1:g} (sweep limits {c1_vals.min():g}-{c1_vals.max():g})"},
        {"Parameter": "EV rider cost c2 (Rs/shift)", "Current": COST["x2"],
         "Plan (50, 25) stays optimal for": f"Rs {c2_break:,.2f} and above",
         "Found by sweep": f"{lo2:g} - {hi2:g} (sweep limits {c2_vals.min():g}-{c2_vals.max():g})"},
        {"Parameter": "Forecast demand (orders)", "Current": 1250,
         "Plan (50, 25) stays optimal for": f"{d_lo} - {d_hi} orders (same binding constraints; "
                                            f"shadow price Rs 40/order valid)",
         "Found by sweep": f"max serviceable demand = {max_demand:g}"},
        {"Parameter": "EV orders per shift", "Current": ORDERS_PER_SHIFT["x2"],
         "Plan (50, 25) stays optimal for": f"below {q_break:.2f} orders/shift",
         "Found by sweep": "EVs become the cheaper option above this productivity"},
    ])
    ranges.to_csv(TAB_DIR / "sensitivity_ranges.csv", index=False)
    print("SENSITIVITY RANGES")
    print(ranges.to_string(index=False))

    # ------------------------------------------------------------------ 4. scenarios
    ev_share = with_rhs("C2_EV_Min", 0)
    ev_share.append({"name": "C5_EV_Share", "label": "EV share >= 50%",
                     "a": (-0.5, 0.5), "sense": ">=", "rhs": 0})
    scenarios = [
        ("Base plan", COST, CONSTRAINTS),
        ("No EV commitment", COST, with_rhs("C2_EV_Min", 0)),
        ("EV commitment raised to 40", COST, with_rhs("C2_EV_Min", 40)),
        ("EV share ≥ 50% policy", COST, ev_share),
        ("Petrol price +10%", {"x1": 600 + 132, "x2": COST["x2"]}, CONSTRAINTS),
        ("Battery-swap fee halved", {"x1": COST["x1"], "x2": 600 + 120 + 15}, CONSTRAINTS),
        ("EV productivity 16 orders/shift", COST, with_coef("C1_Demand", (18, 16))),
        ("Rain surge: 1,340 orders", COST, with_rhs("C1_Demand", 1340)),
        ("Rain surge: 1,450 orders", COST, with_rhs("C1_Demand", 1450)),
        ("Rain surge 1,450 + capacity 90", COST,
         with_rhs("C4_Capacity", 90, with_rhs("C1_Demand", 1450))),
    ]
    rows = []
    for name, cost, cons in scenarios:
        r = solve(cost, cons)
        feasible = r["status"] == "Optimal"
        rows.append({
            "Scenario": name,
            "Status": r["status"] if feasible else "Infeasible",
            "Petrol riders x1": round(r["x1"], 2) if feasible else None,
            "EV riders x2": round(r["x2"], 2) if feasible else None,
            "Total cost Z (Rs)": round(r["Z"], 2) if feasible else None,
            "Change vs base (Rs)": round(r["Z"] - bZ, 2) if feasible else None,
            "Cost per order (Rs)": round(r["Z"] / [c for c in cons if c["name"] == "C1_Demand"][0]["rhs"], 2)
            if feasible else None,
        })
    scen = pd.DataFrame(rows)
    scen.to_csv(TAB_DIR / "scenarios.csv", index=False)
    print("\nSCENARIO ANALYSIS")
    print(scen.to_string(index=False))

    # ------------------------------------------------------------------ figures
    figure_sensitivity(df_d, df_e, df_c2, df_q, bZ, max_demand, c2_break, q_break)
    figure_scenarios(scen, bZ)
    print(f"\nSaved figures to {FIG_DIR}")


def figure_sensitivity(df_d, df_e, df_c2, df_q, bZ, max_demand, c2_break, q_break):
    fig, axes = plt.subplots(2, 2, figsize=(14, 10.4))
    blue, orange, red, text2 = COLORS["blue"], COLORS["orange"], COLORS["red"], COLORS["text2"]

    # (a) Total cost vs demand
    ax = axes[0, 0]
    f = df_d[df_d["status"] == "Optimal"]
    ax.plot(f["value"], f["Z"] / 1000, color=blue)
    ax.axvspan(max_demand, df_d["value"].max(), color=red, alpha=0.08, lw=0)
    ax.text(max_demand + 8, f["Z"].min() / 1000 + 6, "Infeasible:\nstore\ncapacity\nexhausted",
            fontsize=12.5, color=red)
    ax.axvline(max_demand, color=red, lw=1, ls=":")
    ax.scatter([1250], [bZ / 1000], s=70, color=red, zorder=5, edgecolor=COLORS["surface"], lw=2)
    ax.annotate(f"Base: 1,250 orders\nZ = ₹{bZ:,.0f}", (1250, bZ / 1000), xytext=(640, 52),
                textcoords="data", fontsize=12.5,
                arrowprops=dict(arrowstyle="-", color=text2, lw=0.8))
    ax.text(880, 29, "Slope = shadow price\n= ₹40 per extra order", fontsize=12.5, color=text2)
    ax.set_title(f"(a) Shift cost vs forecast demand (max serviceable = {max_demand:,.0f})",
                 loc="left", fontsize=14)
    ax.set_xlabel("Forecast evening-peak orders")
    ax.set_ylabel("Minimum shift cost (₹ thousand)")

    # (b) Total cost vs EV commitment
    ax = axes[0, 1]
    f = df_e[df_e["status"] == "Optimal"]
    ax.plot(f["value"], f["Z"] / 1000, color=blue)
    ax.scatter([25], [bZ / 1000], s=70, color=red, zorder=5, edgecolor=COLORS["surface"], lw=2)
    z0 = f.loc[f["value"] == 0, "Z"].iloc[0]
    ax.annotate(f"Base: 25 EV riders\nZ = ₹{bZ:,.0f}\n(₹{bZ - z0:,.0f} above no-EV plan)",
                (25, bZ / 1000), xytext=(-150, 22), textcoords="offset points", fontsize=12.5,
                arrowprops=dict(arrowstyle="-", color=text2, lw=0.8))
    lim = f["value"].max()
    ax.axvspan(lim, df_e["value"].max(), color=red, alpha=0.08, lw=0)
    ax.text(lim + 0.6, f["Z"].min() / 1000 + 1, "Exceeds\n40 swap\nslots", fontsize=12.5, color=red)
    ax.text(14, 50.3, "Slope = ₹190 per extra\nEV rider committed",
            fontsize=12.5, color=text2)
    ax.set_title("(b) Shift cost vs minimum EV riders committed", loc="left", fontsize=14)
    ax.set_xlabel("Minimum EV riders (sustainability commitment)")
    ax.set_ylabel("Minimum shift cost (₹ thousand)")

    # (c) Optimal mix vs EV cost per rider
    ax = axes[1, 0]
    ax.plot(df_c2["value"], df_c2["x1"], color=blue, label="Petrol riders x₁")
    ax.plot(df_c2["value"], df_c2["x2"], color=orange, ls="--", label="EV riders x₂")
    ax.axvline(c2_break, color=text2, lw=1, ls=":")
    ax.axvline(COST["x2"], color=red, lw=1, ls=":")
    ax.text(c2_break + 5, 66, f"Break-even\n₹{c2_break:.0f}/shift", fontsize=12.5, color=text2)
    ax.text(COST["x2"] + 5, 66, f"Current\n₹{COST['x2']}/shift", fontsize=12.5, color=red)
    ax.set_title("(c) Optimal rider mix vs EV cost per rider", loc="left", fontsize=14)
    ax.set_xlabel("EV rider cost per shift (₹)")
    ax.set_ylabel("Riders in optimal plan")
    ax.set_ylim(0, 80)
    ax.legend(loc="center right", fontsize=12.5)

    # (d) Optimal mix vs EV productivity
    ax = axes[1, 1]
    ax.plot(df_q["value"], df_q["x1"], color=blue, label="Petrol riders x₁")
    ax.plot(df_q["value"], df_q["x2"], color=orange, ls="--", label="EV riders x₂")
    ax.axvline(q_break, color=text2, lw=1, ls=":")
    ax.axvline(ORDERS_PER_SHIFT["x2"], color=red, lw=1, ls=":")
    ax.text(q_break + 0.15, 66, f"Break-even\n{q_break:.2f} orders", fontsize=12.5, color=text2)
    ax.text(ORDERS_PER_SHIFT["x2"] + 0.15, 66, f"Current\n{ORDERS_PER_SHIFT['x2']} orders",
            fontsize=12.5, color=red)
    ax.set_title("(d) Optimal rider mix vs EV productivity", loc="left", fontsize=14)
    ax.set_xlabel("Orders delivered per EV rider per shift")
    ax.set_ylabel("Riders in optimal plan")
    ax.set_ylim(0, 80)
    ax.legend(loc="center right", fontsize=12.5)

    fig.suptitle("Sensitivity analysis: how the optimal plan responds to changes",
                 x=0.01, ha="left", fontweight="bold", fontsize=17)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(FIG_DIR / "fig3_sensitivity.png")
    plt.close(fig)


def figure_scenarios(scen, bZ):
    df = scen.iloc[::-1].reset_index(drop=True)          # first scenario on top
    fig, ax = plt.subplots(figsize=(12.5, 6.8))
    y = np.arange(len(df))
    vals = df["Total cost Z (Rs)"].fillna(0) / 1000
    colors = [COLORS["red"] if s == "Base plan" else COLORS["blue"] for s in df["Scenario"]]
    ax.barh(y, vals, color=colors, height=0.6)
    for i, row in df.iterrows():
        if row["Status"] != "Optimal":
            ax.text(1, i, "INFEASIBLE: demand exceeds store capacity (max 1,340 orders)",
                    va="center", fontsize=13, color=COLORS["red"], fontweight="bold")
            continue
        delta = row["Change vs base (Rs)"]
        d_txt = "" if row["Scenario"] == "Base plan" else f"  ({'+' if delta >= 0 else '−'}₹{abs(delta):,.0f})"
        ax.text(vals[i] + 0.5, i,
                f"₹{row['Total cost Z (Rs)']:,.0f}{d_txt}   ·  {row['Petrol riders x1']:g} petrol / "
                f"{row['EV riders x2']:g} EV", va="center", fontsize=12.5, color=COLORS["text"])
    ax.set_yticks(y)
    ax.set_yticklabels(df["Scenario"])
    ax.set_xlim(0, 108)
    ax.set_xlabel("Minimum shift cost (₹ thousand)")
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)                               # keep grid lines behind the bars
    ax.set_title("What-if scenarios: re-optimised cost and rider mix", loc="left")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_scenarios.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
