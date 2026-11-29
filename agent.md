# Quy ước chung đồ án IS355 nhóm BIGBANG

Dùng tài liệu này để đồng bộ proposal, báo cáo, hợp đồng, fixture, DApp và demo. Khi thay đổi một quy ước, cập nhật tài liệu này cùng code, schema và fixture liên quan trong cùng đợt bàn giao.

## Phạm vi mức 2

- Hai vai trò nghiệp vụ gồm nhà cung cấp và kho nhận. Một SKU và một đơn vị đếm cố định trên mỗi phiếu.
- Tối đa một đợt giao bù. Đề xuất và số xuất bù phải bằng toàn bộ lượng thiếu ban đầu. Kho khai số thực nhận bù và có thể nhận ít hơn số xuất bù.
- Chỉ đóng phiếu khi tổng thực nhận bằng số xuất ban đầu. Nếu bù chưa đủ, phiếu ở trạng thái `PartialShortage` và chuyển sang theo dõi thủ công. Đợt bù đã dùng và mọi đề xuất bù tiếp theo bị từ chối.
- Công cụ chính gồm Vyper, Ape và Python. Dùng mạng Ethereum cục bộ để kiểm thử và đo gas. DApp và demo Sepolia dùng ABI, địa chỉ triển khai và chain ID do TV2 bàn giao.

## Luồng chuẩn

| Bước | Ai thực hiện | Dữ liệu và kết quả |
|---|---|---|
| 1. Khai xuất ban đầu | Nhà cung cấp | Ký phiếu xuất, ghi số xuất dương và hash chứng từ. Tạo phiếu ở trạng thái `Created`. |
| 2. Xác nhận nhận ban đầu | Kho nhận | Ký biên bản nhận, ghi số thực nhận từ 0 đến số xuất ban đầu. Giao đủ thì `Closed`, giao thiếu thì `Discrepancy`. |
| 3. Đề xuất giao bù | Nhà cung cấp | Đề xuất đúng phần thiếu ban đầu. Chuyển sang `Proposed`. |
| 4. Chấp nhận giao bù | Kho nhận | Chấp nhận đúng đề xuất của phiếu. Chuyển sang `Agreed`. |
| 5. Xác nhận xuất bù | Nhà cung cấp | Ký chứng từ xuất bù, ghi số xuất đúng bằng số đã chấp nhận. Chuyển sang `ReplacementDispatched`. |
| 6. Xác nhận thực nhận bù | Kho nhận | Ký số thực nhận bù trong khoảng từ 0 đến số xuất bù. Chuyển sang `Closed` nếu đã nhận đủ, hoặc `PartialShortage` nếu còn thiếu. |

Path A gồm bước 1–2, dự kiến **2 giao dịch**. Path B gồm bước 1–6, dự kiến **6 giao dịch**. Mỗi bước trên tương ứng một giao dịch thành công theo thiết kế. Số giao dịch nghiệm thu lấy từ receipt Ape.

Lưu riêng số xuất ban đầu, số nhận ban đầu, số đề xuất bù, số xuất bù và số thực nhận bù. Công thức đối chiếu là `thiếu ban đầu = xuất ban đầu − nhận ban đầu` và `thiếu còn lại = xuất ban đầu − nhận ban đầu − thực nhận bù`. Giữ nguyên hai số khai ban đầu sau khi xác nhận. Tên hàm, enum và event cụ thể lấy từ ABI Vyper do TV2 chốt và phải khớp với fixture.

## Chữ ký và chứng từ

- Dùng EIP-712 cho bốn khai báo số lượng ở bước 1, 2, 5 và 6. Bước 3 và 4 là giao dịch có kiểm tra vai trò. Nhà cung cấp lập, ký, gửi và lưu chứng từ xuất. Kho nhận lập, ký, gửi và lưu biên bản thực nhận.
- Quy ước chỉ số vòng là **1 cho giao ban đầu, 2 cho giao bù**. Kiểu khai báo phân biệt xuất và nhận. Schema ràng buộc khai báo với mã phiếu, số lượng, hash chứng từ, nonce và hạn ký. Kiểu xuất phải ràng buộc thông tin bên nhận và SKU theo hồ sơ của phiếu. TV2 và TV3 phát hành một `eip712_schemas.json` với tên, kiểu và thứ tự trường thống nhất, bao gồm kiểu khai báo xuất bù.
- Domain dùng tên và phiên bản từ schema phát hành, cùng `chainId` và `verifyingContract` thực tế. Bên được phân vai gửi giao dịch và ký khai báo. Contract kiểm tra vai trò của caller và signer, hạn ký và nonce. Nonce được đánh dấu đã dùng khi giao dịch thành công. Ký lại fixture theo domain cục bộ hoặc Sepolia tương ứng.
- `deliveryId` là Keccak-256 của chuỗi UTF-8 `BIGBANG-IS355-DELIVERY-{scenarioId}-{itemCode}-{batchNum:04d}`, theo quy ước của trình sinh. `docHash` là Keccak-256 của bytes UTF-8 JSON chuẩn hóa theo schema bàn giao, sắp xếp khóa, bỏ khoảng trắng phân cách và giữ ký tự Unicode. Lưu đúng bytes đã băm ngoài chuỗi và ghi digest trong khai báo ký. Hash đối chiếu được với chứng từ lưu, còn số liệu vật lý do bên ký chịu trách nhiệm.
- Bàn giao test vector có chứng từ chuẩn hóa, message có kiểu, domain, digest, chữ ký và địa chỉ signer kỳ vọng. Dùng cùng vector để kiểm tra Python, Vyper và DApp.

