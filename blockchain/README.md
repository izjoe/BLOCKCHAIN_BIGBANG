# Smart Contract, Ape và Sepolia (TV2)

Module triển khai hợp đồng thông minh đối chiếu giao nhận mức 2 (`DeliveryReconciliation.vy`), bộ kiểm thử Ape cho gói fixture `v3.0.1-level2`, đo lường `gasUsed` từ receipt và kịch bản triển khai Sepolia.

## 1. Môi trường & Cấu hình biên dịch

- **Python:** 3.14.0 (`blockchain/.venv`)
- **Framework:** `eth-ape 0.8.55`, `ape-vyper 0.8.13`, `pytest 8.4.2`, `eth-account 0.13.7`
- **Compiler:** `vyper 0.4.3`
- **EVM target:** `paris` (cấu hình trong [ape-config.yaml](ape-config.yaml))
- **Mạng cục bộ:** `eth-tester` (`chainId = 1337`, mnemonic chuẩn Hardhat/Anvil trong [ape-config.yaml](ape-config.yaml))

### Cài đặt từ checkout sạch

```bash
cd blockchain
python3 -m venv .venv
./.venv/bin/pip install eth-ape ape-vyper vyper eth-account pytest
./.venv/bin/python -c "import vvm; vvm.install_vyper('0.4.3')"
```

## 2. Giao diện hợp đồng đã chốt (`DeliveryReconciliation.vy`)

### Trạng thái (`uint8`)
`0: Unset`, `1: Created`, `2: Received`, `3: ReplacementProposed`, `4: ReplacementAccepted`, `5: ReplacementDispatched`, `6: PartialShortage`, `7: Closed`.

### Danh sách hàm nghiệp vụ, tham số và quyền gọi

| Bước | Hàm | Tham số ABI | Quyền gọi & Ký EIP-712 |
| :--- | :--- | :--- | :--- |
| 1 | `createDeliveryWithSig` | `(deliveryId, receiver, itemCode, shippedQty, docHash, nonce, deadline, supplier, v, r, s)` | `supplier` (caller = signer, `DeliveryDispatch`) |
| 2 | `confirmReceiptWithSig` | `(deliveryId, receivedQty, round, docHash, nonce, deadline, receiver, v, r, s)` | `receiver` (caller = signer, `ReceivingReport`, `round = 1`) |
| 3 | `proposeReplacement` | `(deliveryId, proposedQty, docHash)` | `supplier` (caller) |
| 4 | `acceptReplacement` | `(deliveryId)` | `receiver` (caller) |
| 5 | `dispatchReplacementWithSig` | `(deliveryId, dispatchedQty, round, docHash, nonce, deadline, v, r, s)` | `supplier` (caller = signer, `ReplacementDispatch`, `round = 2`) |
| 6 | `confirmReplacementReceiptWithSig` | `(deliveryId, actualReceivedQty, round, docHash, nonce, deadline, v, r, s)` | `receiver` (caller = signer, `ReplacementReceipt`, `round = 2`) |

Hàm đọc hỗ trợ: `getDelivery(deliveryId)`, `getNonce(signer)`, `DOMAIN_SEPARATOR()`, `computeDomainSeparator(chain_id, verifying_contract)`, `recoverSignerForDomain(...)`.

### Sự kiện (`Events`)
`DeliveryCreated`, `ReceiptConfirmed`, `ReplacementProposed`, `ReplacementAccepted`, `ReplacementDispatched`, `PartialReplacementReceived`, `DeliveryClosed`.

## 3. Lệnh kiểm thử, xuất ABI & đo Gas

```bash
cd blockchain

# 1. Biên dịch hợp đồng
./.venv/bin/ape compile

# 2. Chạy toàn bộ kiểm thử (EIP-712 vectors, Core S01-S20, S21, 17 ca lỗi)
./.venv/bin/ape test -v -W ignore::DeprecationWarning

# 3. Xuất ABI, bảng đo gas (ape_gas_results.json) và báo cáo chi tiết
./.venv/bin/ape run export_artifacts_and_gas
```

### Kết quả kiểm thử & đo Gas đã xác nhận (`v3.0.1-level2`)

- **Kiểm thử tự động (`ape test -v`):** **6/6 passed**
  - `test_canonical_document_hashes`: 4/4 chứng từ khớp Keccak-256.
  - `test_domain_separator_matches_schema`: khớp `0x6c48f2a7...e6ce`.
  - `test_signed_test_vectors_ecrecover_in_vyper`: 4/4 vector EIP-712 (`DeliveryDispatch`, `ReceivingReport`, `ReplacementDispatch`, `ReplacementReceipt`) khớp `ecrecover` trong Vyper.
  - `test_core_scenarios_s01_to_s20`: **20/20 ca (80 giao dịch: 20 Path A + 60 Path B)** pass 100%.
  - `test_boundary_scenario_s21`: **6 giao dịch** kết thúc ở `PartialShortage`, `remainingShortage = 2`.
  - `test_negative_fixtures_all_17`: **17/17 ca lỗi (`NEG-01`..`NEG-12`)** revert đúng mã lỗi, giữ nguyên `expectedPostState` và `nonce`.
