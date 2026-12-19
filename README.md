# California Road Accidents Dashboard

Interactive Streamlit dashboard (3 pages: When / Where / Why, with sidebar filters) built for the course CCS3133 Information Visualisation.

**Live dashboard:** https://ca-accidents-dashboard.streamlit.app/

## Data
US Accidents (Moosavi et al., 2019), countrywide traffic accident dataset, March 2023 version.
Original download: https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents
This dashboard uses California records from 1 Jan 2022 onward (450,472 rows after cleaning).

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

## Files
- `app.py` - the dashboard
- `dashboard_data.parquet` - slim cleaned data used by the app
- `prep_data.py` - builds the parquet from the cleaned CSV
- In `pipeline/`: `make_sample.py`, `clean.py`, `eda1.py`, `eda2.py` - scripts that rebuild the data from the original download: filter California and sample, pre-process (logs every step), and make the exploratory charts

## Author
Abdalfatah S. A. Salhab
