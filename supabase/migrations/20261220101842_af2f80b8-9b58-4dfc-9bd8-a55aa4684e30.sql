REVOKE ALL ON public.page_check_runs FROM anon, authenticated;
GRANT SELECT ON public.page_check_runs TO authenticated;
GRANT ALL ON public.page_check_runs TO service_role;