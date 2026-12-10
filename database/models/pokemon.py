from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class OwnedPokemon:
    id: int
    name: str
    generation: str
    obtained_at: str

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> OwnedPokemon:
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            generation=str(row["generation"]),
            obtained_at=str(row["obtained_at"]),
        )
