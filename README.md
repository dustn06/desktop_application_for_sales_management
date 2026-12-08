# Quản lý bán hàng trên máy tính (POS)

Ứng dụng desktop quản lý bán hàng viết bằng **Python/Tkinter**, lưu dữ liệu bằng **SQLite**; có thể bật phần mở rộng tính toán Rust/PyO3. Chạy bằng `python -m app`.

## Tính năng

- Tổng quan doanh thu, đơn hàng, lợi nhuận gộp và cảnh báo tồn kho thấp.
- Quản lý sản phẩm, SKU, danh mục, giá vốn/giá bán, mã vạch và tồn kho.
- POS, tìm sản phẩm theo tên/SKU/mã vạch, giỏ hàng, giảm giá và thanh toán.
- Lưu đơn hàng, chi tiết giá vốn tại thời điểm bán, giao dịch kho và khách hàng trong SQLite.
- Lịch sử đơn hàng, báo cáo, sản phẩm bán chạy.
- **Tra cứu barcode chính xác:** `StoreDB.find_product_by_code()` khớp mã vạch đầy đủ (ưu tiên) hoặc SKU. Máy quét barcode kiểu USB thường nhập chuỗi như bàn phím; có thể dùng giá trị đó để tra cứu sản phẩm, không cần SDK máy quét riêng. Mỗi mã vạch không rỗng chỉ được gán cho một sản phẩm.
- **Tính tiền an toàn hơn:** tiền VND và số lượng dùng số nguyên; từ chối số thập phân/âm, gộp các dòng trùng sản phẩm trước khi kiểm tra tồn kho, và kiểm tra tổng hóa đơn vượt giới hạn SQLite. `change_due()` kiểm tra tiền khách đưa và tính tiền thối.
- **Gợi ý tồn kho offline:** `StoreDB.smart_inventory_insights()` phân tích lượng bán trong kỳ, tồn kho và ngưỡng cảnh báo để đưa ra khuyến nghị có giải thích. Đây là phân tích quy tắc minh bạch, không phải mô hình AI tạo sinh; không gửi dữ liệu cửa hàng ra ngoài.
- Sao lưu SQLite nhất quán bằng `StoreDB.backup_to()` và xuất danh sách đơn hàng CSV bằng `StoreDB.export_orders_csv()`.

> Gợi ý doanh số là tham khảo dựa trên dữ liệu lịch sử, không phải dự báo chắc chắn. Cần xác nhận chính sách thuế, hóa đơn và quy định kế toán phù hợp với cửa hàng trước khi dùng thực tế. Bản hiện tại là MVP, chưa có đăng nhập/ phân quyền hoàn chỉnh, in hóa đơn, xử lý hoàn/đổi hàng hoặc đồng bộ nhiều máy.

## Chạy ứng dụng

Yêu cầu Python 3.10 trở lên và Tkinter (một số Linux cần cài `python3-tk`).

```bash
python -m app
```

Cài pytest và chạy kiểm thử:

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Tính năng Rust tùy chọn

```bash
python -m pip install maturin
maturin develop --manifest-path rust-core/Cargo.toml
```

Ứng dụng vẫn chạy với phép tính Python khi chưa biên dịch module Rust.

## Cấu trúc

```text
app/                    Giao diện desktop và truy cập dữ liệu
app/database/           Lược đồ SQLite ban đầu
rust-core/              Phần mở rộng Rust/PyO3 tùy chọn
tests/                  Kiểm thử
```

Cơ sở dữ liệu mặc định nằm tại `data/store.db`. Nên sao lưu định kỳ và kiểm tra bản sao lưu có thể khôi phục được.
