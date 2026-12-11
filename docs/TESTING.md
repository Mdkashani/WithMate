# Testing Strategy and Acceptance Criteria

Testing status is currently **not assessed**. The checks below are required before features are called complete.

## Unit tests
- Shift state transitions and duration calculations.
- Break duration versus active duration.
- Duplicate start/end events and retry idempotency.
- Gross income, expenses, net profit, tips, and currency conversion.
- Decimal precision, rounding policy, and zero-denominator handling.
- Distance calculation and GPS outlier filtering.
- Goal progress and report aggregation.
- Order status transitions and validation.

## Integration tests
- Authentication and per-user data isolation.
- Local database persistence and migrations.
- Order, income, expense, and shift repository behavior.
- Offline queue, retry, duplicate delivery, and conflict resolution.
- Map/weather provider error and timeout handling.
- Notification scheduling and duplicate suppression.

## Android device tests
- Install, launch, upgrade, and restart.
- GPS permission denied, approximate location, precise location, and revoked permission.
- Background tracking, battery optimization, weak signal, and network loss.
- Shift recovery after process termination and device restart.
- Audio behavior for start/end only, including silent mode and repeated taps.
- Notifications, quiet hours, and Android permission changes.
- Persian RTL and English LTR, both themes, font scaling, and accessibility.
- Target device: Samsung Galaxy A16.

## Acceptance criteria
A feature is accepted only when:
1. Its expected behavior is documented.
2. Relevant tests exist and pass.
3. Failure and offline states are handled.
4. No known data-loss or authorization defect remains.
5. The tested platform/device and limitations are recorded.

## Reporting labels
- IMPLEMENTED AND TESTED
- IMPLEMENTED BUT NOT FULLY TESTED
- BLOCKED
- NOT IMPLEMENTED

Never report a build, device test, or integration as successful without actual execution evidence.
