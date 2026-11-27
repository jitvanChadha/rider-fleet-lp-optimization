# Optimising the evening-peak rider fleet of a quick-commerce dark store

A linear programming model of how many petrol-bike and EV-scooter riders a Bengaluru dark store should deploy in the 6–10 PM peak. The model is solved three ways (graphical method, Big M simplex, and PuLP/SciPy), followed by sensitivity and scenario analysis.

Operations Research mini-project (STA 402 C), November 2026.

> All figures are illustrative assumptions built from public information: Bengaluru fuel prices, typical gig-delivery payouts and EV rental rates. They are not company data.

![Poster](poster.png)

## The problem

**Decision variables**
- x₁ = petrol-bike riders in the peak shift
- x₂ = EV-scooter riders in the peak shift

**Minimise** total shift cost Z = 720·x₁ + 750·x₂ (₹). The cost covers rider payout plus fuel, or EV rental plus battery swaps.

**Subject to**

| Constraint | Form |
|---|---|
| Order demand | 18·x₁ + 14·x₂ ≥ 1,250 |
| EV sustainability commitment | x₂ ≥ 25 |
| Battery-swap slots | x₂ ≤ 40 |
| Store capacity | x₁ + x₂ ≤ 80 |
| Non-negativity | x₁, x₂ ≥ 0 |

## Result

**50 petrol riders + 25 EV riders, total cost ₹54,750 (₹43.80 per order).** The graphical method, Big M simplex, PuLP (LP and integer) and SciPy all give the same answer.

![Graphical method](outputs/figures/fig1_graphical_method.png)

## What-if scenarios

| Scenario | x₁ | x₂ | Cost (₹) | vs base |
|---|---|---|---|---|
| Base plan | 50 | 25 | 54,750 | 0 |
| No EV commitment | 69.4 | 0 | 50,000 | −4,750 |
| EV commitment raised to 40 | 38.3 | 40 | 57,600 | +2,850 |
| Petrol price +10% | 50 | 25 | 55,350 | +600 |
| EV productivity 16 orders/shift | 47.2 | 25 | 52,750 | −2,000 |
| Rain surge: 1,340 orders | 55 | 25 | 58,350 | +3,600 |
| Rain surge: 1,450 orders | infeasible | | | |
| Rain surge 1,450 + capacity 90 | 61.1 | 25 | 62,750 | +8,000 |

What the scenarios show:
- The EV commitment costs about ₹4,750 per evening. That is the price of the sustainability target.
- The plan holds when fuel prices change: a 10% petrol increase changes cost but not the rider mix.
- A big rain surge breaks the model because store capacity becomes the binding limit. Planning for surges means adding waiting space, not just adding riders.

![Sensitivity](outputs/figures/fig3_sensitivity.png)

## Run it

```bash
cd code
pip install -r requirements.txt
python run_all.py
```

`data.py` holds every assumption, so changing a number there updates the whole analysis. The diagrams are rendered with Playwright through Microsoft Edge.

| Script | What it does |
|---|---|
| `lp_model_pulp.py` | Solves the LP and integer models with PuLP, cross-checked with SciPy |
| `graphical_method.py` | Feasible region, corner points, iso-cost line |
| `big_m_method.py` | Big M simplex, iteration by iteration |
| `sensitivity_analysis.py` | Ranges for the cost coefficients and right-hand sides, plus the scenarios |
| `build_report.py` | Builds the PDF and HTML report |

The full write-up is in [report.pdf](report.pdf).
