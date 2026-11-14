# Independent whole-phone-photo evaluation

## Preparation status — 14 November 2026

The frozen v3 model achieved **49/100 correct (49%)**, versus a20% majority-class baseline, on a new balanced five-material whole-phone-photo convenience sample. Five-class macroF1 was0.5005. This source was held out from model selection, training and threshold tuning; its test is now consumed. The result does not establish deployment readiness or pilot success.

`artifacts/phone-evaluation-plan-v2.json` was saved before any prediction. It amends the actual plastic vocabulary and specifies 20 eligible whole photographs per class, 100 total, with deterministic reserve candidates. The lower target leaves reserve capacity because paper has only40 metadata candidates; it also keeps the new CPU run bounded. The selected v3 model SHA256 was verified as `9467d86426b38de2cb27455257c02e4a4895121411914387c97aeb6cfe3f617f`.

The 225,427,984-byte pinned Parquet was downloaded once to ignored `data/bower-phone-v1/source.parquet` and its SHA256 matched `85bc4d92c37c6c09e0cc5b7b3e880cd78f685e363b48df2e693105ad4778b9a2`. The exact pinned creator card is retained in `BOWER-README.md`, with `ATTRIBUTION.txt` recording Bower / Sugi Group AB and the creator's MIT statement. No independent photographer releases are claimed.

`ml/prepare_phone_benchmark.py` reads100 rows at a time using DuckDB with a350MB query memory cap and two threads. It preserves original whole-image bytes and performs no cropping. All951 single-annotation mapped candidates decoded successfully and matched declared dimensions. Candidate counts are cardboard380, glass70, metal77, paper40, plastic384.

Exact SHA256 and64-bit difference hashes were computed for all951 candidates and244 available previous local source/crop images. There were no exact matches to prior available images and no dHash Hamming-distance<=5 matches to them. No two Bower candidate files had the same exact hash. The200 review candidates have no dHash<=5 source-neighbour flags. dHash is a screening heuristic, not proof of absence of duplication.

**Historical-overlap limit:**6114 distinct image paths referenced by existing CSV manifests are absent locally. Their pixels could not be checked. `review-candidates.json` retains the complete missing-path inventory. This evaluation cannot claim full historical-source overlap clearance, physical-item independence, photographer independence or temporal independence.

The first40 candidates per class after a fixed seed20261118 ordering appear in `data/bower-phone-v1/review-{class}-{1,2}.jpg`. Sheets retain the whole frame, with source ID prefix and reserve rank. `review-candidates.json` maps rank to complete source ID, material/object label, bounding box, original SHA256 and overlap flags. Agent visual reviewers must exclude multiple prominent objects, material ambiguity/incorrect mapping, unreadable subjects and repeated physical items. A single annotation alone is insufficient. Eligibility decisions must be saved before selecting the first20 eligible ranks per class, freezing a manifest or running inference.

## Review and final manifest

The root agent inspected all10 contact sheets directly before any prediction. Reviewer identity is **agent visual review**. No human physical-material audit occurred; creator material labels are the reference. The recorded exclusions removed ambiguous/mixed packaging, comparable multiple objects and unsupported hazardous/media cases. Lighting, backgrounds and brands were not grounds for exclusion. The first20 remaining eligible deterministic ranks per class were frozen. This is a restricted five-material single-annotated packaging/item convenience sample, not a user pilot.

`artifacts/phone-review-decisions-v1.json` retains excluded ranks and concrete reasons. `artifacts/phone-manifest-v1.json` retains100 original-photo hashes, source IDs, class labels, source annotations and neutral relative paths. No images were cropped. The plan wording was corrected to agent visual review before inference, preserving the preparation-plan hash chain. No absolute user-account directories appear in the final manifest or result records.

## Results

| Reference class | Correct /20 | Recall | F1 |
|---|---:|---:|---:|
| cardboard |8 |40% |0.3721 |
| glass |11 |55% |0.6111 |
| metal |13 |65% |0.6341 |
| paper |9 |45% |0.5294 |
| plastic |8 |40% |0.3556 |

All100 inferences succeeded. Accuracy was49%,29 percentage points above the20% majority baseline. MacroF1 averages the five represented reference classes. The unchanged app heuristic flagged19 photographs for clarification;81 were accepted and45 of those were correct (55.56% selective accuracy). This remains an uncalibrated heuristic and is not verified OOD detection. No unsupported-material OOD cases were deliberately included.

Confusion includes the model's sixth output, trash; rows are reference labels and columns are predictions:

