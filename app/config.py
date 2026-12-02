"""
Application Configuration
Pharma Supply Chain Cold-Chain Telemetry Audit Trail
"""
import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Database
DB_PATH = DATA_DIR / "telemetry_audit.db"

# Pharmaceutical Cold-Chain Thresholds (Standard 2°C - 8°C illustrative vaccine range)
TEMP_MIN_CELSIUS = 2.0
TEMP_MAX_CELSIUS = 8.0
HUMIDITY_MIN_PERCENT = 35.0
HUMIDITY_MAX_PERCENT = 65.0

# Hashing specification
DIGEST_ALGORITHM = "SHA-256"
CANONICAL_SPEC_VERSION = "v1.0-coldchain"

# Blockchain Configuration
# Can point to a local Hardhat node (http://127.0.0.1:8545) or the embedded zero-dep mock chain
RPC_ENDPOINT = os.environ.get("BLOCKCHAIN_RPC_URL", "http://127.0.0.1:8545")
CHAIN_ID = 31337  # Standard Hardhat / local development chain ID
CONTRACT_ADDRESS = os.environ.get("CONTRACT_ADDRESS", "0x5FbDB2315678afecb367f032d93F642f64180aa3")
DEFAULT_SENDER = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"  # Hardhat default account #0

# Web Server
FLASK_HOST = "127.0.0.1"
FLASK_PORT = 5000
FLASK_DEBUG = False

