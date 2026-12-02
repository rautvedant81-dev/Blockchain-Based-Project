const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("TelemetryAuditTrail Smart Contract", function () {
  let contract;
  let owner;
  let otherAccount;

  const sampleRecordId = "REC-SAMPLE-001";
  const sampleBatchId = "BATCH-VAX-2026";
  const sampleDigest = ethers.keccak256(ethers.toUtf8Bytes("canonical_record_payload"));

  beforeEach(async function () {
    [owner, otherAccount] = await ethers.getSigners();
    const TelemetryAuditTrail = await ethers.getContractFactory("TelemetryAuditTrail");
    contract = await TelemetryAuditTrail.deploy();
    await contract.waitForDeployment();
  });

  describe("Anchoring Records", function () {
    it("should successfully anchor a new record digest and emit an event", async function () {
      await expect(contract.anchorRecord(sampleRecordId, sampleBatchId, sampleDigest))
        .to.emit(contract, "RecordAnchored")
        .withArgs(sampleRecordId, sampleBatchId, sampleDigest, (val) => val > 0, owner.address);

      expect(await contract.totalAnchors()).to.equal(1);
    });

    it("should reject anchoring an empty record ID", async function () {
      await expect(
        contract.anchorRecord("", sampleBatchId, sampleDigest)
      ).to.be.revertedWith("Record ID cannot be empty");
    });

    it("should reject anchoring a zero digest", async function () {
      await expect(
        contract.anchorRecord("REC-EMPTY-DIGEST", sampleBatchId, ethers.ZeroHash)
      ).to.be.revertedWith("Digest cannot be zero");
    });

    it("should reject duplicate anchoring for the same record ID (immutability)", async function () {
      await contract.anchorRecord(sampleRecordId, sampleBatchId, sampleDigest);

      const newDigest = ethers.keccak256(ethers.toUtf8Bytes("different_digest"));
      await expect(
        contract.anchorRecord(sampleRecordId, sampleBatchId, newDigest)
      ).to.be.revertedWith("Record already anchored; immutability enforced");
    });
  });

  describe("Record Query and Verification", function () {
    beforeEach(async function () {
      await contract.anchorRecord(sampleRecordId, sampleBatchId, sampleDigest);
    });

    it("should retrieve anchored details accurately", async function () {
      const [digest, timestamp, recordedBy, batchId, exists] = await contract.getAnchor(sampleRecordId);

      expect(exists).to.be.true;
      expect(digest).to.equal(sampleDigest);
      expect(batchId).to.equal(sampleBatchId);
      expect(recordedBy).to.equal(owner.address);
      expect(timestamp).to.be.gt(0);
    });

    it("should return isMatch = true when verifying with identical digest", async function () {
      const [isMatch, onChainDigest, exists] = await contract.verifyAnchor(sampleRecordId, sampleDigest);

      expect(exists).to.be.true;
      expect(isMatch).to.be.true;
      expect(onChainDigest).to.equal(sampleDigest);
    });

    it("should return isMatch = false when verifying with an altered digest", async function () {
      const alteredDigest = ethers.keccak256(ethers.toUtf8Bytes("tampered_reading"));
      const [isMatch, onChainDigest, exists] = await contract.verifyAnchor(sampleRecordId, alteredDigest);

      expect(exists).to.be.true;
      expect(isMatch).to.be.false;
      expect(onChainDigest).to.equal(sampleDigest);
    });

    it("should return exists = false for non-existent record ID", async function () {
      const [isMatch, onChainDigest, exists] = await contract.verifyAnchor("REC-NON-EXISTENT", sampleDigest);

      expect(exists).to.be.false;
      expect(isMatch).to.be.false;
      expect(onChainDigest).to.equal(ethers.ZeroHash);
    });
  });
});

