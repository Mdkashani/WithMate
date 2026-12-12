# WithMate Requirements Addendum

## Iran holidays and closures

The calendar is operationally important because closures affect rider demand, shift planning, and expected income. Prioritize closure status over commemorative labels.

### Supported calendar window
- Persian calendar only for the initial release.
- Supported years: current Persian year minus five through current Persian year plus five (11 years inclusive). The initial reference window is 1400–1410; calculate the window dynamically from the current Persian year after the initial release.
- No Gregorian or lunar calendar UI is required in this scope.

### Closure categories
1. Nationwide official public holidays.
2. Province-level official closures.
3. City-level official closures.
4. Emergency/ad-hoc closures (weather, air pollution, safety or government orders).
5. Separate institution-specific closures (schools, banks, government offices); never label these as nationwide public holidays.
6. Weekly non-working days, represented separately from exceptional closures.

### Evidence and status
Every closure record must include: Persian date, geographic scope, closure category, affected institutions (if limited), source name and URL/reference, publication/verification time, effective interval, and status.

Statuses: confirmed-official, reported-unverified, changed, cancelled, expired. News reports may create a review alert but must not automatically become confirmed closures. A confirmed status requires an authoritative issuing body or an official published decision. Preserve change history and show the last verification time. If sources conflict, retain the conflict for review rather than silently choosing one.

### Offline behavior
Ship the latest validated calendar dataset with the app and cache subsequent updates locally. When offline, show the cached data and its last verification time. Do not describe stale data as current.

## Daily weather monitoring

- Run a scheduled local-time check every day at 08:00 for the rider's selected/current work city or area.
- Retrieve hourly forecast data for the six-hour window 08:00–14:00, including temperature for each hour, precipitation probability/amount, wind speed/gusts, and relevant air-quality/dust indicators when available.
- Present the hourly temperature sequence in the dashboard and weather detail view.
- Notify the rider when forecast conditions meet validated alert thresholds for dust/poor air quality, strong wind, rain, or unusually low temperature. Distinguish probability/forecast from observed conditions.
- If a material warning appears or worsens after the morning check, refresh when connectivity and provider data permit and send a deduplicated update; do not wait until the next morning.
- Store forecast payload, location, retrieval time, forecast interval, and provider/source. Offline mode shows the last cached forecast with its age.
- Use Open-Meteo as the initial weather provider candidate. Weather alerts and dust detection must use suitable air-quality/particulate data where available; wind speed alone is not sufficient to assert dust.
- Alert thresholds must be documented, configurable, and validated against provider units and local conditions. Never invent a probability or claim a warning is certain when the source reports a forecast.

## Product priority
For WithMate, operational closures and rider safety warnings take precedence over decorative calendar content and non-operational commemorative metadata.


## Initial source register (reviewed 2026-12-12)

| Source | Use | Classification |
|---|---|---|
| University of Tehran Geophysics Institute Calendar Center, official 1405 calendar PDF: https://www.avazehgostar.com/file/pdf/calendar_1405 | Baseline dates and public-holiday labels for 1405 | Official calendar document; verify the PDF against the issuing institution before importing records |
| Tasnim report dated 1405/09/17 on the decree adding new calendar observances: https://newsmedia.tasnimnews.ir/fa/news/1405/09/17/3768404 | Discover newly announced observances and trigger review | News report about an announced decree; not evidence that each observance is a public holiday |

Specific distinction: 9 Esfand is also the anniversary of the death/martyrdom of Ayatollah Seyed Ali Khamenei on 9 Esfand 1404; the later decree names the date “روز حماسه دفاع از ایران”. In the 1405 official calendar, 9 Esfand is already marked as a public holiday because it coincides with the martyrdom of Imam Ali. These are separate reasons/labels on the same date. The new commemorative designation alone must not automatically be treated as a public holiday in later years; closure status must be checked against the official calendar and any closure instrument for that year.

The 1405 source does not establish a complete validated dataset for every year from 1400 through 1410. Missing years must remain marked as awaiting verified source data; do not generate plausible-looking holiday lists.


## Weather data interpretation

- Open-Meteo Weather and Air Quality endpoints are forecast/model products, not direct roadside sensor measurements. The Air Quality API documents PM10, PM2.5 and dust as hourly concentrations in μg/m³, and exposes pollutant-specific AQI values. Forecast source/model and last-fetch time must be visible in the product.
- The initial particulate warning uses PM10-specific US AQI >=101 (the start of the “unhealthy for sensitive groups” band) as an operational caution trigger. It is labelled as elevated particulate matter / possible dust, not proof of a dust storm. The separate CAMS dust variable remains available for later calibrated regional thresholds.
- Global model resolution can be coarser than local street conditions. Do not present modelled forecasts as station observations or as a guarantee of conditions on a particular road.
- Source documentation: https://open-meteo.com/en/docs/air-quality-api


## Build-toolchain compatibility decision

The initial `pubspec.yaml` SDK floor of Dart 3.0 could not resolve the selected published Neshan Maps Flutter SDK: its dependency graph requires Geolocator 14.x, and the published Neshan package line requires Dart 3.10 or newer. The project therefore raises its Dart lower bound to 3.10 and uses Geolocator 14.x. This is a compatibility correction based on Pub's dependency solver, not a feature change. CI must still confirm dependency resolution, analysis and tests after the change.
