# Reported-query retrieval audit — 2026-12-26

## Scope and finding

The user reported unrelated photos and poorer LSH results for local query `download.jfif`. The audit reproduced severe candidate loss with the current demo **K=4, L=1, seed=1**, particularly for FaceNet. This is a real retrieval-quality failure for this query; successful model loading and self-query integration tests did not establish adequate approximate retrieval quality.

Query details: JPEG, RGB, 500×397; its integrity fingerprint is retained in the ignored local diagnostic JSON. The image itself, raw query diagnostics and local visual report are not committed. No identity labels or visual same-person judgments were inferred.

## Reproduction

Generated one fresh vector per backend and sent that same vector to the actual persistent C++ worker in EXACT and LSH modes. Both modes used the same 7,750-photo gallery for their backend; r=10 retained the first five for comparison. Table probes generated a fresh vector and requested r=5 with only L varied. No application source code, model, saved embeddings, thresholds or application defaults were changed during the audit.

| Backend/mode | Candidates searched | Top result | Cosine | Exact top-five retained in returned top five |
|---|---|---|---|---|
| dlib EXACT | 7,750 | `005993.jpg` | 0.948491 | 5/5 (reference) |
| dlib LSH K4/L1 | 740 | `005993.jpg` | 0.948491 | 3/5 |
| FaceNet EXACT | 7,750 | `005993.jpg` | 0.712468 | 5/5 (reference) |
| FaceNet LSH K4/L1 | 391 | `107318.jpg` | 0.374149 | 0/5 |

Both exact modes ranked `024595.jpg` second: dlib 0.942424; FaceNet 0.559760. These are rank/score observations, not verified identity matches. FaceNet LSH missed all five exact nearest neighbours while still returning nonempty candidates, so the approved empty-candidate exact fallback did not apply.

## One-query table-count probes

K remained 4 and seed remained 1. These are bounded diagnostic probes within the original approved parameter grid, not a new final evaluation or globally selected configuration.

| Backend | L | Candidates | Exact top-five retained |
|---|---|---|---|
| dlib | 1 | 740 | 3/5 |
| dlib | 4 | 7,120 | 5/5 |
| dlib | 8 | 7,746 | 5/5 |
| dlib | 16 | 7,750 | 5/5 |
| FaceNet | 1 | 391 | 0/5 |
| FaceNet | 4 | 1,477 | 5/5 |
| FaceNet | 8 | 3,126 | 5/5 |
| FaceNet | 16 | 4,840 | 5/5 |

For this case, FaceNet L4 recovered all exact top-five neighbours with fewer candidates than full exact search. This does not establish best latency, global recall, or person accuracy. Dlib K4 with more tables approaches a full scan for this query, so blindly increasing L is not a general quality/speed recommendation.

## Integrity and boundaries

- Both galleries contained 7,750 distinct stored vectors; no constant-vector/identical-output collapse was found.
- Freshly re-embedded the first three exact-result gallery photos in each backend. All six vectors matched their stored vectors with maximum absolute coordinate difference **0.0**. This supports correct file/vector mapping for those samples; it is not a proof for every image.
- Current dlib code, C++ algorithms, example startup settings, original environment versions and gallery checksum were checked in the preceding investigation. No FaceNet-induced dlib change was found.
- Existing `mingw32-make test-cosine` passed six cosine cases plus `INDEX-05`. The high scores also exist under exact search; LSH does not create them.
- The HTML audit at ignored `local_assets/diagnostics/download_query_comparison.html` displays the supplied query and each actual top-five photo list without assigning identities. Raw data is in the adjacent query JSON.

Recovering exact neighbours addresses approximation loss. It does not establish that all five neighbours are the queried person. Current fixed top-r unverified retrieval still includes unrelated people when returned embeddings are not identity-discriminative enough or suitable same-person photos are absent. That remaining recognition-quality problem needs verified examples and a validated acceptance/rejection policy; calling all neighbours matches or inventing a score cutoff would not solve it.

## Next bounded task proposed

Validate a quality-oriented LSH configuration on frozen validation query vectors before changing runtime defaults; K4/L4 is a candidate supported by this reproduction, not an approved global choice. Use EXACT for inspecting the best available embedding neighbours in the meantime. Separately obtain verified positive/negative identity examples for the person-photo objective and its acceptance rule. Do not regenerate embeddings merely to change K/L, tune on final test, substitute a model or silently introduce a threshold. Both active configs remain K4/L1/seed1 pending approval of the next task.
