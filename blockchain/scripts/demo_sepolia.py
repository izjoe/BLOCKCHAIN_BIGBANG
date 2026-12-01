"""Run demo transactions (S01, S11, S21, and 1 rejected tx) on an active deployment (Anvil or Sepolia).

Usage:
  # On Anvil (local):
  ./.venv/bin/ape run demo_sepolia --network http://127.0.0.1:8545

  # On Sepolia:
  export APE_SUPPLIER_ALIAS=<supplier-alias>
  export APE_RECEIVER_ALIAS=<receiver-alias>
  export APE_UNRELATED_ALIAS=<unrelated-alias>   # optional, defaults to deployer/supplier
  ./.venv/bin/ape run demo_sepolia --network ethereum:sepolia:alchemy
"""

import json
import os
import sys
from pathlib import Path

import ape
from ape import accounts, chain, project
from eth_utils import keccak

TESTS_DIR = Path(__file__).resolve().parents[1] / "tests"
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from conftest import build_call_args, load_json  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_DIR = REPO_ROOT / "shared"
REPORTS_DIR = REPO_ROOT / "blockchain" / "reports"


def _remap_step(step: dict, supplier, receiver, delivery_id_override: str | None = None) -> dict:
    step_copy = json.loads(json.dumps(step))
    if step_copy["callerRole"] == "Supplier":
        step_copy["callerAddress"] = supplier.address
        if "signing" in step_copy and step_copy["signing"]:
            step_copy["signing"]["expectedSignerAddress"] = supplier.address
    else:
        step_copy["callerAddress"] = receiver.address
        if "signing" in step_copy and step_copy["signing"]:
            step_copy["signing"]["expectedSignerAddress"] = receiver.address

    if "receiver" in step_copy["parameters"]:
        step_copy["parameters"]["receiver"] = receiver.address
    if delivery_id_override is not None:
        step_copy["parameters"]["deliveryId"] = delivery_id_override
    return step_copy


def _run_rejected_demo_tx(contract, schemas, iface, acc_map, s01_scenario, supplier, receiver, unrelated, net_key):
    """Execute 1 rejected demo tx: wrong caller role calling confirmReceiptWithSig."""
    neg_delivery_id = "0x" + keccak(text=f"DEL-DEMO-REJECT-{net_key}-01").hex()

    # Step 1 (Setup): Supplier creates delivery
    setup_step = _remap_step(s01_scenario["executionSteps"][0], supplier, receiver, neg_delivery_id)
    setup_args, setup_caller = build_call_args(contract, chain, schemas, iface, acc_map, setup_step)
    setup_receipt = getattr(contract, setup_step["functionName"])(*setup_args, sender=setup_caller)
    print(f"[NEG-DEMO setup] createDeliveryWithSig -> {setup_receipt.txn_hash}")

    # Step 2 (Attack): Unrelated wallet calls confirmReceiptWithSig with valid receiver signature
    attack_step = _remap_step(s01_scenario["executionSteps"][1], supplier, receiver, neg_delivery_id)
    attack_args, _ = build_call_args(contract, chain, schemas, iface, acc_map, attack_step)

    expected_error = "ERR_UNAUTHORIZED_CALLER"
    actual_error = None
    try:
        contract.confirmReceiptWithSig.call(*attack_args, sender=unrelated)
    except Exception as exc:
        actual_error = str(exc)

    tx_hash = None
    receipt_status = None
    gas_used = None
    status_label = "BLOCKED_BEFORE_SEND"

    try:
        receipt = contract.confirmReceiptWithSig(
            *attack_args,
            sender=unrelated,
            gas_limit=300000,
            raise_on_revert=False,
        )
        tx_hash = receipt.txn_hash
        receipt_status = int(receipt.status)
        gas_used = int(receipt.gas_used)
        status_label = "REVERTED_ON_CHAIN" if receipt_status == 0 else "UNEXPECTED_SUCCESS"
        print(
            f"[NEG-DEMO attack] confirmReceiptWithSig (caller={unrelated.address}) -> "
            f"tx={tx_hash} status={receipt_status} gasUsed={gas_used} error={actual_error}"
        )
    except Exception as exc:
        if actual_error is None:
            actual_error = str(exc)
        print(f"[NEG-DEMO attack] Blocked before send: {actual_error}")

    return {
        "caseId": "NEG-DEMO-WRONG-CALLER",
        "description": "Wrong caller role (Unrelated wallet) calls confirmReceiptWithSig on a Created delivery",
        "network": f"{net_key} (chainId={chain.chain_id})",
        "functionName": "confirmReceiptWithSig",
        "deliveryId": neg_delivery_id,
        "callerRoleAttempted": "Unrelated",
        "callerAddress": unrelated.address,
        "expectedError": expected_error,
        "actualError": actual_error,
        "setupTxHash": setup_receipt.txn_hash,
        "txHash": tx_hash,
        "receiptStatus": receipt_status,
        "gasUsed": gas_used,
        "status": status_label,
    }


