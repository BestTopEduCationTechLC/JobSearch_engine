# JobSearch Engine — Singapore rewrite

The Singapore rewrite keeps the existing `jobspy/` scraper library and static `docs/` site. The new optional FastAPI service lives in `backend/` and exposes authenticated query translation and on-demand scrapes. All search and schedule data must be constrained to Singapore.

## Backend

```sh
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export SUPABASE_URL=https://YOUR_PROJECT.supabase.co
uvicorn backend.app.main:app --app-dir .. --host 0.0.0.0 --port 8000
```

The API verifies Supabase JWTs from the project JWKS (`iss`, `aud`, `exp`, `sub`) and takes user identity exclusively from `sub`. Configure secrets in the deployment environment, never in `docs/`. `/api/parse-query` translates plain-English criteria; `/api/scrape/run` executes Singapore-only JobSpy batches. Run tests with `cd backend && pytest`.

The scheduler module is designed for a continuously running worker process. Production deployment must inject a repository adapter that fetches due `scrape_schedules`, persists normalized shared listings/matches with the service-role credential, and advances `next_run_at`. Do not run scheduled scraping from GitHub Actions.

## Supabase

Apply `supabase/migrations/20261201000000_rls_and_schedules.sql`. Browser access uses only the public anon key plus the user's Supabase session. Keep `SUPABASE_SERVICE_ROLE_KEY` and any translator-provider credentials in backend/worker environment variables. Run the local SQL harness with `supabase/tests/run_local.sh` against a local Supabase/Postgres test database.

## Export boundary

The saved-job PDF contains only Job title, Date of scrape, and Job tags. Do not add company, salary, description, URL, or database identifiers to export rows or PDF metadata.
