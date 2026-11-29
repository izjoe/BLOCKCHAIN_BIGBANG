// TỰ SINH bởi tools/sync_contract.mjs từ shared/. Không sửa tay — sửa ở shared/ rồi chạy lại.
export const DEPLOYMENTS = {
  "contractName": "DeliveryReconciliation",
  "eip712Domain": {
    "name": "DeliveryReconciliation",
    "version": "1.0"
  },
  "anvil": {
    "chainId": 31337,
    "contractAddress": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
    "rpcUrl": "http://127.0.0.1:8545",
    "explorer": null,
    "deployTxHash": "0x03b3c44655b2a038fdc6dcb87fd92fd3f9103d5b9509ccbf7fd31de419bb7788",
    "status": "DEPLOYED"
  },
  "sepolia": {
    "chainId": 11155111,
    "contractAddress": "0x036A76Ac3459b423e0069b2985304c350AcfD8d9",
    "rpcUrl": null,
    "explorer": "https://sepolia.etherscan.io",
    "deployTxHash": "2bb70b7d4565c0f626da9b1e7e27c6afdf661e3f65ae49c7feb54961e9d1107e",
    "status": "DEPLOYED"
  }
};
