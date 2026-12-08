"""Create printable HTML/text invoices and exports."""
from __future__ import annotations

from html import escape
from pathlib import Path


def render_invoice(order: dict, items: list[dict], shop_name: str = "STORE POS") -> str:
    rows = "".join(
        f"<tr><td>{escape(str(item['name']))}</td><td>{item['quantity']}</td>"
        f"<td>{item['unit_price']:,.0f} đ</td><td>{item['line_total']:,.0f} đ</td></tr>"
        for item in items
    )
    return f"""<!doctype html><html><meta charset='utf-8'><body>
    <h1>{escape(shop_name)}</h1><h2>HÓA ĐƠN #{order['id']}</h2>
    <p>Thời gian: {escape(str(order['created_at']))}</p>
    <table border='1' cellpadding='6' cellspacing='0' style='border-collapse:collapse'>
    <tr><th>Sản phẩm</th><th>SL</th><th>Đơn giá</th><th>Thành tiền</th></tr>{rows}</table>
    <p>Tạm tính: {order['subtotal']:,.0f} đ</p>
    <p>Giảm giá: {order['discount']:,.0f} đ</p>
    <h3>Tổng thanh toán: {order['total']:,.0f} đ</h3>
    </body></html>"""


def save_invoice_html(path: str | Path, order: dict, items: list[dict], shop_name: str = "STORE POS") -> None:
    Path(path).write_text(render_invoice(order, items, shop_name), encoding="utf-8")
