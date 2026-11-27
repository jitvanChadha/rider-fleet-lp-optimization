"""
build_report.py
---------------
Assembles the final mini-project report (HTML -> PDF).

All tables are read from outputs/tables and all figures from outputs/figures,
so the report always matches what the analysis scripts produced. Code
listings are pulled from the source files with `inspect`, so the code shown in
the report is exactly the code that ran.

Output: ../2440222_JitvanChadha_OR_MiniProject.pdf  (and report.html beside it)
"""

import base64
import html
import inspect
from pathlib import Path

import pandas as pd

import big_m_method
import graphical_method
import lp_model_pulp
from data import FIG_DIR, ROOT, TAB_DIR

OUT_HTML = ROOT / "outputs" / "report.html"
OUT_PDF = ROOT / "2440222_JitvanChadha_OR_MiniProject.pdf"

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
FIG_COUNTER = [0]
TAB_COUNTER = [0]


def img(name, caption, width="100%"):
    FIG_COUNTER[0] += 1
    data = base64.b64encode((FIG_DIR / name).read_bytes()).decode()
    return (f'<figure style="width:{width}"><img src="data:image/png;base64,{data}" alt="{html.escape(caption)}">'
            f'<figcaption><b>Figure {FIG_COUNTER[0]}.</b> {caption}</figcaption></figure>')


