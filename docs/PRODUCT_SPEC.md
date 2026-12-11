# Product Specification

## 1. Product definition
WithMate is a smart daily operations and financial companion for delivery riders and gig workers. It is not a delivery marketplace and does not dispatch customer orders.

## 2. Target users and platform
- Primary user: an individual delivery rider managing work across one or more delivery platforms.
- Initial platform: Android.
- Reference device: Samsung Galaxy A16.
- Interface languages: Persian-first with complete RTL support; English and LTR support are also required.

## 3. Core navigation
Home, Map, Orders, Income, Profile.

## 4. Functional requirements

### 4.1 Account and profile
- Onboarding, sign-up/sign-in, profile, preferences, privacy controls, and account deletion.
- Authentication and user data must be isolated per account.

### 4.2 Dashboard
Show gross income, expenses, net profit, progress toward the selected target, completed orders, active hours, breaks, distance, income per active hour, and average income per order.
Weather information must come from a real provider and show its update context.

### 4.3 Shift lifecycle
Support start, pause, resume, break start/end, shift completion, and history.
- Persist state across app restarts and device restarts where platform permissions allow.
- Calculate active and break durations separately.
- Protect against duplicate events caused by repeated taps or retries.
- Define and test behavior for interrupted sessions.

### 4.4 Location and route tracking
- Obtain location only after clear permission and user action.
- Record timestamped location points during an active shift when tracking is enabled.
- Filter implausible GPS jumps and handle weak signal, offline periods, and battery constraints.
- Explain background-location behavior and provide an obvious tracking state.
- Map provider target: Neshan. Verify current SDK/API capabilities and terms before implementation.

### 4.5 Orders
Manual order entry must remain available regardless of third-party integrations.
Suggested fields: order ID, date/time, origin, destination, income, tip, expenses, distance, duration, status, notes, and associated shift.
Support create, edit, delete, search, filters, and history.

### 4.6 Delivery-platform integration
Miare Courier (Android package: ir.miare.courier) is a possible integration target.
Use only documented, authorized APIs, SDKs, intents, or app/deep links. Do not bypass authentication or reverse-engineer private interfaces. If no supported integration exists, mark it blocked/unavailable and retain manual entry.

### 4.7 Financial records
Income categories: delivery income, tips, and other income.
Expense categories: fuel, maintenance, repairs, depreciation, internet, parking, and other expenses.
Core formula: Net Profit = Gross Income - Total Expenses.
Derived metrics include income per active hour, net profit per active hour, cost per kilometer, and average order income.
Use decimal-safe arithmetic, handle zero denominators, and define a single canonical currency representation. Default display currency: toman, with explicit rial/toman conversion.

### 4.8 Reports and goals
Daily, weekly, and monthly reports; gross and net targets must be distinguishable.
Reports may include income, expenses, net profit, active hours, distance, order averages, and best-performing periods. PDF/CSV export is subject to implementation and verification.

### 4.9 Breaks and wellbeing
Track breaks, hydration reminders, and self-reported energy. Suggestions must be non-medical and must not present estimates as medical advice.

### 4.10 Calendar, weather, notifications
- Calendar: Persian/Gregorian support; lunar calendar only after a reliable source and validation are selected.
- Weather: Open-Meteo is the intended candidate; cache responses and show timestamps.
- Notifications: configurable shift, break, goal, weather, anomaly, and daily-summary reminders; prevent duplicates and respect quiet hours.

### 4.11 Assistant and speech
An assistant may summarize actual user records and offer explainable suggestions. Financial calculations must be performed by deterministic application logic, not guessed by a language model. Clearly label estimates and insufficient-data cases.
Persian text-to-speech is optional; always retain readable text as a fallback.

### 4.12 Shift sounds
Two user-provided original audio assets are intended:
- Start sound: once after a successful shift start.
- End sound: once after a successful shift completion.
No playback on pause, break, resume, navigation, or state restoration. Prevent duplicate playback and respect device silent/audio settings.

### 4.13 Offline-first behavior
Persist shifts, orders, income, expenses, goals, and history locally. Queue synchronization, retry safely, resolve conflicts explicitly, and never silently lose unsynchronized data.

### 4.14 Monetization
Keep the architecture extensible for future premium tiers. Do not add fake payment flows or block core functionality behind nonfunctional purchase screens.

## 5. UX and visual direction
- Premium dark cinematic theme and clean light theme.
- Palette: Teal #00BAA9; Deep Navy #081220; Primary Surface #0D1B2A; Elevated Surface #122333; Gold #FFC107; Success #22C55E; Warning #FF8A00; Error #FF4D4F; Light Background #F2F4F7.
- Persian font candidate: Vazirmatn or IRANSans. English font candidate: Inter.
- Complete RTL/LTR behavior, accessible contrast and touch targets, consistent spacing/radii, and restrained motion.
- Brand mark concept: W shaped as a curved road with a gold destination point.

## 6. Non-functional requirements
Reliability, privacy, secure account isolation, responsive UI, accessibility, battery-conscious location handling, offline resilience, and auditable financial calculations.

## 7. Requirement status convention
Every feature must be reported as one of:
- IMPLEMENTED AND TESTED
- IMPLEMENTED BUT NOT FULLY TESTED
- BLOCKED
- NOT IMPLEMENTED

Do not infer implementation status from this specification.
