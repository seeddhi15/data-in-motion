"""API service: receives the stream of records and offers CRUD access to MongoDB."""
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=5000)
col = client[os.getenv("MONGO_DB", "airquality")]["readings"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    for _ in range(15):  # wait for MongoDB to be ready
        try:
            col.create_index([("ts", ASCENDING)], unique=True)  # index + no duplicates
            break
        except Exception as e:
            print("Waiting for MongoDB...", e)
            time.sleep(2)
    yield


app = FastAPI(title="Ingest & Query API", root_path=os.getenv("ROOT_PATH", ""), lifespan=lifespan)


class Reading(BaseModel):
    ts: datetime
    co: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    benzene: Optional[float] = None


def oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except InvalidId:
        raise HTTPException(400, "Invalid id")


@app.get("/health")
def health():
    client.admin.command("ping")
    return {"status": "ok"}


@app.post("/records", status_code=201)          # CREATE
def create(r: Reading):
    doc = r.model_dump()
    doc["hour"] = r.ts.hour                      # transformation: hour of day
    doc["received_at"] = datetime.now(timezone.utc)
    try:
        res = col.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "A record with this timestamp already exists")
    return {"id": str(res.inserted_id)}


@app.get("/records")                             # READ (projection, sort, filter)
def read(limit: int = Query(20, ge=1, le=500), newest_first: bool = True,
         start: Optional[datetime] = None, end: Optional[datetime] = None):
    q = {}
    if start or end:
        q["ts"] = {}
        if start:
            q["ts"]["$gte"] = start
        if end:
            q["ts"]["$lte"] = end
    cur = col.find(q, {"received_at": 0}).sort("ts", DESCENDING if newest_first else ASCENDING).limit(limit)
    out = []
    for d in cur:
        d["_id"] = str(d["_id"])
        out.append(d)
    return out


@app.get("/records/count")
def count():
    return {"count": col.count_documents({})}


@app.put("/records/{record_id}")                 # UPDATE
def update(record_id: str, r: Reading):
    new = r.model_dump()
    new["hour"] = r.ts.hour
    res = col.update_one({"_id": oid(record_id)}, {"$set": new})
    if res.matched_count == 0:
        raise HTTPException(404, "Not found")
    return {"updated": True}


@app.delete("/records/{record_id}")              # DELETE
def delete(record_id: str):
    res = col.delete_one({"_id": oid(record_id)})
    if res.deleted_count == 0:
        raise HTTPException(404, "Not found")
    return {"deleted": True}