def table(df, caption, cls="", fmt=None, highlight=None):
    """Render a DataFrame. highlight = {(row_idx, col_name): css_class}."""
    TAB_COUNTER[0] += 1
    head = "".join(f"<th>{c}</th>" for c in df.columns)          # headers may carry <i>/<sub> markup
    rows = []
    for i, r in df.iterrows():
        cells = []
        for c in df.columns:
            v = r[c]
            if fmt and c in fmt and pd.notna(v) and v != "":
                v = fmt[c](v)
            v = "" if (isinstance(v, float) and pd.isna(v)) else v
            k = (highlight or {}).get((i, c), "")
            cells.append(f'<td class="{k}">{v}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return (f'<table class="{cls}"><caption><b>Table {TAB_COUNTER[0]}.</b> {caption}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def code(src, title):
    # The title and the first lines travel together so a title is never stranded at a page bottom.
    lines = src.rstrip().split("\n")
    head, rest = "\n".join(lines[:10]), "\n".join(lines[10:])
    tail = f'<pre class="cont">{html.escape(rest)}</pre>' if rest else ""
    return (f'<div class="code"><div class="keep"><div class="code-title">{title}</div>'
            f"<pre>{html.escape(head)}</pre></div>{tail}</div>")


def link(text, url):
    return f'<a href="{url}">{text}</a>'


def rs(x):
    return f"₹{x:,.0f}"


def sub(s):
    """x1 -> x<sub>1</sub> etc. for variable names inside tables."""
    for v in ["x", "s", "A"]:
        for k in "1234":
            s = s.replace(f"{v}{k}", f"<i>{v}</i><sub>{k}</sub>")
    return s


# ---------------------------------------------------------------------------
# data from the analysis
# ---------------------------------------------------------------------------
corner = pd.read_csv(TAB_DIR / "corner_points.csv")
cons = pd.read_csv(TAB_DIR / "pulp_constraints.csv")
sol = pd.read_csv(TAB_DIR / "pulp_solution.csv")
scen = pd.read_csv(TAB_DIR / "scenarios.csv")
bigm_summary = pd.read_csv(TAB_DIR / "big_m_summary.csv")
tableaux = [pd.read_csv(TAB_DIR / f"big_m_iteration_{k}.csv", dtype=str).fillna("") for k in range(3)]


def tableau_html(k, caption):
    df = tableaux[k].copy()
    df.columns = [sub(c) if c not in ("CB", "XB") else c for c in df.columns]
    df.columns = [c.replace("Ratio XB/key col", "Ratio") for c in df.columns]
    for c in df.columns:
        df[c] = df[c].map(lambda v: sub(v) if isinstance(v, str) else v)
    hl = {}
    srow = bigm_summary.iloc[k]
    if srow["Entering"] != "-":
        ent, lev = sub(srow["Entering"]), sub(srow["Leaving"])
        r = df.index[df["Basis"] == lev][0]
        hl[(r, ent)] = "key"
    hl.update({(len(df) - 1, c): "net" for c in df.columns})
    return table(df, caption, "tableau", highlight=hl)


# ---------------------------------------------------------------------------
# code excerpts (exact source)
# ---------------------------------------------------------------------------
SRC_BUILD = inspect.getsource(lp_model_pulp.build_model)
SRC_MVAL = inspect.getsource(big_m_method.MVal)
SRC_SIMPLEX = inspect.getsource(big_m_method.big_m_simplex)
SRC_CORNERS = inspect.getsource(graphical_method.corner_points)

# ---------------------------------------------------------------------------
# CSS (kept outside f-strings so braces stay literal)
# ---------------------------------------------------------------------------
CSS = """
@page { size: A4; margin: 18mm 18mm 18mm 18mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Times New Roman', Times, serif; font-size: 11.5pt; line-height: 1.4; color: #000; margin: 0; }
h1, h2, h3 { font-family: 'Times New Roman', Times, serif; color: #000; line-height: 1.2; }
h2 { font-size: 15pt; font-weight: 700; margin: 18pt 0 8pt; padding-bottom: 3pt; border-bottom: 1pt solid #000;
     break-after: avoid; }
h3 { font-size: 12.5pt; font-weight: 700; margin: 12pt 0 5pt; break-after: avoid; }
section.chapter:first-of-type h2 { margin-top: 0; }
p { margin: 0 0 7pt; text-align: justify; hyphens: auto; }
ul, ol { margin: 0 0 7pt 0; padding-left: 18pt; }
li { margin-bottom: 2pt; }
.math { margin: 6pt 0 8pt 22pt; line-height: 1.6; break-inside: avoid; }
.math .tag { color: #000; font-size: 10pt; margin-left: 10pt; font-style: italic; }
figure { margin: 8pt auto 10pt; break-inside: avoid; }
figure img { width: 100%; display: block; border: 0.6pt solid #000; }
figcaption, caption { font-size: 10pt; color: #000; line-height: 1.3; text-align: left; }
figcaption { margin-top: 4pt; }
caption { caption-side: top; margin-bottom: 3pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 10pt; break-inside: avoid; }
th { background: #e6e6e6; color: #000; font-weight: 700; padding: 3pt 5pt; text-align: left; border: 0.75pt solid #000; }
td { padding: 2.5pt 5pt; border: 0.75pt solid #000; vertical-align: top; }
table.tableau { font-size: 9.5pt; }
table.tableau th, table.tableau td { text-align: center; padding: 2.5pt 3pt; }
table.tableau td.key { background: #cfcfcf !important; color: #000; font-weight: 700; }
table.tableau td.net { font-weight: 700; }
td.hl { background: #ececec !important; font-weight: 700; }
.code { margin: 6pt 0 10pt; border: 0.75pt solid #000; border-radius: 3pt; break-inside: auto; }
.code-title { font-size: 10pt; font-weight: 700; background: #ececec; padding: 3pt 7pt;
              border-bottom: 0.75pt solid #000; }
pre { margin: 0; padding: 5pt 8pt; font-family: 'Courier New', Courier, monospace; font-size: 8.2pt; line-height: 1.3;
      white-space: pre-wrap; word-break: break-word; background: #fafafa; }
code { font-family: 'Courier New', Courier, monospace; font-size: 10.5pt; }
.code .keep { break-inside: avoid; }
pre.cont { padding-top: 0; }
.callout { border: 0.75pt solid #000; border-left: 3pt solid #000; background: none; padding: 6pt 10pt; margin: 6pt 0 10pt;
           break-inside: avoid; }
.callout p:last-child { margin-bottom: 0; }
.refs p { text-indent: -18pt; padding-left: 18pt; text-align: left; font-size: 10.5pt; margin-bottom: 4pt; }
a { color: #2e5aa8; text-decoration: none; }
.refs a { word-break: break-all; }

/* title page (CHRIST format) */
.title-page { height: 255mm; overflow: hidden; display: flex; flex-direction: column; align-items: center; text-align: center;
              font-family: 'Times New Roman', Times, serif; color: #000; break-after: page; }
.tp-logo { width: 150mm; margin-top: 4mm; }
.tp-course { margin-top: 40mm; font-size: 18pt; text-decoration: underline; text-underline-offset: 3pt; }
.tp-kind { margin-top: 10pt; font-size: 18pt; text-decoration: underline; text-underline-offset: 3pt; }
.tp-title { margin: 26pt 0 0; font-size: 16pt; font-weight: 700; line-height: 1.4; white-space: nowrap; }
.tp-sub { display: inline-block; margin-top: 8pt; font-size: 13.5pt; font-weight: 400; font-style: italic; }
.tp-who { margin-top: 26mm; font-size: 14pt; font-weight: 700; line-height: 2.1; }
.tp-meta { margin-top: 10mm; font-size: 12pt; line-height: 1.7; }
"""

FONTS = ""   # Times New Roman and Courier New are installed with Windows

# ---------------------------------------------------------------------------
# report content
# ---------------------------------------------------------------------------
GITHUB_URL = ""   # paste the repository link here once it is created
GITHUB = (f'<a href="{GITHUB_URL}">{GITHUB_URL}</a>' if GITHUB_URL else "repository link to be added")
X1, X2 = "<i>x</i><sub>1</sub>", "<i>x</i><sub>2</sub>"

LOGO = base64.b64encode((FIG_DIR / "christ_logo.jpeg").read_bytes()).decode()

title_page = f"""
<div class="title-page">
  <img class="tp-logo" src="data:image/jpeg;base64,{LOGO}" alt="CHRIST (Deemed to be University), Bangalore, India">
  <div class="tp-course">OPERATIONS RESEARCH (STA 402 C)</div>
  <div class="tp-kind">MINI PROJECT</div>
  <div class="tp-title">Optimising the Evening-Peak Rider Fleet<br>
    of a Blinkit Dark Store in Bengaluru:<br>
    <span class="tp-sub">A Linear Programming Approach using<br>the Graphical and Big&nbsp;M Methods</span></div>
  <div class="tp-who">Submitted by<br>Jitvan Chadha<br>2440222</div>
  <div class="tp-meta">Semester VI &middot; Department of Statistics and Data Science<br>November 2026</div>
</div>
"""



intro = f"""
<section class="chapter">
<h2>1. Introduction</h2>
<p>Quick commerce has changed how people in Indian cities buy groceries. Instead of booking a delivery slot for the
next day, a customer in Bengaluru can open Blinkit, Zepto or Swiggy Instamart and expect the order at the door in about
ten minutes. That promise is kept by dark stores: small warehouses that are closed to the public, placed inside dense
neighbourhoods, and staffed by a fleet of delivery riders on two-wheelers.</p>
<p>For a dark store, riders are the largest controllable operating cost. Too few riders in the evening rush and orders
miss the ten-minute window. Too many and the store pays people to wait in the parking lot. The choice of vehicle adds
another layer. Petrol bikes are fast and cheap to run per order, while electric scooters cut emissions and help the
company meet public sustainability pledges, but they lose time to battery swaps and need charging infrastructure.</p>
<p>Deciding the fleet mix by feel is risky because the trade-offs interact. Operations Research (OR) gives a manager a
way to write those trade-offs down as equations and find the cheapest plan that still satisfies every requirement.
Linear programming (LP) in particular has been used for workforce scheduling and fleet sizing since the 1950s, and
it fits this problem well: costs and capacities scale roughly in proportion to the number of riders, and the
requirements are simple limits and targets.</p>
<p>This project builds a linear programming model for one Blinkit dark store in Koramangala, Bengaluru, during its
6 PM to 10 PM evening peak. The aims are to:</p>
<ol>
  <li>formulate the rider-fleet decision as a linear programming problem (LPP);</li>
  <li>solve it by hand-style methods taught in the course, the graphical method and the Big M method;</li>
  <li>solve and verify it computationally in Python; and</li>
  <li>turn the numbers into decisions a store manager can act on, including what happens when demand, prices or
      company policy change.</li>
</ol>
</section>
"""

problem = f"""
<section class="chapter">
<h2>2. Problem Description</h2>
<h3>2.1 Real-world context</h3>
<p>Koramangala is one of Bengaluru's busiest residential and start-up areas, with a high density of young working
professionals who order groceries after office hours. For a dark store here, the evening peak between 6 PM and
10 PM is the hardest shift to plan. Order volume is at its highest, traffic is slow, and the ten-minute promise
leaves little slack.</p>
<p>The store manager has to decide how many riders to schedule for this shift and on what vehicles. Two vehicle
types are available. Petrol-bike riders use their own motorcycles and are paid a fuel allowance. EV-scooter riders
use electric scooters rented from a fleet partner and swap batteries at a nearby swap station. Blinkit's parent
company, Zomato (renamed Eternal Ltd in 2025), joined the Climate Group's EV100 initiative in 2021, committing to
move its delivery fleet to electric vehicles. For this store, that commitment is modelled as a minimum number of EV
riders per shift.</p>
<p>The manager's question is simple to state: <b>what mix of petrol and EV riders delivers the forecast evening orders
at the lowest cost, while respecting the EV commitment, the battery-swap capacity and the space at the store?</b></p>

<h3>2.2 Data used</h3>
<p>Blinkit does not publish store-level data on rider pay, vehicle costs or orders per rider, and no public dataset
covers it. The model's inputs are therefore assumptions built from published figures: the retail price of petrol in
Bengaluru, reported per-order earnings of quick-commerce riders, EV rental and battery-swap prices, and disclosed
order volumes per dark store. Table 3 lists the source behind each number with a link. The values are realistic in
size but are not Blinkit's internal figures.</p>
{table(pd.DataFrame([
    ["Rider payout (base pay + peak incentive)", "₹600", "₹600", "Same payout whatever the vehicle"],
    ["Vehicle running cost", "₹120 (fuel, about 50 km at about ₹112 per litre)", "₹150 (₹120 rental + ₹30 battery swap)", "Bengaluru petrol price; EV rental and swap prices"],
    ["<b>Total cost per rider per shift</b>", "<b>₹720</b>", "<b>₹750</b>", "Objective coefficients"],
    ["Orders delivered per hour", "4.5", "3.5", "EVs lose time to battery swaps and have a lower top speed"],
    ["<b>Orders per rider per 4-hour shift</b>", "<b>18</b>", "<b>14</b>", "Demand-constraint coefficients"],
    ["Cost per order delivered", "₹40.00", "₹53.57", "Cost per rider divided by orders per rider"],
], columns=["Parameter", "Petrol bike (x₁)", "EV scooter (x₂)", "Basis"]), "Cost and productivity of one rider in the 6 PM to 10 PM shift.")}
{table(pd.DataFrame([
    ["Forecast evening-peak orders", "at least 1,250", "Demand forecast for a busy Koramangala store"],
    ["EV riders (sustainability commitment)", "at least 25", "Store-level share of the EV100 pledge"],
    ["Battery-swap slots near the store", "at most 40 EV riders", "One swap slot per EV rider per shift"],
    ["Rider waiting and parking space", "at most 80 riders in total", "Physical space outside the dark store"],
], columns=["Requirement or limit", "Value", "Reason"]), "Store-level requirements and limits.")}
{table(pd.DataFrame([
    ["Petrol running cost ₹120",
     "Petrol in Bengaluru was ₹111.68 per litre on 1 October 2026. A 4-hour peak shift covers about 50 km on a bike giving about 45 km per litre: 50 / 45 × ₹111.68 ≈ ₹124, taken as ₹120. Section 6.4 tests a 10% fuel rise.",
     link("Business Today, petrol price in Bangalore today", "https://www.businesstoday.in/fuel-price/petrol-price-in-bangalore-today")],
    ["Rider payout ₹600",
     "Quick-commerce riders earned ₹15 to ₹27 per order in high-density zones in November 2025. At 18 orders and about ₹25 per order that is ₹450, plus about ₹150 of peak-hour incentive.",
     link("Financial Express (14 Nov 2025), Fee cut pain for delivery partners", "https://www.magzter.com/en/stories/newspaper/Financial-Express-Bengaluru/FEE-CUT-PAIN-FOR-DELIVERY-PARTNERS")],
    ["EV rental ₹120 and swaps ₹30",
     "Delivery-partner EV rentals in Bengaluru cost about ₹200 to ₹275 a day including battery swaps; one full swap costs about ₹50. The evening shift is charged ₹150 of the day's cost.",
     link("Shadowfax, EV rental programme for delivery partners", "https://shadowfax.in/blogs/shadowfax-ev-rental-program-delivery-partners") + "<br>"
     + link("ThePrint, two-minute battery changes for delivery riders", "https://theprint.in/tech/two-minute-battery-changes-push-indias-delivery-riders-to-switch-to-e-scooters/881609")],
    ["Forecast of 1,250 peak orders",
     "Blinkit averaged roughly 1,400 orders per store per day in early 2026 (Zepto: 2,140). A high-density Koramangala store is assumed to run at about twice the network average, with about 40% of its orders in the 6 PM to 10 PM window.",
     link("Outlook Business, Zepto vs Blinkit vs Instamart order volumes and dark stores", "https://www.outlookbusiness.com/corporate/how-ipo-bound-zepto-compares-with-quick-commerce-rivals-blinkit-instamart-order-volumes-dark-stores-ebitda-expansion-plans")],
    ["Bengaluru as the setting",
     "Bengaluru is India's largest quick-commerce market by dark-store count (735 stores in August 2026), and Blinkit runs the most stores there (180).",
     link("Siasat / CLSA Quick Commerce Map, dark-store counts by city", "https://www.siasat.com/flipkart-minutes-overtakes-swiggy-instamart-in-dark-store-count-3531113/")],
    ["EV commitment of 25 riders",
     "Zomato joined the Climate Group's EV100 on 5 June 2021 and committed to a 100% electric delivery fleet by 2030. The parent company was renamed Eternal Ltd in February 2025; Blinkit is one of its businesses.",
     link("Climate Group, Zomato commits to 100% EV adoption by 2030", "https://www.theclimategroup.org/our-work/news/world-environment-day-zomato-commits-100-electric-vehicle-adoption-2030-joins-climate") + "<br>"
     + link("TechCrunch, India's Zomato to rebrand as Eternal", "https://techcrunch.com/2025/02/06/indias-zomato-to-rebrand-as-eternal")],
    ["Orders per hour (4.5 petrol, 3.5 EV); swap slots (40); store space (80)",
     "No published figure exists for these. They are assumed from typical 2 to 3 km delivery radii, order batching in the evening peak, and the time EV riders spend at swap stations. Section 6.3 shows how the plan changes as EV productivity varies.",
     "Assumption"],
], columns=["Input", "How the value was derived", "Source (link)"]), "Sources for the input data. Links checked on 21 November 2026; the Financial Express article sits behind a paywall.")}

<h3>2.3 Assumptions</h3>
<ol>
  <li><b>Deterministic demand.</b> The 1,250-order forecast is treated as known. Real demand varies from day to day;
      Section 6.3 tests how the plan changes when it does.</li>
  <li><b>Linearity.</b> Cost and orders delivered grow in direct proportion to the number of riders. There are no
      fixed costs and no discounts for scheduling many riders.</li>
  <li><b>Identical riders within a type.</b> Every petrol rider delivers 18 orders a shift and every EV rider 14. The
      averages already include the return trip to the store and the time EV riders spend swapping batteries.</li>
  <li><b>Riders are available.</b> The store can schedule any number of riders up to its space limit; the labour
      supply itself is not a constraint.</li>
  <li><b>One shift in isolation.</b> The evening peak is planned on its own, without linking it to the morning or
      afternoon shifts.</li>
  <li><b>Continuous variables.</b> The LP allows fractional riders. Since riders are whole people, the answer is
      checked with an integer version of the model (Section 5.3).</li>
  <li><b>Fixed EV commitment.</b> The minimum of 25 EV riders is a policy decision taken above the store, so the
      model treats it as a hard constraint rather than a cost to be traded off.</li>
</ol>
</section>
"""

model = f"""
<section class="chapter">
<h2>3. Mathematical Model</h2>
<h3>3.1 Decision variables</h3>
<p>{X1} = number of petrol-bike riders scheduled for the 6 PM to 10 PM shift<br>
{X2} = number of EV-scooter riders scheduled for the 6 PM to 10 PM shift</p>

<h3>3.2 Objective function</h3>
<p>Each petrol rider costs ₹720 per shift and each EV rider ₹750, so the total shift cost to be minimised is</p>
<div class="math">Minimise &nbsp; <i>Z</i> = 720 {X1} + 750 {X2}</div>

<h3>3.3 Constraints</h3>
<div class="math">
18 {X1} + 14 {X2} &ge; 1250 <span class="tag">(1) order demand</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{X2} &ge; 25 <span class="tag">(2) EV commitment</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{X2} &le; 40 <span class="tag">(3) battery-swap slots</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{X1} + {X2} &le; 80 <span class="tag">(4) store capacity</span>
</div>
<p>Constraint (1) says the riders on shift must be able to deliver at least the 1,250 forecast orders: each petrol
rider handles 18 and each EV rider 14. Constraint (2) is the EV pledge. Constraint (3) limits EV riders to the 40
battery-swap slots available, and constraint (4) limits the total fleet to the 80 riders the store has room for.</p>

<h3>3.4 Non-negativity</h3>
<div class="math">{X1} &ge; 0, &nbsp; {X2} &ge; 0</div>

<h3>3.5 Standard form for the Big M method</h3>
<p>To start the simplex method, every constraint becomes an equation. A slack variable is added to each "&le;" row
and a surplus variable is subtracted from each "&ge;" row. The two "&ge;" rows then have no variable that can start in
the basis at a positive value, so an artificial variable is added to each and given a large penalty cost <i>M</i>:</p>
<div class="math">
Minimise &nbsp; <i>Z</i> = 720 {X1} + 750 {X2} + 0<i>s</i><sub>1</sub> + 0<i>s</i><sub>2</sub> + 0<i>s</i><sub>3</sub> + 0<i>s</i><sub>4</sub> + <i>M A</i><sub>1</sub> + <i>M A</i><sub>2</sub><br>
18 {X1} + 14 {X2} &minus; <i>s</i><sub>1</sub> + <i>A</i><sub>1</sub> = 1250<br>
{X2} &minus; <i>s</i><sub>2</sub> + <i>A</i><sub>2</sub> = 25<br>
{X2} + <i>s</i><sub>3</sub> = 40<br>
{X1} + {X2} + <i>s</i><sub>4</sub> = 80<br>
all variables &ge; 0
</div>
<p>Here <i>s</i><sub>1</sub> and <i>s</i><sub>2</sub> are surplus variables, <i>s</i><sub>3</sub> and
<i>s</i><sub>4</sub> are slack variables, and <i>A</i><sub>1</sub>, <i>A</i><sub>2</sub> are artificial variables.</p>
</section>
"""

method = f"""
<section class="chapter">
<h2>4. Methodology</h2>
<p>The project followed the five stages in Figure 1. Solving the model is the centre of the work, and it was done
twice, by two different techniques, so each could check the other.</p>
{img("fig5_methodology.png", "Project methodology. Solving the LPP (stage 03) by the graphical and Big M methods is the focal stage.")}

<h3>4.1 Choice of technique</h3>
<p><b>Why linear programming.</b> The objective (total cost) and every constraint are linear in the number of
riders, there are two decisions, and the goal is a single best value. That is exactly the setting LP was designed
for. A transportation or assignment model would not fit, because nothing is being shipped between sources and
destinations and riders are not being matched one-to-one with tasks. Game theory does not apply either, as there is
no opponent.</p>
<p><b>Why the graphical method.</b> With only two decision variables, the whole problem can be drawn in the
{X1}{X2}-plane. The picture shows which constraints shape the feasible region and which are slack, which is useful
when explaining the result to a manager who has not studied OR.</p>
<p><b>Why the Big M method.</b> Two of the constraints are of the "&ge;" type. For these, the origin is not a
feasible starting point, so the ordinary simplex method has no obvious first basis. The Big M method fixes this by
adding artificial variables with a very large cost <i>M</i>. Minimisation then pushes the artificial variables out of
the basis, and once they are gone the tableau holds a genuine feasible solution. The alternative, the two-phase
method, would reach the same answer; Big M was chosen because it solves the problem in one pass and the penalty idea
is easy to follow in the tableaux. In the Python version, <i>M</i> is kept as a symbol (every value is stored as
<i>a</i> + <i>bM</i>) instead of a large number such as 10<sup>6</sup>, so the tableaux match the hand-worked textbook
format exactly and there is no rounding error from mixing very large and very small numbers.</p>

<h3>4.2 Steps of the graphical method</h3>
<ol>
  <li>Draw each constraint as a straight line by treating the inequality as an equation.</li>
  <li>Shade the side of each line that satisfies the inequality. The region satisfying all of them is the feasible
      region.</li>
  <li>Find every corner point of the feasible region by solving pairs of boundary equations.</li>
  <li>Evaluate <i>Z</i> at every corner. For a minimisation problem, the corner with the smallest <i>Z</i> is optimal
      (the corner-point theorem).</li>
  <li>Confirm with an iso-cost line: draw 720{X1} + 750{X2} = <i>k</i> and move it towards the origin. The last
      feasible point it touches is the optimum.</li>
</ol>

<h3>4.3 Steps of the Big M method</h3>
<p>Figure 2 shows the algorithm as it was applied. Starting from the standard form in Section 3.5, the initial
basis is {{<i>A</i><sub>1</sub>, <i>A</i><sub>2</sub>, <i>s</i><sub>3</sub>, <i>s</i><sub>4</sub>}}. In each iteration
the net evaluations <i>C<sub>j</sub></i> &minus; <i>Z<sub>j</sub></i> are computed. For a minimisation problem the
tableau is optimal once all of them are non-negative. Otherwise the variable with the most negative
<i>C<sub>j</sub></i> &minus; <i>Z<sub>j</sub></i> enters, the minimum-ratio test picks the variable that leaves, and the
tableau is pivoted. At the end, if an artificial variable is still in the basis at a positive level the problem has no
feasible solution; if not, the solution is optimal.</p>
{img("fig6_big_m_flowchart.png", "The Big M simplex algorithm used in this project. Shape shows the type of step; the orange path is the route to the optimum, reached after two pivots.", "74%")}

<h3>4.4 Verification and sensitivity analysis</h3>
<p>The graphical and Big M answers were checked against two independent solvers: PuLP (calling the HiGHS solver) and
SciPy's <code>linprog</code>. The model was also re-solved with {X1} and {X2} forced to be integers, since riders are
whole people. Finally, the model was re-solved many times with one input changed at a time (costs, demand, the EV
commitment and EV productivity) to see how stable the optimal plan is and which inputs actually matter. This is
reported in Sections 6.3 and 6.4.</p>
</section>
"""

libs = pd.DataFrame([
    ["Python", "3.14", "Programming language"],
    ["PuLP", "4.3.1", "Writes the LPP in algebraic form and passes it to a solver"],
    ["HiGHS (via highspy)", "1.16.0", "Open-source LP/MIP solver called by PuLP; also returns shadow prices"],
    ["SciPy", "1.18.1", "scipy.optimize.linprog as an independent cross-check"],
    ["NumPy", "2.5.4", "Solving pairs of line equations for the corner points"],
    ["pandas", "3.1.1", "Output tables"],
    ["Matplotlib", "3.11.2", "Graphical-method plots and sensitivity charts"],
    ["fractions (standard library)", "-", "Exact arithmetic inside the Big M tableaux"],
    ["Playwright + diagram-design skill", "-", "Renders the methodology and flowchart diagrams"],
], columns=["Library", "Version", "Used for"])

files = pd.DataFrame([
    ["data.py", "All inputs in one place: costs, productivity, demand and limits"],
    ["lp_model_pulp.py", "Builds and solves the LPP with PuLP; SciPy cross-check; integer check; shadow prices"],
    ["big_m_method.py", "Big M simplex written from scratch with symbolic M; prints every tableau"],
    ["graphical_method.py", "Corner-point table and the graphical-method figures"],
    ["sensitivity_analysis.py", "Cost and right-hand-side ranging, EV productivity and what-if scenarios"],
    ["diagrams.py", "Methodology and Big M flowchart diagrams"],
    ["run_all.py", "Runs every step in order and regenerates all tables and figures"],
], columns=["File", "Purpose"])

big_m_iter = bigm_summary.copy()
big_m_iter = big_m_iter[["Iteration", "Basis", "x1", "x2", "Z", "Entering", "Leaving", "Key element"]]
big_m_iter.columns = ["Tableau", "Basic variables", "x₁", "x₂", "Z", "Entering", "Leaving", "Key element"]
big_m_iter["Basic variables"] = big_m_iter["Basic variables"].map(sub)
big_m_iter["Entering"] = big_m_iter["Entering"].map(sub)
big_m_iter["Leaving"] = big_m_iter["Leaving"].map(sub)
big_m_iter["x₁"] = big_m_iter["x₁"].map(lambda v: f"{v:g}" if v == int(v) else f"{v:.2f}")
big_m_iter["x₂"] = big_m_iter["x₂"].map(lambda v: f"{v:g}")

corner_t = corner.copy()
corner_t["Formed by"] = corner_t["Formed by"].str.replace(" ∩ ", " and ", regex=False)
corner_t["Z (Rs)"] = corner_t["Z (Rs)"].map(rs)
corner_t.columns = ["Corner", "x₁", "x₂", "Intersection of", "Z = 720x₁ + 750x₂", "Optimal?"]
corner_t["x₁"] = corner_t["x₁"].map(lambda v: f"{v:g}")
corner_t["x₂"] = corner_t["x₂"].map(lambda v: f"{v:g}")
corner_hl = {(0, c): "hl" for c in corner_t.columns}

sol_t = sol.copy()
for c in ["PuLP (LP)", "PuLP (Integer)", "SciPy"]:
    sol_t[c] = [f"{v:g}" if i < 2 else rs(v) for i, v in enumerate(sol_t[c])]
sol_t.insert(1, "Graphical", ["50", "25", "₹54,750"])
sol_t.insert(2, "Big M", ["50", "25", "₹54,750"])
sol_t.columns = ["Quantity", "Graphical", "Big M", "PuLP (LP)", "PuLP (integer)", "SciPy linprog"]

cons_t = cons.copy()
cons_t["Type"] = cons_t["Type"].map({">=": "≥", "<=": "≤"})
cons_t["LHS at optimum"] = cons_t["LHS at optimum"].map(lambda v: f"{v:g}")
cons_t["Slack/Surplus"] = cons_t["Slack/Surplus"].map(lambda v: f"{v:g}")
cons_t["Shadow price (Rs per unit RHS)"] = cons_t["Shadow price (Rs per unit RHS)"].map(lambda v: f"₹{v:g}")
cons_t.columns = ["Constraint", "Type", "RHS", "Used at optimum", "Slack / surplus", "Binding?", "Shadow price"]

solution = f"""
<section class="chapter">
<h2>5. Solution Using Python</h2>
<p>Python was chosen over R because PuLP lets the model be written almost exactly as it appears on paper, which makes
the code easy to check against Section 3, and because one language could handle the solver, the hand-written Big M
tableaux and the figures. All code is commented; the full source code of every file is on GitHub ({GITHUB}).</p>

<h3>5.1 Libraries and project files</h3>
{table(libs, "Software used.")}
{table(files, "Project files. Running <code>python run_all.py</code> reproduces every table and figure in this report.")}

<h3>5.2 Code</h3>
<p>Listing 1 builds the LPP. Each line of the model maps to one line of Section 3: the decision variables with
their non-negativity bounds, the objective, and the four constraints read from <code>data.py</code>.</p>
{code(SRC_BUILD, "Listing 1. Building the LPP with PuLP (lp_model_pulp.py)")}
<p>Listing 2 is the number type that keeps <i>M</i> symbolic. Each quantity is stored as a constant part and an
<i>M</i> part. Because <i>M</i> is larger than any number it is compared with, two values are compared on their
<i>M</i> parts first and on the constants only when the <i>M</i> parts are equal.</p>
{code(SRC_MVAL, "Listing 2. Values of the form a + bM (big_m_method.py)")}
<p>Listing 3 is the simplex loop: compute <i>C<sub>j</sub></i> &minus; <i>Z<sub>j</sub></i>, stop when none is
negative, otherwise choose the entering variable, run the minimum-ratio test and pivot. Exact fractions are used
throughout, so values such as 625/9 appear exactly as they would in a hand calculation.</p>
{code(SRC_SIMPLEX, "Listing 3. The Big M simplex iterations (big_m_method.py)")}
<p>Listing 4 finds the corner points for the graphical method by intersecting every pair of boundary lines and
keeping only the points that satisfy all constraints.</p>
{code(SRC_CORNERS, "Listing 4. Corner points of the feasible region (graphical_method.py)")}

<h3>5.3 Output tables</h3>
<p><b>Graphical method.</b> The feasible region has four corners. Evaluating the objective at each gives Table 6.</p>
{table(corner_t, "Corner-point evaluation (graphical method). The smallest cost is at corner A.", highlight=corner_hl)}

<p><b>Big M method.</b> Tables 7 to 9 are the three simplex tableaux printed by <code>big_m_method.py</code>. The
key element of each pivot is shaded, and the last row of each tableau holds <i>C<sub>j</sub></i> &minus;
<i>Z<sub>j</sub></i>.</p>
{tableau_html(0, "Initial tableau. The most negative C<sub>j</sub> &minus; Z<sub>j</sub> is 720 &minus; 18M, so x<sub>1</sub> enters; the minimum ratio 625/9 makes A<sub>1</sub> leave. Key element 18.")}
{tableau_html(1, "Tableau 1. Only 190 &minus; M is negative, so x<sub>2</sub> enters; the minimum ratio 25 makes A<sub>2</sub> leave. Key element 1.")}
{tableau_html(2, "Tableau 2 (optimal). Every C<sub>j</sub> &minus; Z<sub>j</sub> is now non-negative and both artificial variables have left the basis.")}
{table(big_m_iter, "Summary of the Big M iterations.")}
<p>The optimal tableau gives {X1} = 50, {X2} = 25 and <i>Z</i> = ₹54,750, with <i>s</i><sub>3</sub> = 15 and
<i>s</i><sub>4</sub> = 5 still in the basis. No non-basic variable has <i>C<sub>j</sub></i> &minus; <i>Z<sub>j</sub></i>
= 0, so the optimum is unique.</p>

<p><b>Solver verification.</b> Table 11 compares all five routes to the answer. They agree exactly. The integer model
returns the same plan, so the LP optimum needs no rounding.</p>
{table(sol_t, "The same optimum from every method.")}
<p><b>Constraint analysis.</b> PuLP also reports how much of each resource the plan uses and the shadow price
(dual value) of each constraint. These match the <i>C<sub>j</sub></i> &minus; <i>Z<sub>j</sub></i> values under
<i>s</i><sub>1</sub> and <i>s</i><sub>2</sub> in the optimal tableau (40 and 190).</p>
{table(cons_t, "Slack, surplus and shadow price of each constraint at the optimum.")}
</section>
"""

ranges = pd.DataFrame([
    ["Cost of a petrol rider (c₁)", "₹720", "Up to ₹964.29 per shift", "Petrol would have to cost 34% more before the plan changes"],
    ["Cost of an EV rider (c₂)", "₹750", "₹560 per shift and above", "EV riders would need to cost less than the rider payout alone"],
    ["Forecast demand", "1,250 orders", "350 to 1,340 orders", "Each extra order costs ₹40; above 1,340 the model is infeasible"],
    ["EV orders per shift", "14", "Below 18.75", "Above 18.75 orders an EV rider is cheaper per order than a petrol rider"],
], columns=["Input", "Current value", "Plan (50, 25) stays optimal for", "What it means"])

scen_t = scen.copy()
scen_t = scen_t[["Scenario", "Petrol riders x1", "EV riders x2", "Total cost Z (Rs)", "Change vs base (Rs)", "Cost per order (Rs)"]]
scen_t.columns = ["Scenario", "x₁", "x₂", "Cost Z", "Change vs base", "Cost per order"]
for c in ["x₁", "x₂"]:
    scen_t[c] = scen_t[c].map(lambda v: "" if pd.isna(v) else f"{v:g}")
scen_t["Cost Z"] = scen_t["Cost Z"].map(lambda v: "Infeasible" if pd.isna(v) else rs(v))
scen_t["Change vs base"] = scen_t["Change vs base"].map(
    lambda v: "" if pd.isna(v) else ("-" if v == 0 else (f"+₹{v:,.0f}" if v > 0 else f"&minus;₹{-v:,.0f}")))
scen_t["Cost per order"] = scen_t["Cost per order"].map(lambda v: "" if pd.isna(v) else f"₹{v:.2f}")
scen_hl = {(0, c): "hl" for c in scen_t.columns}

results = f"""
<section class="chapter">
<h2>6. Results and Interpretation</h2>
<h3>6.1 Optimal solution</h3>
<div class="callout"><p><b>Schedule 50 petrol-bike riders and 25 EV-scooter riders for the 6 PM to 10 PM shift.
The minimum cost is ₹54,750 per shift, or ₹43.80 per order delivered.</b> This plan delivers exactly the 1,250
forecast orders, meets the EV commitment exactly, uses 25 of the 40 battery-swap slots and leaves room for 5 more
riders at the store.</p></div>
<p>Figure 3 shows the graphical solution. The feasible region is a thin band between the demand line and the
store-capacity line, cut off at the bottom by the EV commitment and at the top by the swap-slot limit. The iso-cost
line touches the region last at corner A, where the demand and EV lines cross.</p>
{img("fig1_graphical_method.png", "Graphical method. Panel (a) shows all four constraints; panel (b) zooms in on the feasible region, its corner points and the iso-cost lines. Corner A (50, 25) is optimal.")}
<p>Figure 4 draws the Big M iterations on the same graph. The method starts at the origin, which is not feasible
(the artificial variables are carrying the demand and EV requirements at a cost of 1275<i>M</i>). The first pivot
moves along the {X1} axis to (69.44, 0). That point meets demand with petrol riders alone but still breaks the EV
rule, which is why <i>A</i><sub>2</sub> is still in the basis. The second pivot brings in EV riders and lands on corner
A, the same point the graphical method found.</p>
{img("fig2_big_m_path.png", "Path of the Big M iterations. Only the final point lies inside the feasible region.", "60%")}

<h3>6.2 What the shadow prices say</h3>
<p>Two constraints are binding at the optimum, and their shadow prices carry most of the managerial meaning.</p>
<p><b>Demand: ₹40 per extra order.</b> If the forecast rises by one order, the cheapest way to serve it is with more
petrol-rider time, which costs ₹720 / 18 = ₹40 per order. This is the true marginal cost of demand for this store, and
it holds anywhere between 350 and 1,340 orders.</p>
<p><b>EV commitment: ₹190 per EV rider.</b> Each EV rider required by the pledge replaces 14 orders of petrol capacity
(worth 14 &times; ₹40 = ₹560) at a cost of ₹750, so the net cost is ₹190. The 25-rider commitment therefore costs
25 &times; ₹190 = <b>₹4,750 per shift</b> compared with an all-petrol fleet. Over a year of evening peaks that is about
₹17.3 lakh for this one store.</p>
<p>The swap-slot and capacity constraints have spare room (15 slots and 5 rider spaces), so their shadow prices are
zero. Adding more swap slots or parking today would not lower the cost. As a check, 1,250 &times; ₹40 + 25 &times;
₹190 = ₹54,750, the same as the optimal cost, as LP duality says it must be.</p>

<h3>6.3 Sensitivity analysis</h3>
<p>Each input was changed on its own across a wide range and the model re-solved each time. Table 13 lists how far
each input can move before the 50-and-25 plan stops being optimal, and Figure 5 plots the results.</p>
{table(ranges, "Ranges over which the optimal plan stays the same.")}
{img("fig3_sensitivity.png", "Sensitivity analysis. (a) Cost rises at ₹40 per order until the store runs out of space at 1,340 orders. (b) Each EV rider committed adds ₹190. (c) and (d) EV riders only become the preferred choice below ₹560 per shift or above 18.75 orders per shift.")}
<p>The plan is very stable with respect to cost. Petrol would have to become 34% more expensive per rider before
the mix changes, and EV riders would have to cost ₹190 less per shift, which is more than their entire running cost.
Demand is a different story: the store can serve at most 1,340 orders in this shift, only 7.2% above the forecast.</p>

<h3>6.4 What-if scenarios</h3>
<p>Table 14 and Figure 6 re-optimise the model for situations a store manager could realistically face.</p>
{table(scen_t, "Re-optimised plan under each scenario. Fractional values are LP results; in practice they are rounded up (for example 69.44 becomes 70 riders).", highlight=scen_hl)}
{img("fig4_scenarios.png", "Minimum shift cost under each scenario, with the change from the base plan and the optimal rider mix.")}

<h3>6.5 Managerial insights</h3>
<ol>
  <li><b>Use EV riders only up to the commitment.</b> At current costs a petrol rider delivers an order for ₹40 and
      an EV rider for ₹53.57, so the cheapest plan uses exactly the 25 EV riders the pledge asks for and no more.</li>
  <li><b>The real price of going green is known and modest.</b> The pledge costs ₹4,750 per shift, about ₹3.80 on
      every order. A 50% EV share would cost ₹2,672 more again. Head office can now weigh these figures against the
      emission savings and the brand value of the pledge instead of debating in the abstract.</li>
  <li><b>EVs will pay off through productivity.</b> Halving the battery-swap fee saves only ₹375 a
      shift and does not change the mix. Raising EV productivity from 14 to 16 orders a shift saves ₹2,000, and above
      18.75 orders EVs become the cheaper vehicle outright. Faster swaps, better routing for EV riders or
      higher-speed scooters would do more than negotiating a lower rental.</li>
  <li><b>Store space is the hidden bottleneck.</b> Space is not binding today, but it caps the shift at 1,340
      orders. A rainy evening that pushes demand to 1,450 orders makes the plan infeasible. Adding room for 10 more
      riders (capacity 90) restores feasibility at ₹62,750. The manager should arrange overflow parking or a
      standby-rider agreement well before the monsoon starts.</li>
  <li><b>Fuel price shocks are not a threat to the plan.</b> A 10% rise in petrol prices adds only ₹600 to the
      shift and leaves the rider mix unchanged.</li>
</ol>

<h3>6.6 Practical implications</h3>
<p>The model gives the store manager a staffing rule that works every evening: schedule enough petrol riders to
cover the forecast after the committed EV riders have done their share, which is (forecast &minus; 14 &times; EV
commitment) / 18. For the base case that is (1,250 &minus; 350) / 18 = 50. The rule can be applied each evening with
that day's forecast, as long as the forecast stays under 1,340 orders.</p>
<p>For Blinkit's city and sustainability teams, the shadow price of ₹190 per EV rider gives a clear basis for
budgeting the EV transition store by store. It also points investment towards EV rider productivity and store space.
Cheaper swap fees and extra swap slots would barely change today's cost.</p>
</section>
"""

conclusion = f"""
<section class="chapter">
<h2>7. Conclusion</h2>
<h3>7.1 Summary of findings</h3>
<p>This project modelled the evening-peak rider fleet of a Blinkit dark store in Koramangala as a two-variable
linear programming problem with four constraints. The graphical method and the Big M method, worked through all
three simplex tableaux, gave the same unique optimum of 50 petrol-bike riders and 25 EV-scooter riders at ₹54,750
per shift. PuLP with the HiGHS solver, SciPy's linprog and an integer version of the model all confirmed it.</p>
<p>The shadow prices show that each extra order costs ₹40 and each committed EV rider ₹190, which puts the cost of
the store's EV pledge at ₹4,750 per shift. In the sensitivity analysis the plan barely moved when fuel prices or
swap fees changed. EV riders only became worthwhile when their productivity rose, and store space capped the shift
at 1,340 orders. That last limit is the most urgent operational risk this analysis uncovered.</p>

<h3>7.2 Limitations and scope for future improvement</h3>
<p>The model treats demand as fixed. Real evening demand varies, and a stochastic or chance-constrained version
built on actual order history could plan for, say, 95% of evenings instead of the average one.</p>
<p>It also plans one shift at one store. Riders often work more than one shift and nearby dark stores can share them,
so a multi-period, multi-store model would be closer to reality. That model would have far more than two variables
and would need the simplex method or a solver; the graphical method would no longer apply.</p>
<p>The EV count was fixed in advance as a policy. Goal programming could instead trade cost against emissions
directly and let the model suggest the EV share. Integer riders, delivery-time targets and limits on how many riders
are available on a given evening would also bring the model closer to how the store schedules in practice.</p>
<p>The most useful next step is to replace the illustrative cost and productivity figures with real store data and
compare the model's recommendations with a few weeks of actual shifts.</p>
</section>
"""

references = """
<section class="chapter refs">
<h2>8. References</h2>
<h3>Textbooks and papers</h3>
<p>Charnes, A., Cooper, W. W., &amp; Henderson, A. (1953). <i>An introduction to linear programming</i>. Wiley.</p>
<p>Harris, C. R., Millman, K. J., van der Walt, S. J., et al. (2020). Array programming with NumPy. <i>Nature, 585</i>, 357&#8209;362. <a href="https://doi.org/10.1038/s41586-020-2649-2">https://doi.org/10.1038/s41586-020-2649-2</a></p>
<p>Hillier, F. S., &amp; Lieberman, G. J. (2021). <i>Introduction to operations research</i> (11th ed.). McGraw-Hill Education. ISBN 978-1-259-87299-0. <a href="https://www.mheducation.com/highered/product/9781259872990">https://www.mheducation.com/highered/product/9781259872990</a></p>
<p>Huangfu, Q., &amp; Hall, J. A. J. (2018). Parallelizing the dual revised simplex method. <i>Mathematical Programming Computation, 10</i>(1), 119&#8209;142. <a href="https://doi.org/10.1007/s12532-017-0130-5">https://doi.org/10.1007/s12532-017-0130-5</a></p>
<p>Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. <i>Computing in Science &amp; Engineering, 9</i>(3), 90&#8209;95. <a href="https://doi.org/10.1109/MCSE.2007.55">https://doi.org/10.1109/MCSE.2007.55</a></p>
<p>McKinney, W. (2010). Data structures for statistical computing in Python. In <i>Proceedings of the 9th Python in Science Conference</i> (pp. 56&#8209;61). <a href="https://doi.org/10.25080/Majora-92bf1922-00a">https://doi.org/10.25080/Majora-92bf1922-00a</a></p>
<p>Swarup, K., Gupta, P. K., &amp; Mohan, M. (2018). <i>Introduction to management science: Operations research</i> (19th rev. ed., reprint). Sultan Chand &amp; Sons. ISBN 978-93-5161-101-1.</p>
<p>Taha, H. A. (2017). <i>Operations research: An introduction</i> (10th ed.). Pearson. ISBN 978-0-13-444401-7.</p>
<p>Virtanen, P., Gommers, R., Oliphant, T. E., et al. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. <i>Nature Methods, 17</i>, 261&#8209;272. <a href="https://doi.org/10.1038/s41592-019-0686-2">https://doi.org/10.1038/s41592-019-0686-2</a></p>

<h3>Software and documentation</h3>
<p>HiGHS. (2026). <i>HiGHS: High-performance software for linear optimization</i> (Version 1.16.0) [Computer software]. <a href="https://highs.dev">https://highs.dev</a></p>
<p>Lavery, C. (2026). <i>diagram-design</i> [Computer software, MIT licence]. GitHub. <a href="https://github.com/cathrynlavery/diagram-design">https://github.com/cathrynlavery/diagram-design</a></p>
<p>Mitchell, S., O'Sullivan, M., &amp; Dunning, I. (2011). <i>PuLP: A linear programming toolkit for Python</i>. Department of Engineering Science, The University of Auckland. Documentation: <a href="https://coin-or.github.io/pulp/">https://coin-or.github.io/pulp/</a></p>
<p>SciPy Developers. (2026). <i>scipy.optimize.linprog</i> (Version 1.18.1) [Documentation]. <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html">https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html</a></p>

<h3>Data and news sources for the model inputs</h3>
<p>Business Today. (2026). <i>Petrol price in Bangalore today</i>. Retrieved 21 November 2026, from <a href="https://www.businesstoday.in/fuel-price/petrol-price-in-bangalore-today">https://www.businesstoday.in/fuel-price/petrol-price-in-bangalore-today</a></p>
<p>Climate Group. (2021, June 5). <i>World Environment Day: Zomato commits to 100% electric vehicle adoption by 2030, joins Climate Group's EV100</i>. <a href="https://www.theclimategroup.org/our-work/news/world-environment-day-zomato-commits-100-electric-vehicle-adoption-2030-joins-climate">https://www.theclimategroup.org/our-work/news/world-environment-day-zomato-commits-100-electric-vehicle-adoption-2030-joins-climate</a></p>
<p>Hussain, A. (2025, November 14). Fee cut pain for delivery partners. <i>Financial Express</i>. <a href="https://www.magzter.com/en/stories/newspaper/Financial-Express-Bengaluru/FEE-CUT-PAIN-FOR-DELIVERY-PARTNERS">https://www.magzter.com/en/stories/newspaper/Financial-Express-Bengaluru/FEE-CUT-PAIN-FOR-DELIVERY-PARTNERS</a></p>
<p>Outlook Business. (2026). <i>How IPO-bound Zepto stacks up against quick commerce rivals Blinkit and Instamart</i>. <a href="https://www.outlookbusiness.com/corporate/how-ipo-bound-zepto-compares-with-quick-commerce-rivals-blinkit-instamart-order-volumes-dark-stores-ebitda-expansion-plans">https://www.outlookbusiness.com/corporate/how-ipo-bound-zepto-compares-with-quick-commerce-rivals-blinkit-instamart-order-volumes-dark-stores-ebitda-expansion-plans</a></p>
<p>Shadowfax. (n.d.). <i>Shadowfax EV rental program for delivery partners</i>. Retrieved 21 November 2026, from <a href="https://shadowfax.in/blogs/shadowfax-ev-rental-program-delivery-partners">https://shadowfax.in/blogs/shadowfax-ev-rental-program-delivery-partners</a></p>
<p>Siasat. (2026). <i>Flipkart Minutes overtakes Swiggy Instamart in dark-store count</i> [citing the CLSA Quick Commerce Map]. <a href="https://www.siasat.com/flipkart-minutes-overtakes-swiggy-instamart-in-dark-store-count-3531113/">https://www.siasat.com/flipkart-minutes-overtakes-swiggy-instamart-in-dark-store-count-3531113/</a></p>
<p>TechCrunch. (2025, February 6). <i>India's Zomato to rebrand as Eternal</i>. <a href="https://techcrunch.com/2025/02/06/indias-zomato-to-rebrand-as-eternal">https://techcrunch.com/2025/02/06/indias-zomato-to-rebrand-as-eternal</a></p>
<p>ThePrint. (n.d.). <i>Two-minute battery changes push India's delivery riders to switch to e-scooters</i>. <a href="https://theprint.in/tech/two-minute-battery-changes-push-indias-delivery-riders-to-switch-to-e-scooters/881609">https://theprint.in/tech/two-minute-battery-changes-push-indias-delivery-riders-to-switch-to-e-scooters/881609</a></p>
</section>
"""



body = "".join([intro, problem, model, method, solution, results, conclusion, references])


def page(content):
    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>OR Mini Project</title>"
            + FONTS + "<style>" + CSS + "</style></head><body>" + content + "</body></html>")


