# DApp và luồng tích hợp

TV4 phụ trách giao diện, kết nối ví và workflow. ABI, địa chỉ và chain ID lấy từ [shared](../shared/README.md)
(`DeliveryReconciliation.abi.json`, `network_config.json`); kiểu ký, chứng từ mẫu và ca demo lấy từ
[gói fixture v3.0.1](../data/snapshots/v3.0.1-level2/).

> **Trạng thái:** đã nối ABI và địa chỉ của `DeliveryReconciliation.vy` (Anvil 31337).
> Chế độ giả lập vẫn là mặc định và chạy đúng luật của contract; chế độ **Anvil** gọi contract thật qua MetaMask.
> **Sepolia:** chờ deploy (`shared/network_config.json` chưa có địa chỉ).

Giao diện cho **nhà cung cấp** và **kho nhận**, theo luồng 6 bước trong [agent.md](../agent.md):

| Bước | Hàm contract | Ai | Ký EIP-712 | Trạng thái sau bước |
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

## 1. Chạy DApp

Chỉ cần Python 3 (mở web server) và trình duyệt. DApp là HTML + ES module thuần, `ethers` v6.13.4 đóng gói sẵn
trong `vendor/`, **không dùng npm nên không có `package.json` hay lockfile**.

```bash
cd frontend
python -m http.server 5173
```

Chọn chế độ ở thanh trên cùng, hoặc mở thẳng URL:

| Chế độ | URL | Cần gì |
|---|---|---|
| **Giả lập** (mặc định) | `http://localhost:5173/` | Không cần gì. Contract mô phỏng trong trình duyệt, gas là số giả |
| **Anvil** | `http://localhost:5173/?network=anvil` | Anvil đang chạy + contract đã deploy + MetaMask (mục 2) |
| **Sepolia** | `http://localhost:5173/?network=sepolia` | Chờ deploy; DApp sẽ báo nếu chưa có địa chỉ |

ES module và MetaMask không chạy khi mở file trực tiếp (`file://`), nên phải qua web server.

## 2. Chạy với contract thật trên Anvil

1. Theo [blockchain/README.md](../blockchain/README.md) mục 4: bật `anvil --chain-id 31337 --host 127.0.0.1 --port 8545`
   rồi deploy. Với Anvil mới bật, contract nằm ở `0x5FbDB2315678afecb367f032d93F642f64180aa3`, trùng `shared/network_config.json`.
   **Không** chạy script demo S01/S11/S21 của blockchain nếu muốn tự tạo lại S01, S11, S21 trên DApp (sẽ báo `ERR_DUPLICATE_ID`).
2. Trong MetaMask, nhập khóa của tài khoản Anvil **#1** (nhà cung cấp `0x7099…79C8`) và **#2** (kho `0x3C44…93BC`);
   Anvil in sẵn danh sách khóa khi khởi động. Đây là khóa công khai, **chỉ dùng cho Anvil**.
3. Mở `http://localhost:5173/?network=anvil`, bấm **Kết nối MetaMask**. Nếu ví đang ở mạng khác, DApp báo sai mạng và có nút chuyển sang (hoặc thêm) mạng Anvil 31337.
4. Mỗi lần bật lại Anvil (chuỗi mới, nonce về 0): deploy lại, và trong MetaMask chọn *Settings → Advanced → Clear activity tab data* để ví không giữ nonce cũ.

**Tên ví:** MetaMask không cho trang web đọc tên tài khoản (chỉ có địa chỉ). Bấm vào nhãn ví ở thanh trên để đặt tên hiển thị
(vd. "Kho Sepolia"); tên lưu trong trình duyệt, chỉ máy đó thấy. Vai trò trên nhãn tính theo **phiếu đang mở**
("Nhà cung cấp của phiếu", "Kho nhận của phiếu", "Không thuộc phiếu này") vì contract không có danh sách vai trò.

Khi gọi contract thật, DApp:
- dựng domain EIP-712 từ `chainId` của ví và địa chỉ contract;
- đọc `getNonce(signer)` ngay trước khi ký, đặt `deadline` = timestamp block mới nhất + 3600 giây;
- tách chữ ký thành `v, r, s` và truyền tham số đúng thứ tự ABI; bước 1, 2 truyền thêm địa chỉ người ký (`supplier` / `receiver`);
- đọc phiếu bằng `getDelivery`, lịch sử bằng event, và dịch chuỗi `ERR_*` của contract sang tiếng Việt.

### Kịch bản demo S01, S11, S21

Ở chế độ giả lập có ô **đổi vai** giữa 3 ví: Nhà cung cấp `0x7099…`, Kho `0x3C44…`, Người lạ `0x90F7…` (trùng fixture).
Ở chế độ Anvil, đổi tài khoản trong MetaMask.

