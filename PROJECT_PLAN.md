# Kế hoạch triển khai BIGBANG mức 2

[agent.md](agent.md) là chuẩn nghiệp vụ. Các mốc dưới đây là thứ tự bàn giao kỹ thuật. Hạn nộp và lịch bảo vệ đối chiếu trên kênh chính thức của môn.

| Mốc | Đầu mối | Đầu ra và tiêu chí nghiệm thu |
|---|---|---|
| Chốt điểm nối | TV2, TV3 | ABI, trạng thái, event, lỗi và schema EIP-712 bao phủ bước xuất bù. Một test vector đối chiếu được giữa các module. |
| Chốt fixture | TV3 | Trình sinh tái lập Core S01–S20, S21 và bộ ca lỗi. CSV/biểu đồ chính chỉ lấy Core. |
| Chạy Ape | TV2 | Compile, deploy local và chạy fixture. Ghi log, trạng thái, số giao dịch và `gasUsed` thực tế. Tách kết quả khỏi mô phỏng Python. |
| Tích hợp DApp | TV4 | Ví đúng mạng, ký dữ liệu, gửi giao dịch, hiển thị receipt và số thiếu. Chạy được giao đủ, giao bù đủ, bù còn thiếu và một ca bị từ chối. |
| Chốt báo cáo và demo | TV1, TV5 | Báo cáo và slide dùng cùng số đo, schema và workflow với bản demo. Người khác chạy lại từ checkout sạch. |

Chi tiết chuẩn bị bản nộp nằm trong [checklist giao phẩm](docs/deliverable-checklist.md).
