# California Road Accidents, 2022-2023

An interactive dashboard that shows **when, where and why** road accidents disrupt traffic in California. It covers 450,472 accident records from January 2022 to March 2023 and was built for the course CCS3133 Information Visualisation.

**[Open the live dashboard](https://ca-accidents-dashboard.streamlit.app/)**

> The free hosting puts the app to sleep after a period of inactivity. If you see a "Zzzz" page, press the blue button and wait about a minute.

![Dashboard overview](screenshot-1-overview.jpg)

## What it answers

The dashboard has three pages, **When**, **Where** and **Why**. A sidebar filters every page at once by date range, severity (1 = least traffic impact, 4 = most), county and weather.

| Headline figure | Value |
| --- | --- |
| Accidents in the dataset | 450,472 |
| Median accident duration | 100 minutes |
| Share with severity 3 or 4 | 3.5% |
| Share during weekday rush hours | 26.7% |

## Key findings from the When page

- Weekday accidents peak during the commute, at 7-8 am and 3-6 pm. Weekends are flatter.
- Friday is the busiest day and Sunday is the quietest.
- Accidents per day peak in April 2022 at about 1,460.
- Most accidents last under three hours, but a long tail of lengthy incidents pulls the average above the median.

![Accidents by weekday and hour](screenshot-2-weekday-hour.jpg)

![Monthly trend and accident duration](screenshot-3-monthly-trend-duration.jpg)

## Data

The data comes from the US Accidents dataset (Moosavi et al., 2019), March 2023 version, downloaded from Kaggle. The dashboard uses California records from 1 January 2022 onward, which leaves 450,472 rows after cleaning.

Two caveats are stated in the app itself. Per-day averages are used because October 2022 and March 2023 are only partly covered. Two of the three underlying data sources stop after September 2022. Severity measures traffic delay, not injuries.

The dataset is licensed CC BY-NC-SA 4.0, so this project is for non-commercial use.

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Repository contents

| Path | Purpose |
| --- | --- |
| `app.py` | The Streamlit dashboard |
| `dashboard_data.parquet` | The slim, cleaned data the app reads |
| `prep_data.py` | Builds the parquet file from the cleaned CSV |
| `pipeline/` | `make_sample.py`, `clean.py`, `eda1.py` and `eda2.py` rebuild the data from the original download and produce the exploratory charts |
| `.streamlit/` | App configuration |

## Author

Abdalfatah S. A. Salhab
