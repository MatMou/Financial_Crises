"""Data access for the course.

Every loader downloads its source once, stores the raw file in ``data/cache/``
and reads from the cache afterwards. The cache is not committed to the
repository: several providers do not allow redistribution, and the executed
notebooks already contain their outputs. Curated tables written for the course
(crisis chronologies, event timelines) live in ``data/events/`` and are committed.

Sources and licences are documented in ``appendix/data.md``.
"""

from __future__ import annotations

import io
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_END = "2026-12-11"  # last date kept in every time series, so that re-runs use the same sample
CACHE = ROOT / "data" / "cache"
EVENTS = ROOT / "data" / "events"

URLS = {
    "jst": "https://www.macrohistory.net/app/download/9834512469/JSTdatasetR6.xlsx",
    "rr": ("https://www.hbs.edu/behavioral-finance-and-financial-stability/Documents/"
           "ChartData/MapCharts/20160923_global_crisis_data.xlsx"),
    "fred": "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}",
    "bis": "https://stats.bis.org/api/v1/data/BIS,{flow},{version}/{key}?format=csv",
    "ecb": "https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata",
    "french": "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{}_CSV.zip",
    "shiller": ("https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/"
                "downloads/ie_data.xls"),
    "gpr": "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls",
}


# ---------------------------------------------------------------------------
# Download and cache
# ---------------------------------------------------------------------------

def _fetch(url: str, path: Path, max_age_days: float | None = None, retries: int = 3) -> Path:
    """Download ``url`` to ``path`` unless a cached copy exists (and is recent enough)."""
    if path.exists() and path.stat().st_size > 0:
        age = (time.time() - path.stat().st_mtime) / 86400
        if max_age_days is None or age < max_age_days:
            return path
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "python-urllib/3 (crisislab course materials)"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                path.write_bytes(r.read())
            return path
        except urllib.error.HTTPError as e:  # a missing series will not appear on retry
            if e.code in (400, 404) or attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
        except Exception:  # other network errors: retry, then re-raise
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    return path


# ---------------------------------------------------------------------------
# Crisis chronologies
# ---------------------------------------------------------------------------

def laeven_valencia() -> pd.DataFrame:
    """Systemic banking crises, 1970-2025, from Laeven and Valencia (2026), Table A1.

    Columns: country, start, end, ongoing, truncated, borderline, output_loss
    (percent of trend GDP over [T, T+3]), fiscal_cost (percent of GDP),
    peak_liquidity (percent), peak_npl (percent of loans).
    """
    return pd.read_csv(EVENTS / "laeven_valencia_2026.csv")


def reinhart_rogoff() -> pd.DataFrame:
    """Reinhart-Rogoff crisis indicators by country and year, 1800-2016 (70 countries).

    Returns a tidy panel with binary indicators: banking (filled with the
    systemic indicator where blank), systemic, currency,
    inflation, stock_crash (where available), domestic_default, external_default,
    plus independence and gold_standard flags.
    """
    path = _fetch(URLS["rr"], CACHE / "rr_global_crisis.xlsx")
    raw = pd.read_excel(path, header=0)
    cols = {c: str(c).strip() for c in raw.columns}
    raw = raw.rename(columns=cols)
    pick = {
        "CC3": "iso3", "Country": "country", "Year": "year",
        "Banking Crisis": "banking", "Systemic Crisis": "systemic",
        "Gold Standard": "gold_standard", "Domestic_Debt_In_Default": "domestic_default",
        "Independence": "independence", "Currency Crises": "currency",
        "Inflation Crises": "inflation_crisis",
    }
    ext = [c for c in raw.columns if c.startswith("SOVEREIGN EXTERNAL DEBT 1")][0]
    infl = [c for c in raw.columns if c.startswith("Inflation, Annual")][0]
    df = raw[list(pick) + [ext, infl]].rename(columns={**pick, ext: "external_default", infl: "inflation"})
    df = df[pd.to_numeric(df["year"], errors="coerce").notna()].copy()
    df["year"] = df["year"].astype(int)
    for c in ["banking", "systemic", "gold_standard", "domestic_default", "independence",
              "currency", "inflation_crisis", "external_default"]:
        # Codes are 0/1; a handful of cells carry other values (e.g. 2 for a
        # second episode, or text). Anything positive counts as a crisis year.
        v = pd.to_numeric(df[c], errors="coerce")
        df[c] = (v > 0).astype(float).where(v.notna())
    df["inflation"] = pd.to_numeric(df["inflation"], errors="coerce")
    # The banking indicator is blank for every country in 2015-2016 and for a
    # few country-years before (Ireland 2007-2014 among them), while the
    # systemic-crisis indicator is coded. Fill the gaps with the systemic code.
    df["banking"] = df["banking"].fillna(df["systemic"])
    return df.reset_index(drop=True)


