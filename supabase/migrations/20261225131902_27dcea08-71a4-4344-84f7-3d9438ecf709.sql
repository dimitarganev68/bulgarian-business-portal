DROP POLICY IF EXISTS "Signed-in read groups" ON public.groups;
DROP POLICY IF EXISTS "Signed-in add groups" ON public.groups;
DROP POLICY IF EXISTS "Signed-in edit groups" ON public.groups;
DROP POLICY IF EXISTS "Signed-in delete groups" ON public.groups;

CREATE POLICY "Administrators read groups" ON public.groups
  FOR SELECT TO authenticated
  USING (public.has_role((SELECT auth.uid()), 'admin'::public.app_role));

CREATE POLICY "Administrators add groups" ON public.groups
  FOR INSERT TO authenticated
  WITH CHECK (public.has_role((SELECT auth.uid()), 'admin'::public.app_role) AND length(TRIM(BOTH FROM name)) > 0);

CREATE POLICY "Administrators edit groups" ON public.groups
  FOR UPDATE TO authenticated
  USING (public.has_role((SELECT auth.uid()), 'admin'::public.app_role))
  WITH CHECK (public.has_role((SELECT auth.uid()), 'admin'::public.app_role) AND length(TRIM(BOTH FROM name)) > 0);

CREATE POLICY "Administrators delete groups" ON public.groups
  FOR DELETE TO authenticated
  USING (public.has_role((SELECT auth.uid()), 'admin'::public.app_role));