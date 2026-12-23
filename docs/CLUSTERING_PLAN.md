# Union-Find Clustering Plan

**Structure choice: CONFIRMED — custom Union-Find (Disjoint Set Union).** The user also confirmed the system must return a group of photos belonging to a confidently identified person. D-046..D-051 fix the label-independent pair, cosine/union, explicit-tau, build/failure and raw member rules. D-052/D-053 fix service presentation. Identity-aware tau and confidence calibration remain blocked until valid labels and approved validation protocols exist.

## Intended behavior

- Each gallery face image is a distinct record/vertex-like element in the Union-Find universe.
- Similar photos judged to belong to the same person become members of the same disjoint set/component.
- At query time, raw C++ resolves the D-050 top match to its component. D-052 presents it as `identified_group` only after a validation-established confident identification; without labels it may appear separately as `candidate_group_unverified` with unconfirmed candidates, never as an identified person's group. A rejected result has no identified group.
- C++ owns the Union-Find data structure and grouping logic.
- Python maps returned Face IDs to image paths/references for the API response.
- Dataset Person IDs are ground truth for evaluation only. They must not be used to directly union images or to decide the predicted output group.
- Union-Find construction and predicted components do not need Person IDs when the label-independent task and union semantics are approved. Verified Person IDs are required to evaluate whether components contain the same person; without them, no component is a verified same-person group.

## Decisions required before cluster implementation

1. **Pair generation — RESOLVED by D-046:** after building one fixed LSH index, enumerate every unordered pair of distinct gallery indices co-occurring in a bucket. Canonicalize `(min(i,j),max(i,j))`; use a custom deduplication structure so repeated co-occurrences across buckets/tables yield one candidate pair. Rebuild predicted components if K/L/seed changes; Person IDs never generate pairs. Record counts. A pair absent from all shared buckets cannot be joined by this source.
2. **Union condition — RESOLVED by D-047/D-048:** compute cosine once for each unique D-046 pair using the same 128-D score definition/numeric policy as search. Call custom `union` only for a finite score `>= tau`, where unlabeled runs require explicitly supplied finite tau in `[-1,1]`; equality joins. Record candidate/scored/accepted pair counts and expose transitive chain merges. A shared bucket alone never joins photos. Identity-aware tau calibration remains open.
3. **Threshold input — RESOLVED for unlabeled runs by D-048:** an explicit finite tau in `[-1,1]` is required to build predicted components; there is no default. Record tau with accepted gallery and K/L/seed. Without tau, search may run but grouping is unavailable with an explicit reason. Unlabeled components are predicted, unverified photo groups, not generated Person IDs or confirmed identities. If verified labels arrive, calibrate tau on a separately approved identity-aware validation split and assess on held-out test; its objective/metric remains open. Never tune on final test data.
4. **Clustering lifecycle — RESOLVED by D-049/D-051:** for the static accepted gallery, build components once after its LSH index exists when explicit tau is supplied. Key the complete component set by accepted gallery manifest, K/L/seed and tau. If any input changes, rebuild from fresh singleton state; never carry old unions forward. Publish only after pair generation, scoring and unions all succeed. Without tau, skip grouping and keep search available. If requested grouping fails, startup fails with a diagnostic and no `READY`; no partial groups are served.
5. **Query resolution — RESOLVED by D-050/D-052:** for LSH or exact raw search, select the component containing the top-ranked gallery Face ID when a complete component set exists. Never insert/union the query embedding. No ranked hit or missing tau produces zero raw members with an application-layer availability reason; a corrupt/missing component for a valid top hit is an error. The service's identified-group display is gated by the validation-established confidence rule; unlabeled candidate groups are visibly unverified.
6. **Component output — RESOLVED by D-050/D-053:** return every member Face ID exactly once in frozen gallery-index order. D-053 returns the complete group in Swagger JSON without silent truncation; r limits ranked candidates only. Unlabeled components/members remain predicted and unverified; no Person ID is generated.
7. **Evaluation — RESOLVED for label-independent reporting by D-051:** report component count, singleton count, largest component and size distribution. With verified labels joined only after prediction, compute pairwise TP/FP/FN, precision/recall/F1 and mixed-identity component count; zero-denominator metrics are undefined with raw counts retained. Without labels, truth metrics remain blocked. Identity-aware tau calibration objective/split require later approval.
8. **Display — RESOLVED by D-052/D-053/D-114:** Swagger JSON returns local Face ID/photo URLs, `identified_group` only when confident and `candidate_group_unverified` only as an unconfirmed prediction. The minimal local page displays those photo URLs with the same verified/unverified boundary.
9. **Rejection interaction — RESOLVED for unlabeled operation by D-052:** Python service owns confidence status; without labels it returns `UNVERIFIED` and the approved no-confident-identification message. Normal empty-LSH results use separately flagged exact fallback for closest candidates; the raw LSH benchmark is unchanged. Known/unknown validation remains blocked until verified labels exist.

## Important behavior/risk

**Stage 3 Task 9 implementation (D-067):** `CoBucketPairs` uses a checked triangular packed bitmap and row offsets in custom Dynamic Arrays. It revisits each gallery record's matching LSH bucket per table, counts each larger-index co-bucket occurrence, marks each unordered pair once and streams marked pairs in gallery-index order. It is a pair source only; cosine threshold and Union-Find components are the next bounded grouping work.

**Stage 3 Task 10 implementation (D-068):** `PredictedComponents` requires a caller-supplied nonempty accepted-gallery manifest identifier and explicit finite tau in [-1,1]. It scores each unique pair once, joins edges with score >= tau in fresh custom Union-Find state, and publishes only a complete component set. It records {manifest,n,K,L,seed,tau}, edge/union counters and an unlabeled component-size histogram. Missing tau clears grouping; a requested-build failure leaves prior complete state internally but must prevent worker `READY`, and later group resolution must refuse a mismatched saved key. The caller must keep the accepted gallery/index frozen; the opaque identifier is not an inferred Person ID.

**Stage 3 Task 11 implementation (D-069):** `resolve_raw_group` uses the top-ranked gallery record from either raw LSH or exact search and returns every Face ID in its predicted component once in frozen gallery order. It checks the complete component key before reading roots. NO_HIT and MISSING_TAU are distinct empty results; a stale key or corrupt valid-top component is an error. The Python service later decides whether any group can be presented as identified; without labels it remains unverified.

Union-Find creates transitive components. A-B and B-C unions put A, B and C together even if A-C is below the pair threshold. This can create chain merges. Tests and cluster evaluation must expose this behavior; do not suppress or hide it.

## Approved minimal rule

- D-046/D-047 approve co-bucket pair generation, custom deduplication and the inclusive cosine-threshold edge rule. D-048 permits explicitly configured tau for predicted unlabeled groups; verified identity quality requires future labels and an approved calibration/evaluation method.
- D-049 approves building the complete predicted component set after the LSH index for a static gallery and rebuilding from singleton state when gallery/K/L/seed/tau changes.
- D-050 approves mapping the top-ranked raw match to its component and returning all members in frozen gallery order; D-051 fails startup on requested grouping-build failure.
- D-051 approves pairwise precision/recall/F1 when verified labels exist; D-052/D-053 approve unverified Swagger presentation without identity claims.

An actual tau value is supplied explicitly by the caller for unlabeled grouping. Identity-aware calibration objective and split still require separate approval when valid labels arrive; D-046..D-053 do not verify that any unlabeled predicted component contains one person.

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
