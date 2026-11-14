# Water outlook methodology

This module implements original, inspectable water-context statistics. It does
not claim to reproduce another project's code, trained model, or evaluation.

## Forecast windows

`GET /api/water?lat=...&lon=...` retrieves existing weather/river context and
returns summaries covering **1, 2, and 3 UTC calendar days**, beginning at
00:00 UTC today. These buckets include elapsed hours of today and must never
be labeled exact next-24/48/72-hour predictions. Daily precipitation is summed
only when every required day is present and valid. River context is the maximum
of the returned **daily** GloFAS discharge values across each window, not an
instantaneous peak, inundation depth, or locally validated flood threshold.

Missing, duplicated, negative, nonfinite, boolean, or otherwise invalid data
does not become zero. The module checks rainfall and discharge completeness
independently. A rainfall summary can be available while river data is missing.

## Seasonal historical rainfall comparison

Two rolling windows, exactly 30 and 90 days, compare recent modeled
precipitation with season-matched historical totals. These are **not calendar
months, SPI-1/SPI-3, operational drought classes, or calibrated probabilities**.

The historical baseline is requested from Open-Meteo's archive for 1991–2020.
Both historical and recent archive requests explicitly select `models=era5`
and UTC, avoiding a changing best-match model selection between periods.
ERA5 is gridded reanalysis, not an observed local rain gauge. The precipitation
variable includes water-equivalent snowfall where relevant.

For a chosen end-date, each historical year supplies one total for the same
calendar end-date and the same rolling length. A historical window is used
only when every day is valid, and years at or after the analysis year are
excluded. Missing early-1990 data can exclude 1991 windows that extend across
New Year. At least 20 complete annual totals are required. February 29 maps
to February 28 in non-leap baseline years; this convention is explicit in the
response and should be considered when interpreting leap-day results.

The empirical percentile is:

`100 × (number of historical totals below the recent total + 0.5 × number tied) / complete baseline years`

Ties use a tiny floating-point tolerance. A zero total against an entirely zero
baseline ranks at the midpoint, rather than implying exceptional drought.
The response includes baseline sample count, included/omitted years, historical
median, and percentage departure from that **median**. Departure is undefined
when the median is zero, so the API returns null rather than infinity.

The minimum 20-year sample is an explicit prototype quality gate, not a claim
that this is a standardized operational index. A 30-year baseline remains
preferable. The implementation does not fit a gamma distribution or transform
probabilities to standard-normal SPI values. WMO's SPI guidance describes a
different standardized index and is included as context for future work:
https://www.droughtmanagement.info/literature/WMO_standardized_precipitation_index_user_guide_en_2012.pdf.

## Reporting lag and provenance

The desired analysis end-date is yesterday UTC. A recent archive request
includes 105 days so a complete 90-day rolling window remains possible when
ERA5 reports several days behind. If the latest valid day is no more than
10 days behind the desired end-date, the comparison uses that day and returns
`status: delayed`, the actual `as_of`, `desired_as_of`, and
`reporting_lag_days`. This is delayed context, **not current-day drought**.

Data older than that limit yields no lagged comparison. Internal gaps remain
invalid even when the end-date is shifted. The API includes missing-day counts,
examples, quality counters, provider failures, source URLs, model identity,
retrieval times, and explanatory text. Historical baselines are cached for a
day per rounded location; failed lookups retry after five minutes. The combined
water response is cached for 15 minutes. No satellite raster, local impacts,
trained flood/drought predictor is implied. A separate bounded official Sachet RSS/CAP preview is documented in live-providers.md; it is national and does not location-match warnings.

Provider references:

- https://open-meteo.com/en/docs/historical-weather-api
- https://open-meteo.com/en/docs
- https://open-meteo.com/en/docs/flood-api
- https://sachet.ndma.gov.in/

## Verification

`python -m unittest discover -s tests -p test_hydro.py -v` checks synthetic
fixtures for percentile rank, ties, missing and duplicate days, invalid values,
baseline exclusion, minimum sample size, zero baselines, future leakage,
leap-day policy, calendar forecast sums, river maxima, cache behavior, delayed
dates, excessive lag, and offline failures. These verify calculation behavior;
they are not forecast-skill validation or measured real-world results.

Live archive retrieval remains dependent on provider/network access. A
production warning system additionally requires appropriate local thresholds,
ground observations, impact validation, timestamp monitoring, official alert
integration, and independent evaluation of false alarms and missed events.
