// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title TelemetryAuditTrail
 * @dev Anchors cryptographic digests (SHA-256) of cold-chain pharmaceutical telemetry.
 * 
 * Design Principles:
 * 1. Off-chain data, on-chain proof: Detailed telemetry stays in SQLite; only the
 *    deterministic digest and record identifier are anchored here.
 * 2. Immutability: Once an anchor is recorded for a recordId, it cannot be modified
 *    or overwritten. Duplicate anchors for the same record ID are rejected.
 * 3. Auditability: Anyone with the canonical record can query the contract to verify
 *    whether its current digest matches the anchored digest.
 */
contract TelemetryAuditTrail {
    struct RecordAnchor {
        bytes32 digest;          // SHA-256 digest of canonical telemetry record
        uint256 timestamp;       // Block timestamp when anchored
        address recordedBy;      // Account address that submitted the anchor
        string batchId;          // Associated pharmaceutical shipment batch
    }

    // Mapping from unique recordId -> RecordAnchor
    mapping(string => RecordAnchor) private _anchors;

    // Track total number of anchored records
    uint256 public totalAnchors;

    // Array of all anchored record IDs for enumerable audits
    string[] private _recordIds;

    // Events for transparent audit trail indexing
    event RecordAnchored(
        string indexed recordId,
        string indexed batchId,
        bytes32 digest,
        uint256 timestamp,
        address indexed recordedBy
    );

    /**
     * @notice Anchor a new telemetry digest on-chain.
     * @param recordId Unique identifier for the telemetry reading.
     * @param batchId Pharmaceutical batch / shipment identifier.
     * @param digest SHA-256 cryptographic digest (32 bytes).
     * @return success True if anchored successfully.
     */
    function anchorRecord(
        string memory recordId,
        string memory batchId,
        bytes32 digest
    ) external returns (bool) {
        require(bytes(recordId).length > 0, "Record ID cannot be empty");
        require(digest != bytes32(0), "Digest cannot be zero");
        require(_anchors[recordId].timestamp == 0, "Record already anchored; immutability enforced");

        _anchors[recordId] = RecordAnchor({
            digest: digest,
            timestamp: block.timestamp,
            recordedBy: msg.sender,
            batchId: batchId
        });

        _recordIds.push(recordId);
        totalAnchors++;

        emit RecordAnchored(recordId, batchId, digest, block.timestamp, msg.sender);
        return true;
    }

    /**
     * @notice Retrieve an anchored record's details.
     * @param recordId Unique identifier of the record.
     * @return digest The anchored SHA-256 digest.
     * @return timestamp The block timestamp when anchored.
     * @return recordedBy The address that anchored the record.
     * @return batchId The pharmaceutical batch identifier.
     * @return exists True if the record was previously anchored.
     */
    function getAnchor(string memory recordId)
        external
        view
        returns (
            bytes32 digest,
            uint256 timestamp,
            address recordedBy,
            string memory batchId,
            bool exists
        )
    {
        RecordAnchor memory anchor = _anchors[recordId];
        if (anchor.timestamp == 0) {
            return (bytes32(0), 0, address(0), "", false);
        }
        return (anchor.digest, anchor.timestamp, anchor.recordedBy, anchor.batchId, true);
    }

    /**
     * @notice Verify whether a candidate digest matches the on-chain anchor.
     * @param recordId Unique identifier of the record to check.
     * @param candidateDigest The SHA-256 digest recomputed from local storage.
     * @return isMatch True if on-chain digest matches candidate digest exactly.
     * @return onChainDigest The actual digest stored in the smart contract.
     * @return exists True if the anchor exists on-chain.
     */
    function verifyAnchor(string memory recordId, bytes32 candidateDigest)
        external
        view
        returns (bool isMatch, bytes32 onChainDigest, bool exists)
    {
        RecordAnchor memory anchor = _anchors[recordId];
        if (anchor.timestamp == 0) {
            return (false, bytes32(0), false);
        }
        return (anchor.digest == candidateDigest, anchor.digest, true);
    }

    /**
     * @notice Get all anchored record IDs count for batch reconciliation.
     */
    function getRecordIdsCount() external view returns (uint256) {
        return _recordIds.length;
    }

    /**
     * @notice Paginated access to anchored record IDs.
     */
    function getRecordIdAtIndex(uint256 index) external view returns (string memory) {
        require(index < _recordIds.length, "Index out of bounds");
        return _recordIds[index];
    }
}

