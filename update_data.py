"""Download CBSL daily price reports and add new days to prices_data_filled.csv.

    python update_data.py                 # from the day after the last saved date until today
    python update_data.py --start 2024-01-01 --end 2024-03-31

Weekends and holidays have no report; those days are skipped.
"""

import argparse
import time
from datetime import date, timedelta

import pandas as pd

import onion_prices as op

DATA_FILE = "prices_data_filled.csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat, default=date.today())
    parser.add_argument("--pause", type=float, default=1.0, help="seconds between downloads")
    args = parser.parse_args()

    existing = pd.read_csv(DATA_FILE, parse_dates=["Date"])
    start = args.start or (existing["Date"].max().date() + timedelta(days=1))
    rows, day = [], start
    while day <= args.end:
        if day.weekday() < 5:
            for url in op.report_urls(day):
                text = op.fetch_report_text(url)
                if text:
                    found = op.parse_report_text(text, day)
                    rows.extend(found)
                    print(f"{day}: {len(found)} onion rows")
                    break
            else:
                print(f"{day}: no report")
            time.sleep(args.pause)
        day += timedelta(days=1)

    if not rows:
        print("Nothing new.")
        return
    combined = op.clean(pd.concat([existing, pd.DataFrame(rows)], ignore_index=True))
    combined.to_csv(DATA_FILE, index=False, date_format="%Y-%m-%d")
    print(f"Saved {len(combined)} rows to {DATA_FILE}")


if __name__ == "__main__":
    main()
