# DApp và luồng tích hợp — khung demo

TV4 phụ trách giao diện, kết nối ví và workflow. ABI, địa chỉ, chain ID và schema ký lấy từ [shared](../shared/README.md)
khi được phát hành; hiện DApp dùng [gói fixture v3.0.1](../data/snapshots/v3.0.1-level2/).

> **Trạng thái: demo chạy bằng fixture `v3.0.1-level2`, đang chờ tích hợp contract.**
> Contract được mô phỏng ngay trong trình duyệt theo đúng tên hàm, trạng thái, event và mã lỗi của fixture.
> Khi có ABI và địa chỉ contract local, phần tích hợp sẽ làm trong một PR riêng (xem mục 5).

Giao diện cho **nhà cung cấp** và **kho nhận**, theo luồng 6 bước trong [agent.md](../agent.md) và
[`fixture_interface.json`](../data/snapshots/v3.0.1-level2/fixture_interface.json):

| Bước | Hàm (fixture) | Ai | Ký EIP-712 | Trạng thái sau bước |
|---|---|---|---|---|
| 1 | `createDeliveryWithSig` | Nhà cung cấp | `DeliveryDispatch` | `Created` |
| 2 | `confirmReceiptWithSig` | Kho nhận | `ReceivingReport`, round 1 | `Closed` (giao đủ) hoặc `Received` |
| 3 | `proposeReplacement` | Nhà cung cấp | Không, chỉ kiểm tra vai trò | `ReplacementProposed` |
| 4 | `acceptReplacement` | Kho nhận | Không, chỉ kiểm tra vai trò | `ReplacementAccepted` |
| 5 | `dispatchReplacementWithSig` | Nhà cung cấp | `ReplacementDispatch`, round 2 | `ReplacementDispatched` |
| 6 | `confirmReplacementReceiptWithSig` | Kho nhận | `ReplacementReceipt`, round 2 | `Closed` hoặc `PartialShortage` |

Sơ đồ workflow (bên ký, dữ liệu từng bước, ranh giới on-chain/off-chain, I1–I3):
[ảnh PNG](../docs/workflow/workflow.png) · [file draw.io sửa được](../docs/workflow/workflow.drawio) ·
[cách vẽ lại](../docs/workflow/README.md).

## 1. Chạy demo

Không cần cài gì ngoài Python 3 (để mở web server) và một trình duyệt. DApp là HTML + ES module thuần,
`ethers` v6.13.4 đóng gói sẵn trong `vendor/`, **không dùng npm nên không có `package.json` hay lockfile**.

```bash
cd frontend
python -m http.server 5173
# mở http://localhost:5173
```

ES module và MetaMask không chạy khi mở file trực tiếp (`file://`), nên phải qua web server.

### Kịch bản demo S01, S11, S21

Ở góc trên có ô **đổi vai** giữa 3 ví giả lập: Nhà cung cấp `0x7099…`, Kho `0x3C44…`, Người lạ `0x90F7…`,
trùng địa chỉ trong fixture.

| Ca | Minh họa | Thao tác (bấm nút "Điền sẵn ca demo" rồi làm theo) | Kết quả |
|---|---|---|---|
| **S01** | Giao đủ (Path A) | NCC khai 100 → Kho nhận 100 | `Closed` sau 2 giao dịch |
| **S11** | Thiếu rồi bù đủ (Path B) | NCC khai 100 → Kho nhận 95 → NCC đề xuất bù 5 → Kho chấp nhận → NCC xuất bù 5 → Kho nhận bù 5 | `Closed` sau 6 giao dịch |
| **S21** | Bù còn thiếu | Như S11 nhưng kho nhận bù 3 | `PartialShortage`, còn thiếu 2; đề xuất bù lần 2 bị từ chối |
| Bị từ chối | Sai vai trò | Bật "Bỏ kiểm tra ở DApp", đổi sang ví Người lạ rồi xác nhận nhận hàng | Revert `ERR_UNAUTHORIZED_CALLER`, có hiện lý do |

