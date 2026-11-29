# Dataset và Data Analytics

TV3 phụ trách trình sinh Python, schema dữ liệu, fixture và phần phân tích. [agent.md](../agent.md#dataset-và-nghiệm-thu) định nghĩa các bộ ca và tiêu chí nghiệm thu.

- Core **S01–S20** dùng seed `20260355`, gồm 10 ca đủ và 10 ca thiếu.
- **S21** là ca biên giao bù mà kho vẫn còn thiếu 2 đơn vị.
- Bộ lỗi dùng để kiểm tra từ chối và trạng thái không đổi. S22–S24 dùng riêng để tham khảo mở rộng.

Khi cập nhật, ghi đường dẫn trình sinh và script kiểm tra thực tế, phiên bản dữ liệu, lệnh tái lập, JSON/CSV và biểu đồ theo SKU. Tách kết quả Python khỏi Ape. Bàn giao bộ fixture đã chốt trong [shared](../shared/README.md).

## Snapshot bàn giao v3.0.1

Xem [gói fixture mức 2](snapshots/v3.0.1-level2/README_SMARTCONTRACT_APE_SEPOLIA.md) và [giao diện fixture đề xuất](snapshots/v3.0.1-level2/fixture_interface.json). Gói có 20 ca Core, ca biên S21 và 17 ca từ chối. Số lượt gọi theo thiết kế là 80 cho Core và 6 cho S21. ABI biên dịch, kết quả Ape, gas và minh chứng Sepolia đang chờ nghiệm thu.
