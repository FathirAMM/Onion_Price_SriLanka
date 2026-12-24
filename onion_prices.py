"""Sri Lankan onion prices from the Central Bank's (CBSL) daily price reports.

Pipeline:  report PDF -> text -> parse_report_text() -> raw rows -> clean() -> app.
No Streamlit here, so the logic is easy to test.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Dict, List, Optional

import pandas as pd

PRICE_COLUMNS = ["Wholesale_Pettah", "Wholesale_Dambulla", "Retail_Pettah", "Retail_Dambulla"]

# The PDFs spell imported red onion as "lmp" (lower-case L), so accept both.
ONION_TYPES = {
    "Red Onion (Local)": "Red Onion (Local)",
    "Red Onion (lmp)": "Red Onion (Imp)",
    "Red Onion (Imp)": "Red Onion (Imp)",
    "Big Onion (Local)": "Big Onion (Local)",
    "Big Onion (Imp)": "Big Onion (Imp)",
    "Big Onion (lmp)": "Big Onion (Imp)",
}

# Each row has 8 numbers: for each market, the previous day's price then today's.
_ROW = re.compile(
    r"(?P<type>(?:Red|Big) Onion \((?:Local|[lI]mp)\))\s+Rs\./kg"
    + r"".join(rf"\s+(?P<p{i}>\S+)" for i in range(1, 9))
)


def _number(value: str) -> Optional[float]:
    try:
        return float(value.replace(",", ""))
    except (ValueError, AttributeError):
        return None  # 'n.a.' and similar


def parse_report_text(text: str, report_date) -> List[Dict]:
    """Find every onion row in a report's text. Uses today's price for each market.

    The old notebook matched rows without remembering which onion each match was,
    then assumed they came in a fixed order. If one row was missing from a report,
    every later row got the wrong label.
    """
    rows = []
    for m in _ROW.finditer(text or ""):
        name = ONION_TYPES.get(m.group("type"), m.group("type"))
        rows.append({
            "Date": pd.Timestamp(report_date).normalize(),
            "Onion Type": name,
            "Wholesale_Pettah": _number(m.group("p2")),
            "Wholesale_Dambulla": _number(m.group("p4")),
            "Retail_Pettah": _number(m.group("p6")),
            "Retail_Dambulla": _number(m.group("p8")),
        })
    return rows


def report_urls(day: date) -> List[str]:
    """CBSL has used two file names over time; try both."""
    stamp = day.strftime("%Y%m%d")
    base = "https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/statistics/pricerpt"
    return [f"{base}/price_report_{stamp}_e.pdf", f"{base}/price_report_{stamp}.pdf"]


def fetch_report_text(url: str, timeout: int = 30) -> Optional[str]:
    """Download a report and return its text, or None if it isn't there."""
    import fitz  # PyMuPDF
    import requests

    response = requests.get(url, timeout=timeout)
    if response.status_code != 200 or not response.content.startswith(b"%PDF"):
        return None
    with fitz.open(stream=response.content, filetype="pdf") as doc:  # no temp file needed
        return "".join(page.get_text() for page in doc)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Numeric prices, unified onion names, one row per day and type, gaps filled per type."""
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"], format="mixed")
    df["Onion Type"] = df["Onion Type"].map(lambda t: ONION_TYPES.get(t, t))
    for col in PRICE_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = (df.drop_duplicates(["Date", "Onion Type"], keep="last")
            .sort_values(["Onion Type", "Date"])
            .reset_index(drop=True))
    df[PRICE_COLUMNS] = df.groupby("Onion Type")[PRICE_COLUMNS].transform(lambda s: s.ffill().bfill())
    return df[["Date", "Onion Type"] + PRICE_COLUMNS]


def monthly_average(df: pd.DataFrame, column: str) -> pd.DataFrame:
    # 'ME' = month end. The old 'M' alias raises an error on pandas 3.
    return df.resample("ME", on="Date")[column].mean().reset_index()


def change_over(df: pd.DataFrame, column: str, days: int) -> Optional[float]:
    """Percent change of the latest price versus the closest day at least `days` earlier."""
    if df.empty:
        return None
    df = df.sort_values("Date")
    latest = df.iloc[-1]
    earlier = df[df["Date"] <= latest["Date"] - pd.Timedelta(days=days)]
    if earlier.empty or not earlier.iloc[-1][column]:
        return None
    return float((latest[column] - earlier.iloc[-1][column]) / earlier.iloc[-1][column] * 100)
