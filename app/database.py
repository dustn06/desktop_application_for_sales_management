"""SQLite persistence and transaction-safe sales operations."""
from __future__ import annotations

import csv
import sqlite3
from datetime import date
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


def _whole_vnd(value: Any, label: str) -> int:
    """Accept only whole, non-negative VND amounts/quantities; never truncate floats."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} phải là số nguyên không âm.")
    return value


def change_due(total: int, tendered: int) -> int:
    """Return cash change, rejecting underpayment and fractional/negative values."""
    total = _whole_vnd(total, "Tổng thanh toán")
    tendered = _whole_vnd(tendered, "Tiền khách đưa")
    if tendered < total:
        raise ValueError("Tiền khách đưa chưa đủ thanh toán.")
    return tendered - total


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

    def find_product_by_code(self, code: str) -> dict[str, Any] | None:
        """Resolve an exact scanner value (barcode first, then SKU), not a substring."""
        code = code.strip()
        if not code:
            return None
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM products WHERE is_active=1 AND barcode=? ORDER BY id LIMIT 1",
                (code,),
            ).fetchone()
            if row is None:
                row = conn.execute(
                    "SELECT * FROM products WHERE is_active=1 AND sku=? LIMIT 1", (code,)
                ).fetchone()
        return dict(row) if row else None

    def save_product(self, product_id: int | None, sku: str, barcode: str, name: str,
                     category: str, cost: int, price: int, stock: int, low_stock: int) -> None:
        if not sku.strip() or not name.strip():
            raise ValueError("SKU và tên sản phẩm không được để trống.")
        for value, label in ((cost, "Giá nhập"), (price, "Giá bán"),
                             (stock, "Tồn kho"), (low_stock, "Ngưỡng tồn kho")):
            _whole_vnd(value, label)
        sku, barcode = sku.strip(), barcode.strip()
        with self.connect() as conn:
            if barcode and conn.execute(
                "SELECT 1 FROM products WHERE barcode=? AND id != COALESCE(?, -1)",
                (barcode, product_id),
            ).fetchone():
                raise ValueError("Mã vạch đã được gán cho một sản phẩm khác.")
            if product_id:
                before = conn.execute("SELECT stock FROM products WHERE id=?", (product_id,)).fetchone()
                if not before:
                    raise ValueError("Không tìm thấy sản phẩm.")
                conn.execute(
                    "UPDATE products SET sku=?, barcode=?, name=?, category=?, cost_price=?, sale_price=?, stock=?, low_stock=? WHERE id=?",
                    (sku, barcode, name.strip(), category.strip(), cost, price, stock, low_stock, product_id),
                )
                delta = stock - before["stock"]
            else:
                cur = conn.execute(
                    "INSERT INTO products(sku,barcode,name,category,cost_price,sale_price,stock,low_stock) VALUES(?,?,?,?,?,?,?,?)",
                    (sku, barcode, name.strip(), category.strip(), cost, price, stock, low_stock),
                )
                product_id, delta = cur.lastrowid, stock
            if delta:
                conn.execute(
                    "INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                    (product_id, delta, "Cập nhật sản phẩm"),
                )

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
            conn.execute("INSERT INTO customers(name,phone,email) VALUES(?,?,?)",
                         (name.strip(), phone.strip(), email.strip()))

    def checkout(self, items: list[dict[str, int]], discount: int = 0,
                 customer_id: int | None = None) -> int:
        if not items:
            raise ValueError("Giỏ hàng đang trống.")
        discount = _whole_vnd(discount, "Mức giảm giá")
        # Merge repeated product lines so stock is validated against the actual total quantity.
        quantities: dict[int, int] = {}
        for item in items:
            product_id = _whole_vnd(item.get("product_id"), "Mã sản phẩm")
            qty = _whole_vnd(item.get("quantity"), "Số lượng")
            if product_id == 0 or qty == 0:
                raise ValueError("Sản phẩm không hợp lệ hoặc số lượng không đúng.")
            quantities[product_id] = quantities.get(product_id, 0) + qty
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if customer_id is not None and not conn.execute(
                "SELECT 1 FROM customers WHERE id=?", (customer_id,)
            ).fetchone():
                raise ValueError("Không tìm thấy khách hàng.")
            subtotal = 0
            lines: list[tuple[int, int, int, int]] = []
            for product_id, qty in quantities.items():
                product = conn.execute(
                    "SELECT id,name,sale_price,cost_price,stock FROM products WHERE id=? AND is_active=1",
                    (product_id,),
                ).fetchone()
                if not product:
                    raise ValueError("Sản phẩm không hợp lệ hoặc đã ngừng kinh doanh.")
                if product["stock"] < qty:
                    raise ValueError(f"Không đủ tồn kho: {product['name']} (còn {product['stock']}).")
                line_total = product["sale_price"] * qty
                if line_total > 2**63 - 1 - subtotal:
                    raise ValueError("Tổng hóa đơn vượt giới hạn lưu trữ.")
                subtotal += line_total
                lines.append((product["id"], qty, product["sale_price"], product["cost_price"]))
            if discount > subtotal:
                raise ValueError("Mức giảm giá không hợp lệ.")
            total = _total(subtotal, discount)
            cur = conn.execute(
                "INSERT INTO orders(customer_id,subtotal,discount,total,status) VALUES(?,?,?,?, 'paid')",
                (customer_id, subtotal, discount, total),
            )
            order_id = int(cur.lastrowid)
            for product_id, qty, price, cost in lines:
                conn.execute(
                    "INSERT INTO order_items(order_id,product_id,quantity,unit_price,unit_cost) VALUES(?,?,?,?,?)",
                    (order_id, product_id, qty, price, cost),
                )
                conn.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty, product_id))
                conn.execute(
                    "INSERT INTO stock_movements(product_id,quantity_delta,note) VALUES(?,?,?)",
                    (product_id, -qty, f"Bán hàng #{order_id}"),
                )
            return order_id

    def orders(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT o.*, c.name AS customer_name FROM orders o LEFT JOIN customers c ON c.id=o.customer_id ORDER BY o.created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def summary(self, day: str | None = None) -> dict[str, int]:
        day = day or date.today().isoformat()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS order_count, COALESCE(SUM(total),0) AS revenue FROM orders WHERE status='paid' AND date(created_at)=?",
                (day,),
            ).fetchone()
            profit = conn.execute(
                "SELECT COALESCE(SUM((i.unit_price-i.unit_cost)*i.quantity),0) AS value FROM order_items i JOIN orders o ON o.id=i.order_id WHERE o.status='paid' AND date(o.created_at)=?",
                (day,),
            ).fetchone()["value"]
            low = conn.execute(
                "SELECT COUNT(*) AS value FROM products WHERE is_active=1 AND stock<=low_stock"
            ).fetchone()["value"]
            return {"orders": row["order_count"], "revenue": row["revenue"],
                    "profit": profit, "low_stock": low}

    def top_products(self, limit: int = 5) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT p.name, SUM(i.quantity) AS quantity FROM order_items i JOIN products p ON p.id=i.product_id JOIN orders o ON o.id=i.order_id WHERE o.status='paid' AND date(o.created_at)=date('now','localtime') GROUP BY p.id ORDER BY quantity DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def smart_inventory_insights(self, days: int = 30) -> list[dict[str, Any]]:
        """Explainable, offline sales-velocity and reorder suggestions (no cloud/AI claims)."""
        days = _whole_vnd(days, "Số ngày")
        if days == 0:
            raise ValueError("Số ngày phải lớn hơn 0.")
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT p.id,p.name,p.stock,p.low_stock,COALESCE(SUM(i.quantity),0) AS sold "
                "FROM products p LEFT JOIN order_items i ON i.product_id=p.id "
                "LEFT JOIN orders o ON o.id=i.order_id AND o.status='paid' "
                "AND o.created_at >= datetime('now', ?) "
                "WHERE p.is_active=1 GROUP BY p.id ORDER BY sold DESC, p.name",
                (f"-{days} days",),
            ).fetchall()
        insights = []
        for row in rows:
            average_daily = row["sold"] / days
            if row["stock"] <= row["low_stock"]:
                message = "Sắp hết hàng: kiểm tra và bổ sung tồn kho."
            elif average_daily and row["stock"] / average_daily <= 7:
                message = "Bán nhanh: tồn kho ước tính còn tối đa 7 ngày theo tốc độ gần đây."
            elif row["sold"] == 0:
                message = "Chưa ghi nhận bán trong kỳ: cân nhắc kiểm tra nhu cầu và tồn kho."
            else:
                message = "Tồn kho đang ở mức ổn định theo doanh số gần đây."
            insights.append({"product_id": row["id"], "name": row["name"],
                             "stock": row["stock"], "sold": row["sold"],
                             "average_daily": average_daily, "message": message})
        return insights

    def backup_to(self, destination: str | Path) -> None:
        """Create a consistent SQLite backup, including when the store is currently open."""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as source, sqlite3.connect(target) as backup:
            source.backup(backup)

    def export_orders_csv(self, destination: str | Path) -> None:
        """Export order totals using UTF-8 with BOM for spreadsheet compatibility."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT o.id,o.created_at,COALESCE(c.name,'Khách lẻ') AS customer_name,"
                "o.subtotal,o.discount,o.total,o.status FROM orders o "
                "LEFT JOIN customers c ON c.id=o.customer_id ORDER BY o.created_at DESC"
            ).fetchall()
        with Path(destination).open("w", encoding="utf-8-sig", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["Mã đơn", "Thời gian", "Khách hàng", "Tạm tính (VND)",
                             "Giảm giá (VND)", "Tổng (VND)", "Trạng thái"])
            writer.writerows([tuple(row) for row in rows])
