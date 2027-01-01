"""Build an Excel summary workbook (live formulas) for MIS-style reporting."""
import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from src import config as C

FONT = "Arial"
HDR_FILL = PatternFill("solid", fgColor="1F3A8A")
INPUT_FONT = Font(name=FONT, color="0000FF")
BASE = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
THIN = Side(style="thin", color="D1D5DB")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _hdr(ws, row, headers):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        c.fill = HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BOX
    ws.row_dimensions[row].height = 32


def _segment_sheet(wb, name, csv, key, label, categories=None, chart="bar"):
    t = pd.read_csv(C.TABLES_DIR / csv)
    ws = wb.create_sheet(name)
    ws["A1"] = f"A/B test results by {label}"; ws["A1"].font = Font(name=FONT, size=14, bold=True)
    ws["A2"] = "Blue = inputs from the analysis (user and conversion counts). Black = live formulas."
    ws["A2"].font = Font(name=FONT, size=9, italic=True, color="6B7280")
    heads = [label, "Users (Ad)", "Users (PSA)", "Conversions (Ad)", "Conversions (PSA)",
             "CR Ad", "CR PSA", "Uplift (pp)", "Relative lift", "p-value (z-test)", "Holm-adj. p", "Significant?"]
    _hdr(ws, 4, heads)
    for i, r in enumerate(t.itertuples(index=False), 5):
        rec = r._asdict()
        ws.cell(row=i, column=1, value=str(rec[key]))
        for col, f in zip((2, 3, 4, 5), ("n_ad", "n_psa", "conv_ad", "conv_psa")):
            c = ws.cell(row=i, column=col, value=int(rec[f])); c.font = INPUT_FONT; c.number_format = "#,##0"
        ws.cell(row=i, column=6, value=f"=D{i}/B{i}").number_format = "0.00%"
        ws.cell(row=i, column=7, value=f"=E{i}/C{i}").number_format = "0.00%"
        ws.cell(row=i, column=8, value=f"=(F{i}-G{i})*100").number_format = "0.00"
        ws.cell(row=i, column=9, value=f'=IF(G{i}=0,"n/a",F{i}/G{i}-1)').number_format = "0.0%"
        # pooled two-proportion z-test
        pooled = f"((D{i}+E{i})/(B{i}+C{i}))"
        z = f"(F{i}-G{i})/SQRT({pooled}*(1-{pooled})*(1/B{i}+1/C{i}))"
        ws.cell(row=i, column=10, value=f"=2*(1-NORMSDIST(ABS({z})))").number_format = "0.0000"
        c = ws.cell(row=i, column=11, value=float(rec["p_holm"])); c.font = INPUT_FONT; c.number_format = "0.0000"
        ws.cell(row=i, column=12, value=f'=IF(K{i}<0.05,"Yes","No")')
        for col in range(1, 13):
            cell = ws.cell(row=i, column=col); cell.border = BOX
            if cell.font != INPUT_FONT:
                cell.font = BASE
    last = 4 + len(t)
    ws.cell(row=last + 2, column=1, value="Note: Holm-adjusted p-values are computed in Python (src/ab_test.py) and pasted as inputs; all other columns recalculate.").font = Font(name=FONT, size=9, italic=True)
    for col in range(1, 13):
        ws.column_dimensions[get_column_letter(col)].width = 15 if col > 1 else 18
    ws.freeze_panes = "B5"
    cats = Reference(ws, min_col=1, min_row=5, max_row=last)
    if chart == "line":
        ch = LineChart()
    else:
        ch = BarChart(); ch.type = "col"
    ch.title = f"Conversion rate by {label}"; ch.y_axis.title = "Conversion rate"; ch.y_axis.number_format = "0%"
    ch.add_data(Reference(ws, min_col=6, max_col=7, min_row=4, max_row=last), titles_from_data=True)
    ch.set_categories(cats); ch.height = 8.5; ch.width = 20
    ch.x_axis.delete = False; ch.y_axis.delete = False
    ws.add_chart(ch, f"A{last + 4}")
    return ws


