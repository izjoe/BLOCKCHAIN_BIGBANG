# BIGBANG IS355 Delivery Reconciliation

**A Smart Contract Prototype for Delivery Quantity Discrepancy Reconciliation** là đồ án mức 2 của nhóm **BIGBANG**, lớp **IS355.R11.CTTT.1**, Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin, ĐHQG-HCM. Đồ án thực hiện từ tháng 10 đến tháng 12/2026.

Nguyên mẫu dùng hợp đồng Vyper để đối chiếu số lượng nhà cung cấp khai xuất với số lượng kho xác nhận thực nhận. Mỗi phiếu có một nhà cung cấp, một kho nhận, một SKU với đơn vị cố định và tối đa một đợt giao bù. Hợp đồng đóng phiếu khi tổng thực nhận bằng số xuất ban đầu.

## Mục tiêu và phạm vi

- Mô hình hóa phiếu giao và các trạng thái đối chiếu, từ khai xuất đến đóng phiếu hoặc chuyển sang theo dõi thủ công.
- Xác minh khai báo EIP-712, kiểm tra quyền của bên gọi và bên ký, kiểm tra nonce, hạn chữ ký và thứ tự nghiệp vụ.
- Phân tích số phiếu thiếu, lượng thiếu theo SKU và đơn vị, số giao dịch và gas của từng luồng bằng fixture tổng hợp và receipt Ape.

Số xuất ban đầu phải là số nguyên dương. Kho có thể xác nhận thực nhận bằng 0. Lượng đề xuất bù phải bằng toàn bộ lượng thiếu ban đầu. Phạm vi Level 2 giới hạn ở đối chiếu số lượng giữa hai bên. Các tình huống ngoài phạm vi gồm giao thừa, hàng hỏng hoặc trả lại, nhiều SKU trên một phiếu, quy đổi đơn vị, nhiều đợt bù, vận tải, phân xử, thanh toán và tích hợp ERP/IoT.

## Luồng nghiệp vụ

| Bước | Bên thực hiện | Hàm hợp đồng | Khai báo EIP-712 | Trạng thái sau bước |
|---|---|---|---|---|
| 1. Khai xuất | Nhà cung cấp | `createDeliveryWithSig` | `DeliveryDispatch` | `Created` |
| 2. Xác nhận thực nhận lần đầu | Kho nhận | `confirmReceiptWithSig` | `ReceivingReport` | `Closed` nếu đủ, `Received` nếu thiếu |
| 3. Đề xuất bù toàn bộ lượng thiếu | Nhà cung cấp | `proposeReplacement` | — | `ReplacementProposed` |
| 4. Chấp nhận đề xuất | Kho nhận | `acceptReplacement` | — | `ReplacementAccepted` |
| 5. Khai xuất bù | Nhà cung cấp | `dispatchReplacementWithSig` | `ReplacementDispatch` | `ReplacementDispatched` |
| 6. Xác nhận thực nhận bù | Kho nhận | `confirmReplacementReceiptWithSig` | `ReplacementReceipt` | `Closed` nếu đủ, `PartialShortage` nếu còn thiếu |

**Path A** kết thúc sau bước 2 với hai giao dịch. **Path B** đi qua cả sáu bước. Sau giao bù, `remainingShortage = shippedQty − receivedQty − confirmedReplacementQty`. Ca **S21** xuất 100, nhận lần đầu 95, xuất bù 5 và thực nhận bù 3. Phiếu còn thiếu 2 đơn vị và giữ trạng thái `PartialShortage` để xử lý thủ công.

Xem [sơ đồ workflow](docs/workflow/workflow.png) và [giao diện hợp đồng](blockchain/README.md).

## Chữ ký và chứng từ

Chứng từ được chuẩn hóa trước khi băm bằng Keccak-256. Bản gốc lưu ngoài chuỗi. Hợp đồng ghi nhận số lượng và hash chứng từ trong trạng thái hoặc sự kiện để các bên có thể băm lại bản lưu và đối chiếu. Nhà cung cấp chịu trách nhiệm về số xuất, kho chịu trách nhiệm về số thực nhận.

Domain EIP-712 gắn chữ ký với chain ID và địa chỉ hợp đồng. Các khai báo có chữ ký ràng buộc nội dung nghiệp vụ, hash chứng từ, nonce và hạn ký. Hợp đồng khôi phục địa chỉ người ký, đối chiếu với bên có quyền gọi và kiểm tra trạng thái phiếu. Nonce chỉ tăng sau giao dịch ký thành công. Xem [schema, ABI và cấu hình dùng chung](shared/README.md).

## Dữ liệu và kết quả kiểm chứng

Fixture `v3.0.1-level2` được tái sinh từ seed `20260355`. Core được thiết kế cân bằng với 10 phiếu giao đủ và 10 phiếu thiếu. Tỷ lệ thiếu 50% phản ánh thiết kế bộ kiểm thử tổng hợp.

| Phạm vi | Kết quả ghi nhận |
|---|---|
| Core `S01–S20` | 20/20 ca đạt, 80 giao dịch thành công. Path A có 20 giao dịch, Path B có 60 giao dịch. |
| Ca biên `S21` | 6 giao dịch, `PartialShortage`, còn thiếu 2 đơn vị. Ca này nằm ngoài thống kê Core. |
| Ca lỗi | 17/17 ca bị từ chối theo mã lỗi kỳ vọng, giữ nguyên trạng thái và nonce. |
| Bộ kiểm thử Ape | 6/6 nhóm đạt, gồm hash chứng từ, domain EIP-712, vector chữ ký, Core, S21 và ca lỗi. |

