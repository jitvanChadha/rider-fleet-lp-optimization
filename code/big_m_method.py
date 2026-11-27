"""
big_m_method.py
---------------
Solves the Blinkit rider-fleet LPP by the Big M (penalty) method, written from
scratch so that every simplex tableau can be shown in the report.

Key implementation idea
  M is kept SYMBOLIC. Every cost-related quantity (Cj, CB, Zj, Cj - Zj) is
  stored as  a + b*M  with exact fractions, so the tableaux look exactly like
  the hand-worked textbook version (e.g. "720 - 18M") instead of using an
  arbitrary number such as M = 10^6.

Standard form (minimisation)
  Min Z = 720 x1 + 750 x2 + 0 s1 + 0 s2 + 0 s3 + 0 s4 + M A1 + M A2
  s.t.  18 x1 + 14 x2 - s1           + A1      = 1250   (demand,   >=)
                    x2      - s2          + A2 =   25   (EV min,   >=)
                    x2           + s3          =   40   (swap,     <=)
             x1 +    x2                + s4    =   80   (capacity, <=)
  s1, s2 = surplus, s3, s4 = slack, A1, A2 = artificial variables

Optimality rule (minimisation): stop when every Cj - Zj >= 0.
Entering variable: most negative Cj - Zj.  Leaving variable: minimum ratio XB / key column (> 0).

Outputs
  outputs/tables/big_m_iterations.txt     every tableau, printable
  outputs/tables/big_m_iteration_<k>.csv  one CSV per tableau
  outputs/tables/big_m_summary.csv        entering/leaving/(x1,x2)/Z per iteration
  outputs/tables/big_m_path.json          (x1, x2) visited at each iteration (for the graph)
"""

import json
from fractions import Fraction as F

import pandas as pd

from data import COST, CONSTRAINTS, TAB_DIR


# ----------------------------------------------------------------------------
# A tiny "a + bM" number type
# ----------------------------------------------------------------------------
class MVal:
    """Represents  const + m * M  where M is an arbitrarily large positive number."""

    def __init__(self, const=0, m=0):
        self.const, self.m = F(const), F(m)

    def __add__(self, o):
        o = o if isinstance(o, MVal) else MVal(o)
        return MVal(self.const + o.const, self.m + o.m)

    def __sub__(self, o):
        o = o if isinstance(o, MVal) else MVal(o)
        return MVal(self.const - o.const, self.m - o.m)

    def scale(self, k):
        """Multiply by an ordinary number k."""
        return MVal(self.const * k, self.m * k)

    # Because M is huge, the M-part decides the comparison; the constant breaks ties.
    def key(self):
        return (self.m, self.const)

    def is_negative(self):
        return self.key() < (0, 0)

    def __str__(self):
        c, m = self.const, self.m
        if m == 0:
            return fmt(c)
        m_txt = ("" if abs(m) == 1 else fmt(abs(m))) + "M"
        if c == 0:
            return ("-" if m < 0 else "") + m_txt
        if c < 0 and m > 0:                      # textbook style: "M - 40" not "-40 + M"
            return f"{m_txt} - {fmt(-c)}"
        return f"{fmt(c)} {'-' if m < 0 else '+'} {m_txt}"


