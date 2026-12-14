# Audit of Battery_Recycling_Profitability_Analysis.xlsx

## 1. Arithmetic
The Python port (`src/brp/model.py`) reproduces every cached value of the Mass balance, Revenue, Economics, Decision factors, Sensitivity, Scale & thresholds and break-even Li2CO3 sheets for all 31 cases (max absolute difference about 5e-12). `python scripts/verify_against_workbook.py <xlsx>` repeats this check. The workbook is arithmetically consistent.

## 2. Structural findings
| # | Finding | Effect | Evidence |
|---|---|---|---|
| 1 | Fixed OPEX and CAPEX are divided by assumed accessible supply, which differs by chemistry (1,200-8,500 t/y) | Base ranking mixes chemistry with market size; at equal supply hydro beats black mass for LCO and becomes profitable for NMC622/811/NCA | `results/audit_scenarios.csv`, Fig. 5 |
| 2 | Feed prices are assumed, no source (LCO +2,500 ... LFP -150 USD/t) | Break-even feed shows LFP needs a gate fee; NMC cases need feed below about 1,200-1,750 USD/t | Fig. 6 |
| 3 | "Recovered" mass counts whole cathode + graphite for black mass but only contained metal for other routes; "Mass check" tests only non-negativity | Recovery score and unrecovered mass biased towards black mass | `results/mass_closure.csv`, Fig. 11 |
| 4 | Co price 30 USD/kg vs USGS 2025 average about 46 USD/kg | Understates Co-rich cases | USGS MCS 2026 |
| 5 | Min-max normalisation makes weighted score relative to the case set; lead-acid ranks first (80.7) with margin -858 USD/t | Score is not a profitability ranking | `results/decision.csv` |
| 6 | Decision-factor min-max gives #DIV/0! if all feed prices are equal | Guarded in Python (returns 50) | model.py `inv()` |

## 3. Reference and data check
Status key: OK = confirmed against a source record seen during this audit (abstract or publisher page, not full text); PART = exists, the specific numbers could not be confirmed; NOT = not found or not opened.

| Ref | Item | Status | Note |
|---|---|---|---|
| E2 | Lander 2021, iScience 24(7):102787 | OK | -21.43 to +21.91 USD/kWh range matches the abstract |
| E3 | Ma et al. 2024 Nat. Commun. | PART | Paper exists; workbook's "11.01-22.99 USD/kWh NMC direct profit" not confirmed |
| E4 | Schlott, Gutsch, Leker 2025 NRCT | PART | Exists; cost range 1.64-22.4 USD/kg and route margin ranges not confirmed |
| E5 | IEA Global EV Outlook 2026 | OK | LFP >55% of EV batteries deployed in 2025; about 80% of non-China EV batteries nickel-based |
| E6/E15 | USGS MCS 2026 lithium | OK | Real annual-average carbonate price 2025 about 9,000 USD/t; workbook 9 USD/kg correct |
| E6 | USGS MCS 2026 cobalt | OK (price differs) | 2025 US spot cathode average about 21 USD/lb (46 USD/kg); workbook uses 30 |
| E7 | Call2Recycle Canada 2025 | OK | More than 8 million kg collected; covers all household batteries, not LIB-specific |
| E8 | BCI lead battery recycling rate | OK | About 98% (97.7%); study period 2020-2024, workbook says "data through 2025" |
| E9 | Nat. Commun. s41467-025-66957-5 | NOT | URL not confirmed; a ChemRxiv preprint with the matching title exists |
| E10 | Roy et al. 2024 Carbon Energy 6(6):e492 | OK | Direct recycling challenges and scale-up |
| E11 | s41467-025-61481-y | PART | Zhang et al. 2025 is a China study; the "0.98-1.05 USD/kg collection/transport" claim (PMC12276248) not confirmed |
| E12 | LCO Co mass fraction 60.2% | OK (arithmetic) | 58.933/97.87; the Frontiers paper itself not opened |
| E13 | Argonne 2026 second-life | NOT | Not found; related Stanford/Mannheim study partly supports |
| E14 | USGS lead | PART | 106 cents/lb = 2.34 USD/kg arithmetic correct; PDF not opened |
| E16 | PMC13657251 black-mass TEA | NOT | Not found |
| E1, E17 | EverBatt; IEA Recycling of Critical Minerals | NOT | Not opened (IEA report exists) |

## 4. Prices checked on 2026-12-14 (search only)
Chinese and Fastmarkets lithium carbonate pages exist but did not give a current figure in the snippets retrieved; no Dec 2026 Li2CO3 price is claimed here. Cobalt standard-grade (Rotterdam): 17.40-21.20 USD/lb on 13 Nov 2026, after a 2026 peak of 25.65-27.10 USD/lb on 29 June (Fastmarkets). Nickel was not checked.

## 5. Recommended fixes before publication
Replace assumed supply with a common basis or model supply explicitly; source feed prices; put Co, Ni, Li prices and payables on ranges; reconcile mass-closure bases; add stage-level mass balances; obtain full texts for E3, E4, E9, E11, E13, E16.
