# Evaluation Agent Instructions

- Read root `AGENTS.md`, `docs/EVALUATION_PLAN.md`, `docs/RESULTS_FORMAT.md` and `docs/TRACEABILITY_MATRIX.md`.
- K/L speed-versus-recall evaluation against exact search is mandatory.
- Use precomputed held-out query embeddings and the same frozen gallery/query set for all configurations and exact baseline.
- C++ executes LSH and exact identification; Python may orchestrate runs and aggregate/display returned metrics, but must not reimplement search.
- Keep ground-truth Person IDs out of C++ requests and predicted Union-Find groups; join labels only in evaluation.
- Do not choose K/L grid, seeds, repeats, query count, thresholds or acceptance numbers without approval.
- Record candidate Recall@r, final neighbour Top-r overlap, person Top-1 accuracy, timing, speedup, candidates, comparisons, build time and memory where measurable.
- Save raw observations/manifests, derive summary tables/charts from raw data and report all runs honestly.
