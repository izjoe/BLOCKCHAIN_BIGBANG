# BIGBANG IS355 Delivery Reconciliation

Đồ án **mức 2** môn IS355 của nhóm BIGBANG. Nguyên mẫu dùng smart contract để đối chiếu số lượng hàng giao và thực nhận giữa nhà cung cấp và kho. Mỗi phiếu có một SKU và tối đa một đợt giao bù.

## Bắt đầu

1. Đọc [quy ước chung](agent.md) để nắm nghiệp vụ, EIP-712 và tiêu chí đánh giá.
2. Xem [kế hoạch triển khai](PROJECT_PLAN.md) để biết đầu ra và thứ tự bàn giao.
3. Đọc [giao diện dùng chung](shared/README.md) trước khi sửa contract, fixture hoặc DApp.
4. Dùng [hướng dẫn đóng góp](CONTRIBUTING.md) và [checklist giao phẩm](docs/deliverable-checklist.md) khi chuẩn bị PR hoặc bản nộp.

## Luồng nghiệp vụ

- **Path A · Giao đủ.** Nhà cung cấp ký khai xuất, kho ký xác nhận thực nhận. Hợp đồng đóng phiếu khi nhận đủ.
- **Path B · Giao thiếu.** Nhà cung cấp đề xuất bù, kho chấp nhận, nhà cung cấp ký khai xuất bù và kho ký số thực nhận bù. Nếu phần thiếu vẫn dương, phiếu ở trạng thái `PartialShortage` để theo dõi thủ công.

Chứng từ nằm ngoài chuỗi. Khai báo EIP-712 chứa hash chứng từ để đối chiếu với bản lưu. Nhà cung cấp chịu trách nhiệm về số xuất, kho chịu trách nhiệm về số nhận.

## Cấu trúc repo

| Vị trí | Nội dung | Đầu mối |
|---|---|---|
| [blockchain](blockchain/README.md) | Vyper, Ape, deploy, test và receipt | TV2 |
| [data](data/README.md) | Trình sinh, kiểm tra fixture và Data Analytics | TV3 |
| [frontend](frontend/README.md) | DApp, ví, network và luồng giao dịch | TV4 |
| [shared](shared/README.md) | Schema ký, fixture phát hành, ABI và cấu hình mạng | TV2–TV4 |
| [docs](docs/deliverable-checklist.md) | Quyết định kỹ thuật, báo cáo và checklist bản nộp | TV1, TV5 |

## Trạng thái và cách kiểm tra

Repo hiện chứa tài liệu tổ chức. Khi mỗi module có code, README của module sẽ ghi phiên bản môi trường, lệnh cài đặt, lệnh chạy và kết quả kỳ vọng đã được thành viên khác kiểm tra.

- **Contract và Ape:** chốt ABI và schema cho bước xuất bù, rồi kiểm tra Core, S21 và ca lỗi trên EVM cục bộ.
- **Data:** Core có 20 phiếu gốc và 10 lượt giao bù. Bộ mới dự kiến có **80 giao dịch thành công** theo thiết kế 2/6 giao dịch mỗi đường đi. Gói mô phỏng cũ có 70 lượt gọi theo luồng 5 bước. Kết quả Ape sẽ được xác nhận từ receipt.
- **DApp và demo:** dùng cùng ABI, chain ID, địa chỉ hợp đồng và phiên bản fixture. Các ca minh họa gồm **S01** giao đủ, **S11** giao bù đủ, **S21** giao bù còn thiếu và một ca bị từ chối.

## Bản nộp

Danh mục gồm mã nguồn, báo cáo PDF, slide, video demo 5–10 phút và README chạy lại. Xem [checklist giao phẩm](docs/deliverable-checklist.md) để đối chiếu phiên bản và minh chứng trước khi đóng gói.
