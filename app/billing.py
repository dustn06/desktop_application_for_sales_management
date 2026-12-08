"""VND money helpers with exact integer-based arithmetic."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    value: int

    def __post_init__(self) -> None:
        if isinstance(self.value, bool) or not isinstance(self.value, int):
            raise ValueError("Số tiền VND phải là số nguyên.")
        if self.value < 0:
            raise ValueError("Số tiền không được âm.")

    def __add__(self, other: "Money") -> "Money":
        return Money(self.value + other.value)

    def __sub__(self, other: "Money") -> "Money":
        return Money(self.value - other.value)

    def __mul__(self, quantity: int) -> "Money":
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
            raise ValueError("Số lượng phải là số nguyên không âm.")
        return Money(self.value * quantity)

    def change_from(self, tendered: "Money") -> "Money":
        if tendered.value < self.value:
            raise ValueError("Tiền khách đưa chưa đủ thanh toán.")
        return Money(tendered.value - self.value)


def calculate_invoice(subtotal_vnd: int, discount_vnd: int = 0) -> tuple[int, int]:
    """Return (discount, payable) while preventing negative totals."""
    subtotal = Money(subtotal_vnd)
    discount = Money(discount_vnd)
    if discount.value > subtotal.value:
        raise ValueError("Giảm giá không được lớn hơn tạm tính.")
    payable = subtotal - discount
    return discount.value, payable.value
