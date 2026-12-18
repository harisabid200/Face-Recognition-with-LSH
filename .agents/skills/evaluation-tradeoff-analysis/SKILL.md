---
name: evaluation-tradeoff-analysis
description: Run reproducible K/L sweeps comparing C++ random-hyperplane LSH with exact search using precomputed embeddings.
---

1. Read `docs/EVALUATION_PLAN.md`, `docs/RESULTS_FORMAT.md`, `docs/TRACEABILITY_MATRIX.md` and accepted decisions.
2. Use precomputed held-out query embeddings (confirmed) and the same frozen gallery/query set for every LSH configuration and exact baseline.
3. Ask before selecting K/L grid, random seeds, repeats, query count, r, timing statistic or acceptance threshold.
4. Use D-041's approved independent Gaussian `N(0,I_128)` hyperplanes and packed bit order; seek approval for the concrete benchmark K/L grid and seed values. Do not claim the distribution is empirically optimal for the subset.
5. C++ executes LSH and exact identification; Python only orchestrates experiments and aggregates/displays results.
6. Keep ground-truth Person IDs outside engine requests and predicted clusters.
7. Report Candidate Recall@r, final exact-neighbour Top-r overlap and Top-1 Person ID accuracy separately.
8. Measure C++ query time, speedup, candidates, cosine comparisons, index build time and memory where measurable; keep embedding/API/IPC overhead separate.
9. Preserve per-query raw observations and full run manifests.
10. Generate summary tables and labeled plots; interpret K/L trends, memory, variance and cases LSH is slower than exact.
11. Report all runs honestly; no invented, cherry-picked or hidden results.
