from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse


class HealthTests(TestCase):
    def test_live_needs_nothing(self):
        response = self.client.get(reverse("core:live"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    @override_settings(MODEL_SERVICE_URL="http://127.0.0.1:9")  # nothing listens there
    def test_ready_reports_postgis_even_if_model_service_is_down(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["service"], "backend")
        self.assertTrue(body["database"]["ok"])
        self.assertIn("postgis", body["database"])
        self.assertFalse(body["model_service"]["ok"])

    def test_ready_fails_without_database(self):
        failure = {"ok": False, "error": "database down"}
        with mock.patch("apps.core.views._check_database", return_value=failure):
            response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["status"], "degraded")


class PublicHostSettingTests(TestCase):
    def test_public_host_is_allowed_and_trusted(self):
        import importlib
        import os

        from config.settings import base

        with mock.patch.dict(os.environ, {"DJANGO_PUBLIC_HOST": "cryonix.1.2.3.4.nip.io"}):
            reloaded = importlib.reload(base)
            self.assertIn("cryonix.1.2.3.4.nip.io", reloaded.ALLOWED_HOSTS)
            self.assertIn("http://cryonix.1.2.3.4.nip.io", reloaded.CSRF_TRUSTED_ORIGINS)
        importlib.reload(base)
