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
    "contractAddress": "0xF9336EA26c7B4CDc4083De34C70bb46F37c06375",
    "rpcUrl": null,
    "explorer": "https://sepolia.etherscan.io",
    "deployTxHash": "0x2d207c27312f79de167f9e904803abda66a200fab9c96094ae0976d6709576d6",
    "status": "DEPLOYED"
  }
};
