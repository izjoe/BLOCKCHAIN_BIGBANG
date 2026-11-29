from collections import defaultdict

from conftest import STATUS_MAP, STATUS_REV, build_call_args


def _run_scenario(contract, chain, schemas, iface, account_by_address, scenario):
    delivery_id = scenario["deliveryId"]
    tx_records = []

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
        fn = getattr(contract, fn_name)
        receipt = fn(*args, sender=caller)
        assert not receipt.failed, f"{scenario['scenarioId']} step {step['stepNumber']} ({fn_name}) failed"

        expected_event = step["emitsEvent"]
        event_abi = getattr(contract, expected_event)
        decoded_logs = receipt.decode_logs(event_abi)
        emitted_names = [log.event_name for log in decoded_logs]
        assert expected_event in emitted_names, (
            f"{scenario['scenarioId']} step {step['stepNumber']}: expected event {expected_event}, got {emitted_names}"
        )

        d = contract.getDelivery(delivery_id)
        actual_status = STATUS_REV[d.status]
        assert actual_status == step["expectedStateAfter"], (
            f"{scenario['scenarioId']} step {step['stepNumber']}: expected state {step['expectedStateAfter']}, got {actual_status}"
        )

        tx_records.append(
            {
                "scenarioId": scenario["scenarioId"],
                "path": scenario["path"],
                "stepNumber": step["stepNumber"],
                "functionName": fn_name,
                "gasUsed": receipt.gas_used,
                "event": expected_event,
                "stateAfter": actual_status,
            }
        )

    outcome = scenario["expectedOutcome"]
    qty = scenario["quantities"]
    d = contract.getDelivery(delivery_id)
    assert d.status == STATUS_MAP[outcome["finalStatus"]]
    assert d.shippedQty == qty["shippedQty"]
    assert d.receivedQty == qty["receivedQty"]
    assert d.proposedReplacementQty == qty["proposedReplacementQty"]
    assert d.dispatchedReplacementQty == qty["dispatchedReplacementQty"]
    assert d.confirmedReplacementQty == qty["confirmedReplacementQty"]
    assert d.remainingShortage == qty["remainingShortageQty"]

    return tx_records


def test_core_scenarios_s01_to_s20(contract, chain, eip712_schemas, fixture_interface, account_by_address, core_scenarios):
    assert len(core_scenarios["scenarios"]) == 20
    all_txs = []
    path_counts = defaultdict(int)

    for scenario in core_scenarios["scenarios"]:
        txs = _run_scenario(contract, chain, eip712_schemas, fixture_interface, account_by_address, scenario)
        assert len(txs) == scenario["callCount"]
        path_counts[scenario["path"]] += len(txs)
        all_txs.extend(txs)

    assert len(all_txs) == 80
    assert path_counts["Path A"] == 20
    assert path_counts["Path B"] == 60


def test_boundary_scenario_s21(contract, chain, eip712_schemas, fixture_interface, account_by_address, all_scenarios):
    s21_list = [s for s in all_scenarios["scenarios"] if s["scenarioId"] == "S21"]
    assert len(s21_list) == 1
    s21 = s21_list[0]

    txs = _run_scenario(contract, chain, eip712_schemas, fixture_interface, account_by_address, s21)
    assert len(txs) == 6

    d = contract.getDelivery(s21["deliveryId"])
    assert STATUS_REV[d.status] == "PartialShortage"
    assert d.shippedQty == 100
    assert d.receivedQty == 95
    assert d.proposedReplacementQty == 5
    assert d.dispatchedReplacementQty == 5
    assert d.confirmedReplacementQty == 3
    assert d.remainingShortage == 2
