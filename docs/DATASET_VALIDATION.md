# CelebA Slice Validation Checklist

## User-provided source

- Kaggle dataset: `jessicali9530/celeba-dataset`
- Resource/version identifiers from the user's supplied download URL: `29561/37705`
- Canonical dataset page: https://www.kaggle.com/datasets/jessicali9530/celeba-dataset
- The user supplied an extracted directory, inspected read-only in Stage 0. The original ZIP was not supplied; do not redownload.
- Do not store the long temporary signed Google Storage URL or its signature in repository docs/logs.

## Known public metadata — not proof of the exact local ZIP

The user reported archive entries `list_attr_celeba`, `list_bbox_celeba`, `list_eval_partition`, and `list_landmarks_align_celeba`. The user did not report an `identity_CelebA.txt` file. This is a reported partial inventory, not an inspection of the extracted directory or proof that identity annotations are absent.

Verified identity labels are needed for person-identification accuracy, ground-truth Union-Find group evaluation, known-person versus unknown-person query sets, and false-identification evaluation. If no approved mapping exists, stop the label-dependent validation and ask how to proceed; keep the selected Kaggle source.

## Approved Person ID boundary (D-021)

Person ID is required only for work that genuinely depends on identity truth. An explicitly approved label-independent task may proceed without it at its normal stage gate. Never infer, generate or fabricate Person IDs from image filenames or order, facial attributes, bounding boxes, landmarks, image partitions, visual inspection, embeddings or predicted clusters. A dataset partition value is not an identity label.

**Stage 1 Task 1 decision (D-026/D-027):** The user has no identity labels now. Keep the selected CelebA source and permit only separately approved label-independent tasks under the existing stage sequence. The 128-D search contract is independent of CelebA's filenames and annotation columns. When a valid external identity mapping becomes available, verify its source and filename coverage for the approved slice, retain its Person IDs as separate validation/evaluation metadata, and then perform identity-dependent tests. Do not assign placeholder Person IDs while labels are absent. This records a future-label path, not approval of an unverified mapping.

| Stage / task | Person ID needed? | Boundary without verified labels |
|---|---|---|
| Stage 0 audit; Stage 1 specifications; Stage 2 custom structures | No | May be completed under the normal approvals and tests. |
| Stage 3 C++ LSH, exact search, cosine ranking and Union-Find primitive on synthetic or unlabeled vectors | No | Predicted components may be built under an approved union rule; they cannot be claimed as verified same-person groups. |
| Stage 4 image detection/preprocessing, 128-D gallery/query embeddings, image-level disjointness and offline export | No for these operations | May proceed only if the specific label-independent path, model, dependencies, slice, format and stage gate are approved. Identity-aware splits and same-person pair assertions remain blocked. |
| Stage 5 persistent IPC and Stage 6/7 mechanical service/API paths | No for transport and structural response tests | Can be tested with approved synthetic/unlabeled fixtures. A confident person-identification claim or validated unknown-person rejection cannot be established without identity truth. |
| Stage 8 K/L versus exact search: candidate/final neighbour Recall@r, query/build time, comparisons, candidate count and memory | No | May be measured on the same frozen gallery and precomputed query vectors if explicitly approved. Report these as neighbour/work metrics only. |
| Identity-aware gallery/known-person/unknown-person splits; Top-1 person accuracy; false-identification and rejection-threshold validation; ground-truth Union-Find quality | Yes | Blocked until a valid, approved filename-to-Person-ID mapping covers the required images. Never replace these metrics with guessed labels. |

The full project requirements and stage gates remain in force. Approval for a label-independent task does not waive a label-dependent acceptance criterion or authorize progression to a later stage.

