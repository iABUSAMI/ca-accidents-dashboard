"""clean.py - Data preprocessing for the US Accidents (California, 2022-2023) sample.

Usage:  python clean.py accidents_sample.csv accidents_clean.csv

Every step prints a before/after count so you can copy the numbers into the
Methodology section of the paper ("Data Pre-processing").
"""
import sys
import numpy as np
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
df = pd.read_csv(src, low_memory=False)
log = []  # (step, what we found, what we did)


def note(step, found, action):
    log.append((step, found, action))
    print(f"[{step}] {found} -> {action}")


print(f"Loaded {len(df):,} rows x {df.shape[1]} columns\n")

# 1. DUPLICATES -------------------------------------------------------------
# Same accident listed twice would inflate every count, so we always check.
dups = df.duplicated().sum()
dup_ids = df["ID"].duplicated().sum()
df = df.drop_duplicates()
note("Duplicates", f"{dups} duplicate rows, {dup_ids} duplicate IDs", "none to remove")

# 2. DROP USELESS COLUMNS ---------------------------------------------------
# State/Country/Turning_Loop have one value (no information), Description is
# free text, Weather_Timestamp/Airport_Code are bookkeeping, and End_Lat/End_Lng
# are 8.2% missing and unused (Start_Lat/Start_Lng locate every accident).
drop_cols = ["State", "Country", "Turning_Loop", "Description",
             "Weather_Timestamp", "Airport_Code", "End_Lat", "End_Lng"]
df = df.drop(columns=drop_cols)
note("Columns", f"{len(drop_cols)} uninformative/unused columns", f"dropped -> {df.shape[1]} columns left")

# 3. FIX DATE FORMATS -------------------------------------------------------
# Timestamps are text and some have fractional seconds, others do not.
# format='mixed' parses both; we convert to real datetime so we can do maths.
df["Start_Time"] = pd.to_datetime(df["Start_Time"], format="mixed")
df["End_Time"] = pd.to_datetime(df["End_Time"], format="mixed")
note("Formats", "Start/End_Time stored as text with mixed formats", "converted to datetime")

# 4. IMPOSSIBLE VALUES -> MISSING -------------------------------------------
# Sensor errors (e.g. 207 F, 190 mph). We blank the value but KEEP the accident,
# because the accident itself is real.
limits = {
    "Temperature(F)": (-20, 120),
    "Wind_Chill(F)": (-20, 120),
    "Wind_Speed(mph)": (0, 100),
    "Pressure(in)": (25, 32.5),
}
for col, (lo, hi) in limits.items():
    bad = ((df[col] < lo) | (df[col] > hi)).sum()
    df.loc[(df[col] < lo) | (df[col] > hi), col] = np.nan
    note("Invalid values", f"{col}: {bad:,} outside {lo} to {hi}", "set to missing")

# 5. MISSING VALUES ---------------------------------------------------------
# Remaining gaps (2-7%) are left as missing: charts skip them, and we do not
# invent numbers. Only the categorical gaps with tiny counts are labelled.
miss = df.isna().sum()
miss = miss[miss > 0].sort_values(ascending=False)
note("Missing", "remaining: " + ", ".join(f"{c} {n/len(df):.1%}" for c, n in miss.head(6).items()),
     "left as missing (not imputed)")
df["Weather_Condition"] = df["Weather_Condition"].fillna("Unknown")
df["Sunrise_Sunset"] = df["Sunrise_Sunset"].fillna("Unknown")

# 6. WEATHER GROUPING (61 values -> 8) --------------------------------------
# Order matters: the first rule that matches wins (so "Thunder in the Vicinity"
# becomes Thunderstorm, not Other).
def weather_group(w: str) -> str:
    w = str(w).lower()
    if w == "unknown" or "n/a" in w:
        return "Unknown"
    if "thunder" in w or "t-storm" in w:
        return "Thunderstorm"
    if "snow" in w or "sleet" in w or "ice" in w or "wintry" in w or "hail" in w:
        return "Snow/Ice"
    if "rain" in w or "drizzle" in w or "shower" in w:
        return "Rain"
    if "fog" in w or "haze" in w or "smoke" in w or "mist" in w or "dust" in w or "sand" in w:
        return "Fog/Haze"
    if "wind" in w and ("fair" in w or "cloud" in w or w == "windy"):
        return "Windy"
    if "cloud" in w or "overcast" in w:
        return "Cloudy"
    if "fair" in w or "clear" in w:
        return "Clear"
    return "Other"


df["Weather_Group"] = df["Weather_Condition"].map(weather_group)
note("Weather", f"{df['Weather_Condition'].nunique()} raw conditions", "grouped into " + str(df["Weather_Group"].nunique()) + " categories (Weather_Group)")

# 7. NEW COLUMNS ------------------------------------------------------------
df["Hour"] = df["Start_Time"].dt.hour
df["Weekday"] = df["Start_Time"].dt.day_name()
df["Month"] = df["Start_Time"].dt.to_period("M").astype(str)
df["Duration_min"] = (df["End_Time"] - df["Start_Time"]).dt.total_seconds() / 60

# Duration: negatives would be errors; >24h are suspicious but may be real closures.
neg = (df["Duration_min"] <= 0).sum()
df = df[df["Duration_min"] > 0]
df["Extreme_Duration"] = df["Duration_min"] > 24 * 60
note("Duration", f"{neg} non-positive durations, {df['Extreme_Duration'].sum():,} longer than 24h",
     "removed non-positive; flagged >24h in Extreme_Duration (kept)")

# Rush hour: weekdays 7-9am and 4-7pm.
is_weekday = ~df["Weekday"].isin(["Saturday", "Sunday"])
df["Rush_Hour"] = is_weekday & (df["Hour"].between(7, 8) | df["Hour"].between(16, 18))

# 8. OUTLIERS (reported, not removed) ---------------------------------------
# Distance and Duration are skewed: many outliers are real (long closures), so
# we keep them and use log scales / medians in charts instead.
for col in ["Distance(mi)", "Duration_min"]:
    q1, q3 = df[col].quantile([.25, .75])
    hi = q3 + 1.5 * (q3 - q1)
    note("Outliers", f"{col}: {(df[col] > hi).sum():,} above IQR fence ({hi:.1f})", "kept (real events); use log scale/median")
zero = (df["Distance(mi)"] == 0).sum()
note("Distance", f"{zero:,} accidents with 0 mi affected road", "kept (point incidents)")

# 9. SAVE -------------------------------------------------------------------
df.to_csv(out, index=False)
pd.DataFrame(log, columns=["Step", "Found", "Action"]).to_csv(out.replace(".csv", "_log.csv"), index=False)
print(f"\nSaved {len(df):,} rows x {df.shape[1]} columns -> {out}")
