#!/usr/bin/env python3
"""Run pure-Python contract simulation on v3.0.1-level2 scenarios.

Tests both:
  - Core S01-S20 (20 scenarios, 80 calls: 20 Path A + 60 Path B)
  - Full Level-2 S01-S21 (21 scenarios, 86 calls: 80 Core + 6 S21)
Note: The legacy v2.2 5-step suite had 70 Core calls; v3.0.1 has 80 Core calls
due to the signed ReplacementDispatch step (`dispatchReplacementWithSig`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from contract_sim import STATUS_NAMES, MockDeliveryReconciliation
from crypto_eip712 import TEST_ACCOUNT_KEYS, compute_eip712_digest, sign_digest


def build_signed_call_args(
    sim: MockDeliveryReconciliation,
    iface: dict[str, Any],
    step: dict[str, Any],
    signer_override_addr: str | None = None,
    param_overrides: dict[str, Any] | None = None,
    deadline_override: int | None = None,
) -> tuple[str, dict[str, Any]]:
    fn_name = step["functionName"]
    params = dict(step["parameters"])
    caller = step["callerAddress"]

    if fn_name in iface["unsignedMethods"]:
        kwargs = {k: params[k] for k in iface["unsignedMethods"][fn_name]}
        kwargs["caller"] = caller
        return fn_name, kwargs

    spec = iface["signedMethods"][fn_name]
    signing = step["signing"]
    primary_type = spec["primaryType"]
    expected_signer = signing["expectedSignerAddress"]
    actual_signer = signer_override_addr or expected_signer
    privkey = TEST_ACCOUNT_KEYS[actual_signer.lower()]

    nonce = sim.getNonce(expected_signer)
    deadline = deadline_override if deadline_override is not None else sim.block_timestamp + 3600

    msg_params = dict(params)
    if param_overrides:
        msg_params.update(param_overrides)
    msg = {k: msg_params[k] for k in spec["messageFieldOrder"] if k not in ("nonce", "deadline")}
    msg["nonce"] = nonce
    msg["deadline"] = deadline

    _, _, digest = compute_eip712_digest(sim.domain, sim.types, primary_type, msg)
    sig = sign_digest(digest, privkey)

    call_kwargs = {k: params[k] for k in params if k in spec["abiArgumentOrder"]}
    call_kwargs["caller"] = caller
    call_kwargs["nonce"] = nonce
    call_kwargs["deadline"] = deadline
    call_kwargs["v"] = sig["v"]
    call_kwargs["r"] = sig["r"]
    call_kwargs["s"] = sig["s"]
    if "supplier" in spec["abiArgumentOrder"]:
        call_kwargs["supplier"] = expected_signer
    if "receiver" in spec["abiArgumentOrder"] and "receiver" not in call_kwargs:
        call_kwargs["receiver"] = expected_signer
    return fn_name, call_kwargs


def run_simulation(fixture_dir: Path, core_only: bool = False) -> dict[str, Any]:
    schemas = json.loads((fixture_dir / "eip712_schemas.json").read_text(encoding="utf-8"))
    iface = json.loads((fixture_dir / "fixture_interface.json").read_text(encoding="utf-8"))
    filename = "scenarios_v1_core.json" if core_only else "scenarios.json"
    data = json.loads((fixture_dir / filename).read_text(encoding="utf-8"))

    sim = MockDeliveryReconciliation(types=schemas["types"])
    scenario_results = []
    total_calls = 0
    path_calls = {"Path A": 0, "Path B": 0, "Path B-Partial": 0}

    for sc in data["scenarios"]:
        sc_id = sc["scenarioId"]
        step_logs = []
        for step in sc["executionSteps"]:
            fn_name, kwargs = build_signed_call_args(sim, iface, step)
            ev = getattr(sim, fn_name)(**kwargs)
            d = sim.getDelivery(sc["deliveryId"])
            assert ev["event"] == step["emitsEvent"], f"{sc_id} step {step['stepNumber']} event mismatch"
            assert d.status_name == step["expectedStateAfter"], f"{sc_id} step {step['stepNumber']} state mismatch"
            step_logs.append(
                {
                    "stepNumber": step["stepNumber"],
                    "functionName": fn_name,
                    "event": ev["event"],
                    "stateAfter": d.status_name,
                }
            )
            total_calls += 1
            path_calls[sc["path"]] = path_calls.get(sc["path"], 0) + 1

        d = sim.getDelivery(sc["deliveryId"])
        qty = sc["quantities"]
        assert d.status_name == sc["expectedOutcome"]["finalStatus"]
        assert d.shippedQty == qty["shippedQty"]
        assert d.receivedQty == qty["receivedQty"]
        assert d.proposedReplacementQty == qty["proposedReplacementQty"]
        assert d.dispatchedReplacementQty == qty["dispatchedReplacementQty"]
        assert d.confirmedReplacementQty == qty["confirmedReplacementQty"]
        assert d.remainingShortage == qty["remainingShortageQty"]
        assert len(step_logs) == sc["callCount"]

        scenario_results.append(
            {
                "scenarioId": sc_id,
                "path": sc["path"],
                "itemCode": sc["itemCode"],
                "callCount": len(step_logs),
                "finalStatus": d.status_name,
                "remainingShortage": d.remainingShortage,
                "passed": True,
            }
        )

    return {
        "datasetVersion": data["version"],
        "seed": data["seed"],
        "coreOnly": core_only,
        "scenariosPassed": len(scenario_results),
        "totalScenarios": len(data["scenarios"]),
        "callsExecuted": total_calls,
        "callsByPath": {k: v for k, v in path_calls.items() if v > 0},
        "legacyNote": "Legacy v2.2 5-step suite had 70 Core calls; v3.0.1-level2 has 80 Core calls + 6 S21 calls = 86 calls.",
        "scenarios": scenario_results,
    }


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Simulate v3.0.1-level2 scenarios in pure Python.")
    parser.add_argument(
        "--fixture-dir",
        type=Path,
        default=data_dir / "snapshots" / "v3.0.1-level2",
        help="Directory containing fixture JSONs.",
    )
    parser.add_argument("--core-only", action="store_true", help="Run only Core S01-S20 (80 calls).")
    parser.add_argument("--report-out", type=Path, default=None, help="Optional JSON log output path.")
    args = parser.parse_args()

    res = run_simulation(args.fixture_dir, core_only=args.core_only)
    label = "Core S01-S20" if args.core_only else "Level-2 S01-S21"
    print(
        f"Python simulation PASSED ({label}, version={res['datasetVersion']}): "
        f"{res['scenariosPassed']}/{res['totalScenarios']} scenarios, "
        f"{res['callsExecuted']} calls ({res['callsByPath']})."
    )
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Saved simulation log to {args.report_out}")


if __name__ == "__main__":
    main()
