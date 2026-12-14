---
title: "Which battery chemistry and which recycling route? A transparent mass-balance and margin screening for North America"
author: "[Author names] (DRAFT)"
---

> **Status: working draft.** Introduction and Methodology are complete drafts; Results and Discussion are populated from the model outputs in `results/` and should be re-read once the open data issues listed in Section 5 are settled. Bracketed text marks items that need the authors' input. Numbers in this draft come from `scripts/run_all.py`.

## Abstract (to be written last)

[150-250 words: question, approach (31-case mass balance and margin model, audited and ported to Python), main findings, implication.]

## 1. Introduction

Retired lithium-ion batteries (LIBs) are becoming a secondary source of Li, Ni, Co and Mn, but whether a recycler can profit from a given battery depends on two linked choices: which chemistry is collected, and which process route treats it. Chemistry fixes the contained value. High-nickel and cobalt-rich cathodes carry far more recoverable metal value than lithium iron phosphate (LFP) or lithium manganese oxide (LMO), which contain little or no Ni and Co. Route fixes what fraction of that value is captured, and at what cost. The routes in current or near-term use are hydrometallurgy (leaching and selective recovery of salts), pyrometallurgy (smelting to an alloy followed by refining), direct regeneration (relithiation of recovered cathode), and a mechanical-only route that stops at black mass and sells it as an intermediate.

The market is moving in directions that make the question urgent. Global EV battery demand is now split between LFP and nickel-based chemistries: the IEA reports that LFP exceeded 55% of EV batteries deployed worldwide in 2025, while about 80% of EV batteries outside China remained nickel-based [IEA 2026]. Feedstock to recyclers is still dominated by production scrap; Fastmarkets expects scrap to be roughly three quarters of recycling feed in 2026 and to fall towards 30% by 2036 as end-of-life packs arrive [Fastmarkets 2026]. Black-mass trade is also unsettled: payable terms for Ni and Co have fallen from near 100% to roughly 71-75% in recent assessments, and the United States restricted black-mass exports from late August 2026 [Fastmarkets 2026]. In North America, collection is a further constraint; for example, Call2Recycle Canada reported more than 8 million kg of batteries collected in 2025, but this figure covers all household battery types and is not a LIB chemistry split [Call2Recycle 2025].

The techno-economic literature gives partial and sometimes conflicting guidance. Lander et al. showed that the profit or cost of recycling per kWh can span roughly -21 to +22 USD/kWh depending on chemistry, route and price assumptions [Lander 2021]. Schlott et al. reviewed recycling economics across routes and reported wide ranges that depend on feedstock, scale and credit assumptions [Schlott 2025]. Process-specific studies of black-mass treatment find that profitability depends on mixed-cathode feed quality, metal prices and lithium recovery [Woeste 2024; Petzold 2026]. Direct regeneration is technically attractive but remains at an early scale-up stage and is sensitive to the price and qualification of recycled cathode [Roy 2024]. Industry analysis suggests that LFP recycling profitability is precarious and depends on feedstock cost and the lithium price [CRU 2025]. What is missing is a **transparent, reproducible screening that applies one mass balance and one cost structure to all chemistries and routes at once, shows which assumptions drive the ranking, and is open to audit**.

This paper builds that screening. Starting from a 31-case spreadsheet model (seven LIB chemistries by four routes, plus dedicated lead-acid, NiMH and alkaline routes), we (i) verify the arithmetic and trace its data to sources, (ii) port the model to open Python code with unit tests, (iii) draw detailed mass-balance flowsheets for each route, and (iv) test whether the ranking of chemistries and routes survives removing structural confounds, in particular assumed feedstock volumes, feedstock prices and the cobalt benchmark. The research questions are:

1. Which chemistry is most profitable to recycle under the model's base assumptions, and by how much?
2. Which route is optimal for each chemistry, and how robust is that choice?
3. Which assumptions (supply volume, feed price, commodity prices, black-mass payables, scale) change the answer?

## 2. Methodology

### 2.1 System boundary and functional unit

The functional unit is **1 tonne of spent battery received at the plant gate** (feed). Economics are in USD per tonne of gross feed; annual quantities are per-tonne results multiplied by throughput. The boundary runs from received feed to saleable products (Section 2.3) and includes inbound freight, packaging, pre-treatment, route-specific processing, waste handling, labour, fixed operating cost and annualised capital. Outbound logistics are included. Downstream refining beyond the stated product specification is outside the boundary, as are environmental credits, subsidies and carbon pricing. Figure 1 shows the calculation sequence.

