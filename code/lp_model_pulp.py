"""
lp_model_pulp.py
----------------
Formulates and solves the Blinkit rider-fleet LPP with PuLP (HiGHS solver),
then cross-checks the answer with SciPy's linprog.

Outputs
  outputs/tables/pulp_solution.csv       optimal values of x1, x2, Z
  outputs/tables/pulp_constraints.csv    slack / surplus and shadow price of each constraint
"""

import pandas as pd
import pulp
from scipy.optimize import linprog

from data import COST, CONSTRAINTS, VAR_NAMES, VAR_LABELS, TAB_DIR


def build_model(cost=None, constraints=None, integer=False):
    """Build the LPP. Arguments let the sensitivity script re-use this function."""
    cost = cost or COST
    constraints = constraints or CONSTRAINTS
    cat = "Integer" if integer else "Continuous"

    model = pulp.LpProblem("Blinkit_Rider_Fleet", pulp.LpMinimize)

    # Decision variables (non-negativity via lowBound=0)
    x = {v: model.add_variable(v, lowBound=0, cat=cat) for v in VAR_NAMES}

    # Objective: minimise total shift cost  Z = 720 x1 + 750 x2
    model += pulp.lpSum(float(cost[v]) * x[v] for v in VAR_NAMES), "Total_Shift_Cost"

    # Constraints
    for c in constraints:
        lhs = float(c["a"][0]) * x["x1"] + float(c["a"][1]) * x["x2"]
        rhs = float(c["rhs"])            # plain float (PuLP 4 rejects numpy scalars)
        if c["sense"] == ">=":
            model += lhs >= rhs, c["name"]
        else:
            model += lhs <= rhs, c["name"]
    return model, x


def solve(cost=None, constraints=None, integer=False, verbose=False):
    """Solve and return a dict with status, x1, x2, Z and the PuLP objects."""
    model, x = build_model(cost, constraints, integer)
    stats = model.solve(pulp.HiGHS(msg=verbose))   # PuLP 4.x returns a stats object
    status = "Optimal" if stats.status == pulp.LpSolveStatus.Optimal else str(stats.status_str)
    out = {"status": status, "model": model}
    if status == "Optimal":
        out.update({v: x[v].value() for v in VAR_NAMES})
        out["Z"] = pulp.value(model.objective)
    return out


def scipy_crosscheck():
    """Independent check with scipy.optimize.linprog (all constraints as <=)."""
    A_ub, b_ub = [], []
    for c in CONSTRAINTS:
        sign = -1 if c["sense"] == ">=" else 1    # flip >= into <=
        A_ub.append([sign * c["a"][0], sign * c["a"][1]])
        b_ub.append(sign * c["rhs"])
    res = linprog([COST["x1"], COST["x2"]], A_ub=A_ub, b_ub=b_ub,
                  bounds=[(0, None), (0, None)], method="highs")
    return res


def main():
    # ---- 1. Print the model in algebraic form -------------------------------
    model, _ = build_model()
    print("=" * 70)
    print("LPP FORMULATION (as built in PuLP)")
    print("=" * 70)
    print(model)

    # ---- 2. Solve the continuous LP -----------------------------------------
    res = solve()
    print("=" * 70)
    print("PuLP / HiGHS SOLUTION")
    print("=" * 70)
    print(f"Status : {res['status']}")
    for v in VAR_NAMES:
        print(f"{v} ({VAR_LABELS[v]}) = {res[v]:.2f}")
    print(f"Minimum shift cost Z = Rs {res['Z']:,.2f}")

    # ---- 3. Constraint analysis: slack/surplus and shadow prices ------------
    rows = []
    for c in CONSTRAINTS:
        con = res["model"].get_constraint_by_name(c["name"])
        lhs = c["a"][0] * res["x1"] + c["a"][1] * res["x2"]
        gap = abs(lhs - c["rhs"])
        rows.append({
            "Constraint": c["label"],
            "Type": c["sense"],
            "RHS": c["rhs"],
            "LHS at optimum": round(lhs, 2),
            "Slack/Surplus": round(gap, 2),
            "Binding?": "Yes" if gap < 1e-6 else "No",
            "Shadow price (Rs per unit RHS)": round(con.pi, 2) + 0.0,  # +0.0 removes "-0.0"
        })
    cons_df = pd.DataFrame(rows)
    print("\nCONSTRAINT ANALYSIS")
    print(cons_df.to_string(index=False))

    # ---- 4. Integer version (riders are whole people) ----------------------
    res_int = solve(integer=True)
    print(f"\nInteger LP check: x1 = {res_int['x1']:.0f}, x2 = {res_int['x2']:.0f}, "
          f"Z = Rs {res_int['Z']:,.0f}  (same as LP -> LP optimum is already integral)")

    # ---- 5. Cross-check with SciPy -----------------------------------------
    sp = scipy_crosscheck()
    print(f"SciPy linprog check: x1 = {sp.x[0]:.2f}, x2 = {sp.x[1]:.2f}, Z = Rs {sp.fun:,.2f}")

    # ---- 6. Save tables -----------------------------------------------------
    sol_df = pd.DataFrame([
        {"Item": "x1 - Petrol-bike riders", "PuLP (LP)": res["x1"], "PuLP (Integer)": res_int["x1"], "SciPy": sp.x[0]},
        {"Item": "x2 - EV-scooter riders",  "PuLP (LP)": res["x2"], "PuLP (Integer)": res_int["x2"], "SciPy": sp.x[1]},
        {"Item": "Z - Total cost (Rs)",      "PuLP (LP)": res["Z"],  "PuLP (Integer)": res_int["Z"],  "SciPy": sp.fun},
    ]).round(2)
    sol_df.to_csv(TAB_DIR / "pulp_solution.csv", index=False)
    cons_df.to_csv(TAB_DIR / "pulp_constraints.csv", index=False)
    print(f"\nSaved tables to {TAB_DIR}")
    return res


if __name__ == "__main__":
    main()
