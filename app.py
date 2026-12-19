"""California Road Accidents Dashboard (Streamlit).

Run with:  streamlit run app.py
Data:      dashboard_data.parquet (made by prep_data.py from accidents_clean.csv)
Source:    US Accidents dataset (Moosavi et al., 2019), California records, Jan 2022 - Mar 2023.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="California Road Accidents", page_icon="🚦", layout="wide")

# Plotly and the page colours follow the viewer's Streamlit theme (menu > Settings > Theme)
try:
    THEME = st.context.theme.type or "light"
except Exception:
    THEME = "light"
st.session_state.setdefault("dark", THEME == "dark")   # first visit: follow the viewer's theme
DARK = bool(st.session_state["dark"])                    # afterwards: the switch in the sidebar decides
PLOT_TEMPLATE = "plotly_dark" if DARK else "plotly_white"

# ---------------------------------------------------------- look & feel ----
# Road-signage look: asphalt slate, lane-marking white, one warning-yellow accent.
TOKENS = {
    "INK": "inherit",                              # text follows the Streamlit theme
    "MUTED": "#7B8794",                            # captions (readable on light and dark)
    "LINE": "rgba(128,128,128,.35)",               # hairlines and borders
    "PANEL": "rgba(128,128,128,.07)",              # cards and bars
    "ASPHALT": "#1F2933",
    "YELLOW": "#F2B705",
}
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Overpass:wght@600;700;800&display=swap');
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes shimmer { 0% { background-position: -800px 0; } 100% { background-position: 800px 0; } }

.stApp, .stApp p, .stApp label, .stApp li, .stApp input, .stApp textarea,
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stMetricLabel"] {
    font-family: 'IBM Plex Sans', 'Source Sans', sans-serif;
}
.stApp h1, .stApp h2, .stApp h3, .stApp [data-testid="stMetricValue"], .hero h1, .app-topbar b {
    font-family: 'Overpass', 'IBM Plex Sans', sans-serif; letter-spacing: -.01em;
}
.stApp h3 { font-weight: 700; font-size: 1.35rem; margin-top: .4rem; }
[data-testid="stSidebar"] h1 { font-size: 1.25rem; font-weight: 700; }

/* Loading state 1: a chart that has not been drawn yet shows a shimmering placeholder + spinner */
div[data-testid="stPlotlyChart"]:not(:has(.js-plotly-plot)) {
    position: relative; min-height: 340px; border-radius: 6px;
    background: linear-gradient(90deg, rgba(128,128,128,.07) 25%, rgba(128,128,128,.18) 37%, rgba(128,128,128,.07) 63%);
    background-size: 1600px 100%; animation: shimmer 1.5s infinite linear;
}
/* Loading state 2: when a filter changes, charts being refreshed get a spinner on top of the faded chart */
div[data-testid="stElementContainer"][data-stale="true"]:has([data-testid="stPlotlyChart"]) { position: relative; }
div[data-testid="stPlotlyChart"]:not(:has(.js-plotly-plot))::after,
div[data-testid="stElementContainer"][data-stale="true"]:has([data-testid="stPlotlyChart"])::after {
    content: ""; position: absolute; top: 50%; left: 50%; width: 38px; height: 38px; margin: -19px 0 0 -19px;
    border: 4px solid rgba(128,128,128,.30); border-top-color: __YELLOW__; border-radius: 50%;
    animation: spin .8s linear infinite; z-index: 5;
}

/* banner: an asphalt strip with a dashed yellow centre line */
.hero { position: relative; border-radius: 6px; padding: 24px 28px 30px; margin-bottom: 16px; color: #fff;
        background: __ASPHALT__; overflow: hidden; }
.hero::after { content: ""; position: absolute; left: 0; right: 0; bottom: 11px; height: 4px; opacity: .95;
        background: repeating-linear-gradient(90deg, __YELLOW__ 0 30px, transparent 30px 54px); }
.hero h1 { margin: 0; padding: 0; font-size: 2.1rem; font-weight: 800; color: #fff; }
.hero p { margin: 8px 0 0 0; max-width: 62ch; color: #D5DBE1; font-size: .98rem; line-height: 1.5; }
.hero .badges { margin: 12px 0 8px; display: flex; flex-wrap: wrap; gap: 8px; }
.hero .badges span { padding: 2px 10px; border: 1px solid rgba(255,255,255,.35); border-radius: 4px;
        color: #fff; font-size: .8rem; }

/* summary numbers: one strip split by dashed lane lines */
div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) {
    gap: 0; background: __PANEL__; border: 1px solid __LINE__; border-radius: 6px; margin-bottom: .4rem;
}
div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] + div[data-testid="stColumn"] {
    border-left: 2px dashed __LINE__;
}
div[data-testid="stMetric"] { padding: 14px 20px; }
div[data-testid="stMetricLabel"] p { color: __MUTED__; font-size: .85rem; }
div[data-testid="stMetricValue"] { font-weight: 800; font-size: 2rem; }

/* chart cards */
/* hide a chart tooltip that stays on screen after the pointer has left the chart */
div[data-testid="stPlotlyChart"]:not(:hover) .hoverlayer { display: none !important; }
div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPlotlyChart"]) {
    border-radius: 6px; border: 2px solid __OUTLINE__ !important; background: __PANEL__; }
div[data-testid="stCaptionContainer"] { color: __MUTED__; }

/* fixed top bar and footer: panel colour, with a yellow road line on the inner edge */
header[data-testid=stHeader] { background: transparent; }
.app-topbar { position: fixed; top: 0; left: 0; right: 0; height: 3.75rem; z-index: 99; display: flex;
        align-items: center; justify-content: center; gap: .8rem; padding: 0 260px 0 3.5rem; font-size: .92rem;
        white-space: nowrap; overflow: hidden; color: __INK__; background: __PANEL__; backdrop-filter: blur(10px);
        border-bottom: 3px solid __YELLOW__; }
.app-topbar .pg { padding: .12rem .65rem; border-radius: 4px; background: __ASPHALT__; color: __YELLOW__;
        font-size: .8rem; font-weight: 600; }
.block-container { padding-bottom: 6rem; }
.app-footer { position: fixed; left: 0; right: 0; bottom: 0; z-index: 90; padding: .45rem 1rem; text-align: center;
        font-size: .78rem; line-height: 1.45; color: __INK__; background: __PANEL__; backdrop-filter: blur(10px); border-top: 1px solid __LINE__; }
.app-footer a { color: inherit; text-decoration: underline; }
@media (min-width: 900px) { .app-footer { padding-left: 310px; } }
@media (max-width: 700px) {
    .app-topbar { padding: 0 3.5rem 0 3.25rem; justify-content: flex-start; font-size: .85rem; }
    .app-topbar .yr { display: none; }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] + div[data-testid="stColumn"] {
        border-left: 0; border-top: 2px dashed __LINE__; }
    .hero h1 { font-size: 1.7rem; }
}
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
"""
# Streamlit cannot switch its own theme from Python, so the in-app switch repaints the page with these colours.
P = ({"MAPFILTER": "contrast(.72) brightness(1.5)", "OUTLINE": "#55616E", "BG": "#0E1117", "TEXT": "#FAFAFA", "SIDE": "#161B22", "FIELD": "#262730", "MUTED2": "#9AA5B1"} if DARK else
     {"MAPFILTER": "none", "OUTLINE": "#B3BCC6", "BG": "#FFFFFF", "TEXT": "#1F2933", "SIDE": "#F6F7F9", "FIELD": "#EEF1F5", "MUTED2": "#5B6672"})
