# Economic and Financial Crises: History, Theory and Evidence

A graduate course on the causes, dynamics, consequences and management of financial crises, from the speculative episodes of 1637 and 1720 to the bank runs of 2023. Each of the eighteen sessions is an executed Jupyter notebook that combines text, equations, figures built from public data and exercises with solutions.

**Website:** https://matmou.github.io/Financial-Crises/

## Contents

| Part | Sessions |
|---|---|
| I. Foundations | 1 What is a crisis and how do we count them; 2 Theories of fragility; 3 Macroeconomics of crises |
| II. Historical crises | 4 Early crises and the gold standard; 5 The Great Depression; 6 Bretton Woods, the debt crisis and the S&L crisis; 7 Currency crises of the 1990s; 8 The dot-com bubble |
| III. The GFC and the euro area | 9 Build-up; 10 Panic; 11 Policy response; 12 Euro-area crisis |
| IV. Recent crises and emerging risks | 13 From the pandemic to 2023; 14 Crypto-asset crises; 15 Emerging risks |
| V. Analytics, policy and synthesis | 16 Measuring and predicting crises; 17 Policy toolkit; 18 Synthesis and debates |

Appendices cover the assessment (including the Early Warning Indicator Project and its starter notebook), the data sources and their limitations, and the `crisislab` toolkit.

## Repository layout

```
crisislab/        Python toolkit (plain functions): data, filters, ews, lp, models, bubbles, systemic, plotting
src/              session sources (plain text with #%% cell markers)
sessions/         executed notebooks generated from src/ (committed with outputs)
project/          starter notebook for the Early Warning Indicator Project
data/events/      curated tables committed with the course (Laeven-Valencia 2026, GFC timeline)
data/cache/       downloaded data (not committed)
appendix/         assessment, data and toolkit appendices
scripts/          build_data.py, build_notebooks.py, make_bib.py
tests/            unit tests of the toolkit
references.bib    bibliography (journal entries generated from Crossref with verified DOIs)
myst.yml          site configuration (MyST / Jupyter Book 2)
```

## Reproducing the course

```bash
pip install -r requirements.txt
python scripts/build_data.py         # requires pdftotext (poppler-utils)
python scripts/build_notebooks.py    # downloads data at first use and executes all notebooks
pytest -q
npm install -g mystmd && myst build --html
```

All time series are truncated at 11 December 2026; the published notebooks were executed on 13 December 2026.

## Licence

Text: CC BY 4.0. Code: MIT (see `LICENSE`). Data belong to their providers; see `appendix/data.md`.
