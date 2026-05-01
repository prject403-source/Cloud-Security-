const LogStorage = artifacts.require("LogStorage");

module.exports = async function (deployer, network, accounts) {
  console.log(`\nDeploying LogStorage to network: ${network}`);
  console.log(`Deploying from account: ${accounts[0]}`);

  await deployer.deploy(LogStorage, { from: accounts[0] });
  const instance = await LogStorage.deployed();

  console.log(`\n✅ LogStorage deployed!`);
  console.log(`   Contract address: ${instance.address}`);
  console.log(`\n⚠️  IMPORTANT: Copy the contract address above and set it in:`);
  console.log(`   backend/cloud_project/settings.py → CONTRACT_ADDRESS = '${instance.address}'`);
};
