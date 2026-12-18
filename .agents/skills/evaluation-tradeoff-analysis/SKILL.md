---
name: evaluation-tradeoff-analysis
description: Run reproducible K/L sweeps comparing C++ random-hyperplane LSH with exact search using precomputed embeddings.
---

1. Read `docs/EVALUATION_PLAN.md`, `docs/RESULTS_FORMAT.md`, `docs/TRACEABILITY_MATRIX.md` and accepted decisions.
2. Use precomputed held-out query embeddings (confirmed) and the same frozen gallery/query set for every LSH configuration and exact baseline.
3. Use D-042's approved K/L grid, seeds, accepted-query source and benchmark r=5, D-043's timing/repeat protocol, D-044's storage/arithmetic/run order and D-045's validation Pareto and optimized-build preflight rules. A single runtime default still needs a later user-approved quality/speed preference; do not invent numeric performance pass targets.
4. Use D-041's approved independent Gaussian `N(0,I_128)` hyperplanes and packed bit order with D-042's K/L grid and seeds. Do not claim the distribution is empirically optimal for the subset.
5. C++ executes LSH and exact identification; Python only orchestrates experiments and aggregates/displays results.
6. Keep ground-truth Person IDs outside engine requests and predicted clusters.
7. Report D-042 Candidate Recall@5, final exact-neighbour Top-5 overlap and Top-1 neighbour overlap separately. Report Top-1 Person ID accuracy only when verified identity truth is available.
8. Measure C++ query time within D-043's search-function boundary and index build from hyperplane generation through readiness; keep all raw query times, warm-ups and D-044 execution order. Report median-ratio speedup, candidates, cosine comparisons and D-044 accounted C++ storage with its exclusions; keep embedding/API/IPC overhead separate.
9. Preserve per-query raw observations and full run manifests.
10. Generate summary tables and labeled plots; interpret K/L trends, accounted storage, variance and cases LSH is slower than exact. Show D-045's validation Pareto frontier and assess any later selected setting on final test without retuning.
11. Report all runs honestly; no invented, cherry-picked or hidden results.
