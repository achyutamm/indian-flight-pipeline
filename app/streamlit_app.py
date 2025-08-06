import streamlit as st
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
user = os.getenv("POSTGRES_USER")
password = os.getenv("POSTGRES_PASSWORD")
host = os.getenv("POSTGRES_HOST")
port = os.getenv("POSTGRES_PORT", "5432")
db = os.getenv("POSTGRES_DB")

db_url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
engine = create_engine(db_url)

@st.cache_data
def load_data():
    df = pd.read_sql("SELECT * FROM flight_data", engine)
    df['departure_time'] = pd.to_datetime(df['departure_time'], errors='coerce')
    df['arrival_time']   = pd.to_datetime(df['arrival_time'],   errors='coerce')
    return df

# Main
st.set_page_config(page_title="Flight Dashboard", layout="wide")
st.title("✈️ Flight Dashboard")

df = load_data()

# Sidebar filters
st.sidebar.header("Filters")
if 'departure_port' in df.columns:
    origins = sorted(df['departure_port'].dropna().unique())
    selected_origins = st.sidebar.multiselect("Departure Port", origins, default=origins)
else:
    selected_origins = []
if 'arrival_port' in df.columns:
    dests = sorted(df['arrival_port'].dropna().unique())
    selected_dests = st.sidebar.multiselect("Arrival Port", dests, default=dests)
else:
    selected_dests = []

fare_min, fare_max = st.sidebar.slider(
    "Fare Range", float(df['fare'].min()), float(df['fare'].max()),
    (float(df['fare'].min()), float(df['fare'].max()))
)

if 'stop' in df.columns:
    stops = sorted(df['stop'].dropna().unique())
    selected_stops = st.sidebar.multiselect("Stops", stops, default=stops)
else:
    selected_stops = []

# Apply filters
df_filtered = df.copy()
if selected_origins:
    df_filtered = df_filtered[df_filtered['departure_port'].isin(selected_origins)]
if selected_dests:
    df_filtered = df_filtered[df_filtered['arrival_port'].isin(selected_dests)]
df_filtered = df_filtered[df_filtered['fare'].between(fare_min, fare_max)]
if selected_stops:
    df_filtered = df_filtered[df_filtered['stop'].isin(selected_stops)]

# Metrics
total_flights = len(df_filtered)
avg_fare = df_filtered['fare'].mean()
num_airlines = df_filtered['airline'].nunique() if 'airline' in df_filtered.columns else 0

col1, col2, col3 = st.columns(3)
col1.metric("Total Flights", f"{total_flights}")
col2.metric("Average Fare (₹)", f"{avg_fare:,.2f}")
col3.metric("Airlines Count", f"{num_airlines}")

# Routes & Stops Visualization
st.subheader("Routes & Stops")
c1, c2 = st.columns(2)
with c1:
    st.write("**Top 10 Routes by Count**")
    route_counts = (
        df_filtered.groupby(['departure_port','arrival_port'])
                   .size()
                   .reset_index(name='count')
    )
    route_counts['route'] = route_counts['departure_port'] + " → " + route_counts['arrival_port']
    top10 = route_counts.sort_values('count', ascending=False).head(10).set_index('route')['count']
    st.bar_chart(top10)
with c2:
    st.write("**Stops Distribution**")
    stop_counts = df_filtered['stop'].value_counts().sort_index()
    st.bar_chart(stop_counts)

# Fare & Airlines Visualization
st.subheader("Fare & Airlines")
d1, d2 = st.columns(2)
with d1:
    st.write("**Fare Distribution**")
    hist, bins = np.histogram(df_filtered['fare'], bins=20)
    fare_df = pd.DataFrame({'count': hist}, index=bins[:-1])
    st.bar_chart(fare_df['count'])
with d2:
    st.write("**Airline Frequencies**")
    if 'airline' in df_filtered.columns:
        air_counts = df_filtered['airline'].value_counts()
        st.bar_chart(air_counts)
    else:
        st.write("No airline data.")

# Airport Map
st.subheader("Airport Locations Map")
if {'latitude','longitude'}.issubset(df.columns):
    locs = pd.concat([
        df[['departure_port','latitude','longitude']]
          .rename(columns={'departure_port':'airport'}),
        df[['arrival_port','latitude','longitude']]
          .rename(columns={'arrival_port':'airport'})
    ]).drop_duplicates()
    locs = locs.rename(columns={'latitude':'lat','longitude':'lon'})
    st.map(locs[['lat','lon']])
else:
    st.write("Map requires latitude & longitude columns.")

# Data Table
st.subheader("Flight Data")
st.dataframe(df_filtered, use_container_width=True)
