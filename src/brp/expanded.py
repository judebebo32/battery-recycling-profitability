"""Expanded analysis: chemistry- and route-specific indicators, conditions under which further
material recovery beats black-mass sales, and the influence of the six selection factors.

Everything here is computed from the workbook port in ``model.py`` (no new data).  Parameter sweeps
re-run the full model on a modified copy of the inputs, so they inherit all of its structure.

Conventions
-----------
* "equal supply"  - accessible supply of every chemistry set to the same value (default 10 kt/y), which
  removes the supply confound identified in the audit (fixed cost spread over assumed volumes).
* "supply filled" - accessible supply = nameplate x utilisation, i.e. the plant is always full; used for
  capacity sweeps so that scale is not confounded with under-utilisation.
* All money values are USD per tonne of gross feed unless stated.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from . import model as m
from . import analysis as an

BM = "Mechanical / black mass"
HY = "Hydro"
DR = "Direct regeneration"
PY = "Pyro + refining"
LIB, LIB_ROUTES = m.LIB, m.LIB_ROUTES
VAR_PROC = ["pretreat", "reagents", "energy", "waste", "labor"]
COPRODUCT_COLS = ["FePO4", "Graphite", "Cu", "Al", "Steel", "Pb", "Zn", "REE", "Plastic"]


# ----------------------------------------------------------------------------------------------
# generic helpers
# ----------------------------------------------------------------------------------------------
def _run(inp: m.Inputs) -> dict:
    return m.run(inp)


def modified(inp: m.Inputs, *, cap=None, util=None, supply=None, supply_filled=False, feed_delta=0.0,
             feed_mult=1.0, logistics_x=1.0, freight_x=1.0, payable_x=1.0, price=None, price_x=None,
             process_x=1.0) -> m.Inputs:
    """Return a copy of ``inp`` with the named drivers changed.

    supply        - accessible supply of every chemistry (t/y)
    supply_filled - accessible supply = nameplate x utilisation (plant always full)
    feed_delta    - USD/t added to every chemistry's acquisition price
    feed_mult     - multiplier on every chemistry's acquisition price
    logistics_x   - multiplier on freight rate, packaging and outbound logistics
    payable_x     - multiplier on all black-mass payables (Li, Ni, Co, Mn, graphite)
    price         - dict of absolute benchmark prices, keys with spaces ('Co contained')
    price_x       - multiplier on all benchmark prices except CAM
    process_x     - multiplier on route variable processing costs
    """
    i = inp.copy()
    if cap is not None:
        i.ctrl[m.CTRL["cap"]] = cap
    if util is not None:
        i.ctrl[m.CTRL["util"]] = util
    if supply_filled:
        i.feed["accessible_tpy"] = m.c(i, "cap") * m.c(i, "util")
    elif supply is not None:
        i.feed["accessible_tpy"] = supply
    i.feed["feed_price"] = i.feed["feed_price"] * feed_mult + feed_delta
    for k in ("freight", "pack", "outb"):
        i.ctrl[m.CTRL[k]] = m.c(i, k) * logistics_x * (freight_x if k == "freight" else 1.0)
    for k in ("bm_li", "bm_ni", "bm_co", "bm_mn", "bm_gr"):
        i.ctrl[m.CTRL[k]] = m.c(i, k) * payable_x
    if price:
        for k, v in price.items():
            i.prices.loc[k.replace("_", " "), "benchmark"] = v
    if price_x is not None:
        for p in i.prices.index:
            if "CAM" not in p:
                i.prices.loc[p, "benchmark"] = i.prices.loc[p, "benchmark"] * price_x
    if process_x != 1.0:
        i.routes[VAR_PROC] = i.routes[VAR_PROC] * process_x
    return i


def margin_wide(inp: m.Inputs) -> pd.DataFrame:
    """Margin (USD/t) as chemistry x route for the four LIB routes."""
    s = _run(inp)["economics"]["margin"]
    return s.unstack("route").reindex(index=LIB, columns=LIB_ROUTES)


def contained_value(inp: m.Inputs) -> pd.DataFrame:
    """Contained Li, Ni, Co, Mn (kg/t of feed) and their value at benchmark prices (USD/t)."""
    fc = m.feed_contents(inp.feed)
    P = inp.prices.benchmark
    L = m.c(inp, "li2co3")
    out = pd.DataFrame(index=fc.index)
    out["li_kg"], out["ni_kg"], out["co_kg"], out["mn_kg"] = fc.li, fc.ni, fc.co, fc.mn
    out["metal_kg"] = out[["li_kg", "ni_kg", "co_kg", "mn_kg"]].sum(axis=1)
    out["value_li"] = fc.li * L * P["Li2CO3"]
    out["value_ni"] = fc.ni * P["Ni contained"]
    out["value_co"] = fc.co * P["Co contained"]
    out["value_mn"] = fc.mn * P["Mn contained"]
    out["contained_value"] = out[["value_li", "value_ni", "value_co", "value_mn"]].sum(axis=1)
    return out


# ----------------------------------------------------------------------------------------------
# 1. chemistry- and route-specific indicators
# ----------------------------------------------------------------------------------------------
def indicators(inp: m.Inputs) -> pd.DataFrame:
    """Cost and value indicators for every LIB chemistry x route case."""
    res = _run(inp)
    eco, rev = res["economics"], res["revenue"]
    cv = contained_value(inp)
    rows = []
    for (ch, rt), e in eco.iterrows():
        if ch not in LIB:
            continue
        r = rev.loc[(ch, rt)]
        k = cv.loc[ch]
        cathode_rev = r["Li2CO3"] + r["Ni"] + r["Co"] + r["Mn"] + r["CAM"] + r["Black mass"]
        rows.append(dict(
            chemistry=ch, route=rt, throughput_tpy=e.throughput_tpy,
            contained_value=k.contained_value, metal_kg=k.metal_kg,
            ni_co_share=(k.value_ni + k.value_co) / k.contained_value,
            revenue=e.revenue, cathode_revenue=cathode_rev,
            value_capture=cathode_rev / k.contained_value,
            feed=e.feed, logistics=e.freight + e.packaging + e.outbound,
            processing=sum(e[c] for c in VAR_PROC), fixed_cap=e.fixed_opex + e.capex_annuity,
            fixed_opex=e.fixed_opex, capex_annuity=e.capex_annuity,
            total_cost=e.total_cost, margin=e.margin, margin_pct=e.margin_pct,
            feed_to_value=e.feed / k.contained_value,
            cost_per_kg_metal=e.total_cost / k.metal_kg,
            revenue_per_kg_metal=e.revenue / k.metal_kg,
            margin_per_kg_metal=e.margin / k.metal_kg,
            breakeven_feed=e.breakeven_feed, breakeven_km=e.breakeven_km))
    return pd.DataFrame(rows).set_index(["chemistry", "route"])


def route_indicators(inp: m.Inputs, supply: float = 10000.0) -> pd.DataFrame:
    """Route-level indicators at equal supply (all eight routes, LIB-only means for the four LIB routes)."""
    base = an.equal_supply(inp, supply)
    ind = indicators(base)
    best = ind.reset_index().groupby("chemistry").apply(lambda d: d.loc[d.margin.idxmax(), "route"])
    rows = []
    ref = m.c(inp, "ref")
    for rt in LIB_ROUTES:
        d = ind.xs(rt, level="route")
        rows.append(dict(
            route=rt, processing=d.processing.mean(), logistics=d.logistics.mean(),
            fixed_opex=d.fixed_opex.mean(), capex_annuity=d.capex_annuity.mean(),
            value_capture_median=d.value_capture.median(), value_capture_min=d.value_capture.min(),
            value_capture_max=d.value_capture.max(),
            capex_per_annual_t=inp.routes.loc[rt, "capex_musd"] * 1e6 / ref,
            margin_median=d.margin.median(), margin_min=d.margin.min(), margin_max=d.margin.max(),
            n_positive=int((d.margin > 0).sum()), n_best=int((best == rt).sum()),
            readiness=inp.routes.loc[rt, "readiness"]))
    return pd.DataFrame(rows).set_index("route")


def route_cost_structure(inp: m.Inputs) -> pd.DataFrame:
    """Processing cost, fixed OPEX and capex intensity for all eight routes (reference capacity)."""
    r = inp.routes
    ref = m.c(inp, "ref")
    crf_ = m.crf(m.c(inp, "disc"), m.c(inp, "life"))
    d = pd.DataFrame(index=r.index)
    d["processing"] = r[VAR_PROC].sum(axis=1)
    d["fixed_opex_per_t"] = r.fixed_opex_musd * 1e6 / (ref * m.c(inp, "util"))
    d["capex_per_annual_t"] = r.capex_musd * 1e6 / ref
    d["capex_annuity_per_t"] = r.capex_musd * 1e6 * crf_ / (ref * m.c(inp, "util"))
    d["fixed_total_per_t"] = d.fixed_opex_per_t + d.capex_annuity_per_t
    d["readiness"] = r.readiness
    return d


# ----------------------------------------------------------------------------------------------
# 2. conditions under which further recovery beats black mass
# ----------------------------------------------------------------------------------------------
def recovery_vs_blackmass(inp: m.Inputs, route: str = HY) -> pd.DataFrame:
    """Decomposition of margin(route) - margin(black mass) and closed-form break-even conditions.

    Break-even conditions (all else unchanged):
      payable_factor   f* such that margin(BM) = margin(route) when every black-mass payable is scaled by f*
      price_x          multiplier on all non-CAM benchmark prices at which the two routes have equal margin
                       (route revenue and black-mass revenue both scale; coproduct revenue is held in the
                        same multiplier because it is derived from the same price list)
      cam_price        benchmark CAM price (USD/kg) at which direct regeneration equals black mass
    """
    res = _run(inp)
    eco, rev = res["economics"], res["revenue"]
    rows = []
    for ch in LIB:
        a, b = eco.loc[(ch, route)], eco.loc[(ch, BM)]
        ra, rb = rev.loc[(ch, route)], rev.loc[(ch, BM)]
        bm_rev = rb["Black mass"]
        d = dict(chemistry=ch, margin_route=a.margin, margin_bm=b.margin, delta=a.margin - b.margin,
                 d_revenue=a.revenue - b.revenue,
                 d_processing=-(sum(a[c] for c in VAR_PROC) - sum(b[c] for c in VAR_PROC)),
                 d_logistics_feed=-((a.feed + a.freight + a.packaging + a.outbound)
                                    - (b.feed + b.freight + b.packaging + b.outbound)),
                 d_fixed_cap=-((a.fixed_opex + a.capex_annuity) - (b.fixed_opex + b.capex_annuity)))
        # payable factor
        other_bm = b.margin - bm_rev
        d["payable_factor_star"] = (a.margin - other_bm) / bm_rev if bm_rev > 0 else np.nan
        d["bm_revenue"] = bm_rev
        d["bm_revenue_share"] = bm_rev / b.revenue
        d["bm_revenue_loss_to_tie_pct"] = (b.margin - a.margin) / bm_rev * 100 if bm_rev > 0 else np.nan
        # price multiplier on all non-CAM revenue
        dcost = a.total_cost - b.total_cost
        drev = (a.revenue - ra["CAM"]) - (b.revenue - rb["CAM"])
        d["price_x_star"] = dcost / drev if drev > 0 else np.nan
        # CAM price for direct regeneration
        if route == DR:
            qcam = m.mass_balance(inp).loc[(ch, DR), "CAM"]
            real = inp.prices.loc[m.CAM_PRICE[ch], "realization"]
            p0 = inp.prices.loc[m.CAM_PRICE[ch], "benchmark"]
            d["cam_price_base"] = p0
            d["cam_price_star"] = p0 + (b.margin - a.margin) / (qcam * real) if qcam > 0 else np.nan
            d["cam_price_zero"] = p0 - a.margin / (qcam * real) if qcam > 0 else np.nan
        rows.append(d)
    return pd.DataFrame(rows).set_index("chemistry")


def delta_vs_capacity(inp: m.Inputs, route: str = HY, caps=np.arange(2000, 100001, 1000)) -> pd.DataFrame:
    """margin(route) - margin(BM) against nameplate capacity with the plant always full (supply filled)."""
    out = {}
    for cap in caps:
        mt = margin_wide(modified(inp, cap=float(cap), supply_filled=True))
        out[cap] = mt[route] - mt[BM]
    return pd.DataFrame(out).T


def crossing(x, y, positive_to="route"):
    """First x where y changes sign from negative to positive (linear interpolation); nan if none; 0 if y>0 at start."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if y[0] > 0:
        return float(x[0])
    idx = np.where((y[:-1] <= 0) & (y[1:] > 0))[0]
    if len(idx) == 0:
        return np.nan
    i = idx[0]
    return float(x[i] + (0 - y[i]) * (x[i + 1] - x[i]) / (y[i + 1] - y[i]))


