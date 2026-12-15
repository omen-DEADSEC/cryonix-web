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
