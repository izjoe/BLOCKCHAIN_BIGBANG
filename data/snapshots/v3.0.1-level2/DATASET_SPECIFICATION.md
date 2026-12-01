# Quy ước tích hợp fixture v3.0.1 mức 2

- `fixture_interface.json` định nghĩa giao diện **đề xuất để TV2 đối chiếu với ABI biên dịch**. Giữ cùng tên hàm và thứ tự tham số giữa fixture runner và contract trước khi đánh dấu nghiệm thu.
- Bốn giao dịch có chữ ký là `createDeliveryWithSig`, `confirmReceiptWithSig`, `dispatchReplacementWithSig` và `confirmReplacementReceiptWithSig`. Hai bước đề xuất/chấp nhận kiểm tra vai trò theo caller. Quy ước vòng giữ **1 là đợt gốc, 2 là đợt bù**. Domain và thứ tự trường lấy từ schema.
- `parameters` chứa dữ liệu nghiệp vụ, còn `signing` chỉ cách tạo chữ ký. Runner lấy nonce hiện tại của bên được phân vai, đặt deadline theo timestamp block, ký bằng domain thực tế rồi dựng calldata theo `abiArgumentOrder`. Chỉ truyền các trường ABI khai báo, gồm `v, r, s`. Digest và chữ ký gộp dùng để đối chiếu. Với `supplier` hoặc `receiver` ngoài schema message, lấy `expectedSignerAddress`.
- Chạy từng fixture từ trạng thái độc lập. `wrongCaller` giữ chữ ký hợp lệ của bên được phân vai và chuyển giao dịch từ caller trong fixture. `wrongSigner` giữ caller đúng và ký bằng ví kiểm thử khác. `tamperAfterSigning` ký dữ liệu có override rồi gửi tham số đã sửa. `reuseSetupSignature` gửi lại đúng calldata và chữ ký đã dùng ở setup. `expiredDeadline` ký với deadline đã qua. Mỗi ca lỗi kiểm tra cả nonce và trạng thái sau giao dịch bị từ chối.
- Chữ ký mẫu trong `eip712_schemas.json` giữ nguyên để kiểm tra mật mã theo domain mẫu. Chữ ký cho từng giao dịch được sinh lúc chạy. Lấy ABI, pass/fail, receipt và thông tin Sepolia từ TV2 sau khi triển khai.

# ĐẶC TẢ DỮ LIỆU, SCHEMA EIP-712 & BỘ KIỂM THỬ MỨC 2 (`v3.0-level2`)

**Dự án:** Smart Contract-based Delivery Reconciliation for Manufacturing Supply Chains\
**Nhóm thực hiện:** Nhóm 04 – BIGBANG | **Học phần:** IS355 – Công nghệ Blockchain & Ứng dụng (UIT VNU-HCM)\
**Phạm vi:** Mức 2 (*Single-SKU per Delivery + Single Replacement Policy + Signed Replacement Dispatch + Data Analytics*)\
**Task phụ trách tài liệu:** *Task Dataset, Fixture & Đặc tả dữ liệu*\
**Dùng chung cho:** *Task Smart Contract, Ape & Sepolia*, *Task DApp & Workflow*, *Task Scope & Báo cáo*, *Task Demo, README & Slide*

---

## 1. TỔNG QUAN PHẠM VI & TRUY XUẤT MÃ TÁI LẬP (ĐẦU VIỆC 5)

Bộ dữ liệu `v3.0.0-level2` chuẩn hóa toàn bộ cấu trúc theo góp ý chốt giao diện Mức 2, bổ sung bước **Nhà cung cấp ký và ghi nhận xuất bù (`dispatchReplacementWithSig`)** nằm sau `acceptReplacement` và trước `confirmReplacementReceipt`:

* **Bộ Core Level-2 (`scenarios_v1_core.json`, `S01–S20`, 20 ca — 80 lượt gọi):**
  * **10 ca Giao đủ – Path A (`S01–S10`):** `2` giao dịch/ca (`createDelivery` $\rightarrow$ `confirmReceipt`), tổng `20` lượt gọi.
  * **10 ca Giao thiếu – Path B (`S11–S20`):** `6` giao dịch/ca (`createDelivery` $\rightarrow$ `confirmReceipt` $\rightarrow$ `proposeReplacement` $\rightarrow$ `acceptReplacement` $\rightarrow$ `dispatchReplacementWithSig` $\rightarrow$ `confirmReplacementReceipt`), tổng `60` lượt gọi.
  * **Tổng Core Level-2:** $20 + 60 = 80$ lượt gọi hợp đồng (nếu mỗi bước là một giao dịch on-chain).
