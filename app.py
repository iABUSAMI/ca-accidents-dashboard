"""California Road Accidents Dashboard (Streamlit).

Run with:  streamlit run app.py
Data:      dashboard_data.parquet (made by prep_data.py from accidents_clean.csv)
Source:    US Accidents dataset (Moosavi et al., 2019), California records, Jan 2022 - Mar 2023.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="California Road Accidents", page_icon="🚗", layout="wide")


# ----------------------------------------------------------- look & feel ----
# Theme-agnostic CSS: semi-transparent greys work on both light and dark themes.
st.markdown(
    """
<style>
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes shimmer { 0% { background-position: -800px 0; } 100% { background-position: 800px 0; } }

/* Loading state 1: a chart that has not been drawn yet shows a shimmering placeholder + spinner */
div[data-testid="stPlotlyChart"]:not(:has(.js-plotly-plot)) {
    position: relative; min-height: 340px; border-radius: 10px;
    background: linear-gradient(90deg, rgba(128,128,128,.07) 25%, rgba(128,128,128,.18) 37%, rgba(128,128,128,.07) 63%);
    background-size: 1600px 100%; animation: shimmer 1.5s infinite linear;
}
/* Loading state 2: when a filter changes, charts being refreshed get a spinner on top of the faded chart */
div[data-testid="stElementContainer"][data-stale="true"]:has([data-testid="stPlotlyChart"]) { position: relative; }
div[data-testid="stPlotlyChart"]:not(:has(.js-plotly-plot))::after,
div[data-testid="stElementContainer"][data-stale="true"]:has([data-testid="stPlotlyChart"])::after {
    content: ""; position: absolute; top: 50%; left: 50%; width: 38px; height: 38px; margin: -19px 0 0 -19px;
    border: 4px solid rgba(128,128,128,.30); border-top-color: #3b6ea5; border-radius: 50%;
    animation: spin .8s linear infinite; z-index: 5;
}

