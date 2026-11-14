# Litter-domain model round v3 — 14 November 2026

Current packaged checkpoint: validation-selected litter-adapted ResNet18. It initializes from our v1 TrashNet model, not the RealWaste-adapted research weights. All new training photos have individually verified CC BY licenses; the RealWaste license conflict is not inherited into this round. Original models/results remain preserved.

149 new source photos exclude both prior consumed cohorts by ID and source hash. Fixed cohorts:89 train,29 validation,31 test. Original TrashNet TRAIN only adds1515 training images. Equal expected source sampling mass prevents the larger white-background dataset dominating; class-balanced loss uses the expected sampled class frequencies. Full fine-tuning was bounded to15epochs, selected by new validation macro-F1, with patience4 and seed20261116. The unmodified v1 baseline scored0.344935 validation macro-F1; adapted epoch4 scored0.673571 and was frozen before final testing.

Final test:17/31 correct (54.84%), five-represented-class macro-F1 0.455929. Per-class correct/support: cardboard4/8,glass2/4,metal5/8,paper0/3,plastic6/8. Generic trash has no target support in this test; do not report six-class macro-F1. Fixed-heuristic coverage90.32%, selective accuracy53.57%: the heuristic does not provide reliable correctness filtering. Small, uneven source-crop samples and shared photographers/sites limit generalization; this is not a local-user study, whole-scene detector benchmark or environmental-outcome measurement.

This is a different test set from the earlier45% and37.5% external runs, so those percentages are not a controlled improvement comparison. The valid comparison used new validation only. Test outcomes did not select the checkpoint. Keep all consumed tests out of future tuning.

The app therefore requires explicit verification before model-based disposal confirmation and supports manual correction. Actual desktop/mobile model journeys passed with this checkpoint, including upload, inference, sourced receipts, verification gate and activity. The fixed earlier plastic example now receives plastic; this one example is not a benchmark.

The scanner obtains metrics through /api/model-status, accepts only records bound to actual checkpoint bytes and shows the correct represented-class count. No legacy score is carried over to a different checkpoint. New source attribution is artifacts/benchmark-v3/manifest-attribution.json; full split/provenance is data/taco-development-v3. Models/litter-v3-final contains frozen selection and full confusion/per-class records.
