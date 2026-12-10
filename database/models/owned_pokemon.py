from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class OwnedPokemon:
    id: int
    pokemon_id: int
    name: str
    generation: str
    asset_path: str
    xp: int = 0
    level: int = 1
    evolves_to_id: int | None = None
    evolution_level: int | None = None
    obtained_at: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> OwnedPokemon:
        return cls(
            id=int(row["id"]),
            pokemon_id=int(row["pokemon_id"]),
            name=str(row["name"]),
            generation=str(row["generation"]),
            asset_path=str(row["asset_path"]),
            xp=int(row["xp"]),
            level=int(row["level"]),
            evolves_to_id=(int(row["evolves_to_id"]) if row["evolves_to_id"] is not None else None),
            evolution_level=(
                int(row["evolution_level"]) if row["evolution_level"] is not None else None
            ),
            obtained_at=str(row["obtained_at"]),
        )
