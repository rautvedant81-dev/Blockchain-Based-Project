# PharmaGuard Viva & Defense Guide
> **Student Defense Questions, Architecture Rationale, & Presentation Talking Points**  
> *Prepared for Student A (Data & Application) & Student B (Blockchain & Interface)*

---

## 1. Core Concept & High-Frequency Viva Questions

### Q1: "Why not store the entire temperature reading directly on the blockchain?"
**Answer:**  
1. **Cost & Scalability:** Storing raw telemetry strings or JSON arrays on-chain consumes substantial block gas. On an operational chain, writing large payloads every second is cost-prohibitive.
2. **Data Confidentiality:** Telemetry may include sensitive supply chain, routing, or pharmaceutical lot metadata. Public or consortium chains expose transaction calldata to all participants.
3. **Storage Efficiency:** Off-chain database storage (SQLite) allows rapid indexing, sorting, filtering, and aggregate queries (average temperature, excursion counts), while the blockchain serves purely as a **lightweight, immutable timestamp and cryptographic anchor**.

---

### Q2: "What is the Oracle Problem in this system?"
**Answer:**  
A blockchain guarantees that an anchored digest has not been modified *after* it was committed. However, the blockchain **cannot verify whether the sensor measured reality accurately**. If a physical sensor is broken, miscalibrated, or placed in warm air instead of a vaccine cooler, the blockchain faithfully records the inaccurate digest.  
*Honest boundary:* This prototype proves **storage integrity (tamper-evidence)**; it does not solve **source authentication (hardware root of trust)**.

---

### Q3: "What is canonicalization, and why is it necessary before hashing?"
**Answer:**  
In cryptography, the avalanche effect causes even a single space, trailing zero, or key re-ordering to alter the SHA-256 digest entirely.  
For example:
- `{"temp": 4.5, "hum": 50}` vs `{"hum": 50, "temp": 4.5}` have different bytes.
- `4.5` vs `4.50` produces different ASCII bytes.  

Our canonicalization engine (`app/hashing/canonical.py`) enforces:
1. Strict alphabetical key ordering.
2. Compact serialization (no extraneous whitespace).
3. Fixed 2-decimal rounding (`4.50`).
4. Normalized ISO 8601 UTC timestamps (`YYYY-MM-DDTHH:MM:SSZ`).
5. Exclusion of transient blockchain fields (`tx_hash`, `block_number`).

---

### Q4: "How does the smart contract enforce immutability?"
**Answer:**  
In `TelemetryAuditTrail.sol`:
```solidity
require(_anchors[recordId].timestamp == 0, "Record already anchored; immutability enforced");
```
Once a `recordId` is anchored, any subsequent transaction attempting to overwrite or re-anchor that same ID is reverted by the EVM.

---

### Q5: "How does this prototype scale to high-throughput pharmaceutical fleets?"
**Answer:**  
In production, instead of anchoring every individual reading in a separate Ethereum transaction, records are aggregated into a **Merkle Tree**:
- Thousands of telemetry records generated during transit are hashed into leaf nodes.
- Only the 32-byte **Merkle Root** is anchored on-chain once every 10–60 minutes.
- Any individual reading can be independently audited by presenting its record and a lightweight Merkle Proof (`O(log n)` hashes).

---

## 2. Two-Person Role Division & Speaking Parts

### Student A — Data, Application & Hashing
- **Speaking Topics:** Virtual sensor simulator, cold-chain excursion criteria (2.0°C–8.0°C), SQLite schema design, deterministic SHA-256 hashing utility, and tamper simulation logic.
- **Key Code to Show:**
  - `app/models/telemetry.py` (threshold logic and validation)
  - `app/hashing/canonical.py` (canonical sorting and SHA-256 calculation)
  - `app/simulator/sensor.py` (normal vs excursion generation)

### Student B — Smart Contract, Blockchain & Interface
- **Speaking Topics:** Solidity smart contract design, duplicate anchor prevention, dual-mode JSON-RPC connector, transaction receipts, block headers, and the interactive Flask/Chart.js dashboard.
- **Key Code to Show:**
  - `contracts/TelemetryAuditTrail.sol` (immutability mapping and verifyAnchor method)
  - `app/blockchain/connector.py` (JSON-RPC transaction submission & lookup)
  - `app/web/templates/index.html` (interactive audit trail UI & verification modals)

---

## 3. Step-by-Step Live Demonstration Checklist

1. **Launch Web App:** Run `python run.py` and open `http://127.0.0.1:5000`.
2. **Generate Normal Readings:** Click **"Generate Normal Reading"** (2–8 °C, status: `NORMAL`).
3. **Show Block Reference:** Point out `Digest`, `Tx Hash`, and `Block Number` in the table.
4. **Trigger Excursion:** Click **"Trigger Excursion"** &rarr; **"High Temp (Overheat)"**. Show the red `EXCURSION` badge and trend spike.
5. **Verify Untampered Record:** Click **"Verify"** &rarr; Observe the green **"CRYPTOGRAPHIC MATCH"** banner.
6. **Simulate Database Tampering:** Click **"Tamper"** &rarr; Change temperature to 24.5°C &rarr; Submit.
7. **Highlight Tamper Detection:** Point to the red **"TAMPER DETECTED: Hash Mismatch!"** banner, explaining that the on-chain anchor exposed the unauthorized modification.

