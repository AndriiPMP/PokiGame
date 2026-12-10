from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class OwnedPokemonAbility:
    id: int
    owned_pokemon_id: int
    ability_name: str = "hit"
    element: str = "Normal"
    xp: int = 0
    level: int = 1

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> OwnedPokemonAbility:
        return cls(
            id=int(row["id"]),
            owned_pokemon_id=int(row["owned_pokemon_id"]),
            ability_name=str(row["ability_name"]),
            element=str(row["element"]),
            xp=max(0, int(row["xp"])),
            level=max(1, int(row["level"])),
        )
