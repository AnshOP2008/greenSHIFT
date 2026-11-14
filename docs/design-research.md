# greenSHIFT design research: Neural Storm references

Reviewed 13 November 2026. This document records design inspiration and the boundaries of what was observed. It does not claim that another project's visible charts, model explanations, or awards independently validate its science.

## References and award evidence

The [Neural Storm organizer site](https://neuralstorm.dev/) identifies these placements and project links:

| Placement | Team / project | Live reference |
| --- | --- | --- |
| 1 | Maximus Decimus Meridius / JanaVaani | [JanaVaani](https://jana-vaani.vercel.app/) |
| 2 | TEAM PRAHAR / JalDrishti | [JalDrishti](https://jaldrishti-warning.streamlit.app/) |
| 4 | AirSource X / AirSourceX | [AirSourceX](https://airsource-x-605775397403.asia-south1.run.app/) |

Visual observations below come from the implementing agent's direct live browser inspection of these applications. The text-oriented research tool could read the organizer's indexed descriptions but could not fetch the three application interfaces. No source-code or asset reuse is implied by visual inspection. The organizer labels AirSource X fourth; it is not described here as a top-three finisher.

The organizer-linked JalDrishti [source repository](https://github.com/nikhilkunte645-maker/jaldrishti-flood-drought-warning) was reviewed by the implementing agent at main commit `c6aa9aa` on 13 November 2026. Source review is distinct from the visual observations below. In `src/features.py`, flood targets use future exceedance of a training-period 95th-percentile GloFAS-discharge threshold. This predicts a defined discharge-proxy event, not independently verified inundation. README metrics are project-reported results and were not independently reproduced. An MIT badge was visible, but a standalone LICENSE was not verified; no source code or weights were reused.

## Observed interface patterns

| Reference | Directly observed | Design interpretation for greenSHIFT |
| --- | --- | --- |
| JanaVaani home | Dark hero, large plain-language heading, orange primary action, multilingual labels | Start with an understandable purpose and a clear primary action; make language support explicit where it works |
| JanaVaani public dashboard | Light dashboard with KPI row, map, filters, before/after presentation, explicit MOCK badge | Put local evidence and community follow-through near each other; distinguish demonstration data visibly |
| JalDrishti | Dark navy/cyan app shell, basin selectors, flood/drought/audit/operations tabs, map and three snapshot KPIs, horizon cards, SHAP chart sandbox | Give water analysis a dedicated workspace with time horizons, audit context, and an unmistakable separation between scenarios and observations |
| AirSourceX | Dark teal palette, evidence-oriented headline, explicit historical-data banner, source selector, four KPIs and station/time chart | Source identity and data period should accompany the first numbers users see; make observation history legible |

These are interface observations, not assertions that any visible mock, historical, sandbox, or modeled output is incorrect. A SHAP chart can explain a model's internal behavior; its presence alone does not prove causal attribution or future forecasting skill. Similarly, an award establishes competition recognition, not universal deployment suitability.

## Chosen greenSHIFT direction

greenSHIFT's frequent tasks are everyday actions, so the main experience keeps a light warm surface, forest-green brand, strong typography, clear cards and one obvious waste-scanning action. Community reports use readable status labels, evidence controls and distinct support/follow actions. Empty and unavailable states are first-class content rather than blank charts.

A denser analytical workspace can use a darker treatment while retaining the same green brand, type scale, navigation conventions and accessibility. The purpose of the visual change is to distinguish a focused investigation context, not to create a separate unrelated product. Weather/air/water sources and observation timestamps should stay visible in either treatment.

## Concrete adoption rules

1. **One primary action per task.** Scan/choose material for disposal; report/follow an issue for community; select location/horizon for environmental analysis.
2. **Meaningful metric labels.** Confirmed user actions are not diverted kilograms. Modeled discharge is not measured flood depth. Percentile context is not probability of drought.
3. **Source first.** Show provider, data type, issue/observation time and geographic scale near environmental numbers. Never silently relabel historical values as current.
4. **Separate scenarios.** Scenario controls need an explicit sandbox banner, chosen assumptions and no implication of an official alert.
5. **Audit-friendly output.** A water summary/export should carry selected location, dates, assumptions, source status and limitations so context is not lost when shared.
6. **Language support with a bounded promise.** English/Hindi summaries can help understanding, but only functioning translated content should be advertised as bilingual. Untranslated provider advisories should retain their original source text.
7. **Evidence does not equal legality or causality.** Vegetation loss can support investigation; source proximity can suggest a hypothesis. Preserve these boundaries in labels and exports.
8. **No copied identity.** Do not copy code, logos, screenshots, illustration assets, text, or exact page compositions. The patterns inform an original greenSHIFT design.

## Intended water-workspace validation

Check calendar-day horizon labeling, timezone boundaries, missing forecast dates, reference periods for seasonal percentiles, and insufficient-history behavior. Explain the difference between a descriptive 30/90-day indicator and a validated drought predictor. Preserve observation-versus-model distinctions in scenario comparisons and downloaded summaries. These are validation requirements; their presence in this design document does not certify the implementation.

## Limits of this review

The live browser review covered visible screens, not all authenticated, interactive or backend paths. No competitor benchmark was reproduced. Rankings were checked against the organizer, while methodology requires source inspection and independent validation. A source-method critique should state exactly which calculation, split or input is under review rather than speculate about authors' intent.
