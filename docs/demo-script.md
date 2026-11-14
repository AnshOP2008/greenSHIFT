# greenSHIFT demo and recording guide

Target duration: approximately 3 minutes. This is a recommended format, not an event-imposed limit. Record only behavior present in the final build. If image inference, satellite processing, or official alert ingestion is unavailable, state that plainly and demonstrate the available fallback rather than editing in fabricated results.

## Preparation

Use a clean local/demo database, a permitted waste photograph, and fictional report details clearly labeled as a demonstration. Do not expose real personal information, credentials, server addresses, private reports or browser accounts. Rehearse the full journey once. Check location permission, upload size, provider connectivity, and the source/timestamp display. Use captions and a legible desktop or mobile viewport.

## Script and shot list

| Time | Screen/action | Narration |
| --- | --- | --- |
| 0:00–0:15 | Community landing/feed; show real empty state or clearly labeled demo post | “greenSHIFT connects an observation to a useful next action: disposal guidance, community follow-through and sourced environmental context.” |
| 0:15–0:55 | Upload permitted image; show actual suggestion or fallback; verify material/content/local acceptance; download receipt | “This is an experimental material suggestion, not a recycling verdict. Our selected model got 17 of 31 held-out crops correct, with no correct paper examples. We ask for confirmation and keep manual guidance available.” Show the actual output. |
| 0:55–1:15 | Guidance; self-reported action; unavailable collection state if applicable | “The receipt preserves advice and sources. Recording a disposal is self-reported; it does not establish collection, weight diverted or carbon saved.” If fictional, explicitly label the action demo-only. |
| 1:15–1:55 | Submit fictional report with permitted photo; enlarge image; support/follow; evidence and timeline | “The community feed makes an observation visible. Photos, support and evidence help discussion; popularity does not verify a claim. A moderator’s reasoned status update appears in the timeline and followers’ in-app inbox.” Only show a review if a separate configured desk is available; never expose its credential. |
| 1:55–2:25 | Private profile: level, daily challenge, badge, rules, privacy | “Participation is recorded in this browser’s private profile. Challenges point to useful actions; points and milestones derive from real recorded events, with daily caps and duplicate guards. They have no cash value and measure participation, not environmental impact. This cookie is not verified identity.” |
| 2:25–2:45 | One sourced environment/water view and its timestamp/limits | “Environmental context keeps its source, time and uncertainty. Modeled air quality is not a local sensor; river discharge is not street flooding. Official alert applicability can remain unknown.” Choose one working view rather than rush through every adapter. |
| 2:45–3:00 | Methods / closing frame | “The next step is a local pilot measuring disposal-choice correctness and task time. We have working local software and transparent evaluation; no completed user pilot or measured environmental savings.” |

## Alternative required walkthrough

If no video is supplied, provide README setup steps plus a concise sequence of named screens and actual actions, with permitted screenshots. The public requirements allow a demo video or walkthrough. On 14 November the authenticated details form showed a video URL without a required marker; the required story can link to the walkthrough. A local URL alone is inaccessible to judges—share build instructions/source or obtain publication authorization. The inspected gallery accepts up to 15 JPG/PNG/GIF images, each at most 5 MB, recommended 3:2. The thumbnail accepts the same formats/size. Do not upload SVG directly to those fields.

## Final recording checks

- Show one uninterrupted successful core journey; do not conceal failures or replace them with mock outputs.
- Label seeded reports and synthetic data visibly.
- Verify final video or walkthrough is accessible without developer credentials.
- Include a short limitations slide/closing frame rather than implying all research candidates are implemented.
- Place the final URL in Devpost only after review. A silent automated local walkthrough has been recorded; nothing has been uploaded.

## Recorded local walkthrough

The current actual-behavior recording is **`artifacts/greenshift-demo.webm`**, approximately two minutes, 1440×960 VP9, with captions. Current evidence is **`artifacts/final-demo-v3`**: actual response in `recording.json`, receipt, screenshots and `MEDIA-CREDITS.md`. The v3 model suggests plastic for the fixed annotated plastic crop; the user still explicitly verifies material, contents and local acceptance. Current whole-original-phone-photo evaluation is49/100 (49%) against20% majority baseline, five-class macro-F1 0.50046; restricted convenience sample, not a user pilot. Earlier crop result is17/31 (54.84%), macro-F1 0.45593 and paper0/3. The current video names both cohorts without claiming a controlled improvement. The recording also shows a photo-led fictional community report, the private11-XP profile (scan1, simulated disposal5, report5), moderation, an in-app update, national alert preview and hypothetical water arithmetic. No page errors were recorded. Captions are a recording overlay, not model output.

The photo is “000087.JPG” by pedro proenza, CC BY 2.0, TACO image 953/annotation 2874. Include `artifacts/final-demo-v3/MEDIA-CREDITS.md` when sharing. It is the same fixed example used before adaptation; one correct suggestion does not establish accuracy. Disposal is a simulated self-report; no physical disposal occurred. `artifacts/final-demo` preserves v1's wrong-paper prediction and correction, not current v3 behavior.

`artifacts/greenshift-walkthrough.webm` is an actual Chromium screen recording produced by `scripts/browser-qa.py`, using disposable storage and a random moderator token. It is silent, short and automated; it is not the recommended narrated three-minute presentation above. It includes real interactions and real response/failure states, with ML intentionally disabled. The initial one-pixel upload is a synthetic integration fixture checking preview and honest unavailable-model handling, not a waste-recognition example. The following report is explicitly fictional at 0,0; no real incident or environmental outcome is claimed. Moderator credentials are never shown.

Suggested narration to adapt to the recording's actual pacing:

“greenSHIFT connects understandable disposal guidance, community follow-through and sourced environmental context. This software check first shows the explicit recognition-unavailable fallback; it does not substitute a fabricated prediction. Manual material selection remains usable. We can save a decision receipt that preserves sources, contamination answers and unverified local acceptance, then record a separate self-reported disposal action. Private activity can be exported. The community demonstration is fictional: we create a report, support and follow it, and add evidence. The national official-alert preview preserves agency information and validity; it is not filtered to the selected location or an all-clear. The water scenario is labeled hypothetical arithmetic. A moderator records a reasoned review with an audit history, and a follower receives an in-app update. Finally, the same journeys adapt to small screens. This demonstrates working software, not a user pilot, model accuracy or measured waste diversion.”

Actual desktop/mobile gallery PNGs and full-page screenshots are in `artifacts/browser-qa`; current v3 evidence is in `artifacts/final-demo-v3`; historical trained-model journeys remain in `artifacts/browser-ml-confirmed`. See `docs/browser-qa.md`. The refreshed recording demonstrates the photo-led feed and profile; earlier media remains historical. The scripted narration above is optional and must match the final uploaded cut. Optional narration for the existing recording can follow its captions; retain the current v3 result and small-sample limitations, labeling earlier results historical and check the final uploaded video's accessibility before submission.
