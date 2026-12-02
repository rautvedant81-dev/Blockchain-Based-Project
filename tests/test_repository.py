"""
Unit Tests for SQLite Repository and Persistence
Roadmap Day 6 & 17
"""
import unittest
import tempfile
import os
import gc
from pathlib import Path
from app.database.repository import TelemetryRepository
from app.models.telemetry import TelemetryRecord, TelemetryStatus, AnchorStatus

class TestRepository(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_telemetry.db"
        self.repo = TelemetryRepository(db_path=self.db_path)

    def tearDown(self):
        # Force garbage collection to ensure any lingering SQLite objects are closed
        del self.repo
        gc.collect()
        try:
            self.temp_dir.cleanup()
        except PermissionError:
            pass  # Windows file lock safety fallback

    def test_batch_creation_and_listing(self):
        """Test batch insertion and query."""
        created = self.repo.create_batch(
            batch_id="BATCH-TEST-A",
            product_name="Polio-Vaccine",
            temp_min=2.0,
            temp_max=8.0
        )
        self.assertTrue(created)
        batches = self.repo.list_batches()
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0]["batch_id"], "BATCH-TEST-A")

    def test_record_insertion_and_fetch(self):
        """Test record persistence and retrieval."""
        self.repo.create_batch("BATCH-001")
        record = TelemetryRecord.create(
            batch_id="BATCH-001",
            temperature_c=5.25,
            humidity_percent=55.0,
            sequence_number=1,
            record_id="REC-TEST-PERSIST"
        )
        record.digest = "0x" + "a" * 64
        record.anchor_status = AnchorStatus.ANCHORED

        inserted = self.repo.insert_record(record)
        self.assertTrue(inserted)

        fetched = self.repo.get_record("REC-TEST-PERSIST")
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.record_id, "REC-TEST-PERSIST")
        self.assertEqual(fetched.temperature_c, 5.25)
        self.assertEqual(fetched.status, TelemetryStatus.NORMAL)
        self.assertEqual(fetched.digest, "0x" + "a" * 64)

    def test_tamper_record_functionality(self):
        """Test that tamper_record modifies SQLite values directly."""
        self.repo.create_batch("BATCH-001")
        record = TelemetryRecord.create(
            batch_id="BATCH-001",
            temperature_c=4.0,
            humidity_percent=50.0,
            sequence_number=1,
            record_id="REC-TAMPER-TARGET"
        )
        self.repo.insert_record(record)

        # Tamper temperature from 4.0°C to 18.5°C
        tampered = self.repo.tamper_record("REC-TAMPER-TARGET", tampered_temperature=18.5)
        self.assertIsNotNone(tampered)
        self.assertEqual(tampered.temperature_c, 18.5)

        # Confirm value in fresh query
        re_fetched = self.repo.get_record("REC-TAMPER-TARGET")
        self.assertEqual(re_fetched.temperature_c, 18.5)

if __name__ == "__main__":
    unittest.main()
