"""Step 1: keep only California accidents that started on or after 1 Jan 2022.
Input : US_Accidents_March23.csv (original Kaggle download, 7,728,394 rows)
Output: accidents_sample.csv (450,472 rows) - the input of clean.py
Run   : python make_sample.py path/to/US_Accidents_March23.csv
"""
import sys
import pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "US_Accidents_March23.csv"
parts, total = [], 0
for chunk in pd.read_csv(src, chunksize=500_000, low_memory=False):
    total += len(chunk)
    start = pd.to_datetime(chunk["Start_Time"], format="mixed", errors="coerce")
    parts.append(chunk[(chunk["State"] == "CA") & (start >= "2022-01-01")])
out = pd.concat(parts)
out.to_csv("accidents_sample.csv", index=False)
print(f"Read {total:,} rows, kept {len(out):,} -> accidents_sample.csv")
