"""Replays historic records, in time order, to the API as if they were arriving live."""
import csv
import os
import time

import requests

API_URL = os.getenv("API_URL", "http://localhost:8080/api").rstrip("/")
CSV_PATH = os.getenv("CSV_PATH", "/data/clean.csv")
DELAY = float(os.getenv("REPLAY_DELAY", "0.05"))   # seconds between records
LIMIT = int(os.getenv("REPLAY_LIMIT", "0"))        # 0 = all rows


def num(v):
    return float(v) if v not in ("", None) else None


s = requests.Session()
for _ in range(30):  # wait until the API answers
    try:
        if s.get(f"{API_URL}/health", timeout=3).ok:
            break
    except requests.RequestException:
        pass
    print("Waiting for API...")
    time.sleep(2)

sent = dup = err = 0
with open(CSV_PATH) as f:
    for i, row in enumerate(csv.DictReader(f), 1):
        if LIMIT and i > LIMIT:
            break
        payload = {"ts": row["timestamp"], "co": num(row["co"]),
                   "temperature": num(row["temperature"]),
                   "humidity": num(row["humidity"]), "benzene": num(row["benzene"])}
        try:
            r = s.post(f"{API_URL}/records", json=payload, timeout=10)
        except requests.RequestException as e:
            err += 1
            print("Request failed:", e)
            time.sleep(1)
            continue
        if r.status_code == 201:
            sent += 1
        elif r.status_code == 409:
            dup += 1
        else:
            err += 1
            print("Error", r.status_code, r.text[:100])
        if i % 100 == 0:
            print(f"{i} rows processed (sent={sent}, duplicates={dup}, errors={err})")
        time.sleep(DELAY)
print(f"Done. sent={sent}, duplicates={dup}, errors={err}")
