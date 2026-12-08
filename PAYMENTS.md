# POS dynamic bank QR payments

## Payment flow

1. The cashier scans the products' barcodes into the POS cart. A barcode identifies a product; it is **not** the merchant's payment QR.
2. The POS calls `BankPaymentService.create_qr_payment(items, discount, customer_id)` to create a **pending** order. It reserves stock against other pending QR carts but does not reduce inventory or record revenue yet.
3. Display `qr_image_url` on the cashier screen. The customer scans it with a supported banking app; the bank QR carries the configured merchant recipient, amount in VND, and a short order reference. The customer reviews the recipient and amount and authorizes in their own bank app, including any bank OTP/biometric step. The POS must never ask for or collect that OTP.
4. A QR scan, customer screenshot, or success screen shown by the customer is **not** proof of receipt. Only after a trusted bank/acquirer callback with validated signature, or a cashier/manager checking the merchant's own bank statement, call `confirm_after_bank_verification(...)` with the actual received amount and bank transaction reference. A mismatched amount or duplicate reference is rejected. Inventory is decremented and the order becomes paid in the same SQLite transaction.
5. Cancel abandoned requests with `cancel(intent_id)`. QR expiry is 15 minutes by default (configurable 1–60); expired reservations no longer count against stock.

This repository does not include bank credentials, bank API keys, webhook signing keys, or automatic payment confirmation. Do not mark an order paid based on customer-controlled input. For unattended confirmation, integrate an official bank/acquirer provider and validate its webhook signature before calling the confirmation function.

## Configure merchant account

Create a `MerchantBankAccount(bank_bin, account_number, account_name)` using the shop owner's bank BIN and account number. Ask the owner to supply/confirm those details before production setup; never commit them to source control. The QR image endpoint is `img.vietqr.io`; its URL contains the merchant account, amount, and order reference. Loading the image sends these details to that third-party image service and requires internet. Review its terms/privacy and the receiving bank's support before use. The recipient and amount must always be visibly checked by the customer in their bank app.

## Java and C++ helpers

The Java and C++ modules build the same VietQR image URL for integration or command-line testing; they do not process money, store credentials, access bank apps, or confirm payments.

```sh
cd java-payment && mvn package
cmake -S cpp-payment -B build && cmake --build build
./build/vietqr-url 970415 123456789012 'CUA HANG TEST' 19000 POS123ABC
```

The Python service is the source of truth for SQLite order state and stock reservation. Connect a Java/C++ front end through a locally authenticated application interface if needed; do not make a public unauthenticated endpoint for payment confirmation.