![Sequential flowsheet of the methodology (generated by `src/brp/flowsheets.py`).](../figures/fig01_methodology_flowsheet.png)

### 2.2 Cases

Seven LIB cathode chemistries (LCO, NMC111, NMC622, NMC811, NCA, LFP, LMO) are each evaluated through four routes: hydrometallurgy (Hydro), pyrometallurgy with refining (Pyro), direct regeneration (Direct) and mechanical processing to black mass (Black mass). Three non-LIB streams use one dedicated route each: lead-acid with lead smelting, NiMH with NiMH hydrometallurgy, and alkaline with alkaline hydrometallurgy. This gives 28 + 3 = 31 chemistry-route cases.

### 2.3 Mass balance

For each chemistry the feed is described by mass fractions of cathode active material, graphite, copper, aluminium, steel, lead, zinc, plastics and other components (Table S1, `data/feedstock.csv`). Contained metals are computed from the cathode formula unit and molar masses (LCO, NMC and NCA from their layered-oxide formula units; LFP 157.755 g/mol; LMO 180.812 g/mol; FePO4 150.815 g/mol):

$$m_{j}^{\mathrm{cont}} = 1000\, w_{\mathrm{cath}}\, \frac{n_j M_j}{M_{\mathrm{cath}}}\quad [\mathrm{kg\;t^{-1}}],\qquad j\in\{\mathrm{Li,Ni,Co,Mn}\}$$

Each route has a yield $y_{j,r}$ for every product (Table S2, `data/routes.csv`). Product output is

$$q_{j,r} = m_j^{\mathrm{cont}}\, y_{j,r},\qquad q_{\mathrm{Li_2CO_3}} = 5.3235\, m_{\mathrm{Li}}^{\mathrm{cont}}\, y_{\mathrm{Li},r}$$

and for Cu, Al, steel, graphite, plastics, Pb and Zn $q = 1000\,w\,y$. Direct regeneration outputs recycled cathode, $q_{\mathrm{CAM}} = 1000\,w_{\mathrm{cath}}\,y_{\mathrm{CAM}}$. The mechanical route sells black mass of mass $1000\,(w_{\mathrm{cath}}\,y_{\mathrm{Li}} + w_{\mathrm{gr}}\,y_{\mathrm{gr}})$ and no elemental products. The unrecovered mass is $1000$ minus the sum of recovered streams. Detailed per-route flowsheets (Figures S1-S8 below, Sankey diagrams; all 31 cases in `figures/sankey/`, block flowsheets in `figures/flowsheets/`) show these quantities, together with the route's unit operations and cost items, for every case. *Limitation:* the workbook stores overall yields per product, not stage-by-stage splits; intermediate stream masses inside a route (for example slag or leach residue) are therefore not independently modelled and are shown as a single "unrecovered / losses" stream.

### 2.4 Revenue

Revenue is quantity times benchmark price times a realisation factor (Table S3, `data/prices.csv`). Benchmark prices are Li2CO3 9.0, Ni 15.0, Co 30.0 and Mn 1.5 USD/kg, plus Cu, Al, steel, Pb, Zn, graphite and cathode (CAM) prices; realisation factors range from 0.45 (aluminium) to 0.95 (lead). Black-mass revenue applies **payables** to contained-metal value: Li 35%, Ni 70%, Co 70%, Mn 0 and graphite 0.

### 2.5 Economics

Per tonne of feed, variable cost is the sum of feed price, inbound freight (distance times 0.35 USD/t-km), packaging (130 USD/t), outbound logistics (90 USD/t), pre-treatment, reagents, energy, waste and labour. Fixed operating cost and capital are scaled from a reference capacity $C_{\mathrm{ref}}$ = 10,000 t/y by a power law with exponent 0.65 and divided by actual throughput $D = \min(\text{accessible supply},\; C\,u)$, with nameplate $C$ = 10,000 t/y and utilisation $u$ = 0.85:

