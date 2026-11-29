"""Run demo transactions (S01, S11, S21, and 1 rejected tx) on an active deployment (Anvil or Sepolia).

Usage:
  # On Anvil (local):
  ./.venv/bin/ape run demo_sepolia --network http://127.0.0.1:8545

  # On Sepolia:
  export APE_SUPPLIER_ALIAS=<supplier-alias>
  export APE_RECEIVER_ALIAS=<receiver-alias>
  ./.venv/bin/ape run demo_sepolia --network ethereum:sepolia:alchemy
"""

import json
import os
import sys
from pathlib import Path

import ape
from ape import accounts, chain, project

TESTS_DIR = Path(__file__).resolve().parents[1] / "tests"
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from conftest import build_call_args, load_json  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_DIR = REPO_ROOT / "shared"


def main():
    net_cfg_path = SHARED_DIR / "network_config.json"
    cfg = json.loads(net_cfg_path.read_text(encoding="utf-8"))

    if chain.chain_id == 31337:
        net_key = "anvil"
        supplier = accounts.test_accounts[1]
        receiver = accounts.test_accounts[2]
        unrelated = accounts.test_accounts[3]
    elif chain.chain_id == 11155111:
        net_key = "sepolia"
        supplier = accounts.load(os.environ["APE_SUPPLIER_ALIAS"])
        receiver = accounts.load(os.environ["APE_RECEIVER_ALIAS"])
        unrelated = accounts.load(os.environ.get("APE_UNRELATED_ALIAS", os.environ["APE_SUPPLIER_ALIAS"]))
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
    }

    demo_hashes = {}
    for target_id in ("S01", "S11", "S21"):
        sc = [s for s in all_scenarios if s["scenarioId"] == target_id][0]
        sc_hashes = []
        for step in sc["executionSteps"]:
            # Remap participant addresses when running with custom Sepolia aliases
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

            args, caller = build_call_args(contract, chain, schemas, iface, acc_map, step_copy)
            receipt = getattr(contract, step_copy["functionName"])(*args, sender=caller)
            sc_hashes.append(receipt.txn_hash)
            print(f"[{target_id} step {step_copy['stepNumber']}] {step_copy['functionName']} -> {receipt.txn_hash}")
        demo_hashes[target_id] = sc_hashes

    cfg["networks"][net_key]["demoTxHashes"] = demo_hashes
    net_cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"Saved demoTxHashes for {net_key} to {net_cfg_path}")