def fmt(x):
    """Pretty-print a Fraction: integers as ints, others as a/b."""
    x = F(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


# ----------------------------------------------------------------------------
# Build the initial Big M tableau from data.py
# ----------------------------------------------------------------------------
def build_initial_tableau():
    columns = ["x1", "x2"]
    cj = {"x1": MVal(COST["x1"]), "x2": MVal(COST["x2"])}
    rows, rhs, basis = [], [], []

    n_ge = sum(c["sense"] == ">=" for c in CONSTRAINTS)
    # one surplus + one artificial per '>=' row, one slack per '<=' row
    s_idx, a_idx = 1, 1
    extra_cols = []
    for c in CONSTRAINTS:
        if c["sense"] == ">=":
            extra_cols.append(("surplus", f"s{s_idx}", f"A{a_idx}")); s_idx += 1; a_idx += 1
        else:
            extra_cols.append(("slack", f"s{s_idx}", None)); s_idx += 1

    slack_names = [e[1] for e in extra_cols]
    art_names = [e[2] for e in extra_cols if e[2]]
    columns += slack_names + art_names
    for s in slack_names:
        cj[s] = MVal(0)
    for a in art_names:
        cj[a] = MVal(0, 1)          # penalty  +M  in a minimisation problem

    for c, (kind, s, a) in zip(CONSTRAINTS, extra_cols):
        row = {col: F(0) for col in columns}
        row["x1"], row["x2"] = F(c["a"][0]), F(c["a"][1])
        if kind == "surplus":
            row[s] = F(-1)
            row[a] = F(1)
            basis.append(a)          # artificial starts in the basis
        else:
            row[s] = F(1)
            basis.append(s)          # slack starts in the basis
        rows.append(row)
        rhs.append(F(c["rhs"]))
    assert len(art_names) == n_ge
    return columns, cj, rows, rhs, basis, art_names


# ----------------------------------------------------------------------------
# Simplex engine
# ----------------------------------------------------------------------------
def evaluate(columns, cj, rows, rhs, basis):
    """Compute Zj, Cj - Zj and the objective value for the current tableau."""
    cb = [cj[b] for b in basis]
    zj = {}
    for col in columns:
        total = MVal(0)
        for cbi, row in zip(cb, rows):
            total = total + cbi.scale(row[col])
        zj[col] = total
    net = {col: cj[col] - zj[col] for col in columns}
    z = MVal(0)
    for cbi, b in zip(cb, rhs):
        z = z + cbi.scale(b)
    return cb, zj, net, z


def current_point(basis, rhs):
    sol = {"x1": F(0), "x2": F(0)}
    for b, v in zip(basis, rhs):
        if b in sol:
            sol[b] = v
    return sol


def big_m_simplex(max_iter=20):
    columns, cj, rows, rhs, basis, art_names = build_initial_tableau()
    history = []

    for it in range(max_iter):
        cb, zj, net, z = evaluate(columns, cj, rows, rhs, basis)
        point = current_point(basis, rhs)
        record = {
            "iteration": it, "columns": columns, "cj": dict(cj), "basis": list(basis),
            "cb": cb, "rows": [dict(r) for r in rows], "rhs": list(rhs),
            "zj": zj, "net": net, "z": z, "point": point,
            "entering": None, "leaving": None, "key": None, "ratios": None,
        }

        # ---- optimality test: all Cj - Zj >= 0 ? -------------------------
        negatives = [c for c in columns if net[c].is_negative()]
        if not negatives:
            record["status"] = "optimal"
            history.append(record)
            break

        # ---- entering variable: most negative Cj - Zj ----------------------
        entering = min(negatives, key=lambda c: net[c].key())

        # ---- leaving variable: minimum ratio test --------------------------
        ratios = []
        for row, b in zip(rows, rhs):
            a = row[entering]
            ratios.append(b / a if a > 0 else None)
        valid = [(r, i) for i, r in enumerate(ratios) if r is not None]
        if not valid:
            record["status"] = "unbounded"
            history.append(record)
            break
        _, pivot_row = min(valid)
        leaving = basis[pivot_row]
        key = rows[pivot_row][entering]
        record.update(entering=entering, leaving=leaving, key=key, ratios=ratios,
                      pivot_row=pivot_row, status="continue")
        history.append(record)

        # ---- pivot: key row / key element, then eliminate in other rows ---
        rows[pivot_row] = {c: v / key for c, v in rows[pivot_row].items()}
        rhs[pivot_row] = rhs[pivot_row] / key
        for i in range(len(rows)):
            if i == pivot_row:
                continue
            factor = rows[i][entering]
            if factor != 0:
                rows[i] = {c: rows[i][c] - factor * rows[pivot_row][c] for c in columns}
                rhs[i] = rhs[i] - factor * rhs[pivot_row]
        basis[pivot_row] = entering

    # If an artificial variable is still basic at a positive level -> infeasible
    final = history[-1]
    for b, v in zip(final["basis"], final["rhs"]):
        if b in art_names and v > 0:
            final["status"] = "infeasible"
    return history, art_names


# ----------------------------------------------------------------------------
# Pretty output
# ----------------------------------------------------------------------------
def tableau_frame(rec):
    cols = rec["columns"]
    data = []
    for i, (b, cbi, row, xb) in enumerate(zip(rec["basis"], rec["cb"], rec["rows"], rec["rhs"])):
        line = {"CB": str(cbi), "Basis": b, "XB": fmt(xb)}
        line.update({c: fmt(row[c]) for c in cols})
        if rec["ratios"] is not None:
            r = rec["ratios"][i]
            line["Ratio XB/key col"] = "-" if r is None else fmt(r) + (f" (~{float(r):.2f})" if r.denominator != 1 else "")
        data.append(line)
    data.append({"CB": "", "Basis": "Zj", "XB": str(rec["z"]), **{c: str(rec["zj"][c]) for c in cols}})
    data.append({"CB": "", "Basis": "Cj - Zj", "XB": "", **{c: str(rec["net"][c]) for c in cols}})
    header = {"CB": "", "Basis": "Cj", "XB": "", **{c: str(rec["cj"][c]) for c in cols}}
    df = pd.DataFrame([header] + data).fillna("")
    return df


def main():
    history, art_names = big_m_simplex()
    lines = []
    summary = []

    def out(s=""):
        print(s)
        lines.append(s)

    out("=" * 92)
    out("BIG M METHOD - Blinkit evening-peak rider fleet (minimisation)")
    out("=" * 92)
    out("Min Z = 720x1 + 750x2 + 0s1 + 0s2 + 0s3 + 0s4 + MA1 + MA2")
    out("  18x1 + 14x2 - s1 + A1 = 1250 | x2 - s2 + A2 = 25 | x2 + s3 = 40 | x1 + x2 + s4 = 80")
    out("Initial basic feasible solution: A1 = 1250, A2 = 25, s3 = 40, s4 = 80 (x1 = x2 = 0)")

    for rec in history:
        df = tableau_frame(rec)
        k = rec["iteration"]
        out()
        out(f"---------------- TABLEAU {k} " + ("(INITIAL)" if k == 0 else "") +
            (" (OPTIMAL)" if rec["status"] == "optimal" else "") + " ----------------")
        out(df.to_string(index=False))
        p = rec["point"]
        out(f"Current solution: x1 = {fmt(p['x1'])}, x2 = {fmt(p['x2'])}, Z = {rec['z']}")
        if rec["status"] == "continue":
            out(f"Entering: {rec['entering']} (most negative Cj - Zj = {rec['net'][rec['entering']]})  |  "
                f"Leaving: {rec['leaving']} (minimum ratio)  |  Key element = {fmt(rec['key'])}")
        df.to_csv(TAB_DIR / f"big_m_iteration_{k}.csv", index=False)
        summary.append({
            "Iteration": k,
            "Basis": ", ".join(rec["basis"]),
            "x1": float(p["x1"]), "x2": float(p["x2"]),
            "Z": str(rec["z"]),
            "Entering": rec["entering"] or "-",
            "Leaving": rec["leaving"] or "-",
            "Key element": fmt(rec["key"]) if rec["key"] is not None else "-",
            "Status": rec["status"],
        })

    final = history[-1]
    out()
    out("=" * 92)
    if final["status"] == "optimal":
        p = final["point"]
        out(f"OPTIMAL SOLUTION: x1 = {fmt(p['x1'])} petrol riders, x2 = {fmt(p['x2'])} EV riders")
        out(f"Minimum cost Z = Rs {final['z']}")
        arts_basic = [b for b in final["basis"] if b in art_names]
        out("All artificial variables have left the basis -> solution is feasible." if not arts_basic
            else f"Artificial variables still basic at zero level: {arts_basic}")
        # Shadow prices: for a '>=' row the dual value = Cj - Zj under its surplus column;
        # for a '<=' row the dual value = -(Cj - Zj) under its slack column (sign convention for min).
        out("\nShadow prices read from the optimal tableau:")
        s_cols = [c for c in final["columns"] if c.startswith("s")]
        for c, s in zip(CONSTRAINTS, s_cols):
            val = final["net"][s].const if c["sense"] == ">=" else -final["net"][s].const
            out(f"  {c['label']:<20} ({s}): Rs {fmt(val)} per unit of RHS")
        # Alternative optima check: a non-basic variable with Cj - Zj = 0
        nb_zero = [c for c in final["columns"] if c not in final["basis"]
                   and final["net"][c].m == 0 and final["net"][c].const == 0]
        out("Alternative optimum: " + ("YES via " + ", ".join(nb_zero) if nb_zero else
                                      "NO (no non-basic variable has Cj - Zj = 0) -> unique optimum"))
    else:
        out(f"Terminated with status: {final['status']}")
    out("=" * 92)

    (TAB_DIR / "big_m_iterations.txt").write_text("\n".join(lines), encoding="utf-8")
    pd.DataFrame(summary).to_csv(TAB_DIR / "big_m_summary.csv", index=False)
    path = [{"iteration": r["iteration"], "x1": float(r["point"]["x1"]), "x2": float(r["point"]["x2"]),
             "z": str(r["z"])} for r in history]
    (TAB_DIR / "big_m_path.json").write_text(json.dumps(path, indent=2), encoding="utf-8")
    return history


if __name__ == "__main__":
    main()
