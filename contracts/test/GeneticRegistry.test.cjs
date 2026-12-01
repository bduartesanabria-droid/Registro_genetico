const assert = require("node:assert/strict");
const { ethers } = require("hardhat");

describe("GeneticRegistry", function () {
  async function deployRegistry() {
    const [owner, registrar, stranger] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("GeneticRegistry");
    const registry = await Factory.deploy();
    await registry.waitForDeployment();
    return { registry, owner, registrar, stranger };
  }

  it("lets an authorized registrar anchor and publicly verify a record hash", async function () {
    const { registry, owner, registrar } = await deployRegistry();
    const animalKey = ethers.id("animal-uuid");
    const recordHash = ethers.sha256(ethers.toUtf8Bytes("canonical-animal-record"));
    await registry.connect(owner).setRegistrar(registrar.address, true);

    await registry.connect(registrar).registerRecord(animalKey, recordHash);
    const [exists, anchoredHash, registeredAt, registeredBy] =
      await registry.verifyRecord(animalKey);

    assert.equal(exists, true);
    assert.equal(anchoredHash, recordHash);
    assert.ok(registeredAt > 0n);
    assert.equal(registeredBy, registrar.address);
  });

  it("rejects unauthorized wallets and prevents changing an anchored hash", async function () {
    const { registry, registrar, stranger } = await deployRegistry();
    const animalKey = ethers.id("another-animal");
    const originalHash = ethers.sha256(ethers.toUtf8Bytes("original"));
    const alteredHash = ethers.sha256(ethers.toUtf8Bytes("altered"));
    await registry.setRegistrar(registrar.address, true);

    await assert.rejects(
      registry.connect(stranger).registerRecord(animalKey, originalHash),
    );
    await registry.connect(registrar).registerRecord(animalKey, originalHash);
    await assert.rejects(
      registry.connect(registrar).registerRecord(animalKey, alteredHash),
    );
  });

  it("makes an identical retry idempotent and supports revoking registrars", async function () {
    const { registry, owner, registrar } = await deployRegistry();
    const animalKey = ethers.id("retry-animal");
    const recordHash = ethers.sha256(ethers.toUtf8Bytes("same-record"));
    await registry.setRegistrar(registrar.address, true);
    await registry.connect(registrar).registerRecord(animalKey, recordHash);
    await registry.connect(registrar).registerRecord(animalKey, recordHash);
    await registry.setRegistrar(registrar.address, false);

    const [exists, anchoredHash] = await registry.verifyRecord(animalKey);
    assert.equal(exists, true);
    assert.equal(anchoredHash, recordHash);
    await assert.rejects(
      registry.connect(registrar).registerRecord(ethers.id("new-animal"), recordHash),
    );
  });
});
