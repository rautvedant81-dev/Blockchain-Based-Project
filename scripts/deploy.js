const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("==================================================");
  console.log("Deploying TelemetryAuditTrail to local blockchain...");
  console.log("==================================================");

  const TelemetryAuditTrail = await hre.ethers.getContractFactory("TelemetryAuditTrail");
  const contract = await TelemetryAuditTrail.deploy();
  await contract.waitForDeployment();

  const contractAddress = await contract.getAddress();
  console.log(`TelemetryAuditTrail deployed successfully to: ${contractAddress}`);

  // Save address and ABI for Flask application
  const deploymentInfo = {
    contractAddress: contractAddress,
    network: hre.network.name,
    chainId: hre.network.config.chainId,
    deployedAt: new Date().toISOString()
  };

  const outputPath = path.join(__dirname, "..", "data", "deployment.json");
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, JSON.stringify(deploymentInfo, null, 2));
  console.log(`Deployment info saved to: ${outputPath}`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

