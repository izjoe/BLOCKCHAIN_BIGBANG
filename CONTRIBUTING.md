# Cách làm việc trên repo BIGBANG

Đọc [agent.md](agent.md), nhận đầu việc trong [kế hoạch](PROJECT_PLAN.md) và kiểm tra tài liệu module trước khi sửa.

## Nhánh và review

1. Tạo nhánh ngắn từ `main` theo đầu việc, ví dụ `feat/record-replacement-dispatch` hoặc `docs/core-dataset-method`.
2. Chạy kiểm tra liên quan, xem diff và stage đúng tệp của task.
3. Mở PR vào `main`. Ghi lệnh đã chạy, kết quả, phiên bản dữ liệu và link log hoặc receipt nếu có.
4. Khi sửa schema, ABI, trạng thái hoặc fixture, nhờ người dùng đầu ra review và ghi thứ tự merge nếu thay đổi nằm trong nhiều PR.
5. Merge khi người review xác nhận đầu ra và bằng chứng có thể mở hoặc chạy lại.

## Người nghiệm thu

| Đầu việc | Người kiểm tra |
|---|---|
| Contract, ABI, event hoặc deploy | TV3 đối chiếu fixture, TV4 kiểm tra tích hợp DApp |
| Schema EIP-712, fixture và analytics | TV2 đối chiếu test contract, TV1 đối chiếu số liệu báo cáo |
| DApp và workflow | TV2 kiểm tra giao dịch và event, TV5 chạy lại demo |
| PDF, slide, video và README | TV1 và TV5 đối chiếu cùng commit và giao phẩm |

Commit source, schema, fixture nhỏ và kết quả tổng hợp có thể chia sẻ. Giữ private key, mnemonic, token, tệp môi trường chứa bí mật và log lớn ngoài Git. Nếu tái sử dụng mã, ghi nguồn, commit và giấy phép tương ứng.
