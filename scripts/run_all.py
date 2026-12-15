"""Regenerate every table, figure and flowsheet.   python scripts/run_all.py [path/to/workbook.xlsx]"""
import sys, itertools
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from brp import model as m, analysis as an, figures as fg, flowsheets as fs, expanded as xp, figures_expanded as fx

xlsx = sys.argv[1] if len(sys.argv) > 1 else None
if xlsx:
    inp = m.load_inputs(xlsx); m.save_inputs(inp, ROOT / "data")
inp = m.read_inputs(ROOT / "data")
res = m.run(inp)
T = ROOT / "results"; F = ROOT / "figures"; T.mkdir(exist_ok=True)
for k, v in res.items():
    v.to_csv(T / f"{k}.csv")
sens = m.sensitivity(inp, res); sens.to_csv(T / "sensitivity.csv")
scale = m.scale_table(inp, res); scale.to_csv(T / "scale.csv")
be = m.breakeven_li2co3(inp, res); be.to_csv(T / "breakeven_li2co3.csv")
tab = an.scenario_table(inp); tab.to_csv(T / "audit_scenarios.csv")
an.best_route(tab).to_csv(T / "audit_best_route.csv", index=False)
pg = an.price_grid(inp)
an.mass_balance_consistency(res).to_csv(T / "mass_closure.csv")

fg.fig_margin_heatmap(res, F); fg.fig_annual_net(res, F); fg.fig_cost_stack(res, F)
fg.fig_equal_supply(tab, F); fg.fig_breakeven_feed(tab, F); fg.fig_sensitivity(sens, F)
fg.fig_scale(scale, F); mcs, mcb = an.monte_carlo(inp); mcs.to_csv(T / "monte_carlo_stats.csv"); mcb.to_csv(T / "monte_carlo_best_route.csv"); fg.fig_monte_carlo(mcs, mcb, F); fg.fig_mcda(res, F); fg.fig_price_grid(pg, F); fg.fig_mass_closure(res, F)

# ---- expanded analysis (chemistry- and route-specific indicators, recovery vs black mass, drivers, regimes)
for k, v in xp.run_all(inp).items():
    v.to_csv(T / f"{k}.csv")
sw = xp.driver_sweeps(inp)
for k, v in sw.items():
    v.to_csv(T / f"x_sweep_{k}.csv")
fx.fig_chemistry_indicators(inp, F); fx.fig_route_indicators(inp, F); fx.fig_recovery_vs_blackmass(inp, F)
fx.fig_selection_drivers(inp, F, sweeps=sw)
g = fx.fig_selection_regimes(inp, F)
g["c"][2].to_csv(T / "x_regime_c.csv", index=False); g["d"][2].to_csv(T / "x_regime_d.csv", index=False)

fs.draw_methodology(F / "fig01_methodology_flowsheet.png")
FS = F / "flowsheets"; FS.mkdir(parents=True, exist_ok=True)
SK = F / "sankey"; SK.mkdir(parents=True, exist_ok=True)
for old in list(FS.glob("*.dot")) + list(F.glob("*.dot")):
    old.unlink()
for ch, rt in res["economics"].index:
    name = f"flow_{ch}_{rt}".replace(" ", "_").replace("/", "").replace("+", "plus")
    fs.draw_case(ch, rt, inp, res, FS / f"{name}.png")
    fs.sankey_case(ch, rt, inp, res, SK / f"sankey_{name[5:]}.png")
print("done")
