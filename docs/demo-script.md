# greenSHIFT demo and recording guide

Target duration: approximately 3 minutes. This is a recommended format, not an event-imposed limit. Record only behavior present in the final build. If image inference, satellite processing, or official alert ingestion is unavailable, state that plainly and demonstrate the available fallback rather than editing in fabricated results.

## Preparation

Use a clean local/demo database, a permitted waste photograph, and fictional report details clearly labeled as a demonstration. Do not expose real personal information, credentials, server addresses, private reports or browser accounts. Rehearse the full journey once. Check location permission, upload size, provider connectivity, and the source/timestamp display. Use captions and a legible desktop or mobile viewport.

## Script and shot list

| Time | Screen/action | Narration |
| --- | --- | --- |
| 0:00–0:20 | Overview, then main scan action | “Environmental awareness is easy to find. The next useful action is often harder. greenSHIFT helps people sort waste, surface local problems, and understand environmental conditions in one place.” |
| 0:20–0:55 | Upload a permitted image; inspect actual result and clarification | “The disposal journey starts with an item. We explain what material is likely, what needs clarification, and how to prepare it. If the system cannot determine something reliably, it should ask instead of guessing.” State whether this run uses a model or manual identification. |
| 0:55–1:15 | Show disposal route and confirm an action | “The result connects to disposal guidance and available collection information. A confirmed action is recorded as self-reported; it is not automatically counted as measured waste diverted.” Show the real unavailable state if no verified collection location exists. |
| 1:15–1:55 | Create demonstration report; open feed, support and follow | “A resident can report dumping, blocked drains, pollution, flooding, or suspected unauthorized clearing. Neighbors can support or add evidence. Votes indicate attention. Verification and resolution have separate states.” |
| 1:55–2:15 | Notifications / followed issue | “Updates help people follow what happens next. The app distinguishes community activity from official environmental warnings.” Show actual implemented delivery type; do not claim background push if only an in-app inbox exists. |
| 2:15–2:45 | Environmental view with timestamps and source details | “Environmental information carries its source and observation time. Modeled air quality is labeled as modeled. Satellite data supports investigation, while attribution and flood/drought prediction require additional validation.” Explain the actual implemented data layers and any experimental limitations. |
| 2:45–3:00 | Activity view and closing | “Our next validation step is a small local pilot measuring correct disposal choices and task time. greenSHIFT turns scattered environmental information into understandable, traceable action.” |

## Alternative required walkthrough

If no video is supplied, provide README setup steps plus a concise sequence of named screens and actual actions, with permitted screenshots. The public requirements allow a demo video or walkthrough. On 14 November the authenticated details form showed a video URL without a required marker; the required story can link to the walkthrough. A local URL alone is inaccessible to judges—share build instructions/source or obtain publication authorization. The inspected gallery accepts up to 15 JPG/PNG/GIF images, each at most 5 MB, recommended 3:2. The thumbnail accepts the same formats/size. Do not upload SVG directly to those fields.

## Final recording checks

- Show one uninterrupted successful core journey; do not conceal failures or replace them with mock outputs.
- Label seeded reports and synthetic data visibly.
- Verify final video or walkthrough is accessible without developer credentials.
- Include a short limitations slide/closing frame rather than implying all research candidates are implemented.
- Place the final URL in Devpost only after review. A silent automated local walkthrough has been recorded; nothing has been uploaded.

## Recorded local walkthrough

The current flagship is **`artifacts/greenshift-demo.webm`**, approximately two minutes, 1440×960 VP9, with captions. Current evidence is **`artifacts/final-demo-v3`**: actual response in `recording.json`, receipt, screenshots and `MEDIA-CREDITS.md`. The v3 model suggests plastic for the fixed annotated plastic crop; the user still explicitly verifies material, contents and local acceptance. Current test results are 17/31 (54.84%), five-class macro-F1 0.45593 and paper 0/3. The recording also shows fictional community/moderation, an in-app update, national alert preview and hypothetical water arithmetic. No page errors were recorded. Captions are a recording overlay, not model output.

The photo is “000087.JPG” by pedro proenza, CC BY 2.0, TACO image 953/annotation 2874. Include `artifacts/final-demo-v3/MEDIA-CREDITS.md` when sharing. It is the same fixed example used before adaptation; one correct suggestion does not establish accuracy. Disposal is a simulated self-report; no physical disposal occurred. `artifacts/final-demo` preserves v1's wrong-paper prediction and correction, not current v3 behavior.

`artifacts/greenshift-walkthrough.webm` is an actual Chromium screen recording produced by `scripts/browser-qa.py`, using disposable storage and a random moderator token. It is silent, short and automated; it is not the recommended narrated three-minute presentation above. It includes real interactions and real response/failure states, with ML intentionally disabled. The initial one-pixel upload is a synthetic integration fixture checking preview and honest unavailable-model handling, not a waste-recognition example. The following report is explicitly fictional at 0,0; no real incident or environmental outcome is claimed. Moderator credentials are never shown.

Suggested narration to adapt to the recording's actual pacing:

“greenSHIFT connects understandable disposal guidance, community follow-through and sourced environmental context. This software check first shows the explicit recognition-unavailable fallback; it does not substitute a fabricated prediction. Manual material selection remains usable. We can save a decision receipt that preserves sources, contamination answers and unverified local acceptance, then record a separate self-reported disposal action. Private activity can be exported. The community demonstration is fictional: we create a report, support and follow it, and add evidence. The national official-alert preview preserves agency information and validity; it is not filtered to the selected location or an all-clear. The water scenario is labeled hypothetical arithmetic. A moderator records a reasoned review with an audit history, and a follower receives an in-app update. Finally, the same journeys adapt to small screens. This demonstrates working software, not a user pilot, model accuracy or measured waste diversion.”

Actual desktop/mobile gallery PNGs and full-page screenshots are in `artifacts/browser-qa`; current v3 evidence is in `artifacts/final-demo-v3`; historical trained-model journeys remain in `artifacts/browser-ml-confirmed`. See `docs/browser-qa.md`. Optional final narration can follow the flagship captions; retain the current v3 result and small-sample limitations, labeling earlier results historical and check the final uploaded video's accessibility before submission.
