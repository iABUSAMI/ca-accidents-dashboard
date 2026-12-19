"""Create a slim, fast-loading copy of the cleaned data for the dashboard."""
import sys, pandas as pd
src = sys.argv[1] if len(sys.argv) > 1 else "accidents_clean.csv"
out = sys.argv[2] if len(sys.argv) > 2 else "dashboard_data.parquet"
cols = ["Severity","Start_Time","Start_Lat","Start_Lng","Distance(mi)","County","City","Duration_min",
        "Hour","Weekday","Month","Weather_Group","Rush_Hour","Extreme_Duration","Sunrise_Sunset",
        "Junction","Traffic_Signal","Crossing","Stop","Railway","Station",
        "Temperature(F)","Humidity(%)","Visibility(mi)","Wind_Speed(mph)","Precipitation(in)","Pressure(in)"]
df = pd.read_csv(src, usecols=cols, parse_dates=["Start_Time"])
for c in ["County","City","Weekday","Month","Weather_Group","Sunrise_Sunset"]:
    df[c] = df[c].astype("category")
df["Severity"] = df["Severity"].astype("int8")
for c in df.select_dtypes("float64"): df[c] = df[c].astype("float32")
df.to_parquet(out, index=False)
print(f"{len(df):,} rows -> {out}")
