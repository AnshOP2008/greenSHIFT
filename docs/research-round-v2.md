# Second research round — completed 14 November 2026

The scheduler-authorized H100 40GB MIG round completed. Original v1 artifacts remain unchanged. Training combined 2,153 new RealWaste images with only 1,515 original TrashNet training images. New validation and test sets each contain 717 RealWaste images. The fresh 40-photo TACO set was frozen before training and excluded the earlier source IDs/hashes.

Validation macro-F1 improved from 0.330704 for the frozen original model to 0.899694 at adapted epoch seven. Validation selected the adapted checkpoint before test access. The untouched RealWaste test achieved 89.95% accuracy / 0.903822 macro-F1. All 40 fresh external inferences ran, but accuracy was only37.5% (15/40), five-class macro-F1 0.421016. Fixed heuristic coverage65%; selective accuracy53.85%. These external sets differ, so comparing37.5% directly with the earlier45% does not establish improvement or decline.

This is strong evidence of unresolved domain generalization. Neither model supports autonomous disposal decisions. The app now blocks image-based disposal confirmation until users explicitly verify material/contents/local acceptance; manual correction remains available. V1 remains the packaged model under the pre-existing distribution gate, not because a new test was used to choose it. The adapted research checkpoint is preserved separately and excluded from the ordinary submission bundle.

RealWaste creator and UCI licenses conflict (NC-SA4.0 versus BY4.0). The new weights remain private noncommercial research pending rights review; original application source licensing does not relicense photos or weights. No operational water prediction, user pilot, or measured environmental savings has been established.

Evidence: models/research-v2-protocol.json, models/research-v2-final, models/research-v2-adapted, data/realwaste-development/provenance.json, artifacts/benchmark-v2/frozen-preparation.json and artifacts/external-evaluation-v2.json. No further choices are tuned on these consumed test sets.
