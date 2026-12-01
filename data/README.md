# Dataset và Data Analytics (TV3)

TV3 phụ trách trình sinh Python, schema EIP-712, bộ fixture `v3.0.1-level2`, kiểm chứng mô phỏng Python và phân tích dữ liệu bàn giao cho TV1. Quy ước chung và tiêu chí nghiệm thu nằm tại [agent.md](../agent.md#dataset-và-nghiệm-thu).

- **Core `S01–S20`:** Seed `20260355`, gồm **10 ca giao đủ (Path A, 2 tx/ca = 20 txs)** và **10 ca giao thiếu (Path B, 6 tx/ca = 60 txs)**, tổng **80 giao dịch Core**. Tỷ lệ 50% phiếu thiếu là tỷ lệ cân bằng do thiết kế bộ kiểm thử.
- **Ca biên `S21` (tách riêng):** Xuất 100, nhận R1 95, đề xuất và ký xuất bù 5, thực nhận bù 3 → còn thiếu 2, trạng thái `PartialShortage` (**6 giao dịch**).
- **Bộ ca lỗi:** **17 ca từ chối (`NEG-01`..`NEG-12`)** kiểm tra revert `ERR_*`, bất biến `expectedPostState` và nonce không đổi.
- **Lưu ý phiên bản cũ:** Số **70 lượt gọi** (20 Path A + 50 Path B) thuộc gói mô phỏng cũ `v2.2` (luồng 5 bước chưa có `dispatchReplacementWithSig`). Bản hiện hành `v3.0.1-level2` có **80 giao dịch Core và 6 giao dịch S21** (tổng **86 giao dịch**).

## Cấu trúc thư mục `data/`

| Đường dẫn | Nội dung |
|---|---|
| [scripts/crypto_eip712.py](scripts/crypto_eip712.py) | Keccak-256, ECDSA secp256k1 (RFC 6979 + low-S) và EIP-712 thuần Python (không cần thư viện ngoài) |
| [scripts/contract_sim.py](scripts/contract_sim.py) | Máy trạng thái giả lập `DeliveryReconciliation.vy` (`v3.0.1-level2`, 8 trạng thái, 16 mã lỗi `ERR_*`) |
| [scripts/generate_dataset.py](scripts/generate_dataset.py) | Trình sinh dữ liệu từ seed `20260355` và kiểm tra đối khớp với snapshot `v3.0.1-level2` |
| [scripts/simulate_dataset.py](scripts/simulate_dataset.py) | Script mô phỏng luồng hợp lệ Core `S01–S20` (80 calls) và Full `S01–S21` (86 calls) |
| [scripts/test_negative_fixtures.py](scripts/test_negative_fixtures.py) | Script kiểm tra 17/17 ca lỗi revert và bất biến hậu trạng thái |
| [scripts/analytics.py](scripts/analytics.py) | Xuất CSV, JSON tổng hợp (Core riêng `S01–S20`, `S21` riêng) và 5 biểu đồ PNG 300 DPI |
| [snapshots/v3.0.1-level2/](snapshots/v3.0.1-level2/README_SMARTCONTRACT_APE_SEPOLIA.md) | Snapshot JSON đã đóng băng dùng cho Ape, DApp và báo cáo |
| [outputs/](outputs/analytics_summary.json) | CSV, JSON, log chạy lại mô phỏng Python v3.0.1 và 5 biểu đồ PNG 300 DPI |
| [TV1_REPORT_HANDOVER.md](TV1_REPORT_HANDOVER.md) | Tài liệu bàn giao số liệu đầy đủ cho TV1 (SKU Core, S21 riêng, I/O, Path A/B & gas Ape) |

## Lệnh tái lập từ checkout sạch

Các script sinh dữ liệu, kiểm chứng mật mã, mô phỏng hợp đồng, kiểm thử ca lỗi và xuất CSV chỉ dùng **thư viện chuẩn Python (`>= 3.9`)**, chạy trực tiếp từ thư mục gốc repo sau khi clone:

```bash
# 1. Kiểm tra bộ mật mã Keccak-256, 4 chứng từ canonical JSON và 4 test vector EIP-712
python3 data/scripts/crypto_eip712.py

# 2. Tái sinh toàn bộ fixture từ seed 20260355 (ra data/generated/v3.0.1-level2/) và đối khớp snapshot
python3 data/scripts/generate_dataset.py --verify-snapshot

# 3. Chạy lại mô phỏng Python v3.0.1 cho Core S01–S20 (80 lượt gọi) và S01–S21 (86 lượt gọi)
python3 data/scripts/simulate_dataset.py --core-only
python3 data/scripts/simulate_dataset.py --report-out data/outputs/python_simulation_report.json

# 4. Kiểm tra 17/17 ca lỗi (revert đúng mã ERR_*, giữ nguyên state & nonce)
python3 data/scripts/test_negative_fixtures.py --report-out data/outputs/python_negative_report.json

# 5. Xuất lại toàn bộ CSV & analytics_summary.json (không cần matplotlib)
python3 data/scripts/analytics.py --skip-charts
```

### Tái tạo 5 biểu đồ PNG 300 DPI (tuỳ chọn)

Nếu muốn vẽ lại 5 biểu đồ PNG trong `data/outputs/charts/` (hiện đã xuất sẵn và commit trong repo):

```bash
python3 -m venv data/.venv
data/.venv/bin/pip install -r data/requirements.txt
data/.venv/bin/python data/scripts/analytics.py
```

## Kết quả kiểm thử đã xác nhận (`v3.0.1-level2`)

| Kênh kiểm chứng | Phạm vi & Số giao dịch | Trạng thái | Nguồn minh chứng |
|---|---|---|---|
| **Mô phỏng Python v3.0.1** | Core `S01–S20`: **20/20 ca (80 lượt gọi)**; `S21`: **1/1 ca (6 lượt gọi)**; Neg: **17/17 revert** | **PASSED** | [python_simulation_report.json](outputs/python_simulation_report.json), [python_negative_report.json](outputs/python_negative_report.json) |
| **Ape Framework (`eth-tester`, Vyper 0.4.3)** | **6/6 test suites**, Core **80 giao dịch** (20 Path A + 60 Path B), `S21` **6 giao dịch** (`PartialShortage`, thiếu 2), **17/17 ca lỗi revert** | **PASSED** | [ape_test_report.json](../blockchain/reports/ape_test_report.json) |
| **Đo Gas Ape (`receipt.gasUsed`)** | Deploy: `2,903,356`; Path A avg: `372,860` gas; Path B avg: `764,618` gas (mean chính xác `764,617`); `S21`: `808,096` gas | **SYNCED** | [ape_gas_results.json](../shared/ape_gas_results.json) |
| **ABI & Triển khai Anvil / Sepolia** | ABI chuẩn hóa; Anvil (`chainId=31337`) + minh chứng `NEG-DEMO-WRONG-CALLER`; Sepolia verified (`0xF9336EA26c7B4CDc4083De34C70bb46F37c06375`) | **DEPLOYED** | [DeliveryReconciliation.abi.json](../shared/DeliveryReconciliation.abi.json), [network_config.json](../shared/network_config.json) |
