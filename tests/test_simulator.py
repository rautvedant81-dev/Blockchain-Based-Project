"""
Unit Tests for Virtual Sensor Simulator and Validation Rules
Roadmap Days 4 & 5
"""
import unittest
from app.simulator.sensor import VirtualSensorSimulator
from app.models.telemetry import TelemetryRecord, TelemetryStatus

class TestSimulatorAndValidation(unittest.TestCase):
    def setUp(self):
        self.simulator = VirtualSensorSimulator(
            temp_min=2.0,
            temp_max=8.0,
            humidity_min=35.0,
            humidity_max=65.0
        )

    def test_normal_reading_within_range(self):
        """Test that standard generation yields in-range values and NORMAL status."""
        record = self.simulator.generate_reading(
            batch_id="TEST-BATCH-001",
            sequence_number=1,
            force_excursion=False
        )
        self.assertGreaterEqual(record.temperature_c, 2.0)
        self.assertLessEqual(record.temperature_c, 8.0)
        self.assertEqual(record.status, TelemetryStatus.NORMAL)
        self.assertEqual(record.sequence_number, 1)
        self.assertEqual(record.batch_id, "TEST-BATCH-001")

    def test_high_temperature_excursion(self):
        """Test that HIGH_TEMP excursion creates an out-of-range value and EXCURSION status."""
        record = self.simulator.generate_reading(
            batch_id="TEST-BATCH-001",
            sequence_number=2,
            force_excursion=True,
            excursion_type="HIGH_TEMP"
        )
        self.assertGreater(record.temperature_c, 8.0)
        self.assertEqual(record.status, TelemetryStatus.EXCURSION)

    def test_low_temperature_freezing_excursion(self):
        """Test that LOW_TEMP excursion creates sub-zero or under-threshold values."""
        record = self.simulator.generate_reading(
            batch_id="TEST-BATCH-001",
            sequence_number=3,
            force_excursion=True,
            excursion_type="LOW_TEMP"
        )
        self.assertLess(record.temperature_c, 2.0)
        self.assertEqual(record.status, TelemetryStatus.EXCURSION)

    def test_boundary_temperature_classification(self):
        """Test boundary conditions at exactly 2.0°C and 8.0°C."""
        normal_low = TelemetryRecord.create(
            batch_id="TEST-BATCH",
            temperature_c=2.0,
            humidity_percent=50.0,
            sequence_number=1,
            temp_min=2.0,
            temp_max=8.0
        )
        self.assertEqual(normal_low.status, TelemetryStatus.NORMAL)

        normal_high = TelemetryRecord.create(
            batch_id="TEST-BATCH",
            temperature_c=8.0,
            humidity_percent=50.0,
            sequence_number=2,
            temp_min=2.0,
            temp_max=8.0
        )
        self.assertEqual(normal_high.status, TelemetryStatus.NORMAL)

        breach_low = TelemetryRecord.create(
            batch_id="TEST-BATCH",
            temperature_c=1.99,
            humidity_percent=50.0,
            sequence_number=3,
            temp_min=2.0,
            temp_max=8.0
        )
        self.assertEqual(breach_low.status, TelemetryStatus.EXCURSION)

    def test_malformed_data_rejection(self):
        """Test that invalid fields raise appropriate ValueErrors."""
        with self.assertRaises(ValueError):
            # Empty batch_id
            TelemetryRecord.create(batch_id="", temperature_c=5.0, humidity_percent=50.0, sequence_number=1)

        with self.assertRaises(ValueError):
            # Invalid non-numeric temperature
            TelemetryRecord.create(batch_id="TEST", temperature_c="not-a-number", humidity_percent=50.0, sequence_number=1) # type: ignore

        with self.assertRaises(ValueError):
            # Negative sequence number
            TelemetryRecord.create(batch_id="TEST", temperature_c=5.0, humidity_percent=50.0, sequence_number=-1)

if __name__ == "__main__":
    unittest.main()