def zero_crossing_up(x, y):
    """First x at which y rises through zero (nan if y never > 0, x[0] if y[0] > 0)."""
    return crossing(x, y)


# ----------------------------------------------------------------------------------------------
# 3. influence of the six selection factors
# ----------------------------------------------------------------------------------------------
def driver_sweeps(inp: m.Inputs) -> dict[str, pd.DataFrame]:
    """Best-route margin (USD/t) for each LIB chemistry against four drivers, at equal supply.

    returns dict of {driver: DataFrame(index=driver value, columns=chemistry)} plus '<driver>_route'
    frames giving the winning route.
    """
    out = {}

    def best(mt):
        return mt.max(axis=1), mt.idxmax(axis=1)

    base_eq = an.equal_supply(inp)
    # (a) feedstock availability: equal accessible supply, cap 10 kt/y (throughput saturates at 8.5 kt/y)
    xs = np.array([500, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 8500])
    m_, r_ = {}, {}
    for s in xs:
        m_[s], r_[s] = best(margin_wide(modified(inp, supply=float(s))))
    out["supply"], out["supply_route"] = pd.DataFrame(m_).T, pd.DataFrame(r_).T
    # (b) acquisition cost: change in price added to each chemistry's base price (equal supply)
    xs = np.arange(-500, 1501, 250)
    m_, r_ = {}, {}
    for d in xs:
        m_[d], r_[d] = best(margin_wide(modified(base_eq, feed_delta=float(d))))
    out["feed"], out["feed_route"] = pd.DataFrame(m_).T, pd.DataFrame(r_).T
    # (c) transport and logistics (freight + packaging + outbound multiplier), equal supply
    xs = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0])
    m_, r_ = {}, {}
    for x in xs:
        m_[x], r_[x] = best(margin_wide(modified(base_eq, logistics_x=float(x))))
    out["logistics"], out["logistics_route"] = pd.DataFrame(m_).T, pd.DataFrame(r_).T
    # (d) plant capacity, plant always full
    xs = np.array([2000, 5000, 10000, 20000, 30000, 40000, 50000])
    m_, r_ = {}, {}
    for cap in xs:
        m_[cap], r_[cap] = best(margin_wide(modified(inp, cap=float(cap), supply_filled=True)))
    out["capacity"], out["capacity_route"] = pd.DataFrame(m_).T, pd.DataFrame(r_).T
    return out


