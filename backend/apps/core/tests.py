from django.test import TestCase
from django.urls import reverse


class HealthTests(TestCase):
    def test_health_reports_postgis(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["service"], "backend")
        self.assertTrue(body["database"]["ok"])
        self.assertIn("postgis", body["database"])
