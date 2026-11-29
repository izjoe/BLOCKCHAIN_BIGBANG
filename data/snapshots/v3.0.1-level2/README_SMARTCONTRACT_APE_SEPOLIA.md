# Quy ước tích hợp fixture v3.0.1 mức 2

- `fixture_interface.json` định nghĩa giao diện **đề xuất để TV2 đối chiếu với ABI biên dịch**. Giữ cùng tên hàm và thứ tự tham số giữa fixture runner và contract trước khi đánh dấu nghiệm thu.
- Bốn giao dịch có chữ ký là `createDeliveryWithSig`, `confirmReceiptWithSig`, `dispatchReplacementWithSig` và `confirmReplacementReceiptWithSig`. Hai bước đề xuất/chấp nhận kiểm tra vai trò theo caller. Quy ước vòng giữ **1 là đợt gốc, 2 là đợt bù**. Domain và thứ tự trường lấy từ schema.
- `parameters` chứa dữ liệu nghiệp vụ, còn `signing` chỉ cách tạo chữ ký. Runner lấy nonce hiện tại của bên được phân vai, đặt deadline theo timestamp block, ký bằng domain thực tế rồi dựng calldata theo `abiArgumentOrder`. Chỉ truyền các trường ABI khai báo, gồm `v, r, s`. Digest và chữ ký gộp dùng để đối chiếu. Với `supplier` hoặc `receiver` ngoài schema message, lấy `expectedSignerAddress`.
- Chạy từng fixture từ trạng thái độc lập. `wrongCaller` giữ chữ ký hợp lệ của bên được phân vai và chuyển giao dịch từ caller trong fixture. `wrongSigner` giữ caller đúng và ký bằng ví kiểm thử khác. `tamperAfterSigning` ký dữ liệu có override rồi gửi tham số đã sửa. `reuseSetupSignature` gửi lại đúng calldata và chữ ký đã dùng ở setup. `expiredDeadline` ký với deadline đã qua. Mỗi ca lỗi kiểm tra cả nonce và trạng thái sau giao dịch bị từ chối.
- Chữ ký mẫu trong `eip712_schemas.json` giữ nguyên để kiểm tra mật mã theo domain mẫu. Chữ ký cho từng giao dịch được sinh lúc chạy. Lấy ABI, pass/fail, receipt và thông tin Sepolia từ TV2 sau khi triển khai.

# GÓI DỮ LIỆU & TEST FIXTURE CHO TASK SMART CONTRACT, APE & SEPOLIA (`v3.0-level2`)
**Người gửi:** Phụ trách *Task Dataset, Fixture & Đặc tả dữ liệu*\
**Người nhận:** Phụ trách *Task Smart Contract, Ape & Sepolia*

## 1. Bạn nhận được những file gì trong thư mục này?
* `DATASET_SPECIFICATION.md`: Data Dictionary `17` trường chuẩn Vyper (`bytes32`, `String[32]`, `uint256`, `uint8`), máy trạng thái 8 mức gồm trạng thái mới `ReplacementDispatched (5)` và `PartialShortage (6)`.
* `eip712_schemas.json`:
  * Quy ước `round` **1-based (`uint256`)**: `1 = Đợt gốc`, `2 = Đợt bù`.
  * `domain`, `domainSeparator`, 5 Struct EIP-712 (gồm **`ReplacementDispatch`** mới cho Bước 5).
  * 4 chứng từ mẫu kèm **`canonicalJsonString`**, **`canonicalJsonBytesHex`** và `docHash`, cùng 4 `signedTestVectors` ECDSA `(v, r, s)` thật để test `ecrecover` trong Vyper.
* `scenarios_v1_core.json` (`20` ca Core `S01–S20`, **`80` calls**) & `scenarios.json` (`21` ca Mức 2, **`86` calls**, gồm ca biên `S21`).
* `negative_fixtures.json`: **`17` ca kiểm thử từ chối (`NEG-01` đến `NEG-12`)**, có đủ `initialState`, `setupSteps`, `attackStep`, `expectedErrorCode` và **`expectedPostState`** (bắt buộc trạng thái sau revert không bị biến đổi).
* `ape_gas_results.template.json`: Khuôn mẫu ghi `gasUsed` theo receipt cho 2 hàm Path A và **6 hàm Path B** (gồm `dispatchReplacementWithSig`).

## 2. Với các đầu vào này, Task Smart Contract, Ape & Sepolia dùng để làm gì?
1. **Cập nhật `DeliveryReconciliation.vy` theo giao diện Mức 2 mới:**
   * Thêm bước **Nhà cung cấp ký xuất bù (`dispatchReplacementWithSig`)** chuyển `ReplacementAccepted -> ReplacementDispatched` (`round = 2`).
   * Lưu tách riêng **`proposedReplacementQty`**, **`dispatchedReplacementQty`** (bắt buộc `== proposedReplacementQty`) và **`confirmedReplacementQty`** (giới hạn `<= dispatchedReplacementQty`).
   * Với `S21`, cho phép `confirmReplacementReceiptWithSig(…) với actualReceivedQty = 3` chuyển sang **`PartialShortage`** với `remainingShortage = 2` (không revert, không đóng `Closed`).
2. **Đồng bộ EIP-712 & Test Vector:**
   * Đối chiếu `ecrecover` cho cả `DeliveryDispatch`, `ReceivingReport`, `ReplacementDispatch` (`round=2`) và `ReplacementReceipt` (`round=2`) khớp byte-by-byte với 4 vector trong `eip712_schemas.json`.
3. **Chạy lại kiểm thử Ape cho Core (`80` txs), `S21` (`6` txs) và `17` ca lỗi:**
   * Khẳng định pass/fail từng ca, trạng thái và event phát ra thực tế, đếm đúng số giao dịch, kiểm tra bất biến state sau `ape.reverts` và ghi `receipt.gas_used` vào `ape_gas_results.json`.

## 3. Đầu ra cần trả lại cho các Task khác
* **Gửi *Task Dataset, Fixture & Đặc tả dữ liệu* & *Task Scope & Báo cáo*:** File **`ape_gas_results.json`** đã điền đủ số liệu thật + log pass/fail Ape để cập nhật bảng đối sánh Python vs Ape và vẽ biểu đồ gas.
* **Gửi *Task DApp & Workflow* & *Task Demo, README & Slide*:** ABI Vyper mới nhất, commit/repo code contract + script Ape, địa chỉ contract Sepolia, link verified Etherscan và tx hash minh chứng.