def jst() -> pd.DataFrame:
    """Jorda-Schularick-Taylor Macrohistory Database, release 6 (18 economies, 1870-2020).

    The file is distributed in Stata format. Licence: CC BY-NC-SA 4.0; cite
    Jorda, Schularick and Taylor (2017).
    """
    path = _fetch(URLS["jst"], CACHE / "jst_R6.dta")
    df = pd.read_stata(path)
    df["country"] = df["country"].astype(str)
    df["iso"] = df["iso"].astype(str)
    return df


# ---------------------------------------------------------------------------
# Time series providers
# ---------------------------------------------------------------------------

def fred(series: str | list[str], start: str | None = None, max_age_days: float = 30) -> pd.DataFrame:
    """One or several FRED series as a DataFrame indexed by date.

    Missing observations (coded '.') become NaN. Cached files older than
    ``max_age_days`` are refreshed.
    """
    ids = [series] if isinstance(series, str) else list(series)
    out = []
    for s in ids:
        path = _fetch(URLS["fred"].format(s), CACHE / "fred" / f"{s}.csv", max_age_days)
        d = pd.read_csv(path, na_values=".")
        d.columns = ["date", s]
        d["date"] = pd.to_datetime(d["date"])
        out.append(d.set_index("date"))
    df = pd.concat(out, axis=1).sort_index().loc[:SNAPSHOT_END]
    if start is not None:
        df = df.loc[start:]
    return df


def bis(flow: str, key: str, version: str = "1.0", max_age_days: float = 30) -> pd.Series:
    """A single BIS statistics series, e.g. ``bis('WS_CREDIT_GAP', 'Q.US.P.A.C')``.

    Quarterly periods such as '2007-Q3' are converted to quarter-end timestamps.
    """
    url = URLS["bis"].format(flow=flow, version=version, key=key)
    path = _fetch(url, CACHE / "bis" / f"{flow}_{key}.csv", max_age_days)
    d = pd.read_csv(path)
    p = d["TIME_PERIOD"].astype(str)
    if p.str.contains("-Q").any():
        idx = pd.PeriodIndex(p.str.replace("-Q", "Q"), freq="Q").to_timestamp(how="end").normalize()
    else:
        idx = pd.to_datetime(p)
    s = pd.Series(pd.to_numeric(d["OBS_VALUE"], errors="coerce").values, index=idx, name=key).sort_index()
    return s.loc[:SNAPSHOT_END]


def bis_credit_gap(countries: str | list[str]) -> pd.DataFrame:
    """BIS credit-to-GDP ratio, trend and gap (percentage points) for one or more countries.

    Total credit to the private non-financial sector, all lenders, as published
    in the BIS credit-to-GDP gap statistics. Columns are a MultiIndex
    (country, {'ratio', 'trend', 'gap'}).
    """
    ids = [countries] if isinstance(countries, str) else list(countries)
    parts = {}
    for c in ids:
        parts[(c, "ratio")] = bis("WS_CREDIT_GAP", f"Q.{c}.P.A.A")
        parts[(c, "trend")] = bis("WS_CREDIT_GAP", f"Q.{c}.P.A.B")
        parts[(c, "gap")] = bis("WS_CREDIT_GAP", f"Q.{c}.P.A.C")
    df = pd.concat(parts, axis=1)
    df.columns = pd.MultiIndex.from_tuples(df.columns)
    return df


