# Giao diện và dữ liệu bàn giao

Module này là nơi phát hành artifact đã được người giao và người dùng đối chiếu. Các mục sau đang chờ commit triển khai tương ứng.

| Artifact | Người giao | Người xác nhận |
|---|---|---|
| Schema EIP-712, quy tắc canonical JSON và vector ký | TV3 cùng TV2 | TV4 kiểm tra ví ký và contract xác minh |
| Core, S21 và fixture lỗi có expected state/event | TV3 | TV2 chạy Ape, TV4 và TV5 chạy demo |
| ABI, chain ID, địa chỉ triển khai và mốc deploy | TV2 | TV4 và TV5 xác nhận cùng cấu hình |
| Log Ape, receipt gas và bảng kết quả tổng hợp | TV2 cùng TV3 | TV1 và TV5 đối chiếu báo cáo và slide |

Mỗi bản phát hành ghi commit, phiên bản dataset, cấu hình mạng và cách kiểm tra. Khi đổi một trường, cập nhật phía sinh dữ liệu và phía sử dụng trong cùng PR hoặc ghi rõ thứ tự merge. Dùng vòng 1/2 cho giao gốc/giao bù theo [quy ước chung](../agent.md).
