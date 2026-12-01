alter table public.saved_jobs
  add column if not exists job_url text;

comment on column public.saved_jobs.job_url is
  'Original job-board listing URL, retained for the clickable link in saved-job PDF exports.';