* **Ca biên tách riêng (`S21`, 1 ca — 6 lượt gọi):** Giữ tách biệt khỏi bảng/biểu đồ thống kê chính của `S01–S20` để minh họa trường hợp **bù chưa đủ và giữ phiếu mở (`PartialShortage`)** sau khi đã có bước ký xuất bù.
* **Bộ ca lỗi & kiểm tra hậu trạng thái (`negative_fixtures.json`, 17 ca):** Gồm đầy đủ `NEG-01` đến `NEG-12`, bổ sung các ca cho bước ký xuất bù mới (`NEG-04C`, `NEG-05B`, `NEG-07B`, `NEG-12`), cập nhật `NEG-03B` so với `dispatchedReplacementQty`, và kiểm tra `expectedPostState` sau revert.

### Thông tin truy xuất nguồn & Lệnh chạy tái lập

| Hạng mục | Giá trị hiện tại |
| :--- | :--- |
| **Thư mục mã tái lập trong repo** | `data/scripts/` (đã đưa vào repo Git của nhóm; xem [data/README.md](../../README.md)) |
| **Trình sinh trung tâm** | [data/scripts/generate_dataset.py](../../scripts/generate_dataset.py) |
| **Mật mã & EIP-712 thuần Python** | [data/scripts/crypto_eip712.py](../../scripts/crypto_eip712.py) |
| **Máy trạng thái giả lập Vyper** | [data/scripts/contract_sim.py](../../scripts/contract_sim.py) |
| **Script kiểm tra luồng hợp lệ** | [data/scripts/simulate_dataset.py](../../scripts/simulate_dataset.py) |
| **Script kiểm tra ca lỗi + hậu trạng thái** | [data/scripts/test_negative_fixtures.py](../../scripts/test_negative_fixtures.py) |
| **Script thống kê & vẽ biểu đồ** | [data/scripts/analytics.py](../../scripts/analytics.py) |
| **Báo cáo Ape & Gas đã đồng bộ** | [ape_test_report.json](../../../blockchain/reports/ape_test_report.json) (**80** giao dịch Core + **6** giao dịch S21 + **17/17** ca lỗi revert) · [ape_gas_results.json](../../../shared/ape_gas_results.json) |
| **Log chạy lại mô phỏng Python v3.0.1** | [python_simulation_report.json](../../outputs/python_simulation_report.json) (**20/20** Core = **80** lượt gọi, **1/1** S21 = **6** lượt gọi; số *70 lượt gọi* thuộc bộ `v2.2` cũ) |

```bash
# Chạy từ thư mục gốc repo sau khi checkout sạch (chỉ dùng stdlib Python >= 3.9):
# 1. Tự kiểm tra bộ mật mã EIP-712, ECDSA (secp256k1 low-S) & ecrecover
python3 data/scripts/crypto_eip712.py

# 2. Sinh lại đồng bộ fixture từ Seed 20260355 và đối khớp snapshot v3.0.1-level2
python3 data/scripts/generate_dataset.py --verify-snapshot

# 3. Chạy kiểm tra bộ Core S01–S20 (20/20 ca, 80 lượt gọi) và bản gộp S01–S21 (21/21 ca, 86 lượt gọi)
python3 data/scripts/simulate_dataset.py --core-only
python3 data/scripts/simulate_dataset.py --report-out data/outputs/python_simulation_report.json

# 4. Chạy kiểm tra 17/17 ca lỗi + xác minh trạng thái sau khi từ chối (Post-Revert State)
python3 data/scripts/test_negative_fixtures.py --report-out data/outputs/python_negative_report.json

# 5. Xuất lại bảng CSV theo SKU Core (S01–S20), S21 riêng & analytics_summary.json
python3 data/scripts/analytics.py --skip-charts
```

---

## 2. CÁCH SINH DỮ LIỆU & QUY TẮC HASH (KECCAK-256)

