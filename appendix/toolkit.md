---
title: "Appendix C. The crisislab toolkit"
---

`crisislab` is a small Python package written for the course. It contains plain functions grouped in eight modules; each function's docstring states the model or method it implements and its source. The unit tests in `tests/test_crisislab.py` check the functions against closed-form results, against other libraries and, for the credit gap, against the published BIS series.

```python
import crisislab as cl
from crisislab import data, filters, ews, lp, models, bubbles, systemic, plotting
```

## data

| Function | Returns |
|---|---|
| `laeven_valencia()` | Systemic banking crises 1970-2025, one row per episode |
| `reinhart_rogoff()` | Reinhart-Rogoff crisis indicators by country and year, 1800-2016 |
| `jst()` | JST Macrohistory Database, release 6 |
| `fred(series, start=None)` | One or several FRED series |
| `bis(flow, key)`, `bis_credit_gap(countries)`, `bis_property_prices(country)` | BIS statistics |
| `ecb(flow, key)` | ECB Data Portal series |
| `french(name)`, `french_factors_daily()` | Kenneth French data library tables |
| `shiller()`, `gpr()` | Shiller stock market data; geopolitical risk index |
| `events(name)` | Curated tables in `data/events/` |

## filters

| Function | Purpose |
|---|---|
| `hp_filter(x, lam)` | Two-sided Hodrick-Prescott trend |
| `one_sided_hp(x, lam=400000, min_obs=41)` | Real-time trend: end point of the HP filter on data up to each date |
| `credit_gap(ratio, lam, min_obs)` | Ratio, trend and gap; reproduces the BIS gaps |
| `basel_ccyb(gap, low=2, high=10, max_buffer=2.5)` | Basel III countercyclical buffer guide |

## ews

| Function | Purpose |
|---|---|
| `crisis_starts(flag)` | First year of each run of crisis years |
| `ews_target(df, start_col, unit, time, horizon, drop_after)` | Pre-crisis target with exclusion of crisis and post-crisis years |
| `signal_table(indicator, target, threshold)` | Confusion matrix, hit and false-alarm rates, noise-to-signal ratio |
| `usefulness(table, mu)` | Relative usefulness of {cite:t}`AlessiDetken2011` |
| `roc_curve(score, target)`, `auroc(score, target)` | ROC curve; AUROC with DeLong standard error |
| `auroc_compare(a, b, target)` | DeLong test of equal AUROC |
| `logit(df, formula, cluster)` | Logit with clustered standard errors |
| `recursive_forecasts(df, formula, time, first_forecast, gap)` | Expanding-window out-of-sample probabilities |

## lp

| Function | Purpose |
|---|---|
| `annual_peaks(x)` | Business-cycle peaks in annual data |
| `classify_recessions(df, unit, time, peak_col, crisis_start_col, window)` | Normal or financial recession |
| `event_paths(df, unit, time, var, event_col, horizons)` | Cumulative change after each event |
| `local_projections(df, y, shock, unit, time, horizons, controls)` | Panel local projections with clustered errors |

## models

| Function | Model |
|---|---|
| `dd_contract`, `dd_patient_payoff`, `dd_run_threshold` | {cite:t}`DiamondDybvig1983` with CRRA utility |
| `global_game_threshold(lam, mu, alpha, beta)` | Debt-rollover global game {cite:p}`MorrisShin2003` |
| `flood_garber(R0, mu, alpha, beta, S_bar)` | Speculative attack timing {cite:p}`FloodGarber1984` |
| `debt_path`, `stabilizing_primary_balance` | Public debt dynamics |
| `eisenberg_noe(L, e)` | Interbank clearing payments {cite:p}`EisenbergNoe2001` |
| `vasicek_pool_loss`, `tranche_loss`, `tranche_stats` | Large-pool one-factor credit model and tranches {cite:p}`Vasicek2002` |
| `stablecoin_spiral(...)` | Stylised algorithmic-stablecoin run |

## bubbles

| Function | Purpose |
|---|---|
| `bsadf(y, r0, k)` | Backward sup ADF sequence {cite:p}`PhillipsShiYu2015` |
| `gsadf(y, r0, k)` | Generalised sup ADF statistic |
| `critical_values(n, r0, k, reps)` | Monte Carlo critical values |
| `episodes(flag, min_length)` | Start and end dates of flagged episodes |

## systemic

| Function | Purpose |
|---|---|
| `mes`, `rolling_mes` | Marginal expected shortfall |
| `lrmes_from_mes`, `srisk` | Long-run MES and SRISK {cite:p}`BrownleesEngle2017` |
| `delta_covar` | Unconditional Delta-CoVaR {cite:p}`AdrianBrunnermeier2016` |

## plotting

`set_style()` applies the course style (a fixed colour order, thin lines, a recessive grid, a single y-axis per chart); `shade`, `mark_events`, `label_lines` and `source_note` add crisis shading, event markers, direct line labels and source lines.

## Rebuilding the course

```bash
python scripts/build_data.py           # Laeven-Valencia table from the IMF PDF
python scripts/build_notebooks.py      # convert src/*.nb and execute into sessions/ and project/
python scripts/make_bib.py             # regenerate references.bib from Crossref (DOIs verified)
pytest -q                              # unit tests
myst build --html                      # build the website
```

Session sources live in `src/` as plain text with `#%% md` and `#%% code` cell markers, which keeps them readable in version control; the executed notebooks in `sessions/` are generated from them and committed with their outputs, so the website builds without downloading data.
