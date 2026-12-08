"""Offline, explainable inventory assistant; it does not use external AI services."""
from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any


class InventoryAssistant:
    def __init__(self, db_path: str):
        self.db_path = db_path

    def recommend(self, horizon_days: int = 30) -> list[dict[str, Any]]:
        if horizon_days <= 0:
            raise ValueError("Horizon days must be positive")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                """
                SELECT p.id, p.name, p.stock, p.low_stock,
                       COALESCE(SUM(CASE WHEN o.status='paid' THEN i.quantity ELSE 0 END), 0) sold
                FROM products p
                LEFT JOIN order_items i ON i.product_id=p.id
                LEFT JOIN orders o ON o.id=i.order_id
                    AND date(o.created_at) >= date('now', ?)
                WHERE p.is_active=1
                GROUP BY p.id
                """,
                (f"-{horizon_days} days",),
            ).fetchall()
        finally:
            conn.close()

        recommendations = []
        for row in rows:
            velocity = row["sold"] / horizon_days
            cover = 999 if velocity == 0 else row["stock"] / velocity
            if row["stock"] <= row["low_stock"]:
                action = "CẦN NHẬP HÀNG"
                reason = "Tồn kho đã bằng hoặc thấp hơn ngưỡng cảnh báo."
            elif cover <= 7:
                action = "NÊN NHẬP TRONG TUẦN"
                reason = f"Tốc độ bán {velocity:.2f} sản phẩm/ngày, tồn kho còn khoảng {cover:.1f} ngày."
            elif row["sold"] == 0:
                action = "THEO DÕI"
                reason = "Chưa phát sinh bán trong kỳ phân tích."
            else:
                action = "Ổn định"
                reason = f"Tốc độ bán {velocity:.2f} sản phẩm/ngày và tồn kho đủ theo ngưỡng 7 ngày."
            recommendations.append({
                "product_id": row["id"], "name": row["name"], "stock": row["stock"],
                "sold": row["sold"], "velocity_per_day": round(velocity, 3),
                "estimated_cover_days": round(cover, 1), "action": action, "reason": reason,
            })
        return sorted(recommendations, key=lambda item: item["estimated_cover_days"])