1. **Seed cố định:** `DATASET_SEED = 20260355` (truyền vào `random.Random(20260355)` trong `generate_level2_scenario_definitions()`). Mọi lần chạy `generate_dataset.py` đều cho ra kết quả khớp từng bit.
2. **Danh mục 10 mã SKU công nghiệp (`SKU_CATALOG`):** `STEEL-BOLT-M8` (PCS), `ALUM-SHEET-2MM` (SHEET), `PCB-MCU-STM32` (BOARD), `BEARING-608ZZ` (PCS), `RUBBER-O-RING-50` (PCS), `VALVE-PNEU-24V` (UNIT), `COPPER-WIRE-AWG14` (SPOOL), `SENSOR-TEMP-PT100` (UNIT), `RESISTOR-10K-0805` (REEL), `CAPACITOR-100UF` (PCS).
3. **Quy tắc chọn SKU và sinh số lượng theo nhóm:**
   * **`S01–S10` (Complete Delivery – Path A):** `S01` cố định là ca chuẩn `STEEL-BOLT-M8` (`100/100`). 9 mã SKU còn lại được xáo trộn ngẫu nhiên theo seed; sản lượng chọn không lặp từ tập `[120, 150, 200, 250, 300, 400, 500, 800, 1000]` với `receivedQty = shippedQty`.
   * **`S11–S16` (Standard Shortage – Path B):** `S11` cố định là ca chuẩn `STEEL-BOLT-M8` (`100` xuất / `95` nhận đợt 1, thiếu `5%`). `S12–S16` lấy 5 SKU khác nhau ngẫu nhiên gán vào các lô `[150, 200, 250, 300, 500]` cùng 5 tỷ lệ thiếu xáo trộn `[0.05, 0.08, 0.10, 0.12, 0.16]`. Đề xuất bù = ký xuất bù = thực nhận bù = `shippedQty - receivedQty`.
   * **`S17–S18` (Severe Shortage – Zero Receipt – Path B):** Chọn ngẫu nhiên 2 SKU từ `["PCB-MCU-STM32", "VALVE-PNEU-24V", "SENSOR-TEMP-PT100"]` và 2 sản lượng từ `[50, 80, 100, 120]`, đặt `receivedQty = 0` (`S17`: `50/0`, `S18`: `120/0`).
   * **`S19–S20` (Marginal Shortage – Short 1 – Path B):** Chọn ngẫu nhiên 2 SKU từ `["STEEL-BOLT-M8", "RESISTOR-10K-0805", "CAPACITOR-100UF"]`, sản lượng `[100, 500]`, đặt `receivedQty = shippedQty - 1` (`S19`: `100/99`, `S20`: `500/499`).
   * **`S21` (Boundary Case – Tách riêng):** Ca định nghĩa tường minh `STEEL-BOLT-M8`, `100` xuất / `95` nhận R1 / `5` đề xuất bù / `5` ký xuất bù / `3` thực nhận bù $\rightarrow$ còn thiếu `2` (`PartialShortage`).
4. **Quy tắc sinh `deliveryId` (thống nhất 100% dùng Keccak-256, không dùng SHA-256):**
   $$\text{deliveryId} = \text{keccak256}\big(\text{utf8}(\texttt{"BIGBANG-IS355-DELIVERY-\{scenarioId\}-\{itemCode\}-\{batchNum:04d\}"})\big) \rightarrow \texttt{bytes32}$$
5. **Quy tắc băm chứng từ canonical JSON (`docHash`):**
   * Chuẩn hóa JSON theo thứ tự khóa tăng dần, không khoảng trắng thừa, giữ UTF-8 nguyên bản:\
     `canonicalJsonBytes = utf8(json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False))`
   * Mã băm đưa lên chuỗi: `docHash = keccak256(canonicalJsonBytes) -> bytes32`.
   * File [`eip712_schemas.json`](eip712_schemas.json) lưu đồng thời cả chuỗi `canonicalJsonString`, mảng byte `canonicalJsonBytesHex` và `docHash` để *Task Smart Contract, Ape & Sepolia* và *Task DApp & Workflow* kiểm tra chéo từng byte.

---

## 3. DATA DICTIONARY (17 TRƯỜNG), QUY ƯỚC VÒNG GIAO & MÁY TRẠNG THÁI

