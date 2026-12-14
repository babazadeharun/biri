# BIRI 1.0 RC — V25

Release candidate, not a production approval.

## Changes
- Bound registration and login input lengths; limit offer notes.
- Return a controlled conflict for a completed job with a missing chosen offer.
- Add browser security headers and rotate PWA cache.
- Add regression tests for input limits and security headers.

## Verification
Python compilation and Node syntax checks passed. Flask is absent in the audit environment; API test setup failed and zero API tests ran. Docker and browser tests were not run. No real provider account or server was connected.

## Release gates
1. Install requirements-production.txt and run `python -m unittest discover -s tests -v`.
2. Configure .env from .env.example with a strong secret, domain and actual provider credentials. Never commit .env.
3. Run `docker compose config`, `docker compose up -d --build`, then verify /health/ready over HTTPS.
4. Test customer and professional registration, order, offer, credit debit, acceptance, completion, review, refunds and admin permissions with separate accounts.
5. Test real SMS, payment callbacks, duplicate callbacks, push and email in sandbox before production.
6. Test mobile and desktop UI, accessibility, backup restoration, security and load. Complete legal documents and unresolved V22/V23 features.
7. Obtain explicit launch approval. SQLite is retained for limited beta; PostgreSQL migration remains pending.
