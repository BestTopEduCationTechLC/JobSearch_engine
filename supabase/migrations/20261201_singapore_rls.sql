ALTER TABLE public.saved_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scrape_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.search_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.schedule_matches ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "user_select_own" ON public.saved_jobs;
CREATE POLICY "user_select_own" ON public.saved_jobs FOR SELECT TO authenticated
  USING (user_id = (SELECT auth.uid()));
DROP POLICY IF EXISTS "user_insert_own" ON public.saved_jobs;
CREATE POLICY "user_insert_own" ON public.saved_jobs FOR INSERT TO authenticated
  WITH CHECK (user_id = (SELECT auth.uid()));
DROP POLICY IF EXISTS "user_update_own" ON public.saved_jobs;
CREATE POLICY "user_update_own" ON public.saved_jobs FOR UPDATE TO authenticated
  USING (user_id = (SELECT auth.uid())) WITH CHECK (user_id = (SELECT auth.uid()));
DROP POLICY IF EXISTS "user_delete_own" ON public.saved_jobs;
CREATE POLICY "user_delete_own" ON public.saved_jobs FOR DELETE TO authenticated
  USING (user_id = (SELECT auth.uid()));

DO $$
DECLARE table_name text;
BEGIN
  FOREACH table_name IN ARRAY ARRAY['scrape_schedules','search_profiles','schedule_matches'] LOOP
    EXECUTE format('DROP POLICY IF EXISTS "user_select_own" ON public.%I', table_name);
    EXECUTE format('CREATE POLICY "user_select_own" ON public.%I FOR SELECT TO authenticated USING (user_id = (SELECT auth.uid()))', table_name);
    EXECUTE format('DROP POLICY IF EXISTS "user_insert_own" ON public.%I', table_name);
    EXECUTE format('CREATE POLICY "user_insert_own" ON public.%I FOR INSERT TO authenticated WITH CHECK (user_id = (SELECT auth.uid()))', table_name);
    EXECUTE format('DROP POLICY IF EXISTS "user_update_own" ON public.%I', table_name);
    EXECUTE format('CREATE POLICY "user_update_own" ON public.%I FOR UPDATE TO authenticated USING (user_id = (SELECT auth.uid())) WITH CHECK (user_id = (SELECT auth.uid()))', table_name);
    EXECUTE format('DROP POLICY IF EXISTS "user_delete_own" ON public.%I', table_name);
    EXECUTE format('CREATE POLICY "user_delete_own" ON public.%I FOR DELETE TO authenticated USING (user_id = (SELECT auth.uid()))', table_name);
  END LOOP;
END $$;

ALTER TABLE public.scraped_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.scrape_runs ENABLE ROW LEVEL SECURITY;