def breakpoints(inp: m.Inputs) -> pd.DataFrame:
    """Driver value at which black-mass (BM) and hydro margins reach zero, per LIB chemistry (equal supply)."""
    eq = an.equal_supply(inp)
    rows = []
    sup = np.arange(250, 8501, 250)
    fd = np.arange(-2000, 4001, 50)
    lg = np.arange(0, 8.01, 0.1)
    cp = np.arange(2000, 100001, 1000)
    tab = {}
    for rt in (BM, HY):
        tab[(rt, "supply")] = pd.DataFrame({s: margin_wide(modified(inp, supply=float(s)))[rt] for s in sup}).T
        tab[(rt, "feed")] = pd.DataFrame({d: margin_wide(modified(eq, feed_delta=float(d)))[rt] for d in fd}).T
        tab[(rt, "log")] = pd.DataFrame({x: margin_wide(modified(eq, logistics_x=float(x)))[rt] for x in lg}).T
        tab[(rt, "cap")] = pd.DataFrame({c: margin_wide(modified(inp, cap=float(c), supply_filled=True))[rt]
                                          for c in cp}).T
    base_feed = inp.feed.feed_price
    for ch in LIB:
        d = dict(chemistry=ch)
        for rt, tag in ((BM, "bm"), (HY, "hy")):
            d[f"{tag}_min_supply_tpy"] = crossing(sup, tab[(rt, "supply")][ch].values)
            # maximum acquisition-price increase that keeps margin >= 0 (decreasing function): sign flip
            y = tab[(rt, "feed")][ch].values
            neg = np.where((y[:-1] >= 0) & (y[1:] < 0))[0]
            if y[0] < 0:
                d[f"{tag}_max_feed_delta"] = np.nan
            elif len(neg):
                i = neg[0]
                d[f"{tag}_max_feed_delta"] = float(fd[i] + (0 - y[i]) * (fd[i + 1] - fd[i]) / (y[i + 1] - y[i]))
            else:
                d[f"{tag}_max_feed_delta"] = np.inf
            y = tab[(rt, "log")][ch].values
            neg = np.where((y[:-1] >= 0) & (y[1:] < 0))[0]
            if y[0] < 0:
                d[f"{tag}_max_logistics_x"] = np.nan
            elif len(neg):
                i = neg[0]
                d[f"{tag}_max_logistics_x"] = float(lg[i] + (0 - y[i]) * (lg[i + 1] - lg[i]) / (y[i + 1] - y[i]))
            else:
                d[f"{tag}_max_logistics_x"] = np.inf
            d[f"{tag}_min_capacity_tpy"] = crossing(cp, tab[(rt, "cap")][ch].values)
        d["base_feed_price"] = base_feed[ch]
        rows.append(d)
    return pd.DataFrame(rows).set_index("chemistry")


