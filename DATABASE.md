# Cơ sở dữ liệu POS

Hai migration SQLite được tải theo thứ tự tên file khi `StoreDB` khởi tạo:

- `001_initial.sql`: sản phẩm, khách hàng, đơn hàng, mặt hàng, giao dịch kho, người dùng.
- `002_extended.sql`: nhà cung cấp, đơn nhập hàng, thanh toán, khuyến mãi, hóa đơn, audit log, cấu hình, index.

Cơ chế mở rộng dùng `CREATE TABLE IF NOT EXISTS` và `CREATE INDEX IF NOT EXISTS`, nên an toàn khi khởi động nhiều lần.

## Module nghiệp vụ mở rộng

`app/database_store.py` cung cấp:

- `add_supplier()` và `suppliers()`.
- `create_purchase_order()` tạo đơn nhập ở trạng thái `draft`.
- `receive_purchase_order()` cộng tồn kho trong transaction và ghi stock movement.
- `record_payment()` lưu tiền mặt/thẻ/chuyển khoản/wallet/credit.
- `create_invoice()` tạo số hóa đơn duy nhất theo ngày và mã đơn.
- `set_setting()` / `get_setting()` lưu cấu hình cửa hàng.
- `audit()` ghi nhật ký thao tác.

## Bảo mật dữ liệu

- `PRAGMA foreign_keys = ON` luôn bật cho mỗi kết nối.
- Chế độ WAL giảm xung đột đọc/ghi trên SQLite desktop.
- Bất kỳ lần nhận hàng hoặc checkout nào cũng cần chạy trong transaction.
- Không sao chép database khi đang ghi mà không dùng API backup của SQLite.

Mọi thay đổi thanh toán/tồn kho nên được backup trước khi deploy và kiểm thử bằng `python -m pytest`.
