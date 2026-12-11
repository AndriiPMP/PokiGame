from __future__ import annotations

import sqlite3
from dataclasses import dataclass

MAX_FRIENDSHIP_LEVEL = 25
DEFAULT_HP = 20


@dataclass
class OwnedPokemon:
    id: int
    pokemon_id: int
    name: str
    generation: str
    asset_path: str
    xp: int = 0
    level: int = 1
    hp: int = DEFAULT_HP
    max_hp: int = DEFAULT_HP
    friendship_level: int = 0
    friendship_xp: int = 0
    description: str = ""
    ability: str = "hit"
    buffs: str = ""
    obtained_at: str = ""

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> OwnedPokemon:
        max_hp = max(1, int(row["max_hp"]))
        hp = min(max_hp, max(0, int(row["hp"])))
        return cls(
            id=int(row["id"]),
            pokemon_id=int(row["pokemon_id"]),
            name=str(row["name"]),
            generation=str(row["generation"]),
            asset_path=str(row["asset_path"]),
            xp=int(row["xp"]),
            level=int(row["level"]),
            hp=hp,
            max_hp=max_hp,
            friendship_level=min(MAX_FRIENDSHIP_LEVEL, max(0, int(row["friendship_level"]))),
            friendship_xp=max(0, int(row["friendship_xp"])),
            description=str(row["description"]),
            ability=str(row["ability"]),
            buffs=str(row["buffs"]),
            obtained_at=str(row["obtained_at"]),
        )
