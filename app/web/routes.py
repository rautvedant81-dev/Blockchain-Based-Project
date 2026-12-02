"""
Flask Web Routes and REST API Endpoints
Module for Student B - Blockchain & Interface
"""
from flask import Blueprint, render_template, request, jsonify, Response
from datetime import datetime, timezone
import io
import csv
from app.database.repository import TelemetryRepository
from app.simulator.sensor import VirtualSensorSimulator
from app.hashing.canonical import compute_record_digest
from app.blockchain.connector import BlockchainConnector
from app.models.telemetry import TelemetryStatus, AnchorStatus
from app.config import (
    TEMP_MIN_CELSIUS,
    TEMP_MAX_CELSIUS,
    HUMIDITY_MIN_PERCENT,
    HUMIDITY_MAX_PERCENT
)

web_bp = Blueprint("web", __name__)

repo = TelemetryRepository()
simulator = VirtualSensorSimulator()
connector = BlockchainConnector()

# Ensure default demo batch exists
repo.create_batch(
    batch_id="BATCH-VAX-2026-001",
    product_name="Comirnaty-Covid19-Vaccine-Lot01",
    temp_min=TEMP_MIN_CELSIUS,
    temp_max=TEMP_MAX_CELSIUS,
    notes="Primary classroom demonstration batch for 2-8°C cold chain"
)

@web_bp.route("/")
def index():
    """Renders the main pharma telemetry audit dashboard."""
    batches = repo.list_batches()
    stats = repo.get_statistics()
    chain_info = {
        "is_embedded": connector.is_using_embedded_chain(),
        "contract_address": connector.contract_address,
        "mode": "Embedded Local Node (Zero-Config)" if connector.is_using_embedded_chain() else "External Hardhat Node"
    }
    return render_template(
        "index.html",
        batches=batches,
        stats=stats,
        chain_info=chain_info,
        temp_min=TEMP_MIN_CELSIUS,
        temp_max=TEMP_MAX_CELSIUS
    )

@web_bp.route("/api/batches", methods=["GET", "POST"])
def handle_batches():
    if request.method == "POST":
        data = request.get_json() or {}
        batch_id = data.get("batch_id", "").strip()
        product_name = data.get("product_name", "ColdChain-Product").strip()
        temp_min = float(data.get("temp_min", TEMP_MIN_CELSIUS))
        temp_max = float(data.get("temp_max", TEMP_MAX_CELSIUS))
        notes = data.get("notes", "Simulated pharmaceutical batch")

        if not batch_id:
            return jsonify({"error": "batch_id is required"}), 400

        created = repo.create_batch(batch_id, product_name, temp_min, temp_max, notes)
        return jsonify({"success": True, "created": created, "batch_id": batch_id})
    else:
        batches = repo.list_batches()
        return jsonify({"batches": batches})

@web_bp.route("/api/records", methods=["GET"])
def get_records():
    batch_id = request.args.get("batch_id")
    limit = int(request.args.get("limit", 100))
    records = repo.list_records(batch_id=batch_id, limit=limit)
    return jsonify({"records": [r.to_dict() for r in records]})

@web_bp.route("/api/telemetry/generate", methods=["POST"])
def generate_telemetry():
    """
    Generates new virtual reading(s), persists to SQLite,
    computes deterministic SHA-256 digest, and anchors on the blockchain.
    """
    data = request.get_json() or {}
    batch_id = data.get("batch_id", "BATCH-VAX-2026-001").strip()
    count = min(int(data.get("count", 1)), 25)
    force_excursion = bool(data.get("force_excursion", False))
    excursion_type = data.get("excursion_type", "HIGH_TEMP")

    generated_records = []

    for _ in range(count):
        seq = repo.get_next_sequence_number(batch_id)
        # 1. Virtual Sensor produces raw reading
        record = simulator.generate_reading(
            batch_id=batch_id,
            sequence_number=seq,
            force_excursion=force_excursion,
            excursion_type=excursion_type
        )

        # 2. Compute canonical SHA-256 digest
        digest_hex, canonical_str = compute_record_digest(
            record_id=record.record_id,
            batch_id=record.batch_id,
            captured_at_utc=record.captured_at_utc,
            temperature_c=record.temperature_c,
            humidity_percent=record.humidity_percent,
            sequence_number=record.sequence_number,
            status=record.status.value,
            simulator_label=record.simulator_label
        )
        record.digest = digest_hex

        # 3. Anchor digest to blockchain
        anchor_res = connector.anchor_telemetry_digest(
            record_id=record.record_id,
            batch_id=record.batch_id,
            digest=digest_hex
        )

        if anchor_res["success"]:
            record.tx_hash = anchor_res["tx_hash"]
            record.block_number = anchor_res["block_number"]
            record.anchored_at_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            record.anchor_status = AnchorStatus.ANCHORED
        else:
            record.anchor_status = AnchorStatus.FAILED

        # 4. Save to local SQLite database
        repo.insert_record(record)
        generated_records.append(record.to_dict())

    return jsonify({
        "success": True,
        "count": len(generated_records),
        "records": generated_records
    })

