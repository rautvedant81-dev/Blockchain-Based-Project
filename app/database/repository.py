"""
SQLite Repository Layer for Telemetry Records
Module for Student A - Data & Application
"""
import sqlite3
from typing import List, Optional, Dict, Any
from pathlib import Path
from contextlib import contextmanager
from app.config import DB_PATH
from app.models.telemetry import TelemetryRecord, TelemetryStatus, AnchorStatus

class TelemetryRepository:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)
        self.init_db()

    @contextmanager
    def connection_scope(self):
        """Context manager that commits transactions and reliably closes connections."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self):
        """Initializes tables for shipments/batches and telemetry records."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            
            # Batches table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS batches (
                    batch_id TEXT PRIMARY KEY,
                    product_name TEXT NOT NULL,
                    target_temp_min REAL NOT NULL,
                    target_temp_max REAL NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    notes TEXT
                )
            """)

            # Telemetry records table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_records (
                    record_id TEXT PRIMARY KEY,
                    batch_id TEXT NOT NULL,
                    captured_at_utc TEXT NOT NULL,
                    temperature_c REAL NOT NULL,
                    humidity_percent REAL NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    simulator_label TEXT NOT NULL,
                    digest TEXT,
                    tx_hash TEXT,
                    block_number INTEGER,
                    anchored_at_utc TEXT,
                    anchor_status TEXT NOT NULL,
                    FOREIGN KEY (batch_id) REFERENCES batches (batch_id)
                )
            """)

            # Audit log table for tamper attempts and tracking
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    record_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    timestamp_utc TEXT NOT NULL
                )
            """)

    def create_batch(
        self,
        batch_id: str,
        product_name: str = "mRNA-Vaccine-LotB",
        temp_min: float = 2.0,
        temp_max: float = 8.0,
        notes: str = "Standard 2-8 C Cold Chain"
    ) -> bool:
        """Create a new pharmaceutical batch."""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO batches (batch_id, product_name, target_temp_min, target_temp_max, created_at_utc, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (batch_id, product_name, temp_min, temp_max, now, notes))
            return cursor.rowcount > 0

    def list_batches(self) -> List[Dict[str, Any]]:
        """List all registered batches."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM batches ORDER BY created_at_utc DESC")
            return [dict(row) for row in cursor.fetchall()]

    def insert_record(self, record: TelemetryRecord) -> bool:
        """Insert a newly captured telemetry record."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO telemetry_records (
                    record_id, batch_id, captured_at_utc, temperature_c,
                    humidity_percent, sequence_number, status, simulator_label,
                    digest, tx_hash, block_number, anchored_at_utc, anchor_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                record.record_id,
                record.batch_id,
                record.captured_at_utc,
                record.temperature_c,
                record.humidity_percent,
                record.sequence_number,
                record.status.value if isinstance(record.status, TelemetryStatus) else str(record.status),
                record.simulator_label,
                record.digest,
                record.tx_hash,
                record.block_number,
                record.anchored_at_utc,
                record.anchor_status.value if isinstance(record.anchor_status, AnchorStatus) else str(record.anchor_status)
            ))
            return True

    def update_anchor_info(
        self,
        record_id: str,
        digest: str,
        tx_hash: str,
        block_number: int,
        anchored_at_utc: str,
        anchor_status: AnchorStatus = AnchorStatus.ANCHORED
    ) -> bool:
        """Update blockchain anchoring transaction details for a record."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE telemetry_records
                SET digest = ?, tx_hash = ?, block_number = ?, anchored_at_utc = ?, anchor_status = ?
                WHERE record_id = ?
            """, (digest, tx_hash, block_number, anchored_at_utc, anchor_status.value, record_id))
            return cursor.rowcount > 0

    def get_record(self, record_id: str) -> Optional[TelemetryRecord]:
        """Fetch a single record by record_id."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM telemetry_records WHERE record_id = ?", (record_id,))
            row = cursor.fetchone()
            if not row:
                return None
            return self._row_to_record(row)

    def list_records(self, batch_id: Optional[str] = None, limit: int = 100) -> List[TelemetryRecord]:
        """Fetch telemetry records, optionally filtered by batch_id."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            if batch_id:
                cursor.execute("""
                    SELECT * FROM telemetry_records
                    WHERE batch_id = ?
                    ORDER BY sequence_number DESC, captured_at_utc DESC
                    LIMIT ?
                """, (batch_id, limit))
            else:
                cursor.execute("""
                    SELECT * FROM telemetry_records
                    ORDER BY captured_at_utc DESC
                    LIMIT ?
                """, (limit,))
            return [self._row_to_record(row) for row in cursor.fetchall()]

    def get_next_sequence_number(self, batch_id: str) -> int:
        """Get the next incremental sequence number for a batch."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT MAX(sequence_number) as max_seq FROM telemetry_records WHERE batch_id = ?", (batch_id,))
            row = cursor.fetchone()
            if row and row["max_seq"] is not None:
                return int(row["max_seq"]) + 1
            return 1

    def tamper_record(
        self,
        record_id: str,
        tampered_temperature: Optional[float] = None,
        tampered_humidity: Optional[float] = None
    ) -> Optional[TelemetryRecord]:
        """
        DEMONSTRATION TOOL:
        Directly alters database values WITHOUT updating the blockchain anchor.
        Used to demonstrate that subsequent verification flags a MISMATCH.
        """
        original = self.get_record(record_id)
        if not original:
            return None

        new_temp = tampered_temperature if tampered_temperature is not None else round(original.temperature_c + 15.0, 2)
        new_hum = tampered_humidity if tampered_humidity is not None else original.humidity_percent

        with self.connection_scope() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE telemetry_records
                SET temperature_c = ?, humidity_percent = ?
                WHERE record_id = ?
            """, (new_temp, new_hum, record_id))
            
            # Log action
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            cursor.execute("""
                INSERT INTO audit_logs (record_id, action, old_value, new_value, timestamp_utc)
                VALUES (?, 'TAMPER_SIMULATION', ?, ?, ?)
            """, (
                record_id,
                f"temp={original.temperature_c}, hum={original.humidity_percent}",
                f"temp={new_temp}, hum={new_hum}",
                now
            ))

        return self.get_record(record_id)

    def get_statistics(self, batch_id: Optional[str] = None) -> Dict[str, Any]:
        """Aggregate statistics for dashboard metrics."""
        with self.connection_scope() as conn:
            cursor = conn.cursor()
            query = "SELECT status, anchor_status, temperature_c FROM telemetry_records"
            params = []
            if batch_id:
                query += " WHERE batch_id = ?"
                params.append(batch_id)
            cursor.execute(query, params)
            rows = cursor.fetchall()

            total = len(rows)
            normal_count = sum(1 for r in rows if r["status"] == "NORMAL")
            excursion_count = sum(1 for r in rows if r["status"] == "EXCURSION")
            anchored_count = sum(1 for r in rows if r["anchor_status"] == "ANCHORED")
            temps = [r["temperature_c"] for r in rows]
            avg_temp = round(sum(temps) / total, 2) if total > 0 else 0.0

            return {
                "total_records": total,
                "normal_count": normal_count,
                "excursion_count": excursion_count,
                "anchored_count": anchored_count,
                "avg_temperature": avg_temp
            }

    def _row_to_record(self, row: sqlite3.Row) -> TelemetryRecord:
        return TelemetryRecord(
            record_id=row["record_id"],
            batch_id=row["batch_id"],
            captured_at_utc=row["captured_at_utc"],
            temperature_c=float(row["temperature_c"]),
            humidity_percent=float(row["humidity_percent"]),
            sequence_number=int(row["sequence_number"]),
            status=TelemetryStatus(row["status"]),
            simulator_label=row["simulator_label"],
            digest=row["digest"],
            tx_hash=row["tx_hash"],
            block_number=row["block_number"],
            anchored_at_utc=row["anchored_at_utc"],
            anchor_status=AnchorStatus(row["anchor_status"])
        )