def run():
    m = json.loads((C.RESULTS_DIR / "metrics.json").read_text())
    wb = Workbook()
    ws = wb.active; ws.title = "Summary"
    ws["A1"] = "Marketing A/B Test - Summary"; ws["A1"].font = Font(name=FONT, size=16, bold=True, color="1F3A8A")
    ws["A2"] = "Ad (treatment) vs PSA (control). Blue cells are inputs; every other number is a live formula."
    ws["A2"].font = Font(name=FONT, size=9, italic=True, color="6B7280")
    _hdr(ws, 4, ["Metric", "Ad (Treatment)", "PSA (Control)"])
    rows = [("Users", m["n_ad"], m["n_psa"]), ("Conversions", m["conversions_ad"], m["conversions_psa"])]
    for i, (lab, a, p) in enumerate(rows, 5):
        ws.cell(row=i, column=1, value=lab)
        for col, v in ((2, a), (3, p)):
            c = ws.cell(row=i, column=col, value=int(v)); c.font = INPUT_FONT; c.number_format = "#,##0"
    ws["A7"] = "Conversion rate"; ws["B7"] = "=B6/B5"; ws["C7"] = "=C6/C5"
    ws["B7"].number_format = ws["C7"].number_format = "0.000%"
    ws["A9"] = "Test statistics"; ws["A9"].font = BOLD
    stats_rows = [
        ("Absolute uplift (percentage points)", "=(B7-C7)*100", "0.000"),
        ("Relative lift", "=B7/C7-1", "0.0%"),
        ("Pooled conversion rate", "=(B6+C6)/(B5+C5)", "0.000%"),
        ("Standard error (pooled)", "=SQRT(B12*(1-B12)*(1/B5+1/C5))", "0.000000"),
        ("z-statistic", "=(B7-C7)/B13", "0.00"),
        ("p-value (two-sided)", "=2*(1-NORMSDIST(ABS(B14)))", "0.00E+00"),
        ("Significant at alpha = 0.05?", '=IF(B15<0.05,"Yes","No")', "General"),
        ("Standard error (unpooled, for CI)", "=SQRT(B7*(1-B7)/B5+C7*(1-C7)/C5)", "0.000000"),
        ("95% CI lower (pp)", "=((B7-C7)-1.96*B17)*100", "0.000"),
        ("95% CI upper (pp)", "=((B7-C7)+1.96*B17)*100", "0.000"),
        ("Incremental conversions (ad group)", "=(B7-C7)*B5", "#,##0"),
        ("Incremental share of ad conversions", "=B20/B6", "0.0%"),
        ("Users reached per extra conversion", "=1/(B7-C7)", "#,##0"),
    ]
    for i, (lab, f, nf) in enumerate(stats_rows, 10):
        ws.cell(row=i, column=1, value=lab); c = ws.cell(row=i, column=2, value=f); c.number_format = nf
    for r in range(5, 23):
        for col in range(1, 4):
            cell = ws.cell(row=r, column=col)
            if r != 9:
                cell.border = BOX
            if cell.font != INPUT_FONT and cell.font != BOLD:
                cell.font = BASE
    ws["A25"] = "Notes"; ws["A25"].font = BOLD
    notes = ["Source: Kaggle 'Marketing A/B Testing' dataset (588,101 users); see README.md.",
             "Group counts (blue) come from src/ab_test.py. Tabs By_Day, By_Hour, By_AdBucket, By_Daypart hold segment results.",
             "Segment findings use post-assignment fields (ads seen, day, hour) and are descriptive, not causal."]
    for i, n in enumerate(notes, 26):
        ws.cell(row=i, column=1, value=n).font = Font(name=FONT, size=9)
    ws.column_dimensions["A"].width = 44; ws.column_dimensions["B"].width = 20; ws.column_dimensions["C"].width = 20

    _segment_sheet(wb, "By_Day", "segment_day.csv", "most_ads_day", "Day")
    _segment_sheet(wb, "By_Hour", "segment_hour.csv", "most_ads_hour", "Hour", chart="line")
    _segment_sheet(wb, "By_Daypart", "segment_daypart.csv", "daypart", "Daypart")
    _segment_sheet(wb, "By_AdBucket", "segment_ad_bucket.csv", "ad_bucket", "Ads seen")
    out = C.EXCEL_DIR / "marketing_ab_summary.xlsx"
    wb.save(out)
    print("Excel workbook saved:", out)


if __name__ == "__main__":
    run()
