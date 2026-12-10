from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Player:
    id: int = 1
    coins: int = 0
    active_pokemon: str = "Pikachu"

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Player:
        return cls(
            id=int(row["id"]),
            coins=int(row["coins"]),
            active_pokemon=str(row["active_pokemon"]),
        )