CSS += """
<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: __BG__; color: __TEXT__; }
[data-testid="stSidebar"], [data-testid="stSidebarContent"] { background: __SIDE__; }
.stApp :is(h1, h2, h3, h4, p, label, li, [data-testid="stMetricValue"], [data-testid="stMarkdownContainer"]) { color: __TEXT__; }
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] p,
.stApp [data-testid="stMetricLabel"] p, [data-testid="stRadio"] label div[data-testid="stCaptionContainer"] p { color: __MUTED2__; }
.stApp .hero h1, .stApp .hero p, .stApp .hero .badges span { color: #fff !important; }
.stApp .hero p { color: #D5DBE1 !important; }
.stApp .app-topbar, .stApp .app-footer { color: __TEXT__; }
.stApp .app-topbar .pg { color: __YELLOW__; }
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stDateInput"] input {
    background: __FIELD__ !important; color: __TEXT__ !important; }
[data-baseweb="select"] svg, [data-testid="stHeader"] svg { color: __TEXT__; fill: __TEXT__; }
[data-testid="stDateInput"] svg { color: __TEXT__; }
[data-baseweb="tag"] { background: #3b6ea5 !important; color: #fff !important; }
div[data-baseweb="popover"] > div, div[data-baseweb="popover"] ul, div[data-baseweb="menu"], div[data-baseweb="calendar"] {
    background: __FIELD__ !important; color: __TEXT__ !important; }
div[data-baseweb="popover"] li, div[data-baseweb="popover"] [role="option"], div[data-baseweb="calendar"] * { color: __TEXT__; }
[data-testid="stDateInputField"], [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]),
[data-testid="stSelectbox"] div:has(> div > input), [data-testid="stMultiSelect"] input, [data-testid="stDateInputField"] input {
    background: __FIELD__ !important; color: __TEXT__ !important; }
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] *, [data-testid="stToolbar"] * { color: __TEXT__; }
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-testid="stDateInputField"] * { color: __TEXT__ !important; -webkit-text-fill-color: __TEXT__; }
[data-testid="stSidebar"] [data-testid="stMultiSelect"] svg { color: __TEXT__ !important; fill: __TEXT__; }
[data-testid="stSidebar"] input::placeholder { color: __MUTED2__ !important; -webkit-text-fill-color: __MUTED2__; opacity: 1; }
[data-testid="stSidebar"] [data-baseweb="tag"] * { color: #fff !important; -webkit-text-fill-color: #fff; }
[data-testid="stMultiSelectDropdown"], [data-testid="stSelectboxDropdown"], [role="listbox"] { background: __FIELD__ !important; }
[role="listbox"] [role="option"], [role="listbox"] [role="option"] * { color: __TEXT__ !important; }
[role="listbox"] [role="option"][aria-selected="true"], [role="listbox"] [role="option"]:hover { background: rgba(128,128,128,.25) !important; }
.stApp [data-testid="stAlert"] p { color: inherit; }
/* dark mode: lift the near-black dark base map to dark grey */
.maplibregl-canvas { filter: __MAPFILTER__; }
</style>
"""
for key, value in {**TOKENS, **P}.items():
    CSS = CSS.replace("__" + key + "__", value)
