# Roadmap and Delivery Priorities

This roadmap describes intended work, not completed functionality.

## Phase 0 — Establish the baseline
- [x] Flutter foundation and initial repository structure.
- [x] Domain model and handwritten Hive adapter baseline.
- [ ] Execute Flutter tests and inspect compatibility/migration risks.
**Exit criteria:** reproducible baseline and evidence-based status report.

## Phase 1 — Core local services
- [x] App settings service baseline.
- [x] Hive database bootstrap and 60-day pruning baseline.
- [x] Energy state service baseline.
- [x] Persian digit/number parsing baseline.
- [x] Offline Jalali conversion for 1400–1410 baseline.
- [ ] Expand migration, retention, parser and calendar boundary tests; run them in Flutter.
**Exit criteria:** deterministic offline services with passing tests.

## Phase 2 — Rider decision logic
- [ ] Ranking and hourly goal calculations.
- [ ] Field-template learning.
- [ ] Trip session state machine.
- [ ] Daily memory and summaries.
- [ ] Offline statistical insights and thresholds.
**Exit criteria:** deterministic domain tests pass.

## Phase 3 — Weather and calendar operations
- [ ] Official Iran holiday and closure dataset for the supported Persian-year window.
- [ ] Source/provenance, geographic scope, verification timestamp and change history for closures.
- [ ] Separate nationwide, provincial, city, emergency, institution-only and weekly closures.
- [ ] Daily 08:00 local-time weather check and hourly 08:00–14:00 forecast display.
- [ ] Temperature per hour, rain, wind/gust and dust/air-quality monitoring.
- [ ] Deduplicated weather alerts and offline cache with freshness labels.
**Exit criteria:** provider units, alert thresholds, scheduler, cache and notification behavior verified.

## Phase 4 — Remaining integrations
- [ ] Location and Neshan map/route capability, subject to API verification.
- [ ] Notifications, TTS, speech and sound services.
- [ ] Calendar repository/provider and smart calendar estimates.
**Exit criteria:** data provenance, fallback behavior, and error states verified.

## Phase 5 — Runtime and Android platform
- [ ] Foreground, overlay and background isolate bootstrap.
- [ ] Kotlin Application and MainActivity.
- [ ] Read-only Accessibility Service and platform channels.
- [ ] Manifest, permissions and Android-version compatibility.
**Exit criteria:** Android integration tests on target hardware.

## Phase 6 — Overlay and UI
- [ ] Profitability overlay and field-learning confirmation flow.
- [ ] Screens and navigation in the agreed build order.
- [ ] Localization, RTL/LTR, theme and accessibility audit.
**Exit criteria:** all core screens render and critical flows are tested.

## Phase 7 — Verification and APK
- [ ] Unit/widget tests and regression suite.
- [ ] Static analysis and dependency/build verification.
- [ ] APK release build, install and device test.
- [ ] Security, privacy, battery and offline review.
**Exit criteria:** reproducible APK and evidence-based test report.

## Priority rule
Complete and stabilize the shift/order/finance workflow and operational weather/closure features before optional AI, premium, or third-party integrations.
