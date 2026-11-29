// TỰ SINH bởi tools/sync_contract.mjs từ shared/. Không sửa tay — sửa ở shared/ rồi chạy lại.
export const ABI = [
  {
    "type": "event",
    "name": "DeliveryCreated",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "supplier",
        "type": "address",
        "indexed": true
      },
      {
        "name": "receiver",
        "type": "address",
        "indexed": true
      },
      {
        "name": "itemCode",
        "type": "string",
        "indexed": false
      },
      {
        "name": "shippedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "dispatchDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "ReceiptConfirmed",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "receiver",
        "type": "address",
        "indexed": true
      },
      {
        "name": "receivedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "remainingShortage",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "receiptDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "ReplacementProposed",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "supplier",
        "type": "address",
        "indexed": true
      },
      {
        "name": "proposedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "proposalDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "ReplacementAccepted",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "receiver",
        "type": "address",
        "indexed": true
      },
      {
        "name": "proposedQty",
        "type": "uint256",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "ReplacementDispatched",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "supplier",
        "type": "address",
        "indexed": true
      },
      {
        "name": "dispatchedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "dispatchReplacementDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "PartialReplacementReceived",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "receiver",
        "type": "address",
        "indexed": true
      },
      {
        "name": "actualReceivedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "remainingShortage",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "receiptDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "event",
    "name": "DeliveryClosed",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32",
        "indexed": true
      },
      {
        "name": "receiver",
        "type": "address",
        "indexed": true
      },
      {
        "name": "totalReceivedQty",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "round",
        "type": "uint256",
        "indexed": false
      },
      {
        "name": "receiptDocHash",
        "type": "bytes32",
        "indexed": false
      }
    ],
    "anonymous": false
  },
  {
    "type": "function",
    "name": "DOMAIN_SEPARATOR",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "bytes32"
      }
    ]
  },
  {
    "type": "function",
    "name": "computeDomainSeparator",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "chain_id",
        "type": "uint256"
      },
      {
        "name": "verifying_contract",
        "type": "address"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "bytes32"
      }
    ]
  },
  {
    "type": "function",
    "name": "recoverSignerForDomain",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "struct_hash",
        "type": "bytes32"
      },
      {
        "name": "chain_id",
        "type": "uint256"
      },
      {
        "name": "verifying_contract",
        "type": "address"
      },
      {
        "name": "v",
        "type": "uint8"
      },
      {
        "name": "r",
        "type": "bytes32"
      },
      {
        "name": "s",
        "type": "bytes32"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "address"
      }
    ]
  },
  {
    "type": "function",
    "name": "getNonce",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "signer",
        "type": "address"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "uint256"
      }
    ]
  },
  {
    "type": "function",
    "name": "getDelivery",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "tuple",
        "components": [
          {
            "name": "deliveryId",
            "type": "bytes32"
          },
          {
            "name": "supplier",
            "type": "address"
          },
          {
            "name": "receiver",
            "type": "address"
          },
          {
            "name": "itemCode",
            "type": "string"
          },
          {
            "name": "shippedQty",
            "type": "uint256"
          },
          {
            "name": "receivedQty",
            "type": "uint256"
          },
          {
            "name": "proposedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "dispatchedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "confirmedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "remainingShortage",
            "type": "uint256"
          },
          {
            "name": "dispatchDocHash",
            "type": "bytes32"
          },
          {
            "name": "proposalDocHash",
            "type": "bytes32"
          },
          {
            "name": "dispatchReplacementDocHash",
            "type": "bytes32"
          },
          {
            "name": "receiptDocHashes",
            "type": "bytes32[2]"
          },
          {
            "name": "status",
            "type": "uint8"
          }
        ]
      }
    ]
  },
  {
    "type": "function",
    "name": "createDeliveryWithSig",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      },
      {
        "name": "receiver",
        "type": "address"
      },
      {
        "name": "itemCode",
        "type": "string"
      },
      {
        "name": "shippedQty",
        "type": "uint256"
      },
      {
        "name": "docHash",
        "type": "bytes32"
      },
      {
        "name": "nonce",
        "type": "uint256"
      },
      {
        "name": "deadline",
        "type": "uint256"
      },
      {
        "name": "supplier",
        "type": "address"
      },
      {
        "name": "v",
        "type": "uint8"
      },
      {
        "name": "r",
        "type": "bytes32"
      },
      {
        "name": "s",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "confirmReceiptWithSig",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      },
      {
        "name": "receivedQty",
        "type": "uint256"
      },
      {
        "name": "round",
        "type": "uint256"
      },
      {
        "name": "docHash",
        "type": "bytes32"
      },
      {
        "name": "nonce",
        "type": "uint256"
      },
      {
        "name": "deadline",
        "type": "uint256"
      },
      {
        "name": "receiver",
        "type": "address"
      },
      {
        "name": "v",
        "type": "uint8"
      },
      {
        "name": "r",
        "type": "bytes32"
      },
      {
        "name": "s",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "proposeReplacement",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      },
      {
        "name": "proposedQty",
        "type": "uint256"
      },
      {
        "name": "docHash",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "acceptReplacement",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "dispatchReplacementWithSig",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      },
      {
        "name": "dispatchedQty",
        "type": "uint256"
      },
      {
        "name": "round",
        "type": "uint256"
      },
      {
        "name": "docHash",
        "type": "bytes32"
      },
      {
        "name": "nonce",
        "type": "uint256"
      },
      {
        "name": "deadline",
        "type": "uint256"
      },
      {
        "name": "v",
        "type": "uint8"
      },
      {
        "name": "r",
        "type": "bytes32"
      },
      {
        "name": "s",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "confirmReplacementReceiptWithSig",
    "stateMutability": "nonpayable",
    "inputs": [
      {
        "name": "deliveryId",
        "type": "bytes32"
      },
      {
        "name": "actualReceivedQty",
        "type": "uint256"
      },
      {
        "name": "round",
        "type": "uint256"
      },
      {
        "name": "docHash",
        "type": "bytes32"
      },
      {
        "name": "nonce",
        "type": "uint256"
      },
      {
        "name": "deadline",
        "type": "uint256"
      },
      {
        "name": "v",
        "type": "uint8"
      },
      {
        "name": "r",
        "type": "bytes32"
      },
      {
        "name": "s",
        "type": "bytes32"
      }
    ],
    "outputs": []
  },
  {
    "type": "function",
    "name": "STATUS_UNSET",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_CREATED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_RECEIVED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_REPLACEMENT_PROPOSED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_REPLACEMENT_ACCEPTED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_REPLACEMENT_DISPATCHED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_PARTIAL_SHORTAGE",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "STATUS_CLOSED",
    "stateMutability": "view",
    "inputs": [],
    "outputs": [
      {
        "name": "",
        "type": "uint8"
      }
    ]
  },
  {
    "type": "function",
    "name": "deliveries",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "arg0",
        "type": "bytes32"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "tuple",
        "components": [
          {
            "name": "deliveryId",
            "type": "bytes32"
          },
          {
            "name": "supplier",
            "type": "address"
          },
          {
            "name": "receiver",
            "type": "address"
          },
          {
            "name": "itemCode",
            "type": "string"
          },
          {
            "name": "shippedQty",
            "type": "uint256"
          },
          {
            "name": "receivedQty",
            "type": "uint256"
          },
          {
            "name": "proposedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "dispatchedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "confirmedReplacementQty",
            "type": "uint256"
          },
          {
            "name": "remainingShortage",
            "type": "uint256"
          },
          {
            "name": "dispatchDocHash",
            "type": "bytes32"
          },
          {
            "name": "proposalDocHash",
            "type": "bytes32"
          },
          {
            "name": "dispatchReplacementDocHash",
            "type": "bytes32"
          },
          {
            "name": "receiptDocHashes",
            "type": "bytes32[2]"
          },
          {
            "name": "status",
            "type": "uint8"
          }
        ]
      }
    ]
  },
  {
    "type": "function",
    "name": "nonces",
    "stateMutability": "view",
    "inputs": [
      {
        "name": "arg0",
        "type": "address"
      }
    ],
    "outputs": [
      {
        "name": "",
        "type": "uint256"
      }
    ]
  }
];
