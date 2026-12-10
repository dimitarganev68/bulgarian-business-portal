REVOKE ALL ON public.user_roles FROM PUBLIC, anon, authenticated;
GRANT SELECT ON public.user_roles TO authenticated;
GRANT ALL ON public.user_roles TO service_role;
ALTER POLICY "Users read own roles" ON public.user_roles USING ((SELECT auth.uid()) = user_id);