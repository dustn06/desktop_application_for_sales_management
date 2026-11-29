import pytest

from app.database import StoreDB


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
