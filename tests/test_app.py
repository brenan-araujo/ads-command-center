import unittest
from datetime import date
from app import create_app
from services import analytics


class AdsCommandCenterTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_index_loads(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Ads Command Center", res.data)

    def test_overview_endpoint_returns_demo_metrics(self):
        res = self.client.get("/api/overview?preset=7d")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["demo_mode"])
        self.assertGreater(data["combined"]["impressions"], 0)
        self.assertIn("health", data)
        self.assertIn("funnel", data)

    def test_campaigns_endpoint(self):
        res = self.client.get("/api/campaigns?preset=30d")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertGreaterEqual(len(data["campaigns"]), 4)

    def test_funnel_crud(self):
        create = self.client.post(
            "/api/funnel",
            json={
                "record_date": date.today().isoformat(),
                "lead_source": "google",
                "lead_name": "Cliente Teste Demo",
                "contact_made": True,
                "meeting_scheduled": True,
                "sale_closed": True,
                "sale_value": 4200.50,
            },
        )
        self.assertEqual(create.status_code, 201)
        rid = create.get_json()["id"]

        listing = self.client.get("/api/funnel?preset=7d")
        self.assertEqual(listing.status_code, 200)
        self.assertTrue(any(r["id"] == rid for r in listing.get_json()["records"]))

        deleted = self.client.delete(f"/api/funnel/{rid}")
        self.assertEqual(deleted.status_code, 200)

    def test_health_score_calculation(self):
        healthy = analytics.compute_health_score({"ctr": 3.2, "cpl": 18.0, "frequency": 2.1})
        self.assertGreaterEqual(healthy["score"], 80)
        self.assertEqual(healthy["status"], "saudavel")

        critical = analytics.compute_health_score({"ctr": 0.3, "cpl": 120.0, "frequency": 5.5})
        self.assertLess(critical["score"], 50)
        self.assertEqual(critical["status"], "critico")


if __name__ == "__main__":
    unittest.main()
