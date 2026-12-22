# Report outline (use the 8 areas from the assignment)
0. Title, names, dataset citation, link to repo
1. Introduction – dataset, how records arrive, the 4 questions
2. Architecture diagram + short explanation of each component's purpose
3. **Data and KDD** – table of the 5 stages; cleaning report screenshot; missing data %
4. **MongoDB** – document structure, why `ts` is indexed/unique, CRUD, projection, sort, aggregation, explain screenshots
5. **Pig Latin and MongoDB** – script explained line by line; run screenshot; results stored in `pig_hourly`; Pig vs aggregation comparison
6. **Services and APIs** – endpoint table, responsibilities, Swagger screenshots
7. **Containers and Compose** – Dockerfile choices, compose file, `docker compose ps`
8. **Nginx gateway** – config, routing, why only Nginx is public
9. **Kubernetes** – manifests, `kubectl get all`, secret handling, public URL
10. **Online platform** – what is hosted, public address screenshot
11. **Findings** – answer each question with numbers from your real data (peak hours, correlation with temperature, etc.)
12. **Limitations** – data is historic and replayed (not truly live); one location; sensor drift/calibration; large share of missing CO values; sentinel -200 handling; hourly resolution; batch snapshot vs live difference; replay faster than real time; free-tier hosting sleeps; Atlas open network access
13. References (dataset citation, tool docs)

## Screenshot checklist
- [ ] cleaning report  - [ ] docker compose ps  - [ ] count growing while streaming
- [ ] mongosh: findOne, projection+sort, getIndexes, explain, aggregate, update, delete
- [ ] Swagger /api/docs and /analysis/docs  - [ ] /analysis/summary
- [ ] Pig script + POST /pig/run + pig_hourly collection + /compare
- [ ] port 8000 unreachable vs 8080 working  - [ ] nginx config
- [ ] kubectl get pods,svc  - [ ] kubectl create secret command  - [ ] service URL in browser
- [ ] Atlas collection  - [ ] public https address working

## 5-minute video script
- 0:00–0:30 Goal, dataset, questions
- 0:30–1:15 Architecture diagram walk-through
- 1:15–2:15 Live demo: `docker compose up`, start replayer, count growing through Nginx
- 2:15–3:00 MongoDB: one query + one aggregation
- 3:00–3:45 Pig run and the compare endpoint
- 3:45–4:30 Kubernetes pods + the public online URL
- 4:30–5:00 Findings and limitations (one sentence each)
Tip: record with OBS or Zoom, practise once, and have all terminals ready beforehand. If both teammates are in the team, split the sections.
