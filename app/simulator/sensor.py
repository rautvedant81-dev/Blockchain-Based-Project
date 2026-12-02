"""
Virtual Sensor Simulator for Cold-Chain Telemetry
Module for Student A - Data & Application

Simulates IoT cold-chain sensor probes (e.g. Dallas DS18B20 / DHT22).
Provides:
- Normal operating conditions (steady refrigerated temperatures within 2.0°C - 8.0°C)
- Controlled excursion events (e.g., refrigeration failure: 12.5°C, or extreme freeze: -3.2°C)
- Humidity fluctuations (35% - 65%)
"""
import random
from datetime import datetime, timezone
from typing import Optional
from app.models.telemetry import TelemetryRecord
from app.config import (
    TEMP_MIN_CELSIUS,
    TEMP_MAX_CELSIUS,
    HUMIDITY_MIN_PERCENT,
    HUMIDITY_MAX_PERCENT
)

class VirtualSensorSimulator:
    def __init__(
        self,
        sensor_label: str = "VirtualSensor-ColdChain-01",
        temp_min: float = TEMP_MIN_CELSIUS,
        temp_max: float = TEMP_MAX_CELSIUS,
        humidity_min: float = HUMIDITY_MIN_PERCENT,
        humidity_max: float = HUMIDITY_MAX_PERCENT
    ):
        self.sensor_label = sensor_label
        self.temp_min = temp_min
        self.temp_max = temp_max
        self.humidity_min = humidity_min
        self.humidity_max = humidity_max

    def generate_reading(
        self,
        batch_id: str,
        sequence_number: int,
        force_excursion: bool = False,
        excursion_type: str = "HIGH_TEMP"  # 'HIGH_TEMP', 'LOW_TEMP', 'HIGH_HUMIDITY'
    ) -> TelemetryRecord:
        """
        Generates a single virtual telemetry reading.
        If force_excursion is True, produces values that breach pharma safety thresholds.
        """
        captured_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        if force_excursion:
            if excursion_type == "HIGH_TEMP":
                # Simulated refrigeration power interruption or door left open
                temp = round(random.uniform(self.temp_max + 2.5, self.temp_max + 14.0), 2)
                humidity = round(random.uniform(40.0, 75.0), 2)
            elif excursion_type == "LOW_TEMP":
                # Simulated thermostat failure / sub-zero freezing
                temp = round(random.uniform(-4.5, self.temp_min - 1.5), 2)
                humidity = round(random.uniform(30.0, 50.0), 2)
            else:
                # Humidity excursion (condensate build-up)
                temp = round(random.uniform(self.temp_min + 1.0, self.temp_max - 1.0), 2)
                humidity = round(random.uniform(self.humidity_max + 10.0, 95.0), 2)
        else:
            # Normal cold-chain temperature (typical center 4.5°C with small noise)
            center = (self.temp_min + self.temp_max) / 2.0
            noise = random.uniform(-1.8, 1.8)
            temp = round(center + noise, 2)
            # Ensure strictly within [temp_min, temp_max]
            temp = max(self.temp_min + 0.1, min(self.temp_max - 0.1, temp))
            humidity = round(random.uniform(self.humidity_min + 5.0, self.humidity_max - 5.0), 2)

        return TelemetryRecord.create(
            batch_id=batch_id,
            temperature_c=temp,
            humidity_percent=humidity,
            sequence_number=sequence_number,
            simulator_label=self.sensor_label,
            captured_at_utc=captured_at_utc,
            temp_min=self.temp_min,
            temp_max=self.temp_max,
            humidity_min=self.humidity_min,
            humidity_max=self.humidity_max
        )

