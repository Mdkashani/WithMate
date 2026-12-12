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