### 3.1. Quy ước số vòng giao (`roundConvention`)

Thống nhất dùng chỉ số **1-based (`uint256`)** xuyên suốt từ trình sinh Python, hợp đồng Vyper, kịch bản kiểm thử Ape đến giao diện ký EIP-712 trên DApp:
* `round = 1`: Đợt xuất giao hàng gốc (`DeliveryDispatch` / `GoodsDispatchNote`) và kiểm đếm nhập kho lần đầu (`ReceivingReport` / `WarehouseIntakeReport`).
* `round = 2`: Đợt nhà cung cấp ký xuất hàng bù (`ReplacementDispatch` / `ReplacementDispatchNote`) và kiểm đếm thực nhận hàng bù tại kho (`ReplacementReceipt` / `ReplacementIntakeReport`).

### 3.2. Bảng từ điển dữ liệu (`DATA_DICTIONARY` — 17 trường)

| Trường dữ liệu | Kiểu EVM / Vyper | Đơn vị | Ràng buộc bắt buộc | Ý nghĩa nghiệp vụ |
| :--- | :--- | :--- | :--- | :--- |
| `deliveryId` | `bytes32` / `bytes32` | 32-byte Keccak-256 | Duy nhất; `!= 0x00..00` | Khóa chính bản ghi trong `HashMap[bytes32, Delivery]`. |
| `supplier` | `address` / `address` | 20-byte EVM address | `!= empty(address)` | Địa chỉ ví Nhà cung cấp (ký xuất gốc & ký xuất bù). |
| `receiver` | `address` / `address` | 20-byte EVM address | `!= empty(address)`; `!= supplier` | Địa chỉ ví Kho nhà máy (ký xác nhận nhập hàng). |
| `itemCode` | `string` / `String[32]` | Mã SKU ASCII | `1 <= len(bytes) <= 32` | Mã linh kiện đơn nhất của phiếu giao (Mức 2). |
| `shippedQty` | `uint256` / `uint256` | Đơn vị hàng | `shippedQty > 0`; bất biến | Số lượng giao gốc Nhà cung cấp cam kết xuất kho. |
| `receivedQty` | `uint256` / `uint256` | Đơn vị hàng | `0 <= receivedQty <= shippedQty`; bất biến | Số lượng thực kiểm đếm tại kho ở Vòng 1. |
| `proposedReplacementQty` | `uint256` / `uint256` | Đơn vị hàng | `1 <= proposedQty <= (shippedQty - receivedQty)` | Số lượng đề xuất giao bù (lưu tách biệt). |
| `dispatchedReplacementQty` | `uint256` / `uint256` | Đơn vị hàng | `== proposedReplacementQty` sau khi `ReplacementAccepted` | Số lượng xuất bù do Nhà cung cấp ký EIP-712 ở Bước 5 (lưu tách biệt). |
| `confirmedReplacementQty` | `uint256` / `uint256` | Đơn vị hàng | `0 <= actualReceivedQty <= dispatchedReplacementQty` | Số lượng kho thực nhận ở đợt bù ở Bước 6 (lưu tách biệt). |
| `remainingShortage` | `uint256` / `uint256` | Đơn vị hàng | `shippedQty - (receivedQty + confirmedReplacementQty)` | Số còn thiếu chưa khép; `== 0` khi và chỉ khi `Closed`. |
| `dispatchDocHash` | `bytes32` / `bytes32` | 32-byte Keccak-256 | `keccak256(canonical UTF-8 JSON)` | Dấu vân tay chứng từ Phiếu xuất kho Vòng 1. |
| `dispatchReplacementDocHash` | `bytes32` / `bytes32` | 32-byte Keccak-256 | `keccak256(canonical UTF-8 JSON)` | Dấu vân tay Phiếu ký xuất bù Vòng 2 (*mới ở v3.0*). |
| `receiptDocHash` | `bytes32` / `bytes32` | 32-byte Keccak-256 | `keccak256(canonical UTF-8 JSON)` | Dấu vân tay Biên bản nhập kho (Vòng 1 hoặc Vòng 2). |
| `round` | `uint256` / `uint256` | Chỉ số 1-based | `1` (gốc) hoặc `2` (bù) | Định danh đợt giao trong payload EIP-712. |
| `nonce` | `uint256` / `uint256` | Số nguyên tăng dần | `== nonces[signer]` trên chuỗi | Chống phát lại chữ ký EIP-712 (Replay Attack). |
| `deadline` | `uint256` / `uint256` | UNIX timestamp (s) | `0` (gọi trực tiếp) hoặc `block.timestamp <= deadline` | Hạn hiệu lực của chữ ký EIP-712. |
| `status` | `uint8` / `uint8` | Enum ID (`0..7`) | `0:Unset, 1:Created, 2:Received, 3:ReplacementProposed, 4:ReplacementAccepted, 5:ReplacementDispatched, 6:PartialShortage, 7:Closed` | Trạng thái máy trạng thái hữu hạn trên hợp đồng. |

