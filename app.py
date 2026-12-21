import streamlit as st
import pandas as pd
import requests
import sqlite3
import plotly.express as px

st.set_page_config(
    page_title="Weather Analytics Dashboard",
    layout="wide"
)

st.title("Weather Analytics Dashboard")
st.caption("Portfolio Project | Hamza Hassen")

cities = {
    "Nashville": (36.1627, -86.7816),
    "Atlanta": (33.7490, -84.3880),
    "Charlotte": (35.2271, -80.8431)
}

city = st.sidebar.selectbox("Select City", list(cities))
latitude, longitude = cities[city]

start = st.sidebar.date_input(
    "Start Date", pd.Timestamp("2022-01-01")
)
end = st.sidebar.date_input(
    "End Date", pd.Timestamp("2025-12-31")
)

@st.cache_data(ttl=3600)
def load_weather(lat, lon, start, end):
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": str(start),
        "end_date": str(end),
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum"
        ),
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
        "timezone": "auto"
    }

    response = requests.get(
        url, params=params, timeout=60
    )
    response.raise_for_status()
    df = pd.DataFrame(response.json()["daily"])
    df["time"] = pd.to_datetime(df["time"])
    return df

if start > end:
    st.error("Start date must be before end date.")
    st.stop()

try:
    df = load_weather(
        latitude, longitude, start, end
    )
except (requests.RequestException, KeyError, ValueError):
    st.error("Unable to retrieve weather data.")
    st.stop()

df["city"] = city

with sqlite3.connect("weather.db") as conn:
    df.to_sql(
        "weather", conn,
        if_exists="replace", index=False
    )

st.subheader(f"Weather Overview: {city}")

a, b, c, d = st.columns(4)

a.metric(
    "Average Daily High",
    f"{df['temperature_2m_max'].mean():.1f} °F"
)
b.metric(
    "Highest Temperature",
    f"{df['temperature_2m_max'].max():.1f} °F"
)
c.metric(
    "Lowest Temperature",
    f"{df['temperature_2m_min'].min():.1f} °F"
)
d.metric(
    "Total Precipitation",
    f"{df['precipitation_sum'].sum():.1f} in"
)

st.subheader("Historical Temperature Trends")

fig = px.line(
    df, x="time",
    y=["temperature_2m_max", "temperature_2m_min"],
    labels={"time": "Date", "value": "Temperature (°F)"}
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Monthly Precipitation")

monthly = df.set_index("time").resample("MS")[
    "precipitation_sum"
].sum(min_count=1).reset_index()

fig2 = px.bar(
    monthly, x="time", y="precipitation_sum",
    labels={
        "time": "Month",
        "precipitation_sum": "Precipitation (in)"
    }
)
st.plotly_chart(fig2, use_container_width=True)

st.subheader("Historical Weather Dataset")
st.dataframe(df, use_container_width=True)

st.download_button(
    "Download Weather Data",
    df.to_csv(index=False),
    "weather_data.csv",
    "text/csv"
)

st.caption("Data source: Open-Meteo Historical Weather API")
