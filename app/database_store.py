"""Database layer for the POS, including supplier, purchasing and payment records."""
from __future__ import annotations

from datetime import date
from pathlib import Path
import sqlite3
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "store.db"
SCHEMA_DIRECTORY = Path(__file__).with_name("database")


class StoreDB:
    def __init__(self, path: str | Path = DEFAULT_DB):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            for schema in sorted(SCHEMA_DIRECTORY.glob("*.sql")):
                conn.executescript(schema.read_text(encoding="utf-8"))

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def add_supplier(self, name: str, phone: str = "", email: str = "", address: str = "") -> int:
        name = name.strip()
        if not name:
            raise ValueError("Tên nhà cung cấp không được để trống.")
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO suppliers(name,phone,email,address) VALUES(?,?,?,?)",
                (name, phone.strip(), email.strip(), address.strip()),
            )
            return int(cur.lastrowid)

    def suppliers(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM suppliers WHERE is_active=1 ORDER BY name"
            ).fetchall()]

    def create_purchase_order(self, supplier_id: int, items: list[dict[str, int]], note: str = "") -> int:
        if not items:
            raise ValueError("Đơn nhập hàng không có mặt hàng.")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            supplier = conn.execute("SELECT id FROM suppliers WHERE id=? AND is_active=1", (supplier_id,)).fetchone()
            if not supplier:
                raise ValueError("Không tìm thấy nhà cung cấp.")
            subtotal = 0
            for item in items:
                quantity = int(item["quantity"])
                cost = int(item["unit_cost"])
                product_id = int(item["product_id"])
                if quantity <= 0 or cost < 0:
                    raise ValueError("Số lượng hoặc giá nhập không hợp lệ.")
                if not conn.execute("SELECT 1 FROM products WHERE id=? AND is_active=1", (product_id,)).fetchone():
                    raise ValueError("Sản phẩm nhập hàng không hợp lệ.")
                subtotal += quantity * cost
            cur = conn.execute(
                "INSERT INTO purchase_orders(supplier_id,subtotal,status,note) VALUES(?,?, 'draft',?)",
                (supplier_id, subtotal, note.strip()),
            )
            purchase_id = int(cur.lastrowid)
            for item in items:
                conn.execute(
                    "INSERT INTO purchase_order_items(purchase_order_id,product_id,quantity,unit_cost) VALUES(?,?,?,?)",
                    (purchase_id, int(item["product_id"]), int(item["quantity"]), int(item["unit_cost"])),
                )
            return purchase_id

    def receive_purchase_order(self, purchase_id: int) -> None:
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            purchase = conn.execute("SELECT * FROM purchase_orders WHERE id=?", (purchase_id,)).fetchone()
            if not purchase:
                raise ValueError("Không tìm thấy đơn nhập hàng.")
            if purchase["status"] != "draft":
                raise ValueError("Đơn nhập hàng đã được xử lý.")
            rows = conn.execute(
                "SELECT * FROM purchase_order_items WHERE purchase_order_id=?", (purchase_id,)
            ).fetchall()
            if not rows:
                raise ValueError("Đơn nhập hàng không có mặt hàng.")
            for row in rows:
                conn.execute("UPDATE products SET stock=stock+? WHERE id=?", (row["quantity"], row["product_id"]))
                conn.execute(
                    "INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                    (row["product_id"], row["quantity"], f"Nhập hàng #{purchase_id}"),
                )
            conn.execute("UPDATE purchase_orders SET status='received' WHERE id=?", (purchase_id,))

    def record_payment(self, order_id: int, method: str, amount: int,
                       tendered: int = 0, change_given: int = 0) -> int:
        method = method.lower().strip()
        if method not in {"cash", "card", "transfer", "wallet", "credit"}:
            raise ValueError("Phương thức thanh toán không hợp lệ.")
        if any(isinstance(value, bool) or not isinstance(value, int) or value < 0
               for value in (amount, tendered, change_given)):
            raise ValueError("Số tiền thanh toán phải là số nguyên không âm.")
        with self.connect() as conn:
            if not conn.execute("SELECT 1 FROM orders WHERE id=?", (order_id,)).fetchone():
                raise ValueError("Không tìm thấy đơn hàng.")
            cur = conn.execute(
                "INSERT INTO payments(order_id,method,amount,tendered,change_given) VALUES(?,?,?,?,?)",
                (order_id, method, amount, tendered, change_given),
            )
            conn.execute(
                "INSERT INTO audit_logs(action,entity_type,entity_id,details) VALUES(?,?,?,?)",
                ("record_payment", "order", order_id, f"method={method};amount={amount}"),
            )
            return int(cur.lastrowid)

    def set_setting(self, key: str, value: str) -> None:
        key = key.strip()
        if not key:
            raise ValueError("Tên cấu hình không được để trống.")
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO app_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def get_setting(self, key: str, default: str = "") -> str:
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM app_settings WHERE key=?", (key.strip(),)).fetchone()
            return row["value"] if row else default

    def create_invoice(self, order_id: int) -> str:
        with self.connect() as conn:
            order = conn.execute("SELECT id FROM orders WHERE id=?", (order_id,)).fetchone()
            if not order:
                raise ValueError("Không tìm thấy đơn hàng.")
            existing = conn.execute("SELECT invoice_number FROM invoices WHERE order_id=?", (order_id,)).fetchone()
            if existing:
                return existing["invoice_number"]
            invoice_number = f"INV-{date.today().strftime('%Y%m%d')}-{order_id:06d}"
            conn.execute("INSERT INTO invoices(order_id,invoice_number) VALUES(?,?)",
                         (order_id, invoice_number))
            conn.execute("INSERT INTO audit_logs(action,entity_type,entity_id,details) VALUES(?,?,?,?)",
                         ("create_invoice", "order", order_id, invoice_number))
            return invoice_number

    def audit(self, action: str, entity_type: str, entity_id: int | None = None,
              details: str = "", user_id: int | None = None) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO audit_logs(user_id,action,entity_type,entity_id,details) VALUES(?,?,?,?,?)",
                (user_id, action, entity_type, entity_id, details),
            )
            return int(cur.lastrowid)