def render_pdf():
    from playwright.sync_api import sync_playwright
    from pypdf import PdfReader, PdfWriter

    full_html = OUT_HTML
    title_html = ROOT / "outputs" / "report_title.html"
    full_html.write_text(page(title_page + body), encoding="utf-8")
    title_html.write_text(page(title_page), encoding="utf-8")
    tmp_full, tmp_title = ROOT / "outputs" / "_full.pdf", ROOT / "outputs" / "_title.pdf"

    footer = ("<div style='width:100%;font-family:Times New Roman,serif;font-size:8.5pt;color:#000;"
              "padding:0 18mm;display:flex;justify-content:flex-end'>"
              "<span>Page <span class='pageNumber'></span> of <span class='totalPages'></span></span></div>")
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel="msedge")
        except Exception:
            browser = p.chromium.launch()
        pg = browser.new_page()
        for src, dst, foot in [(full_html, tmp_full, True), (title_html, tmp_title, False)]:
            pg.goto(src.resolve().as_uri(), wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            pg.pdf(path=str(dst), format="A4", print_background=True, prefer_css_page_size=True,
                   display_header_footer=foot, header_template="<div></div>",
                   footer_template=footer if foot else "<div></div>")
        browser.close()

    # title page without footer + rest of report with page numbers
    writer = PdfWriter()
    writer.add_page(PdfReader(str(tmp_title)).pages[0])
    for pg_ in PdfReader(str(tmp_full)).pages[1:]:
        writer.add_page(pg_)
    writer.add_metadata({"/Title": "Optimising the Evening-Peak Rider Fleet of a Blinkit Dark Store in Bengaluru",
                         "/Author": "Jitvan Chadha (2440222)", "/Subject": "STA 402 C Operations Research Mini Project"})
    with open(OUT_PDF, "wb") as f:
        writer.write(f)
    tmp_full.unlink()
    tmp_title.unlink()
    title_html.unlink()
    print(f"Saved {OUT_PDF} ({len(writer.pages)} pages)")


if __name__ == "__main__":
    render_pdf()