# ----------------------------------------------------------------------------------------------
# 4. regime maps (which route, or which chemistry-route case, wins)
# ----------------------------------------------------------------------------------------------
ROUTE_CODE = {HY: 0, PY: 1, DR: 2, BM: 3}


def regime_route(inp: m.Inputs, chem: str, xs, ys, xfun, yfun) -> tuple[np.ndarray, np.ndarray]:
    """Best route for one chemistry on a grid.  xfun/yfun(inp, value) -> modified inputs.
    Returns (code array [len(ys), len(xs)] with 0..3 = route, -1 = all routes lose, best margin array)."""
    code = np.zeros((len(ys), len(xs)), int)
    mar = np.zeros((len(ys), len(xs)))
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            ii = yfun(xfun(inp, x), y)
            row = margin_wide(ii).loc[chem]
            mar[j, i] = row.max()
            code[j, i] = ROUTE_CODE[row.idxmax()] if row.max() > 0 else -1
    return code, mar


def regime_case(inp: m.Inputs, xs, ys, xfun, yfun, chems=LIB) -> pd.DataFrame:
    """Best LIB chemistry-route case on a grid.  Returns long frame: x, y, chemistry, route, margin."""
    rows = []
    for y in ys:
        for x in xs:
            ii = yfun(xfun(inp, x), y)
            mt = margin_wide(ii).loc[list(chems)]
            st = mt.stack()
            (ch, rt), v = st.idxmax(), st.max()
            rows.append(dict(x=x, y=y, chemistry=ch, route=rt, margin=v))
    return pd.DataFrame(rows)


def run_all(inp: m.Inputs) -> dict[str, pd.DataFrame]:
    """Every table behind the expanded figures, keyed by file stem."""
    ind = indicators(inp)
    ind_eq = indicators(an.equal_supply(inp))
    out = {
        "x_indicators_base": ind,
        "x_indicators_equal": ind_eq,
        "x_route_indicators_equal": route_indicators(inp),
        "x_route_cost_structure": route_cost_structure(inp),
        "x_recovery_hydro_vs_bm": recovery_vs_blackmass(inp, HY),
        "x_recovery_pyro_vs_bm": recovery_vs_blackmass(inp, PY),
        "x_recovery_direct_vs_bm": recovery_vs_blackmass(inp, DR),
        "x_recovery_hydro_vs_bm_equal": recovery_vs_blackmass(an.equal_supply(inp), HY),
        "x_breakpoints": breakpoints(inp),
        "x_contained_value": contained_value(inp),
    }
    return out
