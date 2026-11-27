"""
data.py
-------
Single source of truth for the Blinkit evening-peak rider-fleet problem.

Every other script imports its numbers from here, so changing an assumption
(e.g. demand or cost) in this one file updates the whole analysis.

NOTE: All figures are illustrative assumptions built from publicly available
information (Bengaluru fuel prices, typical gig-delivery payouts, EV rental
rates). They are NOT Blinkit's internal data.
"""

import sys
from pathlib import Path

# Windows consoles default to cp1252; force UTF-8 so symbols like ≥ print correctly
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ----------------------------------------------------------------------------
# Folders for outputs
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "outputs" / "figures"
TAB_DIR = ROOT / "outputs" / "tables"
FIG_DIR.mkdir(parents=True, exist_ok=True)
TAB_DIR.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------
# Decision variables
#   x1 = number of petrol-bike riders deployed in the 6-10 PM peak shift
#   x2 = number of EV-scooter riders deployed in the 6-10 PM peak shift
# ----------------------------------------------------------------------------
VAR_NAMES = ["x1", "x2"]
VAR_LABELS = {"x1": "Petrol-bike riders", "x2": "EV-scooter riders"}

SHIFT_HOURS = 4  # 6 PM - 10 PM evening peak

# --- Cost build-up per rider per shift (Rs) ---------------------------------
RIDER_PAYOUT = 600            # base pay + peak incentive (same for both)
PETROL_RUNNING = 120          # ~50 km / 45 km per L x Rs 111.68/L (Bengaluru, Oct 2026) = Rs 124, taken as Rs 120
EV_RENTAL = 120               # scooter rental from a fleet partner, per shift
EV_SWAP = 30                  # battery-swap charge, per shift

COST = {
    "x1": RIDER_PAYOUT + PETROL_RUNNING,          # Rs 720
    "x2": RIDER_PAYOUT + EV_RENTAL + EV_SWAP,     # Rs 750
}

# --- Productivity (orders delivered per hour) --------------------------------
ORDERS_PER_HOUR = {"x1": 4.5, "x2": 3.5}   # EVs lose time to swaps / lower speed
ORDERS_PER_SHIFT = {k: int(v * SHIFT_HOURS) for k, v in ORDERS_PER_HOUR.items()}  # 18, 14

# --- Store-level requirements and limits ------------------------------------
DEMAND = 1250        # forecast orders in the evening peak (>=)
EV_MIN = 25          # minimum EV riders: sustainability commitment (>=)
SWAP_SLOTS = 40      # battery-swap capacity => max EV riders (<=)
STORE_CAPACITY = 80  # rider waiting / parking space at the dark store (<=)

# ----------------------------------------------------------------------------
# Constraints in a generic form:  a1*x1 + a2*x2  (sense)  rhs
# ----------------------------------------------------------------------------
CONSTRAINTS = [
    {"name": "C1_Demand",   "label": "Order demand",
     "a": (ORDERS_PER_SHIFT["x1"], ORDERS_PER_SHIFT["x2"]), "sense": ">=", "rhs": DEMAND},
    {"name": "C2_EV_Min",   "label": "EV commitment",
     "a": (0, 1), "sense": ">=", "rhs": EV_MIN},
    {"name": "C3_SwapSlots", "label": "Battery-swap slots",
     "a": (0, 1), "sense": "<=", "rhs": SWAP_SLOTS},
    {"name": "C4_Capacity", "label": "Store capacity",
     "a": (1, 1), "sense": "<=", "rhs": STORE_CAPACITY},
]

# ----------------------------------------------------------------------------
# Chart styling (diagram-design skill palette, light mode, print-friendly)
# ----------------------------------------------------------------------------
COLORS = {
    # Mapped onto the diagram-design skill's default skin so charts and diagrams match:
    # accent = burnt-tangerine (focal: optimum, base plan, infeasible zones),
    # series = the skill's desaturated chart palette, ink/muted for text.
    "red": "#bf4520",      # accent
    "blue": "#5e7a9b",     # series-2 dusty-blue
    "orange": "#9c6b50",   # series-4 rust-brown
    "aqua": "#7c8f6f",     # series-1 sage
    "violet": "#6e6479",   # series-5 slate
    "yellow": "#b8915a",   # series-3 mustard
    "magenta": "#9c6b50", "green": "#7c8f6f",
    "text": "#2d3142",     # ink
    "text2": "#4f5d75",    # muted
    "grid": "#e1e2e5", "surface": "#f5f5f5",   # paper
}


def apply_style():
    """Shared matplotlib style: thin marks, recessive grid and axes."""
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 300,
        "figure.facecolor": COLORS["surface"], "axes.facecolor": COLORS["surface"],
        "savefig.facecolor": COLORS["surface"],
        "font.family": "DejaVu Sans", "font.size": 13.5,
        "axes.edgecolor": COLORS["text2"], "axes.linewidth": 0.8,
        "axes.labelcolor": COLORS["text"], "axes.titleweight": "bold",
        "axes.titlesize": 15, "axes.labelsize": 14,
        "xtick.labelsize": 12.5, "ytick.labelsize": 12.5, "legend.fontsize": 12.5, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": COLORS["grid"], "grid.linewidth": 0.7,
        "xtick.color": COLORS["text2"], "ytick.color": COLORS["text2"],
        "lines.linewidth": 2.4, "legend.frameon": False,
    })


if __name__ == "__main__":
    print("Cost per rider per shift :", COST)
    print("Orders per rider per shift:", ORDERS_PER_SHIFT)
    print("Cost per order (Rs)       :",
          {k: round(COST[k] / ORDERS_PER_SHIFT[k], 2) for k in VAR_NAMES})
    for c in CONSTRAINTS:
        print(f"{c['name']:<13} {c['a'][0]}*x1 + {c['a'][1]}*x2 {c['sense']} {c['rhs']}")
