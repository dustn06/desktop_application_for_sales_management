# Desktop POS bán hàng

Ứng dụng Python/Tkinter và SQLite có thêm các thư viện tích hợp Java, C++ cho quy trình mã QR thanh toán ngân hàng.

## Mã vạch và thanh toán QR

Máy quét mã vạch sản phẩm (thường là USB HID) nhập mã SKU/barcode vào giỏ hàng; mã đó dùng để nhận diện sản phẩm, không phải mã thanh toán. Khi chốt giỏ, `app.bank_payment.BankPaymentService.create_qr_payment()` tạo đơn chờ và URL ảnh VietQR gồm người nhận, số tiền VND và mã tham chiếu. Khách hàng dùng ứng dụng ngân hàng quét QR, kiểm tra người nhận/số tiền rồi tự xác nhận và nhập OTP/biometric trong app ngân hàng. POS không yêu cầu hoặc xử lý OTP.

Đơn chỉ thành `paid` sau khi ngân hàng/acquirer gửi webhook đã xác thực hoặc nhân viên kiểm tra giao dịch vào tài khoản cửa hàng và gọi `confirm_after_bank_verification()`. Không xác nhận dựa trên ảnh chụp hoặc màn hình do khách hàng đưa ra.

Xem cấu hình, riêng tư dữ liệu và hướng dẫn tại [`PAYMENTS.md`](PAYMENTS.md). Cần cấu hình chính xác BIN, tài khoản và tên chủ cửa hàng; không commit dữ liệu đó vào repo. Tạo ảnh QR qua `img.vietqr.io` cần internet và gửi thông tin tài khoản, số tiền, mã đơn cho dịch vụ ảnh.

## Modules

- `app/`: ứng dụng Python desktop và dịch vụ SQLite.
- `java-payment/`: Java 17 helper tạo VietQR image URL.
- `cpp-payment/`: C++17 helper và command line tạo VietQR image URL.
- `tests/`: kiểm thử unit/integration SQLite.

## Chạy kiểm thử

```sh
python -m pip install -e ".[dev]"
python -m pytest
```

Java/C++ helpers là tùy chọn. Hướng dẫn build nằm trong `PAYMENTS.md`.
