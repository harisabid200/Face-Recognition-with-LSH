# Union-Find Clustering Plan

**Structure choice: CONFIRMED — custom Union-Find (Disjoint Set Union).** The user also confirmed the system must return a group of photos belonging to the identified person. D-046 fixes candidate pairs and D-047 fixes the cosine-threshold union predicate; the numeric threshold and its validation rule remain open.

## Intended behavior

- Each gallery face image is a distinct record/vertex-like element in the Union-Find universe.
- Similar photos judged to belong to the same person become members of the same disjoint set/component.
- At query time, resolve the selected match to its Union-Find component and return the approved photo group only after the validation-established confidence criterion accepts identification. If rejected, return ranked closest available candidates explicitly marked unconfirmed; do not present their component as the identified person's group.
- C++ owns the Union-Find data structure and grouping logic.
- Python maps returned Face IDs to image paths/references for the API response.
- Dataset Person IDs are ground truth for evaluation only. They must not be used to directly union images or to decide the predicted output group.
- Union-Find construction and predicted components do not need Person IDs when the label-independent task and union semantics are approved. Verified Person IDs are required to evaluate whether components contain the same person; without them, no component is a verified same-person group.

## Decisions required before cluster implementation

1. **Pair generation — RESOLVED by D-046:** after building one fixed LSH index, enumerate every unordered pair of distinct gallery indices co-occurring in a bucket. Canonicalize `(min(i,j),max(i,j))`; use a custom deduplication structure so repeated co-occurrences across buckets/tables yield one candidate pair. Rebuild predicted components if K/L/seed changes; Person IDs never generate pairs. Record counts. A pair absent from all shared buckets cannot be joined by this source.
2. **Union condition — RESOLVED by D-047:** compute cosine once for each unique D-046 pair using the same 128-D score definition/numeric policy as search. Call custom `union` only for a finite score `>= tau`, where tau is a separately approved configurable threshold; equality joins. Record candidate/scored/accepted pair counts and expose transitive chain merges. A shared bucket alone never joins photos. Numeric tau and calibration remain open.
3. **Threshold selection:** choose from validation data only; never tune on final test data. Exact selection method and threshold remain open.
4. **Clustering timing:** build groups once during offline gallery index setup, or update/recompute after each change to gallery? Initial system is static local gallery unless user approves dynamic gallery editing.
5. **Query resolution:** should the system return the component containing the top-1 matched face, or merge votes/multiple top-r matches to choose a component?
6. **Component output:** return all member Face IDs, ranked member IDs, representative face, component size or some approved subset?
7. **Evaluation:** choose cluster-quality measures and define treatment of singleton, noise and unassigned photos.
8. **Display:** confirm whether Swagger JSON with image paths/URLs is sufficient or a minimal local HTML thumbnail grid is required.
9. **Rejection interaction:** approve the confidence-decision owner, threshold-selection method and candidate retrieval mechanism when LSH finds none. Validation needs known and unknown identities; no final-test tuning.

## Important behavior/risk

Union-Find creates transitive components. A-B and B-C unions put A, B and C together even if A-C is below the pair threshold. This can create chain merges. Tests and cluster evaluation must expose this behavior; do not suppress or hide it.

## Recommended minimal rule (PROPOSAL ONLY)

- D-046/D-047 approve co-bucket pair generation, custom deduplication and the inclusive cosine-threshold edge rule. The numeric tau and validation method still require approval before gallery grouping can claim identity quality.
- Run clustering after the LSH gallery index has been built and before runtime searches.
- Map the top-ranked query match to its component and return the component's photo members.
- Evaluate predicted components against identity annotations using a user-approved metric such as pairwise precision/recall/F1 or B-cubed; do not select metrics without approval.

The numeric threshold/protocol, query-to-component rule and truth metric require user approval. D-046/D-047 do not verify that any predicted component contains one person.

## Required tests

- Every face begins as its own singleton.
- Union same pair once and repeatedly; component count/size stays valid.
- Transitive chain A-B, B-C creates the expected component and chain-merge risk is surfaced.
- Separate pairs remain separate.
- Duplicate candidate pair does not corrupt state.
- A pair below threshold is not unioned; a pair above threshold is unioned.
- Query matching a component returns all and only its member Face IDs.
- Person ID labels hidden from clustering code do not change predicted components.
- Cluster evaluation joins ground truth only after components are produced.
- Missing identity labels block person-level cluster metrics rather than generating fake labels.
