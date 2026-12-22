"""Analysis service: MongoDB aggregations + Pig Latin batch job + comparison."""
import csv
import glob
import os
import subprocess
import tempfile
import time
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pymongo import MongoClient

client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=5000)
db = client[os.getenv("MONGO_DB", "airquality")]
readings = db["readings"]
pig_col = db["pig_hourly"]

app = FastAPI(title="Analysis Service", root_path=os.getenv("ROOT_PATH", ""))

FIELDS = ["co", "temperature", "humidity", "benzene"]

HOURLY_PIPELINE = [
    {"$match": {"co": {"$ne": None}}},
    {"$group": {"_id": "$hour", "n": {"$sum": 1}, "avg_co": {"$avg": "$co"},
                "max_co": {"$max": "$co"}, "avg_temp": {"$avg": "$temperature"}}},
    {"$sort": {"_id": 1}},
]


def r4(x):
    return None if x is None else round(x, 4)


def mongo_hourly():
    return [{"hour": d["_id"], "n": d["n"], "avg_co": r4(d["avg_co"]),
             "max_co": d["max_co"], "avg_temp": r4(d["avg_temp"])}
            for d in readings.aggregate(HOURLY_PIPELINE)]


@app.get("/health")
def health():
    client.admin.command("ping")
    return {"status": "ok"}


@app.get("/summary")
def summary():
    """Data quality overview: how much data, what period, how much is missing."""
    total = readings.count_documents({})
    if total == 0:
        return {"count": 0}
    first = readings.find_one(sort=[("ts", 1)])["ts"]
    last = readings.find_one(sort=[("ts", -1)])["ts"]
    miss = {"_id": None}
    for f in FIELDS:
        miss[f] = {"$sum": {"$cond": [{"$eq": ["$" + f, None]}, 1, 0]}}
    m = next(readings.aggregate([{"$group": miss}]))
    missing = {f: {"missing": m[f], "percent": round(100 * m[f] / total, 1)} for f in FIELDS}
    return {"count": total, "first_ts": first, "last_ts": last, "missing_values": missing}


@app.get("/hourly")
def hourly():
    """MongoDB aggregation: CO statistics per hour of day."""
    return mongo_hourly()


@app.get("/daily-peaks")
def daily_peaks(top: int = 5):
    """MongoDB aggregation: the days with the highest average CO."""
    pipe = [
        {"$match": {"co": {"$ne": None}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$ts"}},
                    "avg_co": {"$avg": "$co"}, "n": {"$sum": 1}}},
        {"$sort": {"avg_co": -1}},
        {"$limit": max(1, min(top, 50))},
    ]
    return [{"day": d["_id"], "avg_co": r4(d["avg_co"]), "n": d["n"]} for d in readings.aggregate(pipe)]


@app.post("/pig/run")
def run_pig():
    """Export from MongoDB -> run Pig Latin (local mode) -> store results in MongoDB."""
    started = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "export.csv")
        out = os.path.join(tmp, "pig_out")  # must NOT exist before Pig runs
        exported = 0
        with open(src, "w", newline="") as f:
            w = csv.writer(f)
            for d in readings.find({}, {"_id": 0}).sort("ts", 1):
                w.writerow([d["ts"].isoformat(), d["hour"]] +
                           ["" if d.get(k) is None else d[k] for k in FIELDS])
                exported += 1
        if exported == 0:
            raise HTTPException(409, "No data in MongoDB yet. Run the replayer first.")

        proc = subprocess.run(
            ["pig", "-x", "local", "-param", f"INPUT={src}", "-param", f"OUTPUT={out}",
             "/app/pig/hourly.pig"],
            cwd=tmp, capture_output=True, text=True, timeout=900)
        if proc.returncode != 0:
            raise HTTPException(500, detail=proc.stderr[-2000:])

        run_at = datetime.now(timezone.utc)
        rows = []
        for part in sorted(glob.glob(os.path.join(out, "part-*"))):
            with open(part) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    h, n, avg_co, max_co, avg_temp = line.split(",")
                    rows.append({"hour": int(h), "n": int(n), "avg_co": r4(float(avg_co)),
                                 "max_co": float(max_co),
                                 "avg_temp": r4(float(avg_temp)) if avg_temp else None,
                                 "run_at": run_at, "records_exported": exported})
    pig_col.delete_many({})
    if rows:
        pig_col.insert_many(rows)
    return {"records_exported": exported, "hours_written": len(rows),
            "seconds": round(time.time() - started, 1)}


@app.get("/pig/results")
def pig_results():
    return list(pig_col.find({}, {"_id": 0}).sort("hour", 1))


@app.get("/compare")
def compare():
    """Compare the Pig result (a snapshot) with a fresh MongoDB aggregation."""
    pig = {d["hour"]: d for d in pig_col.find({}, {"_id": 0})}
    if not pig:
        raise HTTPException(409, "No Pig results yet. Call POST /pig/run first.")
    mongo = {d["hour"]: d for d in mongo_hourly()}
    rows, max_diff, same_n = [], 0.0, True
    for h in sorted(mongo):
        m, p = mongo[h], pig.get(h)
        diff = abs(m["avg_co"] - p["avg_co"]) if p else None
        if diff is not None:
            max_diff = max(max_diff, diff)
        if not p or p["n"] != m["n"]:
            same_n = False
        rows.append({"hour": h, "mongo_avg_co": m["avg_co"], "pig_avg_co": p and p["avg_co"],
                     "mongo_n": m["n"], "pig_n": p and p["n"], "abs_diff": diff})
    first = next(iter(pig.values()))
    return {"pig_run_at": first["run_at"], "pig_records_exported": first["records_exported"],
            "identical": same_n and max_diff < 1e-3, "max_abs_diff": max_diff, "rows": rows}