Public Kaggle descriptions/indexed data listings for this release show the aligned image archive and files such as `list_attr_celeba.csv`, `list_bbox_celeba.csv`, `list_eval_partition.csv`, and `list_landmarks_align_celeba.csv`. The visible file inventory does not list `identity_CelebA.txt` (example Kaggle dataset input listing: https://www.kaggle.com/code/markloyman/hair-color-multi-class-classification-celeba/data ; source dataset page above).

The official CelebA page lists “Identities Annotations” separately and says face identities are released upon request for research purposes. It also sets non-commercial research-only terms and restrictions on redistribution: https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html .

**Stage 0 conclusion (2026-12-17):** The extracted directory supplied by the user was inspected. It has no identity annotation or equivalent filename-to-Person-ID mapping among its 202,603 files. The original ZIP was not supplied or inspected, so this finding is limited to the extracted directory. Attribute, bounding-box, landmark and partition fields cannot substitute for Person ID.

## Stage 0 observed extracted directory

Source inspected read-only: `C:\Users\DELL\Downloads\archive`. This directory is outside the project repository. No dataset slice has been selected yet.

| Relative path | Observed contents |
|---|---|
| `img_align_celeba/img_align_celeba/` | 202,599 JPEG images, uniquely named `000001.jpg` through `202599.jpg`; every name matches six digits plus `.jpg`, with no numeric gaps or duplicate filenames. |
| `list_attr_celeba.csv` | Present; 202,599 data rows; `image_id` plus 40 attributes. |
| `list_bbox_celeba.csv` | Present; 202,599 data rows; `image_id`, `x_1`, `y_1`, `width`, `height`. |
| `list_eval_partition.csv` | Present; 202,599 data rows; `image_id`, `partition`. Partition values/counts: `0`: 162,770; `1`: 19,867; `2`: 19,962. These are image partitions, not identity labels. |
| `list_landmarks_align_celeba.csv` | Present; 202,599 data rows; `image_id` plus five landmark coordinate pairs. |

For each CSV, all 202,599 `image_id` values are unique and exactly match the 202,599 image filenames: zero missing image references and zero images without a row. The recursive inventory found only the images and four CSVs; `identity_CelebA.txt` and any other identity-named file are absent. Since there is no Person ID column or separate mapping, identity coverage of a future slice cannot be tested. No image contents or hashes were checked for duplicate photographs.

Evidence commands (read-only): Python `os.walk`/filename and extension scan; `csv.DictReader` row, uniqueness and image-ID set comparisons for every CSV; partition-value count; recursive `*identity*` filename search. No dataset file was modified.

## Stage 0 checks — do not infer

- [x] Inspect actual extracted directory; record relative paths and filename pattern. Original ZIP remains unavailable for inspection.
- [x] Confirm whether the extracted directory contains `identity_CelebA.txt`, an identity CSV, or another documented filename-to-Person-ID mapping: none found.
- [ ] Confirm mapping format: image filename -> identity ID; validate full coverage of retained slice.
- [x] Confirm stable unique image filenames in the extracted directory. Face ID assignment for the selected slice remains open.
- [ ] Check missing labels, duplicate filenames and duplicate images.
- [ ] Count actual selected images and unique identities from files; no slice is selected and identity labels are unavailable. The observed extracted image count above is not the project gallery size.
- [ ] Confirm multiple different images exist for each identity used in closed-set queries.
- [ ] Define image-disjoint gallery, validation and query partitions.
- [ ] Keep query Person ID out of the C++ request and predicted clustering logic.
- [ ] Review applicable terms for course research and storage of embeddings/derived data.
- [ ] Do not commit or redistribute source images, labels or derived embeddings without confirming terms.

## If identity labels are missing

Stop label-dependent work and ask. Explicitly approved label-independent tasks may continue within their existing stage gates. Do not assign Person IDs by visual inspection, filenames or order, attributes, partition values, embedding similarity, Union-Find result or guessed cluster labels. Options to discuss:

1. Obtain the identity annotation through the official CelebA research request process.
2. Ask the user for an approved identity-labeled subset/mapping.
3. Seek explicit approval to change to a labeled dataset.
4. With explicit approval, continue a limited label-free experiment for image-level nearest-neighbour Recall@r against exact search, while clearly omitting person Top-1 accuracy and ground-truth cluster metrics.

Unlabeled Union-Find grouping can still produce predicted components from embeddings, but without labels its correctness cannot be evaluated against true identities. Do not silently choose an unofficial mirror or change datasets.

## Split design proposal

For known-person identification, query identities must also have other, different images in the gallery. Unknown-person support additionally requires query identities absent from the gallery. Use a separate validation partition to establish the rejection criterion and configuration decisions, then a held-out test query set for final reporting. Exact split sizes, identity coverage and threshold-selection method need approval.
