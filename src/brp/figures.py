"""All manuscript figures, drawn with matplotlib from model output."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from . import model as m

ROUTE_SHORT = {"Hydro": "Hydro", "Pyro + refining": "Pyro", "Direct regeneration": "Direct",
               "Mechanical / black mass": "Black mass"}
RCOL = {"Hydro": "#1f77b4", "Pyro + refining": "#d62728", "Direct regeneration": "#2ca02c",
        "Mechanical / black mass": "#ff7f0e"}
plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 10, "legend.fontsize": 8,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "savefig.dpi": 300, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 120})


def _save(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / name, bbox_inches="tight")
    plt.close(fig)


def _matrix(s: pd.Series) -> pd.DataFrame:
    return s.unstack("route").reindex(index=m.LIB, columns=m.LIB_ROUTES)


def _heat(ax, M, title, fmt="{:,.0f}", vlim=3000):
    norm = TwoSlopeNorm(vmin=-vlim, vcenter=0, vmax=vlim)
    im = ax.imshow(M.clip(-vlim, vlim).values, cmap="RdBu", norm=norm, aspect="auto")
    ax.set_xticks(range(M.shape[1]), [ROUTE_SHORT[c] for c in M.columns])
    ax.set_yticks(range(M.shape[0]), M.index)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=7.5,
                    color="white" if abs(np.clip(v, -vlim, vlim)) > 0.65 * vlim else "black",
                    fontweight="bold" if v == np.nanmax(M.values[i]) else "normal")
    ax.set_title(title, loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    return im


def fig_margin_heatmap(res, out):
    eco = res["economics"]
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    im = _heat(ax, _matrix(eco.margin), "Base-case margin, USD per tonne feed (bold = best route per chemistry)")
    fig.colorbar(im, ax=ax, label="USD/t (colour clipped at ±3,000)", shrink=0.85)
    ded = eco.loc[list(m.DEDICATED)]
    ax.text(0.0, -0.10, "Dedicated routes: " + "; ".join(f"{k} {v:,.0f}" for k, v in
            zip(["Lead-acid", "NiMH", "Alkaline"], ded.margin)) + " USD/t", fontsize=8, transform=ax.transAxes, va="top")
    _save(fig, out, "fig02_margin_heatmap.png")


def fig_annual_net(res, out):
    eco = res["economics"].copy()
    eco["label"] = [f"{c} / {ROUTE_SHORT.get(r, r)}" for c, r in eco.index]
    eco = eco.sort_values("annual_net_musd")
    cols = [RCOL.get(r, "#7f7f7f") for _, r in eco.index]
    fig, ax = plt.subplots(figsize=(5.2, 6.4))
    ax.barh(eco.label, eco.annual_net_musd, color=cols)
    ax.axvline(0, color="k", lw=0.6)
    ax.set_xlabel("Annual net, M USD/y (margin x throughput)")
    ax.set_title("Annual net by case (base case)", loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in list(RCOL.values()) + ["#7f7f7f"]]
    ax.legend(handles, [ROUTE_SHORT[r] for r in RCOL] + ["Dedicated"], loc="lower right", frameon=False)
    _save(fig, out, "fig03_annual_net.png")


def fig_cost_stack(res, out):
    e = res["economics"]
    comps = ["feed", "freight", "packaging", "outbound", "pretreat", "reagents", "energy", "waste", "labor",
             "fixed_opex", "capex_annuity"]
    pal = plt.cm.tab20(np.linspace(0, 1, len(comps)))
    d = e[comps]
    lab = [f"{c} / {ROUTE_SHORT.get(r, r)}" for c, r in e.index]
    fig, ax = plt.subplots(figsize=(7.2, 7.4))
    left_pos = np.zeros(len(d)); left_neg = np.zeros(len(d))
    y = np.arange(len(d))
    for c, col in zip(comps, pal):
        v = d[c].values
        pos = np.where(v > 0, v, 0); neg = np.where(v < 0, v, 0)
        ax.barh(y, pos, left=left_pos, color=col, label=c.replace("_", " "), height=0.75)
        ax.barh(y, neg, left=left_neg, color=col, height=0.75)
        left_pos += pos; left_neg += neg
    ax.scatter(e.revenue, y, color="k", marker="|", s=90, zorder=5, label="revenue")
    ax.set_yticks(y, lab); ax.invert_yaxis()
    ax.axvline(0, color="k", lw=0.5)
    ax.set_xlabel("USD per tonne feed")
    ax.set_title("Cost stack vs revenue (black tick) for all 31 cases", loc="left")
    ax.legend(ncol=6, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.06), fontsize=7.5)
    _save(fig, out, "fig04_cost_stack.png")


def fig_equal_supply(tab, out):
    cols = ["A. Workbook base", "B. Equal supply (10 kt/y accessible)", "D. Equal supply + Co $46.3/kg"]
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True)
    for ax, c in zip(axs, cols):
        short = {"A": "A. Workbook base", "B": "B. Equal supply", "D": "D. Equal supply + Co 46.3"}[c[0]]
        im = _heat(ax, _matrix(tab[c].loc[m.LIB]), short, vlim=2500)
    axs[1].set_yticklabels([]); axs[2].set_yticklabels([])
    fig.colorbar(im, ax=axs, label="Margin, USD/t (clipped ±2,500)", shrink=0.85)
    fig.suptitle("Effect of removing the supply confound and updating the cobalt price (margin, USD/t)", x=0.05, y=1.04, ha="left", fontsize=10)
    _save(fig, out, "fig05_equal_supply.png")


def fig_breakeven_feed(tab, out):
    t = tab["E. Equal supply, feed free"].loc[m.LIB]
    M = _matrix(t)
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    w = 0.2; x = np.arange(len(m.LIB))
    for k, r in enumerate(m.LIB_ROUTES):
        ax.bar(x + (k - 1.5) * w, M[r].values, w, color=RCOL[r], label=ROUTE_SHORT[r])
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x, m.LIB); ax.set_ylabel("Break-even feed price, USD/t")
    ax.set_title("Break-even feed price at equal supply (10 kt/y accessible)", loc="left")
    ax.legend(frameon=False, ncol=4)
    _save(fig, out, "fig06_breakeven_feed.png")


def fig_sensitivity(sens, out):
    pos = sens[sens["Base"] > -400].copy()
    pos = pos.sort_values("Base", ascending=False)
    scen = [c for c in sens.columns if c not in ("Base", "worst_case", "n_positive")]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    lab = [f"{c} / {ROUTE_SHORT.get(r, r)}" for c, r in pos.index]
    y = np.arange(len(pos))
    for s, mk in zip(scen, "o^vsDP*X<>"):
        ax.scatter(pos[s], y, s=22, marker=mk, label=s)
    ax.scatter(pos["Base"], y, s=60, facecolors="none", edgecolors="k", label="Base")
    ax.set_yticks(y, lab); ax.invert_yaxis(); ax.axvline(0, color="k", lw=0.6)
    ax.set_xlabel("Margin, USD/t")
    ax.set_title("Scenario margins for the cases within 400 USD/t of break-even", loc="left")
    ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False)
    _save(fig, out, "fig07_sensitivity.png")


def fig_scale(scale, out):
    fig, axs = plt.subplots(1, 2, figsize=(8.2, 3.4), sharey=True)
    xs = [2, 10, 30, 50]
    for ax, rt in zip(axs, ["Hydro", "Mechanical / black mass"]):
        for ch in m.LIB:
            ax.plot(xs, scale.loc[(ch, rt)].values, marker="o", ms=3, label=ch)
        ax.axhline(0, color="k", lw=0.6); ax.set_xlabel("Plant capacity, kt/y"); ax.set_title(ROUTE_SHORT[rt], loc="left")
    axs[0].set_ylabel("Margin, USD/t"); axs[1].legend(frameon=False, ncol=2)
    fig.suptitle("Scale effect (capex and fixed opex exponent 0.65; supply assumed available)", x=0.05, ha="left", fontsize=10)
    _save(fig, out, "fig08_scale.png")


def fig_mcda(res, out):
    d = res["decision"].sort_values("score")
    lab = [f"{c} / {ROUTE_SHORT.get(r, r)}" for c, r in d.index]
    fig, ax = plt.subplots(figsize=(5.2, 6.4))
    ax.barh(lab, d.score, color=[RCOL.get(r, "#7f7f7f") for _, r in d.index])
    ax.set_xlabel("Weighted score (0-100)"); ax.set_title("Multi-criteria score, base weights", loc="left")
    _save(fig, out, "fig09_mcda.png")


def fig_price_grid(pg, out):
    cases = list(pg["grids"]); n = len(cases)
    fig, axs = plt.subplots(3, 2, figsize=(7.2, 8.2), sharex=True, sharey=True)
    for ax, case in zip(axs.T.flatten(), cases):
        g = pg["grids"][case]
        c = ax.contourf(pg["li"], pg["co"], g, levels=np.linspace(-3000, 3000, 25), cmap="RdBu", extend="both")
        ax.contour(pg["li"], pg["co"], g, levels=[0], colors="k", linewidths=1)
        ax.set_title(f"{case[0]} / {ROUTE_SHORT[case[1]]}", loc="left")
    for ax in axs[-1]: ax.set_xlabel("Li2CO3 benchmark, USD/kg")
    for ax in axs[:, 0]: ax.set_ylabel("Co benchmark, USD/kg")
    fig.colorbar(c, ax=axs, label="Margin, USD/t (supply as in workbook)", shrink=0.8)
    _save(fig, out, "fig10_price_grid.png")


def fig_mass_closure(res, out):
    mb = res["mass_balance"].loc[[(c, r) for c in ["LCO", "NMC811", "LFP"] for r in m.LIB_ROUTES]]
    lab = [f"{c} / {ROUTE_SHORT[r]}" for c, r in mb.index]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.bar(lab, mb["Recovered (input-derived)"], color="#4c9f70", label="Recovered (model)")
    ax.bar(lab, mb["Unrecovered"], bottom=mb["Recovered (input-derived)"], color="#d9534f", label="Unrecovered")
    ax.axhline(1000, color="k", lw=0.5)
    ax.set_ylabel("kg per tonne feed"); ax.tick_params(axis="x", rotation=60)
    ax.set_title("Mass closure: black-mass route counts compound mass, others contained-metal mass", loc="left", fontsize=8.5)
    ax.legend(frameon=False)
    _save(fig, out, "fig11_mass_closure.png")


def fig_monte_carlo(stats, best, out):
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw=dict(width_ratios=[1.2, 1]))
    P = stats["p_positive"].unstack("route").reindex(index=m.LIB, columns=m.LIB_ROUTES)
    x = np.arange(len(m.LIB)); w = 0.2
    for k, r in enumerate(m.LIB_ROUTES):
        axs[0].bar(x + (k - 1.5) * w, P[r].values, w, color=RCOL[r], label=ROUTE_SHORT[r])
    axs[0].set_xticks(x, m.LIB); axs[0].set_ylabel("Probability margin > 0"); axs[0].legend(frameon=False, ncol=4, fontsize=7)
    axs[0].set_title("A. Chance of positive margin", loc="left")
    bottom = np.zeros(len(m.LIB))
    for r in m.LIB_ROUTES:
        v = best.reindex(m.LIB)[r].values if r in best else np.zeros(len(m.LIB))
        axs[1].bar(m.LIB, v, bottom=bottom, color=RCOL[r], label=ROUTE_SHORT[r]); bottom += v
    axs[1].set_ylabel("Share of draws where route is best"); axs[1].set_title("B. Best route", loc="left")
    fig.suptitle("Monte Carlo at equal supply, 1,000 draws (illustrative ranges, not sourced)", x=0.05, y=1.03, ha="left", fontsize=10)
    _save(fig, out, "fig12_monte_carlo.png")
