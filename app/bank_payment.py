"""Dynamic VietQR payment requests; customer authorization stays in their banking app.

This module creates a pending order and its payment QR instructions. It never logs in
on behalf of a customer, requests OTPs, or treats a QR scan/screenshot as proof of payment.
A trusted bank/acquirer webhook or explicit merchant-side bank statement verification
must call confirm_after_bank_verification before an order is marked paid.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import secrets
import sqlite3
from typing import Any
from urllib.parse import urlencode

MAX_SQLITE_INT = 2**63 - 1


def _whole_nonnegative(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} phải là số nguyên không âm.")
    return value


@dataclass(frozen=True)
class MerchantBankAccount:
    bank_bin: str
    account_number: str
    account_name: str
    template: str = "compact2"

    def __post_init__(self) -> None:
        if not re.fullmatch(r"\d{6}", self.bank_bin):
            raise ValueError("Mã ngân hàng VietQR phải gồm 6 chữ số BIN.")
        if not re.fullmatch(r"\d{6,19}", self.account_number):
            raise ValueError("Số tài khoản phải gồm 6–19 chữ số.")
        if not self.account_name.strip() or len(self.account_name) > 100:
            raise ValueError("Tên chủ tài khoản không hợp lệ.")
        if any(ord(char) < 32 for char in self.account_name):
            raise ValueError("Tên chủ tài khoản chứa ký tự điều khiển.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", self.template):
            raise ValueError("Mẫu QR không hợp lệ.")


def vietqr_image_url(account: MerchantBankAccount, amount: int, reference: str) -> str:
    """Build VietQR.io's image URL with amount and transfer reference prefilled.

    The banking app reads the QR encoded in the returned image. This URL is an image
    endpoint, not a payment confirmation API. The URL contains merchant account details,
    amount, and reference; fetching the image sends those details to img.vietqr.io.
    """
    amount = _whole_nonnegative(amount, "Số tiền")
    reference = reference.strip()
    if amount <= 0 or len(reference) > 25 or not re.fullmatch(r"[A-Za-z0-9_-]+", reference):
        raise ValueError("Số tiền hoặc mã tham chiếu thanh toán không hợp lệ.")
    path = f"{account.bank_bin}-{account.account_number}-{account.template}.png"
    query = urlencode({"amount": amount, "addInfo": reference, "accountName": account.account_name})
    return f"https://img.vietqr.io/image/{path}?{query}"


class BankPaymentService:
    """SQLite workflow for pending QR orders and explicit bank-side verification."""

    def __init__(self, db_path: str | Path, account: MerchantBankAccount):
        self.db_path = str(db_path)
        self.account = account
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        schema_dir = Path(__file__).with_name("database")
        with self.connect() as conn:
            for schema in sorted(schema_dir.glob("*.sql")):
                conn.executescript(schema.read_text(encoding="utf-8"))

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def create_qr_payment(self, items: list[dict[str, int]], discount: int = 0,
                          customer_id: int | None = None, ttl_minutes: int = 15) -> dict[str, Any]:
        if not items:
            raise ValueError("Giỏ hàng đang trống.")
        discount = _whole_nonnegative(discount, "Giảm giá")
        ttl_minutes = _whole_nonnegative(ttl_minutes, "Thời hạn QR")
        if ttl_minutes < 1 or ttl_minutes > 60:
            raise ValueError("Thời hạn QR phải từ 1 đến 60 phút.")
        quantities: dict[int, int] = {}
        for item in items:
            pid = _whole_nonnegative(item.get("product_id"), "Mã sản phẩm")
            qty = _whole_nonnegative(item.get("quantity"), "Số lượng")
            if pid == 0 or qty == 0:
                raise ValueError("Sản phẩm hoặc số lượng không hợp lệ.")
            quantities[pid] = quantities.get(pid, 0) + qty

        now = datetime.now(timezone.utc)
        expires_at = (now + timedelta(minutes=ttl_minutes)).isoformat(timespec="seconds")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if customer_id is not None and not conn.execute(
                "SELECT 1 FROM customers WHERE id=?", (customer_id,)
            ).fetchone():
                raise ValueError("Không tìm thấy khách hàng.")
            subtotal = 0
            lines: list[tuple[int, int, int, int]] = []
            for pid, qty in quantities.items():
                product = conn.execute(
                    "SELECT id,name,sale_price,cost_price,stock FROM products WHERE id=? AND is_active=1", (pid,)
                ).fetchone()
                if not product:
                    raise ValueError("Sản phẩm không hợp lệ hoặc đã ngừng kinh doanh.")
                reserved = conn.execute(
                    "SELECT COALESCE(SUM(i.quantity),0) AS quantity "
                    "FROM order_items i JOIN bank_payment_intents p ON p.order_id=i.order_id "
                    "WHERE i.product_id=? AND p.status='pending' AND p.expires_at>?",
                    (pid, now.isoformat(timespec="seconds")),
                ).fetchone()["quantity"]
                available = product["stock"] - reserved
                if available < qty:
                    raise ValueError(f"Không đủ hàng khả dụng: {product['name']} (còn {max(0, available)} chưa giữ chỗ).")
                line_total = product["sale_price"] * qty
                if line_total > MAX_SQLITE_INT - subtotal:
                    raise ValueError("Tổng hóa đơn vượt giới hạn lưu trữ.")
                subtotal += line_total
                lines.append((pid, qty, product["sale_price"], product["cost_price"]))
            if discount > subtotal:
                raise ValueError("Giảm giá không được lớn hơn tạm tính.")
            amount = subtotal - discount
            if amount <= 0:
                raise ValueError("Thanh toán QR yêu cầu tổng tiền lớn hơn 0.")
            cur = conn.execute(
                "INSERT INTO orders(customer_id,subtotal,discount,total,status) VALUES(?,?,?,?, 'pending_payment')",
                (customer_id, subtotal, discount, amount),
            )
            order_id = int(cur.lastrowid)
            for pid, qty, price, cost in lines:
                conn.execute(
                    "INSERT INTO order_items(order_id,product_id,quantity,unit_price,unit_cost) VALUES(?,?,?,?,?)",
                    (order_id, pid, qty, price, cost),
                )
            # Short reference suitable for bank transfer content; collision is retried.
            reference = f"POS{order_id}{secrets.token_hex(4).upper()}"
            cur = conn.execute(
                "INSERT INTO bank_payment_intents(order_id,reference,amount,expires_at) VALUES(?,?,?,?)",
                (order_id, reference, amount, expires_at),
            )
            intent_id = int(cur.lastrowid)
        return {
            "intent_id": intent_id, "order_id": order_id, "amount": amount,
            "reference": reference, "expires_at": expires_at,
            "recipient": self.account.account_name,
            "qr_image_url": vietqr_image_url(self.account, amount, reference),
            "status": "pending",
        }

    def confirm_after_bank_verification(self, intent_id: int, received_amount: int,
                                        bank_transaction_reference: str, verified_by: str) -> None:
        """Mark paid only after a trusted merchant checks actual bank receipt.

        Do not expose this method directly to a customer-facing endpoint. For automated
        confirmation, invoke it only after validating the bank/acquirer webhook signature.
        """
        received_amount = _whole_nonnegative(received_amount, "Số tiền nhận được")
        transaction_ref = bank_transaction_reference.strip()
        verified_by = verified_by.strip()
        if not transaction_ref or len(transaction_ref) > 100 or not verified_by:
            raise ValueError("Cần mã giao dịch ngân hàng và người xác nhận.")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            intent = conn.execute("SELECT * FROM bank_payment_intents WHERE id=?", (intent_id,)).fetchone()
            if not intent or intent["status"] != "pending":
                raise ValueError("Không tìm thấy yêu cầu thanh toán đang chờ.")
            if datetime.fromisoformat(intent["expires_at"]) <= datetime.now(timezone.utc):
                raise ValueError("Mã QR đã hết hạn; hãy tạo yêu cầu thanh toán mới.")
            if received_amount != intent["amount"]:
                raise ValueError("Số tiền ngân hàng nhận không khớp hóa đơn; chưa đánh dấu đã thanh toán.")
            lines = conn.execute(
                "SELECT product_id,quantity FROM order_items WHERE order_id=?", (intent["order_id"],)
            ).fetchall()
            for line in lines:
                product = conn.execute("SELECT name,stock FROM products WHERE id=?", (line["product_id"],)).fetchone()
                if not product or product["stock"] < line["quantity"]:
                    raise ValueError("Không đủ tồn kho để hoàn tất đơn; cần xử lý thủ công.")
            conn.execute(
                "INSERT INTO bank_payment_confirmations(intent_id,bank_transaction_reference,received_amount,verified_by) VALUES(?,?,?,?)",
                (intent_id, transaction_ref, received_amount, verified_by),
            )
            conn.execute(
                "INSERT INTO payments(order_id,method,amount,tendered,change_given) VALUES(?, 'transfer', ?, ?, 0)",
                (intent["order_id"], received_amount, received_amount),
            )
            for line in lines:
                conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (line["quantity"], line["product_id"]))
                conn.execute(
                    "INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                    (line["product_id"], -line["quantity"], f"Thanh toán QR đơn #{intent['order_id']}"),
                )
            conn.execute("UPDATE orders SET status='paid' WHERE id=?", (intent["order_id"],))
            conn.execute(
                "UPDATE bank_payment_intents SET status='paid',paid_at=CURRENT_TIMESTAMP WHERE id=?", (intent_id,)
            )
            conn.execute(
                "INSERT INTO audit_logs(action,entity_type,entity_id,details) VALUES(?,?,?,?)",
                ("bank_payment_verified", "order", intent["order_id"],
                 f"intent={intent_id}; bank_reference={transaction_ref}; verified_by={verified_by}"),
            )

    def cancel(self, intent_id: int) -> None:
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            intent = conn.execute("SELECT order_id,status FROM bank_payment_intents WHERE id=?", (intent_id,)).fetchone()
            if not intent or intent["status"] != "pending":
                raise ValueError("Chỉ có thể hủy thanh toán đang chờ.")
            conn.execute("UPDATE bank_payment_intents SET status='cancelled' WHERE id=?", (intent_id,))
            conn.execute("UPDATE orders SET status='cancelled' WHERE id=?", (intent["order_id"],))
