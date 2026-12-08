import pytest

from app.database_store import StoreDB


def test_extended_database_initializes_all_tables(tmp_path):
    db = StoreDB(tmp_path / "store.db")
    with db.connect() as conn:
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"suppliers", "purchase_orders", "payments", "promotions", "invoices", "audit_logs", "app_settings"} <= tables


def test_supplier_purchase_receive_updates_stock(tmp_path):
    db = StoreDB(tmp_path / "store.db")
    supplier_id = db.add_supplier("Nhà cung cấp A", "0900000000")
    with db.connect() as conn:
        product_id = conn.execute(
            "INSERT INTO products(sku,name,cost_price,sale_price,stock,low_stock) VALUES(?,?,?,?,?,?)",
            ("SKU-TEST", "Sản phẩm test", 1000, 2000, 2, 1),
        ).lastrowid
    purchase_id = db.create_purchase_order(
        supplier_id,
        [{"product_id": product_id, "quantity": 5, "unit_cost": 1000}],
    )
    db.receive_purchase_order(purchase_id)
    with db.connect() as conn:
        assert conn.execute("SELECT stock FROM products WHERE id=?", (product_id,)).fetchone()["stock"] == 7
        assert conn.execute("SELECT status FROM purchase_orders WHERE id=?", (purchase_id,)).fetchone()["status"] == "received"


def test_payment_invoice_settings_and_audit(tmp_path):
    db = StoreDB(tmp_path / "store.db")
    with db.connect() as conn:
        order_id = conn.execute("INSERT INTO orders(subtotal,discount,total,status) VALUES(?,?,?,?)",
                                (10000, 1000, 9000, "paid")).lastrowid
    payment_id = db.record_payment(order_id, "cash", 9000, 10000, 1000)
    assert payment_id > 0
    invoice_number = db.create_invoice(order_id)
    assert invoice_number.startswith("INV-")
    db.set_setting("shop_name", "Cửa hàng ABC")
    assert db.get_setting("shop_name") == "Cửa hàng ABC"


def test_purchase_cannot_receive_twice(tmp_path):
    db = StoreDB(tmp_path / "store.db")
    supplier_id = db.add_supplier("NCC")
    with db.connect() as conn:
        product_id = conn.execute(
            "INSERT INTO products(sku,name,cost_price,sale_price,stock,low_stock) VALUES(?,?,?,?,?,?)",
            ("SKU-X", "X", 500, 1000, 0, 1),
        ).lastrowid
    purchase_id = db.create_purchase_order(supplier_id,
                                           [{"product_id": product_id, "quantity": 3, "unit_cost": 500}])
    db.receive_purchase_order(purchase_id)
    with pytest.raises(ValueError, match="đã được xử lý"):
        db.receive_purchase_order(purchase_id)
