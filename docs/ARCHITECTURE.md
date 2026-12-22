# Architecture diagram (redraw it in draw.io / diagrams.net for the report)

```mermaid
flowchart LR
  CSV[(clean.csv<br/>historic data)] --> R[Replayer<br/>streams in time order]
  R -->|POST /records| N
  U[User / browser / curl] --> N
  subgraph LOCAL: Docker Compose then Kubernetes
    N[Nginx gateway :8080<br/>public entry point]
    N -->|/api/| A[API service :8000<br/>ingest + CRUD]
    N -->|/analysis/| S[Analysis service :8001<br/>aggregations + Pig runner]
    A --> M[(MongoDB :27017<br/>readings)]
    S --> M
    S -->|1 export CSV| P[[Pig Latin local mode<br/>hourly.pig]]
    P -->|2 results| S
    S -->|3 store pig_hourly| M
  end
  subgraph ONLINE
    RA[API on Render] --> AT[(MongoDB Atlas)]
  end
  R -.->|optional: stream online| RA
```
Show in the diagram: where data arrives (replayer → Nginx → API → MongoDB), what is local vs online, and where the Pig step sits (inside the analysis service: export → Pig → import).
