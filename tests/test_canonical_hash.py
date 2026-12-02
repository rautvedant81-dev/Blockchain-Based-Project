"""
Unit Tests for Deterministic Hashing and Canonicalization
Roadmap Days 7 & 8
"""
import unittest
from app.hashing.canonical import (
    build_canonical_payload,
    canonicalize_json,
    compute_record_digest
)

class TestCanonicalHashing(unittest.TestCase):
    def test_deterministic_digest_repeatability(self):
        """Test that the same input values always yield the exact same SHA-256 digest."""
        digest_1, json_1 = compute_record_digest(
            record_id="REC-TEST-1234",
            batch_id="BATCH-001",
            captured_at_utc="2026-11-11T09:30:00Z",
            temperature_c=4.50,
            humidity_percent=50.00,
            sequence_number=1,
            status="NORMAL",
            simulator_label="Sensor-Sim"
        )

        digest_2, json_2 = compute_record_digest(
            record_id="REC-TEST-1234",
            batch_id="BATCH-001",
            captured_at_utc="2026-11-11T09:30:00Z",
            temperature_c=4.50,
            humidity_percent=50.00,
            sequence_number=1,
            status="NORMAL",
            simulator_label="Sensor-Sim"
        )

        self.assertEqual(digest_1, digest_2)
        self.assertEqual(json_1, json_2)
        self.assertTrue(digest_1.startswith("0x"))
        self.assertEqual(len(digest_1), 66)  # '0x' + 64 hex chars

    def test_tamper_sensitivity_temperature(self):
        """Test that a tiny change in temperature changes the hash completely (avalanche effect)."""
        digest_original, _ = compute_record_digest(
            record_id="REC-TEST-1234",
            batch_id="BATCH-001",
            captured_at_utc="2026-11-11T09:30:00Z",
            temperature_c=4.50,
            humidity_percent=50.00,
            sequence_number=1,
            status="NORMAL",
            simulator_label="Sensor-Sim"
        )

        digest_tampered, _ = compute_record_digest(
            record_id="REC-TEST-1234",
            batch_id="BATCH-001",
            captured_at_utc="2026-11-11T09:30:00Z",
            temperature_c=4.51,  # 0.01 degree difference
            humidity_percent=50.00,
            sequence_number=1,
            status="NORMAL",
            simulator_label="Sensor-Sim"
        )

        self.assertNotEqual(digest_original, digest_tampered)

    def test_canonical_json_key_order(self):
        """Test that keys are deterministically sorted alphabetically."""
        payload = build_canonical_payload(
            record_id="REC-01",
            batch_id="BATCH-01",
            captured_at_utc="2026-11-11T00:00:00Z",
            temperature_c=5.0,
            humidity_percent=45.0,
            sequence_number=1,
            status="NORMAL",
            simulator_label="Label"
        )
        canonical = canonicalize_json(payload)
        # Check that batch_id appears before captured_at_utc, etc.
        self.assertTrue(canonical.find('"batch_id"') < canonical.find('"captured_at_utc"'))
        self.assertTrue(canonical.find('"captured_at_utc"') < canonical.find('"humidity_percent"'))
        self.assertTrue(canonical.find('"humidity_percent"') < canonical.find('"record_id"'))

if __name__ == "__main__":
    unittest.main()

