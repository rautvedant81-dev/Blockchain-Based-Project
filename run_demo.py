"""
End-to-End Automated Demonstration Script
PharmaGuard Cold-Chain Blockchain Audit Trail
Corresponds to Day 19 & 20 Roadmap Rehearsal & Demonstration
"""
import sys
import time
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from app.database.repository import TelemetryRepository
from app.simulator.sensor import VirtualSensorSimulator
from app.hashing.canonical import compute_record_digest
from app.blockchain.connector import BlockchainConnector

def print_step(num: int, title: str):
    print("\n" + "=" * 70)
    print(f"  STEP {num}: {title.upper()}")
    print("=" * 70)

def main():
    print("""
    ======================================================================
      PHARMAGUARD: BLOCKCHAIN-ANCHORED TELEMETRY AUDIT TRAIL
      Classroom Demonstration Walkthrough (₹0 Software-Only Prototype)
    ======================================================================
    """)

    repo = TelemetryRepository()
    simulator = VirtualSensorSimulator()
    connector = BlockchainConnector()

    batch_id = "DEMO-COVID-VAX-LOT42"

    # Step 1: Batch Registration
    print_step(1, "Create Pharmaceutical Shipment Batch")
    repo.create_batch(
        batch_id=batch_id,
        product_name="mRNA Vaccine 0.3ml/dose",
        temp_min=2.0,
        temp_max=8.0,
        notes="Standard 2°C - 8°C cold-chain demonstration batch"
    )
    print(f"[*] Registered Batch: {batch_id}")
    print(f"[*] Required Temperature Band: 2.0°C - 8.0°C")

    # Step 2: Normal Readings
    print_step(2, "Generate Normal Telemetry Readings")
    normal_record_ids = []
    for i in range(1, 4):
        seq = repo.get_next_sequence_number(batch_id)
        record = simulator.generate_reading(batch_id=batch_id, sequence_number=seq, force_excursion=False)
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
        record.digest = digest
        # Anchor on-chain
        anchor_res = connector.anchor_telemetry_digest(record.record_id, record.batch_id, digest)
        record.tx_hash = anchor_res["tx_hash"]
        record.block_number = anchor_res["block_number"]
        record.anchored_at_utc = record.captured_at_utc
        repo.insert_record(record)
        normal_record_ids.append(record.record_id)

        print(f"  -> Record #{seq} [{record.record_id}]: {record.temperature_c:.2f}°C, {record.humidity_percent:.1f}% RH | Status: {record.status.value}")
        print(f"     Digest:  {record.digest[:24]}...")
        print(f"     Tx Hash: {record.tx_hash[:24]}... (Block #{record.block_number})")

    # Step 3: Trigger Excursion
    print_step(3, "Trigger Cold-Chain Temperature Excursion")
    seq = repo.get_next_sequence_number(batch_id)
    excursion_record = simulator.generate_reading(
        batch_id=batch_id,
        sequence_number=seq,
        force_excursion=True,
        excursion_type="HIGH_TEMP"
    )
    excursion_digest, _ = compute_record_digest(
        record_id=excursion_record.record_id,
        batch_id=excursion_record.batch_id,
        captured_at_utc=excursion_record.captured_at_utc,
        temperature_c=excursion_record.temperature_c,
        humidity_percent=excursion_record.humidity_percent,
        sequence_number=excursion_record.sequence_number,
        status=excursion_record.status.value,
        simulator_label=excursion_record.simulator_label
    )
    excursion_record.digest = excursion_digest
    anchor_res = connector.anchor_telemetry_digest(excursion_record.record_id, excursion_record.batch_id, excursion_digest)
    excursion_record.tx_hash = anchor_res["tx_hash"]
    excursion_record.block_number = anchor_res["block_number"]
    excursion_record.anchored_at_utc = excursion_record.captured_at_utc
    repo.insert_record(excursion_record)

    print(f"  [!] ALERT: Cold-Chain Breach Detected!")
    print(f"  -> Record #{seq} [{excursion_record.record_id}]: {excursion_record.temperature_c:.2f}°C | Status: {excursion_record.status.value}")
    print(f"     Anchored on-chain in Block #{excursion_record.block_number}")

    # Step 4: Verification of Untampered Record
    print_step(4, "Cryptographic Verification of Untampered Record")
    target_id = normal_record_ids[0]
    rec = repo.get_record(target_id)
    recomputed_digest, canonical_json = compute_record_digest(
        record_id=rec.record_id,
        batch_id=rec.batch_id,
        captured_at_utc=rec.captured_at_utc,
        temperature_c=rec.temperature_c,
        humidity_percent=rec.humidity_percent,
        sequence_number=rec.sequence_number,
        status=rec.status.value,
        simulator_label=rec.simulator_label
    )
    verif = connector.verify_integrity(target_id, recomputed_digest)
    print(f"  Checking Record: {target_id}")
    print(f"  Recomputed Digest: {recomputed_digest}")
    print(f"  On-Chain Digest:   {verif['on_chain_digest']}")
    print(f"  Result: >>> {verif['status']} <<< (is_match = {verif['is_match']})")
    print(f"  {verif['message']}")

    # Step 5: Simulate Database Tampering
    print_step(5, "Simulate Database Tampering (The Core Demonstration)")
    print(f"  Original stored temperature: {rec.temperature_c}°C")
    tampered_temp = 24.50
    print(f"  * Rogue actor edits SQLite record directly to: {tampered_temp}°C (to hide violation)")
    repo.tamper_record(target_id, tampered_temperature=tampered_temp)
    print("  * Local database updated. Blockchain anchor remains untouched.")

    # Step 6: Re-Verification After Tampering
    print_step(6, "Re-Verify Tampered Record Against Blockchain Anchor")
    tampered_rec = repo.get_record(target_id)
    recomputed_tampered_digest, _ = compute_record_digest(
        record_id=tampered_rec.record_id,
        batch_id=tampered_rec.batch_id,
        captured_at_utc=tampered_rec.captured_at_utc,
        temperature_c=tampered_rec.temperature_c,
        humidity_percent=tampered_rec.humidity_percent,
        sequence_number=tampered_rec.sequence_number,
        status=tampered_rec.status.value,
        simulator_label=tampered_rec.simulator_label
    )
    verif_tampered = connector.verify_integrity(target_id, recomputed_tampered_digest)
    print(f"  Checking Record:   {target_id}")
    print(f"  Current DB Temp:   {tampered_rec.temperature_c}°C")
    print(f"  Recomputed Digest: {recomputed_tampered_digest}")
    print(f"  On-Chain Digest:   {verif_tampered['on_chain_digest']}")
    print(f"  Result: >>> {verif_tampered['status']} <<< (is_match = {verif_tampered['is_match']})")
    print(f"  {verif_tampered['message']}")

    print("\n" + "=" * 70)
    print("  DEMONSTRATION CONCLUSION & TAKEAWAY:")
    print("  The blockchain did NOT prevent the SQLite database from being edited.")
    print("  Instead, the smart contract's immutable SHA-256 anchor made the")
    print("  alteration instantly DETECTABLE and PROVABLE upon verification.")
    print("======================================================================\n")

if __name__ == "__main__":
    main()

