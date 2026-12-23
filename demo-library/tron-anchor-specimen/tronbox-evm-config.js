// TronBox EVM-mode configuration, used only by
// `tronbox test --evm` in validate.sh, against the local anvil
// instance the script starts on port 8545.
//
// The private key below is anvil's published ephemeral test
// account 0. It is a constant of the anvil tool itself, printed
// by every anvil install on earth; it controls nothing, holds
// nothing, and exists only inside the job's local instance,
// which the script destroys on exit. It is the same account the
// EVM anchor specimen uses unlocked on its local instances. No
// real key material appears in this project.
module.exports = {
  networks: {
    development: {
      host: '127.0.0.1',
      port: 8545,
      network_id: '*',
      fullHost: 'http://127.0.0.1:8545',
      privateKey: 'ac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80'
    }
  },
  compilers: {
    solc: { version: '0.8.24' }
  }
};