| Ca | Minh họa | Thao tác (bấm "Điền sẵn ca demo" rồi làm theo) | Kết quả |
|---|---|---|---|
| **S01** | Giao đủ (Path A) | NCC khai 100 → Kho nhận 100 | `Closed` sau 2 giao dịch |
| **S11** | Thiếu rồi bù đủ (Path B) | NCC khai 100 → Kho nhận 95 → NCC đề xuất bù 5 → Kho chấp nhận → NCC xuất bù 5 → Kho nhận bù 5 | `Closed` sau 6 giao dịch |
| **S21** | Bù còn thiếu | Như S11 nhưng kho nhận bù 3 | `PartialShortage`, còn thiếu 2; đề xuất bù lần 2 bị từ chối |
| Bị từ chối | Sai vai trò | Bật "Bỏ kiểm tra ở DApp", đổi sang ví khác rồi xác nhận nhận hàng | Revert `ERR_UNAUTHORIZED_CALLER`, có hiện lý do |

Nút **"Nạp S01, S11, S21 đã chạy xong"** (chỉ ở giả lập) chạy nguyên `executionSteps` của 3 ca trong fixture
và dừng nếu trạng thái hoặc event lệch fixture. Nút **"Xóa dữ liệu giả lập"** để làm lại từ đầu.

### Chế độ kiểm thử (ô nét đứt)

| Tùy chọn | Ca fixture tương ứng |
|---|---|
| Bỏ kiểm tra ở DApp | Để contract tự từ chối: NEG-04 (sai vai trò), NEG-05 (sai thứ tự), NEG-06 (phiếu đã đóng), NEG-11 (bù lần 2) |
| Sửa số lượng sau khi ký | NEG-08 `ERR_INVALID_SIGNATURE` |
| Gửi lại chữ ký lần trước | NEG-09 `ERR_SIGNATURE_REPLAY` |
| Ký với hạn đã qua | NEG-10 `ERR_DEADLINE_EXPIRED` |
| Ép gửi lên chain dù sẽ revert *(chỉ chế độ thật)* | Để giao dịch thất bại vẫn có trên chain làm minh chứng |

## 3. Kiểm tra (Node 18+)

```bash
cd frontend
node tools/sync_contract.mjs        # chép ABI + địa chỉ từ ../shared vào js/abi.js, js/deployments.js
node tools/build_demo_fixture.mjs   # sinh lại js/fixture-demo.js khi fixture đổi
node tests/run_tests.mjs            # đọc ../data/snapshots/v3.0.1-level2, ../shared, ../blockchain/contracts
```

Kết quả hiện tại: **85 đạt, 0 lỗi**.

- **A. Mã hóa:** `deliveryId` 21 kịch bản; `docHash` 4 chứng từ mẫu; `js/docs.js` dựng lại đúng 4 chứng từ mẫu S21; digest, signer và chữ ký của 4 `signedTestVectors` khớp từng byte.
- **B. `scenarios.json`:** 21/21 ca đúng `expectedStateAfter`, `emitsEvent`, số lượng cuối và số giao dịch.
- **C. `negative_fixtures.json`:** 17/17 ca theo đúng `signing.mode`: đúng mã lỗi, `expectedPostState`, nonce và event không đổi.
- **D. Luật contract chưa có ca trong fixture:** đề xuất bù khác lượng thiếu, sai round, ví bất kỳ được khai xuất, kho trùng nhà cung cấp, `deadline = 0`, `itemCode` rỗng.
- **E. Khớp contract đã phát hành:** `js/abi.js` trùng `shared/`; 4 chuỗi TYPEHASH, domain, hằng `STATUS_*` và mọi mã `ERR_*` trùng `DeliveryReconciliation.vy`; `CALL_ARGS` mã hóa được calldata của cả 6 hàm; `mapDelivery` đọc đúng struct `getDelivery`; event của giả lập trùng tên và tham số event trong ABI.

Các kiểm tra này chạy **không cần node blockchain**.

### Chạy thật trên Anvil, không cần MetaMask

`tests/e2e_anvil.mjs` dùng chính `js/backend-chain.js` của giao diện, chỉ thay MetaMask bằng một ví EIP-1193 nhỏ
chuyển lệnh tới Anvil (tài khoản mặc định của Anvil đã mở khóa nên Anvil tự ký EIP-712 và giao dịch).
Nếu chưa deploy bằng Ape, có thể biên dịch bằng Vyper 0.4.3 rồi để script deploy:

```bash
anvil --chain-id 31337                                   # cửa sổ riêng, Anvil mới bật
python -m vyper -f abi,bytecode --evm-version paris ../blockchain/contracts/DeliveryReconciliation.vy > artifact.txt
node tests/e2e_anvil.mjs --deploy artifact.txt          # deploy rồi chạy (artifact.txt nằm ngoài Git)
node tests/e2e_anvil.mjs                                 # khi contract đã deploy sẵn ở địa chỉ trong shared/
```

