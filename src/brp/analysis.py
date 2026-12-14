"""Extra analyses layered on top of the workbook port (model.py).

These are NOT in the original workbook; they test the structural issues found in the audit:
  * equal_supply   - remove the supply confound (fixed cost spread over assumed volumes)
  * with_prices    - override benchmark prices (e.g. USGS 2025 cobalt average)
  * feed_free      - margin before paying for feed (= break-even feed price)
  * price_grid     - margin as a function of Li2CO3 and Co benchmark prices
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from . import model as m


def equal_supply(inp: m.Inputs, accessible_tpy: float = 10000.0) -> m.Inputs:
    i = inp.copy()
    i.feed["accessible_tpy"] = accessible_tpy
    return i


def with_prices(inp: m.Inputs, **kw) -> m.Inputs:
    """kw keys use the product index with spaces replaced by '_' e.g. Co_contained=46.3"""
    i = inp.copy()
    for k, v in kw.items():
        i.prices.loc[k.replace("_", " "), "benchmark"] = v
    return i


def feed_free(inp: m.Inputs) -> m.Inputs:
    i = inp.copy()
    i.feed["feed_price"] = 0.0
    return i


def margins(inp: m.Inputs) -> pd.Series:
    return m.run(inp)["economics"]["margin"]


def scenario_table(inp: m.Inputs, co_usgs_2025: float = 46.3) -> pd.DataFrame:
    """Margin (USD/t) for the base case and four audit scenarios."""
    sc = {
        "A. Workbook base": inp,
        "B. Equal supply (10 kt/y accessible)": equal_supply(inp),
        "C. Co at USGS 2025 avg ($46.3/kg)": with_prices(inp, Co_contained=co_usgs_2025),
        "D. Equal supply + Co $46.3/kg": with_prices(equal_supply(inp), Co_contained=co_usgs_2025),
        "E. Equal supply, feed free": feed_free(equal_supply(inp)),
    }
    return pd.DataFrame({k: margins(v) for k, v in sc.items()})


def best_route(tab: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in tab.columns:
        for ch in m.LIB:
            s = tab[col].xs(ch, level="chemistry")
            rows.append(dict(scenario=col, chemistry=ch, best_route=s.idxmax(), margin=s.max()))
    return pd.DataFrame(rows)


def price_grid(inp: m.Inputs, li=np.linspace(6, 24, 10), co=np.linspace(20, 60, 9),
               cases=(("LCO", "Hydro"), ("LCO", "Mechanical / black mass"),
                      ("NMC811", "Hydro"), ("NMC811", "Mechanical / black mass"),
                      ("LFP", "Hydro"), ("LFP", "Mechanical / black mass"))) -> dict:
    out = {}
    for case in cases:
        g = np.zeros((len(co), len(li)))
        for a, cv in enumerate(co):
            for b, lv in enumerate(li):
                i = with_prices(inp, Co_contained=cv, Li2CO3=lv)
                g[a, b] = m.run(i)["economics"].loc[case, "margin"]
        out[case] = g
    return dict(li=li, co=co, grids=out)


def mass_balance_consistency(res: dict) -> pd.DataFrame:
    """Audit item: for the mechanical route the 'recovered' mass counts whole cathode (incl. O),
    for the other routes only contained metal.  Report both bases per case (kg per tonne feed)."""
    mb = res["mass_balance"]
    d = mb[["Recovered (input-derived)", "Unrecovered"]].copy()
    d["route_class"] = ["black-mass (compound mass)" if r == "Mechanical / black mass" else "elemental / product mass"
                        for _, r in d.index]
    return d


def monte_carlo(inp: m.Inputs, n: int = 1000, seed: int = 1) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Uncertainty screening at equal supply. Ranges are illustrative screening ranges, NOT sourced:
    Li2CO3 6-24 USD/kg, Co 20-60, Ni 12-22, BM payables Ni/Co 0.5-0.85 and Li 0.2-0.5,
    feed price +/-30% (about base), accessible supply 4-10 kt/y, process cost x0.8-1.3."""
    rng = np.random.default_rng(seed)
    base = equal_supply(inp)
    rows = []
    for _ in range(n):
        i = base.copy()
        i.prices.loc["Li2CO3", "benchmark"] = rng.uniform(6, 24)
        i.prices.loc["Co contained", "benchmark"] = rng.uniform(20, 60)
        i.prices.loc["Ni contained", "benchmark"] = rng.uniform(12, 22)
        pay = rng.uniform(0.5, 0.85)
        i.ctrl["Black mass Ni payable"] = pay; i.ctrl["Black mass Co payable"] = pay
        i.ctrl["Black mass Li payable"] = rng.uniform(0.2, 0.5)
        i.feed["feed_price"] = i.feed["feed_price"] * rng.uniform(0.7, 1.3)
        i.feed["accessible_tpy"] = rng.uniform(4000, 10000)
        k = rng.uniform(0.8, 1.3)
        for c in ["pretreat", "reagents", "energy", "waste", "labor"]:
            i.routes[c] = i.routes[c] * k
        rows.append(m.run(i)["economics"]["margin"])
    mc = pd.DataFrame(rows)
    mc.columns = mc.columns
    stats = pd.DataFrame({"p_positive": (mc > 0).mean(), "median": mc.median(),
                          "p10": mc.quantile(0.1), "p90": mc.quantile(0.9)})
    lib = [c for c in mc.columns if c[0] in m.LIB]
    best = {}
    for ch in m.LIB:
        cols = [c for c in lib if c[0] == ch]
        w = mc[cols].idxmax(axis=1)
        best[ch] = w.map(lambda t: t[1]).value_counts(normalize=True)
    return stats, pd.DataFrame(best).fillna(0).T
