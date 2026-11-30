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
# Windows: .venv\Scripts\vyper.exe · macOS/Linux: .venv/bin/vyper
_VENV = BLOCKCHAIN_DIR / ".venv"
VYPER_BIN = next((p for p in [_VENV / "Scripts" / "vyper.exe", _VENV / "bin" / "vyper"] if p.exists()), _VENV / "bin" / "vyper")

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

    # Ước lượng gas từ chính mạng Sepolia (+25%), KHÔNG để cố định
    est = contract_factory.constructor().estimate_gas({"from": account.address})
    gas_limit = int(est * 1.10)
    # Phí theo base fee thực tế của mạng; tip thấp vì Sepolia ít cạnh tranh
    base_fee = w3.eth.get_block("latest")["baseFeePerGas"]
    priority = w3.to_wei(0.2, "gwei")
    max_fee = base_fee * 2 + priority
    print(f"[+] Base fee: {w3.from_wei(base_fee, 'gwei')} gwei, tip: 0.2 gwei")
    print(f"[+] Gas uoc luong: {est:,} -> gas limit: {gas_limit:,}")
    print(f"[+] Phi toi da: {w3.from_wei(gas_limit * max_fee, 'ether')} SepoliaETH")
    if balance < gas_limit * max_fee:
        print("[-] So du khong du de tra phi toi da. Xin them SepoliaETH roi chay lai.")
        sys.exit(1)

    tx = contract_factory.constructor().build_transaction({
        "from": account.address,
        "nonce": nonce,
        "gas": gas_limit,
        "maxFeePerGas": max_fee,
        "maxPriorityFeePerGas": priority,
        "chainId": 11155111,
    })

    signed_tx = account.sign_transaction(tx)
    print(f"[+] Dang gui giao dich len mang Sepolia...")
    tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
    tx_hash_hex = w3.to_hex(tx_hash)  # luôn có tiền tố 0x
    print(f"[+] Giao dich da gui! Tx Hash: {tx_hash_hex}")
    print("[+] Dang cho xac nhan block tren Sepolia (khoang 12-20 giay)...")

    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=600)
    contract_addr = receipt.contractAddress

    # KIỂM TRA KẾT QUẢ THẬT — deploy fail thì dừng, không ghi config
    if receipt.status != 1 or not contract_addr or len(w3.eth.get_code(contract_addr)) == 0:
        print(f"[-] DEPLOY THAT BAI: status={receipt.status}, gasUsed={receipt.gasUsed:,}/{gas_limit:,}")
        print(f"[-] Xem: https://sepolia.etherscan.io/tx/{tx_hash_hex}")
        print("[-] KHONG cap nhat shared/network_config.json.")
        sys.exit(1)

    # Update shared/network_config.json
    cfg_file = SHARED_DIR / "network_config.json"
    if cfg_file.exists():
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        cfg["networks"]["sepolia"]["contractAddress"] = contract_addr
        cfg["networks"]["sepolia"]["deployTxHash"] = tx_hash_hex
        cfg["networks"]["sepolia"]["deployBlock"] = receipt.blockNumber
        cfg["networks"]["sepolia"]["deployer"] = account.address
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
