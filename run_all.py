"""Run the complete project pipeline end to end.

    python run_all.py

Requires data/marketing_AB.csv (see data/README.md). Takes about 1-2 minutes.
"""
import time

from src import (ab_test, analyze_marketing_ab, build_excel, build_notebook,
                 build_report, dashboard, data_prep, eda)

STEPS = [
    ("1/8 Clean data + core tables + base charts (analyze_marketing_ab.py)", analyze_marketing_ab.main),
    ("2/8 Feature engineering + data-quality audit (data_prep.py)", data_prep.run),
    ("3/8 A/B test, validity checks, segments, regression (ab_test.py)", ab_test.run),
    ("4/8 EDA figures (eda.py)", eda.run),
    ("5/8 Dashboards (dashboard.py)", dashboard.run),
    ("6/8 Excel workbook (build_excel.py)", build_excel.run),
    ("7/8 Executed notebook (build_notebook.py)", build_notebook.run),
    ("8/8 Word + PDF report (build_report.py)", build_report.run),
]

if __name__ == "__main__":
    t0 = time.time()
    for name, fn in STEPS:
        print(f"\n>>> {name}")
        fn()
    print(f"\nAll done in {time.time() - t0:.0f}s.")