$$c_{\mathrm{fix}} = \frac{F_r\,(C/C_{\mathrm{ref}})^{0.65}}{D},\qquad c_{\mathrm{cap}} = \frac{K_r\,(C/C_{\mathrm{ref}})^{0.65}\,\mathrm{CRF}}{D},\qquad \mathrm{CRF}=\frac{i(1+i)^N}{(1+i)^N-1}$$

with discount rate $i$ = 10% and life $N$ = 15 years. Direct regeneration additionally pays a lithium makeup of 0.5% of cathode mass as Li2CO3. Margin is revenue minus total cost; annual net is margin times $D$; break-even feed price is revenue minus all non-feed costs.

### 2.6 Multi-criteria score

A weighted score (0-100) combines six factors with weights availability 0.20, recovery and value 0.20, processing cost 0.20, raw-material purchase 0.15, logistics 0.10 and downstream market 0.15. Cost factors are min-max normalised across all 31 cases, so scores are relative to the case set.

### 2.7 Stress tests

The workbook's ten scenarios (commodity prices ±30%, CAM qualification discount, feedstock bidding pressure, logistics shock, process overrun, feed shortage, combined downside, improved collection) and the scale table at 2, 10, 30 and 50 kt/y are reproduced. We add four audit analyses: (B) **equal supply**: accessible supply set to 10,000 t/y for every chemistry; (C) **cobalt price**: 46.3 USD/kg, the 2025 US spot cathode average of 21 USD/lb [USGS 2026]; (D) B and C together; (E) **free feed**: feed price set to zero at equal supply, which gives the break-even feed price for each case; and a Li2CO3-by-Co price grid for LCO, NMC811 and LFP with hydro and black-mass routes.

### 2.8 Verification and software

The workbook (13 sheets) was recomputed in Python (`src/brp/model.py`) and compared cell by cell with the workbook's cached values for the mass balance, revenue, economics, decision factors, sensitivity, scale table and break-even Li2CO3; the maximum absolute difference was about 5e-12 across all 31 cases (`scripts/verify_against_workbook.py`). Unit tests are in `tests/`. Reference and price checks against sources are in `AUDIT.md`. All figures are generated by `scripts/run_all.py`.

## 3. Results (from the model; to be refined)

### 3.1 Base case

Only five of 31 cases earn a positive margin, all of them black-mass sales: NMC811 (+650 USD/t, 4.2 M USD/y), LCO (+545), NMC622 (+498), NCA (+262) and LFP (+216) (Figure 2). No hydrometallurgical, pyrometallurgical or direct-regeneration case is profitable in the base case. Hydro is closest for NMC811 (-58 USD/t) and LCO (-325); LFP direct regeneration is the least negative direct case (-253). LMO is the worst chemistry on every route (-2,853 to -10,546 USD/t). Cost stacks (Figure 4) show that feed purchase, fixed operating cost and capital annuity dominate; revenue exceeds total cost for black-mass sales because the route has low processing cost and no refining.

### 3.2 The ranking depends on assumed supply, feed price and payables

At the workbook's assumed accessible volumes (LCO 3,500; NMC111 2,200; LMO 1,200 t/y, versus LFP 8,500), fixed cost and capital per tonne differ strongly between chemistries, so the base-case ranking mixes chemistry with an assumed market size. When supply is equalised (Scenario B, Figure 5), hydro becomes the best route for LCO (+1,289 versus +1,212 USD/t for black mass) and is profitable for NMC622, NMC811 and NCA; black mass remains best for the other chemistries; LMO is break-even on black mass only (-10 USD/t). Raising cobalt to the 2025 US average (Scenario D) lifts LCO hydro to +3,862 USD/t. LFP is unchanged by Scenario B because its supply is already 8,500 t/y, and remains marginal (+216 USD/t black mass, -855 hydro).

Feed price is the second driver. At equal supply and zero feed price (Scenario E, Figure 6), hydro break-even feed prices are 3,789 (LCO), 1,239 (NMC811), 1,265 (NMC622) and 1,478 USD/t (NCA); the corresponding black-mass values are 3,712, 1,744, 1,753 and 1,930 USD/t. For LFP they are -1,005 (hydro) and +66 (black mass) USD/t: LFP is only viable if the recycler is paid a gate fee. The price grid (Figure 10) shows LFP margins are nearly insensitive to Co because LFP contains none.

### 3.3 Scenario and scale effects