/* KPI cards */
div[data-testid="stMetric"] {
    background: rgba(128,128,128,.07); border: 1px solid rgba(128,128,128,.25); border-top: 4px solid #3b6ea5;
    border-radius: 10px; padding: 14px 18px;
}
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stMetric"] { border-top-color: #2a9d8f; }
div[data-testid="stColumn"]:nth-child(3) div[data-testid="stMetric"] { border-top-color: #e8a33d; }
div[data-testid="stColumn"]:nth-child(4) div[data-testid="stMetric"] { border-top-color: #c0392b; }

/* header banner */
.hero { border-radius: 14px; padding: 22px 26px; margin-bottom: 14px; color: #fff;
        background: linear-gradient(120deg, #1f4e79 0%, #3b6ea5 55%, #2a9d8f 100%); }
.hero h1 { margin: 0; padding: 0; font-size: 2rem; color: #fff; }
.hero p { margin: 6px 0 0 0; opacity: .92; font-size: .98rem; }

/* chart cards */
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 12px; }
</style>
""",
    unsafe_allow_html=True,
)

# Plotly follows the Streamlit theme (menu > Settings > Theme)
try:
    THEME = st.context.theme.type or "light"
except Exception:
    THEME = "light"
PLOT_TEMPLATE = "plotly_dark" if THEME == "dark" else "plotly_white"


def card(col, fig, caption=None, height=360):
    """Draw a chart inside a bordered card, with an optional caption underneath."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), template=PLOT_TEMPLATE,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    with col.container(border=True):
        st.plotly_chart(fig, width="stretch")
        if caption:
            st.caption(caption)


BLUE, ORANGE, RED = "#3b6ea5", "#e8a33d", "#c0392b"
SEV_COLORS = {1: "#2a9d8f", 2: BLUE, 3: ORANGE, 4: RED}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
# Tulare County has an unusual share of severity-4 records (likely a recording artifact),
# so it is left out of county-level severity comparisons (see paper, Limitations).
FLAGGED_COUNTY = "Tulare"


# ---------------------------------------------------------------- data ----
@st.cache_data(show_spinner="Loading data...")
def load_data() -> pd.DataFrame:
    return pd.read_parquet("dashboard_data.parquet")


df = load_data()

# ------------------------------------------------------------- sidebar ----
st.sidebar.title("Filters")
st.sidebar.caption("Filters apply to every page.")

dmin, dmax = df["Start_Time"].min().date(), df["Start_Time"].max().date()
date_range = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)

sev_sel = st.sidebar.multiselect("Severity (1 = least traffic impact, 4 = most)", [1, 2, 3, 4], default=[1, 2, 3, 4])

counties = sorted(df["County"].dropna().unique())
county_sel = st.sidebar.multiselect("County (empty = all)", counties, default=[])

weather_opts = sorted(df["Weather_Group"].dropna().unique())
weather_sel = st.sidebar.multiselect("Weather (empty = all)", weather_opts, default=[])

# apply the filters
mask = df["Severity"].isin(sev_sel)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
    mask &= (df["Start_Time"] >= start) & (df["Start_Time"] < end)
if county_sel:
    mask &= df["County"].isin(county_sel)
if weather_sel:
    mask &= df["Weather_Group"].isin(weather_sel)
f = df[mask]

st.sidebar.markdown("---")
page = st.sidebar.radio("Page", ["When", "Where", "Why"], captions=[
    "Time patterns", "Locations", "Severity, weather and roads"])
st.sidebar.markdown("---")
st.sidebar.caption(
    "Severity measures how much an accident disrupted traffic, not injuries. "
    "Data: US Accidents (Moosavi et al.), California sample."
)

# ------------------------------------------------------------- header -----
st.markdown(
    """<div class="hero"><h1>California Road Accidents, 2022 - 2023</h1>
    <p>When, where and why do accidents disrupt traffic? Explore 450,000 accident records with the filters on the left.
    Source: US Accidents dataset (Moosavi et al.), California sample.</p><div class='badges'><span>Abdalfatah S. A. Salhab</span><span>CCS3133</span><span>Jan 2022 &ndash; Mar 2023</span><span>450,472 accidents</span></div></div>""",
    unsafe_allow_html=True,
)

if f.empty:
    st.warning("No accidents match these filters. Widen the filters in the sidebar.")
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("🚗 Accidents", f"{len(f):,}")
k2.metric("⏱️ Median duration", f"{f['Duration_min'].median():.0f} min")
k3.metric("⚠️ Severity 3-4", f"{(f['Severity'] >= 3).mean() * 100:.1f}%")
k4.metric("🕒 In weekday rush hours", f"{f['Rush_Hour'].mean() * 100:.1f}%")
st.caption(f"Showing {len(f) / len(df) * 100:.0f}% of the {len(df):,} accidents in the dataset.")


# --------------------------------------------------------------- WHEN -----
if page == "When":
    st.subheader("When do accidents happen?")
    c1, c2 = st.columns(2)

    # 1. line chart: accidents per day by month (per-day average so partial months do not look like drops)
    g = f.assign(day=f["Start_Time"].dt.date).groupby("Month", observed=True).agg(
        n=("Severity", "size"), days=("day", "nunique"))
    g["per_day"] = g["n"] / g["days"]
    fig = px.line(g.reset_index(), x="Month", y="per_day", markers=True,
                  title="Average accidents per day, by month",
                  labels={"per_day": "Accidents per day", "Month": ""})
    fig.update_traces(line_color=BLUE)
    card(c1, fig, "Per-day averages are used because Oct 2022 and Mar 2023 are only partly covered by the data. "
                  "Two of the three data sources stop after Sep 2022.")

    # 2. heatmap: hour x weekday
    h = f.pivot_table(index="Weekday", columns="Hour", values="Severity", aggfunc="size",
                      observed=True).reindex(WEEKDAYS).fillna(0)
    fig = px.imshow(h, aspect="auto", color_continuous_scale="YlOrRd",
                    labels=dict(x="Hour of day", y="", color="Accidents"),
                    title="Accidents by weekday and hour")
    card(c2, fig, "Weekday commuter peaks at 7-8 am and 3-6 pm; weekends are flatter.")

    c3, c4 = st.columns(2)
    # 3. histogram of duration
    dur = f[f["Duration_min"] <= 600]
    fig = px.histogram(dur, x="Duration_min", nbins=60, title="How long accidents last (up to 10 hours)",
                       labels={"Duration_min": "Duration (minutes)"})
    fig.update_traces(marker_color=BLUE)
    fig.update_layout(yaxis_title="Accidents")
    card(c3, fig, f"Median {f['Duration_min'].median():.0f} min; the long right tail pulls the average up.")

    # 4. bar chart: weekday totals
    w = f["Weekday"].value_counts().reindex(WEEKDAYS).reset_index()
    w.columns = ["Weekday", "Accidents"]
    fig = px.bar(w, x="Weekday", y="Accidents", title="Accidents by day of week")
    fig.update_traces(marker_color=BLUE)
    card(c4, fig, "Friday is the busiest day; Sunday is the quietest.")

# -------------------------------------------------------------- WHERE -----
elif page == "Where":
    st.subheader("Where do accidents happen?")
    c1, c2 = st.columns(2)

    # 5. bar chart: top counties
    top = f["County"].value_counts().head(10)[::-1].reset_index()
    top.columns = ["County", "Accidents"]
    fig = px.bar(top, x="Accidents", y="County", orientation="h", title="Top 10 counties by accidents")
    fig.update_traces(marker_color=BLUE)
    card(c1, fig, "A few large counties account for most accidents; Los Angeles alone has more than a quarter.", 420)

    # 6. bar chart: share of severity 3-4 by county (flagged county excluded, small counties excluded)
    s = (f[f["County"] != FLAGGED_COUNTY].groupby("County", observed=True)
         .agg(n=("Severity", "size"), severe=("Severity", lambda x: (x >= 3).mean() * 100)))
    s = s[s["n"] >= 2000].sort_values("severe", ascending=False).head(10)[::-1].reset_index()
    if s.empty:
        with c2.container(border=True):
            st.info("Not enough accidents per county under these filters for this chart.")
    else:
        fig = px.bar(s, x="severe", y="County", orientation="h",
                     title="Share of severity 3-4 accidents (counties with 2,000+ accidents)",
                     labels={"severe": "% of accidents severity 3-4"})
        fig.update_traces(marker_color=ORANGE)
        card(c2, fig, "Tulare County is excluded: it has an unusual number of severity-4 records, "
                      "likely a data-recording effect rather than a real danger zone.", 420)

    # 7. map of a sample of accident locations
    sample = f.sample(min(15000, len(f)), random_state=1)
    fig = px.scatter_map(sample, lat="Start_Lat", lon="Start_Lng", color=sample["Severity"].astype(str),
                         color_discrete_map={str(k): v for k, v in SEV_COLORS.items()},
                         category_orders={"color": ["1", "2", "3", "4"]},
                         hover_data={"County": True, "Duration_min": ":.0f"},
                         zoom=5, center=dict(lat=36.8, lon=-119.6), opacity=0.6, title="Accident locations (random sample of up to 15,000)",
                         labels={"color": "Severity"})
    fig.update_layout(map_style="carto-darkmatter" if THEME == "dark" else "carto-positron")
    card(st, fig, "Zoom and pan with the mouse; hover over a point for county and duration.", 520)

# ---------------------------------------------------------------- WHY -----
else:
    st.subheader("What goes with more severe accidents?")
    c1, c2 = st.columns(2)

    # 8. donut: weather mix
    wm = f["Weather_Group"].value_counts().reset_index()
    wm.columns = ["Weather", "Accidents"]
    fig = px.pie(wm, names="Weather", values="Accidents", hole=0.5, title="Weather at the time of the accident")
    fig.update_traces(textposition="inside", textinfo="percent")
    fig.update_layout(uniformtext_minsize=10, uniformtext_mode="hide")
    card(c1, fig, "Most accidents happen in clear or cloudy weather simply because that is the most common weather.", 400)

    # 9. 100% stacked bar: severity mix by weather
    sw = pd.crosstab(f["Weather_Group"], f["Severity"], normalize="index").mul(100).reset_index().melt(
        id_vars="Weather_Group", var_name="Severity", value_name="Percent")
    sw["Severity"] = sw["Severity"].astype(str)
    fig = px.bar(sw, x="Percent", y="Weather_Group", color="Severity", orientation="h",
                 color_discrete_map={str(k): v for k, v in SEV_COLORS.items()},
                 title="Severity mix by weather (%)", labels={"Weather_Group": ""})
    card(c2, fig, "Weather barely changes the severity mix. Rain and snow are not more severe here; "
                  "the data records accidents, not how many cars were driving.", 400)

    c3, c4 = st.columns(2)
    # 10. road features: severe share present vs absent
    rows = []
    for feat in ["Junction", "Railway", "Traffic_Signal", "Station", "Crossing", "Stop"]:
        for present in (True, False):
            sub = f[f[feat] == present]
            if len(sub):
                rows.append({"Feature": feat.replace("_", " "), "Present": "Yes" if present else "No",
                             "pct": (sub["Severity"] >= 3).mean() * 100})
    rf = pd.DataFrame(rows)
    fig = px.bar(rf, x="Feature", y="pct", color="Present", barmode="group",
                 color_discrete_map={"Yes": ORANGE, "No": "#b7d3e8"},
                 title="Share of severity 3-4 accidents, by road feature",
                 labels={"pct": "% severity 3-4", "Feature": ""})
    card(c3, fig, "Accidents at junctions and railway crossings are more often severity 3-4.")

    # 11. box plot: duration by severity
    bx = f[f["Duration_min"] <= 24 * 60]
    fig = px.box(bx, x=bx["Severity"].astype(str), y="Duration_min", color=bx["Severity"].astype(str),
                 color_discrete_map={str(k): v for k, v in SEV_COLORS.items()}, points=False,
                 title="Duration by severity", labels={"x": "Severity", "Duration_min": "Minutes"})
    fig.update_layout(showlegend=False, yaxis_range=[0, 300])
    card(c4, fig, "Duration does not rise steadily with severity: severities 1 and 3 are short (about 45 min), "
                  "2 and 4 are longer (about 100 min). The axis stops at 300 min so the boxes stay readable.")

    # 12. scatter: temperature vs humidity (sample), coloured by visibility
    sc = f.dropna(subset=["Temperature(F)", "Humidity(%)", "Visibility(mi)"])
    sc = sc.sample(min(8000, len(sc)), random_state=2)
    fig = px.scatter(sc, x="Temperature(F)", y="Humidity(%)", color="Visibility(mi)", opacity=0.5,
                     color_continuous_scale="Viridis", title="Temperature vs humidity (sample of up to 8,000)")
    card(st, fig, "Hotter air tends to be drier (correlation about -0.63); low visibility goes with high humidity.", 420)


# ---------------------------------------------------------------- FOOTER -
st.markdown("<style>.block-container{padding-bottom:6rem;}.app-footer{position:fixed;left:0;right:0;bottom:0;z-index:90;padding:0.45rem 1rem;text-align:center;font-size:0.78rem;line-height:1.4;background:rgba(128,128,128,0.14);backdrop-filter:blur(8px);border-top:1px solid rgba(128,128,128,0.3);}body:has([data-testid=stSidebar][aria-expanded=true]) .app-footer{left:300px;}.app-footer a{color:inherit;text-decoration:underline;}</style><div class='app-footer'><b>Abdalfatah S. A. Salhab</b> &middot; CCS3133 Information Visualisation &middot; Purpose: help traffic-safety planners explore when, where and why accidents disrupt traffic in California (2022&ndash;2023)<br>Data: US Accidents (Moosavi et al., 2019), CC BY-NC-SA 4.0 &middot; Severity measures traffic delay, not injuries &middot; <a href='https://github.com/iABUSAMI/ca-accidents-dashboard' target='_blank'>Source code</a></div>", unsafe_allow_html=True)


# ------------------------------------------------------------- TOP BAR -
st.markdown("<style>header[data-testid=stHeader]{background:transparent;}.app-topbar{position:fixed;top:0;left:0;right:0;height:3.75rem;z-index:99;display:flex;align-items:center;gap:.7rem;padding:0 260px 0 3.5rem;font-size:.9rem;white-space:nowrap;overflow:hidden;background:rgba(128,128,128,0.14);backdrop-filter:blur(8px);border-bottom:1px solid rgba(128,128,128,0.3);}body:has([data-testid=stSidebar][aria-expanded=true]) .app-topbar{left:300px;padding-left:1rem;}.app-topbar .pg{padding:.15rem .7rem;border-radius:999px;background:#3b6ea5;color:#fff;font-size:.8rem;}.hero .badges{margin-top:12px;display:flex;flex-wrap:wrap;gap:8px;}.hero .badges span{padding:3px 11px;border-radius:999px;background:rgba(255,255,255,0.18);font-size:.8rem;}</style>", unsafe_allow_html=True)
st.markdown("<div class='app-topbar'><b>California Road Accidents</b> &middot; 2022&ndash;2023 <span class='pg'>" + page + " page</span></div>", unsafe_allow_html=True)


# ---------------------------------------- sidebar offset for bars -
st.markdown("<style>[data-testid=stSidebar][aria-expanded=true] ~ * .app-topbar{left:300px;padding-left:1rem;}[data-testid=stSidebar][aria-expanded=true] ~ * .app-footer{left:300px;}.stApp:has([data-testid=stSidebar][aria-expanded=true]) .app-topbar{left:300px;padding-left:1rem;}.stApp:has([data-testid=stSidebar][aria-expanded=true]) .app-footer{left:300px;}</style>", unsafe_allow_html=True)

st.markdown("<style>.app-topbar{justify-content:center;}@media(min-width:900px){.app-footer{padding-left:310px;}}</style>", unsafe_allow_html=True)
