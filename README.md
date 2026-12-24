# 🧅 Onion Prices in Sri Lanka

Daily wholesale and retail onion prices in Sri Lanka (Pettah and Dambulla markets),
taken from the Central Bank of Sri Lanka's daily price reports, with an interactive
Streamlit dashboard.

**Data covered:** Jan 2021 to Dec 2023 in the repo. Run `update_data.py` to add newer days.

## The dashboard

- Pick an onion type (red or big, local or imported) and one or more markets
- Latest price, change versus one month and one year earlier, and the price range
- Daily line chart, monthly averages, all onion types side by side
- Data table with CSV download

```bash
git clone https://github.com/FathirAMM/Onion_Price_SriLanka.git
cd Onion_Price_SriLanka
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Updating the data

```bash
python update_data.py                              # from the last saved day until today
python update_data.py --start 2024-01-01 --end 2024-06-30
```

It downloads each weekday's report from cbsl.gov.lk, reads the onion rows, and merges
them into `prices_data_filled.csv`. Gaps (for example "n.a.") are filled from the
nearest day for the same onion type.

## Files

```
app.py                   Streamlit dashboard
onion_prices.py          Parsing, cleaning, monthly averages (tested)
update_data.py           Downloads new reports and updates the CSV
prices_data_filled.csv   Clean daily prices used by the app
prices_data.csv          Raw values from the first scrape
Onion.csv                Report links used by the first scrape
Onion.ipynb              Original exploration notebook
tests/                   Offline unit tests
```

## Run the tests

```bash
python -m unittest discover -s tests -v
```

Prices are in Sri Lankan rupees per kg, as published by CBSL.