st.markdown(CSS, unsafe_allow_html=True)

BODY_FONT, HEAD_FONT = "IBM Plex Sans, sans-serif", "Overpass, IBM Plex Sans, sans-serif"


def card(col, fig, caption=None, height=360):
    """Draw a chart inside a bordered card, with an optional caption underneath."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=54, b=10), template=PLOT_TEMPLATE,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=BODY_FONT, size=12),
                      title=dict(x=0, xanchor="left", font=dict(family=HEAD_FONT, size=16)))
    fig.update_xaxes(gridcolor="rgba(128,128,128,.25)")
    fig.update_yaxes(gridcolor="rgba(128,128,128,.25)")
    with col.container(border=True):
        st.plotly_chart(fig, width="stretch", theme=None)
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
st.sidebar.toggle("Dark mode", key="dark", help="Switch the dashboard between light and dark colours.")
st.sidebar.title("Filters")
st.sidebar.caption("Filters apply to every page.")

dmin, dmax = df["Start_Time"].min().date(), df["Start_Time"].max().date()
date_range = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)

sev_sel = st.sidebar.multiselect("Severity (1 = least traffic impact, 4 = most)", [1, 2, 3, 4], default=[1, 2, 3, 4])

counties = sorted(df["County"].dropna().unique())
county_sel = st.sidebar.multiselect("County (empty = all)", counties, default=[])

weather_opts = sorted(df["Weather_Group"].dropna().unique())
weather_sel = st.sidebar.multiselect("Weather (empty = all)", weather_opts, default=[])

# apply the filters: they are turned into a hashable key so that the results can be cached
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
else:
    start, end = pd.Timestamp(dmin), pd.Timestamp(dmax) + pd.Timedelta(days=1)
KEY = (start, end, tuple(sev_sel), tuple(county_sel), tuple(weather_sel))


def filtered(key):
    start, end, sevs, cnts, wts = key
    mask = df["Severity"].isin(sevs) & (df["Start_Time"] >= start) & (df["Start_Time"] < end)
    if cnts:
        mask &= df["County"].isin(cnts)
    if wts:
        mask &= df["Weather_Group"].isin(wts)
    return df[mask]


# Everything below is computed once per set of filters. Switching between light and dark mode
# (or changing page and back) then reuses the results and only redraws the charts.
@st.cache_data(show_spinner=False)
def kpi_data(key):
    f = filtered(key)
    if f.empty:
        return None
    return dict(n=len(f), median=f["Duration_min"].median(), severe=(f["Severity"] >= 3).mean() * 100,
                rush=f["Rush_Hour"].mean() * 100)


@st.cache_data(show_spinner=False)
def when_data(key):
    f = filtered(key)
    g = f.assign(day=f["Start_Time"].dt.date).groupby("Month", observed=True).agg(
        n=("Severity", "size"), days=("day", "nunique"))
    g["per_day"] = g["n"] / g["days"]
    heat = f.pivot_table(index="Weekday", columns="Hour", values="Severity", aggfunc="size",
                         observed=True).reindex(WEEKDAYS).fillna(0)
    wk = f["Weekday"].value_counts().reindex(WEEKDAYS).reset_index()
    wk.columns = ["Weekday", "Accidents"]
    counts, edges = np.histogram(f.loc[f["Duration_min"] <= 600, "Duration_min"], bins=60, range=(0, 600))
    return dict(month=g.reset_index(), heat=heat, weekday=wk, hist=(counts, edges), median=f["Duration_min"].median())


@st.cache_data(show_spinner=False)
def where_data(key):
    f = filtered(key)
    sample = f.sample(min(15000, len(f)), random_state=1)
    top = f["County"].value_counts().head(10)[::-1].reset_index()
    top.columns = ["County", "Accidents"]
    s = (f[f["County"] != FLAGGED_COUNTY].groupby("County", observed=True)
         .agg(n=("Severity", "size"), severe=("Severity", lambda x: (x >= 3).mean() * 100)))
    s = s[s["n"] >= 2000].sort_values("severe", ascending=False).head(10)[::-1].reset_index()
    return dict(sample=sample[["Start_Lat", "Start_Lng", "Severity", "County", "Duration_min"]], top=top, severe=s)


@st.cache_data(show_spinner=False)
def why_data(key):
    f = filtered(key)
    sw = pd.crosstab(f["Weather_Group"], f["Severity"], normalize="index").mul(100).reset_index().melt(
        id_vars="Weather_Group", var_name="Severity", value_name="Percent")
    sw["Severity"] = sw["Severity"].astype(str)
    wm = f["Weather_Group"].value_counts().reset_index()
    wm.columns = ["Weather", "Accidents"]
    rows = []
    for feat in ["Junction", "Railway", "Traffic_Signal", "Station", "Crossing", "Stop"]:
        for present in (True, False):
            sub = f[f[feat] == present]
            if len(sub):
                rows.append({"Feature": feat.replace("_", " "), "Present": "Yes" if present else "No",
                             "pct": (sub["Severity"] >= 3).mean() * 100})
    # box plot statistics are computed here, so that the browser does not receive every record
    bx = f[f["Duration_min"] <= 24 * 60]
    boxes = {}
    for sev, grp in bx.groupby("Severity"):
        d = grp["Duration_min"].to_numpy()
        q1, med, q3 = np.percentile(d, [25, 50, 75])
        iqr = q3 - q1
        boxes[int(sev)] = dict(q1=q1, med=med, q3=q3, lo=d[d >= q1 - 1.5 * iqr].min(), hi=d[d <= q3 + 1.5 * iqr].max())
    sc = f.dropna(subset=["Temperature(F)", "Humidity(%)", "Visibility(mi)"])
    sc = sc.sample(min(8000, len(sc)), random_state=2)[["Temperature(F)", "Humidity(%)", "Visibility(mi)"]]
    return dict(sw=sw, wm=wm, rf=pd.DataFrame(rows), boxes=boxes, sc=sc)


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

kpi = kpi_data(KEY)
if kpi is None:
    st.warning("No accidents match these filters. Widen the filters in the sidebar.")
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Accidents", f"{kpi['n']:,}")
k2.metric("Median duration", f"{kpi['median']:.0f} min")
k3.metric("Severity 3-4", f"{kpi['severe']:.1f}%")
k4.metric("In weekday rush hours", f"{kpi['rush']:.1f}%")
st.caption(f"Showing {kpi['n'] / len(df) * 100:.0f}% of the {len(df):,} accidents in the dataset.")


# --------------------------------------------------------------- WHEN -----
if page == "When":
    d = when_data(KEY)
    st.subheader("When do accidents happen?")
    c1, c2 = st.columns([3, 2])

    # 2. heatmap: hour x weekday (the main picture of the working week, so it comes first)
    fig = px.imshow(d["heat"], aspect="auto", color_continuous_scale="YlOrRd",
                    labels=dict(x="Hour of day", y="", color="Accidents"),
                    title="Accidents by weekday and hour")
    card(c1, fig, "Weekday commuter peaks at 7-8 am and 3-6 pm; weekends are flatter.", 380)

    # 4. bar chart: weekday totals
    fig = px.bar(d["weekday"], x="Weekday", y="Accidents", title="Accidents by day of week")
    fig.update_traces(marker_color=BLUE)
    card(c2, fig, "Friday is the busiest day; Sunday is the quietest.", 380)

    c3, c4 = st.columns([3, 2])
    # 1. line chart: accidents per day by month (per-day average so partial months do not look like drops)
    fig = px.line(d["month"], x="Month", y="per_day", markers=True,
                  title="Average accidents per day, by month",
                  labels={"per_day": "Accidents per day", "Month": ""})
    fig.update_traces(line_color=BLUE)
    card(c3, fig, "Per-day averages are used because Oct 2022 and Mar 2023 are only partly covered by the data. "
                  "Two of the three data sources stop after Sep 2022.")

    # 3. histogram of duration (bins counted on the server)
    counts, edges = d["hist"]
    fig = px.bar(x=(edges[:-1] + edges[1:]) / 2, y=counts, title="How long accidents last (up to 10 hours)",
                 labels={"x": "Duration (minutes)", "y": "Accidents"})
    fig.update_traces(marker_color=BLUE, width=edges[1] - edges[0])
    card(c4, fig, f"Median {d['median']:.0f} min; the long right tail pulls the average up.")

# -------------------------------------------------------------- WHERE -----
elif page == "Where":
    d = where_data(KEY)
    st.subheader("Where do accidents happen?")
    c1, c2 = st.columns([3, 2])

    # 7. map of a sample of accident locations (the main picture of place, so it comes first)
    sample = d["sample"]
    fig = px.scatter_map(sample, lat="Start_Lat", lon="Start_Lng", color=sample["Severity"].astype(str),
                         color_discrete_map={str(k): v for k, v in SEV_COLORS.items()},
                         category_orders={"color": ["1", "2", "3", "4"]},
                         hover_data={"County": True, "Duration_min": ":.0f"},
                         zoom=5, center=dict(lat=36.8, lon=-119.6), opacity=0.6,
                         title="Accident locations (random sample of up to 15,000)",
                         labels={"color": "Severity"})
    fig.update_layout(map_style="carto-darkmatter" if DARK else "carto-positron")
    # draw the dots under the map's place and water names so that the labels stay readable
    fig.update_traces(below="waterway_label", marker=dict(size=4, opacity=0.5), showlegend=False)
    # big legend dots: empty helper traces in the same legend group, so a click on the key shows or hides
    # the real dots in the browser (the map view is not reset)
    for k, colour in SEV_COLORS.items():
        fig.add_trace(go.Scattermap(lat=[None], lon=[None], mode="markers", name=f"  {k}",
                                    marker=dict(size=14, color=colour), legendgroup=str(k), showlegend=True,
                                    hoverinfo="skip"))
    fig.update_layout(legend=dict(title=dict(text="Severity<br><sub>click to show/hide</sub>"),
                                  bgcolor="rgba(128,128,128,.15)", bordercolor="rgba(128,128,128,.6)", borderwidth=1,
                                  font=dict(size=15), itemclick="toggle", itemdoubleclick="toggleothers"))
    card(c1, fig, "Zoom and pan with the mouse; hover over a point for county and duration.", 520)

    # 5. bar chart: top counties
    fig = px.bar(d["top"], x="Accidents", y="County", orientation="h", title="Top 10 counties by accidents")
    fig.update_traces(marker_color=BLUE)
    card(c2, fig, "A few large counties account for most accidents; Los Angeles alone has more than a quarter.", 520)

    # 6. bar chart: share of severity 3-4 by county (flagged county excluded, small counties excluded)
    if d["severe"].empty:
        with st.container(border=True):
            st.info("Not enough accidents per county under these filters for this chart.")
    else:
        fig = px.bar(d["severe"], x="severe", y="County", orientation="h",
                     title="Share of severity 3-4 accidents (counties with 2,000+ accidents)",
                     labels={"severe": "% of accidents severity 3-4"})
        fig.update_traces(marker_color=ORANGE)
        card(st, fig, "Tulare County is excluded: it has an unusual number of severity-4 records, "
                      "likely a data-recording effect rather than a real danger zone.", 400)

# ---------------------------------------------------------------- WHY -----
else:
    d = why_data(KEY)
    st.subheader("What goes with more severe accidents?")
    c1, c2 = st.columns([3, 2])

    # 9. 100% stacked bar: severity mix by weather
    fig = px.bar(d["sw"], x="Percent", y="Weather_Group", color="Severity", orientation="h",
                 color_discrete_map={str(k): v for k, v in SEV_COLORS.items()},
                 title="Severity mix by weather (%)", labels={"Weather_Group": ""})
    card(c1, fig, "Weather barely changes the severity mix. Rain and snow are not more severe here; "
                  "the data records accidents, not how many cars were driving.", 400)

    # 8. donut: weather mix
    fig = px.pie(d["wm"], names="Weather", values="Accidents", hole=0.5, title="Weather at the time of the accident",
                 color_discrete_sequence=["#3b6ea5", "#8fb3d9", "#2a9d8f", "#e8a33d", "#7b8794", "#c0392b",
                                          "#b7d3e8", "#5b6672"])
    fig.update_traces(textposition="inside", textinfo="percent")
    fig.update_layout(uniformtext_minsize=10, uniformtext_mode="hide")
    card(c2, fig, "Most accidents happen in clear or cloudy weather simply because that is the most common weather.", 400)

    c3, c4 = st.columns([3, 2])
    # 10. road features: severe share present vs absent
    fig = px.bar(d["rf"], x="Feature", y="pct", color="Present", barmode="group",
                 color_discrete_map={"Yes": ORANGE, "No": "#b7d3e8"},
                 title="Share of severity 3-4 accidents, by road feature",
                 labels={"pct": "% severity 3-4", "Feature": ""})
    card(c3, fig, "Accidents at junctions and railway crossings are more often severity 3-4.")

    # 11. box plot: duration by severity (quartiles computed on the server)
    fig = go.Figure()
    for sev, b in sorted(d["boxes"].items()):
        fig.add_trace(go.Box(x=[str(sev)], q1=[b["q1"]], median=[b["med"]], q3=[b["q3"]], lowerfence=[b["lo"]],
                             upperfence=[b["hi"]], name=str(sev), marker_color=SEV_COLORS[sev], showlegend=False))
    fig.update_layout(title="Duration by severity", xaxis_title="Severity", yaxis_title="Minutes",
                      yaxis_range=[0, 300])
    card(c4, fig, "Duration does not rise steadily with severity: severities 1 and 3 are short (about 45 min), "
                  "2 and 4 are longer (about 100 min). The axis stops at 300 min so the boxes stay readable.")

    # 12. scatter: temperature vs humidity (sample), coloured by visibility
    fig = px.scatter(d["sc"], x="Temperature(F)", y="Humidity(%)", color="Visibility(mi)", opacity=0.5,
                     color_continuous_scale="Viridis", title="Temperature vs humidity (sample of up to 8,000)")
    card(st, fig, "Hotter air tends to be drier (correlation about -0.63); low visibility goes with high humidity.", 420)


# ---------------------------------------------------------------- FOOTER -
st.markdown("<div class='app-footer'><b>Abdalfatah S. A. Salhab</b> &middot; CCS3133 Information Visualisation &middot; Purpose: help traffic-safety planners explore when, where and why accidents disrupt traffic in California (2022&ndash;2023)<br>Data: US Accidents (Moosavi et al., 2019), CC BY-NC-SA 4.0 &middot; Severity measures traffic delay, not injuries &middot; <a href='https://github.com/iABUSAMI/ca-accidents-dashboard' target='_blank'>Source code</a></div>", unsafe_allow_html=True)

# ------------------------------------------------------------- TOP BAR -
st.markdown("<div class='app-topbar'><b>California Road Accidents</b> <span class='yr'>&middot; 2022&ndash;2023</span> <span class='pg'>" + page + " page</span></div>", unsafe_allow_html=True)

# Zoom limits for every chart. Plotly has no setting for this, so a zero-height helper
# sets them in the page: the map stops at zoom 11 (city level) and zoom 4 (whole state);
# other charts cannot be zoomed in past 20% of their full range (5x). Double-click resets.
components.html("""<script>
const doc = window.parent.document, MIN_SPAN = 0.2;
setInterval(() => {
  doc.querySelectorAll('.js-plotly-plot').forEach(gd => {
    const fl = gd._fullLayout;
    if (!fl) return;
    const sp = fl.map && fl.map._subplot, m = sp && sp.map;
    if (m) {
      if (m.getMaxZoom() !== 11) { m.setMaxZoom(11); m.setMinZoom(4); }
      if (m.getZoom() > 11) m.setZoom(11);
      return;
    }
    const Plotly = window.parent.Plotly;
    if (!Plotly) return;
    gd.__base = gd.__base || {}; gd.__good = gd.__good || {};
    ['xaxis', 'yaxis'].forEach(a => {
      const ax = fl[a];
      if (ax && ax.autorange && ax.range) { gd.__base[a] = ax.range.slice(); gd.__good[a] = ax.range.slice(); }
    });
    if (gd.__lim) return;
    gd.__lim = true;
    gd.on('plotly_relayout', () => {
      if (gd.__fixing) return;
      const fix = {};
      ['xaxis', 'yaxis'].forEach(a => {
        const ax = gd._fullLayout[a], b = gd.__base[a];
        if (!ax || ax.autorange || !b || !ax.range) return;
        const span = Math.abs(ax.range[1] - ax.range[0]), full = Math.abs(b[1] - b[0]);
        if (full > 0 && span < MIN_SPAN * full) { fix[a + '.range'] = gd.__good[a]; }
        else { gd.__good[a] = ax.range.slice(); }
      });
      if (Object.keys(fix).length) {
        gd.__fixing = true;
        Plotly.relayout(gd, fix).then(() => { gd.__fixing = false; });
      }
    });
  });
}, 400);
</script>""", height=0)
