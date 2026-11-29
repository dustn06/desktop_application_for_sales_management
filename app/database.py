"""SQLite persistence and transaction-safe sales operations."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "store.db"
SCHEMA = Path(__file__).with_name("database") / "001_initial.sql"


def _total(subtotal: int, discount: int) -> int:
    """Use the optional Rust implementation when it has been built."""
    try:
        from rust_core import calculate_total  # type: ignore[import-not-found]
        return int(calculate_total(subtotal, discount))
    except ImportError:
        return max(0, subtotal - discount)


class StoreDB:
    def __init__(self, path: str | Path = DEFAULT_DB):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA.read_text(encoding="utf-8"))

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def products(self, search: str = "") -> list[dict[str, Any]]:
        term = f"%{search.strip()}%"
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM products WHERE is_active=1 AND (?='' OR name LIKE ? OR sku LIKE ? OR barcode LIKE ?) ORDER BY name",
                (search.strip(), term, term, term),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_product(self, product_id: int | None, sku: str, barcode: str, name: str,
                     category: str, cost: int, price: int, stock: int, low_stock: int) -> None:
        if not sku.strip() or not name.strip():
            raise ValueError("SKU và tên sản phẩm không được để trống.")
        if min(cost, price, stock, low_stock) < 0:
            raise ValueError("Giá và số lượng không được âm.")
        with self.connect() as conn:
            if product_id:
                before = conn.execute("SELECT stock FROM products WHERE id=?", (product_id,)).fetchone()
                if not before:
                    raise ValueError("Không tìm thấy sản phẩm.")
                conn.execute("UPDATE products SET sku=?, barcode=?, name=?, category=?, cost_price=?, sale_price=?, stock=?, low_stock=? WHERE id=?",
                             (sku.strip(), barcode.strip(), name.strip(), category.strip(), cost, price, stock, low_stock, product_id))
                delta = stock - before["stock"]
            else:
                cur = conn.execute("INSERT INTO products(sku,barcode,name,category,cost_price,sale_price,stock,low_stock) VALUES(?,?,?,?,?,?,?,?)",
                                   (sku.strip(), barcode.strip(), name.strip(), category.strip(), cost, price, stock, low_stock))
                product_id, delta = cur.lastrowid, stock
            if delta:
                conn.execute("INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                             (product_id, delta, "Cập nhật sản phẩm"))

    def delete_product(self, product_id: int) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE products SET is_active=0 WHERE id=?", (product_id,))

    def customers(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM customers ORDER BY name").fetchall()]

    def add_customer(self, name: str, phone: str, email: str = "") -> None:
        if not name.strip():
            raise ValueError("Tên khách hàng không được để trống.")
        with self.connect() as conn:
            conn.execute("INSERT INTO customers(name,phone,email) VALUES(?,?,?)", (name.strip(), phone.strip(), email.strip()))

    def checkout(self, items: list[dict[str, int]], discount: int = 0, customer_id: int | None = None) -> int:
        if not items:
            raise ValueError("Giỏ hàng đang trống.")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            subtotal = 0
            lines: list[tuple[int, int, int, int]] = []
            for item in items:
                qty = int(item["quantity"])
                product = conn.execute("SELECT id,name,sale_price,cost_price,stock FROM products WHERE id=? AND is_active=1", (item["product_id"],)).fetchone()
                if not product or qty <= 0:
                    raise ValueError("Sản phẩm không hợp lệ hoặc số lượng không đúng.")
                if product["stock"] < qty:
                    raise ValueError(f"Không đủ tồn kho: {product['name']} (còn {product['stock']}).")
                subtotal += product["sale_price"] * qty
                lines.append((product["id"], qty, product["sale_price"], product["cost_price"]))
            if discount < 0 or discount > subtotal:
                raise ValueError("Mức giảm giá không hợp lệ.")
            total = _total(subtotal, discount)
            cur = conn.execute("INSERT INTO orders(customer_id,subtotal,discount,total,status) VALUES(?,?,?,?, 'paid')",
                               (customer_id, subtotal, discount, total))
            order_id = int(cur.lastrowid)
            for product_id, qty, price, cost in lines:
                conn.execute("INSERT INTO order_items(order_id,product_id,quantity,unit_price,unit_cost) VALUES(?,?,?,?,?)",
                             (order_id, product_id, qty, price, cost))
                conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, product_id))
                conn.execute("INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                             (product_id, -qty, f"Bán hàng #{order_id}"))
            return order_id

    def orders(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT o.*, c.name AS customer_name FROM orders o LEFT JOIN customers c ON c.id=o.customer_id ORDER BY o.created_at DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def summary(self, day: str | None = None) -> dict[str, int]:
        day = day or date.today().isoformat()
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS order_count, COALESCE(SUM(total),0) AS revenue FROM orders WHERE status='paid' AND date(created_at)=?", (day,)).fetchone()
            profit = conn.execute("SELECT COALESCE(SUM((i.unit_price-i.unit_cost)*i.quantity),0) AS value FROM order_items i JOIN orders o ON o.id=i.order_id WHERE o.status='paid' AND date(o.created_at)=?", (day,)).fetchone()["value"]
            low = conn.execute("SELECT COUNT(*) AS value FROM products WHERE is_active=1 AND stock<=low_stock").fetchone()["value"]
            return {"orders": row["order_count"], "revenue": row["revenue"], "profit": profit, "low_stock": low}

    def top_products(self, limit: int = 5) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT p.name, SUM(i.quantity) AS quantity FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id WHERE o.status='paid' AND date(o.created_at)=? GROUP BY p.id ORDER BY quantity DESC LIMIT ?", (date.today().isoformat(), limit)).fetchall()
            return [dict(r) for r in rows]
