"""Creates a FAKE dataset with the same shape as clean.csv so you can test the
whole system before downloading the real data. Do NOT submit results from this."""
import csv, math, random
from datetime import datetime, timedelta

random.seed(1)
t = datetime(2004, 3, 10, 18, 0, 0)
with open("data/clean.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["timestamp", "co", "temperature", "humidity", "benzene"])
    for _ in range(2000):
        h = t.hour
        co = max(0.2, 1.5 + 1.5 * math.exp(-((h - 8) ** 2) / 6) + 2 * math.exp(-((h - 19) ** 2) / 6) + random.gauss(0, 0.3))
        temp = 12 + 8 * math.sin((h - 9) / 24 * 2 * math.pi) + random.gauss(0, 1)
        hum = 50 - 15 * math.sin((h - 9) / 24 * 2 * math.pi) + random.gauss(0, 3)
        ben = max(0.5, co * 3 + random.gauss(0, 1))
        row = [t.strftime("%Y-%m-%dT%H:%M:%S")]
        for v in (co, temp, hum, ben):
            row.append("" if random.random() < 0.08 else round(v, 2))
        w.writerow(row)
        t += timedelta(hours=1)
print("Wrote data/clean.csv (synthetic)")
