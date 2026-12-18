# Union-Find Clustering Plan

**Structure choice: CONFIRMED — custom Union-Find (Disjoint Set Union).** The user also confirmed the system must return a group of photos belonging to the identified person. D-046/D-047 fix pair and union rules; D-048 requires explicit valid tau for unlabeled grouping and marks those components unverified. Identity-aware calibration and query display/rejection rules remain open.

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
2. **Union condition — RESOLVED by D-047/D-048:** compute cosine once for each unique D-046 pair using the same 128-D score definition/numeric policy as search. Call custom `union` only for a finite score `>= tau`, where unlabeled runs require explicitly supplied finite tau in `[-1,1]`; equality joins. Record candidate/scored/accepted pair counts and expose transitive chain merges. A shared bucket alone never joins photos. Identity-aware tau calibration remains open.
3. **Threshold input — RESOLVED for unlabeled runs by D-048:** an explicit finite tau in `[-1,1]` is required to build predicted components; there is no default. Record tau with accepted gallery and K/L/seed. Without tau, search may run but grouping is unavailable with an explicit reason. Unlabeled components are predicted, unverified photo groups, not generated Person IDs or confirmed identities. If verified labels arrive, calibrate tau on a separately approved identity-aware validation split and assess on held-out test; its objective/metric remains open. Never tune on final test data.
4. **Clustering lifecycle — RESOLVED by D-049:** for the static accepted gallery, build components once after its LSH index exists when explicit tau is supplied. Key the complete component set by accepted gallery manifest, K/L/seed and tau. If any input changes, rebuild from fresh singleton state; never carry old unions forward. Publish only after pair generation, scoring and unions all succeed. Without tau, skip grouping and keep search available. Actual build-failure handling remains open.
5. **Query resolution — RESOLVED by D-050:** for LSH or exact raw search, select the component containing the top-ranked gallery Face ID when a complete component set exists. Never insert/union the query embedding. No ranked hit or missing tau produces zero raw members with an application-layer availability reason; a corrupt/missing component for a valid top hit is an error. The service's identified-group display remains gated by its separately approved confidence/rejection rule.
6. **Component output — RESOLVED by D-050:** return every member Face ID exactly once in frozen gallery-index order. Unlabeled components/members remain predicted and unverified; no Person ID is generated. Group size follows the counted response, with API display limits still open.
7. **Evaluation:** choose cluster-quality measures and define treatment of singleton, noise and unassigned photos.
8. **Display:** confirm whether Swagger JSON with image paths/URLs is sufficient or a minimal local HTML thumbnail grid is required.
9. **Rejection interaction:** approve the confidence-decision owner, threshold-selection method and candidate retrieval mechanism when LSH finds none. Validation needs known and unknown identities; no final-test tuning.

## Important behavior/risk

Union-Find creates transitive components. A-B and B-C unions put A, B and C together even if A-C is below the pair threshold. This can create chain merges. Tests and cluster evaluation must expose this behavior; do not suppress or hide it.

## Recommended minimal rule (PROPOSAL ONLY)

- D-046/D-047 approve co-bucket pair generation, custom deduplication and the inclusive cosine-threshold edge rule. D-048 permits explicitly configured tau for predicted unlabeled groups; verified identity quality requires future labels and an approved calibration/evaluation method.
- D-049 approves building the complete predicted component set after the LSH index for a static gallery and rebuilding from singleton state when gallery/K/L/seed/tau changes.
- D-050 approves mapping the top-ranked raw match to its component and returning all members in frozen gallery order; service display still requires the confidence/rejection rule.
- Evaluate predicted components against identity annotations using a user-approved metric such as pairwise precision/recall/F1 or B-cubed; do not select metrics without approval.

An actual tau value is supplied explicitly by the caller for unlabeled grouping; identity-aware calibration objective, actual build-failure handling, service display/rejection rule and truth metric require separate approval. D-046..D-050 do not verify that any predicted component contains one person.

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
