"""
Integration Tests for Blockchain Connector and Verification
Roadmap Days 11, 12, 13 & 14
"""
import unittest
from app.blockchain.connector import BlockchainConnector
from app.hashing.canonical import compute_record_digest
from app.models.telemetry import TelemetryRecord

class TestBlockchainIntegration(unittest.TestCase):
    def setUp(self):
        self.connector = BlockchainConnector()

    def test_anchor_record_success(self):
        """Test anchoring a record digest on the local blockchain."""
        digest = "0x" + "b" * 64
        record_id = "REC-CHAIN-TEST-01"
        res = self.connector.anchor_telemetry_digest(
            record_id=record_id,
            batch_id="BATCH-CHAIN-01",
            digest=digest
        )
        self.assertTrue(res["success"])
        self.assertIsNotNone(res["tx_hash"])
        self.assertGreater(res["block_number"], 0)

        # Retrieve anchor from blockchain
        anchor = self.connector.get_on_chain_anchor(record_id)
        self.assertIsNotNone(anchor)
        self.assertEqual(anchor["digest"], digest)

    def test_duplicate_anchor_rejection(self):
        """Test that attempting to re-anchor the same record ID fails (immutability rule)."""
        digest = "0x" + "c" * 64
        record_id = "REC-DUP-CHECK-01"
        
        first = self.connector.anchor_telemetry_digest(record_id, "BATCH-01", digest)
        self.assertTrue(first["success"])

        # Second attempt must fail
        second = self.connector.anchor_telemetry_digest(record_id, "BATCH-01", digest)
        self.assertFalse(second["success"])
        self.assertIn("already anchored", second["error"])

    def test_untampered_record_verification_match(self):
        """Test that an authentic, untouched record returns MATCH."""
        record = TelemetryRecord.create(
            batch_id="BATCH-01",
            temperature_c=4.5,
            humidity_percent=50.0,
            sequence_number=1,
            record_id="REC-VERIFY-MATCH"
        )
        digest, _ = compute_record_digest(
            record_id=record.record_id,
            batch_id=record.batch_id,
            captured_at_utc=record.captured_at_utc,
            temperature_c=record.temperature_c,
            humidity_percent=record.humidity_percent,
            sequence_number=record.sequence_number,
            status=record.status.value,
            simulator_label=record.simulator_label
        )
        # Anchor
        self.connector.anchor_telemetry_digest(record.record_id, record.batch_id, digest)

        # Verify
        result = self.connector.verify_integrity(record.record_id, digest)
        self.assertEqual(result["status"], "MATCH")
        self.assertTrue(result["is_match"])

    def test_tampered_record_verification_mismatch(self):
        """Test that modifying a value yields a MISMATCH when verified against on-chain anchor."""
        record = TelemetryRecord.create(
            batch_id="BATCH-01",
            temperature_c=4.0,
            humidity_percent=50.0,
            sequence_number=2,
            record_id="REC-VERIFY-MISMATCH"
        )
        digest_original, _ = compute_record_digest(
            record_id=record.record_id,
            batch_id=record.batch_id,
            captured_at_utc=record.captured_at_utc,
            temperature_c=record.temperature_c,
            humidity_percent=record.humidity_percent,
            sequence_number=record.sequence_number,
            status=record.status.value,
            simulator_label=record.simulator_label
        )
        # Anchor the original digest
        self.connector.anchor_telemetry_digest(record.record_id, record.batch_id, digest_original)

        # Simulate tampering: temperature changed to 15.0°C
        tampered_digest, _ = compute_record_digest(
            record_id=record.record_id,
            batch_id=record.batch_id,
            captured_at_utc=record.captured_at_utc,
            temperature_c=15.0,  # Altered!
            humidity_percent=record.humidity_percent,
            sequence_number=record.sequence_number,
            status=record.status.value,
            simulator_label=record.simulator_label
        )

        # Verify with tampered digest
        result = self.connector.verify_integrity(record.record_id, tampered_digest)
        self.assertEqual(result["status"], "MISMATCH")
        self.assertFalse(result["is_match"])
        self.assertNotEqual(result["candidate_digest"], result["on_chain_digest"])

    def test_missing_on_chain_anchor(self):
        """Test verification of a record never anchored to the blockchain."""
        result = self.connector.verify_integrity("REC-NON-EXISTENT", "0x" + "0" * 64)
        self.assertEqual(result["status"], "MISSING_ON_CHAIN")
        self.assertFalse(result["is_match"])

if __name__ == "__main__":
    unittest.main()

