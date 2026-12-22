# Build context is the project root (needs data/clean.csv)
FROM python:3.12-slim
WORKDIR /app
COPY replayer/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY replayer/replay.py .
COPY data/clean.csv /data/clean.csv
CMD ["python", "replay.py"]
