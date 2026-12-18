# Evaluation Agent Instructions

- Read root `AGENTS.md`, `docs/EVALUATION_PLAN.md`, `docs/RESULTS_FORMAT.md` and `docs/TRACEABILITY_MATRIX.md`.
- K/L speed-versus-recall evaluation against exact search is mandatory.
- Use precomputed held-out query embeddings and the same frozen gallery/query set for all configurations and exact baseline.
- C++ executes LSH and exact identification; Python may orchestrate runs and aggregate/display returned metrics, but must not reimplement search.
- Keep ground-truth Person IDs out of C++ requests and predicted Union-Find groups; join labels only in evaluation.
- Use D-042..D-045's approved K/L grid, seeds, accepted-query source, repeats, timing/storage/statistics and validation Pareto rule. Do not invent numeric performance targets or identity thresholds.
- Record Candidate Recall@5, final Top-5 neighbour overlap and Top-1 neighbour overlap separately from person Top-1 accuracy, timing, speedup, candidates, comparisons, build time and accounted C++ storage. Person accuracy and pairwise cluster truth metrics remain blocked without verified Person IDs; D-051 permits unlabeled component-size statistics.
- Save raw observations/manifests, derive summary tables/charts from raw data and report all runs honestly.
