"""Sri Lanka Onion Price Explorer (Streamlit).

Run with:  streamlit run app.py
Data: Central Bank of Sri Lanka daily price reports (see update_data.py).
"""

import pandas as pd
import plotly.express as px
import streamlit as st

import onion_prices as op

st.set_page_config(page_title="Onion Prices in Sri Lanka", page_icon="🧅", layout="wide")

LABELS = {
    "Wholesale_Pettah": "Wholesale – Pettah",
    "Wholesale_Dambulla": "Wholesale – Dambulla",
    "Retail_Pettah": "Retail – Pettah",
    "Retail_Dambulla": "Retail – Dambulla",
}


@st.cache_data
def load() -> pd.DataFrame:
    return op.clean(pd.read_csv("prices_data_filled.csv"))


df = load()

st.title("🧅 Onion Prices in Sri Lanka")
st.caption(f"Rs. per kg · {df['Date'].min():%d %b %Y} to {df['Date'].max():%d %b %Y} · "
           "Source: Central Bank of Sri Lanka daily price reports")

with st.sidebar:
    st.header("Filters")
    onion = st.selectbox("Onion type", sorted(df["Onion Type"].unique()))
    markets = st.multiselect("Markets", op.PRICE_COLUMNS, default=["Wholesale_Pettah", "Retail_Pettah"],
                             format_func=LABELS.get)
    start, end = st.date_input("Date range", value=(df["Date"].min(), df["Date"].max()),
                               min_value=df["Date"].min(), max_value=df["Date"].max())

if not markets:
    st.warning("Pick at least one market.")
    st.stop()

view = df[(df["Onion Type"] == onion) & df["Date"].between(pd.Timestamp(start), pd.Timestamp(end))]
if view.empty:
    st.warning("No data in this range.")
    st.stop()

main = markets[0]
latest = view.sort_values("Date").iloc[-1]
c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Latest ({LABELS[main]})", f"Rs. {latest[main]:,.0f}")
for col, days, label in [(c2, 30, "vs 1 month earlier"), (c3, 365, "vs 1 year earlier")]:
    change = op.change_over(view, main, days)
    col.metric(label, "–" if change is None else f"{change:+.1f}%")
c4.metric("Range in period", f"Rs. {view[main].min():,.0f} – {view[main].max():,.0f}")

tab_daily, tab_monthly, tab_compare, tab_data = st.tabs(
    ["📈 Daily", "📊 Monthly average", "🧅 Compare onions", "🧾 Data"])

with tab_daily:
    long = view.melt(id_vars="Date", value_vars=markets, var_name="Market", value_name="Rs/kg")
    long["Market"] = long["Market"].map(LABELS)
    st.plotly_chart(px.line(long, x="Date", y="Rs/kg", color="Market", title=f"{onion}: daily prices"),
                    use_container_width=True)

with tab_monthly:
    monthly = op.monthly_average(view, main)
    st.plotly_chart(px.bar(monthly, x="Date", y=main, labels={main: "Rs/kg"},
                           title=f"{onion}: monthly average, {LABELS[main]}"), use_container_width=True)

with tab_compare:
    all_types = df[df["Date"].between(pd.Timestamp(start), pd.Timestamp(end))]
    st.plotly_chart(px.line(all_types, x="Date", y=main, color="Onion Type", labels={main: "Rs/kg"},
                            title=f"All onion types: {LABELS[main]}"), use_container_width=True)

with tab_data:
    st.dataframe(view.sort_values("Date", ascending=False), use_container_width=True, hide_index=True)
    st.download_button("Download CSV", view.to_csv(index=False), file_name=f"{onion}.csv")
