# Roadmap and Delivery Priorities

This roadmap describes intended work, not completed functionality. Reorder it after inspecting the actual source and current build.

## Phase 0 — Establish the baseline
- [ ] Inspect all existing WithMate source and prior implementation artifacts.
- [ ] Identify the actual framework, app entry points, dependencies, and current build status.
- [ ] Record existing screens, working features, known defects, and test coverage.
- [ ] Confirm repository structure and development workflow.
**Exit criteria:** reproducible baseline and evidence-based status report.

## Phase 1 — Reliable core
- [ ] Authentication and profile.
- [ ] Local persistence and data migrations.
- [ ] Shift state machine and recovery.
- [ ] Manual order management.
- [ ] Income, expense, and net-profit calculations.
- [ ] Dashboard and goals.
**Exit criteria:** domain unit tests pass; no data loss in basic offline/restart scenarios.

## Phase 2 — Rider operations
- [ ] Location permission and shift-scoped GPS tracking.
- [ ] Neshan map and route capability, subject to API verification.
- [ ] Distance calculation and GPS anomaly handling.
- [ ] Breaks, notifications, and shift sounds.
**Exit criteria:** tested on target Android hardware with permission, battery, and interruption scenarios.

## Phase 3 — Insights and supporting services
- [ ] Reports and export.
- [ ] Weather and calendar.
- [ ] Explainable assistant using actual records.
- [ ] Persian TTS and accessibility refinements.
**Exit criteria:** data provenance, fallback behavior, and error states verified.

## Phase 4 — Sync, hardening, and release
- [ ] Backend sync and conflict handling, if required by the verified architecture.
- [ ] Security and privacy review.
- [ ] RTL/LTR, theme, and accessibility audit.
- [ ] Automated build and release pipeline.
- [ ] APK installation and regression test report.
**Exit criteria:** release candidate, reproducible build, and documented known limitations.

## Priority rule
Complete and stabilize the core shift/order/finance workflow before expanding into optional AI, premium, or third-party integrations.
