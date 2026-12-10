from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import OwnedPokemon, Player

ADDON_ROOT = Path(__file__).resolve().parents[1]
USER_FILES_DIR = ADDON_ROOT / "user_files"
DB_PATH = USER_FILES_DIR / "pokedons.db"


def _connect() -> sqlite3.Connection:
    USER_FILES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS player (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                coins INTEGER NOT NULL DEFAULT 0,
                active_pokemon TEXT NOT NULL DEFAULT 'Pikachu'
            );

            INSERT OR IGNORE INTO player (id, coins, active_pokemon)
            VALUES (1, 0, 'Pikachu');

            CREATE TABLE IF NOT EXISTS owned_pokemon (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                generation TEXT NOT NULL,
                obtained_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def get_player() -> Player:
    with _connect() as conn:
        row = conn.execute("SELECT id, coins, active_pokemon FROM player WHERE id = 1").fetchone()
        return Player.from_row(row) if row is not None else Player()


def get_coins() -> int:
    return get_player().coins


def set_coins(amount: int) -> int:
    value = max(0, amount)
    with _connect() as conn:
        conn.execute("UPDATE player SET coins = ? WHERE id = 1", (value,))
    return value


def add_coins(delta: int) -> int:
    with _connect() as conn:
        conn.execute(
            "UPDATE player SET coins = MAX(0, coins + ?) WHERE id = 1",
            (delta,),
        )
        row = conn.execute("SELECT coins FROM player WHERE id = 1").fetchone()
        return int(row["coins"]) if row is not None else 0


def set_active_pokemon(name: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE player SET active_pokemon = ? WHERE id = 1", (name,))


def get_owned_pokemon() -> list[OwnedPokemon]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, name, generation, obtained_at FROM owned_pokemon ORDER BY id"
        ).fetchall()
        return [OwnedPokemon.from_row(row) for row in rows]


def get_owned_pokemon_names() -> set[str]:
    return {pokemon.name for pokemon in get_owned_pokemon()}


def has_pokemon(name: str) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM owned_pokemon WHERE name = ?",
            (name,),
        ).fetchone()
        return row is not None


def add_owned_pokemon(name: str, generation: str) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO owned_pokemon (name, generation)
            VALUES (?, ?)
            """,
            (name, generation),
        )
        return cursor.rowcount > 0
