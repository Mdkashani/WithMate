# Architecture and Technical Decisions

## Current evidence
This repository currently contains the documentation baseline. The application source, backend, database schema, build pipeline, and deployed services have not yet been inspected here. Therefore, no technology stack is declared as finalized.

## Architecture goals
- Android-first client with reliable local persistence.
- Clear separation between UI, domain rules, data access, and platform integrations.
- Deterministic financial and shift calculations.
- Offline-first data capture with an explicit synchronization queue.
- Secure per-user backend authorization where a backend is used.
- Replaceable providers for maps, weather, calendar, notifications, and speech.

## Proposed logical boundaries
1. Presentation: screens, navigation, themes, localization, accessibility.
2. Domain: shift state machine, order lifecycle, financial calculations, goals, reporting.
3. Data: repositories, local database, sync queue, conflict handling.
4. Integrations: location, maps, weather, calendar, notifications, TTS, delivery-platform handoff.
5. Backend (if required): authentication, authorization, synchronization, account data, audit events.

These are logical boundaries, not a commitment to a specific framework or deployment topology.

## Decisions pending source inspection
| Decision | Current position | Evidence required |
|---|---|---|
| Mobile framework | Not finalized | Inspect any existing WithMate source and working screens |
| Backend framework | Not finalized | Review existing backend, hosting constraints, and security needs |
| Database | Local-first required; engine not finalized | Compare current implementation and migration needs |
| Mapping | Neshan intended | Verify supported SDK/API, terms, and Android compatibility |
| Weather | Open-Meteo candidate | Verify endpoints, attribution, caching, and operational needs |
| Miare integration | Conditional | Confirm documented and authorized integration surface |
| Speech provider | Optional | Compare Persian voice quality, cost, privacy, and offline fallback |

## Data model candidates
User, RiderProfile, Shift, ShiftEvent, Order, IncomeEntry, ExpenseEntry, Goal, LocationPoint, SyncOperation, NotificationPreference.
Define identifiers, timestamps, currency units, ownership, deletion semantics, and migration strategy before implementation.

## Critical domain rules
- Shift transitions must be validated by a state machine.
- Financial values must use decimal-safe representations and a canonical unit.
- Derived totals must be reproducible from source records.
- Location tracking must be scoped to an active, user-authorized shift.
- Sync operations must be idempotent and recoverable.

## Secrets and configuration
Use environment-specific secret storage for API keys and signing credentials. Never commit secrets, production tokens, keystores, or private user data. Provide an example environment file containing placeholders only.
