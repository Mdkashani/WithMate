# WithMate
**Smart Operations & Financial Assistant for Delivery Riders**

WithMate is an Android-first companion for delivery riders and gig workers. It helps riders manage shifts, orders, routes, income, expenses, and day-to-day work decisions in one place.

> Product direction and requirements are documented here. A feature must not be described as implemented until its code and tests have been inspected.

## Product goals
- Track work shifts, breaks, and active time reliably.
- Record orders, income, tips, and operating expenses.
- Calculate gross income, expenses, and net profit without double counting.
- Provide map and route assistance, with Neshan as the intended mapping provider.
- Work offline and synchronize safely when connectivity returns.
- Offer useful, explainable insights based on the rider's own records.

## Core navigation
Home · Map · Orders · Income · Profile

## Project status
**Documentation baseline created.** The application source, backend, integrations, and build status have not yet been verified in this repository.

## Documentation
- [Product specification](docs/PRODUCT_SPEC.md)
- [Architecture and technical decisions](docs/ARCHITECTURE.md)
- [Roadmap and delivery priorities](docs/ROADMAP.md)
- [Security and privacy](docs/SECURITY.md)
- [Testing and acceptance criteria](docs/TESTING.md)

## Important implementation principles
1. Inspect existing source before selecting or changing the technology stack.
2. Keep financial calculations deterministic and decimal-safe.
3. Persist critical shift and order data locally; never silently discard unsynchronized data.
4. Request location permissions transparently and track location only for an explicit product purpose.
5. Keep API keys and credentials out of source control.
6. Distinguish implemented, tested, partially tested, blocked, and unimplemented features.

## Repository structure
```text
WithMate/
├── README.md
└── docs/
    ├── PRODUCT_SPEC.md
    ├── ARCHITECTURE.md
    ├── ROADMAP.md
    ├── SECURITY.md
    └── TESTING.md
```

## Current scope
The initial target is Android, with the Samsung Galaxy A16 as an important reference device. iOS compatibility may be considered later without compromising the Android-first delivery.

## Contributions and changes
Changes should be small, reviewable, and accompanied by relevant tests and updated documentation. Do not commit real credentials, personal rider data, production tokens, or private location histories.
