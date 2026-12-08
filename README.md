# Desktop POS bán hàng

Ứng dụng quản lý bán hàng desktop với Python/Tkinter, SQLite, SQL, Java, Rust và C++. Các ngôn ngữ có vai trò riêng; xem [`LANGUAGES.md`](LANGUAGES.md) để biết kiến trúc và lệnh build.

Rust core hiện bổ sung tính tổng dòng hàng có kiểm tra overflow, chiết khấu theo basis point, tiền thối, gợi ý nhập hàng theo tốc độ bán và chuẩn hóa/kiểm checksum mã vạch. Xem [`rust-core/README.md`](rust-core/README.md).

## Tính năng

- POS, quét barcode, quản lý sản phẩm/kho và đơn hàng.
- Thanh toán VND số nguyên, mã QR VietQR theo đúng người nhận/số tiền và quy trình xác minh giao dịch.
- SQL migrations cho bán hàng, thanh toán, trả hàng, ca thu ngân và báo cáo.
- Java/Rust/C++ libraries cho các nghiệp vụ thanh toán hoặc tính toán cần thiết.

## Kiểm thử

```sh
python -m pip install -e ".[dev]"
python -m pytest
cargo test --manifest-path rust-core/Cargo.toml
(cd java-payment && mvn test)
cmake -S cpp-payment -B build && cmake --build build && ctest --test-dir build
```

Quy trình QR và lưu ý xác minh được giải thích trong [`PAYMENTS.md`](PAYMENTS.md). Không commit số tài khoản ngân hàng, khóa API hay bí mật webhook vào repository.
