import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('groups_check', Path(__file__).resolve().parents[1] / 'groups_check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

class GroupsCheckRules(unittest.TestCase):
    def test_empty_groups_are_valid(self):
        self.assertTrue(check.valid_groups([]))

    def test_groups_must_have_expected_fields(self):
        self.assertTrue(check.valid_groups([{'id': 1, 'name': 'Група', 'comment': ''}]))
        self.assertFalse(check.valid_groups({'message': 'denied'}))
        self.assertFalse(check.valid_groups([{'id': '1', 'name': 'Група', 'comment': ''}]))

    def test_credentials_are_only_sent_to_https_or_localhost(self):
        self.assertTrue(check.valid_base_url('https://portal.example'))
        self.assertTrue(check.valid_base_url('http://localhost:8080'))
        self.assertFalse(check.valid_base_url('http://portal.example'))
        self.assertFalse(check.valid_base_url('https://user:secret@portal.example'))

    def test_configuration_failure_is_recorded_as_failure(self):
        with patch.dict(check.os.environ, {'SUPABASE_URL': 'https://backend.example', 'SUPABASE_SERVICE_ROLE_KEY': 'test-only', 'GROUPS_CHECK_BASE_URL': '', 'GROUPS_CHECK_EMAIL': '', 'GROUPS_CHECK_PASSWORD': ''}), patch.object(check, 'persist') as save:
            self.assertEqual(check.main(), 1)
            result = save.call_args.args[0]
            self.assertFalse(result['success'])
            self.assertEqual(result['stage'], 'configuration')

    def test_success_is_recorded_and_returns_zero(self):
        async def success(_base, _email, _password, _backend, state):
            state.update(success=True, stage='complete', http_status=200)
        with patch.dict(check.os.environ, {'SUPABASE_URL': 'https://backend.example', 'SUPABASE_SERVICE_ROLE_KEY': 'test-only', 'GROUPS_CHECK_BASE_URL': 'https://portal.example', 'GROUPS_CHECK_EMAIL': 'test@example.invalid', 'GROUPS_CHECK_PASSWORD': 'test-only'}), patch.object(check, 'check_page', success), patch.object(check, 'persist') as save:
            self.assertEqual(check.main(), 0)
            self.assertTrue(save.call_args.args[0]['success'])

if __name__ == '__main__':
    unittest.main()
