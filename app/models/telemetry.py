"""
Telemetry Data Models and Validation Rules
Module for Student A - Data & Application
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, Optional
import uuid

class TelemetryStatus(str, Enum):
    NORMAL = "NORMAL"
    EXCURSION = "EXCURSION"

class AnchorStatus(str, Enum):
    PENDING = "PENDING"
    ANCHORED = "ANCHORED"
    FAILED = "FAILED"

class VerificationResult(str, Enum):
    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    MISSING_ON_CHAIN = "MISSING_ON_CHAIN"
    NOT_ANCHORED = "NOT_ANCHORED"

@dataclass
class TelemetryRecord:
    record_id: str
    batch_id: str
    captured_at_utc: str
    temperature_c: float
    humidity_percent: float
    sequence_number: int
    status: TelemetryStatus
    simulator_label: str
    # Blockchain Anchoring Metadata
    digest: Optional[str] = None
    tx_hash: Optional[str] = None
    block_number: Optional[int] = None
    anchored_at_utc: Optional[str] = None
    anchor_status: AnchorStatus = AnchorStatus.PENDING

    @staticmethod
    def create(
        batch_id: str,
        temperature_c: float,
        humidity_percent: float,
        sequence_number: int,
        simulator_label: str = "VirtualSensor-DHT22-Sim",
        captured_at_utc: Optional[str] = None,
        temp_min: float = 2.0,
        temp_max: float = 8.0,
        humidity_min: float = 35.0,
        humidity_max: float = 65.0,
        record_id: Optional[str] = None
    ) -> "TelemetryRecord":
        """Factory method with rigorous field validation and threshold classification."""
        if not batch_id or not batch_id.strip():
            raise ValueError("batch_id is required and cannot be empty")
        
        if not isinstance(temperature_c, (int, float)):
            raise ValueError("temperature_c must be a numeric value")
            
        if not isinstance(humidity_percent, (int, float)):
            raise ValueError("humidity_percent must be a numeric value")

        if sequence_number < 0:
            raise ValueError("sequence_number must be a non-negative integer")

        # Classify status based on temperature & humidity thresholds
        # Cold chain criteria: Temp must stay within [temp_min, temp_max]
        # Humidity is also checked [humidity_min, humidity_max]
        is_excursion = (
            temperature_c < temp_min or
            temperature_c > temp_max or
            humidity_percent < humidity_min or
            humidity_percent > humidity_max
        )
        status = TelemetryStatus.EXCURSION if is_excursion else TelemetryStatus.NORMAL

        # ISO 8601 UTC timestamp
        if not captured_at_utc:
            captured_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        if not record_id:
            record_id = f"REC-{uuid.uuid4().hex[:12].upper()}"

        return TelemetryRecord(
            record_id=record_id,
            batch_id=batch_id.strip(),
            captured_at_utc=captured_at_utc,
            temperature_c=round(float(temperature_c), 2),
            humidity_percent=round(float(humidity_percent), 2),
            sequence_number=sequence_number,
            status=status,
            simulator_label=simulator_label
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert record to a standard dictionary representation."""
        return {
            "record_id": self.record_id,
            "batch_id": self.batch_id,
            "captured_at_utc": self.captured_at_utc,
            "temperature_c": self.temperature_c,
            "humidity_percent": self.humidity_percent,
            "sequence_number": self.sequence_number,
            "status": self.status.value if isinstance(self.status, TelemetryStatus) else self.status,
            "simulator_label": self.simulator_label,
            "digest": self.digest,
            "tx_hash": self.tx_hash,
            "block_number": self.block_number,
            "anchored_at_utc": self.anchored_at_utc,
            "anchor_status": self.anchor_status.value if isinstance(self.anchor_status, AnchorStatus) else self.anchor_status
        }

