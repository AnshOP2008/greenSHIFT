# Commons holdout discovery — 14 November 2026

This bounded discovery **did not produce a frozen evaluation cohort**. No predictions, feature extraction, training, or evaluation used these images. It must not be represented as a new five-class benchmark.

`ml/prepare_commons_holdout.py` preregistered five fixed search strings, taking the first 20 Commons file results per class in API relevance order. Search terms and category membership are candidate hints, not material ground truth. The raw Action API search and image metadata responses, exact request URLs, response hashes, all 100 candidate records, rejection reasons, asserted capture dates, authors, source URLs, and individual license URLs are retained locally in ignored `data/commons-holdout-v1`. Relevance and results can change; the saved responses preserve this round. The broad `OR` search syntax produced many irrelevant scenes, so this is not an exhaustive availability study.

Metadata required a precise Commons `DateTimeOriginal` assertion in 2025/2026, a named author, JPEG format, and an explicit CC BY, CC BY-SA, or CC0 URL. Thirty-one candidates passed these metadata checks: paper 5, cardboard 12, glass 10, metal 1, plastic 3. This verifies the public license assertion and attribution evidence, not ownership, capture-date authenticity, or physical composition. An upload date alone never qualified a photo. Later claimed capture dates reduce chronological pretraining overlap only if truthful; they cannot prove model-training independence or object independence.

Before viewing images, the first metadata-qualified candidate per distinct author was chosen in search-rank order, with a maximum of five per class. The 14 thumbnails totalled 2,901,476 downloaded bytes, below the 30 MiB bound. Original full-resolution photographs were not downloaded. The manifest records thumbnail hashes, source and rights attribution; the contact sheet is for local audit only. Keep individual attribution and share-alike obligations if redistributing any photograph or adaptation.

The visual audit rejected or flagged pizza-dominated scenes, a wide station scene, museum cases with many targets, a recycling machine, a scientific diagram, and ambiguous coated packaging. Only four examples remain provisional, not ground truth or frozen test entries:

| Hint | Source and author | Asserted capture date | Explicit license |
| --- | --- | --- | --- |
| cardboard | [Cafe box — PattayaPatrol](https://commons.wikimedia.org/?curid=197296203) | 2025-06-05 15:17:31 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| cardboard | [Display carton — Berthold Werner](https://commons.wikimedia.org/?curid=169239586) | 2025-07-04 16:21:18 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| glass | [Decorative bottle — Tess Mattew](https://commons.wikimedia.org/?curid=201134157) | 2025-02-22 18:08:44 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |
| metal | [Reused aluminium can — Zohasheikh](https://commons.wikimedia.org/?curid=202991516) | 2026-11-09 11:49:07 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) |

Paper and plastic have no accepted example in this bounded audited selection. None has independently verified physical composition; the metal example contains pens, and the cardboard examples may have coatings. Glass is a clean decorative object rather than litter. Further acquisition would require a separately recorded discovery round and independent material-label review before a final freeze. Do not widen selection in response to model performance. The existing consumed TrashNet and TACO tests remain excluded from future model selection.

Primary metadata endpoint: [Wikimedia Commons Action API](https://commons.wikimedia.org/w/api.php). Metadata and photos remain local; no photos were published or sent to a model.
