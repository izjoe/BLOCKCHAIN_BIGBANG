# BÁO CÁO BÀN GIAO SỐ LIỆU & PHÂN TÍCH DỮ LIỆU CHO TV1 (`v3.0.1-level2`)

**Người bàn giao:** TV3 (Dataset, Fixture & Data Analytics)  
**Người nhận:** TV1 – Phạm Ngọc Thiện (Nhóm trưởng · Báo cáo & Phạm vi)  
**Phiên bản dữ liệu:** `v3.0.1-level2` (`seed = 20260355`, chuẩn `Keccak-256`, `Vyper 0.4.3 + Ape 0.8.55 + EIP-712`)

> [!IMPORTANT]
> **Lưu ý phương pháp bộ kiểm thử:** Tỷ lệ **50% phiếu giao thiếu** (`10/20` phiếu trong Core `S01–S20`) là **tỷ lệ cân bằng được nhóm chủ động thiết kế** để đánh giá đối xứng cả hai nhánh Path A (giao đủ) và Path B (giao bù), **không phản ánh tỷ lệ sai hỏng thực tế trong công nghiệp**.  
> **Phân tách số liệu:** Thống kê SKU chính chỉ tính trên **Core `S01–S20` (20 phiếu, 80 giao dịch)**; ca biên **`S21` (1 phiếu, 6 giao dịch, `PartialShortage`)** được trình bày tách riêng. Số **70 lượt gọi** thuộc gói mô phỏng cũ `v2.2` (5 bước). Kết quả mô phỏng Python và kết quả chạy Ape được tách riêng và đối chiếu với receipt thực tế trong [ape_test_report.json](../blockchain/reports/ape_test_report.json) và [ape_gas_results.json](../shared/ape_gas_results.json).

---

## 1. Danh mục tệp CSV, biểu đồ và JSON bàn giao

| Loại giao phẩm | Đường dẫn | Nội dung |
|---|---|---|
| **CSV Core `S01–S20`** | [scenarios_core_summary.csv](outputs/scenarios_core_summary.csv) | 20 ca Core (10 Path A × 2 txs + 10 Path B × 6 txs = **80 txs**) |
| **CSV Boundary `S21` riêng** | [boundary_s21_summary.csv](outputs/boundary_s21_summary.csv) | Ca biên `S21` tách riêng (`100/95/5/5/3` → thiếu `2`, `PartialShortage`, **6 txs**) |
| **CSV Thiếu theo SKU (Core)** | [sku_shortage_summary_core.csv](outputs/sku_shortage_summary_core.csv) | Số phiếu thiếu và lượng thiếu theo 10 SKU tính riêng trên `S01–S20` |
| **CSV Tổng hợp theo đơn vị** | [unit_totals_core.csv](outputs/unit_totals_core.csv) | Tổng hợp lượng giao/thiếu nhóm theo cùng đơn vị đếm (`BOARD`, `PCS`, `REEL`, `SHEET`, `SPOOL`, `UNIT`) |
| **CSV Giao dịch & Gas Path A/B** | [path_gas_comparison.csv](outputs/path_gas_comparison.csv) | Đối chiếu số giao dịch và `gasUsed` từng hàm từ [shared/ape_gas_results.json](../shared/ape_gas_results.json) |
| **JSON Tổng hợp Analytics** | [analytics_summary.json](outputs/analytics_summary.json) | Toàn bộ chỉ số Core `S01–S20`, `S21` riêng và Gas Ape đã đồng bộ |
| **Log chạy lại Python v3.0.1** | [python_simulation_report.json](outputs/python_simulation_report.json), [python_negative_report.json](outputs/python_negative_report.json) | Kết quả chạy lại mô phỏng Python `21/21` ca (`86` calls) và `17/17` ca lỗi revert |
| **5 Biểu đồ PNG (300 DPI)** | [shortage_by_sku.png](outputs/charts/shortage_by_sku.png), [discrepancy_rate_distribution.png](outputs/charts/discrepancy_rate_distribution.png), [shortage_and_replacement_burden.png](outputs/charts/shortage_and_replacement_burden.png), [transaction_breakdown.png](outputs/charts/transaction_breakdown.png), [gas_cost_by_path.png](outputs/charts/gas_cost_by_path.png) | Biểu đồ Core `S01–S20`, `S21` tách riêng, phân bố giao dịch (80 + 6) và biểu đồ Gas Ape |

