# Water intelligence: methods, reference lessons, and evaluation

## Scope and current claim boundary

greenSHIFT combines sourced rainfall and river context, an exploratory satellite catalogue, descriptive historical rainfall comparisons, community reports and access to official warning sources. These are distinct evidence types. A community vote is not a hydrological observation; a satellite scene listing is not inundation mapping; a river-discharge forecast is not a prediction of water depth at a street address.

An experimental interface must identify the data's source, spatial coverage, issue/observation time, target dates and missing-data states. It must not invent a calibrated risk probability, official warning status, impact count, or measured forecast skill.

## Lessons from the supplied Jaldrishti reference

Reference: [Jaldrishti flood/drought warning repository](https://github.com/nikhilkunte645-maker/jaldrishti-flood-drought-warning). The parent project's review inspected the README and relevant feature/model files at commit `c6aa9aa`. This reference is useful for studying how a water application can combine multi-horizon outlooks, regional context, explanatory information and a readable user interface. Its reported results belong to its authors and are not greenSHIFT measurements. No reference code, weights, branding, or results have been copied.

A README license badge alone is insufficient permission evidence for code reuse. The review did not establish a standalone license file in the inspected root listing. This project therefore uses an original implementation and links to the reference for attribution rather than redistributing its implementation.

The methodological lesson is to make the predicted event precise. A threshold exceedance of modeled GloFAS discharge can be a useful **discharge-exceedance proxy**. It is not the same target as independently observed inundation, property damage, road closure, or an official flood declaration. Likewise, daily one-, two- and three-day target windows should not be described as exact 24-, 48- and 72-hour warning lead times unless the timestamps and aggregation support that interpretation.

When inspecting or adapting any published approach, check whether forecast targets cross the temporal split; whether missing early lag features were backfilled from later observations; when daily rainfall totals became available; whether thresholds were fitted only on training data; and whether historical reanalysis was available in real time at each issue timestamp. These are validation questions, not a claim that any public project's performance has been independently reproduced here.

## Historical rainfall comparison: useful, but not SPI

The intended descriptive drought context compares recent 30- and 90-day rainfall totals against a seasonally matched 1991–2020 baseline and reports empirical percentiles together with sample count, missingness and dates. No gamma distribution fitting, zero-rainfall adjustment, normal-score transformation, standardized precipitation index calibration, soil-moisture assimilation or crop-impact model is implied.

Call these **seasonal rainfall percentiles**, never a validated SPI score or a universal drought diagnosis. A percentile describes rarity within the specified baseline and does not by itself establish water availability, agricultural stress or future drought. Daily rainfall reanalysis is a modeled historical reconstruction; it must be labeled accordingly. Sparse/failed baseline retrieval should leave the percentile unavailable rather than substituting invented conditions.

## Explanations and scenarios

Wind, rainfall and mapped facilities can support exploration. SHAP or feature importance, if later implemented, explains a model's dependence on its inputs under particular assumptions. It does not prove physical causation or identify a responsible polluter. Show model explanations separately from causal source attribution.

A user-adjusted rainfall scenario should show deterministic arithmetic and the assumptions being changed. It must be labeled hypothetical and must not transform arbitrary scenario inputs into invented probability values. In particular, increasing a rainfall slider does not prove a particular percentage increase in real flood risk. English/Hindi explanatory templates can improve accessibility; they are not certified translations of official warnings.

## Original offline benchmark

`ml/water_evaluate.py` is an original, dependency-free CLI for evaluating dated forecasts supplied by the project owner. It does not train a model, download a dataset, choose a warning threshold, or generate a performance claim without real input records.

CSV columns:

| Column | Meaning |
| --- | --- |
| `site_id` | Optional gauge/catchment identifier; use separate runs where thresholds differ |
| `issue_date` | ISO calendar date on which forecast inputs were available |
| `target_date` | ISO target date; must match the specified calendar-day horizon |
| `horizon_days` | 1, 2, or 3 calendar days |
| `observed_discharge_m3s` | Target-date reference discharge; distinguish gauge observation from modeled reconstruction in dataset documentation |
| `forecast_discharge_m3s` | Forecast generated using information available at issue time |
| `initial_discharge_m3s` | Last discharge available at issue time; used by persistence baseline |
| `forecast_probability` | Optional [0,1] event probability; requires explicit event/model provenance |
| `observed_inundation` | Optional independent 0/1 inundation reference; required for inundation-label evaluation |

`ml/water-manifest.example.csv` contains the header only. It supplies no invented events or benchmark results.

Example invocation **after** supplying a real licensed CSV and fixing externally justified thresholds:

```powershell
python ml/water_evaluate.py data/water-forecasts.csv --validation-start 2021-01-01 --test-start 2022-01-01 --discharge-threshold 500 --label-mode discharge-proxy --output data/water-evaluation.json
```

The dates and threshold above illustrate command syntax only; they are not recommended thresholds or evidence for a specific region. The threshold must be location-appropriate and determined without consulting test outcomes. If supplied probabilities are used, add `--score-definition` describing exactly which event they score and how they were produced. To classify warnings using a previously selected probability cutoff, also supply `--probability-threshold`.

The evaluator partitions issue dates chronologically into training, validation and test intervals, purges training/validation rows whose target dates touch the following interval, and scores only test rows. A date label cannot prove feature availability; the dataset owner must audit it. The same forecast origin/site/horizon cannot appear twice. Temporal purging does not remove upstream model contamination or replace held-out geography.

For each horizon, output includes sample count, true positives/negatives, false alarms, misses, precision, recall, F2, false-positive rate, false-alarm ratio, discharge MAE and a persistence baseline. Missing horizons are explicit, and undefined metrics are null. With supplied scores, Brier error and scored sample count are reported. A low Brier error alone is not a calibration assessment; reliability plots and comparison against a training-derived climatology baseline remain necessary.

In `discharge-proxy` mode, labels are reference discharge exceeding the fixed threshold. In `inundation` mode, labels come exclusively from the supplied inundation column. The script never infers observed flooding from a high discharge value. Inundation labels still need independent provenance and spatial/temporal alignment.

F2 emphasizes recall in a particular precision/recall summary. It does not automatically encode a four-to-one operational damage cost, establish a decision threshold, or justify deployment. Decision costs should be specified separately with local stakeholders and tested against the intended action.

## Remaining evidence required

No real water-prediction benchmark has been run for greenSHIFT. The automated evaluator tests use clearly marked synthetic fixtures solely to verify arithmetic, boundary purging and input validation. They do not measure hydrological performance.

Before claiming an early-warning capability: obtain permissioned and timestamped observations, preserve archived forecast vintages, define location-specific actions and event labels, freeze preprocessing/thresholds before testing, compare against persistence and seasonal climatology, evaluate held-out seasons/locations and actual event-level lead times, inspect false alarms/misses, and validate any probabilities. Retrospective results from reanalysis alone cannot establish operational forecast performance.

Run code checks with `python -m unittest discover -s ml -p 'test_*.py' -v`. These are software checks, not forecast validation.

## Primary technical references

- [Open-Meteo weather API](https://open-meteo.com/en/docs): source/variable/timestamp contracts.
- [Open-Meteo flood API](https://open-meteo.com/en/docs/flood-api): modeled river-discharge context and coverage.
- [Copernicus GloFAS](https://global-flood.emergency.copernicus.eu/): global flood forecasting and monitoring service.
- [NDMA Sachet](https://sachet.ndma.gov.in/): authoritative India warning source; external link does not imply an integrated feed.
- [World Meteorological Organization SPI user guide](https://library.wmo.int/records/item/39629-standardized-precipitation-index-user-guide): methodological reference; the implemented percentile view is not SPI.

## Live evidence update — 14 November 2026 IST

See [live provider validation](live-providers.md) for successful weather, air, GloFAS, ERA5 and STAC retrieval and the new official national Sachet RSS/CAP preview. This preview is separate from water statistics, is not matched to the chosen location, and does not establish an operational local warning system. No real water-prediction benchmark has been run.
