"""Tests for pending bank QR payments; no real bank transfer is performed."""
import pytest

from app.bank_payment import BankPaymentService, MerchantBankAccount, vietqr_image_url


@pytest.fixture
def service(tmp_path):
    account = MerchantBankAccount("970415", "123456789012", "CUA HANG TEST")
    db = BankPaymentService(tmp_path / "store.db", account)
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO products(sku,barcode,name,cost_price,sale_price,stock,low_stock) VALUES(?,?,?,?,?,?,?)",
            ("SKU-1", "89300001", "Trà", 5000, 10000, 5, 1),
        )
    return db


def test_qr_prefills_merchant_reference_and_amount(service):
    result = service.create_qr_payment([{"product_id": 1, "quantity": 2}], discount=1000)
    assert result["amount"] == 19000
    assert result["reference"].startswith("POS")
    assert "amount=19000" in result["qr_image_url"]
    assert result["status"] == "pending"
    with service.connect() as conn:
        assert conn.execute("SELECT status FROM orders WHERE id=?", (result["order_id"],)).fetchone()[0] == "pending_payment"
        assert conn.execute("SELECT stock FROM products WHERE id=1").fetchone()[0] == 5


def test_pending_qr_reserves_stock_and_cancel_releases_it(service):
    intent = service.create_qr_payment([{"product_id": 1, "quantity": 4}])
    with pytest.raises(ValueError, match="Không đủ hàng khả dụng"):
        service.create_qr_payment([{"product_id": 1, "quantity": 2}])
    service.cancel(intent["intent_id"])
    assert service.create_qr_payment([{"product_id": 1, "quantity": 5}])["amount"] == 50000


def test_only_matching_verified_payment_marks_order_paid(service):
    intent = service.create_qr_payment([{"product_id": 1, "quantity": 2}])
    with pytest.raises(ValueError, match="không khớp"):
        service.confirm_after_bank_verification(intent["intent_id"], 1000, "BANK-REF-1", "cashier")
    with service.connect() as conn:
        assert conn.execute("SELECT status FROM orders WHERE id=?", (intent["order_id"],)).fetchone()[0] == "pending_payment"
    service.confirm_after_bank_verification(intent["intent_id"], 20000, "BANK-REF-1", "manager")
    with service.connect() as conn:
        assert conn.execute("SELECT status FROM orders WHERE id=?", (intent["order_id"],)).fetchone()[0] == "paid"
        assert conn.execute("SELECT stock FROM products WHERE id=1").fetchone()[0] == 3
    with pytest.raises(ValueError, match="đang chờ"):
        service.confirm_after_bank_verification(intent["intent_id"], 20000, "BANK-REF-2", "manager")


def test_vietqr_config_rejects_bad_bank_details():
    with pytest.raises(ValueError):
        MerchantBankAccount("bad", "123456789", "SHOP")
    url = vietqr_image_url(MerchantBankAccount("970415", "123456789", "SHOP NAME"), 12000, "POS123ABC")
    assert "accountName=SHOP+NAME" in url