---

## 2. Thống kê số phiếu thiếu và lượng thiếu theo SKU — Core v3.0.1 (`S01–S20`)

*Tính từ [scenarios_core_summary.csv](outputs/scenarios_core_summary.csv) và [sku_shortage_summary_core.csv](outputs/sku_shortage_summary_core.csv) (**chỉ gồm 20 ca Core `S01–S20`**, không gộp `S21`).*

| Mã SKU | Đơn vị | Tổng phiếu | Phiếu đủ | Phiếu thiếu | Tổng xuất | Tổng nhận R1 | Lượng thiếu ban đầu | Tỷ lệ thiếu (%) | Đã bù xác nhận | Thiếu còn đọng |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ALUM-SHEET-2MM` | `SHEET` | 2 | 1 | 1 | 450 | 414 | 36 | 8.00% | 36 | 0 |
| `BEARING-608ZZ` | `PCS` | 1 | 1 | 0 | 250 | 250 | 0 | 0.00% | 0 | 0 |
| `CAPACITOR-100UF` | `PCS` | 2 | 1 | 1 | 400 | 399 | 1 | 0.25% | 1 | 0 |
| `COPPER-WIRE-AWG14` | `SPOOL` | 2 | 1 | 1 | 370 | 358 | 12 | 3.24% | 12 | 0 |
| `PCB-MCU-STM32` | `BOARD` | 3 | 1 | 2 | 450 | 368 | 82 | 18.22% | 82 | 0 |
| `RESISTOR-10K-0805` | `REEL` | 3 | 1 | 2 | 1,650 | 1,634 | 16 | 0.97% | 16 | 0 |
| `RUBBER-O-RING-50` | `PCS` | 1 | 1 | 0 | 800 | 800 | 0 | 0.00% | 0 | 0 |
| `SENSOR-TEMP-PT100` | `UNIT` | 1 | 1 | 0 | 400 | 400 | 0 | 0.00% | 0 | 0 |
| `STEEL-BOLT-M8` | `PCS` | 2 | 1 | 1 | 200 | 195 | 5 | 2.50% | 5 | 0 |
| `VALVE-PNEU-24V` | `UNIT` | 3 | 1 | 2 | 1,120 | 960 | 160 | 14.29% | 160 | 0 |
| **Tổng số phiếu Core (`S01–S20`)** | **—** | **20** | **10 (50%)** | **10 (50%)** | *Không gộp khác đơn vị* | *Không gộp khác đơn vị* | *Xem bảng theo đơn vị dưới* | **—** | *Khép đủ 100%* | **0** |

### Tổng hợp lượng giao và lượng thiếu theo cùng đơn vị đếm (Core `S01–S20`)

Theo quy ước trong [agent.md](../agent.md#đánh-giá-và-data-analytics), chỉ cộng gộp số lượng có cùng đơn vị đếm từ [unit_totals_core.csv](outputs/unit_totals_core.csv):

| Đơn vị đếm | Số SKU | Số phiếu (`thiếu/tổng`) | Tổng xuất | Tổng nhận R1 | Lượng thiếu ban đầu | Tỷ lệ thiếu theo đơn vị |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `PCS` | 4 | 2 / 6 | 1,650 | 1,644 | 6 | 0.36% |
| `UNIT` | 2 | 2 / 4 | 1,520 | 1,360 | 160 | 10.53% |
| `BOARD` | 1 | 2 / 3 | 450 | 368 | 82 | 18.22% |
| `REEL` | 1 | 2 / 3 | 1,650 | 1,634 | 16 | 0.97% |
| `SHEET` | 1 | 1 / 2 | 450 | 414 | 36 | 8.00% |
| `SPOOL` | 1 | 1 / 2 | 370 | 358 | 12 | 3.24% |

### Ca biên trình bày riêng: `S21` (`PartialShortage`)

*Trích từ [boundary_s21_summary.csv](outputs/boundary_s21_summary.csv); tách riêng khỏi thống kê Core `S01–S20`.*

| Scenario | SKU (`Unit`) | Xuất gốc | Nhận R1 | Thiếu ban đầu | Đề xuất bù | Ký xuất bù | Thực nhận bù | Thiếu còn đọng | Giao dịch | Trạng thái cuối |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `S21` | `STEEL-BOLT-M8` (`PCS`) | 100 | 95 | 5 (5.00%) | 5 | 5 | 3 | **2** | **6 txs** | `PartialShortage` |

---

## 3. Bảng Input / Output theo quy trình 6 bước (`v3.0.1-level2`)

Đặc tả đầy đủ 17 trường dữ liệu nằm tại [DATASET_SPECIFICATION.md](snapshots/v3.0.1-level2/DATASET_SPECIFICATION.md) và [fixture_interface.json](snapshots/v3.0.1-level2/fixture_interface.json).

| Bước | Hàm & Quyền gọi | Input chính (On-chain + EIP-712) | Output & Biến lưu trữ cập nhật | Trạng thái sau & Event |
| :---: | :--- | :--- | :--- | :--- |
| **1** | `createDeliveryWithSig` (`Supplier`) | `deliveryId`, `receiver`, `itemCode`, `shippedQty > 0`, `docHash`, `nonce`, `deadline`, `(v, r, s)` (`DeliveryDispatch`) | Lưu `shippedQty`, `dispatchDocHash`, `remainingShortage = shippedQty`, `nonces[supplier] += 1` | `Created (1)` · `DeliveryCreated` |
| **2** | `confirmReceiptWithSig` (`Receiver`) | `deliveryId`, `receivedQty <= shippedQty`, `round = 1`, `docHash`, `nonce`, `deadline`, `(v, r, s)` (`ReceivingReport`) | Lưu `receivedQty`, `receiptDocHashes[0]`, `remainingShortage = shippedQty - receivedQty`, `nonces[receiver] += 1` | `Closed (7)` nếu đủ (`DeliveryClosed`) · `Received (2)` nếu thiếu (`ReceiptConfirmed`) |
| **3** | `proposeReplacement` (`Supplier`) | `deliveryId`, `proposedQty == shippedQty - receivedQty`, `docHash` | Lưu `proposedReplacementQty`, `proposalDocHash` | `ReplacementProposed (3)` · `ReplacementProposed` |
| **4** | `acceptReplacement` (`Receiver`) | `deliveryId` | Xác nhận chấp thuận đề xuất bù của `supplier` | `ReplacementAccepted (4)` · `ReplacementAccepted` |
| **5** | `dispatchReplacementWithSig` (`Supplier`) | `deliveryId`, `dispatchedQty == proposedReplacementQty`, `round = 2`, `docHash`, `nonce`, `deadline`, `(v, r, s)` (`ReplacementDispatch`) | Lưu `dispatchedReplacementQty`, `dispatchReplacementDocHash`, `nonces[supplier] += 1` | `ReplacementDispatched (5)` · `ReplacementDispatched` |
| **6** | `confirmReplacementReceiptWithSig` (`Receiver`) | `deliveryId`, `actualReceivedQty <= dispatchedReplacementQty`, `round = 2`, `docHash`, `nonce`, `deadline`, `(v, r, s)` (`ReplacementReceipt`) | Lưu `confirmedReplacementQty`, `receiptDocHashes[1]`, `remainingShortage = shippedQty - (receivedQty + confirmedReplacementQty)`, `nonces[receiver] += 1` | `Closed (7)` nếu bù đủ (`DeliveryClosed`) · `PartialShortage (6)` nếu còn thiếu (`PartialReplacementReceived`) |

---

## 4. Bảng giao dịch và Gas theo Path A / Path B / S21 (từ `shared/ape_gas_results.json`)

*Số liệu đo thực tế bởi TV2 trên ApeWorX (`eth-ape 0.8.55`, `Vyper 0.4.3`, EVM `paris`, `eth-tester`, `chainId=1337`). Chi tiết nằm trong [shared/ape_gas_results.json](../shared/ape_gas_results.json), [blockchain/reports/ape_test_report.json](../blockchain/reports/ape_test_report.json) và [path_gas_comparison.csv](outputs/path_gas_comparison.csv). Gas triển khai hợp đồng (`deployGasUsed = 2,903,356`) được tách riêng khỏi gas thực thi theo phiếu.*

| Chỉ số so sánh | Core Path A (Giao đủ, `S01–S10`) | Core Path B (Giao bù, `S11–S20`) | Boundary `S21` riêng (Bù thiếu, giữ mở) |
| :--- | :---: | :---: | :---: |
| **Số phiếu** | `10` phiếu (`50%` thiết kế) | `10` phiếu (`50%` thiết kế) | `1` phiếu (tách riêng) |
| **Số giao dịch / phiếu** | **2 txs** | **6 txs** (gấp `3.0x`) | **6 txs** |
| **Tổng số giao dịch** | **20 txs** (Core) | **60 txs** (Core) | **6 txs** (`S21`) |
| **Trạng thái kết thúc** | `Closed` (`10/10`) | `Closed` (`10/10`) | `PartialShortage` (`remainingShortage = 2`) |
| **Bước 1 · `createDeliveryWithSig`** | `257,215` gas | `255,495` gas | `272,565` gas |
| **Bước 2 · `confirmReceiptWithSig`** | `115,645` gas | `114,184` gas | `135,791` gas |
| **Bước 3 · `proposeReplacement`** | *—* | `103,844` gas | `103,849` gas |
| **Bước 4 · `acceptReplacement`** | *—* | `62,632` gas | `62,634` gas |
| **Bước 5 · `dispatchReplacementWithSig`** | *—* | `114,919` gas | `114,913` gas |
| **Bước 6 · `confirmReplacementReceiptWithSig`** | *—* | `113,544` gas | `118,344` gas |
| **Tổng Gas trung bình / phiếu (`ape_gas_results.json`)** | **`372,860` gas** | **`764,618` gas** *(mean theo từng ca trong `ape_test_report.json`: `764,617`)* | **`808,096` gas** |

---

## 5. Kết quả kiểm thử: Mô phỏng Python v3.0.1 vs Ape Framework

| Bộ kiểm thử | Mô phỏng Python v3.0.1 *(Đã chạy lại trên fixture `v3.0.1-level2`)* | Ape Framework / Vyper 0.4.3 *(Đã nghiệm thu)* |
| :--- | :--- | :--- |
| **Core `S01–S20`** | **20/20 PASSED** — **80/80 lượt gọi** (`20` Path A + `60` Path B), `Closed` 20/20 ([python_simulation_report.json](outputs/python_simulation_report.json)) | **20/20 PASSED** — **80/80 giao dịch** (`20` Path A + `60` Path B), khớp state & event ([ape_test_report.json](../blockchain/reports/ape_test_report.json)) |
| **Boundary `S21` riêng** | **1/1 PASSED** — **6/6 lượt gọi**, `PartialShortage`, `remainingShortage = 2` ([python_simulation_report.json](outputs/python_simulation_report.json)) | **1/1 PASSED** — **6/6 giao dịch**, `PartialShortage`, `remainingShortage = 2`, `808,096` gas ([ape_test_report.json](../blockchain/reports/ape_test_report.json)) |
| **Ca lỗi (`NEG-01`..`NEG-12`)** | **17/17 REVERTED** đúng mã `ERR_*`, giữ nguyên `expectedPostState` & `nonce` ([python_negative_report.json](outputs/python_negative_report.json)) | **17/17 REVERTED** đúng mã `ERR_*`, bất biến state & `nonce` ([ape_test_report.json](../blockchain/reports/ape_test_report.json)) |
| **Mật mã & Test Vector EIP-712** | **4/4 chứng từ canonical JSON** + **4/4 vector ký ECDSA** khớp `crypto_eip712.py` | **4/4 chứng từ** + `DOMAIN_SEPARATOR` + **4/4 `ecrecover` Vyper** passed ([ape_test_report.json](../blockchain/reports/ape_test_report.json)) |
| **Ghi chú bộ cũ `v2.2`** | *Số **70 lượt gọi** (`20` Path A + `50` Path B) là kết quả bộ mô phỏng cũ 5 bước `v2.2` trước khi bổ sung `dispatchReplacementWithSig`.* | *Mạng triển khai thực tế & tx hash minh chứng Anvil/Sepolia xem tại [network_config.json](../shared/network_config.json).* |
