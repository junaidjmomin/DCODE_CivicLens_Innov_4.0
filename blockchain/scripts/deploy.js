const hre = require("hardhat");

async function main() {
    console.log("🚀 Deploying CivicLens Smart Contracts...\n");

    const [deployer] = await hre.ethers.getSigners();
    console.log("Deploying with account:", deployer.address);
    console.log("Account balance:", (await hre.ethers.provider.getBalance(deployer.address)).toString());

    // Deploy IssueLifecycle
    console.log("\n📋 Deploying IssueLifecycle...");
    const IssueLifecycle = await hre.ethers.getContractFactory("IssueLifecycle");
    const issueLifecycle = await IssueLifecycle.deploy();
    await issueLifecycle.waitForDeployment();
    const issueAddress = await issueLifecycle.getAddress();
    console.log("IssueLifecycle deployed to:", issueAddress);

    // Deploy FundRelease
    console.log("\n💰 Deploying FundRelease...");
    const FundRelease = await hre.ethers.getContractFactory("FundRelease");
    const fundRelease = await FundRelease.deploy(deployer.address);
    await fundRelease.waitForDeployment();
    const fundAddress = await fundRelease.getAddress();
    console.log("FundRelease deployed to:", fundAddress);

    // Deploy AuditRegistry
    console.log("\n📝 Deploying AuditRegistry...");
    const AuditRegistry = await hre.ethers.getContractFactory("AuditRegistry");
    const auditRegistry = await AuditRegistry.deploy();
    await auditRegistry.waitForDeployment();
    const auditAddress = await auditRegistry.getAddress();
    console.log("AuditRegistry deployed to:", auditAddress);

    console.log("\n✅ All contracts deployed successfully!");
    console.log("\n📄 Contract Addresses:");
    console.log("========================");
    console.log("ISSUE_LIFECYCLE_CONTRACT=" + issueAddress);
    console.log("FUND_RELEASE_CONTRACT=" + fundAddress);
    console.log("AUDIT_REGISTRY_CONTRACT=" + auditAddress);
    console.log("\nAdd these to your .env file");
}

main()
    .then(() => process.exit(0))
    .catch((error) => {
        console.error(error);
        process.exit(1);
    });
