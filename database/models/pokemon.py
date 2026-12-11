from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Pokemon:
    id: int
    name: str
    generation: str
    element: str
    asset_path: str
    stage: int = 1
    max_stage: int = 1
    rarity: str = "Common"
    description: str = ""
    ability: str = "hit"
    power: float = 0.0

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> Pokemon:
        return cls(
            id=int(row["id"]),
            name=str(row["name"]),
            generation=str(row["generation"]),
            element=str(row["element"]),
            asset_path=str(row["asset_path"]),
            stage=int(row["stage"]),
            max_stage=int(row["max_stage"]),
            rarity=str(row["rarity"]),
            description=str(row["description"]),
            ability=str(row["ability"]),
            power=float(row["power"]),
        )
