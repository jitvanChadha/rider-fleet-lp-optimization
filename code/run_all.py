"""
run_all.py
----------
Runs the complete analysis in order and regenerates every table and figure.

    python run_all.py

Requirements: numpy, scipy, pandas, matplotlib, pulp (>= 4), highspy, playwright
(diagrams render with the Microsoft Edge browser that ships with Windows)
    pip install -r requirements.txt
"""

import big_m_method
import graphical_method
import lp_model_pulp
import diagrams
import sensitivity_analysis

STEPS = [
    ("LPP solved with PuLP + SciPy cross-check", lp_model_pulp.main),
    ("Big M method (simplex tableaux)", big_m_method.main),
    ("Graphical method (Figures 1-2)", graphical_method.main),
    ("Sensitivity and scenario analysis (Figures 3-4)", sensitivity_analysis.main),
    ("Diagrams via diagram-design skill (Figures 5-6)", diagrams.main),
]

if __name__ == "__main__":
    for i, (title, fn) in enumerate(STEPS, 1):
        print("\n" + "#" * 92)
        print(f"# STEP {i}: {title}")
        print("#" * 92)
        fn()
    print("\nAll outputs written to ../outputs/figures and ../outputs/tables")
