"""
PharmaGuard Main Application Entry Point
Starts the Flask Web Dashboard and Blockchain Telemetry Service.
"""
import sys
from app import create_app
from app.config import FLASK_HOST, FLASK_PORT

app = create_app()

if __name__ == "__main__":
    print("=" * 70)
    print("  PHARMAGUARD: BLOCKCHAIN-ANCHORED TELEMETRY AUDIT TRAIL")
    print("  Pharma Supply Chain Cold-Chain Integrity Prototype")
    print("=" * 70)
    print(f"  * Web Dashboard: http://{FLASK_HOST}:{FLASK_PORT}")
    print(f"  * Database:      SQLite (data/telemetry_audit.db)")
    print(f"  * Blockchain:    Ethereum EVM / Embedded JSON-RPC Engine")
    print(f"  * Press CTRL+C to stop the server")
    print("=" * 70)
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=False)

