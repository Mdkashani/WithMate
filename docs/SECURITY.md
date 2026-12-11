# Security and Privacy

## Sensitive data
WithMate may process identity details, financial records, shift history, and precise location. Treat all of these as sensitive operational data.

## Required controls
- Store credentials and tokens using platform-appropriate secure storage.
- Keep API keys, signing keys, and production secrets out of Git.
- Enforce authorization on the backend; never rely only on client-side checks.
- Isolate each user's records and test cross-account access denial.
- Use encrypted transport for network communication.
- Minimize location collection and retain it only for a documented purpose and period.
- Request foreground/background location permissions transparently and only when needed.
- Provide user controls for tracking, data export, and account deletion, subject to legal retention requirements.
- Avoid logging tokens, precise coordinates, personal details, or full financial records.
- Validate inputs and protect synchronization endpoints against replay and duplicate writes.

## Public repository precautions
Before committing:
- Scan for API keys, passwords, private URLs, signing files, and personal data.
- Use placeholder-only configuration examples.
- Do not publish production databases, location histories, customer addresses, or real rider records.
- Review dependency licenses and third-party service terms.

## Incident and deletion considerations
Document how users can stop tracking, revoke permissions, request account deletion, and understand any data retained for legal or operational reasons. Define backup deletion behavior before promising complete erasure.
