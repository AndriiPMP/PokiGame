from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Pokemon:
    id: int
    name: str
    generation: str
    asset_path: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Pokemon:
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            generation=str(row["generation"]),
            asset_path=str(row["asset_path"]),
        )
