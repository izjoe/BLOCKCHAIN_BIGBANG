import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import ape
from ape import accounts, chain, project

TESTS_DIR = Path(__file__).resolve().parents[1] / "tests"
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from conftest import SNAPSHOT_DIR, STATUS_REV, build_call_args, load_json  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
BLOCKCHAIN_DIR = REPO_ROOT / "blockchain"
REPORTS_DIR = BLOCKCHAIN_DIR / "reports"
SHARED_DIR = REPO_ROOT / "shared"


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    SHARED_DIR.mkdir(parents=True, exist_ok=True)

    schemas = load_json("eip712_schemas.json")
    iface = load_json("fixture_interface.json")
    core_data = load_json("scenarios_v1_core.json")
    all_data = load_json("scenarios.json")
    neg_data = load_json("negative_fixtures.json")

    account_by_address = {acc.address.lower(): acc for acc in accounts.test_accounts}
    deployer = accounts.test_accounts[0]
    unrelated_account = accounts.test_accounts[4]

    # 1. Export compiled ABI to shared/
    contract_type = project.DeliveryReconciliation.contract_type
    abi_list = [item.model_dump(by_alias=True, exclude_none=True) for item in contract_type.abi]
    abi_path = SHARED_DIR / "DeliveryReconciliation.abi.json"
    abi_path.write_text(json.dumps(abi_list, indent=2) + "\n", encoding="utf-8")

    # 2. Deploy contract and measure deployment gas
    contract = deployer.deploy(project.DeliveryReconciliation)
    deploy_receipt = contract.creation_metadata.receipt if contract.creation_metadata else chain.history[-1]
    deploy_gas = deploy_receipt.gas_used

    # 3. Run Core S01-S20 (80 txs) & collect gas per function and per path
    gas_by_path_fn = {
        "Path A": defaultdict(list),
        "Path B": defaultdict(list),
    }
    scenario_logs = []

    for scenario in core_data["scenarios"]:
        sc_id = scenario["scenarioId"]
        path_key = scenario["path"]
        step_logs = []
        for step in scenario["executionSteps"]:
            fn_name = step["functionName"]
            args, caller = build_call_args(
                contract=contract,
                chain=chain,
                schemas=schemas,
                iface=iface,
                account_by_address=account_by_address,
                step=step,
            )
            receipt = getattr(contract, fn_name)(*args, sender=caller)
            assert not receipt.failed
            gas_by_path_fn[path_key][fn_name].append(receipt.gas_used)
            d = contract.getDelivery(scenario["deliveryId"])
            step_logs.append(
                {
                    "stepNumber": step["stepNumber"],
                    "functionName": fn_name,
                    "caller": caller.address,
                    "gasUsed": receipt.gas_used,
                    "event": step["emitsEvent"],
                    "stateAfter": STATUS_REV[d.status],
                }
            )
        scenario_logs.append(
            {
                "scenarioId": sc_id,
                "path": path_key,
                "txCount": len(step_logs),
                "totalGasUsed": sum(s["gasUsed"] for s in step_logs),
                "finalStatus": STATUS_REV[contract.getDelivery(scenario["deliveryId"]).status],
                "steps": step_logs,
            }
        )

    # 4. Run Boundary S21 (6 txs) on a fresh contract
    s21 = [s for s in all_data["scenarios"] if s["scenarioId"] == "S21"][0]
    s21_contract = deployer.deploy(project.DeliveryReconciliation)
    s21_steps = []
    for step in s21["executionSteps"]:
        fn_name = step["functionName"]
        args, caller = build_call_args(
            contract=s21_contract,
            chain=chain,
            schemas=schemas,
            iface=iface,
            account_by_address=account_by_address,
            step=step,
        )
        receipt = getattr(s21_contract, fn_name)(*args, sender=caller)
        assert not receipt.failed
        d = s21_contract.getDelivery(s21["deliveryId"])
        s21_steps.append(
            {
                "stepNumber": step["stepNumber"],
                "functionName": fn_name,
                "gasUsed": receipt.gas_used,
                "event": step["emitsEvent"],
                "stateAfter": STATUS_REV[d.status],
            }
        )
    s21_final = s21_contract.getDelivery(s21["deliveryId"])

    # 5. Run 17 Negative Fixtures & record revert reasons
    neg_logs = []
    for fx in neg_data["fixtures"]:
        neg_contract = deployer.deploy(project.DeliveryReconciliation)
        setup_cache = []
        for step in fx["setupSteps"]:
            args, caller = build_call_args(
                contract=neg_contract,
                chain=chain,
                schemas=schemas,
                iface=iface,
                account_by_address=account_by_address,
                step=step,
            )
            setup_cache.append((step["functionName"], args, caller))
            getattr(neg_contract, step["functionName"])(*args, sender=caller)

        attack = fx["attackStep"]
        signing = attack.get("signing")
        if signing is None:
            args, caller = build_call_args(neg_contract, chain, schemas, iface, account_by_address, attack)
        else:
            mode = signing["mode"]
            if mode in ("signAtRuntime", "wrongCaller"):
                args, caller = build_call_args(neg_contract, chain, schemas, iface, account_by_address, attack)
            elif mode == "wrongSigner":
                args, caller = build_call_args(
                    neg_contract, chain, schemas, iface, account_by_address, attack, signer_override=unrelated_account
                )
            elif mode == "tamperAfterSigning":
                args, caller = build_call_args(
                    neg_contract,
                    chain,
                    schemas,
                    iface,
                    account_by_address,
                    attack,
                    param_overrides=signing["signValueOverrides"],
                )
            elif mode == "reuseSetupSignature":
                _, cached_args, _ = setup_cache[signing["reuseSetupStepIndex"]]
                args = cached_args
                caller = account_by_address[attack["callerAddress"].lower()]
            elif mode == "expiredDeadline":
                args, caller = build_call_args(
                    neg_contract,
                    chain,
                    schemas,
                    iface,
                    account_by_address,
                    attack,
                    deadline_override=chain.pending_timestamp - 1,
                )

        with ape.reverts() as exc_info:
            getattr(neg_contract, attack["functionName"])(*args, sender=caller)

        revert_msg = str(exc_info.value)
        assert fx["expectedErrorCode"] in revert_msg
        neg_logs.append(
            {
                "fixtureId": fx["fixtureId"],
                "functionName": attack["functionName"],
                "expectedErrorCode": fx["expectedErrorCode"],
                "actualRevertReason": revert_msg,
                "passed": True,
            }
        )

    # 6. Build ape_gas_results.json matching template + extended stats
    path_a_avg = {
        fn: round(statistics.mean(gas_by_path_fn["Path A"][fn]))
        for fn in ["createDeliveryWithSig", "confirmReceiptWithSig"]
    }
    path_b_avg = {
        fn: round(statistics.mean(gas_by_path_fn["Path B"][fn]))
        for fn in [
            "createDeliveryWithSig",
            "confirmReceiptWithSig",
            "proposeReplacement",
            "acceptReplacement",
            "dispatchReplacementWithSig",
            "confirmReplacementReceiptWithSig",
        ]
    }

    path_a_totals = [s["totalGasUsed"] for s in scenario_logs if s["path"] == "Path A"]
    path_b_totals = [s["totalGasUsed"] for s in scenario_logs if s["path"] == "Path B"]

    gas_results = {
        "framework": "ApeWorX (eth-ape 0.8.55)",
        "compiler": "Vyper 0.4.3",
        "evmVersion": "paris",
        "network": f"local (eth-tester, chainId={chain.chain_id})",
        "datasetVersion": "v3.0.1-level2",
        "deployGasUsed": deploy_gas,
        "pathA_expectedTxCount": 2,
        "pathB_expectedTxCount": 6,
        "coreSummary": {
            "totalScenarios": 20,
            "totalTransactions": 80,
            "pathAScenarios": 10,
            "pathATransactions": 20,
            "pathAAvgWorkflowGas": round(statistics.mean(path_a_totals)),
            "pathBScenarios": 10,
            "pathBTransactions": 60,
            "pathBAvgWorkflowGas": round(statistics.mean(path_b_totals)),
        },
        "averageGasPerFunction": {
            "Path A": path_a_avg,
            "Path B": path_b_avg,
        },
        "boundaryS21": {
            "txCount": len(s21_steps),
            "totalWorkflowGas": sum(s["gasUsed"] for s in s21_steps),
            "finalStatus": STATUS_REV[s21_final.status],
            "remainingShortage": s21_final.remainingShortage,
            "perStepGas": s21_steps,
        },
    }

    for out_path in (REPORTS_DIR / "ape_gas_results.json", SHARED_DIR / "ape_gas_results.json"):
        out_path.write_text(json.dumps(gas_results, indent=2) + "\n", encoding="utf-8")

    test_report = {
        "datasetVersion": "v3.0.1-level2",
        "compiler": "Vyper 0.4.3",
        "evmVersion": "paris",
        "chainId": chain.chain_id,
        "deployGasUsed": deploy_gas,
        "coreScenariosPassed": len(scenario_logs),
        "coreTransactionsPassed": sum(s["txCount"] for s in scenario_logs),
        "boundaryS21Passed": True,
        "negativeFixturesPassed": len(neg_logs),
        "scenarios": scenario_logs,
        "s21": s21_steps,
        "negativeFixtures": neg_logs,
    }
    (REPORTS_DIR / "ape_test_report.json").write_text(json.dumps(test_report, indent=2) + "\n", encoding="utf-8")

    net_cfg_path = SHARED_DIR / "network_config.json"
    existing_cfg = json.loads(net_cfg_path.read_text(encoding="utf-8")) if net_cfg_path.exists() else {}
    existing_nets = existing_cfg.get("networks", {})

    network_config = {
        "contractName": "DeliveryReconciliation",
        "abiPath": "shared/DeliveryReconciliation.abi.json",
        "eip712Domain": {
            "name": schemas["domain"]["name"],
            "version": schemas["domain"]["version"],
        },
        "networks": {
            "local": {
                "chainId": 1337,
                "provider": "eth-tester",
                "contractAddress": contract.address,
            },
            "anvil": existing_nets.get(
                "anvil",
                {
                    "chainId": 31337,
                    "rpcUrl": "http://127.0.0.1:8545",
                    "contractAddress": None,
                },
            ),
            "sepolia": existing_nets.get(
                "sepolia",
                {
                    "chainId": 11155111,
                    "explorerBaseUrl": "https://sepolia.etherscan.io",
                    "contractAddress": None,
                    "verifiedSourceUrl": None,
                    "demoTxHashes": {},
                    "status": "PENDING_DEPLOYMENT_CREDENTIALS",
                },
            ),
        },
    }
    net_cfg_path.write_text(json.dumps(network_config, indent=2) + "\n", encoding="utf-8")

    print(f"Deploy gas: {deploy_gas}")
    print(f"Path A avg gas/fn: {path_a_avg} (workflow sum: {sum(path_a_avg.values())})")
    print(f"Path B avg gas/fn: {path_b_avg} (workflow sum: {sum(path_b_avg.values())})")
    print(f"Exported ABI, gas results, test report, and network_config.json.")
