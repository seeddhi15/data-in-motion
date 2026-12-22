# Data in Motion – Beginner step-by-step guide

**Project idea:** hourly air-quality readings (UCI Air Quality dataset) are *replayed* as a live stream into an API, stored in MongoDB, analysed with MongoDB aggregations and a Pig Latin batch job, and exposed through an Nginx gateway. Everything runs in containers (Docker Compose, then Kubernetes), and part of it is hosted online.

```
replayer --> [Nginx :8080] --/api/-------> api service ------\
                           \--/analysis/-> analysis service --+--> MongoDB
                                             (MongoDB aggregation + Pig Latin)
```

Questions the project investigates (put these in your report):
1. At which hours of the day is carbon monoxide (CO) highest?
2. Does the hourly CO pattern move together with temperature?
3. How much data is missing, and what does that limit us from concluding?
4. Does a batch result (Pig) agree with a live MongoDB aggregation, and how do they differ in time?

---
## STEP 0 – Install the tools (one time)
- Docker Desktop (includes Compose) – https://www.docker.com/products/docker-desktop
- minikube + kubectl (or enable Kubernetes in Docker Desktop) – https://minikube.sigs.k8s.io
- Python 3.10+ and `pip install pandas numpy requests`
- Git, plus free accounts on **GitHub**, **MongoDB Atlas**, **Render**

Check: `docker --version`, `docker compose version`, `kubectl version --client`, `python --version`

## STEP 1 – Data and KDD (Area 1)
1. Download **Air Quality** from the UCI repository: https://archive.ics.uci.edu/dataset/360/air+quality (Citation: De Vito et al., 2008, *On field calibration of an electronic nose for benzene estimation in an urban pollution monitoring scenario*, Sensors and Actuators B 129(2)). Unzip, put `AirQualityUCI.csv` in `data/`.
2. Run: `python data/prep_data.py data/AirQualityUCI.csv` → creates `data/clean.csv` and prints a **cleaning report. Screenshot it.**
3. No dataset yet? `python data/make_sample_data.py` creates FAKE data to test the system. Never report findings from it.

Map the KDD stages to what you did in the report:
| KDD stage | What we did |
|---|---|
| Selection | Kept date, time, CO, benzene, temperature, humidity |
| Cleaning | `-200` is the "missing" marker, so converted to null; removed empty rows and duplicates |
| Transformation | Built one ISO timestamp, sorted by time, added `hour` field on ingestion |
| Analysis | Averages per hour, peak days, Pig vs MongoDB comparison |
| Interpretation | Your written conclusions + limitations (see docs/REPORT_AND_VIDEO.md) |

## STEP 2 – Run it locally with Docker Compose (Area 5)
```
cp .env.example .env          # Windows: copy .env.example .env  – then edit the password
docker compose up --build -d
docker compose ps             # screenshot: all containers running
```
Start the stream (historic data replayed in time order, 20 records/second):
```
docker compose --profile replay up --build replayer
```
Leave it running in one terminal. In a browser/another terminal, watch the data arrive:
```
curl http://localhost:8080/api/records/count     # run it twice – the number grows
curl http://localhost:8080/api/records?limit=3
```
(Use REPLAY_DELAY=0.5 for a slower stream, or REPLAY_LIMIT=500 for a short one – set them under `replayer.environment` in docker-compose.yml.)

## STEP 3 – MongoDB (Area 2)
Open the shell (replace user/password with your .env values):
```
docker compose exec mongo mongosh -u appuser -p YourPassword --authenticationDatabase admin airquality
```
Run each command and screenshot the result:
```js
db.readings.findOne()                                            // document model
db.readings.find({}, {_id:0, ts:1, co:1}).sort({ts:-1}).limit(5) // projection + sort
db.readings.find({co:{$gt:6}}).count()                           // filter
db.readings.getIndexes()                                         // unique index on ts
db.readings.find({ts:{$gte:ISODate("2004-04-01")}}).explain("executionStats")  // index usage
db.readings.aggregate([{$match:{co:{$ne:null}}},{$group:{_id:"$hour",avg:{$avg:"$co"}}},{$sort:{_id:1}}])
db.readings.updateOne({co:null},{$set:{note:"test"}})            // update
db.readings.deleteOne({note:"test"})                             // delete
```
CRUD through the API is also available at http://localhost:8080/api/docs (POST, GET, PUT, DELETE) – screenshot it.

## STEP 4 – Pig Latin + MongoDB (Area 3)
1. `curl -X POST http://localhost:8080/analysis/pig/run`  
   (exports MongoDB → CSV → runs `analysis/pig/hourly.pig` in local mode → writes the `pig_hourly` collection)
2. `curl http://localhost:8080/analysis/pig/results`
3. `curl http://localhost:8080/analysis/hourly` (MongoDB aggregation)
4. `curl http://localhost:8080/analysis/compare` (side-by-side)
5. Screenshot the Pig script, the run response, the `pig_hourly` collection in mongosh, and the compare output.