Các ca lỗi bao gồm trùng ID, lượng xuất bằng 0, nhận vượt lượng xuất, số lượng bù sai, sai bên gọi hoặc bên ký, sai thứ tự, sửa phiếu đã đóng, sai domain, sửa dữ liệu sau khi ký, hết hạn, phát lại nonce và giao bù lần hai.

**Gas từ receipt Ape trên EVM cục bộ** (`eth-tester`, chain ID `1337`)

| Hạng mục | Số giao dịch | Gas |
|---|---:|---:|
| Triển khai hợp đồng | 1 | 2.903.356 |
| Path A, trung bình mỗi phiếu | 2 | 372.860 |
| Path B, trung bình mỗi phiếu | 6 | 764.617 |
| Ca biên S21 | 6 | 808.096 |

Trung bình Path B được tính theo tổng gas từng phiếu trong [báo cáo Ape](blockchain/reports/ape_test_report.json). [Tổng hợp phân tích](data/outputs/analytics_summary.json) ghi cả giá trị này và tổng các mức trung bình từng hàm sau khi làm tròn. Kết quả mô phỏng Python nằm trong [báo cáo mô phỏng](data/outputs/python_simulation_report.json). Số đo gas mô tả lần chạy EVM cục bộ.

## Chạy lại và demo

Môi trường kiểm thử được ghi nhận dùng Python 3.14, Vyper 0.4.3, eth-ape 0.8.55, ape-vyper 0.8.13 và eth-account 0.13.7.

1. **DApp giả lập.** Từ thư mục gốc chạy `python3 -m http.server 5173 --directory frontend`, rồi mở [DApp cục bộ](http://localhost:5173/). Dùng ca S01 (giao đủ), S11 (bù đủ), S21 (bù còn thiếu) và ca xác nhận nhận hàng bằng ví sai vai trò.
2. **Contract và Ape.** Theo [hướng dẫn cài đặt](blockchain/README.md), rồi chạy `./.venv/bin/ape compile`, `./.venv/bin/ape test -v` và `./.venv/bin/ape run export_artifacts_and_gas` trong `blockchain/`.
3. **Fixture và phân tích.** Từ thư mục gốc chạy `python3 data/scripts/generate_dataset.py --verify-snapshot` và `python3 data/scripts/analytics.py --skip-charts`. Xem [hướng dẫn chạy mô phỏng và ca lỗi](data/README.md).
4. **Anvil và Sepolia.** Dùng [hướng dẫn DApp](frontend/README.md) để kết nối MetaMask với Anvil (chain ID `31337`). [Cấu hình mạng](shared/network_config.json) ghi nhận hợp đồng đã triển khai trên Sepolia (chain ID `11155111`) và [mã nguồn hợp đồng trên Sepolia Explorer](https://sepolia.etherscan.io/address/0xF9336EA26c7B4CDc4083De34C70bb46F37c06375#code). Minh chứng giao dịch sai vai trò hiện có trong [báo cáo demo Anvil](blockchain/reports/demo_rejected_tx_anvil.json).

## Cấu trúc repo

| Vị trí | Nội dung |
|---|---|
| [blockchain](blockchain/README.md) | Vyper, kiểm thử Ape, triển khai và receipt |
| [data](data/README.md) | Trình sinh fixture, mô phỏng Python và phân tích |
| [frontend](frontend/README.md) | DApp, kết nối ví và demo |
| [shared](shared/README.md) | Schema ký, fixture phát hành, ABI và cấu hình mạng |
| [docs](docs/) | Quyết định kỹ thuật, sơ đồ workflow và checklist giao phẩm |

## Nhóm thực hiện và giao phẩm

Theo proposal, **Phạm Ngọc Thiện** điều phối phạm vi và báo cáo. **Hồ Hoàng Sơn** phụ trách cấu trúc phiếu, khai xuất, xác nhận nhận ban đầu và xác minh chữ ký. **Nguyễn Bảo Châu** phụ trách luồng giao bù và điều kiện đóng phiếu. **Nguyễn Quang Thành** phụ trách fixture, kiểm thử và phân tích. **Bùi Trần Tiến** phụ trách triển khai Ape, ký chứng từ và tái lập demo.

Xem [kế hoạch triển khai](PROJECT_PLAN.md), [quy ước nghiệp vụ](agent.md) và [hướng dẫn đóng góp](CONTRIBUTING.md). Bản nộp gồm mã nguồn, báo cáo PDF, slide, video demo 5–10 phút và hướng dẫn tái lập theo [checklist giao phẩm](docs/deliverable-checklist.md).

## Tài liệu tham khảo

- Korpela, Hallikas và Dahlberg (2017), [Digital Supply Chain Transformation toward Blockchain Integration](https://aisel.aisnet.org/hicss-50/in/digital_supply_chain/2/).
- Salah và cộng sự (2019), [Blockchain-Based Soybean Traceability in Agricultural Supply Chain](https://doi.org/10.1109/ACCESS.2019.2918000).
- [EIP-712](https://eips.ethereum.org/EIPS/eip-712), [Vyper](https://docs.vyperlang.org/en/stable/), [ApeWorX](https://docs.apeworx.io/ape/stable/) và [Ethereum Development Networks](https://ethereum.org/developers/docs/development-networks/).