def bis_property_prices(country: str) -> pd.Series:
    """BIS selected residential property prices, real, index 2010 = 100."""
    return bis("WS_SPP", f"Q.{country}.R.628").rename(country)


def ecb(flow: str, key: str, max_age_days: float = 30) -> pd.Series:
    """A single series from the ECB Data Portal (CSV interface)."""
    url = URLS["ecb"].format(flow=flow, key=key)
    path = _fetch(url, CACHE / "ecb" / f"{flow}_{key}.csv", max_age_days)
    d = pd.read_csv(path)
    idx = pd.to_datetime(d["TIME_PERIOD"].astype(str))
    s = pd.Series(pd.to_numeric(d["OBS_VALUE"], errors="coerce").values, index=idx, name=key).sort_index()
    return s.loc[:SNAPSHOT_END]


def french(name: str = "49_Industry_Portfolios_daily", table: int = 0) -> pd.DataFrame:
    """A table from the Kenneth French data library, returns in percent.

    ``table`` selects the block within the CSV (0 = value-weighted returns for
    the industry files). Dates are parsed from YYYYMMDD or YYYYMM codes.
    """
    path = _fetch(URLS["french"].format(name), CACHE / "french" / f"{name}.zip")
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    lines = text.splitlines()
    starts = [i for i, l in enumerate(lines) if l.strip().startswith(",") and i + 1 < len(lines)
              and lines[i + 1].split(",")[0].strip().isdigit()]
    i0 = starts[table]
    block = [lines[i0]]
    for l in lines[i0 + 1:]:
        if not l.strip() or not l.split(",")[0].strip().isdigit():
            break
        block.append(l)
    df = pd.read_csv(io.StringIO("\n".join(block)), index_col=0)
    df.columns = [c.strip() for c in df.columns]
    idx = df.index.astype(str).str.strip()
    fmt = "%Y%m%d" if idx.str.len().max() == 8 else "%Y%m"
    df.index = pd.to_datetime(idx, format=fmt)
    df = df.apply(pd.to_numeric, errors="coerce").replace([-99.99, -999], np.nan)
    return df.loc[:SNAPSHOT_END]


def french_factors_daily() -> pd.DataFrame:
    """Fama-French three factors, daily, in percent (Mkt-RF, SMB, HML, RF)."""
    return french("F-F_Research_Data_Factors_daily")


def shiller() -> pd.DataFrame:
    """Robert Shiller's monthly U.S. stock market data (S&P composite, CAPE, rates), 1871 onward."""
    path = _fetch(URLS["shiller"], CACHE / "shiller_ie_data.xls", max_age_days=90)
    raw = pd.read_excel(path, sheet_name="Data", header=7)
    raw = raw[pd.to_numeric(raw["Date"], errors="coerce").notna()].copy()
    d = raw["Date"].astype(float)
    year = np.floor(d).astype(int)
    # Dates are coded as YYYY.MM, where .1 means October (two-digit month).
    month = np.rint((d - year) * 100).astype(int).clip(1, 12)
    raw.index = pd.to_datetime(dict(year=year, month=month, day=1))
    keep = {"P": "price", "D": "dividend", "E": "earnings", "CPI": "cpi", "Rate GS10": "gs10",
            "CAPE": "cape"}
    out = raw[[c for c in keep if c in raw.columns]].rename(columns=keep)
    return out.apply(pd.to_numeric, errors="coerce")


def gpr() -> pd.DataFrame:
    """Caldara-Iacoviello geopolitical risk indices, monthly."""
    path = _fetch(URLS["gpr"], CACHE / "gpr.xls", max_age_days=90)
    df = pd.read_excel(path)
    df["month"] = pd.to_datetime(df["month"])
    return df.set_index("month").loc[:SNAPSHOT_END]


# ---------------------------------------------------------------------------
# Curated course tables
# ---------------------------------------------------------------------------

def events(name: str) -> pd.DataFrame:
    """A curated event table from ``data/events/`` (dates parsed where a 'date' column exists)."""
    df = pd.read_csv(EVENTS / f"{name}.csv")
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df