@web_bp.route("/api/telemetry/verify", methods=["POST"])
def verify_telemetry():
    """
    Verifies a record's cryptographic integrity:
    1. Loads current record from SQLite.
    2. Rebuilds canonical representation and recomputes SHA-256 digest.
    3. Fetches anchored digest from smart contract.
    4. Compares digests to determine MATCH or MISMATCH.
    """
    data = request.get_json() or {}
    record_id = data.get("record_id")
    if not record_id:
        return jsonify({"error": "record_id is required"}), 400

    record = repo.get_record(record_id)
    if not record:
        return jsonify({"error": f"Record {record_id} not found in database"}), 404

    candidate_digest, canonical_json = compute_record_digest(
        record_id=record.record_id,
        batch_id=record.batch_id,
        captured_at_utc=record.captured_at_utc,
        temperature_c=record.temperature_c,
        humidity_percent=record.humidity_percent,
        sequence_number=record.sequence_number,
        status=record.status.value,
        simulator_label=record.simulator_label
    )

    verification = connector.verify_integrity(record.record_id, candidate_digest)

    return jsonify({
        "record_id": record.record_id,
        "batch_id": record.batch_id,
        "status": verification["status"],
        "is_match": verification["is_match"],
        "stored_record": record.to_dict(),
        "canonical_payload_json": canonical_json,
        "recomputed_digest": candidate_digest,
        "on_chain_digest": verification.get("on_chain_digest"),
        "on_chain_tx_hash": verification.get("tx_hash"),
        "on_chain_block": verification.get("block_number"),
        "message": verification["message"]
    })

@web_bp.route("/api/batches/verify-all", methods=["POST"])
def verify_entire_batch():
    """
    REGULATORY AUDIT TOOL:
    Batch reconciliation that verifies every single record in the batch against the blockchain.
    """
    data = request.get_json() or {}
    batch_id = data.get("batch_id")
    if not batch_id:
        return jsonify({"error": "batch_id is required"}), 400

    records = repo.list_records(batch_id=batch_id, limit=500)
    total = len(records)
    match_count = 0
    mismatch_count = 0
    missing_count = 0
    details = []

    for r in records:
        cand_digest, _ = compute_record_digest(
            record_id=r.record_id,
            batch_id=r.batch_id,
            captured_at_utc=r.captured_at_utc,
            temperature_c=r.temperature_c,
            humidity_percent=r.humidity_percent,
            sequence_number=r.sequence_number,
            status=r.status.value,
            simulator_label=r.simulator_label
        )
        res = connector.verify_integrity(r.record_id, cand_digest)
        if res["status"] == "MATCH":
            match_count += 1
        elif res["status"] == "MISMATCH":
            mismatch_count += 1
        else:
            missing_count += 1

        details.append({
            "record_id": r.record_id,
            "sequence_number": r.sequence_number,
            "status": res["status"],
            "temperature_c": r.temperature_c,
            "is_match": res["is_match"],
            "recomputed_digest": cand_digest,
            "on_chain_digest": res.get("on_chain_digest")
        })

    compliance_rate = round((match_count / total * 100), 1) if total > 0 else 100.0
    overall_status = "FULLY_COMPLIANT" if (mismatch_count == 0 and missing_count == 0 and total > 0) else "AUDIT_WARNING"

    return jsonify({
        "batch_id": batch_id,
        "total_records": total,
        "matched": match_count,
        "mismatched": mismatch_count,
        "missing": missing_count,
        "compliance_percentage": compliance_rate,
        "overall_status": overall_status,
        "audited_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "records": details
    })

@web_bp.route("/api/batches/export/csv", methods=["GET"])
def export_batch_csv():
    """Exports full cryptographic audit trail as downloadable CSV."""
    batch_id = request.args.get("batch_id", "BATCH-VAX-2026-001")
    records = repo.list_records(batch_id=batch_id, limit=1000)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Sequence_No", "Record_ID", "Batch_ID", "Captured_At_UTC",
        "Temperature_C", "Humidity_Percent", "Telemetry_Status",
        "SHA256_Digest", "Tx_Hash", "Block_Number", "Anchor_Status"
    ])

    for r in records:
        writer.writerow([
            r.sequence_number,
            r.record_id,
            r.batch_id,
            r.captured_at_utc,
            r.temperature_c,
            r.humidity_percent,
            r.status.value,
            r.digest or "",
            r.tx_hash or "",
            r.block_number or "",
            r.anchor_status.value
        ])

    csv_data = output.getvalue()
    filename = f"audit_trail_{batch_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@web_bp.route("/api/telemetry/tamper", methods=["POST"])
def simulate_tampering():
    """
    DEMO FEATURE:
    Directly alters temperature or humidity in SQLite without updating the blockchain.
    """
    data = request.get_json() or {}
    record_id = data.get("record_id")
    new_temp = data.get("temperature_c")
    new_humidity = data.get("humidity_percent")

    if not record_id:
        return jsonify({"error": "record_id is required"}), 400

    tampered_record = repo.tamper_record(
        record_id=record_id,
        tampered_temperature=float(new_temp) if new_temp is not None else None,
        tampered_humidity=float(new_humidity) if new_humidity is not None else None
    )

    if not tampered_record:
        return jsonify({"error": f"Record {record_id} not found"}), 404

    return jsonify({
        "success": True,
        "message": f"Record {record_id} values were tampered in local SQLite database.",
        "record": tampered_record.to_dict()
    })

@web_bp.route("/api/statistics", methods=["GET"])
def get_statistics():
    batch_id = request.args.get("batch_id")
    stats = repo.get_statistics(batch_id=batch_id)
    chain_stats = connector.local_chain.get_stats()
    return jsonify({
        "db_stats": stats,
        "chain_stats": chain_stats
    })
