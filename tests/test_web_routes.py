"""
End-to-End API and Route Tests for Flask Dashboard
Roadmap Day 15 & 16
"""
import unittest
import json
from app import create_app

class TestWebRoutes(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_dashboard_index_renders(self):
        """Test GET / returns 200 and loads HTML dashboard."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"PharmaGuard", response.data)
        self.assertIn(b"telemetryChart", response.data)

    def test_api_batches(self):
        """Test GET and POST on /api/batches."""
        # Create new batch
        post_res = self.client.post("/api/batches", json={
            "batch_id": "BATCH-TEST-ROUTE-01",
            "product_name": "Test Serum",
            "temp_min": 2.0,
            "temp_max": 8.0
        })
        self.assertEqual(post_res.status_code, 200)
        self.assertTrue(post_res.get_json()["success"])

        # List batches
        get_res = self.client.get("/api/batches")
        self.assertEqual(get_res.status_code, 200)
        data = get_res.get_json()
        batch_ids = [b["batch_id"] for b in data["batches"]]
        self.assertIn("BATCH-TEST-ROUTE-01", batch_ids)

    def test_generate_and_verify_telemetry(self):
        """Test full flow: generate reading -> verify -> tamper -> verify mismatch."""
        # 1. Generate reading
        gen_res = self.client.post("/api/telemetry/generate", json={
            "batch_id": "BATCH-VAX-2026-001",
            "count": 1,
            "force_excursion": False
        })
        self.assertEqual(gen_res.status_code, 200)
        gen_data = gen_res.get_json()
        self.assertTrue(gen_data["success"])
        record = gen_data["records"][0]
        record_id = record["record_id"]
        self.assertIsNotNone(record["digest"])
        self.assertIsNotNone(record["tx_hash"])

        # 2. Verify untampered
        verify_res = self.client.post("/api/telemetry/verify", json={"record_id": record_id})
        self.assertEqual(verify_res.status_code, 200)
        v_data = verify_res.get_json()
        self.assertEqual(v_data["status"], "MATCH")
        self.assertTrue(v_data["is_match"])

        # 3. Simulate tamper
        tamper_res = self.client.post("/api/telemetry/tamper", json={
            "record_id": record_id,
            "temperature_c": 35.5
        })
        self.assertEqual(tamper_res.status_code, 200)
        self.assertTrue(tamper_res.get_json()["success"])

        # 4. Verify tampered -> MISMATCH
        verify_after_tamper = self.client.post("/api/telemetry/verify", json={"record_id": record_id})
        self.assertEqual(verify_after_tamper.status_code, 200)
        v_after = verify_after_tamper.get_json()
        self.assertEqual(v_after["status"], "MISMATCH")
        self.assertFalse(v_after["is_match"])

    def test_statistics_endpoint(self):
        """Test GET /api/statistics."""
        res = self.client.get("/api/statistics")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("db_stats", data)
        self.assertIn("chain_stats", data)

if __name__ == "__main__":
    unittest.main()