Combined downside scenarios put all black-mass cases below zero, while improved collection and process terms make several hydro cases profitable (Figure 7). Scale effects are large: capex and fixed opex scale with exponent 0.65, so margins rise with capacity when supply is available (Figure 8).

### 3.4 Multi-criteria score

The highest weighted score in the base case is lead-acid smelting (80.7), even though its margin is negative (-858 USD/t); LFP black mass ranks second (73.2) and NMC811 black mass fourth (67.8) (Figure 9). Because the cost factors are min-max normalised and weights favour availability and purchase price, the score is not a profitability ranking and should not be used on its own.

### 3.5 Uncertainty screening (Monte Carlo)

To test robustness, 1,000 random draws at equal supply varied Li2CO3 (6-24 USD/kg), Co (20-60), Ni (12-22), black-mass payables (Ni/Co 0.5-0.85, Li 0.2-0.5), feed price (±30%), accessible supply (4-10 kt/y) and process cost (×0.8-1.3). **These ranges are illustrative screening ranges, not sourced, and should be replaced by literature-based distributions.** Black mass has the highest chance of a positive margin for every chemistry (LCO 92%, NMC811 98%, NMC622 98%, NCA 99%, NMC111 88%, LFP 77%, LMO 36%) and is the most frequent best route for every chemistry except LCO, where hydro is best in 73% of draws (Figure 12, `results/monte_carlo_*.csv`). Hydro is positive in 84-93% of draws for LCO, NMC811, NMC622 and NCA, but only 1% for LFP. Pyro and direct regeneration are rarely best.

## 4. Discussion (outline)

- **Chemistry.** [Rank chemistries by contained-metal value (computable from `results/mass_balance.csv` and `data/prices.csv`) and compare with realised margin; NMC111 is poor in the base case because of its assumed feed price (1,300 USD/t) and small supply (2,200 t/y).]
- **Route.** The black-mass route wins mainly because it avoids refining cost and capital while capturing payables of 70% on Ni and Co; its advantage disappears if payables fall or if buyers discount mixed black mass. Hydro captures more value when the product is Co-rich (LCO) and supply is adequate. Pyro is never best; its low Li recovery and high energy cost are not offset by alloy revenue in this model.
- **Direct regeneration.** Its weak showing depends on the CAM price and realisation (for example NMC811 CAM 13 USD/kg at 0.8) and on assumed readiness cost; this is the least-constrained input set and needs data from pilot plants.
- **Policy and market.** [Link to export restrictions, tariffs, producer responsibility, collection, and production-scrap share.]
- **Limitations.** See Section 5.

## 5. Limitations and open data issues (found in the audit)

1. **Supply confound.** Fixed cost per tonne is divided by assumed accessible supply, which differs across chemistries by a factor of seven. Rankings in the base case therefore reflect volume assumptions as much as chemistry.
2. **Mass-closure inconsistency.** The black-mass route counts the whole cathode and graphite mass (compound mass) as recovered, whereas the other routes count only contained-metal and product mass. Recovery and unrecovered figures are not comparable across routes (Figure 11). The workbook's mass check tests only non-negativity.
3. **Cobalt price.** The workbook uses 30 USD/kg Co, below the 2025 US spot cathode average of about 46 USD/kg [USGS 2026], which understates Co-rich cases. Prices should be refreshed and run as ranges, since cobalt traded between roughly 17 and 27 USD/lb on the European standard-grade assessment during 2026 [Fastmarkets 2026].
4. **Feed prices** are assumed (LCO +2,500 to LFP -150 USD/t) and drive ranking; no source is given for them.
5. **Black-mass payables** (Li 35%, Ni/Co 70%) are plausible but volatile; they decide the black-mass advantage.
6. **Single-point cost and yield coefficients** (route yields, reagents, energy, capex) are screening assumptions without uncertainty ranges; a Monte Carlo or at least range-based analysis is needed before conclusions are published.
7. **No stage-level mass balance** for intermediate streams; reagent consumption and effluent masses are not modelled.
8. **Some workbook references could not be confirmed** (see `AUDIT.md`), including range numbers attributed to Ma et al. 2024 and Schlott et al. 2025.

## 6. Conclusions (to be written)

[Three to five sentences once the open issues in Section 5 are resolved.]

## References

Entries marked † were checked by search against the abstract or publisher record only; none of the full texts was reviewed for this draft.

