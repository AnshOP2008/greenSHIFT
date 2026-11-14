# greenSHIFT research and implementation decisions

Initial research checked 13 November; focused follow-up checked 14 November 2026. This is not an exhaustive survey of sustainability competitions. Award status comes from organizer pages where available; product descriptions are authors' claims, not independently measured accuracy or impact. No competitor code, brand assets, or datasets have been copied merely because they were researched.

## New ideas ranked for credible impact — 14 November

The [current event overview](https://green-shift-hacks.devpost.com/) publishes Environmental Impact as its criterion. Our strongest differentiation is an evidence trail from an uncertain observation to a useful action. The following are design recommendations, not claims of finished functionality or environmental outcomes.

1. **Decision receipt after disposal guidance.** Record material chosen/confirmed, clarification answers, advice source, local-acceptance unknowns, and the user's completed action. This makes a claim auditable while avoiding invented carbon scores. Evaluate task correctness and time with real consented users rather than counting clicks as benefit.
2. **Material clarification before confidence.** Ask whether the object is mixed material, has food residue, or contains a battery. Separate image-class scores from actual collection acceptance. The [US EPA recycling guidance](https://www.epa.gov/recycle/how-do-i-recycle-common-recyclables) stresses local program differences and special handling; it is background evidence, not Indian municipal authority. A resin symbol alone does not establish local acceptance.
3. **Field-photo challenge set.** After model selection, evaluate independently sourced/permissioned photos of mixed packaging, multiple objects, batteries/electronics and non-waste. [TACO](https://github.com/pedropro/TACO) provides in-context litter annotations, but rare categories, image licensing and taxonomy mapping require review. A cropped annotated object test is not whole-scene detection or an independent local-user pilot. Never tune on the final challenge set.
4. **Official alerts as preserved documents.** [NDMA's CapFeed page](https://sachet.ndma.gov.in/CapFeed) links a current [CAP XML integration guide](https://sachet.ndma.gov.in/docs/Integration_Guide_For_Agencies.pdf). The guide describes fetching individual identifiers and mandates ETag/If-None-Match caching and 200/304 handling. It does not, by itself, document a complete discovery endpoint. Integrate only after documented discovery, coverage, expiry and permitted access are established; retain source/agency/area/severity/issue/expiry and never turn community reports into official alerts.
5. **Separate investigation from accusation.** Put wind, pollutant model time, mapped source tags and satellite acquisition time beside each other. Show missing evidence and alternative explanations; map proximity is a lead, not emissions attribution. Keep river proxies and rainfall deficits separate from observed street flooding.

Fresh text-tool requests to the three supplied live reference deployments failed on 14 November. The Neural Storm site returned no readable body; previously documented live observations are historical and have not been independently reverified in this follow-up. Do not describe this as a new visual comparison or reuse competitor metrics.

## Comparable projects

| Project | Verified status and primary evidence | Useful strength | Limitation/gap visible in reviewed description | Original greenSHIFT response |
| --- | --- | --- | --- | --- |
| WasteWise | Mill Hacks First Place, [project](https://devpost.com/software/wastewise-bz60w5) and [organizer gallery](https://millhacks.devpost.com/project-gallery) | Concise image-to-disposal experience; TensorFlow CNN and Streamlit | Reviewed description does not establish local municipal rules, uncertainty calibration, or actual collection outcomes | Ask contamination/material questions, disclose uncertainty, connect guidance to local options and recorded action |
| Trash Talk | Mill Hacks Runner Up, [project](https://devpost.com/software/trash-talk-t8k1nm), same organizer gallery | Familiar activity/leaderboard feedback; image recognition via OpenRouter | Local drop-off/pickup integrations were listed as future work; emissions-points claims were not independently validated | Keep outcomes separate from engagement; avoid unsupported carbon savings; use a direct scan-to-action journey |
| WE | Winner of a local incubation hackathon and Solution Challenge 2021 top-50, **not** a global top-three winner; [Google account](https://developers.googleblog.com/from-idea-to-impact-how-a-team-from-solution-challenge-launched-an-environmentally-focused-social-enterprise/) | Links user feedback to physical recycling bins and QR interactions | Dedicated-bin deployment implies operational partnerships | Build a transparent action record, with self-reported and verified events kept distinct |
| Waterwise | NASA Space Apps 2024 Best Use of Data, [NASA winners announcement](https://www.nasa.gov/learning-resources/stem-engagement-at-nasa/nasa-international-space-apps-challenge-announces-2024-global-winners/) | Turns Earth observations into water-availability decisions | Agricultural use case differs from urban environmental action | Retain data provenance and explain how each environmental signal supports a decision |
| Landsat Connect | NASA Space Apps 2024 Best Mission Concept, same NASA announcement | Location-based access to observations and overpass notifications | Overpass availability is not real-time ground sensing | Make scene acquisition time, coverage, and observation/model distinction visible |
| G.R.O.W. | NASA Space Apps 2024 Local Impact, same NASA announcement | Makes wildfire GIS information accessible | Public announcement does not establish predictive accuracy | Translate environmental data into understandable local context without inventing forecast skill |
| FloodGate | Earth Prize 2024 winner; [organizer winner page](https://www.theearthprize.org/the-earth-prize-2024/flood-gate). Environmental competition, **not identified as a hackathon** | Community-centered flood prediction/planning presentation | Organizer narrative is not a reproducible benchmark for our geography | Treat flood risk as a separate validated modeling problem; distinguish official alerts from experimental indicators |
| Waste To Wealth | Third place, institute category, MPCB National E-Waste Hackathon; [official results PDF](https://www.mpcb.gov.in/sites/default/files/whats_new/2023-10/List_of_winners_of_hackathon-for_website_Updated.pdf) | Household-to-recycler connection directly addresses disposal completion | Results sheet supplies title/rank, not source code or performance evidence | Emphasize accepted materials and disposal follow-through; do not invent partnerships |

Smart India Hackathon was searched. An [official government SIH 2024 report](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2085000&lang=2&reg=48) verifies named winners but does not map the relevant waste functionality in sufficient detail; no waste-project winning rank is inferred. A Devpost badge saying “Participation in Smart India Hackathon” is not evidence of winning SIH.

## Priority decisions

| Priority | Improvement | Benefit | Feasibility / operating constraint |
| --- | --- | --- | --- |
| 1 | Recognition → clarification → preparation → disposal → action history | Completes a daily sustainability task | Feasible with small taxonomy; local instructions must be verified |
| 2 | Evidence-aware community reports, support, following, status updates | Helps surface shared problems while preserving uncertainty | Local prototype feasible; production requires identity, moderation, and abuse controls |
| 3 | Sourced live environmental overview | Gives context for local decisions | API availability, scale, attribution, and usage terms apply |
| 4 | Satellite discovery and source exploration | Adds explainable environmental evidence | Scene metadata alone is not change detection or causal attribution |
| 5 | Flood/drought indicators and official alert links | Makes risk information easier to find | Requires regional validation before claiming prediction/early-warning performance |

This ordering is our implementation judgment, not a published judging rubric. The event's published criterion is Environmental Impact. Breadth should not replace a complete, measurable core journey.

## Data and model candidates

| Source | Appropriate role | Constraint and implementation rule |
| --- | --- | --- |
| [Open-Meteo air quality](https://open-meteo.com/en/docs/air-quality-api) | CAMS-based modeled pollutant context and documented AQI scales | Label modeled; never call it a nearby ground monitor. Label US AQI explicitly if used in India; never relabel as CPCB AQI. Show source and timestamp. Attribute Open-Meteo and underlying CAMS providers as required. |
| [Open-Meteo flood](https://open-meteo.com/en/docs/flood-api) | GloFAS modeled river-discharge series | About 5 km spatial resolution; closest river can be misselected. Not a street-level inundation warning or measured river gauge. Local thresholds require historical evaluation. |
| [OpenAQ v3](https://docs.openaq.org/api), [authentication](https://docs.openaq.org/using-the-api/api-key) | Available ground-station pollutant measurements | API key required in X-API-Key header; keep server-side. Check observation freshness, station distance, coverage, and underlying licenses. No station nearby is a valid state. |
| [NDMA SACHET](https://sachet.ndma.gov.in/About), [documented RSS entry point](https://sachet.ndma.gov.in/CapFeed) | Official Indian multi-hazard warning information | RSS integration is documented by publisher; preserve agency, geometry, issue/expiry and severity. Portal links alone must not be described as an integrated live alert feed. |
| [TACO](https://github.com/pedropro/TACO) | Real-world litter detection/segmentation research | Diverse scenes and hierarchical annotations; repository code license does not automatically establish every image's reuse permissions. Review per-image provenance and current data terms before redistribution. |
| [TrashNet](https://github.com/garythung/trashnet) | Simple image classification baseline | Controlled-background dataset does not establish field accuracy. Review dataset terms separately from code license; retain local mixed-material and unknown-item evaluation. |
| [Copernicus Data Space documentation](https://documentation.dataspace.copernicus.eu/) | Sentinel products and satellite discovery | Check current collections, authentication, cloud cover, scale, and timestamps. Downloading or listing scenes is not extracting flood boundaries, proving tree-clearing illegality, or attributing pollutants. |

## Evaluation and impact plan

Use realistic independently labeled photos, with a split by item/scene to avoid near-duplicate leakage. Record per-class precision/recall, macro-F1, unknown-item abstention, clarification rate, latency, and disposal-advice correctness. Compare a majority baseline, a pretrained baseline, and any fine-tuned model under the same held-out split. Model probabilities must not be called calibrated confidence without a calibration evaluation.

For a small user pilot, measure correct disposal choices and task time before/after assistance. Record participant count, task selection, uncertainty, and consent. Scans and support votes are engagement; user-confirmed disposal is self-report; measured collector handoff is stronger outcome evidence. No pilot or model results are claimed here.

For flood/drought forecasts use geographic and temporal holdouts, event labels, lead time, false-alarm/miss rates and a persistence/climatology baseline. Distinguish drought monitoring from drought forecasting. Weather thresholds alone do not establish early-warning skill. For attribution, overlays/correlation provide hypotheses, not proof of causation.

## Research limits

NASA's linked Waterwise and G.R.O.W. project pages returned 502 during this review, so their technical internals were not inspected; the organizer's award statement remains the evidence used. Copernicus STAC documentation request timed out. No accuracy numbers from competitors were reproduced or treated as validated. Deployment, paid data, authority contact, and final submission remain subject to the user's explicit authorization.

## Neural Storm design follow-up

See `docs/design-research.md` for observed live-interface patterns from JanaVaani (#1), JalDrishti (#2), and AirSourceX (#4), with placements checked against [the organizer](https://neuralstorm.dev/). These references inform original navigation, data-status labeling, local evidence presentation and a focused water-analysis workspace. No competitor code, screenshots, or assets were copied.

Source-method review must distinguish interface claims from tested science: SHAP explains a model rather than establishing physical causality; a historical fit is not a temporal holdout forecast; a heuristic threshold is not a calibrated event probability; and synthetic or scenario inputs must remain labeled. These are general review criteria and greenSHIFT requirements, not accusations about the referenced teams. Record exact repository provenance before making any code-specific comparison; similarly named JalDrishti repositories are not interchangeable.

Specific reference provenance: [organizer-linked JalDrishti source](https://github.com/nikhilkunte645-maker/jaldrishti-flood-drought-warning), main commit `c6aa9aa`, reviewed by the implementing agent on 13 November 2026. Its `src/features.py` defines a flood target from future modeled-discharge exceedance of a training-period 95th percentile. Such proxy labels can support a defined statistical task but do not by themselves establish real inundation forecasting skill. README metrics were not reproduced and are not greenSHIFT results. An MIT badge alone does not establish a verified standalone LICENSE; code/weights/assets were not reused. The text research tool could not fetch the repository in a follow-up attempt, so these code observations are attributed to that implementing-agent inspection. See `docs/water-methods.md` for the corresponding methodological decisions.