## Dataset và nghiệm thu

| Bộ | Cách sử dụng |
|---|---|
| **Core S01–S20** | Bộ chính mức 2, seed `20260355`. Có 10 giao đủ, 6 thiếu thường, 2 nhận 0 và 2 thiếu đúng một đơn vị. Có 20 phiếu gốc và 10 lượt giao bù. Với luồng mới, dự kiến 20 giao dịch Path A và 60 giao dịch Path B. |
| **S21** | Ca hợp lệ riêng. Xuất 100, nhận 95, đề xuất và xuất bù 5, thực nhận bù 3. Kỳ vọng còn thiếu 2, trạng thái `PartialShortage`, từ chối đề xuất bù lần hai. |
| **S22–S24** | Ca mở rộng tham khảo gồm hai đợt bù, nhiều SKU và SLA. Dùng ngoài tập số liệu chính mức 2. |
| **Fixture lỗi** | Giữ các ca trùng ID, xuất 0, nhận vượt, sai vai trò, sai thứ tự, sửa phiếu đã đóng, sai chữ ký/domain, sửa payload, hết hạn, replay và bù lần hai. Bổ sung ca nhận bù trước khi xuất bù, ký xuất bù sai vai trò và số xuất bù lệch đề xuất đã chấp nhận. |

Mỗi fixture ghi đầu vào, trạng thái ban đầu, hàm và vai trò, sự kiện hoặc lý do từ chối kỳ vọng, trạng thái cuối và số lượng còn thiếu. Với ca từ chối, kiểm tra trạng thái và số liệu vẫn như trước giao dịch.

Gói v2.2 hiện ghi **70 lượt gọi Core và 90 lượt gọi Full** theo mô phỏng cũ. Gắn phiên bản cho fixture mới và tái sinh JSON, CSV và biểu đồ sau khi chốt ABI. Ghi commit chứa trình sinh, lệnh tái sinh và lệnh kiểm tra trong README. Tách kết quả mô phỏng Python, kết quả Ape và kết quả demo Sepolia.

## Đánh giá và Data Analytics

| Cải tiến | Baseline | Cách đo |
|---|---|---|
| **I1. Đối chiếu và đóng phiếu theo số thực nhận** | Ghi số xuất, số nhận và đóng thủ công | So sánh trạng thái và số lượng còn thiếu với kết quả kỳ vọng trên Core và các ca biên. |
| **I2. Xác minh khai báo EIP-712** | Xác thực theo địa chỉ giao dịch | Đếm ca hợp lệ được chấp nhận và ca chữ ký, domain, nonce hoặc hạn ký sai bị từ chối. Đối chiếu gas trên cùng giao dịch hợp lệ. |
| **I3. Gắn hash chứng từ với khai báo** | Lưu mã tham chiếu chứng từ trong luồng có chữ ký | Đối chiếu file gốc và file đã sửa. Báo số ca nhận diện đúng và chênh lệch gas của giao dịch tương ứng. |

Giữ cùng fixture, compiler, optimizer và cấu hình EVM khi so baseline. Ghi số ca chạy và kết quả pass/fail. Lấy `gasUsed` từ receipt, tách gas triển khai khỏi gas theo workflow. Báo cáo số phiếu thiếu, lượng thiếu theo SKU và số giao dịch, gas theo Path A/B. **50% là tỷ lệ phiếu thiếu do thiết kế bộ Core.** Khi trình bày tổng lượng qua nhiều SKU, chỉ gộp các lượng có cùng đơn vị đếm và nêu mẫu số. Số gas còn chờ kết quả chạy được ghi là đang chờ đo.

## Phân công và đầu ra bàn giao

| Thành viên | Đầu ra |
|---|---|
| **TV1 · Báo cáo và phạm vi** | Đồng bộ proposal và báo cáo Tuần 3/4. Giữ bốn công trình với ít nhất ba bài phản biện, đối chiếu DOI và số liệu. Cập nhật sơ đồ, bảng I1–I3 và nguồn số liệu đúng phiên bản. |
| **TV2 · Hợp đồng và Ape** | Chốt ABI, trạng thái, event và kiểm tra chữ ký với TV3. Bàn giao cấu hình mạng, log Ape, receipt gas và thông tin triển khai Sepolia cho TV4/TV5. |
| **TV3 · Data và fixture** | Cập nhật seed/schema, bước xuất bù, test vector và fixture lỗi. Xuất lại JSON, CSV, phân tích Core và ghi lệnh tái lập. |
| **TV4 · DApp và workflow** | Nối thao tác xuất bù vào đúng ABI, dùng chung schema ký và fixture. Vẽ sơ đồ số bước thống nhất, thể hiện ranh giới on-chain/off-chain. |
| **TV5 · Demo và README** | Dùng cùng phiên bản contract, ABI và fixture. Chuẩn bị demo S01, S11, S21 và một ca bị từ chối. Ghi lệnh chạy và link minh chứng. |

Thứ tự bàn giao là **TV2 và TV3 chốt ABI/schema → TV3 tái sinh fixture → TV2 xác nhận Ape → TV4 và TV5 cập nhật demo → TV1 chốt số liệu và báo cáo**. Mỗi bàn giao ghi phiên bản hoặc commit, đường dẫn tệp, lệnh chạy và kết quả đã xác nhận.
