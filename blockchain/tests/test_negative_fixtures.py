import ape
import pytest

from conftest import STATUS_MAP, STATUS_REV, build_call_args


def _assert_post_state(contract, delivery_id, expected_post: dict):
    d = contract.getDelivery(delivery_id)
    assert STATUS_REV[d.status] == expected_post["status"]
    for field in (
        "shippedQty",
        "receivedQty",
        "proposedReplacementQty",
        "dispatchedReplacementQty",
        "confirmedReplacementQty",
        "remainingShortage",
    ):
        if field in expected_post:
            assert getattr(d, field) == expected_post[field], f"{field} mutated after revert"


def test_negative_fixtures_all_17(
    deployer,
    project,
    chain,
    eip712_schemas,
    fixture_interface,
    account_by_address,
    accounts,
    negative_fixtures,
):
    fixtures = negative_fixtures["fixtures"]
    assert len(fixtures) == 17

    unrelated_account = accounts[4]

    for fx in fixtures:
        contract = deployer.deploy(project.DeliveryReconciliation)
        setup_calldata_cache = []

        # 1. Execute setup steps
        for step in fx["setupSteps"]:
            args, caller = build_call_args(
                contract=contract,
                chain=chain,
                schemas=eip712_schemas,
                iface=fixture_interface,
                account_by_address=account_by_address,
                step=step,
            )
            setup_calldata_cache.append((step["functionName"], args, caller))
            fn = getattr(contract, step["functionName"])
            receipt = fn(*args, sender=caller)
            assert not receipt.failed, f"{fx['fixtureId']} setup step {step['stepNumber']} failed"

        attack = fx["attackStep"]
        fn_name = attack["functionName"]
        delivery_id = attack["parameters"]["deliveryId"]
        signing = attack.get("signing")

        # Snapshot nonces before attack
        d_before = contract.getDelivery(delivery_id)
        supplier_addr = d_before.supplier if d_before.status != 0 else attack.get("callerAddress")
        receiver_addr = d_before.receiver if d_before.status != 0 else attack["parameters"].get("receiver")
        supplier_nonce_before = contract.getNonce(supplier_addr) if supplier_addr else 0
        receiver_nonce_before = contract.getNonce(receiver_addr) if receiver_addr else 0

        # 2. Build attack call according to signing mode
        if signing is None:
            args, caller = build_call_args(
                contract=contract,
                chain=chain,
                schemas=eip712_schemas,
                iface=fixture_interface,
                account_by_address=account_by_address,
                step=attack,
            )
        else:
            mode = signing["mode"]
            if mode in ("signAtRuntime", "wrongCaller"):
                args, caller = build_call_args(
                    contract=contract,
                    chain=chain,
                    schemas=eip712_schemas,
                    iface=fixture_interface,
                    account_by_address=account_by_address,
                    step=attack,
                )
            elif mode == "wrongSigner":
                args, caller = build_call_args(
                    contract=contract,
                    chain=chain,
                    schemas=eip712_schemas,
                    iface=fixture_interface,
                    account_by_address=account_by_address,
                    step=attack,
                    signer_override=unrelated_account,
                )
            elif mode == "tamperAfterSigning":
                args, caller = build_call_args(
                    contract=contract,
                    chain=chain,
                    schemas=eip712_schemas,
                    iface=fixture_interface,
                    account_by_address=account_by_address,
                    step=attack,
                    param_overrides=signing["signValueOverrides"],
                )
            elif mode == "reuseSetupSignature":
                idx = signing["reuseSetupStepIndex"]
                _, cached_args, cached_caller = setup_calldata_cache[idx]
                args = cached_args
                caller = account_by_address[attack["callerAddress"].lower()]
            elif mode == "expiredDeadline":
                expired_ts = chain.pending_timestamp - 1
                args, caller = build_call_args(
                    contract=contract,
                    chain=chain,
                    schemas=eip712_schemas,
                    iface=fixture_interface,
                    account_by_address=account_by_address,
                    step=attack,
                    deadline_override=expired_ts,
                )
            else:
                pytest.fail(f"Unsupported signing mode: {mode}")

        # 3. Execute attack and assert revert with expectedErrorCode
        fn = getattr(contract, fn_name)
        with ape.reverts() as exc_info:
            fn(*args, sender=caller)

        revert_msg = str(exc_info.value)
        assert fx["expectedErrorCode"] in revert_msg, (
            f"{fx['fixtureId']}: expected {fx['expectedErrorCode']} in revert message, got {revert_msg!r}"
        )

        # 4. Verify post-revert state & nonces are completely unchanged
        _assert_post_state(contract, delivery_id, fx["expectedPostState"])
        if supplier_addr:
            assert contract.getNonce(supplier_addr) == supplier_nonce_before, (
                f"{fx['fixtureId']}: supplier nonce mutated on revert"
            )
        if receiver_addr:
            assert contract.getNonce(receiver_addr) == receiver_nonce_before, (
                f"{fx['fixtureId']}: receiver nonce mutated on revert"
            )
