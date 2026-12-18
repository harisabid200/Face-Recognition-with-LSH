---
name: lsh-face-search
description: Implement the project's custom C++ random-hyperplane LSH, exact baseline, candidate ranking and Union-Find photo grouping.
---

- Read root `AGENTS.md`, `docs/ALGORITHMS.md`, `docs/DSA_DESIGN.md`, `docs/COMPLEXITY.md` and `docs/CLUSTERING_PLAN.md`.
- Use d=128; K is hyperplanes/bits per table; L is number of independent tables.
- Keep C++ search/index input generic to approved stable Face ID + 128-D embeddings, without CelebA-specific filenames or annotation columns. Verified Person IDs are optional evaluation metadata and never prediction inputs.
- Each table has independent D-041 Gaussian `N(0,I_128)` hyperplanes. Use the approved caller-seeded C++ generator/draw order and hyperplane-j-to-packed-bit-j mapping; D-042 fixes benchmark seeds {1,2,3}.
- Sign rule: dot < 0 => 0; dot >= 0 => 1.
- Query exact matching buckets only; deduplicate Face IDs.
- Rank candidates by cosine similarity in the custom Max Heap.
- Keep exact all-gallery cosine search in C++ as baseline with matching score/tie semantics.
- Implement custom Union-Find for grouping; do not use Person ID labels to generate predicted clusters.
- Make K/L configurable and run only the approved grid.
- For grouping candidate pairs, D-046 approves unordered distinct gallery-index pairs from shared LSH buckets in one fixed index, canonicalized and deduplicated with a custom structure. D-047 scores each unique pair once with search cosine and unions only finite scores `>=` configurable tau. D-048 requires explicit finite tau in `[-1,1]` for unlabeled grouping with no default; components are predicted/unverified and missing tau leaves search available without grouping. Rebuild components when K/L/seed changes; identity-aware calibration remains open.
- D-049 builds and publishes a complete component set once after the static accepted-gallery LSH index, keyed by gallery manifest/K/L/seed/tau. Any key change rebuilds from singleton state; never expose a partial component set. D-051 fails startup without `READY` if a requested build fails.
- D-051 applies one shared direct binary64 cosine to LSH, exact and pair scoring, rejecting zero norm/non-finite intermediates and clamping only overshoot within `1e-12` of ±1.
- D-050 selects the top-ranked gallery Face ID's component for LSH/exact raw search and returns all members once in frozen gallery order. Never union the query; D-052 service confidence/rejection decides identified-group display and marks unlabeled candidate groups unverified. A corrupt component for a valid top hit is an error.
- Derive complexity from actual custom structures, deduplication and heap strategy.
- Do not implement LSH/exact ranking in Python.
