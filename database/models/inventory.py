from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class InventoryItem:
    id: int
    item_name: str
    quantity: int = 0
    category: str = ""
    asset_path: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> InventoryItem:
        return cls(
            id=int(row["id"]),
            item_name=str(row["item_name"]),
            quantity=int(row["quantity"]),
            category=str(row["category"]),
            asset_path=str(row["asset_path"]),
        )
