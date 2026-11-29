# Desktop Sales Management (POS)

Ứng dụng quản lý bán hàng desktop viết bằng **Python (Tkinter)**, **SQLite/SQL** và có **Rust (PyO3)** tùy chọn để xử lý phép tính tiền. Giao diện tiếng Việt, chạy offline, không cần dịch vụ ngoài.

## Tính năng hiện có

- Dashboard: doanh thu hôm nay, số đơn, cảnh báo tồn kho thấp.
- Sản phẩm: xem/tìm theo tên, SKU hoặc mã vạch; thêm, sửa, xóa.
- POS: thêm mặt hàng vào giỏ bằng cách nhấp đúp, chỉnh số lượng, áp dụng giảm giá, chọn khách hàng theo tên/số điện thoại và thanh toán.
- Thanh toán được lưu trong một transaction SQL; tồn kho giảm cùng lúc với việc tạo đơn.
- Đơn hàng và báo cáo doanh thu/lợi nhuận theo ngày.
- Khách hàng: xem danh sách và thông tin liên hệ.
- CSDL SQLite được tạo tự động tại `data/store.db`.

> Đây là bộ khung MVP. In hóa đơn vật lý, xuất Excel, quản lý ca làm, đăng nhập/phân quyền đầy đủ và báo cáo theo tháng/năm là các phần mở rộng tiếp theo. Không nên dùng dữ liệu mẫu hoặc ứng dụng này làm hệ thống kế toán/thuế chính thức nếu chưa kiểm thử và bổ sung quy trình sao lưu phù hợp.

## Chạy ứng dụng

Yêu cầu Python 3.10 trở lên và Tkinter (thường có sẵn; một số bản Linux cần cài gói `python3-tk`).

```bash
python -m app
```

Windows có thể chạy `python -m app` trong PowerShell hoặc Command Prompt.

## Rust tùy chọn

Ứng dụng vẫn chạy bình thường nếu chưa cài phần mở rộng Rust; Python tự dùng phép tính dự phòng. Để biên dịch module PyO3 bằng maturin:

```bash
python -m pip install maturin
maturin develop --manifest-path rust-core/Cargo.toml
```

## Cấu trúc

```text
app/                    Giao diện desktop và lớp truy cập dữ liệu
app/database/            Lược đồ SQL khởi tạo
rust-core/               Phần mở rộng Rust/PyO3 không bắt buộc
 tests/                  Kiểm thử nghiệp vụ cơ bản
```

## Lưu ý dữ liệu

Tạo bản sao lưu khi ứng dụng đã đóng bằng cách sao chép `data/store.db`. Trước khi triển khai cho nhiều máy/nhân viên, cần bổ sung xác thực an toàn, phân quyền thực sự, nhật ký kiểm toán và chiến lược đồng bộ/sao lưu.
