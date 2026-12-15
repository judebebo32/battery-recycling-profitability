"""Four-panel (a-d) figures for the expanded analysis (matplotlib only)."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from . import model as m
from . import analysis as an
from . import expanded as x

LIB = m.LIB
# colour-vision-safe (Okabe-Ito) chemistry colours
CCOL = {"LCO": "#E69F00", "NMC111": "#56B4E9", "NMC622": "#009E73", "NMC811": "#0072B2",
        "NCA": "#D55E00", "LFP": "#CC79A7", "LMO": "#666666"}
RCOL = {"Hydro": "#1f77b4", "Pyro + refining": "#d62728", "Direct regeneration": "#2ca02c",
        "Mechanical / black mass": "#ff7f0e"}
RSHORT = {"Hydro": "Hydro", "Pyro + refining": "Pyro", "Direct regeneration": "Direct",
          "Mechanical / black mass": "Black mass", "Lead smelting": "Lead smelting",
          "NiMH hydro": "NiMH hydro", "Alkaline hydro": "Alkaline hydro"}
RLET = {"Hydro": "H", "Pyro + refining": "P", "Direct regeneration": "D", "Mechanical / black mass": "B"}
COST_COL = {"feed": "#b2182b", "logistics": "#8c6bb1", "processing": "#4575b4", "fixed_opex": "#74add1",
            "capex": "#abd9e9"}

plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "savefig.dpi": 300,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 120,
                     "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7})


def _letter(ax, s):
    ax.text(-0.14, 1.06, f"({s})", transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")


def _save(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / name, bbox_inches="tight")
    plt.close(fig)


def _chem_legend(fig, y=0.0, ncol=7):
    h = [Line2D([0], [0], color=CCOL[c], lw=2, marker="o", ms=4, label=c) for c in LIB]
    fig.legend(handles=h, loc="lower center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, y))


# ----------------------------------------------------------------------------------------------
def fig_chemistry_indicators(inp, out):
    ind = x.indicators(inp)
    eq = x.indicators(an.equal_supply(inp))
    cv = x.contained_value(inp).loc[LIB]
    feed = inp.feed.loc[LIB, "feed_price"]
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 6.4))
    # (a) contained value vs acquisition price
    a = ax[0, 0]; _letter(a, "a")
    w = 0.38; xx = np.arange(len(LIB))
    a.bar(xx - w / 2, cv.contained_value, w, color="#bdbdbd", label="Contained Li + Ni + Co + Mn value")
    a.bar(xx + w / 2, feed, w, color="#b2182b", label="Feed acquisition price")
    for i, ch in enumerate(LIB):
        r = feed[ch] / cv.contained_value[ch] * 100
        a.text(i + w / 2, max(feed[ch], 0) + 120, f"{r:.0f}%", ha="center", fontsize=6.5, color="#b2182b")
    a.axhline(0, color="k", lw=0.6)
    a.set_xticks(xx, LIB, fontsize=6.3); a.set_ylabel("USD per tonne of feed")
    a.set_title("Value of contained metals and acquisition price", loc="left", fontsize=8)
    a.legend(frameon=False, loc="upper right", fontsize=6.5)
    # (b) cost stack of best route per chemistry, with revenue
    b = ax[0, 1]; _letter(b, "b")
    best = [ind.xs(ch, level="chemistry").margin.idxmax() for ch in LIB]
    rows = [ind.loc[(ch, rt)] for ch, rt in zip(LIB, best)]
    bottom = np.zeros(len(LIB)); labs = {"logistics": "Logistics", "processing": "Processing",
                                          "fixed_opex": "Fixed OPEX", "capex_annuity": "Capital annuity"}
    for key, col in (("logistics", COST_COL["logistics"]), ("processing", COST_COL["processing"]),
                     ("fixed_opex", COST_COL["fixed_opex"]), ("capex_annuity", COST_COL["capex"])):
        v = np.array([r[key] for r in rows]); b.bar(xx, v, 0.62, bottom=bottom, color=col, label=labs[key]); bottom += v
    f = np.array([r["feed"] for r in rows])
    b.bar(xx, np.where(f > 0, f, 0), 0.62, bottom=bottom, color=COST_COL["feed"], label="Feed")
    b.bar(xx, np.where(f < 0, f, 0), 0.62, color=COST_COL["feed"])
    rev = np.array([r["revenue"] for r in rows])
    b.scatter(xx, rev, marker="D", color="k", s=16, zorder=5, label="Revenue")
    for i, r in enumerate(rows):
        b.text(i, max(rev[i], bottom[i] + max(f[i], 0)) + 180, f"{r['margin']:+,.0f}", ha="center", fontsize=6.5)
    b.axhline(0, color="k", lw=0.6)
    b.set_xticks(xx, [f"{c}\n({RLET[rt]})" for c, rt in zip(LIB, best)], fontsize=6.3); b.set_ylabel("USD per tonne of feed")
    b.set_title("Best-route cost stack; label = margin", loc="left", fontsize=8)
    b.legend(frameon=False, fontsize=6, ncol=2, loc="upper right")
    b.set_ylim(top=max(rev) * 1.28)
    # (c) cost per kg of contained metal
    c = ax[1, 0]; _letter(c, "c")
    for k, (rt, off, hatch) in enumerate(((x.BM, -0.2, None), (x.HY, 0.2, None))):
        v = np.array([eq.loc[(ch, rt), "cost_per_kg_metal"] for ch in LIB])
        c.bar(xx + off, v, 0.38, color=RCOL[rt], label=f"{RSHORT[rt]}: cost")
        r = np.array([eq.loc[(ch, rt), "revenue_per_kg_metal"] for ch in LIB])
        c.scatter(xx + off, r, marker="_", s=90, color="k", zorder=5, label="Revenue" if k == 0 else None)
    c.set_yscale("log"); c.set_xticks(xx, LIB, fontsize=6.3)
    c.set_yticks([5, 10, 20, 50, 100, 200]); c.set_yticklabels(["5", "10", "20", "50", "100", "200"]); c.set_ylim(5, 260)
    c.set_ylabel("USD per kg of contained metal")
    c.set_title("Cost per kg of contained metal (equal supply)", loc="left", fontsize=8)
    c.legend(frameon=False, fontsize=6.5, loc="upper left")
    # (d) scale / availability penalty
    d = ax[1, 1]; _letter(d, "d")
    Dg = np.linspace(500, 8500, 60); ref, cap = m.c(inp, "ref"), m.c(inp, "cap")
    k_ = m.crf(m.c(inp, "disc"), m.c(inp, "life"))
    for rt in (x.BM, x.HY):
        r = inp.routes.loc[rt]
        y = (r.fixed_opex_musd * 1e6 * (cap / ref) ** m.c(inp, "fix_exp")
             + r.capex_musd * 1e6 * (cap / ref) ** m.c(inp, "capex_exp") * k_) / Dg
        d.plot(Dg, y, color=RCOL[rt], lw=1.4, label=f"{RSHORT[rt]} (10 kt/y plant)")
    for ch in LIB:
        r = ind.loc[(ch, x.BM)]
        d.scatter(r.throughput_tpy, r.fixed_cap, color=CCOL[ch], s=34, zorder=5, edgecolor="k", linewidth=0.4)
        d.annotate(ch, (r.throughput_tpy, r.fixed_cap), xytext={"LCO": (-22, 7), "NCA": (6, 3)}.get(ch, (5, 4)), textcoords="offset points", fontsize=6.5)
    d.set_xlabel("Annual throughput (t/y)"); d.set_ylabel("Fixed OPEX + capital annuity (USD/t)")
    d.set_title("Scale penalty (dots: base-case black mass)", loc="left", fontsize=8)
    d.set_ylim(0, 4200); d.legend(frameon=False, fontsize=6.5, loc="upper right")
    fig.tight_layout(h_pad=1.6, w_pad=1.4)
    _save(fig, out, "fig13_chemistry_indicators.png")


# ----------------------------------------------------------------------------------------------
def fig_route_indicators(inp, out):
    ri = x.route_indicators(inp)
    ind = x.indicators(inp)
    eq = x.indicators(an.equal_supply(inp))
    cs = x.route_cost_structure(inp)
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 6.4))
    routes = x.LIB_ROUTES; xx = np.arange(4)
    # (a) mean cost stack (excluding feed)
    a = ax[0, 0]; _letter(a, "a")
    bottom = np.zeros(4)
    for key, col, lab in (("logistics", COST_COL["logistics"], "Logistics"), ("processing", COST_COL["processing"], "Processing"),
                          ("fixed_opex", COST_COL["fixed_opex"], "Fixed OPEX"), ("capex_annuity", COST_COL["capex"], "Capital annuity")):
        v = ri.loc[routes, key].values; a.bar(xx, v, 0.6, bottom=bottom, color=col, label=lab); bottom += v
    for i, t in enumerate(bottom):
        a.text(i, t + 40, f"{t:,.0f}", ha="center", fontsize=7)
    a.set_xticks(xx, [RSHORT[r] for r in routes]); a.set_ylabel("USD per tonne of feed")
    a.set_title("Mean cost excluding feed (equal supply)", loc="left", fontsize=8)
    a.legend(frameon=False, fontsize=6.5, loc="upper right", ncol=2); a.set_ylim(0, bottom.max() * 1.3)
    # (b) cathode value capture
    b = ax[0, 1]; _letter(b, "b")
    for i, rt in enumerate(routes):
        d = ind.xs(rt, level="route").loc[LIB]
        jit = np.linspace(-0.18, 0.18, len(LIB))
        for j, ch in enumerate(LIB):
            b.scatter(i + jit[j], d.loc[ch, "value_capture"], color=CCOL[ch], s=22, zorder=4, edgecolor="k", linewidth=0.3)
        med = d.value_capture.median(); b.plot([i - 0.3, i + 0.3], [med, med], color="k", lw=1.4)
    b.axhline(1, color="#999", lw=0.7, ls="--"); b.text(3.45, 1.02, "= contained value", fontsize=6.5, ha="right", color="#666")
    b.set_xticks(xx, [RSHORT[r] for r in routes]); b.set_ylabel("Cathode revenue / contained value")
    b.set_title("Capture of contained value (bar = median)", loc="left", fontsize=8)
    # (c) capital intensity vs processing cost
    c = ax[1, 0]; _letter(c, "c")
    for rt, r in cs.iterrows():
        col = RCOL.get(rt, "#7f7f7f")
        c.scatter(r.capex_per_annual_t, r.processing, s=r.fixed_opex_per_t * 0.45, color=col, alpha=0.8, edgecolor="k", linewidth=0.5)
        c.annotate(RSHORT.get(rt, rt), (r.capex_per_annual_t, r.processing), xytext=(13, -2), textcoords="offset points", fontsize=6.5, va="center")
    c.set_xlabel("Capital investment per annual tonne of capacity (USD per t/y)")
    c.set_ylabel("Variable processing cost (USD/t)")
    c.set_title("Cost intensity, all routes (bubble: fixed OPEX/t)", loc="left", fontsize=8)
    c.set_xlim(500, 5400); c.set_ylim(300, 1900)
    # (d) margin by route at equal supply
    d = ax[1, 1]; _letter(d, "d")
    for i, rt in enumerate(routes):
        dd = eq.xs(rt, level="route").loc[LIB]
        jit = np.linspace(-0.18, 0.18, len(LIB))
        for j, ch in enumerate(LIB):
            d.scatter(i + jit[j], dd.loc[ch, "margin"], color=CCOL[ch], s=22, zorder=4, edgecolor="k", linewidth=0.3)
        med = dd.margin.median(); d.plot([i - 0.3, i + 0.3], [med, med], color="k", lw=1.4)
        d.text(i, 1520, f"best for {int(ri.loc[rt, 'n_best'])}/7\n>0 for {int(ri.loc[rt, 'n_positive'])}/7",
               ha="center", fontsize=6.5)
    d.axhline(0, color="k", lw=0.6)
    d.set_xticks(xx, [RSHORT[r] for r in routes]); d.set_ylabel("Margin (USD/t, equal supply)")
    d.set_title("Margin of each route across the seven chemistries", loc="left", fontsize=8)
    d.set_ylim(-3300, 1900)
    _chem_legend(fig, y=-0.02)
    fig.tight_layout(h_pad=1.6, w_pad=1.4, rect=(0, 0.03, 1, 1))
    _save(fig, out, "fig14_route_indicators.png")


# ----------------------------------------------------------------------------------------------
def fig_recovery_vs_blackmass(inp, out):
    hy = x.recovery_vs_blackmass(inp, x.HY).loc[LIB]
    dr = x.recovery_vs_blackmass(inp, x.DR).loc[LIB]
    dvc = x.delta_vs_capacity(inp, x.HY, caps=np.arange(2000, 60001, 1000))
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 6.4)); xx = np.arange(len(LIB))
    # (a) decomposition of hydro - black mass
    a = ax[0, 0]; _letter(a, "a")
    pos = hy.d_revenue.values; n1 = hy.d_processing.values; n2 = hy.d_fixed_cap.values
    a.bar(xx, pos, 0.6, color="#2ca02c", label="Additional revenue")
    a.bar(xx, n1, 0.6, color="#4575b4", label="Additional processing cost")
    a.bar(xx, n2, 0.6, bottom=n1, color="#abd9e9", label="Additional fixed + capital cost")
    a.scatter(xx, hy.delta, marker="D", color="k", s=18, zorder=5, label="Net change in margin")
    for i, v in enumerate(hy.delta):
        a.text(i + (0.1 if i < 6 else -0.12), v, f"{v:,.0f}", ha="left" if i < 6 else "right", va="center", fontsize=6.5,
               bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.85))
    a.axhline(0, color="k", lw=0.6); a.set_xticks(xx, LIB, fontsize=6.3); a.set_ylabel("Hydro minus black mass (USD/t)")
    a.set_title("Why further recovery does not pay (base case)", loc="left", fontsize=8)
    a.legend(frameon=False, fontsize=6, loc="lower left"); a.set_ylim(-5900, 2300)
    # (b) black-mass revenue reduction at which hydro ties black mass
    b = ax[0, 1]; _letter(b, "b")
    v = hy.bm_revenue_loss_to_tie_pct.values
    b.bar(xx, np.minimum(v, 100), 0.6, color=[CCOL[c] for c in LIB])
    for i, val in enumerate(v):
        b.text(i, min(val, 100) + 2.5, f"{val:,.0f}%" if val <= 100 else ">100%", ha="center", fontsize=6.5)
    b.axhline(100, color="#999", lw=0.7, ls="--")
    b.set_xticks(xx, LIB, fontsize=6.3); b.set_ylim(0, 118); b.set_ylabel("Fall in black-mass revenue (%)\n(100 = no payable at all)")
    b.set_title("Black-mass revenue loss that ties hydro", loc="left", fontsize=8)
    # (c) price rises required
    c = ax[1, 0]; _letter(c, "c")
    pr = (hy.price_x_star - 1) * 100
    cam = (dr.cam_price_star / dr.cam_price_base - 1) * 100
    w = 0.38
    c.bar(xx - w / 2, np.minimum(pr, 300), w, color=RCOL[x.HY], label="Hydro: rise in metal benchmark prices")
    c.bar(xx + w / 2, np.minimum(cam, 300), w, color=RCOL[x.DR], label="Direct: rise in CAM benchmark price")
    for i in range(len(LIB)):
        for off, val in ((-w / 2 - 0.03, pr.iloc[i]), (w / 2 + 0.03, cam.iloc[i])):
            if val < 300:
                c.text(i + off, val + 8, f"{val:,.0f}%", ha="center", fontsize=6)
    c.text(6, 310, ">300%", ha="center", fontsize=6.5)
    c.set_xticks(xx, LIB, fontsize=6.3); c.set_ylim(0, 345); c.set_ylabel("Price rise required to match black mass (%)")
    c.set_title("Price rises that tie hydro and direct with black mass", loc="left", fontsize=8)
    c.legend(frameon=False, fontsize=6.5, loc="upper left")
    # (d) capacity
    d = ax[1, 1]; _letter(d, "d")
    for ch in LIB:
        d.plot(dvc.index / 1000, dvc[ch], color=CCOL[ch], lw=1.3)
    d.axhline(0, color="k", lw=0.6)
    cl = x.crossing(dvc.index.values, dvc["LCO"].values)
    if np.isfinite(cl):
        d.scatter([cl / 1000], [0], color=CCOL["LCO"], s=26, zorder=5, edgecolor="k")
        d.annotate(f"LCO ties at {cl/1000:.1f} kt/y", (cl / 1000, 0), xytext=(12, -16), textcoords="offset points",
                   fontsize=6.5)
    d.set_xlabel("Nameplate capacity, plant full (kt/y)"); d.set_ylabel("Hydro minus black mass (USD/t)")
    d.set_title("Capacity at which hydro overtakes black mass", loc="left", fontsize=8)
    _chem_legend(fig, y=-0.02)
    fig.tight_layout(h_pad=1.6, w_pad=1.4, rect=(0, 0.03, 1, 1))
    _save(fig, out, "fig15_recovery_vs_blackmass.png")


# ----------------------------------------------------------------------------------------------
def fig_selection_drivers(inp, out, sweeps=None):
    sw = x.driver_sweeps(inp) if sweeps is None else sweeps
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 6.4))
    spec = [("supply", "Equal accessible supply (t/y)", "Feedstock availability", 1),
            ("feed", "Change in acquisition price (USD/t)", "Acquisition cost", 1),
            ("logistics", "Multiplier on freight, packaging and outbound cost", "Transport and logistics", 1),
            ("capacity", "Nameplate capacity, plant full (t/y)", "Plant capacity", 1000)]
    for k, ((key, xl, ttl, div), a) in enumerate(zip(spec, ax.ravel())):
        _letter(a, "abcd"[k])
        mt, rt = sw[key], sw[key + "_route"]
        for ch in LIB:
            a.plot(mt.index / div, mt[ch], color=CCOL[ch], lw=1.3)
            hy = rt[ch] == x.HY
            a.scatter(mt.index[~hy] / div, mt[ch][~hy], color=CCOL[ch], s=9, zorder=4)
            if hy.any():
                a.scatter(mt.index[hy] / div, mt[ch][hy], color=CCOL[ch], s=20, marker="s", edgecolor="k", linewidth=0.5, zorder=5)
        a.axhline(0, color="k", lw=0.6)
        a.set_xlabel(xl + ("" if key != "capacity" else " (kt/y)")); a.set_ylabel("Best-route margin (USD/t)")
        a.set_title(ttl, loc="left", fontsize=8)
        if key == "supply":
            a.set_ylim(-2500, 1500); a.set_xlim(0, 8800)
        if key == "capacity":
            a.set_xlabel("Nameplate capacity, plant full (kt/y)")
    ax[0, 0].text(0.98, 0.04, "circles = black mass best;\nsquares = hydro best", transform=ax[0, 0].transAxes,
                  fontsize=6.5, ha="right", va="bottom")
    _chem_legend(fig, y=-0.02)
    fig.tight_layout(h_pad=1.6, w_pad=1.4, rect=(0, 0.03, 1, 1))
    _save(fig, out, "fig16_selection_drivers.png")


# ----------------------------------------------------------------------------------------------
def regime_data(inp, coarse: bool = False) -> dict:
    """Grids behind Figure 17 (also saved as CSV by run_all)."""
    n = 9 if coarse else 15
    # (a) NMC811 route regime: black-mass payable factor x benchmark price multiplier
    pay = np.linspace(0.2, 1.4, n); px = np.linspace(0.8, 2.2, n)
    a = x.regime_route(inp, "NMC811", pay, px, lambda i, v: x.modified(i, payable_x=float(v)),
                       lambda i, v: x.modified(i, price_x=float(v)))
    # (b) LFP route regime: Li2CO3 price x CAM price
    li = np.linspace(5, 30, n); cam = np.linspace(4, 10, n)
    b = x.regime_route(inp, "LFP", li, cam, lambda i, v: x.modified(i, price={"Li2CO3": float(v)}),
                       lambda i, v: x.modified(i, price={"LFP CAM": float(v)}))
    # (c) winner: acquisition-price multiplier x equal supply
    fm = np.linspace(0.5, 1.5, n); sup = np.linspace(2000, 8500, n)
    cdat = x.regime_case(inp, fm, sup, lambda i, v: x.modified(i, feed_mult=float(v)),
                         lambda i, v: x.modified(i, supply=float(v)))
    # (d) winner: Li2CO3 x Co price at equal supply
    li2 = np.linspace(6, 24, n); co = np.linspace(20, 60, n)
    ddat = x.regime_case(an.equal_supply(inp), li2, co, lambda i, v: x.modified(i, price={"Li2CO3": float(v)}),
                         lambda i, v: x.modified(i, price={"Co contained": float(v)}))
    return dict(a=(pay, px, *a), b=(li, cam, *b), c=(fm, sup, cdat), d=(li2, co, ddat))


def _route_map(ax, xs, ys, code, mar, xl, yl, base_xy, title):
    cols = ["#9ecae1", "#fcae91", "#a1d99b", "#fdd0a2"]      # hydro, pyro, direct, black mass (light)
    cmap = ListedColormap(["#e5e5e5"] + cols)
    norm = BoundaryNorm(np.arange(-1.5, 4.5, 1), cmap.N)
    ax.pcolormesh(xs, ys, code, cmap=cmap, norm=norm, shading="nearest")
    ax.scatter(*base_xy, marker="*", s=70, color="k", zorder=6)
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(title, loc="left", fontsize=8)
    return [Patch(facecolor="#e5e5e5", label="All routes lose"), Patch(facecolor=cols[0], label="Hydro"),
            Patch(facecolor=cols[1], label="Pyro"), Patch(facecolor=cols[2], label="Direct"),
            Patch(facecolor=cols[3], label="Black mass")]


def _case_map(ax, df, xl, yl, base_xy, title):
    xs = np.sort(df.x.unique()); ys = np.sort(df.y.unique())
    idx = {c: i for i, c in enumerate(LIB)}
    Z = np.full((len(ys), len(xs)), np.nan)
    for _, r in df.iterrows():
        Z[np.searchsorted(ys, r.y), np.searchsorted(xs, r.x)] = idx[r.chemistry]
    cmap = ListedColormap([CCOL[c] for c in LIB])
    ax.pcolormesh(xs, ys, Z, cmap=cmap, vmin=-0.5, vmax=6.5, shading="nearest", alpha=0.85)
    for _, r in df.iterrows():
        ax.text(r.x, r.y, RLET[r.route], ha="center", va="center", fontsize=5.5, color="white" if r.chemistry in ("LMO", "NMC811", "NCA", "LFP") else "k")
    ax.scatter(*base_xy, marker="*", s=70, color="k", zorder=6, edgecolor="w", linewidth=0.5)
    ax.set_xlabel(xl); ax.set_ylabel(yl); ax.set_title(title, loc="left", fontsize=8)


def fig_selection_regimes(inp, out, data=None):
    g = regime_data(inp) if data is None else data
    fig, ax = plt.subplots(2, 2, figsize=(7.4, 6.8))
    _letter(ax[0, 0], "a"); _letter(ax[0, 1], "b"); _letter(ax[1, 0], "c"); _letter(ax[1, 1], "d")
    pay, px, code, mar = g["a"]
    h = _route_map(ax[0, 0], pay, px, code, mar, "Black-mass payable (multiple of base)", "Benchmark metal prices (multiple of base)",
                   (1.0, 1.0), "NMC811: best route")
    ax[0, 0].legend(handles=h, frameon=True, fontsize=6, loc="upper left", framealpha=0.9, ncol=1)
    li, cam, code, mar = g["b"]
    _route_map(ax[0, 1], li, cam, code, mar, "Li$_2$CO$_3$ benchmark price (USD/kg)", "LFP CAM benchmark price (USD/kg)",
               (9.0, 5.5), "LFP: best route")
    fm, sup, cdat = g["c"]
    _case_map(ax[1, 0], cdat, "Acquisition price (multiple of base)", "Equal accessible supply (t/y)", (1.0, 8500),
              "Best chemistry and route")
    li2, co, ddat = g["d"]
    _case_map(ax[1, 1], ddat, "Li$_2$CO$_3$ benchmark price (USD/kg)", "Co benchmark price (USD/kg)", (9.0, 30.0),
              "Best chemistry and route (equal supply)")
    present = sorted(set(cdat.chemistry) | set(ddat.chemistry), key=LIB.index)
    h = [Patch(facecolor=CCOL[c], label=c) for c in present]
    fig.legend(handles=h, loc="lower center", ncol=len(present), frameon=False, bbox_to_anchor=(0.5, 0.012), title="Panels c, d: colour = chemistry; letter = route (B black mass, H hydro, D direct, P pyro); star = base case",
               title_fontsize=6.5)
    fig.tight_layout(h_pad=1.6, w_pad=1.4, rect=(0, 0.075, 1, 1))
    _save(fig, out, "fig17_selection_regimes.png")
    return g
