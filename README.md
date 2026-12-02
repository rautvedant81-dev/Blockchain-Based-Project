# PharmaGuard: Blockchain-Anchored Immutable Telemetry Audit Trail
> **Pharma Supply Chain Cold-Chain Integrity Verification System**  
> *A Zero-Investment, Software-Only Student Prototype (20-Day Build Roadmap)*

---

## 1. Project Overview & Core Concept

Pharmaceutical products such as vaccines, insulin, and biologics are highly sensitive to thermal degradation. Standard cold-chain operations require continuous storage between **2.0°C and 8.0°C**.

Conventional database architectures allow authorized or compromised administrators to modify historical records without detection. **PharmaGuard** solves this by establishing a **dual-storage architecture**:
1. **Off-Chain Readable Storage (SQLite):** Retains full high-resolution sensor telemetry, timestamps, humidity levels, and shipment batch metadata for normal application queries.
2. **On-Chain Cryptographic Anchor (Ethereum Smart Contract):** Records an immutable SHA-256 digest of the canonicalized record paired with a unique record identifier.

```
+-------------------------------------------------------------------------------+
|                             VIRTUAL IOT SENSOR                                |
|   Produces simulated temperature, humidity, sequence number, and timestamp    |
+-------------------------------------------------------------------------------+
                                      |
                                      v
+-------------------------------------------------------------------------------+
|                             FLASK APPLICATION                                 |
|  1. Validates schema & evaluates cold-chain threshold (2.0°C - 8.0°C)         |
|  2. Canonicalizes record into deterministic UTF-8 JSON                        |
|  3. Computes SHA-256 cryptographic digest                                     |
+-------------------------------------------------------------------------------+
                  /                                           \
                 v                                             v
+-----------------------------------+         +----------------------------------+
|          SQLITE DATABASE          |         |      ETHEREUM SMART CONTRACT     |
| Stores full readable telemetry:   |         | Solidity: TelemetryAuditTrail    |
| - record_id                       |         | - recordId => bytes32 digest     |
| - batch_id                        |         | - timestamp                      |
| - temperature_c                   |         | - recordedBy (address)           |
| - humidity_percent                |         | - Rejects duplicates             |
| - status (NORMAL / EXCURSION)     |         | - Immutability enforced          |
+-----------------------------------+         +----------------------------------+
                 \                                             /
                  \                                           /
                   v                                         v
+-------------------------------------------------------------------------------+
|                             INTEGRITY VERIFICATION                            |
|  1. Fetch local SQLite record and recompute canonical SHA-256 digest          |
|  2. Query smart contract for anchored digest                                  |
|  3. Compare: MATCH (authentic) or MISMATCH (tamper detected)                  |
+-------------------------------------------------------------------------------+
```

---

## 2. Project Screenshots & Demo Video

### Walkthrough Video
- **[Watch / Download Project Demo Video (`media/demo-video.mp4`)](media/demo-video.mp4)**

### Dashboard & Tamper-Detection Screenshots

| Dashboard Overview & KPI Metrics | Real-Time Cold-Chain Telemetry Chart |
| :---: | :---: |
| ![Dashboard Overview](media/dashboard-overview.png) | ![Telemetry Chart](media/telemetry-chart.png) |

| Immutable Audit Trail Table | Cryptographic Tamper Detection Modal |
| :---: | :---: |
| ![Immutable Audit Trail Table](media/audit-trail-table.png) | ![Tamper Detection Modal](media/tamper-detection-modal.png) |

---

## 3. Team Responsibility Split

| Role | Student Owner | Deliverables |
| :--- | :--- | :--- |
| **Student A** | Data & Application | Virtual sensor simulator (`app/simulator/sensor.py`), schema validation (`app/models/telemetry.py`), SQLite repository (`app/database/repository.py`), canonical serialization & SHA-256 hashing (`app/hashing/canonical.py`), tamper simulation logic. |
| **Student B** | Blockchain & Interface | Solidity smart contract (`contracts/TelemetryAuditTrail.sol`), Hardhat deployment configuration (`hardhat.config.js`, `scripts/deploy.js`), JSON-RPC blockchain connector (`app/blockchain/connector.py`), embedded EVM node (`app/blockchain/local_chain.py`), web dashboard UI (`app/web/`). |

---

## 4. Directory Structure

```text
Blockchain project/
│
├── contracts/
│   └── TelemetryAuditTrail.sol       # Solidity smart contract for anchoring SHA-256 digests
│
├── hardhat.config.js                 # Hardhat configuration for local EVM network
├── package.json                      # Node.js project specification & scripts
├── scripts/
│   └── deploy.js                     # Smart contract deployment script
├── test/
│   └── TelemetryAuditTrail.test.js   # Hardhat smart contract unit tests
│
├── media/
│   ├── dashboard-overview.png        # Dashboard & KPI overview screenshot
│   ├── telemetry-chart.png           # Real-time temperature & humidity graph screenshot
│   ├── audit-trail-table.png         # Immutable audit trail & block references screenshot
│   ├── tamper-detection-modal.png    # Hash mismatch tamper detection modal screenshot
│   └── demo-video.mp4                # Full project walkthrough video
│
├── app/
│   ├── config.py                     # System configuration & threshold constants
│   ├── models/
│   │   └── telemetry.py              # TelemetryRecord dataclass, enums, & validation
│   ├── database/
│   │   └── repository.py             # SQLite persistence & query operations
│   ├── hashing/
│   │   └── canonical.py              # Canonical UTF-8 serialization & SHA-256 hashing
│   ├── simulator/
│   │   └── sensor.py                 # Virtual cold-chain sensor (normal & excursion modes)
│   ├── blockchain/
│   │   ├── connector.py              # Dual-mode blockchain RPC client
│   │   └── local_chain.py            # Embedded Ethereum-compatible JSON-RPC local node
│   └── web/
│       ├── routes.py                 # Flask REST API endpoints & route handlers
│       ├── templates/
│       │   └── index.html            # Interactive pharma audit trail dashboard
│       └── static/
│           ├── css/style.css         # Clinical pharma dashboard styling
│           └── js/app.js             # Client interactivity, Chart.js graph, & modals
│
├── tests/
│   ├── test_simulator.py             # Sensor generation & boundary validation tests
│   ├── test_canonical_hash.py        # Deterministic hashing & tamper sensitivity tests
│   ├── test_repository.py            # SQLite persistence & tamper operation tests
│   ├── test_blockchain.py            # Smart contract anchoring & immutability tests
│   ├── test_web_routes.py            # End-to-end Flask REST API test suite
│   └── run_all_tests.py              # Master test runner (20/20 verification tests)
│
├── run.py                            # Web dashboard server entry point
├── run_demo.py                       # Automated end-to-end rehearsal / CLI demonstration
├── PharmaGuard_Project_Report.docx   # Project report document
├── VIVA_DEFENSE_GUIDE.md             # Viva & presentation Q&A guide
└── README.md                         # Complete project documentation
```

