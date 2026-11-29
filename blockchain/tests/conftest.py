import json
from pathlib import Path
from typing import Any

import pytest
from eth_account import Account
from eth_account.messages import encode_typed_data
from eth_utils import keccak

REPO_ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT_DIR = REPO_ROOT / "data" / "snapshots" / "v3.0.1-level2"

STATUS_MAP = {
    "Unset": 0,
    "Created": 1,
    "Received": 2,
    "ReplacementProposed": 3,
    "ReplacementAccepted": 4,
    "ReplacementDispatched": 5,
    "PartialShortage": 6,
    "Closed": 7,
}
STATUS_REV = {v: k for k, v in STATUS_MAP.items()}


def load_json(filename: str) -> dict[str, Any]:
    with open(SNAPSHOT_DIR / filename, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def eip712_schemas() -> dict[str, Any]:
    return load_json("eip712_schemas.json")


@pytest.fixture(scope="session")
def fixture_interface() -> dict[str, Any]:
    return load_json("fixture_interface.json")


@pytest.fixture(scope="session")
def core_scenarios() -> dict[str, Any]:
    return load_json("scenarios_v1_core.json")


@pytest.fixture(scope="session")
def all_scenarios() -> dict[str, Any]:
    return load_json("scenarios.json")


@pytest.fixture(scope="session")
def negative_fixtures() -> dict[str, Any]:
    return load_json("negative_fixtures.json")


@pytest.fixture(scope="session")
def deployer(accounts):
    return accounts[0]


@pytest.fixture(scope="session")
def account_by_address(accounts):
    # Test mnemonic in ape-config.yaml matches Hardhat/Anvil accounts[0..9]
    return {acc.address.lower(): acc for acc in accounts}


@pytest.fixture
def contract(deployer, project):
    return deployer.deploy(project.DeliveryReconciliation)


def sign_typed_message(
    signer_account,
    contract,
    schemas: dict[str, Any],
    primary_type: str,
    message: dict[str, Any],
    chain_id: int,
) -> tuple[int, bytes, bytes]:
    domain = {
        "name": schemas["domain"]["name"],
        "version": schemas["domain"]["version"],
        "chainId": chain_id,
        "verifyingContract": contract.address,
    }
    types = {
        "EIP712Domain": schemas["types"]["EIP712Domain"],
        primary_type: schemas["types"][primary_type],
    }
    typed_data = {
        "types": types,
        "primaryType": primary_type,
        "domain": domain,
        "message": message,
    }
    signable = encode_typed_data(full_message=typed_data)
    signed = signer_account.sign_message(signable)
    v = int(signed.v)
    if v < 27:
        v += 27
    r = bytes(signed.r).rjust(32, b"\x00")
    s = bytes(signed.s).rjust(32, b"\x00")
    return v, r, s


def build_call_args(
    contract,
    chain,
    schemas: dict[str, Any],
    iface: dict[str, Any],
    account_by_address: dict[str, Any],
    step: dict[str, Any],
    signer_override=None,
    param_overrides: dict[str, Any] | None = None,
    deadline_override: int | None = None,
) -> tuple[list[Any], Any]:
    fn_name = step["functionName"]
    params = dict(step["parameters"])
    caller = account_by_address[step["callerAddress"].lower()]

    if fn_name in iface["unsignedMethods"]:
        arg_order = iface["unsignedMethods"][fn_name]
        return [params[k] for k in arg_order], caller

    spec = iface["signedMethods"][fn_name]
    signing = step["signing"]
    primary_type = spec["primaryType"]
    expected_signer_addr = signing["expectedSignerAddress"]
    signer_acc = signer_override or account_by_address[expected_signer_addr.lower()]

    nonce = contract.getNonce(expected_signer_addr)
    now_ts = chain.pending_timestamp
    deadline = deadline_override if deadline_override is not None else now_ts + 3600

    msg_params = dict(params)
    if param_overrides:
        msg_params.update(param_overrides)

    msg = {k: msg_params[k] for k in spec["messageFieldOrder"] if k not in ("nonce", "deadline")}
    msg["nonce"] = nonce
    msg["deadline"] = deadline

    v, r, s = sign_typed_message(
        signer_account=signer_acc,
        contract=contract,
        schemas=schemas,
        primary_type=primary_type,
        message=msg,
        chain_id=chain.chain_id,
    )

    call_values = dict(params)
    call_values["nonce"] = nonce
    call_values["deadline"] = deadline
    call_values["v"] = v
    call_values["r"] = r
    call_values["s"] = s
    if "supplier" in spec["abiArgumentOrder"]:
        call_values["supplier"] = expected_signer_addr
    if "receiver" in spec["abiArgumentOrder"] and "receiver" not in params:
        call_values["receiver"] = expected_signer_addr

    args = [call_values[k] for k in spec["abiArgumentOrder"]]
    return args, caller
