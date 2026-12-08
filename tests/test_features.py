from app.auth import hash_password, verify_password
from app.billing import Money, calculate_invoice
from app.barcode_service import normalize_barcode, validate_ean_or_upc


def test_exact_vnd_calculation():
    assert calculate_invoice(25_000, 2_000) == (2_000, 23_000)
    assert Money(20_000).change_from(Money(27_500)).value == 7_500


def test_billing_rejects_bad_values():
    for subtotal, discount in ((100, 101),):
        try:
            calculate_invoice(subtotal, discount)
        except ValueError:
            pass
        else:
            raise AssertionError("discount must not exceed subtotal")


def test_barcode_normalization_and_checksum():
    assert normalize_barcode(" 8931234 ") == "8931234"
    assert validate_ean_or_upc("4006381333931") is True


def test_password_hash_round_trip():
    encoded = hash_password("Strong-password-123")
    assert verify_password("Strong-password-123", encoded)
    assert not verify_password("wrong", encoded)