Nút **"Nạp S01, S11, S21 đã chạy xong"** chạy nguyên `executionSteps` của 3 ca trong fixture
(đúng `deliveryId`, số lượng và `docHash`) và dừng nếu trạng thái hoặc event lệch fixture.
Nút **"Xóa dữ liệu giả lập"** để làm lại từ đầu.

### Chế độ kiểm thử (ô nét đứt)

| Tùy chọn | Ca fixture tương ứng |
|---|---|
| Bỏ kiểm tra ở DApp | Để contract tự từ chối: NEG-04 (sai vai trò), NEG-05 (sai thứ tự), NEG-06 (phiếu đã đóng), NEG-11 (bù lần 2) |
| Sửa số lượng sau khi ký | NEG-08 `ERR_INVALID_SIGNATURE` |
| Gửi lại chữ ký lần trước | NEG-09 `ERR_SIGNATURE_REPLAY` |
| Ký với hạn đã qua | NEG-10 `ERR_DEADLINE_EXPIRED` |
| Ép gửi lên chain dù sẽ revert *(chỉ chế độ thật)* | Để giao dịch thất bại vẫn hiện trên explorer làm minh chứng |

## 2. Kiểm tra bằng fixture (Node 18+)

```bash
cd frontend
node tests/run_tests.mjs            # mặc định đọc ../data/snapshots/v3.0.1-level2
node tools/build_demo_fixture.mjs   # sinh lại js/fixture-demo.js khi fixture đổi
```

Kết quả hiện tại: **63 đạt, 0 lỗi**.

- **A. Mã hóa:** `deliveryId` của 21 kịch bản; `docHash` của 4 chứng từ mẫu; `js/docs.js` dựng lại đúng 4 chứng từ mẫu S21; digest, signer và chữ ký của 4 `signedTestVectors` khớp từng byte.
- **B. `scenarios.json`:** cả 21 ca, từng bước đúng `expectedStateAfter` và `emitsEvent`, số lượng cuối và số giao dịch khớp.
- **C. `negative_fixtures.json`:** cả 17 ca theo đúng `signing.mode` (`wrongCaller`, `wrongSigner`, `tamperAfterSigning`, `reuseSetupSignature`, `expiredDeadline`): đúng mã lỗi, đúng `expectedPostState`, nonce và event không đổi.
- **D.** 2 luật riêng chưa có ca trong fixture (xem mục 6).

Đây là kiểm tra **DApp + contract giả lập** với fixture. Kết quả nghiệm thu chính thức vẫn là test Ape trên contract Vyper.
**Số gas ở chế độ giả lập là số giả, không dùng cho báo cáo.**

## 3. Cấu trúc

```
frontend/
├── index.html
├── css/style.css
├── js/
│   ├── config.js          ⭐ mạng, trạng thái, 6 thao tác, kiểu EIP-712, tham số hàm, mã lỗi (tìm "TODO(ABI)")
│   ├── abi.js             ⭐ ABI giả định theo fixture_interface.json → thay bằng ABI biên dịch
│   ├── eip712.js          deliveryId, JSON chuẩn hóa + docHash, dựng payload EIP-712
│   ├── docs.js            mẫu chứng từ JSON (theo sampleCommercialDocuments)
│   ├── fixture-demo.js    S01, S11, S21 trích từ scenarios.json (tự sinh)
│   ├── backend-mock.js    contract 6 bước giả lập trong trình duyệt
│   ├── backend-chain.js   MetaMask + contract thật (mạng local 31337 hoặc Sepolia)
│   └── app.js             giao diện + luồng: kiểm tra → (ký) → gửi tx
├── tests/run_tests.mjs    chạy toàn bộ fixture qua DApp
├── tools/build_demo_fixture.mjs
└── vendor/ethers.min.js   ethers v6.13.4
```

## 4. Cấu hình

DApp không đọc `.env`: mọi cấu hình nằm trong `js/config.js` và không chứa bí mật nào.

