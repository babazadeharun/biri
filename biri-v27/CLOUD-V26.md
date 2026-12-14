# V26 - Vercel / Neon preview

This is an experimental PostgreSQL compatibility port, not a validated production migration. Use a fresh Neon branch for testing. Existing SQLite records are not copied automatically. Local SQLite remains supported.

1. Upload the contents of this directory to a private GitHub repository (not the ZIP itself).
2. Create a Neon database and copy its pooled connection URL with TLS enabled.
3. Import the repository into Vercel as a Flask project. Set DATABASE_URL, SECRET_KEY (at least 32 random characters), BIRI_HTTPS=1, PUBLIC_BASE_URL to the assigned HTTPS URL. Never commit secrets.
4. Deploy and check /health/ready. Run the existing API tests against an isolated database before opening the site to users. Create the administrator using `flask --app server create-admin` locally with the test DATABASE_URL configured.
5. Do not enable real payments or SMS until provider tests are complete. Google OAuth, maps and external integrations are not newly implemented in this release. Vercel Hobby is for personal non-commercial use; check plan terms before launch.

The compatibility layer translates legacy SQL, not all PostgreSQL behavior. Concurrent writes, schema initialization, data migration and all API routes require live PostgreSQL tests. No live deployment or credentials are included.