---

## 5. Setup & Quickstart Guide (₹0 Cost)

### Prerequisites
- Python 3.10+
- Modern Web Browser (Chrome, Edge, Firefox)

### Step 1: Install Dependencies
Run in your terminal:
```bash
python -m pip install flask requests
```

### Step 2: Run the Verification Test Suite
Verify that all 20 roadmap unit and integration tests pass:
```bash
python tests/run_all_tests.py
```
*Expected output: `20 passed, 0 failures, 0 errors (100% SUCCESS)`.*

### Step 3: Run the Automated CLI Demonstration
To observe the complete lifecycle (generation → anchoring → excursion → untampered verification → tampering → mismatch detection) in the terminal:
```bash
python run_demo.py
```

### Step 4: Launch the Interactive Web Dashboard
```bash
python run.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 6. Classroom Demonstration Flow (Live UI)

1. **Observe Baseline Metrics:** Open the dashboard. Notice the active blockchain connection, contract address, and KPI metric cards.
2. **Generate Normal Readings:** Click **"Generate Normal Reading"** or **"Generate 5 Samples"**. Observe that temperature values remain safely within **2.0°C – 8.0°C** and are labeled with a green `NORMAL` badge.
3. **Inspect On-Chain Anchor:** In the audit table, observe that each record has a unique `Record ID`, a 64-character SHA-256 digest, and an on-chain transaction hash and block number.
4. **Trigger a Cold-Chain Excursion:** Click **"Trigger Excursion"** &rarr; **"High Temp (Overheat: 12-20°C)"**. The sensor simulates a refrigeration failure. The dashboard flags the reading with a pulsing red `EXCURSION` badge and plots the spike on the real-time Chart.js graph.
5. **Verify Untampered Record:** Click the **"Verify"** button on any record. The modal recomputes the canonical SHA-256 digest from SQLite and compares it against the smart contract. A green **"CRYPTOGRAPHIC MATCH (AUTHENTIC)"** banner is displayed.
6. **Simulate Database Tampering (The Critical Test):** Click the **"Tamper"** button on the record. Change the temperature (e.g., from 4.5°C to 24.0°C) to simulate an attacker editing SQLite to hide damage.
7. **Observe Instant Tamper Detection:** The verification modal immediately opens:
   - Recomputed Digest: `0x274c...`
   - On-Chain Digest: `0x3328...`
   - Result: **"TAMPER DETECTED: Hash Mismatch!"** (The blockchain anchor exposes the unauthorized modification).

---

## 7. Technical Integrity & Canonical Specification

To guarantee that the exact same record always produces the exact same SHA-256 digest regardless of environment:
- Keys are sorted alphabetically (`batch_id`, `captured_at_utc`, `humidity_percent`, `record_id`, `sequence_number`, `simulator_label`, `spec_version`, `status`, `temperature_c`).
- Timestamps are formatted as ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- Numeric fields are rounded to 2 decimal places (`f"{temp:.2f}"`).
- Transient blockchain transaction metadata (`tx_hash`, `block_number`, `anchored_at_utc`) are strictly excluded from the canonical digest payload.

---

## 8. 90-Second Presentation Script

> *"Our prototype demonstrates a tamper-evident audit trail for pharmaceutical cold-chain telemetry. Because this is a zero-cost student build, our sensor readings are simulated and our blockchain runs locally.*
>
> *The application stores full readings in SQLite, computes a SHA-256 digest from a defined canonical format, and writes that digest with a unique record ID to an Ethereum smart contract. During verification, it recomputes the digest and compares it with the blockchain anchor.*
>
> *If we change a stored temperature in SQLite after anchoring, the recomputed digest changes and the dashboard reports an immediate MISMATCH. This demonstrates record integrity checking; it does not prove that the original reading was accurate, but it ensures that any historical tampering is mathematically detectable."*

---

## 9. Prototype Boundaries & Honest Limitations

- **Simulated Data:** Sensor values are generated by software; physical hardware authentication (e.g. crypto coprocessors, hardware root of trust) is future scope.
- **Local Blockchain:** Operates on an Ethereum-compatible local chain; public testnets and mainnets were excluded to maintain the strict ₹0 student build parameter.
- **Scope:** Demonstrates data integrity and tamper detection; does not certify pharmaceutical compliance under US FDA 21 CFR Part 11 or EU Annex 11.

