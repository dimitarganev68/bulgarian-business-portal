CREATE TABLE public.page_check_runs (
 id uuid PRIMARY KEY,
 page_path text NOT NULL DEFAULT '/grupi' CHECK (page_path = '/grupi'),
 success boolean NOT NULL,
 stage text NOT NULL CHECK (stage IN ('configuration', 'sign_in', 'navigation', 'groups_data', 'page_ready', 'complete', 'timeout', 'browser')),
 http_status integer CHECK (http_status BETWEEN 100 AND 599),
 duration_ms integer NOT NULL CHECK (duration_ms >= 0),
 checked_at timestamptz NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK (success = (stage = 'complete'))
);
GRANT SELECT ON public.page_check_runs TO authenticated;
GRANT ALL ON public.page_check_runs TO service_role;
ALTER TABLE public.page_check_runs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Administrators can read check results" ON public.page_check_runs FOR SELECT TO authenticated USING (public.has_role(auth.uid(), 'admin'::public.app_role));
CREATE INDEX page_check_runs_checked_at_idx ON public.page_check_runs (checked_at DESC);
CREATE FUNCTION public.touch_page_check_run() RETURNS trigger LANGUAGE plpgsql SET search_path = public AS $$ BEGIN NEW.updated_at = now(); RETURN NEW; END; $$;
CREATE TRIGGER page_check_runs_updated_at BEFORE UPDATE ON public.page_check_runs FOR EACH ROW EXECUTE FUNCTION public.touch_page_check_run();