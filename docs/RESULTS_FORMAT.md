# Experiment Result Artifacts and Display

**Mandatory:** K/L speed-recall analysis against exact search. Query embeddings are precomputed, as confirmed by the user.

## Required logical outputs

1. **Run manifest:** Kaggle source/resource identifier, dataset subset/split, actual gallery/query counts, verified identity-label source or explicit `unavailable` status, embedding model/version, d=128, hyperplane distribution, K/L grid, RNG seeds, repeats, warm-ups, timing boundary, memory method and machine/compiler/build details.
2. **Raw observations:** one record per query/configuration/seed/repeat/mode with result Face IDs, query time, candidate count, cosine comparisons, build time and measured memory as relevant; include verified Person ID labels only in separate evaluation data when available.
3. **Summary table:** one row per K/L with Candidate Recall@r, final Top-r neighbour recall vs exact, LSH/exact query latency, speedup, candidate count, comparisons, index build time and memory where measured. Add Top-1 person accuracy only with verified identity truth; otherwise show a blocked status, never a fabricated value.
4. **Charts:** recall vs query time or speedup; recall over K/L; query time/speedup over K/L. Exact search is the reference line/value where appropriate.
5. **Written interpretation:** impact of K and L, observed speed/recall trade-offs, index/memory costs, result variance, cases where LSH is slower than exact, and best configuration under the predeclared criterion.
6. **Cluster output/report:** Union-Find component/group data and approved group-quality metrics compared with Person ID labels held out from the algorithm where verified labels exist; otherwise mark ground-truth quality evaluation blocked.
7. **Unknown-person validation/report:** when verified labels permit, record in-gallery/out-of-gallery split, threshold-selection method and false-identification/rejection outcomes separately from neighbour recall and person Top-1 accuracy. If labels are unavailable, mark these metrics blocked rather than inventing them.

## Required metric distinctions

- Candidate Recall@r: how many exact top-r face IDs exist in the LSH candidate set.
- Final Neighbour Recall@r: overlap of LSH final top-r face IDs with exact top-r face IDs.
- Top-1 Person Identification Accuracy: Person ID of the top-ranked face matches verified query truth. Requires a valid identity mapping; absent labels block the metric but do not block separately approved neighbour recall.
- These do not mean the same thing; report separately.

## Required chart quality

- Axis labels and units.
- K/L labels for every setting.
- Identify median/mean/p95 or other approved statistic.
- State exact baseline and metric formula.
- No synthetic/illustrative data in dataset result charts; clearly label toy/unit-test data.
- Captions/report must link to run ID, dataset split, seed and environment.

## Proposed folder layout (not final until approved)

```text
results/
├── manifests/
├── raw/
├── summaries/
├── charts/
├── clusters/
└── reports/
```

## Potential raw fields

`run_id, query_id, mode, K, L, distribution, seed, repeat, recall_candidate_at_r, recall_final_at_r, top1_person_correct, query_time_us, candidate_count, cosine_comparisons, index_build_time_ms, index_memory_bytes, env_id` plus enough result IDs/labels to recompute metrics. Include only fields measured and validated.
