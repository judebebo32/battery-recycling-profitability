"""Recompute every case in Python and compare with the cached values of the source workbook.

Usage:  python scripts/verify_against_workbook.py path/to/workbook.xlsx
Prints the largest absolute/relative deviation per sheet and lists any mismatching cells.
"""
import sys
from pathlib import Path

import numpy as np
import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from brp import model as m  # noqa: E402


def sheet_block(ws, first_row, cols, n=31):
    return np.array([[ws[f"{col}{r}"].value for col in cols] for r in range(first_row, first_row + n)], dtype=object)


def compare(name, py, xl, labels, tol=1e-6):
    bad = []
    mx = 0.0
    for i in range(py.shape[0]):
        for j in range(py.shape[1]):
            a, b = py[i, j], xl[i, j]
            if isinstance(b, str) or b is None:
                continue
            d = abs(float(a) - float(b))
            mx = max(mx, d)
            if d > tol * max(1.0, abs(float(b))):
                bad.append((i, labels[j], float(a), float(b)))
    print(f"{name:28s} max |diff| = {mx:.3e}   mismatches: {len(bad)}")
    return bad


def main(path):
    inp = m.load_inputs(path)
    res = m.run(inp)
    wb = openpyxl.load_workbook(path, data_only=True)
    allbad = {}

    mb = res["mass_balance"]
    cols = list("CDEFGHIJKLMNOPQRST")
    keys = m.PRODUCTS + ["Black mass", "Recovered (input-derived)", "Unrecovered", "streams"]
    allbad["Mass balance"] = compare("Mass balance", mb[keys].values, sheet_block(wb["Mass balance"], 5, cols), keys)

    rv = res["revenue"]
    keys = m.PRODUCTS + ["Black mass", "Gross revenue"]
    allbad["Revenue"] = compare("Revenue", rv[keys].values, sheet_block(wb["Revenue"], 5, list("CDEFGHIJKLMNOPQR")), keys)

    eco = res["economics"]
    keys = ["accessible_tpy", "throughput_tpy", "utilization", "revenue", "feed", "freight", "packaging", "outbound",
            "pretreat", "reagents", "energy", "waste", "labor", "variable_total", "contribution", "fixed_opex",
            "capex_annuity", "total_cost", "margin", "margin_pct", "annual_net_musd", "breakeven_feed",
            "breakeven_km", "rank_margin", "rank_annual"]
    cols = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "AA"]
    allbad["Economics"] = compare("Economics", eco[keys].values, sheet_block(wb["Economics"], 5, cols), keys)

    dec = res["decision"]
    keys = ["availability", "recovery_value", "proc_cost", "purchase", "logistics", "downstream", "score", "rank"]
    allbad["Decision factors"] = compare("Decision factors", dec[keys].values,
                                         sheet_block(wb["Decision factors"], 5, list("CDEFGHIJ")), keys)

    sens = m.sensitivity(inp, res)
    ws = wb["Sensitivity"]
    xl = sheet_block(ws, 18, list("CDEFGHIJKLMN"))
    allbad["Sensitivity"] = compare("Sensitivity", sens.values, xl, list(sens.columns))

    sc = m.scale_table(inp, res)
    ws = wb["Scale & thresholds"]
    allbad["Scale"] = compare("Scale (2-50 kt/y)", sc.values, sheet_block(ws, 5, list("CDEF")), list(sc.columns))

    be = m.breakeven_li2co3(inp, res)
    xl = [ws[f"G{r}"].value for r in range(5, 36)]
    pyv = [np.nan if np.isnan(v) else v for v in be.values]
    n_bad = 0
    for v, x in zip(pyv, xl):
        if isinstance(x, str):
            n_bad += int(not np.isnan(v))
        else:
            n_bad += int(abs(v - x) > 1e-6 * max(1, abs(x)))
    print(f"{'Break-even Li2CO3':28s} mismatches: {n_bad}")

    tot = sum(len(v) for v in allbad.values())
    for k, v in allbad.items():
        for item in v[:12]:
            print("  MISMATCH", k, mb.index[item[0]] if k == "Mass balance" else eco.index[item[0]], item[1:], )
    print("TOTAL mismatching cells:", tot)
    return tot


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) == 0 else 1)
