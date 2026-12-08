import csv

import pytest

from app.database import StoreDB, change_due


def test_checkout_creates_order_and_decreases_inventory(tmp_path):
    db = StoreDB(tmp_path / "test.db")
    db.save_product(None, "SKU-1", "12345", "Trà", "Đồ uống", 5000, 10000, 4, 1)
    product = db.products()[0]

    order_id = db.checkout([{"product_id": product["id"], "quantity": 2}], discount=1000)

    assert order_id == 1
    assert db.products()[0]["stock"] == 2
    assert db.orders()[0]["total"] == 19000


def test_checkout_rolls_back_if_stock_is_insufficient(tmp_path):
    db = StoreDB(tmp_path / "test.db")
    db.save_product(None, "SKU-1", "", "Trà", "", 5000, 10000, 1, 1)
    product = db.products()[0]

    with pytest.raises(ValueError, match="Không đủ tồn kho"):
        db.checkout([{"product_id": product["id"], "quantity": 2}])

    assert db.products()[0]["stock"] == 1
    assert db.orders() == []


def test_checkout_merges_duplicate_lines_before_stock_validation(tmp_path):
    db = StoreDB(tmp_path / "test.db")
    db.save_product(None, "SKU-1", "", "Trà", "", 100, 100, 3, 0)
    product_id = db.products()[0]["id"]

    with pytest.raises(ValueError, match="Không đủ tồn kho"):
        db.checkout([{"product_id": product_id, "quantity": 2},
                     {"product_id": product_id, "quantity": 2}])

    assert db.products()[0]["stock"] == 3
    assert db.orders() == []


def test_checkout_rejects_fractional_and_negative_values(tmp_path):
    db = StoreDB(tmp_path / "test.db")
    db.save_product(None, "SKU-1", "", "Trà", "", 100, 100, 3, 0)
    product_id = db.products()[0]["id"]

    for qty in (1.5, -1, True):
        with pytest.raises(ValueError):
            db.checkout([{"product_id": product_id, "quantity": qty}])

    with pytest.raises(ValueError, match="Mức giảm giá"):
        db.checkout([{"product_id": product_id, "quantity": 1}], discount=1.5)


def test_barcode_resolves_exact_active_product_and_barcode_is_unique(tmp_path):
    db = StoreDB(tmp_path / "test.db")
    db.save_product(None, "SKU-1", "8930001", "Trà", "", 100, 200, 3, 0)
    product = db.find_product_by_code(" 8930001\n")
    assert product and product["name"] == "Trà"
    assert db.find_product_by_code("930001") is None
    assert db.find_product_by_code("SKU-1")["id"] == product["id"]

    with pytest.raises(ValueError, match="Mã vạch đã được gán"):
        db.save_product(None, "SKU-2", "8930001", "Cà phê", "", 100, 200, 3, 0)


def test_cash_change_rejects_underpayment_and_fractional_amounts():
    assert change_due(19000, 20000) == 1000
    assert change_due(19000, 19000) == 0
    with pytest.raises(ValueError, match="chưa đủ"):
        change_due(19000, 18000)
    with pytest.raises(ValueError):
        change_due(1.5, 2)


def test_smart_inventory_insights_backup_and_csv_export(tmp_path):
    db = StoreDB(tmp_path / "store.db")
    db.save_product(None, "SKU-1", "", "Trà", "", 100, 200, 2, 2)

    insights = db.smart_inventory_insights()
    assert insights[0]["message"].startswith("Sắp hết hàng")
    backup = tmp_path / "backup" / "store.db"
    db.backup_to(backup)
    assert StoreDB(backup).products()[0]["name"] == "Trà"

    export = tmp_path / "orders.csv"
    db.export_orders_csv(export)
    assert next(csv.reader(export.open(encoding="utf-8-sig")))[0] == "Mã đơn"
