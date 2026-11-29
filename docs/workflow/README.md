# Sơ đồ workflow 6 bước

![Workflow 6 bước](workflow.png)

Sơ đồ luồng chuẩn mức 2 theo [agent.md](../../agent.md), dùng tên hàm, trạng thái và kiểu EIP-712 của
[fixture v3.0.1](../../data/snapshots/v3.0.1-level2/fixture_interface.json). Sơ đồ thể hiện:

- bên lập, ký, gửi và lưu ở từng bước; bước 1, 2, 5, 6 ký EIP-712, bước 3, 4 chỉ kiểm tra vai trò
- dữ liệu đi qua từng bước và những gì contract kiểm tra, ghi on-chain
- ranh giới off-chain (hai làn bên) và on-chain (làn giữa, viền nét đứt)
- ba kết cục: Path A `Closed` (2 giao dịch), Path B `Closed` (6 giao dịch), S21 `PartialShortage`
- vị trí đánh giá I1–I3 cùng baseline

| Tệp | Dùng để |
|---|---|
| `workflow.png` | Nhúng báo cáo / slide (2800×4616 px) |
| `workflow.drawio` | Mở và sửa bằng draw.io / diagrams.net |
| `workflow.svg` | Bản vector |
| `generate_workflow.py` | Nguồn sinh cả ba tệp trên từ cùng một bố cục |

Sửa nội dung trong `generate_workflow.py` rồi sinh lại (Windows, cần Python 3 và Edge hoặc Chrome để xuất PNG):

```powershell
./docs/workflow/render_png.ps1
```

Chỉ sinh SVG và draw.io (mọi hệ điều hành): `python docs/workflow/generate_workflow.py`.
Tên trường lưu trữ (ví dụ `receiptDocHashes[0]`) theo data dictionary v3.0.1 và cần đối chiếu lại khi có ABI biên dịch.
