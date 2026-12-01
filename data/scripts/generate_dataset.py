#!/usr/bin/env python3
"""Deterministic Level-2 Dataset & Fixture Generator (v3.0.1-level2, seed=20260355).

Generates:
  - scenarios_v1_core.json (20 Core scenarios S01-S20, 80 calls: 20 Path A + 60 Path B)
  - scenarios.json         (21 Level-2 scenarios S01-S21, 86 calls: 80 Core + 6 S21)
  - negative_fixtures.json (17 negative fixtures NEG-01..NEG-12)
  - eip712_schemas.json    (EIP-712 domain, 5 structs, 4 canonical docs, 4 ECDSA vectors)
  - fixture_interface.json (ABI argument & message field ordering)
  - ape_gas_results.template.json

Default output directory is `data/generated/v3.0.1-level2` so the frozen snapshot in
`data/snapshots/v3.0.1-level2` (already verified by Ape & Sepolia) is preserved.
Use `--verify-snapshot` to cross-check deterministic parity with `data/snapshots/v3.0.1-level2`.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from crypto_eip712 import (
    TEST_ACCOUNT_KEYS,
    canonical_json_bytes,
    compute_delivery_id,
    compute_domain_separator,
    compute_eip712_digest,
    hash_canonical_document,
    keccak256_hex,
    sign_digest,
)

DATASET_SEED = 20260355
DATASET_VERSION = "3.0.1-level2"

SUPPLIER_ADDR = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
RECEIVER_ADDR = "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"
UNRELATED_ADDR = "0x90F79bf6EB2c4f870365E785982E1f101E93b906"

SKU_CATALOG = [
    {"sku": "STEEL-BOLT-M8", "desc": "Industrial M8 Steel Fasteners", "unit": "PCS"},
    {"sku": "ALUM-SHEET-2MM", "desc": "2mm Aluminum Sheets", "unit": "SHEET"},
    {"sku": "PCB-MCU-STM32", "desc": "Embedded MCU PCB Boards", "unit": "BOARD"},
    {"sku": "BEARING-608ZZ", "desc": "Precision Miniature Ball Bearings", "unit": "PCS"},
    {"sku": "RUBBER-O-RING-50", "desc": "Nitrile Industrial O-Rings", "unit": "PCS"},
    {"sku": "VALVE-PNEU-24V", "desc": "24V Pneumatic Solenoid Valves", "unit": "UNIT"},
    {"sku": "COPPER-WIRE-AWG14", "desc": "AWG14 Copper Wire Spools", "unit": "SPOOL"},
    {"sku": "SENSOR-TEMP-PT100", "desc": "RTD Industrial Temperature Sensors", "unit": "UNIT"},
    {"sku": "RESISTOR-10K-0805", "desc": "SMD 10k Resistor Reels", "unit": "REEL"},
    {"sku": "CAPACITOR-100UF", "desc": "Electrolytic Radial Capacitors", "unit": "PCS"},
]
SKU_UNIT = {entry["sku"]: entry["unit"] for entry in SKU_CATALOG}


def _doc_hash(doc_type: str, scenario_id: str, item_code: str, qty: int, round_num: int) -> str:
    payload = {
        "documentType": doc_type,
        "scenarioId": scenario_id,
        "itemCode": item_code,
        "quantity": qty,
        "round": round_num,
        "unit": SKU_UNIT.get(item_code, "PCS"),
    }
    return hash_canonical_document(payload)


def _generate_core_specs() -> list[dict[str, Any]]:
    """Generate the 20 Core S01-S20 scenario definitions using fixed seed 20260355."""
    rng = random.Random(DATASET_SEED)
    sku_codes = [item["sku"] for item in SKU_CATALOG]
    specs: list[dict[str, Any]] = []

    # 1. Complete Delivery (S01-S10, Path A = 10 cases, 2 calls each)
    specs.append(
        {
            "scenarioId": "S01",
            "category": "Complete Delivery",
            "path": "Path A",
            "itemCode": "STEEL-BOLT-M8",
            "shippedQty": 100,
            "receivedQty": 100,
            "demoTag": "DEMO_PATH_A",
            "context": "Baseline Complete batch (100/100). Demo Path A.",
        }
    )
    remaining_skus = sku_codes[1:]
    rng.shuffle(remaining_skus)
    path_a_qtys = rng.sample([120, 150, 200, 250, 300, 400, 500, 800, 1000], 9)
    for idx, (sku, qty) in enumerate(zip(remaining_skus, path_a_qtys), start=2):
        specs.append(
            {
                "scenarioId": f"S{idx:02d}",
                "category": "Complete Delivery",
                "path": "Path A",
                "itemCode": sku,
                "shippedQty": qty,
                "receivedQty": qty,
                "demoTag": None,
                "context": f"Complete delivery ({qty}/{qty}) closed in 2 transactions.",
            }
        )

    # 2. Standard Shortage (S11-S16, Path B = 6 cases, 6 calls each)
    specs.append(
        {
            "scenarioId": "S11",
            "category": "Standard Shortage",
            "path": "Path B",
            "itemCode": "STEEL-BOLT-M8",
            "shippedQty": 100,
            "receivedQty": 95,
            "demoTag": "DEMO_PATH_B",
            "context": "Canonical Path B batch (100 shipped, 95 received, 5 replaced -> Closed). Demo Path B.",
        }
    )
    std_skus = rng.sample(sku_codes[1:], 5)
    std_qtys = [150, 200, 250, 300, 500]
    std_rates = [0.05, 0.08, 0.10, 0.12, 0.16]
    rng.shuffle(std_rates)
    for idx, (sku, qty, rate) in enumerate(zip(std_skus, std_qtys, std_rates), start=12):
        shortage = round(qty * rate)
        received = qty - shortage
        specs.append(
            {
                "scenarioId": f"S{idx:02d}",
                "category": "Standard Shortage",
                "path": "Path B",
                "itemCode": sku,
                "shippedQty": qty,
                "receivedQty": received,
                "demoTag": None,
                "context": f"Standard shortage ({qty} shipped, {received} R1, {shortage} replaced -> Closed).",
            }
        )

    # 3. Severe Shortage - Zero Receipt (S17-S18, Path B = 2 cases)
    sev_skus = rng.sample(["PCB-MCU-STM32", "VALVE-PNEU-24V", "SENSOR-TEMP-PT100"], 2)
    sev_qtys = rng.sample([50, 80, 100, 120], 2)
    for idx, (sku, qty) in enumerate(zip(sev_skus, sev_qtys), start=17):
        specs.append(
            {
                "scenarioId": f"S{idx:02d}",
                "category": "Severe Shortage (Zero Receipt)",
                "path": "Path B",
                "itemCode": sku,
                "shippedQty": qty,
                "receivedQty": 0,
                "demoTag": None,
                "context": f"Zero initial intake ({qty} shipped, 0 R1, {qty} replaced -> Closed).",
            }
        )

    # 4. Marginal Shortage - Short 1 (S19-S20, Path B = 2 cases)
    marg_skus = rng.sample(["STEEL-BOLT-M8", "RESISTOR-10K-0805", "CAPACITOR-100UF"], 2)
    for idx, (sku, qty) in enumerate(zip(marg_skus, [100, 500]), start=19):
        specs.append(
            {
                "scenarioId": f"S{idx:02d}",
                "category": "Marginal Shortage (Short 1)",
                "path": "Path B",
                "itemCode": sku,
                "shippedQty": qty,
                "receivedQty": qty - 1,
                "demoTag": None,
                "context": f"Single-unit shortage ({qty} shipped, {qty - 1} R1, 1 replaced -> Closed).",
            }
        )

    return specs


def _build_scenario_record(spec: dict[str, Any], batch_num: int) -> dict[str, Any]:
    sc_id = spec["scenarioId"]
    item_code = spec["itemCode"]
    shipped = spec["shippedQty"]
    received = spec["receivedQty"]
    shortage = shipped - received
    is_partial = sc_id == "S21"

    delivery_id = compute_delivery_id(sc_id, item_code, batch_num)
    dispatch_hash = _doc_hash("GoodsDispatchNote", sc_id, item_code, shipped, 1)
    receipt1_hash = _doc_hash("WarehouseIntakeReport", sc_id, item_code, received, 1)

    steps: list[dict[str, Any]] = [
        {
            "stepNumber": 1,
            "action": "Dispatch Initial Cargo (Round 1)",
            "functionName": "createDeliveryWithSig",
            "callerRole": "Supplier",
            "callerAddress": SUPPLIER_ADDR,
            "parameters": {
                "deliveryId": delivery_id,
                "receiver": RECEIVER_ADDR,
                "itemCode": item_code,
                "shippedQty": shipped,
                "docHash": dispatch_hash,
            },
            "expectedStateAfter": "Created",
            "emitsEvent": "DeliveryCreated",
            "signing": {
                "primaryType": "DeliveryDispatch",
                "mode": "signAtRuntime",
                "expectedSignerRole": "supplier",
                "expectedSignerAddress": SUPPLIER_ADDR,
            },
        }
    ]

    if shortage == 0:
        steps.append(
            {
                "stepNumber": 2,
                "action": "Dock Inspection & Full Receipt Confirmation (Round 1)",
                "functionName": "confirmReceiptWithSig",
                "callerRole": "Receiver",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {
                    "deliveryId": delivery_id,
                    "receivedQty": received,
                    "docHash": receipt1_hash,
                    "round": 1,
                },
                "expectedStateAfter": "Closed",
                "emitsEvent": "DeliveryClosed",
                "signing": {
                    "primaryType": "ReceivingReport",
                    "mode": "signAtRuntime",
                    "expectedSignerRole": "receiver",
                    "expectedSignerAddress": RECEIVER_ADDR,
                },
            }
        )
        return {
            "scenarioId": sc_id,
            "scopeTier": "Core_M2",
            "category": spec["category"],
            "path": "Path A",
            "itemCode": item_code,
            "deliveryId": delivery_id,
            "hashAlgorithm": "Keccak-256",
            "roundConvention": "1-based (1=Initial, 2=Replacement)",
            "demoTag": spec["demoTag"],
            "participants": {"supplier": SUPPLIER_ADDR, "receiver": RECEIVER_ADDR},
            "quantities": {
                "shippedQty": shipped,
                "receivedQty": received,
                "initialShortageQty": 0,
                "proposedReplacementQty": 0,
                "dispatchedReplacementQty": 0,
                "confirmedReplacementQty": 0,
                "finalCumulativeReceived": shipped,
                "remainingShortageQty": 0,
            },
            "roundReceipts": [{"round": 1, "type": "initial", "receivedQty": received, "docHash": receipt1_hash}],
            "rounds": 1,
            "callCount": 2,
            "expectedOutcome": {"finalStatus": "Closed", "totalTransactions": 2, "isReconciled": True},
            "executionSteps": steps,
            "operationalContext": spec["context"],
        }

    # Path B (or Boundary S21) - 6 transactions
    confirmed_repl = spec.get("confirmedReplacementQty", shortage)
    remaining = shipped - (received + confirmed_repl)
    proposal_hash = _doc_hash("ReplenishmentProposal", sc_id, item_code, shortage, 2)
    repl_dispatch_hash = _doc_hash("ReplacementDispatchNote", sc_id, item_code, shortage, 2)
    receipt2_hash = _doc_hash("ReplacementIntakeReport", sc_id, item_code, confirmed_repl, 2)

    final_status = "PartialShortage" if is_partial else "Closed"
    final_event = "PartialReplacementReceived" if is_partial else "DeliveryClosed"

    steps.extend(
        [
            {
                "stepNumber": 2,
                "action": "Dock Inspection & Shortage Declaration (Round 1)",
                "functionName": "confirmReceiptWithSig",
                "callerRole": "Receiver",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {
                    "deliveryId": delivery_id,
                    "receivedQty": received,
                    "docHash": receipt1_hash,
                    "round": 1,
                },
                "expectedStateAfter": "Received",
                "emitsEvent": "ReceiptConfirmed",
                "signing": {
                    "primaryType": "ReceivingReport",
                    "mode": "signAtRuntime",
                    "expectedSignerRole": "receiver",
                    "expectedSignerAddress": RECEIVER_ADDR,
                },
            },
            {
                "stepNumber": 3,
                "action": f"Propose Replacement ({shortage} units)",
                "functionName": "proposeReplacement",
                "callerRole": "Supplier",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": delivery_id, "proposedQty": shortage, "docHash": proposal_hash},
                "expectedStateAfter": "ReplacementProposed",
                "emitsEvent": "ReplacementProposed",
            },
            {
                "stepNumber": 4,
                "action": "Accept Replacement Schedule",
                "functionName": "acceptReplacement",
                "callerRole": "Receiver",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": delivery_id},
                "expectedStateAfter": "ReplacementAccepted",
                "emitsEvent": "ReplacementAccepted",
            },
            {
                "stepNumber": 5,
                "action": f"Sign & Record Replacement Dispatch ({shortage} units, Round 2)",
                "functionName": "dispatchReplacementWithSig",
                "callerRole": "Supplier",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {
                    "deliveryId": delivery_id,
                    "dispatchedQty": shortage,
                    "docHash": repl_dispatch_hash,
                    "round": 2,
                },
                "expectedStateAfter": "ReplacementDispatched",
                "emitsEvent": "ReplacementDispatched",
                "signing": {
                    "primaryType": "ReplacementDispatch",
                    "mode": "signAtRuntime",
                    "expectedSignerRole": "supplier",
                    "expectedSignerAddress": SUPPLIER_ADDR,
                },
            },
            {
                "stepNumber": 6,
                "action": f"Confirm Replacement Intake ({confirmed_repl} actual units, Round 2)",
                "functionName": "confirmReplacementReceiptWithSig",
                "callerRole": "Receiver",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {
                    "deliveryId": delivery_id,
                    "actualReceivedQty": confirmed_repl,
                    "docHash": receipt2_hash,
                    "round": 2,
                },
                "expectedStateAfter": final_status,
                "emitsEvent": final_event,
                "signing": {
                    "primaryType": "ReplacementReceipt",
                    "mode": "signAtRuntime",
                    "expectedSignerRole": "receiver",
                    "expectedSignerAddress": RECEIVER_ADDR,
                },
            },
        ]
    )

    return {
        "scenarioId": sc_id,
        "scopeTier": spec.get("scopeTier", "Core_M2"),
        "category": spec["category"],
        "path": spec["path"],
        "itemCode": item_code,
        "deliveryId": delivery_id,
        "hashAlgorithm": "Keccak-256",
        "roundConvention": "1-based (1=Initial, 2=Replacement)",
        "demoTag": spec["demoTag"],
        "participants": {"supplier": SUPPLIER_ADDR, "receiver": RECEIVER_ADDR},
        "quantities": {
            "shippedQty": shipped,
            "receivedQty": received,
            "initialShortageQty": shortage,
            "proposedReplacementQty": shortage,
            "dispatchedReplacementQty": shortage,
            "confirmedReplacementQty": confirmed_repl,
            "finalCumulativeReceived": received + confirmed_repl,
            "remainingShortageQty": remaining,
        },
        "roundReceipts": [
            {"round": 1, "type": "initial", "receivedQty": received, "docHash": receipt1_hash},
            {
                "round": 2,
                "type": "replacement",
                "proposedQty": shortage,
                "dispatchedQty": shortage,
                "actualReceivedQty": confirmed_repl,
                "dispatchDocHash": repl_dispatch_hash,
                "receiptDocHash": receipt2_hash,
            },
        ],
        "rounds": 2,
        "callCount": 6,
        "expectedOutcome": {
            "finalStatus": final_status,
            "totalTransactions": 6,
            "isReconciled": remaining == 0,
        },
        "executionSteps": steps,
        "operationalContext": spec["context"],
    }


def _build_eip712_schemas() -> dict[str, Any]:
    domain = {
        "name": "DeliveryReconciliation",
        "version": "1.0",
        "chainId": 31337,
        "verifyingContract": "0x5FbDB2315678afecb367f032d93F642f64180aa3",
    }
    types = {
        "EIP712Domain": [
            {"name": "name", "type": "string"},
            {"name": "version", "type": "string"},
            {"name": "chainId", "type": "uint256"},
            {"name": "verifyingContract", "type": "address"},
        ],
        "DeliveryDispatch": [
            {"name": "deliveryId", "type": "bytes32"},
            {"name": "receiver", "type": "address"},
            {"name": "itemCode", "type": "string"},
            {"name": "shippedQty", "type": "uint256"},
            {"name": "docHash", "type": "bytes32"},
            {"name": "nonce", "type": "uint256"},
            {"name": "deadline", "type": "uint256"},
        ],
        "ReceivingReport": [
            {"name": "deliveryId", "type": "bytes32"},
            {"name": "receivedQty", "type": "uint256"},
            {"name": "round", "type": "uint256"},
            {"name": "docHash", "type": "bytes32"},
            {"name": "nonce", "type": "uint256"},
            {"name": "deadline", "type": "uint256"},
        ],
        "ReplacementProposal": [
            {"name": "deliveryId", "type": "bytes32"},
            {"name": "proposedQty", "type": "uint256"},
            {"name": "round", "type": "uint256"},
            {"name": "docHash", "type": "bytes32"},
            {"name": "nonce", "type": "uint256"},
            {"name": "deadline", "type": "uint256"},
        ],
        "ReplacementDispatch": [
            {"name": "deliveryId", "type": "bytes32"},
            {"name": "dispatchedQty", "type": "uint256"},
            {"name": "round", "type": "uint256"},
            {"name": "docHash", "type": "bytes32"},
            {"name": "nonce", "type": "uint256"},
            {"name": "deadline", "type": "uint256"},
        ],
        "ReplacementReceipt": [
            {"name": "deliveryId", "type": "bytes32"},
            {"name": "actualReceivedQty", "type": "uint256"},
            {"name": "round", "type": "uint256"},
            {"name": "docHash", "type": "bytes32"},
            {"name": "nonce", "type": "uint256"},
            {"name": "deadline", "type": "uint256"},
        ],
    }

    s21_id = compute_delivery_id("S21", "STEEL-BOLT-M8", 21)
    sample_docs_raw = {
        "goodsDispatchNoteRound1": (
            {
                "documentType": "GoodsDispatchNote",
                "documentNumber": "GDN-2026-S21",
                "round": 1,
                "poReference": "PO-UIT-2026-021",
                "supplierAddress": SUPPLIER_ADDR,
                "receiverAddress": RECEIVER_ADDR,
                "itemCode": "STEEL-BOLT-M8",
                "shippedQty": 100,
                "unit": "PCS",
            },
            "deliveries[deliveryId].dispatchDocHash",
        ),
        "warehouseIntakeReportRound1": (
            {
                "documentType": "WarehouseIntakeReport",
                "documentNumber": "WIR-2026-S21-R1",
                "linkedDeliveryId": s21_id,
                "round": 1,
                "warehouseCode": "WH-MFG-02",
                "declaredShippedQty": 100,
                "actualReceivedQty": 95,
                "shortageQty": 5,
            },
            "deliveries[deliveryId].receiptDocHashes[0]",
        ),
        "replacementDispatchNoteRound2": (
            {
                "documentType": "ReplacementDispatchNote",
                "documentNumber": "RDN-2026-S21-R2",
                "linkedDeliveryId": s21_id,
                "round": 2,
                "supplierAddress": SUPPLIER_ADDR,
                "itemCode": "STEEL-BOLT-M8",
                "dispatchedQty": 5,
                "unit": "PCS",
            },
            "deliveries[deliveryId].dispatchReplacementDocHash",
        ),
        "replacementIntakeReportRound2": (
            {
                "documentType": "ReplacementIntakeReport",
                "documentNumber": "WIR-2026-S21-R2",
                "linkedDeliveryId": s21_id,
                "round": 2,
                "warehouseCode": "WH-MFG-02",
                "dispatchedReplacementQty": 5,
                "actualReplacementReceivedQty": 3,
                "remainingOpenShortageQty": 2,
            },
            "deliveries[deliveryId].receiptDocHashes[1]",
        ),
    }

    sample_docs: dict[str, Any] = {}
    for key, (doc, on_chain_field) in sample_docs_raw.items():
        cbytes = canonical_json_bytes(doc)
        sample_docs[key] = {
            "document": doc,
            "canonicalJsonString": cbytes.decode("utf-8"),
            "canonicalJsonBytesHex": "0x" + cbytes.hex(),
            "docHash": keccak256_hex(cbytes),
            "onChainComparisonField": on_chain_field,
        }

    vector_specs = [
        (
            "supplierDispatchVectorRound1",
            "DeliveryDispatch",
            SUPPLIER_ADDR,
            {
                "deliveryId": s21_id,
                "receiver": RECEIVER_ADDR,
                "itemCode": "STEEL-BOLT-M8",
                "shippedQty": 100,
                "docHash": sample_docs["goodsDispatchNoteRound1"]["docHash"],
                "nonce": 0,
                "deadline": 1893456000,
            },
        ),
        (
            "receiverIntakeVectorRound1",
            "ReceivingReport",
            RECEIVER_ADDR,
            {
                "deliveryId": s21_id,
                "receivedQty": 95,
                "round": 1,
                "docHash": sample_docs["warehouseIntakeReportRound1"]["docHash"],
                "nonce": 0,
                "deadline": 1893456000,
            },
        ),
        (
            "supplierReplacementDispatchVectorRound2",
            "ReplacementDispatch",
            SUPPLIER_ADDR,
            {
                "deliveryId": s21_id,
                "dispatchedQty": 5,
                "round": 2,
                "docHash": sample_docs["replacementDispatchNoteRound2"]["docHash"],
                "nonce": 0,
                "deadline": 1893456000,
            },
        ),
        (
            "receiverReplacementIntakeVectorRound2",
            "ReplacementReceipt",
            RECEIVER_ADDR,
            {
                "deliveryId": s21_id,
                "actualReceivedQty": 3,
                "round": 2,
                "docHash": sample_docs["replacementIntakeReportRound2"]["docHash"],
                "nonce": 0,
                "deadline": 1893456000,
            },
        ),
    ]

    signed_vectors: dict[str, Any] = {}
    for name, ptype, signer, msg in vector_specs:
        _, s_hash, digest = compute_eip712_digest(domain, types, ptype, msg)
        sig = sign_digest(digest, TEST_ACCOUNT_KEYS[signer.lower()])
        signed_vectors[name] = {
            "primaryType": ptype,
            "signer": signer,
            "message": msg,
            "structHash": "0x" + s_hash.hex(),
            "eip712Digest": "0x" + digest.hex(),
            "signature": sig,
        }

    dom_sep = "0x" + compute_domain_separator(domain, types).hex()
    return {
        "project": "IS355 - Blockchain Delivery Reconciliation",
        "group": "Group 04 - BIGBANG",
        "ownerTask": "Task Dataset, Fixture & Đặc tả dữ liệu",
        "specification": "Unified EIP-712 Schema, Canonical Document Bytes & Hash Rules v3.0.1",
        "hashRules": {
            "deliveryIdRule": 'keccak256(utf8("BIGBANG-IS355-DELIVERY-{scenarioId}-{itemCode}-{batchNum:04d}")) -> bytes32',
            "canonicalJsonRule": 'utf8(json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False))',
            "documentHashRule": "keccak256(canonicalJsonBytes) -> bytes32",
            "eip712DigestRule": "keccak256(0x1901 || domainSeparator || hashStruct(message))",
            "domainSeparator": dom_sep,
        },
        "domain": domain,
        "types": types,
        "sampleCommercialDocuments": sample_docs,
        "signedTestVectors": signed_vectors,
        "fixtureInterface": "fixture_interface.json",
        "vectorUsage": "Fixed sample domain only. Runtime fixtures sign against the active deployment and its current nonce.",
    }


def _build_fixture_interface() -> dict[str, Any]:
    return {
        "version": DATASET_VERSION,
        "abiStatus": "Verified against DeliveryReconciliation.vy",
        "unsignedMethods": {
            "proposeReplacement": ["deliveryId", "proposedQty", "docHash"],
            "acceptReplacement": ["deliveryId"],
        },
        "signedMethods": {
            "createDeliveryWithSig": {
                "primaryType": "DeliveryDispatch",
                "round": None,
                "abiArgumentOrder": [
                    "deliveryId",
                    "receiver",
                    "itemCode",
                    "shippedQty",
                    "docHash",
                    "nonce",
                    "deadline",
                    "supplier",
                    "v",
                    "r",
                    "s",
                ],
                "messageFieldOrder": ["deliveryId", "receiver", "itemCode", "shippedQty", "docHash", "nonce", "deadline"],
            },
            "confirmReceiptWithSig": {
                "primaryType": "ReceivingReport",
                "round": 1,
                "abiArgumentOrder": [
                    "deliveryId",
                    "receivedQty",
                    "round",
                    "docHash",
                    "nonce",
                    "deadline",
                    "receiver",
                    "v",
                    "r",
                    "s",
                ],
                "messageFieldOrder": ["deliveryId", "receivedQty", "round", "docHash", "nonce", "deadline"],
            },
            "dispatchReplacementWithSig": {
                "primaryType": "ReplacementDispatch",
                "round": 2,
                "abiArgumentOrder": [
                    "deliveryId",
                    "dispatchedQty",
                    "round",
                    "docHash",
                    "nonce",
                    "deadline",
                    "v",
                    "r",
                    "s",
                ],
                "messageFieldOrder": ["deliveryId", "dispatchedQty", "round", "docHash", "nonce", "deadline"],
            },
            "confirmReplacementReceiptWithSig": {
                "primaryType": "ReplacementReceipt",
                "round": 2,
                "abiArgumentOrder": [
                    "deliveryId",
                    "actualReceivedQty",
                    "round",
                    "docHash",
                    "nonce",
                    "deadline",
                    "v",
                    "r",
                    "s",
                ],
                "messageFieldOrder": ["deliveryId", "actualReceivedQty", "round", "docHash", "nonce", "deadline"],
            },
        },
        "domainPolicy": "Use deployment chainId and verifyingContract, with name and version from eip712_schemas.json.",
        "rolePolicy": "The assigned supplier or receiver is both caller and signer.",
        "noncePolicy": "Read getNonce(expectedSigner) just before signing. Consume the nonce only on a successful signed call.",
        "deadlinePolicy": "Use current block timestamp plus 3600 seconds for valid calls and minus 1 second for expiration fixtures.",
    }


def _build_negative_fixtures(scenarios_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    s01 = scenarios_by_id["S01"]
    s11 = scenarios_by_id["S11"]
    s21 = scenarios_by_id["S21"]

    s01_id = s01["deliveryId"]
    s01_dispatch_hash = s01["executionSteps"][0]["parameters"]["docHash"]
    s11_id = s11["deliveryId"]
    s11_r1_hash = s11["executionSteps"][1]["parameters"]["docHash"]
    s11_disp_hash = s11["executionSteps"][4]["parameters"]["docHash"]
    s21_id = s21["deliveryId"]
    s21_prop_hash = s21["executionSteps"][2]["parameters"]["docHash"]

    def _neg_id(tag: str) -> str:
        return keccak256_hex(f"BIGBANG-IS355-NEGATIVE-{tag}".encode("utf-8"))

    fixtures = [
        {
            "fixtureId": "NEG-01",
            "name": "Duplicate Delivery ID",
            "setupSteps": [s01["executionSteps"][0]],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": dict(s01["executionSteps"][0]["parameters"]),
                "signing": dict(s01["executionSteps"][0]["signing"]),
            },
            "initialState": "Created (S01 already registered)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_DUPLICATE_ID",
            "expectedRevertReason": "Delivery ID already exists",
            "expectedPostState": {"status": "Created", "shippedQty": 100, "receivedQty": 0, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-02",
            "name": "Zero Shipped Quantity",
            "setupSteps": [],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {
                    "deliveryId": _neg_id("NEG-02"),
                    "receiver": RECEIVER_ADDR,
                    "itemCode": "STEEL-BOLT-M8",
                    "shippedQty": 0,
                    "docHash": s01_dispatch_hash,
                },
                "signing": {"primaryType": "DeliveryDispatch", "mode": "signAtRuntime", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR},
            },
            "initialState": "Unset",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_ZERO_SHIPMENT",
            "expectedRevertReason": "shippedQty must be greater than zero",
            "expectedPostState": {"status": "Unset"},
        },
        {
            "fixtureId": "NEG-03A",
            "name": "Overdelivery on Initial Intake (receivedQty > shippedQty)",
            "setupSteps": [s01["executionSteps"][0]],
            "attackStep": {
                "functionName": "confirmReceiptWithSig",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": s01_id, "receivedQty": 120, "docHash": s11_r1_hash, "round": 1},
                "signing": {"primaryType": "ReceivingReport", "mode": "signAtRuntime", "expectedSignerRole": "receiver", "expectedSignerAddress": RECEIVER_ADDR},
            },
            "initialState": "Created (shippedQty = 100)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_OVERDELIVERY",
            "expectedRevertReason": "receivedQty cannot exceed shippedQty",
            "expectedPostState": {"status": "Created", "shippedQty": 100, "receivedQty": 0, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-03B",
            "name": "Overdelivery on Replacement Intake (actualReceivedQty > dispatchedReplacementQty)",
            "setupSteps": s11["executionSteps"][:5],
            "attackStep": {
                "functionName": "confirmReplacementReceiptWithSig",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": s11_id, "actualReceivedQty": 6, "docHash": s11_r1_hash, "round": 2},
                "signing": {"primaryType": "ReplacementReceipt", "mode": "signAtRuntime", "expectedSignerRole": "receiver", "expectedSignerAddress": RECEIVER_ADDR},
            },
            "initialState": "ReplacementDispatched (proposed=5, dispatched=5)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_OVERDELIVERY",
            "expectedRevertReason": "actualReceivedQty exceeds dispatchedReplacementQty",
            "expectedPostState": {"status": "ReplacementDispatched", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 5, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-04A",
            "name": "Unauthorized Third Party Caller on confirmReceipt",
            "setupSteps": [s01["executionSteps"][0]],
            "attackStep": {
                "functionName": "confirmReceiptWithSig",
                "callerAddress": UNRELATED_ADDR,
                "parameters": {"deliveryId": s01_id, "receivedQty": 100, "docHash": s11_r1_hash, "round": 1},
                "signing": {"primaryType": "ReceivingReport", "mode": "wrongCaller", "expectedSignerRole": "receiver", "expectedSignerAddress": RECEIVER_ADDR, "signerRole": "receiver"},
            },
            "initialState": "Created",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_UNAUTHORIZED_CALLER",
            "expectedRevertReason": "Caller is not designated receiver",
            "expectedPostState": {"status": "Created", "shippedQty": 100, "receivedQty": 0, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-04B",
            "name": "Cross-Role Call (Supplier attempts confirmReceipt)",
            "setupSteps": [s01["executionSteps"][0]],
            "attackStep": {
                "functionName": "confirmReceiptWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": s01_id, "receivedQty": 100, "docHash": s11_r1_hash, "round": 1},
                "signing": {"primaryType": "ReceivingReport", "mode": "wrongCaller", "expectedSignerRole": "receiver", "expectedSignerAddress": RECEIVER_ADDR, "signerRole": "receiver"},
            },
            "initialState": "Created",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_UNAUTHORIZED_CALLER",
            "expectedRevertReason": "Caller is not designated receiver",
            "expectedPostState": {"status": "Created", "shippedQty": 100, "receivedQty": 0, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-04C",
            "name": "Wrong Role Calls Replacement Dispatch (Receiver attempts dispatchReplacement)",
            "setupSteps": s11["executionSteps"][:4],
            "attackStep": {
                "functionName": "dispatchReplacementWithSig",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": s11_id, "dispatchedQty": 5, "docHash": s11_disp_hash, "round": 2},
                "signing": {"primaryType": "ReplacementDispatch", "mode": "wrongCaller", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR, "signerRole": "supplier"},
            },
            "initialState": "ReplacementAccepted",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_UNAUTHORIZED_CALLER",
            "expectedRevertReason": "Caller is not designated supplier",
            "expectedPostState": {"status": "ReplacementAccepted", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-05A",
            "name": "Invalid State Order (acceptReplacement before proposeReplacement)",
            "setupSteps": s11["executionSteps"][:2],
            "attackStep": {
                "functionName": "acceptReplacement",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": s11_id},
            },
            "initialState": "Received",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_INVALID_STATE_ORDER",
            "expectedRevertReason": "Invalid state, expected ReplacementProposed",
            "expectedPostState": {"status": "Received", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-05B",
            "name": "Confirm Replacement Receipt Before Replacement Dispatch",
            "setupSteps": s11["executionSteps"][:4],
            "attackStep": {
                "functionName": "confirmReplacementReceiptWithSig",
                "callerAddress": RECEIVER_ADDR,
                "parameters": {"deliveryId": s11_id, "actualReceivedQty": 5, "docHash": s11_r1_hash, "round": 2},
                "signing": {"primaryType": "ReplacementReceipt", "mode": "signAtRuntime", "expectedSignerRole": "receiver", "expectedSignerAddress": RECEIVER_ADDR},
            },
            "initialState": "ReplacementAccepted",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_INVALID_STATE_ORDER",
            "expectedRevertReason": "Invalid state, expected ReplacementDispatched",
            "expectedPostState": {"status": "ReplacementAccepted", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-06",
            "name": "Modify Closed Delivery Record",
            "setupSteps": s01["executionSteps"],
            "attackStep": {
                "functionName": "proposeReplacement",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": s01_id, "proposedQty": 10, "docHash": s01_dispatch_hash},
            },
            "initialState": "Closed",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_MUTATION_ON_CLOSED",
            "expectedRevertReason": "Cannot modify a closed delivery record",
            "expectedPostState": {"status": "Closed", "shippedQty": 100, "receivedQty": 100, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-07A",
            "name": "Forged EIP-712 Signature on Initial Dispatch",
            "setupSteps": [],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": _neg_id("NEG-07A"), "receiver": RECEIVER_ADDR, "itemCode": "STEEL-BOLT-M8", "shippedQty": 100, "docHash": s01_dispatch_hash},
                "signing": {"primaryType": "DeliveryDispatch", "mode": "wrongSigner", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR, "signerRole": "unrelatedTestAccount"},
            },
            "initialState": "Unset",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_INVALID_SIGNATURE",
            "expectedRevertReason": "ecrecover recovered wrong signer",
            "expectedPostState": {"status": "Unset"},
        },
        {
            "fixtureId": "NEG-07B",
            "name": "Forged EIP-712 Signature on Replacement Dispatch (Wrong Signer)",
            "setupSteps": s11["executionSteps"][:4],
            "attackStep": {
                "functionName": "dispatchReplacementWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": s11_id, "dispatchedQty": 5, "docHash": s11_disp_hash, "round": 2},
                "signing": {"primaryType": "ReplacementDispatch", "mode": "wrongSigner", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR, "signerRole": "unrelatedTestAccount"},
            },
            "initialState": "ReplacementAccepted",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_INVALID_SIGNATURE",
            "expectedRevertReason": "ecrecover recovered wrong signer",
            "expectedPostState": {"status": "ReplacementAccepted", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-08",
            "name": "Tampered Payload Post-Signing (Quantity modified 100 -> 50)",
            "setupSteps": [],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": _neg_id("NEG-08"), "receiver": RECEIVER_ADDR, "itemCode": "STEEL-BOLT-M8", "shippedQty": 50, "docHash": s01_dispatch_hash},
                "signing": {"primaryType": "DeliveryDispatch", "mode": "tamperAfterSigning", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR, "signValueOverrides": {"shippedQty": 100}},
            },
            "initialState": "Unset",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_INVALID_SIGNATURE",
            "expectedRevertReason": "ecrecover recovered wrong signer",
            "expectedPostState": {"status": "Unset"},
        },
        {
            "fixtureId": "NEG-09",
            "name": "EIP-712 Signature Replay Attack (Consumed Nonce = 0)",
            "setupSteps": [
                {
                    "stepNumber": 1,
                    "functionName": "createDeliveryWithSig",
                    "callerRole": "Supplier",
                    "callerAddress": SUPPLIER_ADDR,
                    "parameters": {"deliveryId": _neg_id("NEG-09"), "receiver": RECEIVER_ADDR, "itemCode": "STEEL-BOLT-M8", "shippedQty": 100, "docHash": s01_dispatch_hash},
                    "signing": {"primaryType": "DeliveryDispatch", "mode": "signAtRuntime", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR},
                }
            ],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": _neg_id("NEG-09"), "receiver": RECEIVER_ADDR, "itemCode": "STEEL-BOLT-M8", "shippedQty": 100, "docHash": s01_dispatch_hash},
                "signing": {"primaryType": "DeliveryDispatch", "mode": "reuseSetupSignature", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR, "reuseSetupStepIndex": 0},
            },
            "initialState": "Created (nonce = 1)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_SIGNATURE_REPLAY",
            "expectedRevertReason": "Nonce mismatch",
            "expectedPostState": {"status": "Created", "shippedQty": 100, "receivedQty": 0, "proposedReplacementQty": 0, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
        {
            "fixtureId": "NEG-10",
            "name": "Expired EIP-712 Deadline",
            "setupSteps": [],
            "attackStep": {
                "functionName": "createDeliveryWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": _neg_id("NEG-10"), "receiver": RECEIVER_ADDR, "itemCode": "STEEL-BOLT-M8", "shippedQty": 100, "docHash": s01_dispatch_hash},
                "signing": {"primaryType": "DeliveryDispatch", "mode": "expiredDeadline", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR},
            },
            "initialState": "Unset",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_DEADLINE_EXPIRED",
            "expectedRevertReason": "EIP-712 signature deadline has expired",
            "expectedPostState": {"status": "Unset"},
        },
        {
            "fixtureId": "NEG-11",
            "name": "Second Replacement Round Rejected (Level-2 Single-Replacement Policy)",
            "setupSteps": s21["executionSteps"],
            "attackStep": {
                "functionName": "proposeReplacement",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": s21_id, "proposedQty": 2, "docHash": s21_prop_hash},
            },
            "initialState": "PartialShortage (S21)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_SECOND_REPLACEMENT_NOT_ALLOWED",
            "expectedRevertReason": "Second replacement round is not permitted under single-replacement policy",
            "expectedPostState": {"status": "PartialShortage", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 5, "confirmedReplacementQty": 3},
        },
        {
            "fixtureId": "NEG-12",
            "name": "Dispatched Replacement Qty Differs From Accepted Proposal (4 != 5)",
            "setupSteps": s11["executionSteps"][:4],
            "attackStep": {
                "functionName": "dispatchReplacementWithSig",
                "callerAddress": SUPPLIER_ADDR,
                "parameters": {"deliveryId": s11_id, "dispatchedQty": 4, "docHash": s11_disp_hash, "round": 2},
                "signing": {"primaryType": "ReplacementDispatch", "mode": "signAtRuntime", "expectedSignerRole": "supplier", "expectedSignerAddress": SUPPLIER_ADDR},
            },
            "initialState": "ReplacementAccepted (proposed=5)",
            "expectedResult": "REVERT",
            "expectedErrorCode": "ERR_DISPATCH_QTY_MISMATCH",
            "expectedRevertReason": "dispatchedQty must match accepted proposedReplacementQty",
            "expectedPostState": {"status": "ReplacementAccepted", "shippedQty": 100, "receivedQty": 95, "proposedReplacementQty": 5, "dispatchedReplacementQty": 0, "confirmedReplacementQty": 0},
        },
    ]

    return {
        "project": "IS355 - Blockchain Delivery Reconciliation",
        "group": "Group 04 - BIGBANG",
        "suite": "Level-2 Negative Test Fixtures v3.0.1",
        "hashAlgorithm": "Keccak-256",
        "totalFixtures": len(fixtures),
        "fixtures": fixtures,
    }


def generate_all(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    core_specs = _generate_core_specs()
    core_scenarios = [_build_scenario_record(spec, idx) for idx, spec in enumerate(core_specs, start=1)]

    s21_spec = {
        "scenarioId": "S21",
        "scopeTier": "Boundary_M2",
        "category": "Partial Replacement Shortage (Unresolved)",
        "path": "Path B-Partial",
        "itemCode": "STEEL-BOLT-M8",
        "shippedQty": 100,
        "receivedQty": 95,
        "confirmedReplacementQty": 3,
        "demoTag": "DEMO_PARTIAL_SHORTAGE",
        "context": "Canonical Level-2 Boundary Case: Ship 100 -> receive 95 (round 1) -> propose 5 -> accept -> sign & dispatch 5 (round 2) -> warehouse counts 3 -> remaining shortage = 2, state stays PartialShortage.",
    }
    s21_scenario = _build_scenario_record(s21_spec, 21)
    all_scenarios = core_scenarios + [s21_scenario]
    by_id = {s["scenarioId"]: s for s in all_scenarios}

    core_payload = {
        "project": "IS355 - Blockchain Delivery Reconciliation",
        "group": "Group 04 - BIGBANG",
        "version": f"{DATASET_VERSION}-core",
        "seed": DATASET_SEED,
        "roundConvention": "1-based (1=Initial, 2=Replacement)",
        "syntheticDesignDisclaimer": "50% Complete (10/20) and 50% Shortage (10/20) is an intentional synthetic balanced design, not an industrial failure rate.",
        "hashAlgorithm": "Keccak-256",
        "totalScenarios": len(core_scenarios),
        "totalCalls": sum(s["callCount"] for s in core_scenarios),
        "scenarios": core_scenarios,
        "fixtureInterface": "fixture_interface.json",
    }
    all_payload = {
        "project": "IS355 - Blockchain Delivery Reconciliation",
        "group": "Group 04 - BIGBANG",
        "version": DATASET_VERSION,
        "seed": DATASET_SEED,
        "ownerTask": "Task Dataset, Fixture & Đặc tả dữ liệu",
        "hashAlgorithm": "Keccak-256",
        "roundConvention": {
            "indexing": "1-based",
            "values": {
                "1": "Initial delivery dispatch & first warehouse intake count",
                "2": "Agreed replacement dispatch & warehouse replacement intake count",
            },
        },
        "targetContract": "DeliveryReconciliation.vy",
        "targetFramework": "Vyper + Ape + EIP-712 + Sepolia",
        "generationCommand": "python3 data/scripts/generate_dataset.py",
        "syntheticDesignDisclaimer": "Main analytics use S01-S20 (50% Complete / 50% Shortage by balanced test design). Boundary case S21 is tracked separately.",
        "totalCoreScenarios": len(core_scenarios),
        "totalCoreCalls": sum(s["callCount"] for s in core_scenarios),
        "totalBoundaryScenarios": 1,
        "totalScenarios": len(all_scenarios),
        "totalCalls": sum(s["callCount"] for s in all_scenarios),
        "skuCatalog": SKU_CATALOG,
        "scenarios": all_scenarios,
        "fixtureInterface": "fixture_interface.json",
    }

    schemas_payload = _build_eip712_schemas()
    iface_payload = _build_fixture_interface()
    neg_payload = _build_negative_fixtures(by_id)
    gas_template = {
        "_instructions": "Template for TV2 Ape receipt gas results.",
        "framework": "ApeWorX (eth-ape)",
        "compiler": "Vyper",
        "network": "local (eth-tester / anvil) / sepolia",
        "pathA_expectedTxCount": 2,
        "pathB_expectedTxCount": 6,
        "averageGasPerFunction": {
            "Path A": {"createDeliveryWithSig": None, "confirmReceiptWithSig": None},
            "Path B": {
                "createDeliveryWithSig": None,
                "confirmReceiptWithSig": None,
                "proposeReplacement": None,
                "acceptReplacement": None,
                "dispatchReplacementWithSig": None,
                "confirmReplacementReceiptWithSig": None,
            },
        },
    }

    files = {
        "scenarios_v1_core.json": core_payload,
        "scenarios.json": all_payload,
        "negative_fixtures.json": neg_payload,
        "eip712_schemas.json": schemas_payload,
        "fixture_interface.json": iface_payload,
        "ape_gas_results.template.json": gas_template,
    }
    for fname, obj in files.items():
        (output_dir / fname).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return files


def verify_against_snapshot(generated: dict[str, Any], snapshot_dir: Path) -> None:
    snap_core = json.loads((snapshot_dir / "scenarios_v1_core.json").read_text(encoding="utf-8"))
    snap_all = json.loads((snapshot_dir / "scenarios.json").read_text(encoding="utf-8"))
    snap_neg = json.loads((snapshot_dir / "negative_fixtures.json").read_text(encoding="utf-8"))
    snap_schemas = json.loads((snapshot_dir / "eip712_schemas.json").read_text(encoding="utf-8"))

    gen_core = generated["scenarios_v1_core.json"]
    gen_all = generated["scenarios.json"]
    gen_neg = generated["negative_fixtures.json"]
    gen_schemas = generated["eip712_schemas.json"]

    assert gen_core["totalScenarios"] == snap_core["totalScenarios"] == 20
    assert gen_core["totalCalls"] == snap_core["totalCalls"] == 80
    assert gen_all["totalScenarios"] == snap_all["totalScenarios"] == 21
    assert gen_all["totalCalls"] == snap_all["totalCalls"] == 86

    for g, s in zip(gen_all["scenarios"], snap_all["scenarios"]):
        assert g["scenarioId"] == s["scenarioId"]
        assert g["itemCode"] == s["itemCode"]
        assert g["path"] == s["path"]
        assert g["deliveryId"] == s["deliveryId"]
        assert g["quantities"] == s["quantities"]
        assert g["callCount"] == s["callCount"]
        assert g["expectedOutcome"] == s["expectedOutcome"]

    assert gen_schemas["hashRules"]["domainSeparator"] == snap_schemas["hashRules"]["domainSeparator"]
    assert gen_schemas["sampleCommercialDocuments"] == snap_schemas["sampleCommercialDocuments"]
    assert gen_schemas["signedTestVectors"] == snap_schemas["signedTestVectors"]

    assert len(gen_neg["fixtures"]) == len(snap_neg["fixtures"]) == 17
    for g, s in zip(gen_neg["fixtures"], snap_neg["fixtures"]):
        assert g["fixtureId"] == s["fixtureId"]
        assert g["expectedErrorCode"] == s["expectedErrorCode"]
        assert g["expectedPostState"] == s["expectedPostState"]


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Generate v3.0.1-level2 dataset from seed 20260355.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=data_dir / "generated" / "v3.0.1-level2",
        help="Target directory for generated JSON fixtures.",
    )
    parser.add_argument(
        "--verify-snapshot",
        action="store_true",
        help="Verify deterministic parity with data/snapshots/v3.0.1-level2.",
    )
    args = parser.parse_args()

    generated = generate_all(args.output_dir)
    print(
        f"Generated v3.0.1-level2 (seed={DATASET_SEED}) to {args.output_dir}: "
        f"20 Core (80 calls), S21 (6 calls), 17 negative fixtures, 4 EIP-712 vectors."
    )
    if args.verify_snapshot:
        snapshot_dir = data_dir / "snapshots" / "v3.0.1-level2"
        verify_against_snapshot(generated, snapshot_dir)
        print(f"Verified 100% deterministic parity against {snapshot_dir}.")


if __name__ == "__main__":
    main()
