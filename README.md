# California Road Accidents Dashboard

Interactive Streamlit dashboard (3 pages: When / Where / Why, with sidebar filters) built for the course CCS3133 Information Visualisation.

**Live dashboard:** _add the Streamlit Cloud link here after deploying_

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
- `pipeline/` - scripts that rebuild the data from the original download: `make_sample.py` (California filter and sample), `clean.py` (pre-processing, logs every step), `eda1.py`, `eda2.py` (exploratory charts)
