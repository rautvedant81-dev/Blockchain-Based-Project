"""
Canonicalization and SHA-256 Cryptographic Hashing Utility
Module for Student A - Data & Application

Canonical Specification:
To guarantee deterministic digests, fields are serialized in strict alphabetical order:
1. batch_id: string
2. captured_at_utc: ISO 8601 string (e.g. 2026-11-11T09:30:00Z)
3. humidity_percent: 2-decimal rounded string (e.g. '48.50')
4. record_id: string
5. sequence_number: integer string
6. simulator_label: string
7. spec_version: string (e.g. 'v1.0-coldchain')
8. status: string ('NORMAL' or 'EXCURSION')
9. temperature_c: 2-decimal rounded string (e.g. '4.25')

Display-only or mutable blockchain metadata (tx_hash, block_number, anchored_at_utc, anchor_status)
are strictly EXCLUDED from the canonical digest payload because they are created AFTER
the record is captured and anchored on-chain.
"""
import hashlib
import json
from typing import Dict, Any, Tuple
from app.config import CANONICAL_SPEC_VERSION, DIGEST_ALGORITHM

def build_canonical_payload(
    record_id: str,
    batch_id: str,
    captured_at_utc: str,
    temperature_c: float,
    humidity_percent: float,
    sequence_number: int,
    status: str,
    simulator_label: str,
    spec_version: str = CANONICAL_SPEC_VERSION
) -> Dict[str, Any]:
    """
    Constructs a dictionary containing only the protected telemetry fields,
    with normalized numeric precisions and uniform formatting.
    """
    return {
        "batch_id": str(batch_id).strip(),
        "captured_at_utc": str(captured_at_utc).strip(),
        "humidity_percent": f"{float(humidity_percent):.2f}",
        "record_id": str(record_id).strip(),
        "sequence_number": int(sequence_number),
        "simulator_label": str(simulator_label).strip(),
        "spec_version": str(spec_version),
        "status": str(status).strip(),
        "temperature_c": f"{float(temperature_c):.2f}"
    }

def canonicalize_json(payload: Dict[str, Any]) -> str:
    """
    Produces deterministic UTF-8 JSON representation with:
    - Alphabetical sorted keys
    - No whitespace separators (compact)
    - Escaped forward slashes disabled
    """
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True)

def compute_record_digest(
    record_id: str,
    batch_id: str,
    captured_at_utc: str,
    temperature_c: float,
    humidity_percent: float,
    sequence_number: int,
    status: str,
    simulator_label: str
) -> Tuple[str, str]:
    """
    Computes deterministic SHA-256 hexadecimal digest for a record.
    Returns:
        (digest_hex, canonical_json_string)
    """
    payload = build_canonical_payload(
        record_id=record_id,
        batch_id=batch_id,
        captured_at_utc=captured_at_utc,
        temperature_c=temperature_c,
        humidity_percent=humidity_percent,
        sequence_number=sequence_number,
        status=status,
        simulator_label=simulator_label
    )
    canonical_str = canonicalize_json(payload)
    hasher = hashlib.sha256()
    hasher.update(canonical_str.encode('utf-8'))
    digest_hex = hasher.hexdigest()
    return f"0x{digest_hex}", canonical_str

