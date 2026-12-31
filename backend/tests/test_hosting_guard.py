import unittest
from app.core.hosting_guard import require_supported_hosting


class HostingGuardTests(unittest.TestCase):
    def test_local_host_is_unchanged(self):
        require_supported_hosting({})
        require_supported_hosting({"RENDER": "false"})

    def test_render_is_blocked(self):
        for value in ("true", "TRUE", " true "):
            with self.subTest(value=value), self.assertRaisesRegex(
                RuntimeError, "SQLite and media"
            ):
                require_supported_hosting({"RENDER": value})

    def test_env_flags_cannot_bypass_unimplemented_adapters(self):
        with self.assertRaises(RuntimeError):
            require_supported_hosting({
                "RENDER": "true",
                "TESS_HOSTED_ORNA": "true",
                "TESS_HOSTED_PIGGY": "true",
                "TESS_HOSTED_ATTIRE": "true",
                "SUPABASE_URL": "https://example.supabase.co",
            })