- Call2Recycle Canada (2025). Annual collection results announcement.†
- CRU (2025). LFP battery recycling economics commentary.†
- Fastmarkets (2026). World Recycled Metals / battery black mass and cobalt market reports.†
- IEA (2024). *Recycling of Critical Minerals: Strategies to Scale Up Recycling and Urban Mining*. International Energy Agency, Paris.†
- IEA (2026). *Global EV Outlook 2026*. International Energy Agency, Paris.†
- Lander, L., et al. (2021). Financial viability of electric vehicle lithium-ion battery recycling. *iScience* 24(7):102787. doi:10.1016/j.isci.2021.102787 †
- Petzold, M., Büscher, D., Vrucak, D., Woeste, R., Hense, P., et al. (2026). A techno-economic evaluation of the hydrometallurgical recycling of mixed CAM black mass from spent LIB cells. [Journal, volume to be completed.]†
- Roy, J. J., et al. (2024). Direct recycling of Li-ion batteries: challenges and scale-up. *Carbon Energy* 6(6):e492. doi:10.1002/cey2.492 †
- Schlott, M., Gutsch, M., Leker, J. (2025). Economics of lithium-ion battery recycling. *Nature Reviews Clean Technology* 1(9):656-670. doi:10.1038/s44359-025-00095-5 †
- USGS (2026). *Mineral Commodity Summaries 2026*: Lithium; Cobalt; Lead.†
- Woeste, R., Drude, E.-S., Vrucak, D., Klöckner, K., Rombach, E., Letmathe, P., Friedrich, B. (2024). A techno-economic assessment of two recycling processes for black mass from end-of-life lithium-ion batteries. *Applied Energy* 361.†
- Zheng, P., Young, D., Yang, T., Xiao, Y., Li, Z. (2023). Powering battery sustainability: a review of recent progress and evolving challenges in recycling lithium-ion batteries. *Front. Sustain. Resour. Manag.* 2:1127001. doi:10.3389/fsrma.2023.1127001 †

## Supplementary figures: Sankey mass balances (basis 1,000 kg feed)

![Figure S1. NMC811, hydrometallurgy.](../figures/sankey/sankey_NMC811_Hydro.png)

![Figure S2. NMC811, pyrometallurgy with refining.](../figures/sankey/sankey_NMC811_Pyro_plus_refining.png)

![Figure S3. NMC811, direct regeneration.](../figures/sankey/sankey_NMC811_Direct_regeneration.png)

![Figure S4. NMC811, mechanical / black mass.](../figures/sankey/sankey_NMC811_Mechanical__black_mass.png)

![Figure S5. LFP, hydrometallurgy.](../figures/sankey/sankey_LFP_Hydro.png)

![Figure S6. Lead-acid, lead smelting.](../figures/sankey/sankey_Lead-acid_Lead_smelting.png)

![Figure S7. NiMH, hydrometallurgy.](../figures/sankey/sankey_NiMH_NiMH_hydro.png)

![Figure S8. Alkaline, hydrometallurgy.](../figures/sankey/sankey_Alkaline_Alkaline_hydro.png)

## Main figures

![Figure 12. Monte Carlo screening at equal supply.](../figures/fig12_monte_carlo.png)

![Figure 2. Base-case margin by chemistry and route.](../figures/fig02_margin_heatmap.png)

![Figure 3. Annual net by case.](../figures/fig03_annual_net.png)

![Figure 4. Cost stack against revenue for all 31 cases.](../figures/fig04_cost_stack.png)

![Figure 5. Equal supply and updated cobalt price (Scenarios A, B, D). LFP is unchanged between A and B because its supply is already 8,500 t/y.](../figures/fig05_equal_supply.png)

![Figure 6. Break-even feed price at equal supply.](../figures/fig06_breakeven_feed.png)

![Figure 7. Scenario margins for cases within 400 USD/t of break-even.](../figures/fig07_sensitivity.png)

![Figure 8. Scale effect, hydro and black mass.](../figures/fig08_scale.png)

![Figure 9. Multi-criteria score.](../figures/fig09_mcda.png)

![Figure 10. Margin as a function of Li2CO3 and Co benchmark prices.](../figures/fig10_price_grid.png)

![Figure 11. Mass closure: black-mass route counts compound mass, others contained-metal mass.](../figures/fig11_mass_closure.png)
