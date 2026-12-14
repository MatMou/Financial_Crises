---
title: "Economic and Financial Crises: History, Theory and Evidence"
subtitle: A graduate course with reproducible Python
---

Financial crises are rare in any one country and frequent in the world as a whole. Systemic banking crises began in more than 160 episodes between 1970 and 2025 {cite:p}`LaevenValencia2026`, and the costs of the median crisis amount to about a quarter of a year's output. This course studies why crises happen, how they unfold, what they cost and what can be done to prevent and manage them. It combines three approaches that are often taught separately: economic history, from the speculative episodes of 1637 and 1720 to the bank runs of 2023; theory, from Bagehot and Fisher to bank runs, global games, financial accelerators and currency-crisis models; and empirical analysis, using the main cross-country crisis chronologies and macro-financial data to test the regularities that the literature has proposed.

## How the course is organised

The course has eighteen sessions in five parts.

**Part I. Foundations** (Sessions 1-3) defines crises and the chronologies used to count them, develops the theories of financial fragility, and documents the macroeconomic consequences of crises with 150 years of data.

**Part II. Historical crises** (Sessions 4-8) covers the gold-standard era, the Great Depression, the Bretton Woods period with the debt crisis of the 1980s and the U.S. savings and loan crisis, the emerging-market crises of the 1990s, and the dot-com bubble.

**Part III. The global financial crisis and the euro area** (Sessions 9-12) analyses the build-up, the panic and the policy response of 2007-2009, and the euro-area crisis of 2010-2012.

**Part IV. Recent crises and emerging risks** (Sessions 13-15) covers the pandemic, the 2022 gilt crisis and the bank runs of 2023, crypto-asset crises, and the vulnerabilities that may produce the next crisis.

**Part V. Analytics, policy and synthesis** (Sessions 16-18) builds early-warning systems and systemic-risk measures, reviews the policy toolkit and closes with the main debates.

## How each session works

Each session is a Jupyter notebook that combines text, equations and code. The code downloads public data, reproduces the figures and tables, and implements the models discussed in the text. Every number quoted in a session's text is either computed in the notebook or cited to a source. Each session ends with exercises and worked solutions, which can be revealed on the website. The notebooks use a small Python package written for the course, `crisislab`, documented in the [toolkit appendix](appendix/toolkit.md); the [data appendix](appendix/data.md) lists every data source, its licence and its limitations.

## Prerequisites

The course is designed for advanced undergraduate and master's students in economics and finance. It assumes intermediate macroeconomics and introductory econometrics (linear regression, hypothesis testing, the logit model). Basic Python with `pandas` is helpful; the code is written to be read, and the exercises start with small modifications of the code in the text.

## Running the notebooks

```bash
git clone https://github.com/MatMou/Financial-Crises.git
cd Financial-Crises
pip install -r requirements.txt
python scripts/build_data.py          # builds the Laeven-Valencia table (needs pdftotext)
jupyter lab                           # open any notebook in sessions/
```

The published notebooks were executed with data downloaded on 13 December 2026. All time series are truncated at 11 December 2026 so that re-running the notebooks reproduces the published numbers, up to revisions by the data providers.

## Licence

The text is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and the code under the MIT licence. The data belong to their providers and are downloaded from them at first use (see the data appendix).