Discuss in the report: Pig reads a **snapshot** exported at one moment, MongoDB aggregation is **live**. If the stream is still running, counts differ – that is the point of the comparison. Re-run Pig after the stream finishes and they should match. Also explain when each is a better fit (batch over big exported files vs. interactive queries).

## STEP 5 – Services and APIs (Area 4)
- **api** (port 8000): receives stream, CRUD on readings, creates the unique index on `ts`.
- **analysis** (port 8001): aggregations, Pig batch job, comparison, data-quality summary.
Show Swagger pages `/api/docs` and `/analysis/docs`, plus `/analysis/summary` and `/analysis/daily-peaks`. Explain why two services: the API must stay fast for incoming data, while the analysis service holds the heavy Java/Pig dependency and slow jobs.

## STEP 6 – Nginx gateway (Area 6)
Only Nginx publishes a port (8080). `api` and `analysis` use `expose` only, so they are unreachable from outside. Show `nginx/default.conf`, then explain: routing by path (`/api/` → api, `/analysis/` → analysis), proxy headers, longer timeout for Pig. Prove it: `curl http://localhost:8000` fails (not published) but `http://localhost:8080/api/health` works.

## STEP 7 – Kubernetes (Area 7)
```
minikube start
# build images straight into minikube's Docker
minikube image build -t data-in-motion/api:1.0 ./api
minikube image build -t data-in-motion/analysis:1.0 ./analysis
minikube image build -t data-in-motion/replayer:1.0 -f replayer/Dockerfile .

# secrets are created from the command line, never stored in files
kubectl create secret generic app-secrets \
  --from-literal=MONGO_USER=appuser \
  --from-literal=MONGO_PASSWORD=YourPassword \
  --from-literal=MONGO_URI='mongodb://appuser:YourPassword@mongo:27017/?authSource=admin'
kubectl create configmap nginx-conf --from-file=default.conf=nginx/default.conf

kubectl apply -f k8s/mongo.yaml -f k8s/api.yaml -f k8s/analysis.yaml
kubectl apply -f k8s/nginx.yaml
kubectl get pods,svc          # screenshot (wait until all are Running)
kubectl apply -f k8s/replayer-job.yaml
kubectl logs job/replayer -f
minikube service nginx --url  # open this URL + /api/health and /analysis/summary
```
(If `minikube image build` fails on your version, use `eval $(minikube docker-env)` and `docker build -t ...` instead; on Windows PowerShell: `& minikube -p minikube docker-env --shell powershell | Invoke-Expression`.)
Screenshots: `kubectl get all`, `kubectl describe pod <api-pod>` (shows env from secret, not values), service URL working.

## STEP 8 – Online platform (Area 8)
Goal: something reachable from a public address. Recommended: **Atlas for the database + Render for the API**.
1. **MongoDB Atlas** → create free M0 cluster → Database Access: create a user → Network Access: allow `0.0.0.0/0` (acceptable for a coursework demo; explain the risk) → Connect → copy the connection string.
2. Push this project to a **private GitHub repo** (`.env` is git-ignored).
3. **Render** → New → Web Service → connect repo → Runtime: Docker, Root Directory: `api`. Add environment variable `MONGO_URI` = your Atlas string (set in the Render dashboard, not in code). Deploy. You get `https://something.onrender.com`.
4. Check `https://something.onrender.com/health` and `/docs`; screenshot with the address bar visible.
5. Stream into the online system from your laptop:  
   `API_URL=https://something.onrender.com CSV_PATH=data/clean.csv python replayer/replay.py`  
   (PowerShell: `$env:API_URL="https://..."; $env:CSV_PATH="data/clean.csv"; python replayer/replay.py`)
6. Show the data in the Atlas "Browse Collections" page. Optionally deploy `analysis` the same way (Root Directory `analysis`).
Note: Render free instances sleep after inactivity; the first request can take about a minute.

## STEP 9 – Secrets checklist (requirement)
- `.env` is in `.gitignore`; only `.env.example` is committed.
- No passwords in Dockerfiles or images (they come in as environment variables at run time).
- Kubernetes: secret created with `kubectl create secret`, referenced via `secretKeyRef`.
- Online: variables set in Render/Atlas dashboards.

## STEP 10 – Report and video
See `docs/REPORT_AND_VIDEO.md` (outline, screenshot checklist, 5-minute video script) and `docs/ARCHITECTURE.md` (diagram to redraw in draw.io).

## Troubleshooting
| Problem | Fix |
|---|---|
| `replayer` build fails: clean.csv not found | Run Step 1 first |
| API crash-loops with auth error | `docker compose down -v`, fix `.env`, up again (Mongo only reads credentials the first time its volume is created) |
| Password with `@ : /` breaks the URI | Use letters and digits only |
| Pig run returns 500 | Read the `detail` text in the response; check `docker compose logs analysis` |
| Port 8080 busy | Change `"8080:80"` in docker-compose.yml |
| Pods `ImagePullBackOff` | Images were not built inside minikube (see Step 7 note) |
