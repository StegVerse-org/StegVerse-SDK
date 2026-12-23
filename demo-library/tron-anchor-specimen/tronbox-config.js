// TronBox configuration for the Tron compile leg.
//
// No key material appears in this project, by the specimen's
// boundary: nothing here signs, deploys, or holds custody of
// anything. The development network entry exists so the TronBox
// configuration is complete; the compile leg never opens a
// connection to it, and no Tron network deployment is performed
// in this specimen (Nile deployment is stage 2, separately
// gated on a faucet-funded deployer).
module.exports = {
  networks: {
    development: {
      feeLimit: 1000000000,
      fullHost: 'http://127.0.0.1:9090',
      network_id: '*'
    }
  },
  compilers: {
    solc: { version: '0.8.24' }
  }
};
