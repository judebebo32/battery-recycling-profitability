"""Battery recycling profitability model (Python port of the screening workbook).

Every equation mirrors a formula of the source workbook
("Battery_Recycling_Profitability_Analysis.xlsx") so results can be reproduced
and audited line by line.  Units: USD, metric tonne (t) of gross battery feed,
kg/t for material quantities.

Sheets ported: Feedstock (derived Li/Ni/Co/Mn/FePO4 content), Mass balance,
Revenue, Economics, Decision factors, Sensitivity, Scale & thresholds.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

# ----------------------------------------------------------------------------
# constants (relative molar masses used in the workbook, g/mol)
# ----------------------------------------------------------------------------
M_LI, M_NI, M_CO, M_MN, M_AL, M_O2 = 6.94, 58.693, 58.933, 54.938, 26.982, 31.998
M_LFP, M_LMO, M_FEPO4 = 157.755, 180.812, 150.815

LIB = ["LCO", "NMC111", "NMC622", "NMC811", "NCA", "LFP", "LMO"]
LIB_ROUTES = ["Hydro", "Pyro + refining", "Direct regeneration", "Mechanical / black mass"]
DEDICATED = {"Lead-acid": "Lead smelting", "NiMH": "NiMH hydro", "Alkaline": "Alkaline hydro"}

PRODUCTS = ["Li2CO3", "Ni", "Co", "Mn", "FePO4", "CAM", "Graphite", "Cu", "Al", "Steel",
            "Pb", "Zn", "REE", "Plastic"]


def cathode_molar_mass(row: pd.Series) -> float:
    """Molar mass of the cathode formula unit used for Li/TM stoichiometry."""
    if row.name == "LFP":
        return M_LFP
    if row.name == "LMO":
        return M_LMO
    return M_LI + M_NI * row.ni_st + M_CO * row.co_st + M_MN * row.mn_st + M_AL * row.al_st + M_O2


# ----------------------------------------------------------------------------
# inputs
# ----------------------------------------------------------------------------
@dataclass
class Inputs:
    feed: pd.DataFrame      # index = chemistry
    routes: pd.DataFrame    # index = route name
    prices: pd.DataFrame    # index = product
    ctrl: dict
    scenarios: pd.DataFrame  # sensitivity scenario multipliers

    def copy(self) -> "Inputs":
        return Inputs(self.feed.copy(), self.routes.copy(), self.prices.copy(),
                      dict(self.ctrl), self.scenarios.copy())


FEED_COLS = ["source", "cathode", "graphite", "cu", "al", "steel", "pb", "ni_nonlib", "co_nonlib",
             "zn", "ree", "plastic", "feed_price", "accessible_tpy", "km", "avail_score",
             "market_score", "ni_st", "co_st", "mn_st", "al_st", "mn_nonlib"]
ROUTE_COLS = ["li", "ni", "co", "mn", "fepo4", "cam", "graphite", "cu", "al", "steel", "pb", "zn",
              "ree", "plastic", "pretreat", "reagents", "energy", "waste", "labor", "fixed_opex_musd",
              "capex_musd", "readiness", "boundary", "sources"]


def load_inputs(xlsx: str | Path) -> Inputs:
    """Read the editable (non-formula) inputs from the workbook."""
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    ws = wb["Feedstock"]
    rows = []
    for r in range(5, 15):
        v = [ws.cell(r, c).value for c in range(1, 24)]
        # A name | B source | C..M comp | N price | O tpy | P km | Q avail | R market | S..V stoich | W Mn
        rows.append([v[0]] + v[1:13] + [v[13], v[14], v[15], v[16], v[17], v[18], v[19], v[20], v[21], v[22]])
    feed = pd.DataFrame(rows, columns=["name"] + FEED_COLS).set_index("name")
    ws = wb["Routes"]
    rr = [[ws.cell(r, c).value for c in range(1, 26)] for r in range(5, 12)]
    routes = pd.DataFrame([[x[0]] + x[1:23] + [x[23], x[24]] for x in rr],
                          columns=["name"] + ROUTE_COLS).set_index("name")
    ws = wb["Prices"]
    pr = [[ws.cell(r, c).value for c in range(1, 4)] for r in range(5, 25)]
    prices = pd.DataFrame(pr, columns=["product", "benchmark", "realization"]).set_index("product")
    ws = wb["Controls"]
    ctrl = {ws.cell(r, 1).value: ws.cell(r, 2).value for r in range(5, 28)}
    ws = wb["Sensitivity"]
    sc = [[ws.cell(r, c).value for c in range(1, 9)] for r in range(5, 15)]
    scen = pd.DataFrame(sc, columns=["scenario", "commodity_x", "cam_x", "feed_delta", "logistics_x",
                                     "process_x", "supply_x", "meaning"]).set_index("scenario")
    return Inputs(feed, routes, prices, ctrl, scen)


def save_inputs(inp: Inputs, folder: str | Path) -> None:
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    inp.feed.to_csv(folder / "feedstock.csv")
    inp.routes.to_csv(folder / "routes.csv")
    inp.prices.to_csv(folder / "prices.csv")
    pd.Series(inp.ctrl, name="value").to_csv(folder / "controls.csv")
    inp.scenarios.to_csv(folder / "sensitivity_scenarios.csv")


def read_inputs(folder: str | Path) -> Inputs:
    folder = Path(folder)
    return Inputs(pd.read_csv(folder / "feedstock.csv", index_col=0),
                  pd.read_csv(folder / "routes.csv", index_col=0),
                  pd.read_csv(folder / "prices.csv", index_col=0),
                  pd.read_csv(folder / "controls.csv", index_col=0)["value"].to_dict(),
                  pd.read_csv(folder / "sensitivity_scenarios.csv", index_col=0))


# ----------------------------------------------------------------------------
# core model
# ----------------------------------------------------------------------------
CTRL = dict(cap="Nameplate capacity", util="Maximum utilization", disc="Discount rate",
            life="Plant life", freight="Inbound freight rate", pack="Inbound packaging / handling",
            outb="Outbound logistics", bm_li="Black mass Li payable", bm_ni="Black mass Ni payable",
            bm_co="Black mass Co payable", bm_mn="Black mass Mn payable",
            bm_gr="Black mass graphite payable", capex_exp="Capital scale exponent",
            fix_exp="Fixed OPEX scale exponent", ref="Reference capacity",
            w_av="Availability weight", w_rv="Material recovery & value weight",
            w_pc="Processing cost weight", w_rp="Raw material purchase weight",
            w_lg="Transportation & logistics weight", w_ds="Downstream market weight",
            li2co3="Li to Li2CO3 conversion", makeup="Direct CAM Li makeup")


def c(inp: Inputs, key: str) -> float:
    return float(inp.ctrl[CTRL[key]])


def feed_contents(feed: pd.DataFrame) -> pd.DataFrame:
    """Contained Li, Ni, Co, Mn (kg/t) and FePO4-equivalent: Feedstock!Y:AC."""
    out = pd.DataFrame(index=feed.index, columns=["li", "ni", "co", "mn", "fepo4"], dtype=float)
    for name, r in feed.iterrows():
        if r.cathode == 0:
            mm = np.nan
        elif name == "LFP":
            mm = M_LFP
        elif name == "LMO":
            mm = M_LMO
        else:
            mm = M_LI + M_NI * r.ni_st + M_CO * r.co_st + M_MN * r.mn_st + M_AL * r.al_st + M_O2
        k = 0.0 if r.cathode == 0 else 1000 * r.cathode / mm
        out.loc[name, "li"] = k * M_LI
        out.loc[name, "ni"] = 1000 * r.ni_nonlib + k * r.ni_st * M_NI
        out.loc[name, "co"] = 1000 * r.co_nonlib + k * r.co_st * M_CO
        mn_mol = 2 if name == "LMO" else r.mn_st
        out.loc[name, "mn"] = 1000 * r.mn_nonlib + k * mn_mol * M_MN
        out.loc[name, "fepo4"] = k * M_FEPO4 if name == "LFP" else 0.0
    out = out.fillna(0.0)
    # NB: workbook Y..AC use IF(C=0,0,...) for Li/stoich terms and add non-LIB metals directly
    return out


def case_list() -> list[tuple[str, str]]:
    cases = [(ch, rt) for ch in LIB for rt in LIB_ROUTES]
    cases += [(k, v) for k, v in DEDICATED.items()]
    return cases


def mass_balance(inp: Inputs) -> pd.DataFrame:
    """Sheet 'Mass balance': kg per tonne received for each case."""
    fc = feed_contents(inp.feed)
    L = c(inp, "li2co3")
    rows = []
    for ch, rt in case_list():
        f, r, k = inp.feed.loc[ch], inp.routes.loc[rt], fc.loc[ch]
        d = {
            "chemistry": ch, "route": rt,
            "Li2CO3": k.li * r.li * L,
            "Ni": k.ni * r.ni, "Co": k.co * r.co, "Mn": k.mn * r.mn, "FePO4": k.fepo4 * r.fepo4,
            "CAM": 1000 * f.cathode * r.cam, "Graphite": 1000 * f.graphite * r.graphite,
            "Cu": 1000 * f.cu * r.cu, "Al": 1000 * f.al * r.al, "Steel": 1000 * f.steel * r.steel,
            "Pb": 1000 * f.pb * r.pb, "Zn": 1000 * f.zn * r.zn, "REE": 1000 * f.ree * r.ree,
            "Plastic": 1000 * f.plastic * r.plastic, "Black mass": 0.0,
        }
        if rt == "Mechanical / black mass":
            # black mass is sold as one intermediate: cathode (Li yield) + graphite; elemental products zeroed
            for key in ["Li2CO3", "Ni", "Co", "Mn", "CAM", "Graphite"]:
                d[key] = 0.0
            d["Black mass"] = 1000 * (f.cathode * r.li + f.graphite * r.graphite)
        d["Recovered (input-derived)"] = (sum(d[p] for p in PRODUCTS if p != "Li2CO3") + d["Black mass"]
                                          + d["Li2CO3"] / L)
        d["Unrecovered"] = 1000 - d["Recovered (input-derived)"]
        d["streams"] = sum(1 for p in PRODUCTS + ["Black mass"] if d[p] > 0)
        rows.append(d)
    return pd.DataFrame(rows).set_index(["chemistry", "route"])


def net_price(inp: Inputs) -> pd.Series:
    return inp.prices.benchmark * inp.prices.realization


CAM_PRICE = {"LCO": "LCO CAM", "NMC111": "NMC111 CAM", "NMC622": "NMC622 CAM", "NMC811": "NMC811 CAM",
             "NCA": "NCA CAM", "LFP": "LFP CAM", "LMO": "LMO CAM"}


def revenue(inp: Inputs, mb: pd.DataFrame | None = None) -> pd.DataFrame:
    """Sheet 'Revenue': USD per tonne received.  Black-mass revenue = payables on contained value."""
    mb = mass_balance(inp) if mb is None else mb
    npx = net_price(inp)
    fc = feed_contents(inp.feed)
    L = c(inp, "li2co3")
    cols = {"Li2CO3": "Li2CO3", "Ni": "Ni contained", "Co": "Co contained", "Mn": "Mn contained",
            "FePO4": "FePO4", "Graphite": "Graphite", "Cu": "Cu", "Al": "Al", "Steel": "Steel",
            "Pb": "Pb", "Zn": "Zn contained", "REE": "REE contained", "Plastic": "Plastic"}
    rows = []
    for (ch, rt), m in mb.iterrows():
        d = {"chemistry": ch, "route": rt}
        for p, pk in cols.items():
            d[p] = m[p] * npx[pk]
        # CAM only for chemistries with CAM price (LIB)
        d["CAM"] = m["CAM"] * npx[CAM_PRICE[ch]] if ch in CAM_PRICE else 0.0
        d["Black mass"] = 0.0
        if rt == "Mechanical / black mass":
            f, r, k = inp.feed.loc[ch], inp.routes.loc[rt], fc.loc[ch]
            P = inp.prices.benchmark
            d["Black mass"] = (k.li * r.li * L * P["Li2CO3"] * c(inp, "bm_li")
                               + k.ni * r.ni * P["Ni contained"] * c(inp, "bm_ni")
                               + k.co * r.co * P["Co contained"] * c(inp, "bm_co")
                               + k.mn * r.mn * P["Mn contained"] * c(inp, "bm_mn")
                               + 1000 * f.graphite * r.graphite * P["Graphite"] * c(inp, "bm_gr"))
        d["Gross revenue"] = sum(d[p] for p in PRODUCTS + ["Black mass"])
        rows.append(d)
    return pd.DataFrame(rows).set_index(["chemistry", "route"])


def crf(rate: float, life: float) -> float:
    return rate * (1 + rate) ** life / ((1 + rate) ** life - 1)


def economics(inp: Inputs, rev: pd.DataFrame | None = None, mb: pd.DataFrame | None = None) -> pd.DataFrame:
    """Sheet 'Economics': fully loaded margin, USD per tonne received."""
    mb = mass_balance(inp) if mb is None else mb
    rev = revenue(inp, mb) if rev is None else rev
    cap, ref = c(inp, "cap"), c(inp, "ref")
    rows = []
    for (ch, rt), rv in rev.iterrows():
        f, r = inp.feed.loc[ch], inp.routes.loc[rt]
        D = min(f.accessible_tpy, cap * c(inp, "util"))
        d = {"chemistry": ch, "route": rt, "accessible_tpy": f.accessible_tpy, "throughput_tpy": D,
             "utilization": D / cap, "revenue": rv["Gross revenue"], "feed": f.feed_price,
             "freight": f.km * c(inp, "freight"), "packaging": c(inp, "pack"), "outbound": c(inp, "outb"),
             "pretreat": r.pretreat, "reagents": r.reagents, "energy": r.energy, "waste": r.waste,
             "labor": r.labor}
        if rt == "Direct regeneration":
            d["reagents"] = r.reagents + 1000 * f.cathode * c(inp, "makeup") * inp.prices.benchmark["Li2CO3"]
        d["variable_total"] = sum(d[k] for k in ["feed", "freight", "packaging", "outbound", "pretreat",
                                                  "reagents", "energy", "waste", "labor"])
        d["contribution"] = d["revenue"] - d["variable_total"]
        if D > 0:
            d["fixed_opex"] = r.fixed_opex_musd * 1e6 * (cap / ref) ** c(inp, "fix_exp") / D
            d["capex_annuity"] = (r.capex_musd * 1e6 * (cap / ref) ** c(inp, "capex_exp")
                                  * crf(c(inp, "disc"), c(inp, "life")) / D)
        else:
            d["fixed_opex"] = d["capex_annuity"] = 0.0
        d["total_cost"] = d["variable_total"] + d["fixed_opex"] + d["capex_annuity"]
        d["margin"] = d["revenue"] - d["total_cost"]
        d["margin_pct"] = d["margin"] / d["revenue"] if d["revenue"] > 0 else 0.0
        d["annual_net_musd"] = d["margin"] * D / 1e6
        d["breakeven_feed"] = d["revenue"] - (d["total_cost"] - d["feed"])
        d["breakeven_km"] = (d["margin"] + d["freight"]) / c(inp, "freight") if c(inp, "freight") > 0 else 0
        rows.append(d)
    e = pd.DataFrame(rows).set_index(["chemistry", "route"])
    e["rank_margin"] = e["margin"].rank(ascending=False, method="min").astype(int)
    e["rank_annual"] = e["annual_net_musd"].rank(ascending=False, method="min").astype(int)
    return e


def decision(inp: Inputs, eco: pd.DataFrame | None = None, mb: pd.DataFrame | None = None,
             rev: pd.DataFrame | None = None) -> pd.DataFrame:
    """Sheet 'Decision factors': six-criterion min-max weighted score (0-100)."""
    mb = mass_balance(inp) if mb is None else mb
    rev = revenue(inp, mb) if rev is None else rev
    eco = economics(inp, rev, mb) if eco is None else eco
    out = pd.DataFrame(index=eco.index)
    out["availability"] = 50 * (eco.throughput_tpy / c(inp, "cap") +
                                [inp.feed.loc[ch, "avail_score"] / 5 for ch, _ in eco.index])
    M = eco.revenue
    mm = lambda s: (s - s.min()) / (s.max() - s.min()) if s.max() != s.min() else s * 0 + 0.5
    out["recovery_value"] = 50 * (mm(M) + mb["Recovered (input-derived)"] / 1000)
    proc = eco[["pretreat", "reagents", "energy", "waste", "labor"]].sum(axis=1) + eco.fixed_opex + eco.capex_annuity
    inv = lambda s: 100 * (s.max() - s) / (s.max() - s.min()) if s.max() != s.min() else s * 0 + 50.0
    out["proc_cost"] = inv(proc)
    out["purchase"] = inv(eco.feed)
    lg = eco[["freight", "packaging", "outbound"]].sum(axis=1)
    out["logistics"] = inv(lg)
    out["downstream"] = [100 * inp.feed.loc[ch, "market_score"] * inp.routes.loc[rt, "readiness"] / 25
                         for ch, rt in eco.index]
    w = np.array([c(inp, k) for k in ["w_av", "w_rv", "w_pc", "w_rp", "w_lg", "w_ds"]])
    out["score"] = out[["availability", "recovery_value", "proc_cost", "purchase", "logistics",
                        "downstream"]].values @ w / w.sum()
    out["rank"] = out.score.rank(ascending=False, method="min").astype(int)
    return out


def run(inp: Inputs) -> dict[str, pd.DataFrame]:
    mb = mass_balance(inp)
    rv = revenue(inp, mb)
    eco = economics(inp, rv, mb)
    dec = decision(inp, eco, mb, rv)
    return dict(mass_balance=mb, revenue=rv, economics=eco, decision=dec)


# ----------------------------------------------------------------------------
# sensitivity and scale (sheets 'Sensitivity', 'Scale & thresholds')
# ----------------------------------------------------------------------------
def sensitivity(inp: Inputs, res: dict | None = None) -> pd.DataFrame:
    """Margin (USD/t) for each scenario.  Mirrors Sensitivity!C18:L48."""
    res = run(inp) if res is None else res
    eco, rv = res["economics"], res["revenue"]
    cap_eff = c(inp, "cap") * c(inp, "util")
    out = {}
    for sname, s in inp.scenarios.iterrows():
        vals = []
        for (ch, rt), e in eco.iterrows():
            cam = rv.loc[(ch, rt), "CAM"]
            q_sh = min(inp.feed.loc[ch, "accessible_tpy"] * s.supply_x, cap_eff)
            fixed = (e.fixed_opex + e.capex_annuity) * e.throughput_tpy / q_sh if q_sh > 0 else 0.0
            m = ((e.revenue - cam) * s.commodity_x + cam * s.cam_x - e.feed - s.feed_delta
                 - (e.freight + e.packaging + e.outbound) * s.logistics_x
                 - (e.pretreat + e.reagents + e.energy + e.waste + e.labor) * s.process_x - fixed)
            vals.append(m)
        out[sname] = vals
    df = pd.DataFrame(out, index=eco.index)
    df["worst_case"] = df.min(axis=1)
    df["n_positive"] = (df.drop(columns="worst_case") > 0).sum(axis=1)
    return df


def scale_table(inp: Inputs, res: dict | None = None, scales=(2000, 10000, 30000, 50000)) -> pd.DataFrame:
    """Margin if each plant were sized/operated at 85 % of the given nameplate (supply assumed available)."""
    res = run(inp) if res is None else res
    eco = res["economics"]
    ref, util = c(inp, "ref"), c(inp, "util")
    k = crf(c(inp, "disc"), c(inp, "life"))
    out = pd.DataFrame(index=eco.index)
    for sc in scales:
        vals = []
        for (ch, rt), e in eco.iterrows():
            r = inp.routes.loc[rt]
            fixed = (r.fixed_opex_musd * 1e6 * (sc / ref) ** c(inp, "fix_exp")
                     + r.capex_musd * 1e6 * (sc / ref) ** c(inp, "capex_exp") * k) / (sc * util)
            vals.append(e.revenue - e.variable_total - fixed)
        out[f"{sc // 1000} kt/y margin"] = vals
    return out


def breakeven_li2co3(inp: Inputs, res: dict) -> pd.Series:
    """Li2CO3 benchmark price (USD/kg) at which margin = 0, only Li2CO3 sales flexed."""
    mb, eco = res["mass_balance"], res["economics"]
    P = inp.prices
    q = mb["Li2CO3"] * P.loc["Li2CO3", "realization"]
    be = pd.Series(np.nan, index=eco.index)
    for i in eco.index:
        if q[i] > 0:
            be[i] = max(0.0, P.loc["Li2CO3", "benchmark"] - eco.loc[i, "margin"] / q[i])
    return be


def breakeven_min_tpy(eco: pd.DataFrame, inp: Inputs) -> pd.Series:
    """Sheet col I: minimum throughput (t/y) at which fixed costs are covered by contribution."""
    fixed_total = (eco.fixed_opex + eco.capex_annuity) * eco.throughput_tpy
    return (fixed_total / eco.contribution).where(eco.contribution > 0)
