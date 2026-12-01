# Singapore Minimal Rewrite

This branch implements the Singapore-locked backend and RLS boundaries defined in `jobsearch_engine_singapore_design_specification.md`.

- Server code enforces `country = "Singapore"` and ignores client country overrides.
- Protected routes verify a Supabase JWT and derive `sub` as the authenticated user ID.
- Supabase migrations enable RLS and ownership policies.
- Scrapes use per-board isolation and bounded retries.
- The browser must contain only public Supabase configuration; private credentials stay in backend environment variables.
- Saved-job PDFs contain only job title, scrape date, and job tags.
