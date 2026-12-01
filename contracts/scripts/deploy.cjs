const { ethers } = require("hardhat");

async function main() {
  const [deployer] = await ethers.getSigners();
  if (!deployer) throw new Error("Missing deployer wallet. Set DEPLOYER_PRIVATE_KEY.");

  console.log(`Deploying GeneticRegistry from ${deployer.address}`);
  const Registry = await ethers.getContractFactory("GeneticRegistry");
  const registry = await Registry.deploy();
  await registry.waitForDeployment();
  const address = await registry.getAddress();
  console.log(`GeneticRegistry deployed at ${address}`);

  const registrar = process.env.REGISTRAR_ADDRESS;
  if (registrar && registrar.toLowerCase() !== deployer.address.toLowerCase()) {
    const transaction = await registry.setRegistrar(registrar, true);
    await transaction.wait();
    console.log(`Authorized backend registrar ${registrar}`);
  }

  console.log(JSON.stringify({
    contractAddress: address,
    deployer: deployer.address,
    backendRegistrar: registrar || deployer.address,
    chainId: (await ethers.provider.getNetwork()).chainId.toString(),
  }, null, 2));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
