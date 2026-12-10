from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import OwnedPokemon, Player, Pokemon

ADDON_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ADDON_ROOT / "assets"
USER_FILES_DIR = ADDON_ROOT / "user_files"
DB_PATH = USER_FILES_DIR / "pokedons.db"


def _connect() -> sqlite3.Connection:
    USER_FILES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _seed_pokemon_catalog(conn: sqlite3.Connection) -> None:
    if not ASSETS_DIR.exists():
        return

    sprites = sorted(
        ASSETS_DIR.glob("gen*/*.png"),
        key=lambda path: (path.parent.name, path.stem),
    )
    rows = [(path.stem, path.parent.name, f"{path.parent.name}/{path.name}") for path in sprites]
    conn.executemany(
        """
        INSERT OR IGNORE INTO pokemon (name, generation, asset_path)
        VALUES (?, ?, ?)
        """,
        rows,
    )


def init_db() -> None:
    with _connect() as conn:
        owned_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(owned_pokemon)").fetchall()
        }
        if owned_cols and not {"pokemon_id", "evolves_to_id", "evolution_level"} <= owned_cols:
            conn.execute("DROP TABLE owned_pokemon")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS player (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                coins INTEGER NOT NULL DEFAULT 0,
                active_pokemon TEXT NOT NULL DEFAULT 'Pikachu'
            );

            INSERT OR IGNORE INTO player (id, coins, active_pokemon)
            VALUES (1, 0, 'Pikachu');

            CREATE TABLE IF NOT EXISTS pokemon (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                generation TEXT NOT NULL,
                asset_path TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS owned_pokemon (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pokemon_id INTEGER NOT NULL UNIQUE REFERENCES pokemon(id),
                xp INTEGER NOT NULL DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                evolves_to_id INTEGER REFERENCES pokemon(id),
                evolution_level INTEGER,
                obtained_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        _seed_pokemon_catalog(conn)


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


def get_all_pokemon() -> list[Pokemon]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, name, generation, asset_path
            FROM pokemon
            ORDER BY generation, name
            """
        ).fetchall()
        return [Pokemon.from_row(row) for row in rows]


def get_pokemon_by_name(name: str) -> Pokemon | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT id, name, generation, asset_path
            FROM pokemon
            WHERE name = ?
            """,
            (name,),
        ).fetchone()
        return Pokemon.from_row(row) if row is not None else None


def get_owned_pokemon() -> list[OwnedPokemon]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT
                op.id,
                op.pokemon_id,
                p.name,
                p.generation,
                p.asset_path,
                op.xp,
                op.level,
                op.evolves_to_id,
                op.evolution_level,
                op.obtained_at
            FROM owned_pokemon op
            JOIN pokemon p ON p.id = op.pokemon_id
            ORDER BY op.id
            """
        ).fetchall()
        return [OwnedPokemon.from_row(row) for row in rows]


def has_pokemon(name: str) -> bool:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT 1
            FROM owned_pokemon op
            JOIN pokemon p ON p.id = op.pokemon_id
            WHERE p.name = ?
            """,
            (name,),
        ).fetchone()
        return row is not None


def add_owned_pokemon(
    name: str,
    evolves_to_id: int | None = None,
    evolution_level: int | None = None,
) -> bool:
    with _connect() as conn:
        pokemon_row = conn.execute(
            "SELECT id FROM pokemon WHERE name = ?",
            (name,),
        ).fetchone()
        if pokemon_row is None:
            return False
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO owned_pokemon (
                pokemon_id,
                evolves_to_id,
                evolution_level
            )
            VALUES (?, ?, ?)
            """,
            (int(pokemon_row["id"]), evolves_to_id, evolution_level),
        )
        return cursor.rowcount > 0
