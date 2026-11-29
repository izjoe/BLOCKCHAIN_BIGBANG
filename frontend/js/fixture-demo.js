// TỰ SINH bởi tools/build_demo_fixture.mjs từ scenarios.json (version 3.0.1-level2). Không sửa tay.
export const DEMO_FIXTURE_VERSION = "3.0.1-level2";
export const DEMO_SCENARIOS = {
  "S01": {
    "category": "Complete Delivery",
    "path": "Path A",
    "itemCode": "STEEL-BOLT-M8",
    "deliveryId": "0x1c2c4bccb7d7b5de7ec36ae742640b63881cf197850a2843a8e9eeff5c378e0f",
    "quantities": {
      "shippedQty": 100,
      "receivedQty": 100,
      "initialShortageQty": 0,
      "proposedReplacementQty": 0,
      "dispatchedReplacementQty": 0,
      "confirmedReplacementQty": 0,
      "finalCumulativeReceived": 100,
      "remainingShortageQty": 0
    },
    "expectedOutcome": {
      "finalStatus": "Closed",
      "totalTransactions": 2,
      "isReconciled": true
    },
    "steps": [
      {
        "stepNumber": 1,
        "functionName": "createDeliveryWithSig",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0x1c2c4bccb7d7b5de7ec36ae742640b63881cf197850a2843a8e9eeff5c378e0f",
          "receiver": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
          "itemCode": "STEEL-BOLT-M8",
          "shippedQty": 100,
          "docHash": "0x796ad5b58c268a4713578226b6961dea3cbf9d98cd36acb8cff7edafa5620a1d"
        },
        "expectedStateAfter": "Created",
        "emitsEvent": "DeliveryCreated"
      },
      {
        "stepNumber": 2,
        "functionName": "confirmReceiptWithSig",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0x1c2c4bccb7d7b5de7ec36ae742640b63881cf197850a2843a8e9eeff5c378e0f",
          "receivedQty": 100,
          "docHash": "0xd358a60111db05940925447f859911b2d2b007852c33fb54d7020f2fc23ced56",
          "round": 1
        },
        "expectedStateAfter": "Closed",
        "emitsEvent": "DeliveryClosed"
      }
    ]
  },
  "S11": {
    "category": "Standard Shortage",
    "path": "Path B",
    "itemCode": "STEEL-BOLT-M8",
    "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
    "quantities": {
      "shippedQty": 100,
      "receivedQty": 95,
      "initialShortageQty": 5,
      "proposedReplacementQty": 5,
      "dispatchedReplacementQty": 5,
      "confirmedReplacementQty": 5,
      "finalCumulativeReceived": 100,
      "remainingShortageQty": 0
    },
    "expectedOutcome": {
      "finalStatus": "Closed",
      "totalTransactions": 6,
      "isReconciled": true
    },
    "steps": [
      {
        "stepNumber": 1,
        "functionName": "createDeliveryWithSig",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
          "receiver": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
          "itemCode": "STEEL-BOLT-M8",
          "shippedQty": 100,
          "docHash": "0x17aeb5a781c881cbe6463bd100f98a3b3975c72078e1901e7cbee67f6469a5ec"
        },
        "expectedStateAfter": "Created",
        "emitsEvent": "DeliveryCreated"
      },
      {
        "stepNumber": 2,
        "functionName": "confirmReceiptWithSig",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
          "receivedQty": 95,
          "docHash": "0x4e6bfe2b94b63f281909ac7a67651190bb461f90fbfa3e588bbdc28abd32ef72",
          "round": 1
        },
        "expectedStateAfter": "Received",
        "emitsEvent": "ReceiptConfirmed"
      },
      {
        "stepNumber": 3,
        "functionName": "proposeReplacement",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
          "proposedQty": 5,
          "docHash": "0x45d3e213c03d92fa7e0539af42fe79942d0cae556ce6da0fdd17bad16c2b20de"
        },
        "expectedStateAfter": "ReplacementProposed",
        "emitsEvent": "ReplacementProposed"
      },
      {
        "stepNumber": 4,
        "functionName": "acceptReplacement",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3"
        },
        "expectedStateAfter": "ReplacementAccepted",
        "emitsEvent": "ReplacementAccepted"
      },
      {
        "stepNumber": 5,
        "functionName": "dispatchReplacementWithSig",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
          "dispatchedQty": 5,
          "docHash": "0x29c8135c925fb5189336572f7dabc550314a3815f8dba7f743d8352fda3adeeb",
          "round": 2
        },
        "expectedStateAfter": "ReplacementDispatched",
        "emitsEvent": "ReplacementDispatched"
      },
      {
        "stepNumber": 6,
        "functionName": "confirmReplacementReceiptWithSig",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0x5105cefe17f40b3f22dd62c120b0744d14226a271ca9c5522ed3ef5816eae4f3",
          "actualReceivedQty": 5,
          "docHash": "0xc3804c082ce0ee93276121f01d5a1894ad5ec0f204b1293ede9159d5a9d5c03a",
          "round": 2
        },
        "expectedStateAfter": "Closed",
        "emitsEvent": "DeliveryClosed"
      }
    ]
  },
  "S21": {
    "category": "Partial Replacement Shortage (Unresolved)",
    "path": "Path B-Partial",
    "itemCode": "STEEL-BOLT-M8",
    "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
    "quantities": {
      "shippedQty": 100,
      "receivedQty": 95,
      "initialShortageQty": 5,
      "proposedReplacementQty": 5,
      "dispatchedReplacementQty": 5,
      "confirmedReplacementQty": 3,
      "finalCumulativeReceived": 98,
      "remainingShortageQty": 2
    },
    "expectedOutcome": {
      "finalStatus": "PartialShortage",
      "totalTransactions": 6,
      "isReconciled": false
    },
    "steps": [
      {
        "stepNumber": 1,
        "functionName": "createDeliveryWithSig",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
          "receiver": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
          "itemCode": "STEEL-BOLT-M8",
          "shippedQty": 100,
          "docHash": "0x3ef4f1c8c56a71ab2f4336897a98980e123ee5ddfea49a43b310081e7d1b3af0"
        },
        "expectedStateAfter": "Created",
        "emitsEvent": "DeliveryCreated"
      },
      {
        "stepNumber": 2,
        "functionName": "confirmReceiptWithSig",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
          "receivedQty": 95,
          "docHash": "0x2e9cfa78eb1a0be9cde73a08a27eca22e3de2ee6decaef2289a3d9709475ea6d",
          "round": 1
        },
        "expectedStateAfter": "Received",
        "emitsEvent": "ReceiptConfirmed"
      },
      {
        "stepNumber": 3,
        "functionName": "proposeReplacement",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
          "proposedQty": 5,
          "docHash": "0xa44aca7be471d8b54c7be3dedf0e9bf1350af7983b60467c9e3608eaf25a1083"
        },
        "expectedStateAfter": "ReplacementProposed",
        "emitsEvent": "ReplacementProposed"
      },
      {
        "stepNumber": 4,
        "functionName": "acceptReplacement",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b"
        },
        "expectedStateAfter": "ReplacementAccepted",
        "emitsEvent": "ReplacementAccepted"
      },
      {
        "stepNumber": 5,
        "functionName": "dispatchReplacementWithSig",
        "callerAddress": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
          "dispatchedQty": 5,
          "docHash": "0x1140a6071350a03672cbed3e2b8e880c0081650a9be3c67e55fce77343c8c985",
          "round": 2
        },
        "expectedStateAfter": "ReplacementDispatched",
        "emitsEvent": "ReplacementDispatched"
      },
      {
        "stepNumber": 6,
        "functionName": "confirmReplacementReceiptWithSig",
        "callerAddress": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
        "parameters": {
          "deliveryId": "0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b",
          "actualReceivedQty": 3,
          "docHash": "0x28708a18379f71ea3aaca2e894c23791e22fd73b7d4413cc0fe485bf7ef20643",
          "round": 2
        },
        "expectedStateAfter": "PartialShortage",
        "emitsEvent": "PartialReplacementReceived"
      }
    ]
  }
};