- **Gas triển khai (`deployGasUsed`):** `2,903,356` gas
- **Gas trung bình Path A (2 giao dịch):** `createDeliveryWithSig` = `257,215`, `confirmReceiptWithSig` = `115,645` (tổng luồng: `372,860`).
- **Gas trung bình Path B (6 giao dịch):** `createDeliveryWithSig` = `255,495`, `confirmReceiptWithSig` = `114,184`, `proposeReplacement` = `103,844`, `acceptReplacement` = `62,632`, `dispatchReplacementWithSig` = `114,919`, `confirmReplacementReceiptWithSig` = `113,544` (trung bình theo phiếu: `764,617` gas/phiếu).

## 4. Triển khai Anvil (`chainId = 31337`) cho TV4

1. Khởi chạy node Anvil cục bộ (terminal riêng):
   ```bash
   anvil --chain-id 31337 --host 127.0.0.1 --port 8545
   ```
2. Deploy hợp đồng lên Anvil (tự động ghi `contractAddress` và `deployTxHash` vào [network_config.json](../shared/network_config.json)):
   ```bash
   cd blockchain
   ./.venv/bin/ape run deploy --network http://127.0.0.1:8545
   ```
3. (Tuỳ chọn) Chạy các giao dịch mẫu `S01`, `S11`, `S21` và 1 ca lỗi (`NEG-DEMO-WRONG-CALLER`) trên Anvil:
   ```bash
   ./.venv/bin/ape run demo_sepolia --network http://127.0.0.1:8545
   ```

Thông tin Anvil đã xác nhận trong [network_config.json](../shared/network_config.json):
- **RPC URL:** `http://127.0.0.1:8545` (`chainId = 31337`)
- **Contract Address:** `0x5FbDB2315678afecb367f032d93F642f64180aa3`
- **Deploy Tx Hash:** `0x03b3c44655b2a038fdc6dcb87fd92fd3f9103d5b9509ccbf7fd31de419bb7788`
- **Địa chỉ ví công khai theo vai trò:**
  - `deployer`: `0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266`
  - `supplier`: `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`
  - `receiver`: `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`
  - `unrelated`: `0x90F79bf6EB2c4f870365E785982E1f101E93b906`
- **Minh chứng ca bị từ chối (`NEG-DEMO-WRONG-CALLER`):**
  - Mạng: `anvil (chainId=31337)`
  - Hành động: Ví `unrelated` (`0x90F7...b906`) gọi `confirmReceiptWithSig` trên phiếu đang ở trạng thái `Created`
  - Mã lỗi kỳ vọng: `ERR_UNAUTHORIZED_CALLER`
  - Lỗi thực tế: `ERR_UNAUTHORIZED_CALLER: Caller is not designated receiver`
  - Tx Hash (revert on-chain, `status=0`, `gasUsed=61002`): `0xdb998f0e559e510c0fa13fa95aaaa9f52f4bf526abaa194655f9a48044e79d8d` (chi tiết trong [demo_rejected_tx_anvil.json](reports/demo_rejected_tx_anvil.json))

## 5. Triển khai và xác minh mã nguồn trên Sepolia

1. Cài plugin mạng & explorer (nếu chưa có):
   ```bash
   ./.venv/bin/ape plugins install alchemy etherscan
   ```
2. Cấu hình biến môi trường và tài khoản Ape:
   ```bash
   export WEB3_ALCHEMY_API_KEY="<your-alchemy-key>"
   export ETHERSCAN_API_KEY="<your-etherscan-key>"
   export APE_ACCOUNT_ALIAS="<your-ape-account-alias>"
   ./.venv/bin/ape accounts import "$APE_ACCOUNT_ALIAS"
   ```
3. Triển khai lên Sepolia (tự động cập nhật [network_config.json](../shared/network_config.json)):
   ```bash
   ./.venv/bin/ape run deploy --network ethereum:sepolia:alchemy
   ```
4. Xác minh mã nguồn trên Sepolia Etherscan:
   ```bash
   ./.venv/bin/ape etherscan verify DeliveryReconciliation --network ethereum:sepolia:alchemy
   ```
5. Chạy giao dịch minh chứng `S01`, `S11`, `S21` và ca lỗi `NEG-DEMO-WRONG-CALLER` trên Sepolia:
   ```bash
   export APE_SUPPLIER_ALIAS="<your-supplier-alias>"
   export APE_RECEIVER_ALIAS="<your-receiver-alias>"
   export APE_UNRELATED_ALIAS="<your-unrelated-alias>"
   ./.venv/bin/ape run demo_sepolia --network ethereum:sepolia:alchemy
   ```

## 6. Giao phẩm bàn giao trong `shared/` và `blockchain/reports/`

- [DeliveryReconciliation.abi.json](../shared/DeliveryReconciliation.abi.json) — ABI biên dịch cho TV3 và TV4.
- [ape_gas_results.json](../shared/ape_gas_results.json) — Kết quả đo gas chuẩn hóa cho TV1 và TV3.
- [network_config.json](../shared/network_config.json) — Cấu hình mạng local/Anvil/Sepolia, `roleAddresses`, `demoTxHashes`, `rejectedDemoTx` cho TV4 và TV5.
- [ape_test_report.json](reports/ape_test_report.json) — Log chi tiết từng giao dịch, sự kiện, gasUsed và lý do từ chối của 17 ca lỗi.
- [demo_rejected_tx_anvil.json](reports/demo_rejected_tx_anvil.json) — Minh chứng ca bị từ chối trong demo Anvil (`NEG-DEMO-WRONG-CALLER`).
