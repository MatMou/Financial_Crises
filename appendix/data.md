---
title: "Appendix B. Data sources and known limitations"
---

## Sources

Every dataset is downloaded from its provider at first use by `crisislab.data` and cached in `data/cache/`, which is not part of the repository. Two small tables written for the course are committed in `data/events/`.

| Data | Provider and access | Used in | Licence and redistribution |
|---|---|---|---|
| Systemic banking crises 1970-2025 (dates, output losses, fiscal costs, liquidity support, NPLs) | {cite:t}`LaevenValencia2026`, Table A1, parsed from the IMF working paper by `scripts/build_data.py` | 1, 7, 13, 17 | Committed as `data/events/laeven_valencia_2026.csv` with attribution to the IMF working paper |
| Crisis indicators by country and year, 1800-2016 (banking, currency, inflation, sovereign default, gold standard) | Reinhart and Rogoff global crises data, Harvard Business School Behavioral Finance and Financial Stability project | 1, 4, 6, 16 | Downloaded at first use; cite {cite:t}`ReinhartRogoff2009` |
| Jordà-Schularick-Taylor Macrohistory Database, release 6 (18 economies, 1870-2020) | macrohistory.net (Stata file) | 1, 3, 5, 8, 9, 12, 15, 16, 18, project | CC BY-NC-SA 4.0; cite {cite:t}`JordaSchularickTaylor2017` |
| Credit-to-GDP ratios, trends and gaps; residential property prices | Bank for International Settlements statistics API | 1, 7, 15, 17, 18 | Free use with attribution to the BIS |
| U.S. macroeconomic and financial time series, NBER Macrohistory series, OECD interest and exchange rates, Coinbase crypto prices | FRED, Federal Reserve Bank of St. Louis | most sessions | Mostly public domain; some series are copyrighted by their sources (for example Moody's, ICE) and are used only for the published figures |
| Industry and factor returns (daily) | Kenneth R. French data library | 10, 11, 14, 16 | Free use with attribution |
| U.S. stock market data since 1871 (prices, dividends, earnings, CAPE) | Robert Shiller's online data | 2, 8 | Free use with attribution |
| Euro-area TARGET2 balances | ECB Data Portal | 12 | Free use with attribution to the ECB |
| Geopolitical risk index | {cite:t}`CaldaraIacoviello2022` | 15 | Free use with attribution |
| Timeline of the 2007-2009 crisis | Compiled for the course from the FCIC report and central bank press releases (sources in the file) | 10 | Committed as `data/events/gfc_timeline.csv` |

## Snapshot

All time series are truncated at `SNAPSHOT_END = 2026-12-11` in `crisislab/data.py`, and the published notebooks were executed with data downloaded on 13 December 2026. Providers revise their data, sometimes substantially (credit and GDP series in particular), so a fresh download can change the last digits of some results and, occasionally, a date in an episode list. Cached FRED and BIS files are refreshed after 30 days; delete `data/cache/` to force a complete download.

## Known limitations and how the course handles them

**Laeven-Valencia table.** The table is parsed from the PDF of the working paper. The parser was checked against the paper's totals (164 episodes, including 13 borderline cases); in the PDF a country footnote "5/" marks borderline cases and an end-year footnote "5/" marks crises whose duration is truncated at five years, which is how the columns `borderline` and `truncated` are coded. The Vietnam 2022 row has a blank liquidity cell, which the parser handles explicitly.

**Reinhart-Rogoff file.** The banking-crisis indicator is blank for all countries in 2015-2016 and for a few earlier country-years (Ireland from 2007), while the systemic-crisis indicator is coded; `data.reinhart_rogoff()` fills the gaps with the systemic indicator. Country-years before independence are kept in the file and excluded in the analyses with the `independence` flag.

**JST database.** Credit variables refer to bank loans to the non-financial private sector, so credit intermediated through securitisation and non-banks is not captured, which matters for the United States before 2007 (Session 16). Greece is not covered. Some recent values for Ireland are distorted by multinational accounting.

**BIS credit gaps.** The one-sided HP filter in `crisislab.filters` reproduces the published BIS gaps to four decimals, which the unit tests verify. The annual-data version used with the JST database ($\lambda = 1{,}600$, eleven years of history) is an approximation to the quarterly BIS standard.

**Shiller data.** The version available from the public URL ends in September 2024.

**FRED.** The TED spread was discontinued in January 2022 with the end of U.S. dollar LIBOR. Several OECD series used for euro-area yields are monthly averages, which smooth daily movements such as those around 26 July 2012.

**Market data.** Bank and industry returns come from portfolio data rather than individual institutions, so the systemic-risk measures of Session 16 are computed for the banking sector as a whole.