| Actual / Predicted | cardboard | glass | metal | paper | plastic | trash |
|---|---:|---:|---:|---:|---:|---:|
| cardboard |8 |0 |3 |5 |4 |0 |
| glass |1 |11 |2 |0 |6 |0 |
| metal |0 |4 |13 |0 |3 |0 |
| paper |7 |0 |0 |9 |4 |0 |
| plastic |7 |1 |3 |0 |8 |1 |

The single run used the existing app inference code and frozen ResNet18 checkpoint on CPU, PyTorch2.7.1+cpu, two compute threads. Cold first inference was5.514seconds; warm median68.6ms and warm p95143.7ms. These are local inference measurements, not browser/upload/end-to-end latency. The evaluator received original whole-image bytes directly. The browser's JPEG sanitization/re-encoding path was not exercised: these numbers do not measure operational performance after browser processing. No model, preprocessing choice, checkpoint, threshold or clarification setting changed after this test.

## Integrity and reproduction

- Frozen model SHA256: `9467d86426b38de2cb27455257c02e4a4895121411914387c97aeb6cfe3f617f`.
- Final manifest SHA256: `df5eb6d3357f269dcd744d30c062b364fd9dc13e004c49ce61623b116a52ade0`.
- Visual decisions SHA256: `0e2ebce7c34c1e47e1414a29d6702c9a4eb613b07ba45628bee26ee78d1f91df`.
- Amended plan SHA256: `92e3588ef013523a9466b894a19765ff944c293ff56f361744da2750b8d8c3fe`.
- Raw evaluation SHA256: `404a4e8683e179f1de72501e80dbbb3fed1119b3703b8a122f64a062ec0af797`.

Reproducible preparation is in `ml/prepare_phone_benchmark.py`; final freezing is in `ml/freeze_phone_benchmark.py`. The completed one-time command was `.venv-ml/Scripts/python.exe ml/evaluate_external.py data/bower-phone-v1/manifest.json --model models/litter-v3-adapted --output artifacts/phone-evaluation-v1.json`, with `GREENSHIFT_CPU_THREADS=2`, `OMP_NUM_THREADS=2`, `MKL_NUM_THREADS=2` and CPU-only installed PyTorch. The evaluator refuses to overwrite an existing output. Do not repeat this consumed source for model or threshold selection.

`artifacts/phone-evaluation-summary-v1.json` links the plan/manifest/decisions/raw-result hashes and baseline. Raw candidate inventory with absent historical file paths remains in ignored data only; do not bundle it publicly. Existing consumed evaluations remain untouched.

The limits above remain material: unavailable prior source pixels, unverified upstream pretraining overlap, no physical-material audit, no photographer/time/site groups and convenience sampling. Neither this closed-set result nor clarification coverage establishes disposal correctness, environmental benefit or an Indian user pilot.

## Dependencies, download and attribution

Preparation used Python with DuckDB1.5.5, Requests2.32.5 and Pillow12.3.0, pinned in `requirements-benchmark.txt`. NumPy is not imported by the metadata/preparation/freezing scripts. Scoring used the existing `.venv-ml` environment: PyTorch2.7.1+cpu, torchvision0.22.1+cpu, Pillow13.0.0 and NumPy2.5.4. These measured scoring versions differ from the generic optional `requirements-ml.txt`; reproduce this evaluation with the measured versions, not by assuming that generic file describes the completed run.

To recreate preparation in a fresh directory with no existing immutable artifacts, install `python -m pip install -r requirements-benchmark.txt`, then run `python ml/audit_bower.py` and `python ml/prepare_phone_benchmark.py`. The scripts use the pinned HuggingFace revision and bounded HTTP reads; preparation downloads the single215MiB file, verifies its full SHA256, retains creator provenance and produces whole-photo review sheets. No HuggingFace credential is needed. Existing artifacts deliberately cause a refusal rather than an overwrite. Restore the archived source plan/review records when reproducing an already frozen evaluation; do not fabricate a new review or resample after seeing results.

For a separate reproduction scoring environment, install CPU wheels with `python -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu`, then `python -m pip install Pillow==13.0.0 numpy==2.5.4`. Use the manifest/checkpoint hashes and command above. A fresh verification run requires a distinct output and must be clearly marked a reproduction, never a new independent test. This task performed only the single recorded evaluation.

Portable creator evidence is retained under `artifacts/phone-benchmark-provenance/BOWER-README.md` and `ATTRIBUTION.txt`. The pinned creator card says “This work is licensed under a MIT license.” The statement covers the described dataset work; individual photographer releases were not independently verified. Attribution identifies Bower / Sugi Group AB, source URL and pinned revision. No source photographs, unreviewed candidate inventory or private historical paths are included in this provenance directory.
