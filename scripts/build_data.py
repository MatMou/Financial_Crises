"""Build the curated data tables committed in data/events/.

1. laeven_valencia_2026.csv: Table A1 of Laeven and Valencia (2026),
   "Systemic Banking Crises Database: 1970-2025", IMF Working Paper 26/94,
   parsed from the PDF with pdftotext (poppler-utils).

Usage: python scripts/build_data.py
"""

import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from crisislab.data import CACHE, EVENTS, _fetch  # noqa: E402

LV_PDF = "https://www.imf.org/-/media/files/publications/wp/2026/english/wpiea2026094-source-pdf.pdf"

ROW = re.compile(
    r"^\s*(?P<country>[^\W\d_][^\W\d_ .,'()\-]*(?:[ .,'()\-]+[^\W\d_]+)*?)\s*(?P<bl>5/|6/)?\s*(?:4/)?\s+(?P<start>(19|20)\d\d)\s+"
    r"(?P<end>(19|20)\d\d|…|\.\.\.)\s*(?P<tr>5/)?\s+(?P<rest>.*)$"
)


def _num(tok: str):
    tok = tok.strip()
    if tok in {"…", "...", ""}:
        return None
    try:
        return float(tok)
    except ValueError:
        return None


def parse_laeven_valencia(txt: str) -> pd.DataFrame:
    lines = txt.splitlines()
    i0 = next(i for i, l in enumerate(lines) if "Table A1. Banking Crises Dates" in l)
    i1 = next(i for i, l in enumerate(lines) if "Table A2. Banking Crisis Policy Responses" in l)
    rows, pending = [], ""
    for line in lines[i0:i1]:
        s = line.rstrip()
        if not s.strip() or "INTERNATIONAL MONETARY FUND" in s or "IMF WORKING PAPERS" in s:
            pending = ""
            continue
        m = ROW.match((pending + " " + s.strip()) if pending else s)
        if m:
            rest = m.group("rest").split()
            vals = [_num(t) for t in rest][:4] + [None] * 4
            end = m.group("end")
            rows.append(dict(
                country=m.group("country").strip(),
                start=int(m.group("start")),
                end=int(end) if end.isdigit() else None,
                ongoing=not end.isdigit(),
                truncated=m.group("tr") is not None,
                borderline=m.group("bl") is not None,
                output_loss=vals[0], fiscal_cost=vals[1], peak_liquidity=vals[2], peak_npl=vals[3],
            ))
            pending = ""
        elif re.fullmatch(r"\s*[^\W\d_](?:[^\W\d_]|[' ])+\s*", s) and \
                not any(k in s for k in ("Country", "Start", "Output", "Fiscal", "Peak", "Table", "loss")):
            # First line of a country name that wraps onto the next line.
            pending = s.strip()
    df = pd.DataFrame(rows)
    # In the Vietnam 2022 row the liquidity cell is blank, so the NPL ratio is
    # read into the liquidity column; it is the only such row in the table.
    m = (df.country == "Vietnam") & (df.start == 2022)
    df.loc[m, "peak_npl"] = df.loc[m, "peak_liquidity"]
    df.loc[m, "peak_liquidity"] = None
    return df.sort_values(["country", "start"]).reset_index(drop=True)


def main():
    pdf = _fetch(LV_PDF, CACHE / "laeven_valencia_2026.pdf")
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    lv = parse_laeven_valencia(txt)
    EVENTS.mkdir(parents=True, exist_ok=True)
    lv.to_csv(EVENTS / "laeven_valencia_2026.csv", index=False)
    print(f"Laeven-Valencia: {len(lv)} episodes, {lv.country.nunique()} countries, "
          f"{int(lv.borderline.sum())} borderline, {int(lv.ongoing.sum())} ongoing")


if __name__ == "__main__":
    main()
