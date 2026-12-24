# Experiment Result Artifacts and Display

**D-123 current final coverage:** Six rows from three paired configurations `(4,1),(8,4),(16,16)`, seed 1, 100 accepted frozen queries per split, full gallery, 20 warm-ups and three repeats supersede the historical full-grid/three-seed output requirements below. Preserve query-level evidence, census, sidecars, provenance, audited summaries and charts; report limited coverage explicitly. No three-seed frontier is claimed.

**Mandatory:** K/L speed-recall analysis against exact search. Query embeddings are precomputed, as confirmed by the user.

## Required logical outputs

1. **Run manifest:** Kaggle source/resource identifier, dataset subset/split, actual gallery/query counts, verified identity-label source or explicit `unavailable` status, embedding model/version, d=128, hyperplane distribution, K/L grid, RNG seeds, repeats, warm-ups, timing boundary, D-044 accounted-storage method and exclusions, actual run order/failures and machine/compiler/build details.
2. **Raw observations:** one record per query/configuration/seed/repeat/mode with result Face IDs, C++ `algorithm_ns` query time, candidate count, cosine comparisons, build time and measured memory as relevant; include verified Person ID labels only in separate evaluation data when available. D-043 requires all three timed passes after 20 untimed warm-up queries per split/mode/configuration.

   D-120's opt-in local `SFRMEASURE,1` worker file supplies the same ready index's build/accounted-storage row and successful request-ID/mode/scratch rows. Join it to the unchanged stdout RESULT frames by request ID and mode, validate component sums and retain the raw file with the run manifest. D-121's exact-only startup index is recorded but excluded from the 60 LSH index measurements.
3. **Summary table:** one row per D-042 K/L setting with Candidate Recall@5, final Top-5 neighbour recall and Top-1 neighbour overlap vs exact, LSH/exact query median and D-044 nearest-rank p95 from per-query three-repeat medians, median-ratio speedup, candidate count, comparisons, index build time and accounted C++ storage by component/total. Show gallery and peak query scratch separately, validation/test separately and seed variation from {1,2,3}; exact timing is measured once per split and reused. Add Top-1 person accuracy only with verified identity truth; otherwise show a blocked status, never a fabricated value.
4. **Charts:** recall vs query time or speedup; recall over K/L; query time/speedup over K/L. Exact search is the reference line/value where appropriate.
5. **Written interpretation:** impact of K and L, observed speed/recall trade-offs, index/storage costs, result variance, cases where LSH is slower than exact, and D-045's validation Pareto frontier. Do not claim a universal best; a single runtime default requires a later user-approved quality/speed preference.
6. **Cluster output/report:** Union-Find component/group data include explicit tau and K/L/seed plus component count, singleton count, largest component and size distribution under D-051. Without verified labels, label components predicted/unverified and mark pairwise/mixed-identity truth metrics blocked. With valid labels joined only after prediction, report pairwise TP/FP/FN, precision/recall/F1 and mixed-identity component count; zero-denominator metrics are undefined with counts retained. Identity-aware tau calibration objective/split remain separate decisions; never infer Person IDs from components.
7. **Unknown-person validation/report:** when verified labels permit, record in-gallery/out-of-gallery split, threshold-selection method and false-identification/rejection outcomes separately from neighbour recall and person Top-1 accuracy. If labels are unavailable, mark these metrics blocked rather than inventing them.

## Required metric distinctions

- D-042 Candidate Recall@5: how many exact top-5 Face IDs exist in the LSH candidate set, divided by `min(5,n)` for accepted gallery size n.
- D-042 Final Neighbour Recall@5: overlap of LSH final top-5 Face IDs with exact top-5 Face IDs, divided by `min(5,n)`.
- D-042 Top-1 neighbour overlap: whether the LSH and exact first-ranked Face IDs match; this is not person accuracy.
- Top-1 Person Identification Accuracy: Person ID of the top-ranked face matches verified query truth. Requires a valid identity mapping; absent labels block the metric but do not block separately approved neighbour recall.
- These do not mean the same thing; report separately.

## Required chart quality

- Axis labels and units.
- K/L labels for every setting.
- Identify the D-043/D-044 median and nearest-rank p95 statistics and units.
- State exact baseline and metric formula.
- No synthetic/illustrative data in dataset result charts; clearly label toy/unit-test data.
- Captions/report must link to run ID, dataset split, seed and environment.
- Include D-045's three-seed validation frontier (mean Final Neighbour Recall@5 versus median C++ query time across seeds), all settings and seed variation. Final-test data assess outcomes only and never select a setting.

## Approved folder layout (D-122)

```text
results/
├── manifests/<run_id>.json
└── raw/<run_id>/
    ├── observations.csv
    ├── census.csv
    └── sidecars/<order>-<step>.measure
```

Task 15 creates only the manifest and raw files. Summary tables, charts, clusters and reports are later tasks. A run refuses existing manifest/raw paths and never overwrites a sidecar.

## Raw record schema (D-122)

`observations.csv` uses canonical ASCII/LF rows with columns:

`run_id, request_id, query_id, split, mode, k, l, distribution, seed, repeat, result_face_ids, recall_candidate_at_5, recall_final_at_5, top1_neighbor_overlap, top1_person_correct_if_verified, algorithm_ns, candidate_count, cosine_comparisons, index_build_ns, accounted_index_bytes, hyperplane_bytes, table_object_bytes, slot_bytes, node_bytes, key_bytes, bucket_bytes, gallery_storage_bytes, gallery_embedding_slot_bytes, gallery_metadata_slot_bytes, gallery_logical_face_id_chars, peak_query_scratch_bytes, env_id`

Each row is one timed query/configuration/seed/repeat/mode. LSH rows carry metrics and the matching D-120 index/gallery/query components; exact rows report `k=0,l=0,seed=0`, `distribution=not_applicable`, blank LSH-only metrics and blank startup-index columns. `top1_person_correct_if_verified` remains blank while verified labels are unavailable. `result_face_ids` stores ordered Face IDs separated by `;`.

`census.csv` keeps D-118 untimed census work separate with columns:

`run_id, request_id, query_id, split, k, l, distribution, seed, candidate_count, cosine_comparisons, algorithm_ns, peak_query_scratch_bytes, candidate_face_ids`

The manifest records dataset/source identifiers, slice hashes and accepted/selected/rejected counts, model provenance, d=128, hyperplane distribution, K/L grid, seeds, r, splits, warm-up/repeat policy, timing/storage/census definitions, environment metadata, worker SHA-256, ordered steps with status/sidecar hash/startup setting and failures. `identity_labels` is explicitly `unavailable`; no Person IDs are stored or inferred.
