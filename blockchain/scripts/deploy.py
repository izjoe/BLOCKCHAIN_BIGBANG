import json
import os
from pathlib import Path

from ape import accounts, chain, project

REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_DIR = REPO_ROOT / "shared"


def main():
    alias = os.environ.get("APE_ACCOUNT_ALIAS")
    if alias:
        deployer = accounts.load(alias)
    else:
        deployer = accounts.test_accounts[0]

    print(f"Deploying DeliveryReconciliation on chainId={chain.chain_id} from {deployer.address}...")
    contract = deployer.deploy(project.DeliveryReconciliation)
    deploy_receipt = contract.creation_metadata.receipt if contract.creation_metadata else chain.history[-1]
    print(f"Deployed at: {contract.address}")
    print(f"Tx hash: {deploy_receipt.txn_hash}")
    print(f"Deploy gasUsed: {deploy_receipt.gas_used}")
    print(f"DOMAIN_SEPARATOR: {contract.DOMAIN_SEPARATOR().hex()}")

    net_cfg_path = SHARED_DIR / "network_config.json"
    if net_cfg_path.exists():
        cfg = json.loads(net_cfg_path.read_text(encoding="utf-8"))
        if chain.chain_id == 31337:
            cfg["networks"]["anvil"]["contractAddress"] = contract.address
            cfg["networks"]["anvil"]["deployTxHash"] = deploy_receipt.txn_hash
            cfg["networks"]["anvil"]["rpcUrl"] = "http://127.0.0.1:8545"
            cfg["networks"]["anvil"]["status"] = "DEPLOYED"
            net_cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
            print(f"Updated {net_cfg_path} with Anvil (31337) deployment info.")
        elif chain.chain_id == 11155111:
            cfg["networks"]["sepolia"]["contractAddress"] = contract.address
            cfg["networks"]["sepolia"]["verifiedSourceUrl"] = (
                f"https://sepolia.etherscan.io/address/{contract.address}#code"
            )
            cfg["networks"]["sepolia"]["deployTxHash"] = deploy_receipt.txn_hash
            cfg["networks"]["sepolia"]["status"] = "DEPLOYED"
            net_cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
            print(f"Updated {net_cfg_path} with Sepolia deployment info.")
