"""CSV/JSON import helpers for catalog data."""
from __future__ import annotations

import csv
import json
from pathlib import Path


REQUIRED_PRODUCT_COLUMNS = {"sku", "barcode", "name", "category", "cost_price", "sale_price", "stock", "low_stock"}


def read_product_csv(path: str | Path) -> list[dict]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not REQUIRED_PRODUCT_COLUMNS.issubset(set(reader.fieldnames)):
            raise ValueError("CSV thiếu cột bắt buộc: " + ", ".join(sorted(REQUIRED_PRODUCT_COLUMNS)))
        products = []
        for row_number, row in enumerate(reader, start=2):
            try:
                products.append({
                    "sku": row["sku"].strip(), "barcode": row["barcode"].strip(),
                    "name": row["name"].strip(), "category": row["category"].strip(),
                    "cost_price": int(row["cost_price"]), "sale_price": int(row["sale_price"]),
                    "stock": int(row["stock"]), "low_stock": int(row["low_stock"]),
                })
            except (ValueError, KeyError) as exc:
                raise ValueError(f"Dữ liệu CSV không hợp lệ tại dòng {row_number}: {exc}") from exc
        return products


def export_json(path: str | Path, payload: object) -> None:
    Path(path).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
