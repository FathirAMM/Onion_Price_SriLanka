import unittest
from datetime import date

import pandas as pd

import onion_prices as op

SAMPLE = """
Item Unit Wholesale Pettah Wholesale Dambulla Retail Pettah Retail Dambulla
Red Onion (Local) Rs./kg 480.00 500.00 300.00 315.00 540.00 550.00 320.00 335.00
Big Onion (Local) Rs./kg 250.00 260.00 n.a. n.a. 300.00 310.00 270.00 280.00
Big Onion (Imp) Rs./kg 1,020.00 1,050.00 990.00 1,000.00 1,100.00 1,120.00 1,050.00 1,060.00
"""


class ParseTest(unittest.TestCase):
    def test_rows_keep_their_own_names(self):
        # 'Red Onion (lmp)' is missing here; the old code would have shifted the labels.
        rows = op.parse_report_text(SAMPLE, date(2024, 1, 5))
        self.assertEqual([r["Onion Type"] for r in rows],
                         ["Red Onion (Local)", "Big Onion (Local)", "Big Onion (Imp)"])

    def test_uses_todays_price_and_parses_numbers(self):
        rows = {r["Onion Type"]: r for r in op.parse_report_text(SAMPLE, date(2024, 1, 5))}
        self.assertEqual(rows["Red Onion (Local)"]["Wholesale_Pettah"], 500.0)
        self.assertEqual(rows["Big Onion (Imp)"]["Retail_Dambulla"], 1060.0)
        self.assertIsNone(rows["Big Onion (Local)"]["Wholesale_Dambulla"])

    def test_lmp_typo_is_normalised(self):
        rows = op.parse_report_text("Red Onion (lmp) Rs./kg 1 2 3 4 5 6 7 8", "2024-01-05")
        self.assertEqual(rows[0]["Onion Type"], "Red Onion (Imp)")

    def test_report_urls(self):
        urls = op.report_urls(date(2024, 1, 5))
        self.assertTrue(urls[0].endswith("price_report_20240105_e.pdf"))
        self.assertTrue(urls[1].endswith("price_report_20240105.pdf"))


class CleanTest(unittest.TestCase):
    def test_fill_within_each_type_only(self):
        raw = pd.DataFrame([
            ["2024-01-01", "Big Onion (Imp)", 100, 100, 100, 100],
            ["2024-01-02", "Big Onion (Imp)", None, 110, 110, 110],
            ["2024-01-01", "Red Onion (lmp)", None, 50, 50, 50],
            ["2024-01-02", "Red Onion (lmp)", 60, 60, 60, 60],
        ], columns=["Date", "Onion Type"] + op.PRICE_COLUMNS)
        out = op.clean(raw).set_index(["Onion Type", "Date"])
        self.assertEqual(out.loc[("Big Onion (Imp)", pd.Timestamp("2024-01-02")), "Wholesale_Pettah"], 100)
        self.assertEqual(out.loc[("Red Onion (Imp)", pd.Timestamp("2024-01-01")), "Wholesale_Pettah"], 60)

    def test_real_data_loads(self):
        df = op.clean(pd.read_csv("prices_data_filled.csv"))
        self.assertEqual(df["Onion Type"].nunique(), 4)
        self.assertFalse(df[op.PRICE_COLUMNS].isna().any().any())

    def test_monthly_average_and_change(self):
        df = pd.DataFrame({"Date": pd.date_range("2024-01-01", periods=60), "Retail_Pettah": range(100, 160)})
        monthly = op.monthly_average(df, "Retail_Pettah")
        self.assertEqual(len(monthly), 2)
        self.assertAlmostEqual(op.change_over(df, "Retail_Pettah", 30), (159 - 129) / 129 * 100)
        self.assertIsNone(op.change_over(df, "Retail_Pettah", 365))


if __name__ == "__main__":
    unittest.main()
