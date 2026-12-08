# Quản lý bán hàng trên máy tính (POS)

Ứng dụng desktop quản lý bán hàng cho cửa hàng vừa và nhỏ, viết bằng **Python/Tkinter** và **SQLite**; tính toán hiệu năng có phần mở rộng Rust/PyO3 tùy chọn.

## Tính năng

- Bán hàng POS, giỏ hàng, mã vạch/SKU, khách hàng và giảm giá.
- Thanh toán chính xác bằng số nguyên VND, kiểm tra tiền thối và tồn kho trong transaction.
- Gợi ý nhập hàng offline dựa trên tốc độ bán, ngưỡng tồn kho và số ngày dự báo.
- Quản lý khách hàng, sản phẩm, lịch sử đơn hàng và báo cáo lợi nhuận gộp.
- Barcode: chuẩn hóa mã quét, tra cứu chính xác và kiểm tra checksum EAN/UPC.
- Hóa đơn HTML có thể lưu và in bằng trình duyệt/máy in hệ thống.
- Nhập danh mục bằng CSV, xuất đơn hàng CSV/JSON và sao lưu SQLite nhất quán.
- Mô-đun người dùng/cấm đăng nhập sẵn với hash PBKDF2, phân quyền ở bước tiếp theo.
- Lược đồ mở rộng cho nhà cung cấp, đơn nhập hàng, thanh toán nhiều phương thức, khuyến mãi, hóa đơn và audit log.

## Cấu trúc mã nguồn

```text
app/
  ai_assistant.py       Gợi ý tồn kho offline có thể giải thích
  auth.py               Mã hóa và xác thực mật khẩu
  barcode_service.py    Chuẩn hóa và kiểm tra mã vạch
  billing.py            Tính tiền VND bằng số nguyên
  database.py           Truy cập SQLite và nghiệp vụ checkout
  import_export.py      Nhập CSV / xuất JSON
  invoice.py            Tạo hóa đơn HTML
  ui.py                 Giao diện Tkinter
  database/
    001_initial.sql
    002_extended.sql
rust-core/
  src/lib.rs
 tests/
```

## Chạy

```bash
python -m pip install -e ".[dev]"
python -m app
python -m pytest
```

## Kết nối máy quét mã vạch

Máy quét USB trong chế độ HID hoạt động như bàn phím: đặt con trỏ vào ô tìm kiếm POS, quét mã và nhấn Enter nếu máy quét được cấu hình gửi suffix Enter. Bản ứng dụng tra cứu barcode/SKU theo chuỗi hoàn toàn, không gửi dữ liệu ra dịch vụ ngoài.

## Lưu ý

Ứng dụng offline là MVP. Trước triển khai thực tế cần thêm đăng nhập UI, phân quyền, in hóa đơn, hoàn hàng, đồng bộ nhiều máy, quy trình khóa hóa đơn và sao lưu được kiểm thử định kỳ.
