from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class ShopItem:
    id: int
    name: str
    asset_path: str
    price: int | None = None
    description: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> ShopItem:
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            asset_path=str(row["asset_path"]),
            price=int(row["price"]) if row["price"] is not None else None,
            description=str(row["description"]),
        )
