#!/usr/bin/env python3
"""Verify all 17 negative fixtures (NEG-01..NEG-12) against MockDeliveryReconciliation.

Checks:
  1. Each attack step reverts with the exact `expectedErrorCode`.
  2. Delivery state (`expectedPostState`) is completely unchanged after revert.
  3. Supplier and receiver EIP-712 nonces remain unchanged after revert.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from contract_sim import ContractRevertError, MockDeliveryReconciliation
from simulate_dataset import build_signed_call_args

UNRELATED_SIGNER = "0x15d34aaf54267db7d7c367839aaf71a00a2c6a65"


def run_negative_tests(fixture_dir: Path) -> dict[str, Any]:
    schemas = json.loads((fixture_dir / "eip712_schemas.json").read_text(encoding="utf-8"))
    iface = json.loads((fixture_dir / "fixture_interface.json").read_text(encoding="utf-8"))
    neg_data = json.loads((fixture_dir / "negative_fixtures.json").read_text(encoding="utf-8"))

    results = []
    for fx in neg_data["fixtures"]:
        sim = MockDeliveryReconciliation(types=schemas["types"])
        setup_cache: list[tuple[str, dict[str, Any]]] = []

        for step in fx["setupSteps"]:
            fn_name, kwargs = build_signed_call_args(sim, iface, step)
            setup_cache.append((fn_name, kwargs))
            getattr(sim, fn_name)(**kwargs)

        attack = fx["attackStep"]
        fn_name = attack["functionName"]
        delivery_id = attack["parameters"]["deliveryId"]
        signing = attack.get("signing")

        d_before = sim.getDelivery(delivery_id)
        supplier_addr = d_before.supplier if d_before.status != 0 else attack.get("callerAddress")
        receiver_addr = d_before.receiver if d_before.status != 0 else attack["parameters"].get("receiver")
        sup_nonce_before = sim.getNonce(supplier_addr) if supplier_addr else 0
        rec_nonce_before = sim.getNonce(receiver_addr) if receiver_addr else 0

        if signing is None:
            _, kwargs = build_signed_call_args(sim, iface, attack)
        else:
            mode = signing["mode"]
            if mode in ("signAtRuntime", "wrongCaller"):
                _, kwargs = build_signed_call_args(sim, iface, attack)
            elif mode == "wrongSigner":
                _, kwargs = build_signed_call_args(sim, iface, attack, signer_override_addr=UNRELATED_SIGNER)
            elif mode == "tamperAfterSigning":
                _, kwargs = build_signed_call_args(
                    sim, iface, attack, param_overrides=signing["signValueOverrides"]
                )
            elif mode == "reuseSetupSignature":
                _, cached_kwargs = setup_cache[signing["reuseSetupStepIndex"]]
                kwargs = dict(cached_kwargs)
                kwargs["caller"] = attack["callerAddress"]
            elif mode == "expiredDeadline":
                _, kwargs = build_signed_call_args(
                    sim, iface, attack, deadline_override=sim.block_timestamp - 1
                )
            else:
                raise ValueError(f"Unsupported signing mode: {mode}")

        revert_reason = None
        try:
            getattr(sim, fn_name)(**kwargs)
        except ContractRevertError as exc:
            revert_reason = exc.reason

        assert revert_reason is not None, f"{fx['fixtureId']} unexpectedly succeeded instead of reverting"
        assert fx["expectedErrorCode"] in revert_reason, (
            f"{fx['fixtureId']}: expected {fx['expectedErrorCode']}, got {revert_reason}"
        )

        d_after = sim.getDelivery(delivery_id)
        post = fx["expectedPostState"]
        assert d_after.status_name == post["status"], f"{fx['fixtureId']}: status mutated"
        for field_name in (
            "shippedQty",
            "receivedQty",
            "proposedReplacementQty",
            "dispatchedReplacementQty",
            "confirmedReplacementQty",
            "remainingShortage",
        ):
            if field_name in post:
                assert getattr(d_after, field_name) == post[field_name], f"{fx['fixtureId']}: {field_name} mutated"

        if supplier_addr:
            assert sim.getNonce(supplier_addr) == sup_nonce_before, f"{fx['fixtureId']}: supplier nonce mutated"
        if receiver_addr:
            assert sim.getNonce(receiver_addr) == rec_nonce_before, f"{fx['fixtureId']}: receiver nonce mutated"

        results.append(
            {
                "fixtureId": fx["fixtureId"],
                "functionName": fn_name,
                "expectedErrorCode": fx["expectedErrorCode"],
                "actualRevertReason": revert_reason,
                "passed": True,
            }
        )

    return {
        "suite": neg_data["suite"],
        "totalFixtures": len(neg_data["fixtures"]),
        "fixturesPassed": len(results),
        "results": results,
    }


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Verify all 17 negative fixtures in pure Python.")
    parser.add_argument(
        "--fixture-dir",
        type=Path,
        default=data_dir / "snapshots" / "v3.0.1-level2",
        help="Directory containing negative_fixtures.json.",
    )
    parser.add_argument("--report-out", type=Path, default=None, help="Optional JSON log output path.")
    args = parser.parse_args()

    res = run_negative_tests(args.fixture_dir)
    print(
        f"Negative fixtures PASSED ({res['suite']}): "
        f"{res['fixturesPassed']}/{res['totalFixtures']} reverted with expected ERR_* and unchanged state/nonces."
    )
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