### 3.3. Lưu đồ chuyển trạng thái Path A (2 bước) & Path B (6 bước)

```text
[Unset (0)]
   │ 1. createDelivery / createDeliveryWithSig (Supplier)
   ▼
[Created (1)]
   │ 2. confirmReceipt / confirmReceiptWithSig (Receiver)
   ├── receivedQty == shippedQty ──────────────────────────────► [Closed (7)]  (Path A = 2 calls)
   └── receivedQty < shippedQty
          ▼
      [Received (2)]
          │ 3. proposeReplacement (Supplier)
          ▼
      [ReplacementProposed (3)]
          │ 4. acceptReplacement (Receiver)
          ▼
      [ReplacementAccepted (4)]
          │ 5. dispatchReplacementWithSig (Supplier, round=2, EIP-712)   ◄── BƯỚC MỚI v3.0
          ▼
      [ReplacementDispatched (5)]
          │ 6. confirmReplacementReceipt (Receiver, bound <= dispatchedReplacementQty)
          ├── (receivedQty + confirmedReplacementQty == shippedQty) ──► [Closed (7)]         (Path B = 6 calls)
          └── (receivedQty + confirmedReplacementQty <  shippedQty) ──► [PartialShortage (6)] (Giữ mở, S21)
```

---

## 4. DÒNG MẪU TỪNG BƯỚC CHO CA BIÊN `S21` (`100 / 95 / 5 / 5 / 3` $\rightarrow$ CÒN THIẾU `2`)

Ví dụ chuẩn `S21` (`STEEL-BOLT-M8`, `deliveryId = 0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b`) đi qua **đủ 6 bước giao dịch** và kết thúc ở trạng thái mở **`PartialShortage`**:

| Bước | Hàm gọi & Vai trò | Dữ liệu đầu vào chính | Trạng thái sau | Sự kiện & Chỉ số lưu tách biệt |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `createDelivery` (`Supplier`) | `shippedQty = 100`, `docHash = 0xe4fa...a273` (`GDN-2026-S21`) | `Created` | `DeliveryCreated`; `shippedQty=100` |
| **2** | `confirmReceipt` (`Receiver`) | `receivedQty = 95`, `docHash = 0x5563...380e` (`WIR-2026-S21-R1`) | `Received` | `ReceiptConfirmed`; `receivedQty=95` (thiếu `5`) |
| **3** | `proposeReplacement` (`Supplier`) | `proposedQty = 5`, `docHash` đề xuất bù | `ReplacementProposed` | `ReplacementProposed`; `proposedReplacementQty=5` |
| **4** | `acceptReplacement` (`Receiver`) | `deliveryId` | `ReplacementAccepted` | `ReplacementAccepted`; sẵn sàng chờ xuất bù |
| **5** | `dispatchReplacementWithSig` (`Supplier`) | `dispatchedQty = 5`, `round = 2`, `docHash = 0xb726...3574`, `nonce = 0`, chữ ký `(v, r, s)` | `ReplacementDispatched` | `ReplacementDispatched`; `dispatchedReplacementQty=5`, `nonces[supplier] -> 1` |
| **6** | `confirmReplacementReceipt` (`Receiver`) | `actualReceivedQty = 3`, `docHash = 0xb9f7...1255` (`WIR-2026-S21-R2`) | `PartialShortage` | `PartialReplacementReceived`; `confirmedReplacementQty=3`, tổng nhận `98`, **`remainingShortage=2`** |

