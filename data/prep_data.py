"""KDD steps: SELECT -> CLEAN -> TRANSFORM for the UCI Air Quality dataset.
Usage: python data/prep_data.py data/AirQualityUCI.csv
Output: data/clean.csv (time-ordered, one row per hour)
"""
import sys
import numpy as np
import pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "data/AirQualityUCI.csv"

# SELECT: keep only the columns needed for the project questions
df = pd.read_csv(src, sep=";", decimal=",",
                 usecols=["Date", "Time", "CO(GT)", "C6H6(GT)", "T", "RH"])
print(f"Raw rows read: {len(df)}")

# CLEAN: drop empty trailing rows, turn the -200 'missing' marker into real nulls
df = df.dropna(subset=["Date", "Time"])
df = df.replace(-200, np.nan)

# TRANSFORM: build one proper timestamp, rename columns, sort by time
df["timestamp"] = pd.to_datetime(df["Date"] + " " + df["Time"], format="%d/%m/%Y %H.%M.%S")
df = df.rename(columns={"CO(GT)": "co", "C6H6(GT)": "benzene",
                        "T": "temperature", "RH": "humidity"})
df = df[["timestamp", "co", "temperature", "humidity", "benzene"]].sort_values("timestamp")
df = df.drop_duplicates(subset="timestamp")

print("\n--- Cleaning report (put this in your report) ---")
print(f"Rows kept: {len(df)}")
print(f"Time range: {df['timestamp'].min()} -> {df['timestamp'].max()}")
print("Missing values per column:")
print(df.isna().sum())
print((df.isna().mean() * 100).round(1).astype(str) + " %")

df["timestamp"] = df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S")
df.to_csv("data/clean.csv", index=False)
print("\nWrote data/clean.csv")