def main():
    net_cfg_path = SHARED_DIR / "network_config.json"
    cfg = json.loads(net_cfg_path.read_text(encoding="utf-8"))

    if chain.chain_id == 31337:
        net_key = "anvil"
        deployer = accounts.test_accounts[0]
        supplier = accounts.test_accounts[1]
        receiver = accounts.test_accounts[2]
        unrelated = accounts.test_accounts[3]
    elif chain.chain_id == 11155111:
        net_key = "sepolia"
        deployer_alias = os.environ.get("APE_ACCOUNT_ALIAS", os.environ["APE_SUPPLIER_ALIAS"])
        deployer = accounts.load(deployer_alias)
        supplier = accounts.load(os.environ["APE_SUPPLIER_ALIAS"])
        receiver = accounts.load(os.environ["APE_RECEIVER_ALIAS"])
        unrelated = accounts.load(os.environ.get("APE_UNRELATED_ALIAS", deployer_alias))
    else:
        raise RuntimeError(f"Unsupported chainId={chain.chain_id} for demo_sepolia.py")

    addr = cfg["networks"][net_key]["contractAddress"]
    if not addr:
        raise RuntimeError(f"Missing contractAddress for {net_key} in {net_cfg_path}. Run deploy.py first.")

    contract = project.DeliveryReconciliation.at(addr)
    schemas = load_json("eip712_schemas.json")
    iface = load_json("fixture_interface.json")
    all_scenarios = load_json("scenarios.json")["scenarios"]

    acc_map = {
        supplier.address.lower(): supplier,
        receiver.address.lower(): receiver,
        unrelated.address.lower(): unrelated,
    }

    demo_hashes = {}
    s01_scenario = None
    for target_id in ("S01", "S11", "S21"):
        sc = [s for s in all_scenarios if s["scenarioId"] == target_id][0]
        if target_id == "S01":
            s01_scenario = sc
        sc_hashes = []
        for step in sc["executionSteps"]:
            step_copy = _remap_step(step, supplier, receiver)
            args, caller = build_call_args(contract, chain, schemas, iface, acc_map, step_copy)
            receipt = getattr(contract, step_copy["functionName"])(*args, sender=caller)
            sc_hashes.append(receipt.txn_hash)
            print(f"[{target_id} step {step_copy['stepNumber']}] {step_copy['functionName']} -> {receipt.txn_hash}")
        demo_hashes[target_id] = sc_hashes

    rejected_demo = _run_rejected_demo_tx(
        contract, schemas, iface, acc_map, s01_scenario, supplier, receiver, unrelated, net_key
    )

    net_section = cfg["networks"][net_key]
    net_section["roleAddresses"] = {
        "deployer": deployer.address,
        "supplier": supplier.address,
        "receiver": receiver.address,
        "unrelated": unrelated.address,
    }
    net_section["demoTxHashes"] = demo_hashes
    net_section["rejectedDemoTx"] = rejected_demo
    net_cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"Saved roleAddresses, demoTxHashes, and rejectedDemoTx for {net_key} to {net_cfg_path}")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path = REPORTS_DIR / f"demo_rejected_tx_{net_key}.json"
    report_path.write_text(json.dumps(rejected_demo, indent=2) + "\n", encoding="utf-8")
    print(f"Saved rejected tx evidence to {report_path}")