* Nếu Nhà cung cấp thử gọi `proposeReplacement` lần 2 trên `S21` đang ở trạng thái `PartialShortage`, hợp đồng sẽ từ chối theo ca lỗi `NEG-11` (`ERR_SECOND_REPLACEMENT_NOT_ALLOWED`).

---

## 5. DANH MỤC 17 CA LỖI, BẢO MẬT & KIỂM TRA HẬU TRẠNG THÁI (`NEG-01` .. `NEG-12`)

Toàn bộ `17` ca trong [`negative_fixtures.json`](negative_fixtures.json) đều ghi rõ `initialState`, `attackStep`, `expectedErrorCode`, `expectedRevertReason` và **`expectedPostState`** (bắt buộc trạng thái & số lượng sau revert giữ nguyên như trước khi tấn công):

| Fixture ID | Tên ca lỗi / tấn công | Trạng thái ban đầu | Hàm & Dữ liệu gửi sai | Mã lỗi & Lý do từ chối | Trạng thái sau revert (`expectedPostState`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `NEG-01` | Duplicate Delivery ID | `Created` (`S01`) | `createDelivery` trùng `deliveryId` S01 | `ERR_DUPLICATE_ID`: Delivery ID already exists | Giữ `Created`, `shipped=100` |
| `NEG-02` | Zero Shipped Quantity | `Unset` | `createDeliveryWithSig(shippedQty=0)` | `ERR_ZERO_SHIPMENT`: shippedQty must be greater than zero | Giữ `Unset` |
| `NEG-03A` | Overdelivery on Initial Intake | `Created` (`shipped=100`) | `confirmReceiptWithSig(receivedQty=120)` | `ERR_OVERDELIVERY`: receivedQty cannot exceed shippedQty | Giữ `Created`, `received=0` |
| `NEG-03B` | **Overdelivery on Replacement Intake** *(Cập nhật v3.0)* | `ReplacementDispatched` (`proposed=5, dispatched=5`) | `confirmReplacementReceipt(actualReceivedQty=6)` | `ERR_OVERDELIVERY`: actualReceivedQty (`6`) exceeds `dispatchedReplacementQty` (`5`) | Giữ `ReplacementDispatched`, `dispatched=5, confirmed=0` |
| `NEG-04A` | Unauthorized Third Party Caller | `Created` | `confirmReceipt` từ ví thứ 3 (`0x90F7...`) | `ERR_UNAUTHORIZED_CALLER`: Caller is not designated receiver | Giữ `Created`, `received=0` |
| `NEG-04B` | Cross-Role Call (Supplier calls Receiver fn) | `Created` | `confirmReceipt` từ ví `Supplier` | `ERR_UNAUTHORIZED_CALLER`: Caller is not designated receiver | Giữ `Created`, `received=0` |
| `NEG-04C` | **Wrong Role Calls Replacement Dispatch** *(Mới v3.0)* | `ReplacementAccepted` | `dispatchReplacement` từ ví `Receiver` | `ERR_UNAUTHORIZED_CALLER`: Caller is not designated supplier | Giữ `ReplacementAccepted`, `dispatched=0` |
| `NEG-05A` | Invalid State Order (Accept Before Propose) | `Received` | `acceptReplacement` khi chưa `proposeReplacement` | `ERR_INVALID_STATE_ORDER`: Expected `ReplacementProposed` | Giữ `Received`, `proposed=0` |
| `NEG-05B` | **Confirm Receipt Before Dispatch** *(Mới v3.0)* | `ReplacementAccepted` (`dispatched=0`) | `confirmReplacementReceipt` trước khi ký xuất bù | `ERR_INVALID_STATE_ORDER`: Invalid state `ReplacementAccepted`, expected `ReplacementDispatched` | Giữ `ReplacementAccepted`, `dispatched=0, confirmed=0` |
| `NEG-06` | Modify Closed Delivery Record | `Closed` (`S01`) | `proposeReplacement` trên đơn đã đóng | `ERR_MUTATION_ON_CLOSED`: Cannot modify a closed delivery record | Giữ `Closed`, mọi qty giữ nguyên |
| `NEG-07A` | Forged EIP-712 Signature (Initial Dispatch) | `Unset` | `createDeliveryWithSig` ký bằng khóa kẻ gian | `ERR_INVALID_SIGNATURE`: ecrecover recovered wrong signer | Giữ `Unset` |
| `NEG-07B` | **Forged EIP-712 Replacement Dispatch Sig** *(Mới v3.0)* | `ReplacementAccepted` | `dispatchReplacementWithSig` ký bằng khóa `0x7c85...` | `ERR_INVALID_SIGNATURE`: ecrecover recovered wrong signer | Giữ `ReplacementAccepted`, `dispatched=0` |
| `NEG-08` | Tampered Payload Post-Signing | `Unset` | `createDeliveryWithSig`: sig hợp lệ cho `100`, payload sửa thành `50` | `ERR_INVALID_SIGNATURE`: EIP-712 digest mismatch | Giữ `Unset` |
| `NEG-09` | EIP-712 Signature Replay Attack | `Created` (`nonce=1`) | `createDeliveryWithSig` dùng lại `nonce=0` | `ERR_SIGNATURE_REPLAY`: Nonce mismatch (`expected 1, got 0`) | Giữ `Created`, `shipped=100` |
| `NEG-10` | Expired EIP-712 Deadline | `Unset` | `createDeliveryWithSig` (`deadline=1700000000 < block.timestamp=1796000000`) | `ERR_DEADLINE_EXPIRED`: EIP-712 signature deadline has expired | Giữ `Unset` |
| `NEG-11` | Second Replacement Round Rejected | `PartialShortage` (`S21`) | `proposeReplacement` lần 2 cho `remainingShortage=2` | `ERR_SECOND_REPLACEMENT_NOT_ALLOWED`: Single-replacement policy | Giữ `PartialShortage`, `proposed=5, dispatched=5, confirmed=3` |
| `NEG-12` | **Dispatched Qty Differs From Accepted Proposal** *(Mới v3.0)* | `ReplacementAccepted` (`proposed=5`) | `dispatchReplacementWithSig(dispatchedQty=4 != 5)` | `ERR_DISPATCH_QTY_MISMATCH`: `dispatchedQty (4)` must match accepted `proposedReplacementQty (5)` | Giữ `ReplacementAccepted`, `dispatched=0` |

---

## 6. SCHEMA EIP-712 THỐNG NHẤT, TEST VECTOR KÝ & MA TRẬN CHỨNG TỪ

Toàn bộ cấu hình chuẩn dùng chung nằm trong [`dataset/03_negative_and_eip712_fixtures/eip712_schemas.json`](eip712_schemas.json):

### 6.1. `EIP712Domain` & 5 kiểu dữ liệu có cấu trúc

* **`domain`:** `{"name": "DeliveryReconciliation", "version": "1.0", "chainId": 31337, "verifyingContract": "0x5FbDB2315678afecb367f032d93F642f64180aa3"}`
* **`domainSeparator`:** `0x6c48f2a77ac52cb5ff7f3022bf58c13e5e8d2b33feda21498a7ecc69e5e0e6ce`
* **Tài khoản mẫu (Ape / Anvil):**
  * `Supplier`: `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`
  * `Receiver`: `0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC`
  * `Unauthorized`: `0x90F79bf6EB2c4f870365E785982E1f101E93b906`
* **Các struct EIP-712:**
  1. `DeliveryDispatch(bytes32 deliveryId,address receiver,string itemCode,uint256 shippedQty,bytes32 docHash,uint256 nonce,uint256 deadline)`
  2. `ReceivingReport(bytes32 deliveryId,uint256 receivedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)` (`round = 1`)
  3. `ReplacementProposal(bytes32 deliveryId,uint256 proposedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)` (`round = 2`)
  4. **`ReplacementDispatch(bytes32 deliveryId,uint256 dispatchedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)`** (`round = 2` — *mới bổ sung*)
  5. `ReplacementReceipt(bytes32 deliveryId,uint256 actualReceivedQty,uint256 round,bytes32 docHash,uint256 nonce,uint256 deadline)` (`round = 2`)

### 6.2. Chứng từ mẫu & Test Vector đã ký thật cho `S21`

File `eip712_schemas.json` cung cấp trọn bộ 4 chứng từ canonical JSON + `canonicalJsonBytesHex` + `docHash` và 4 vector đã ký ECDSA `(v, r, s)`. Nổi bật là vector cho **bước ký xuất bù mới (`ReplacementDispatch`, `round = 2`)**:

* **Chuỗi JSON chuẩn hóa (`replacementDispatchNoteRound2`):**
  ```json
  {"dispatchedQty":5,"documentNumber":"RDN-2026-S21-R2","documentType":"ReplacementDispatchNote","itemCode":"STEEL-BOLT-M8","linkedDeliveryId":"0xefefe232a1a4859031699258fd60896df8d4b7cbfa880b7c3a44ce3a27e1733b","round":2,"supplierAddress":"0x70997970C51812dc3A010C7d01b50e0d17dc79C8","unit":"PCS"}
  ```
* **`docHash` (`dispatchReplacementDocHash`):** `0xb72676fb14fcc3414a055c16f248ae836b411c9497da74f85d236bfb3dad3574` *(bytes UTF-8 đầy đủ nằm tại `canonicalJsonBytesHex` trong `eip712_schemas.json`)*
* **Message ký (`ReplacementDispatch`):** `deliveryId = 0xefefe232...733b`, `dispatchedQty = 5`, `round = 2`, `docHash = 0xb726...3574`, `nonce = 0`, `deadline = 1893456000`
* **Kết quả hash & chữ ký ECDSA (Signer `0x70997970C51812dc3A010C7d01b50e0d17dc79C8`):**
  * `structHash`: `0xd0e0ddc68bfe8dabe15226379253fb451a76c327c60526603a3984877b7f7740`
  * `eip712Digest`: `0x18bd8da57f71fc459187ddab593609f7c23e6a4dca55c645c28c91643e4c772e`
  * `signature (65B)`: `0x3d0571091ae23434c418407f9665b6783c17041db1f92c708439bda21076c5722b69bc0b9b92a7e98f6e5a651774b610f3621013874982987011de7dd2cfa65d1c` (`v=28`)

### 6.3. Bảng phân định trách nhiệm chứng từ (Lập – Ký – Gửi – Lưu)

| Bước | Tên chứng từ | Chủ thể chịu trách nhiệm số liệu | Lập chứng từ | Ký EIP-712 | Gửi giao dịch | Lưu trữ & Trường đối chiếu |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Bước 1 (Vòng 1)** | Phiếu xuất kho (`GoodsDispatchNote`) | Nhà cung ứng chịu trách nhiệm `shippedQty` | Điều vận Nhà cung ứng | Ví Supplier (`DeliveryDispatch`) | Supplier / DApp (`createDelivery*`) | On-chain: `shippedQty` + **`dispatchDocHash`**; Off-chain: ERP Supplier |
| **Bước 2 (Vòng 1)** | Biên bản kiểm đếm Đợt 1 (`WarehouseIntakeReport`) | Kho nhà máy chịu trách nhiệm `receivedQty` | Kiểm đếm viên Kho | Ví Receiver (`ReceivingReport`, `round=1`) | Kho / DApp (`confirmReceipt*`) | On-chain: `receivedQty` + **`receiptDocHashes[0]`**; Off-chain: Lưu Kho |
| **Bước 3 (Vòng 2)** | Đề xuất bù hàng (`ReplenishmentProposal`) | Nhà cung ứng đề xuất `proposedQty` | Điều phối Nhà cung ứng | Ví Supplier (`proposeReplacement`) | Supplier (`proposeReplacement`) | On-chain: `proposedReplacementQty` (lưu tách biệt) + `proposalDocHash` |
| **Bước 5 (Vòng 2 — Mới)** | **Phiếu ký xuất bù (`ReplacementDispatchNote`)** | Nhà cung ứng ký nhận số xuất bù khớp lượng duyệt (`dispatchedQty`) | Điều vận Nhà cung ứng | **Ví Supplier (`ReplacementDispatch`, `round=2`)** | Supplier / Relayer (`dispatchReplacementWithSig`) | On-chain: **`dispatchedReplacementQty`** + **`dispatchReplacementDocHash`** |
| **Bước 6 (Vòng 2)** | Biên bản thực nhận đợt bù (`ReplacementIntakeReport`) | Kho nhà máy chịu trách nhiệm `actualReceivedQty` | Kiểm đếm viên Kho | Ví Receiver (`ReplacementReceipt`, `round=2`) | Kho (`confirmReplacementReceipt`) | On-chain: **`confirmedReplacementQty`** + **`receiptDocHashes[1]`** + `status` |