Kết quả gần nhất (Anvil 1.10.1, Vyper 0.4.3, evm `paris`): **19 đạt, 0 lỗi**.
- Deploy đúng `0x5FbD…0aa3`, gas deploy `2,903,356` (trùng báo cáo Ape).
- S01 `Closed` sau 2 giao dịch, S11 `Closed` sau 6, S21 `PartialShortage` sau 6; trạng thái từng bước, số lượng cuối và chuỗi event khớp fixture.
- 13 ca bị từ chối (NEG-01, 03A, 04A, 04B, 04C, 05A, 05B, 06, 08, 09, 10, 11, 12): đúng mã `ERR_*`, phiếu và nonce không đổi.
- Script in `gasUsed` theo hàm lấy từ receipt. Đây là số đo của một lần chạy demo, **không thay** bảng gas chính thức của blockchain.

Sau khi chạy, Anvil đã có S01, S11, S21. Muốn tự tạo lại 3 ca này trên giao diện thì bật lại Anvil và deploy lại.
Kết quả nghiệm thu contract là test Ape của blockchain. **Số gas ở chế độ giả lập là số giả, không dùng cho báo cáo.**

## 4. Cấu trúc

```
frontend/
├── index.html
├── css/style.css
├── js/
│   ├── config.js          mạng + chế độ, trạng thái, 6 thao tác, kiểu EIP-712, tham số hàm, struct, mã lỗi
│   ├── abi.js             ABI contract (tự sinh từ shared/ — không sửa tay)
│   ├── deployments.js     địa chỉ / chain ID theo mạng (tự sinh từ shared/ — không sửa tay)
│   ├── eip712.js          deliveryId, JSON chuẩn hóa + docHash, dựng payload EIP-712
│   ├── docs.js            mẫu chứng từ JSON (theo sampleCommercialDocuments)
│   ├── fixture-demo.js    S01, S11, S21 trích từ scenarios.json (tự sinh)
│   ├── backend-mock.js    contract giả lập, cùng thứ tự kiểm tra với DeliveryReconciliation.vy
│   ├── backend-chain.js   MetaMask + contract thật
│   └── app.js             giao diện + luồng: kiểm tra → (ký) → gửi tx
├── tests/run_tests.mjs
├── tools/sync_contract.mjs, tools/build_demo_fixture.mjs
└── vendor/ethers.min.js   ethers v6.13.4
```

## 5. Cấu hình

DApp không đọc `.env` và không chứa bí mật. Địa chỉ contract lấy từ `shared/network_config.json` qua `tools/sync_contract.mjs`.
Khi blockchain deploy lại hoặc deploy Sepolia: cập nhật `shared/`, chạy `node tools/sync_contract.mjs`, chạy lại test.

Trong `js/config.js` (`NETWORKS`) còn hai chỗ chờ Sepolia: `deployBlock` (để đọc event nhanh hơn) và `roles`
(ví test Sepolia của nhóm, chỉ để hiện huy hiệu vai trò). **Contract không có danh sách vai trò:**
ví nào khai xuất thì là nhà cung cấp của phiếu đó, ví nhận do nhà cung cấp chỉ định.

**Về khóa ví:** chế độ giả lập dùng 3 khóa mặc định **công khai** của Hardhat/Anvil (tài khoản #1–#3) để địa chỉ trùng fixture
và tái tạo đúng chữ ký của test vector. Đây không phải ví của ai. **Không bao giờ** dùng các ví này trên Sepolia
(ai cũng biết khóa, tiền nạp vào sẽ bị rút ngay). Ví test Sepolia của nhóm giữ trong MetaMask, không commit.

## 6. Điểm còn chờ nhóm xác nhận

- **Tên trạng thái:** agent.md dùng `Discrepancy` / `Proposed` / `Agreed`; fixture và contract dùng `Received` / `ReplacementProposed` / `ReplacementAccepted`. DApp theo contract.
- **Chứng từ bước 3:** `proposeReplacement` có `docHash` nhưng fixture chưa có mẫu chứng từ; `js/docs.js` tạm dựng `ReplacementProposal`.
- **`docHash` trong `scenarios.json`** khác `docHash` của chứng từ mẫu cùng ca S21 (vd. bước 1: `0x3ef4…` so với `0xe4fa…`),
  nên nút "Đối chiếu chứng từ" chỉ khớp với phiếu tạo trong DApp, không khớp với file mẫu khi dùng dữ liệu nạp từ fixture.
- Đã chốt nhờ contract: **số đề xuất bù phải bằng toàn bộ lượng thiếu ban đầu** (`ERR_INVALID_PROPOSAL_QTY`), đúng agent.md.

## 7. Lưu ý

- Kiểm tra ở DApp chỉ để **báo lỗi sớm**. Lớp bảo vệ thật là **contract**.
- File chứng từ **không được tải lên đâu cả**. DApp chỉ tính hash trong trình duyệt; nút "Tải JSON" lưu đúng bytes đã băm để bên lập giữ off-chain.
- Chứng từ chỉ nên chứa số nguyên và chuỗi (số thực có thể băm khác giữa Python và JS nên DApp từ chối).