| Biến trong `js/config.js` | Ý nghĩa |
|---|---|
| `CONTRACT_ADDRESS` | Để trống = chế độ giả lập. Điền địa chỉ = chế độ thật |
| `ACTIVE_NETWORK` | `"local"` (chainId 31337, `http://127.0.0.1:8545`) hoặc `"sepolia"` |
| `DEPLOY_BLOCK` | Block lúc deploy, để đọc lịch sử event |
| `ROLE_ADDRESSES` | Ví nhà cung cấp / kho đã khai trong contract (chỉ để DApp báo lỗi sớm) |

Khi chạy với contract thật, DApp lấy `chainId` từ ví và `verifyingContract` = `CONTRACT_ADDRESS` để dựng domain EIP-712,
đọc nonce bằng `getNonce(signer)` ngay trước khi ký, đặt `deadline` = timestamp block mới nhất + 3600,
và tách chữ ký thành `v, r, s` theo `abiArgumentOrder`.

**Về khóa ví:** chế độ giả lập dùng 3 khóa mặc định **công khai** của Hardhat/Anvil (tài khoản #1–#3) để địa chỉ trùng fixture
và tái tạo đúng chữ ký của test vector. Đây không phải ví của ai. **Không bao giờ** dùng các ví này trên Sepolia
(ai cũng biết khóa, tiền nạp vào sẽ bị rút ngay). Ví test Sepolia của nhóm giữ trong MetaMask, không commit.

## 5. Tích hợp contract (PR riêng, khi có ABI và địa chỉ local)

- [ ] `CONTRACT_ADDRESS`, `DEPLOY_BLOCK`, `ACTIVE_NETWORK = "local"`
- [ ] `ROLE_ADDRESSES`
- [ ] `ABI` trong `js/abi.js`: thay bằng ABI biên dịch (`ape compile` → `.build/`)
- [ ] `CALL_ARGS`: đối chiếu thứ tự tham số (hiện theo `abiArgumentOrder` của fixture)
- [ ] `STATUS`: giá trị enum thật (hiện theo data dictionary: 1 Created … 7 Closed)
- [ ] `mapDelivery()`: struct trả về từ `getDelivery` (hiện là phỏng đoán)
- [ ] Tên và tham số event trong `abi.js` (DApp dùng để hiện lịch sử)
- [ ] `ERROR_TEXT`: chuỗi revert thật (DApp tự tìm mã `ERR_*` trong lý do revert)
- [ ] Chạy lại `node tests/run_tests.mjs`, rồi chạy tay S01, S11, S21 và một ca bị từ chối trên mạng local

## 6. Điểm còn chờ nhóm xác nhận

- **Số đề xuất bù:** agent.md ghi phải bằng toàn bộ lượng thiếu ban đầu; data dictionary v3.0.1 ghi `1 ≤ proposedQty ≤ thiếu`.
  DApp đang theo agent.md (mọi fixture đều dùng số bằng lượng thiếu nên không lệch kết quả).
- **Tên trạng thái:** agent.md dùng `Discrepancy` / `Proposed` / `Agreed`; fixture v3.0.1 dùng `Received` / `ReplacementProposed` / `ReplacementAccepted`. DApp theo fixture.
- **Chứng từ bước 3:** `proposeReplacement` có `docHash` nhưng fixture chưa có mẫu chứng từ; `js/docs.js` tạm dựng `ReplacementProposal`.
- **`docHash` trong `scenarios.json`** khác `docHash` của chứng từ mẫu cùng ca S21 (vd. bước 1: `0x3ef4…` so với `0xe4fa…`),
  nên nút "Đối chiếu chứng từ" chỉ khớp với phiếu tạo trong DApp, không khớp với file mẫu khi dùng dữ liệu nạp từ fixture.

## 7. Lưu ý

- Kiểm tra ở DApp chỉ để **báo lỗi sớm**. Lớp bảo vệ thật là **contract**.
- File chứng từ **không được tải lên đâu cả**. DApp chỉ tính hash trong trình duyệt; nút "Tải JSON" lưu đúng bytes đã băm để bên lập giữ off-chain.
- Chứng từ chỉ nên chứa số nguyên và chuỗi (số thực có thể băm khác giữa Python và JS nên DApp từ chối).
