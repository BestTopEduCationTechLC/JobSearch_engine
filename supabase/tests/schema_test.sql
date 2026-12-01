SELECT relname, relrowsecurity
FROM pg_class
WHERE relname IN ('saved_jobs','scrape_schedules','search_profiles','schedule_matches','scraped_jobs','scrape_runs')
ORDER BY relname;
