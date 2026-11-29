import getpass
import json
import subprocess
import sys
from pathlib import Path
from web3 import Web3

REPO_ROOT = Path(__file__).resolve().parents[2]
BLOCKCHAIN_DIR = REPO_ROOT / "blockchain"
SHARED_DIR = REPO_ROOT / "shared"
CONTRACT_PATH = BLOCKCHAIN_DIR / "contracts" / "DeliveryReconciliation.vy"
VYPER_BIN = BLOCKCHAIN_DIR / ".venv" / "bin" / "vyper"

# Fallback public Sepolia RPCs
RPC_LIST = [
    "https://ethereum-sepolia-rpc.publicnode.com",
    "https://rpc.sepolia.org",
    "https://rpc2.sepolia.org",
    "https://1rpc.io/sepolia",
]


def get_connected_w3():
    for rpc in RPC_LIST:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout": 10}))
            if w3.is_connected():
                print(f"[+] Ket noi thanh cong toi Sepolia RPC: {rpc}")
                return w3
        except Exception:
            continue
    print("[-] Khong the ket noi toi Sepolia RPC. Vui long kiem tra lai ket noi mang!")
    sys.exit(1)


def compile_vyper():
    print("[+] Dang bien dich DeliveryReconciliation.vy bang Vyper 0.4.3...")
    cmd = [str(VYPER_BIN), "-f", "bytecode,abi", "--evm-version", "paris", str(CONTRACT_PATH)]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    lines = proc.stdout.strip().split("\n")
    bytecode = lines[0].strip()
    abi = json.loads(lines[1].strip())
    print("[+] Bien dich thanh cong!")
    return bytecode, abi


def main():
    w3 = get_connected_w3()

    print("\n--- DEPLOY SMART CONTRACT LEN SEPOLIA TESTNET ---")
    pk = getpass.getpass("Nhap/Dan Private Key cua Account 16 (an khi go, bam Enter sau khi dan): ").strip()
    if not pk:
        print("[-] Private key khong duoc de trong!")
        sys.exit(1)
    if not pk.startswith("0x"):
        pk = "0x" + pk

    try:
        account = w3.eth.account.from_key(pk)
    except Exception as e:
        print(f"[-] Private key khong hop le: {e}")
        sys.exit(1)

    balance = w3.eth.get_balance(account.address)
    balance_eth = w3.from_wei(balance, "ether")
    print(f"[+] Vi deployer: {account.address}")
    print(f"[+] So du: {balance_eth} SepoliaETH")

    if balance == 0:
        print("[-] So du SepoliaETH bang 0! Vui long nhan faucet SepoliaETH truoc khi deploy.")
        sys.exit(1)

    bytecode, abi = compile_vyper()

    print("[+] Dang tao va ky giao dich deploy...")
    contract_factory = w3.eth.contract(abi=abi, bytecode=bytecode)
    nonce = w3.eth.get_transaction_count(account.address)
    gas_price = w3.eth.gas_price

    tx = contract_factory.constructor().build_transaction({
        "from": account.address,
        "nonce": nonce,
        "gas": 3200000,
        "maxFeePerGas": int(gas_price * 1.5) + w3.to_wei(2, "gwei"),
        "maxPriorityFeePerGas": w3.to_wei(2, "gwei"),
        "chainId": 11155111,
    })

    signed_tx = account.sign_transaction(tx)
    print(f"[+] Dang gui giao dich len mang Sepolia...")
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    print(f"[+] Giao dich da gui! Tx Hash: {tx_hash.hex()}")
    print("[+] Dang cho xac nhan block tren Sepolia (khoang 12-20 giay)...")

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    contract_addr = receipt.contractAddress

    # Update shared/network_config.json
    cfg_file = SHARED_DIR / "network_config.json"
    if cfg_file.exists():
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        cfg["networks"]["sepolia"]["contractAddress"] = contract_addr
        cfg["networks"]["sepolia"]["deployTxHash"] = tx_hash.hex()
        cfg["networks"]["sepolia"]["status"] = "DEPLOYED"
        cfg["networks"]["sepolia"]["verifiedSourceUrl"] = f"https://sepolia.etherscan.io/address/{contract_addr}#code"
        cfg_file.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        print("[+] Da tu dong cap nhat dia chi vao shared/network_config.json!")

    print("\n" + "=" * 60)
    print("🎉 DEPLOY SMART CONTRACT THANH CONG!")
    print(f"📍 Dia chi Contract tren Sepolia: {contract_addr}")
    print(f"🔗 Etherscan Link: https://sepolia.etherscan.io/address/{contract_addr}")
    print(f"⛽ Gas da tieu thu: {receipt.gasUsed} gas")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
