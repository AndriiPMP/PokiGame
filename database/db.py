from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import (
    InventoryItem,
    OwnedPokemon,
    OwnedPokemonAbility,
    Player,
    Pokemon,
    ShopItem,
)

ADDON_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ADDON_ROOT / "assets"
USER_FILES_DIR = ADDON_ROOT / "user_files"
DB_PATH = USER_FILES_DIR / "pokedons.db"
DATA_DIR = Path(__file__).resolve().parent / "data"
ELEMENTS_FILE = DATA_DIR / "pokemon_elements.json"
STAGES_FILE = DATA_DIR / "pokemon_stages.json"
RARITIES_FILE = DATA_DIR / "pokemon_rarities.json"
DESCRIPTIONS_FILE = DATA_DIR / "pokemon_descriptions.json"
ABILITIES_FILE = DATA_DIR / "pokemon_abilities.json"
POWERS_FILE = DATA_DIR / "pokemon_powers.json"

POKEBALL_PRICES: dict[str, int] = {
    "Poke Ball": 10,
    "Premier Ball": 15,
    "Great Ball": 35,
    "Dive Ball": 45,
    "Lure Ball": 45,
    "Net Ball": 45,
    "Sport Ball": 50,
    "Repeat Ball": 60,
    "Moon Ball": 75,
    "Dusk Ball": 80,
    "Ultra Ball": 90,
    "Beast Ball": 150,
    "Master Ball": 300,
    # Friendship & boost items
    "Pomeg Berry": 20,
    "Kelpsy Berry": 20,
    "Qualot Berry": 20,
    "Hondew Berry": 20,
    "Grepa Berry": 20,
    "Tamato Berry": 20,
    "HP Up": 40,
    "Protein": 40,
    "Iron": 40,
    "Calcium": 40,
    "Zinc": 40,
    "Carbos": 40,
    "Rare Candy": 90,
    # Passive / equipment items
    "Everstone": 60,
    "Quick Claw": 70,
    "Soothe Bell": 75,
    "Shell Bell": 85,
    "Focus Sash": 90,
    "Leftovers": 100,
    "Choice Band": 110,
    "Choice Specs": 110,
    "Choice Scarf": 110,
    "Life Orb": 120,
    "Exp. Share": 130,
    "Lucky Egg": 140,
    "Amulet Coin": 150,
    # Medicine / healing items
    "Potion": 10,
    "Fresh Water": 15,
    "Soda Pop": 20,
    "Full Heal": 20,
    "Super Potion": 25,
    "Lemonade": 30,
    "Moomoo Milk": 35,
    "Hyper Potion": 45,
    "Revive": 50,
    "Max Potion": 65,
    "Full Restore": 80,
    "Max Revive": 90,
    # Evolution stones
    "Fire Stone": 80,
    "Water Stone": 80,
    "Thunder Stone": 80,
    "Leaf Stone": 80,
    "Ice Stone": 85,
    "Moon Stone": 95,
    "Sun Stone": 95,
    "Shiny Stone": 110,
    "Dusk Stone": 110,
    "Dawn Stone": 110,
    # Battle items
    "X Accuracy": 25,
    "Guard Spec.": 25,
    "X Defense": 30,
    "X Sp. Def": 30,
    "X Speed": 30,
    "X Attack": 35,
    "X Sp. Atk": 35,
    "Dire Hit": 45,
    # Technical Machines (TMs) by element
    "TM Normal": 50,
    "TM Bug": 55,
    "TM Flying": 55,
    "TM Poison": 60,
    "TM Grass": 60,
    "TM Water": 60,
    "TM Fire": 65,
    "TM Electric": 65,
    "TM Rock": 65,
    "TM Ground": 70,
    "TM Fighting": 70,
    "TM Ice": 75,
    "TM Dark": 75,
    "TM Steel": 80,
    "TM Ghost": 80,
    "TM Psychic": 85,
    "TM Fairy": 85,
    "TM Dragon": 95,
}

POKEBALL_DESCRIPTIONS: dict[str, str] = {
    "Beast Ball": "Особый покебол из другого измерения. Выпадают: Ultra Beast.",
    "Dive Ball": "Подводный покебол. Выпадают покемоны стихии Water (1-я стадия).",
    "Dusk Ball": "Сумеречный покебол. Выпадают покемоны стихий Dark и Ghost (1-я стадия).",
    "Great Ball": (
        "Улучшенный покебол (до 5 покемонов, 15–60 XP). "
        "Выпадают: Common, Starter и редкий шанс на Pseudo-Legendary."
    ),
    "Lure Ball": "Покебол для водной охоты. Выпадают покемоны стихий Water и Ice (1-я стадия).",
    "Master Ball": (
        "Легендарный покебол (до 8 покемонов, 50–200 XP). "
        "Открывает шанс на Legendary и Mythical покемонов."
    ),
    "Moon Ball": "Лунный покебол. Выпадают покемоны стихий Fairy и Psychic (1-я стадия).",
    "Net Ball": "Сетчатый покебол. Выпадают покемоны стихий Water и Bug (1-я стадия).",
    "Poke Ball": "Классический базовый покебол (до 2 покемонов, 5–15 XP). Выпадают: Common.",
    "Premier Ball": (
        "Коллекционный покебол (до 3 покемонов, 10–25 XP). "
        "Выпадают: Common и небольшой шанс на Starter."
    ),
    "Repeat Ball": (
        "Покебол повторения (до 4 покемонов, 20–70 XP). "
        "Выпадают только те покемоны, которые уже есть в вашей коллекции."
    ),
    "Sport Ball": "Турнирный покебол. Выпадают покемоны стихии Bug (1-я стадия).",
    "Ultra Ball": (
        "Мощный покебол (до 8 покемонов, 30–150 XP). "
        "Выпадают: Common, Starter, Pseudo-Legendary и редкий шанс на Legendary."
    ),
    # Friendship & boost items
    "Pomeg Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "Kelpsy Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "Qualot Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "Hondew Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "Grepa Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "Tamato Berry": "Ягода дружбы. Повышает дружбу с выбранным покемоном.",
    "HP Up": "Витамин. Укрепляет покемона и повышает дружбу.",
    "Protein": "Витамин. Усиливает покемона и повышает дружбу.",
    "Iron": "Витамин. Повышает защиту покемона и его дружбу.",
    "Calcium": "Витамин. Усиливает способности покемона и повышает дружбу.",
    "Zinc": "Витамин. Повышает стойкость покемона и его дружбу.",
    "Carbos": "Витамин. Повышает скорость покемона и его дружбу.",
    "Rare Candy": "Редкая конфета. Мгновенно повышает уровень покемона и укрепляет дружбу.",
    # Passive / equipment items
    "Amulet Coin": "Пассивный предмет. Увеличивает количество монет, получаемых за ответы в Anki.",
    "Lucky Egg": "Пассивный предмет. Ускоряет получение опыта активным покемоном.",
    "Soothe Bell": "Пассивный предмет. Ускоряет рост дружбы у активного покемона.",
    "Exp. Share": "Пассивный предмет. Делится частью полученного опыта с другими покемонами.",
    "Everstone": (
        "Пассивный предмет. Удерживает покемона от эволюции, если хочешь оставить текущую форму."
    ),
    "Leftovers": "Пассивный предмет. Постепенно восстанавливает здоровье покемона.",
    "Shell Bell": "Пассивный предмет. Восстанавливает часть здоровья при активных действиях.",
    "Focus Sash": "Пассивный предмет. Защищает покемона от потери последнего очка здоровья.",
    "Quick Claw": "Пассивный предмет. Даёт шанс действовать первым.",
    "Life Orb": (
        "Пассивный предмет. Сильно повышает мощь покемона ценой небольшого расхода здоровья."
    ),
    "Choice Band": "Пассивный предмет. Усиливает физическую силу покемона.",
    "Choice Specs": "Пассивный предмет. Усиливает специальные способности покемона.",
    "Choice Scarf": "Пассивный предмет. Значительно повышает скорость покемона.",
    # Medicine / healing items
    "Potion": "Лекарство. Восстанавливает 20 HP покемона.",
    "Fresh Water": "Чистая вода. Восстанавливает 30 HP покемона.",
    "Soda Pop": "Газировка. Восстанавливает 50 HP покемона.",
    "Full Heal": "Универсальное лекарство. Снимает все негативные эффекты.",
    "Super Potion": "Улучшенное зелье. Восстанавливает 60 HP покемона.",
    "Lemonade": "Сладкий лимонад. Восстанавливает 70 HP покемона.",
    "Moomoo Milk": "Питательное молоко. Восстанавливает 100 HP покемона.",
    "Hyper Potion": "Мощное зелье. Восстанавливает 120 HP покемона.",
    "Revive": "Оживляет ослабевшего покемона и восстанавливает 50% его HP.",
    "Max Potion": "Элитное зелье. Полностью восстанавливает HP покемона.",
    "Full Restore": "Полностью восстанавливает HP и снимает все негативные эффекты.",
    "Max Revive": "Оживляет ослабевшего покемона и полностью восстанавливает его HP.",
    # Evolution stones
    "Fire Stone": "Огненный камень. Вызывает эволюцию у подходящих покемонов стихии Fire.",
    "Water Stone": "Водный камень. Вызывает эволюцию у подходящих покемонов стихии Water.",
    "Thunder Stone": "Громовой камень. Вызывает эволюцию у подходящих покемонов стихии Electric.",
    "Leaf Stone": "Лиственный камень. Вызывает эволюцию у подходящих покемонов стихии Grass.",
    "Ice Stone": "Ледяной камень. Вызывает эволюцию у подходящих покемонов стихии Ice.",
    "Moon Stone": "Лунный камень. Вызывает эволюцию у особых лунных и волшебных покемонов.",
    "Sun Stone": "Солнечный камень. Вызывает эволюцию у особых солнечных и травяных покемонов.",
    "Shiny Stone": "Сияющий камень. Вызывает эволюцию у редких светлых покемонов.",
    "Dusk Stone": "Сумеречный камень. Вызывает эволюцию у покемонов стихий Dark и Ghost.",
    "Dawn Stone": "Камень рассвета. Вызывает эволюцию у особых покемонов.",
    # Battle items
    "X Attack": "Боевой предмет. Резко повышает физическую атаку покемона на один бой.",
    "X Defense": "Боевой предмет. Резко повышает физическую защиту покемона на один бой.",
    "X Speed": "Боевой предмет. Резко повышает скорость покемона на один бой.",
    "X Sp. Atk": "Боевой предмет. Резко повышает специальную атаку покемона на один бой.",
    "X Sp. Def": "Боевой предмет. Резко повышает специальную защиту покемона на один бой.",
    "X Accuracy": "Боевой предмет. Повышает точность атак покемона на один бой.",
    "Dire Hit": "Боевой предмет. Повышает шанс критического удара покемона на один бой.",
    "Guard Spec.": (
        "Боевой предмет. Защищает характеристики покемона от снижения на несколько ходов."
    ),
    # Technical Machines (TMs) by element
    "TM Normal": "Диск с атакой стихии Normal. Обучает покемона приёму обычного типа.",
    "TM Fire": "Диск с атакой стихии Fire. Обучает покемона огненному приёму.",
    "TM Water": "Диск с атакой стихии Water. Обучает покемона водному приёму.",
    "TM Grass": "Диск с атакой стихии Grass. Обучает покемона травяному приёму.",
    "TM Electric": "Диск с атакой стихии Electric. Обучает покемона электрическому приёму.",
    "TM Ice": "Диск с атакой стихии Ice. Обучает покемона ледяному приёму.",
    "TM Fighting": "Диск с атакой стихии Fighting. Обучает покемона боевому приёму.",
    "TM Poison": "Диск с атакой стихии Poison. Обучает покемона ядовитому приёму.",
    "TM Ground": "Диск с атакой стихии Ground. Обучает покемона земляному приёму.",
    "TM Flying": "Диск с атакой стихии Flying. Обучает покемона воздушному приёму.",
    "TM Psychic": "Диск с атакой стихии Psychic. Обучает покемона психическому приёму.",
    "TM Bug": "Диск с атакой стихии Bug. Обучает покемона приёму типа Насекомое.",
    "TM Rock": "Диск с атакой стихии Rock. Обучает покемона каменному приёму.",
    "TM Ghost": "Диск с атакой стихии Ghost. Обучает покемона призрачному приёму.",
    "TM Dragon": "Диск с атакой стихии Dragon. Обучает покемона драконьему приёму.",
    "TM Dark": "Диск с атакой стихии Dark. Обучает покемона тёмному приёму.",
    "TM Steel": "Диск с атакой стихии Steel. Обучает покемона стальному приёму.",
    "TM Fairy": "Диск с атакой стихии Fairy. Обучает покемона волшебному приёму.",
}


FRUIT_ITEMS: frozenset[str] = frozenset(
    {
        "Pomeg Berry",
        "Kelpsy Berry",
        "Qualot Berry",
        "Hondew Berry",
        "Grepa Berry",
        "Tamato Berry",
    }
)
SUPPLEMENT_ITEMS: frozenset[str] = frozenset(
    {
        "HP Up",
        "Protein",
        "Iron",
        "Calcium",
        "Zinc",
        "Carbos",
    }
)
RARE_CANDY_ITEMS: frozenset[str] = frozenset({"Rare Candy"})


def get_item_category(item_name: str, asset_path: str = "") -> str:
    if item_name in FRUIT_ITEMS:
        return "fruits"
    if item_name in SUPPLEMENT_ITEMS:
        return "supplements"
    if item_name in RARE_CANDY_ITEMS:
        return "rare_candy"
    if "/" in asset_path:
        return asset_path.split("/", 1)[0]
    return ""


def _connect() -> sqlite3.Connection:
    USER_FILES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _load_pokemon_elements() -> dict[str, str]:
    if not ELEMENTS_FILE.exists():
        return {}
    return json.loads(ELEMENTS_FILE.read_text(encoding="utf-8"))


def _load_pokemon_stages() -> dict[str, int]:
    if not STAGES_FILE.exists():
        return {}
    return json.loads(STAGES_FILE.read_text(encoding="utf-8"))


def _load_pokemon_rarities() -> dict[str, str]:
    if not RARITIES_FILE.exists():
        return {}
    return json.loads(RARITIES_FILE.read_text(encoding="utf-8"))


def _load_pokemon_descriptions() -> dict[str, str]:
    if not DESCRIPTIONS_FILE.exists():
        return {}
    return json.loads(DESCRIPTIONS_FILE.read_text(encoding="utf-8"))


def _load_pokemon_abilities() -> dict[str, str]:
    if not ABILITIES_FILE.exists():
        return {}
    return json.loads(ABILITIES_FILE.read_text(encoding="utf-8"))


def _seed_pokemon_catalog(conn: sqlite3.Connection) -> None:
    if not ASSETS_DIR.exists():
        return

    elements = _load_pokemon_elements()
    stages = _load_pokemon_stages()
    rarities = _load_pokemon_rarities()
    descriptions = _load_pokemon_descriptions()
    abilities = _load_pokemon_abilities()
    powers: dict[str, float] = (
        {str(k): float(v) for k, v in json.loads(POWERS_FILE.read_text(encoding="utf-8")).items()}
        if POWERS_FILE.exists()
        else {}
    )
    sprites = sorted(
        ASSETS_DIR.glob("gen*/*.png"),
        key=lambda path: (path.parent.name, path.stem),
    )
    rows = [
        (
            path.stem,
            path.parent.name,
            elements.get(path.stem, ""),
            f"{path.parent.name}/{path.name}",
            stages.get(path.stem, 1),
            rarities.get(path.stem, "Common"),
            descriptions.get(path.stem, ""),
            f"hit, {abilities[path.stem]}" if abilities.get(path.stem) else "hit",
            powers.get(path.stem, 20),
        )
        for path in sprites
    ]
    conn.executemany(
        """
        INSERT OR IGNORE INTO pokemon (
            name, generation, element, asset_path, stage, rarity, description, ability, power
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.executemany(
        """
        UPDATE pokemon
        SET element = ?, asset_path = ?, stage = ?, rarity = ?,
            description = ?, ability = ?,
            power = CASE WHEN power <= 0 THEN ? ELSE power END
        WHERE name = ?
        """,
        [
            (element, asset_path, stage, rarity, description, ability, power, name)
            for name, _, element, asset_path, stage, rarity, description, ability, power in rows
        ],
    )


def _seed_shop_items(conn: sqlite3.Connection) -> None:
    seen: dict[str, tuple[str, str, int | None, str]] = {}
    for folder_name in (
        "pokeballs",
        "items",
        "equipment",
        "medicine",
        "stones",
        "battle_items",
        "tms",
    ):
        folder = ASSETS_DIR / folder_name
        if not folder.exists():
            continue
        for path in sorted(folder.glob("*.png"), key=lambda p: p.stem):
            if path.stem not in POKEBALL_PRICES:
                continue
            seen[path.stem] = (
                path.stem,
                f"{folder_name}/{path.name}",
                POKEBALL_PRICES.get(path.stem),
                POKEBALL_DESCRIPTIONS.get(path.stem, ""),
            )
    rows = list(seen.values())
    if not rows:
        return

    allowed_names = [row[0] for row in rows]
    placeholders = ",".join("?" for _ in allowed_names)
    conn.execute(
        f"DELETE FROM shop_items WHERE name NOT IN ({placeholders})",
        allowed_names,
    )
    conn.executemany(
        """
        INSERT OR IGNORE INTO shop_items (name, asset_path, price, description)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )
    conn.executemany(
        """
        UPDATE shop_items
        SET asset_path = ?, price = ?, description = ?
        WHERE name = ?
        """,
        [(asset, price, desc, name) for name, asset, price, desc in rows],
    )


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

            CREATE TABLE IF NOT EXISTS pokemon (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                generation TEXT NOT NULL,
                element TEXT NOT NULL DEFAULT '',
                asset_path TEXT NOT NULL,
                stage INTEGER NOT NULL DEFAULT 1,
                rarity TEXT NOT NULL DEFAULT 'Common',
                description TEXT NOT NULL DEFAULT '',
                ability TEXT NOT NULL DEFAULT 'hit',
                power REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS owned_pokemon (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pokemon_id INTEGER NOT NULL UNIQUE REFERENCES pokemon(id),
                xp INTEGER NOT NULL DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                hp INTEGER NOT NULL DEFAULT 20,
                max_hp INTEGER NOT NULL DEFAULT 20,
                friendship_level INTEGER NOT NULL DEFAULT 0,
                friendship_xp INTEGER NOT NULL DEFAULT 0,
                ability TEXT NOT NULL DEFAULT 'hit',
                buffs TEXT NOT NULL DEFAULT '',
                obtained_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS owned_pokemon_abilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owned_pokemon_id INTEGER NOT NULL REFERENCES owned_pokemon(id) ON DELETE CASCADE,
                ability_name TEXT NOT NULL DEFAULT 'hit',
                element TEXT NOT NULL DEFAULT 'Normal',
                xp INTEGER NOT NULL DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                UNIQUE (owned_pokemon_id, ability_name)
            );

            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL UNIQUE,
                quantity INTEGER NOT NULL DEFAULT 0,
                category TEXT NOT NULL DEFAULT '',
                asset_path TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS shop_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                asset_path TEXT NOT NULL,
                price INTEGER,
                description TEXT NOT NULL DEFAULT ''
            );
            """
        )

        pokemon_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(pokemon)").fetchall()
        }
        if "element" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN element TEXT NOT NULL DEFAULT ''")
        if "stage" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN stage INTEGER NOT NULL DEFAULT 1")
        if "rarity" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN rarity TEXT NOT NULL DEFAULT 'Common'")
        if "description" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN description TEXT NOT NULL DEFAULT ''")
        if "ability" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN ability TEXT NOT NULL DEFAULT 'hit'")
        if "power" not in pokemon_cols:
            conn.execute("ALTER TABLE pokemon ADD COLUMN power REAL NOT NULL DEFAULT 0")

        conn.executemany(
            "UPDATE inventory SET category = ? WHERE item_name = ? AND category != ?",
            [
                *[("fruits", name, "fruits") for name in FRUIT_ITEMS],
                *[("supplements", name, "supplements") for name in SUPPLEMENT_ITEMS],
                *[("rare_candy", name, "rare_candy") for name in RARE_CANDY_ITEMS],
            ],
        )

        owned_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(owned_pokemon)").fetchall()
        }
        if "friendship_level" not in owned_cols:
            conn.execute(
                "ALTER TABLE owned_pokemon ADD COLUMN friendship_level INTEGER NOT NULL DEFAULT 0"
            )
        if "friendship_xp" not in owned_cols:
            conn.execute(
                "ALTER TABLE owned_pokemon ADD COLUMN friendship_xp INTEGER NOT NULL DEFAULT 0"
            )
        if "hp" not in owned_cols:
            conn.execute("ALTER TABLE owned_pokemon ADD COLUMN hp INTEGER NOT NULL DEFAULT 20")
        if "max_hp" not in owned_cols:
            conn.execute("ALTER TABLE owned_pokemon ADD COLUMN max_hp INTEGER NOT NULL DEFAULT 20")
        if "ability" not in owned_cols:
            conn.execute("ALTER TABLE owned_pokemon ADD COLUMN ability TEXT NOT NULL DEFAULT 'hit'")
        if "buffs" not in owned_cols:
            conn.execute("ALTER TABLE owned_pokemon ADD COLUMN buffs TEXT NOT NULL DEFAULT ''")

        ability_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(owned_pokemon_abilities)").fetchall()
        }
        if "element" not in ability_cols:
            conn.execute(
                "ALTER TABLE owned_pokemon_abilities "
                "ADD COLUMN element TEXT NOT NULL DEFAULT 'Normal'"
            )
        if "xp" not in ability_cols:
            conn.execute(
                "ALTER TABLE owned_pokemon_abilities ADD COLUMN xp INTEGER NOT NULL DEFAULT 0"
            )
        if "level" not in ability_cols:
            conn.execute(
                "ALTER TABLE owned_pokemon_abilities ADD COLUMN level INTEGER NOT NULL DEFAULT 1"
            )

        conn.execute(
            """
            INSERT OR IGNORE INTO owned_pokemon_abilities (owned_pokemon_id, ability_name)
            SELECT id, 'hit' FROM owned_pokemon
            """
        )

        shop_cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(shop_items)").fetchall()
        }
        if "description" not in shop_cols:
            conn.execute("ALTER TABLE shop_items ADD COLUMN description TEXT NOT NULL DEFAULT ''")

        _seed_pokemon_catalog(conn)
        _seed_shop_items(conn)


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
            SELECT
                id, name, generation, element, asset_path,
                stage, rarity, description, ability, power
            FROM pokemon
            ORDER BY generation, name
            """
        ).fetchall()
        return [Pokemon.from_row(row) for row in rows]


def get_pokemon_by_name(name: str) -> Pokemon | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT
                id, name, generation, element, asset_path,
                stage, rarity, description, ability, power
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
                op.hp,
                op.max_hp,
                op.friendship_level,
                op.friendship_xp,
                p.description,
                op.ability,
                op.buffs,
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


def get_owned_pokemon_by_name(name: str) -> OwnedPokemon | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT
                op.id,
                op.pokemon_id,
                p.name,
                p.generation,
                p.asset_path,
                op.xp,
                op.level,
                op.hp,
                op.max_hp,
                op.friendship_level,
                op.friendship_xp,
                p.description,
                op.ability,
                op.buffs,
                op.obtained_at
            FROM owned_pokemon op
            JOIN pokemon p ON p.id = op.pokemon_id
            WHERE p.name = ?
            """,
            (name,),
        ).fetchone()
        return OwnedPokemon.from_row(row) if row is not None else None


def get_owned_pokemon_abilities(owned_pokemon_id: int) -> list[OwnedPokemonAbility]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, owned_pokemon_id, ability_name, element, xp, level
            FROM owned_pokemon_abilities
            WHERE owned_pokemon_id = ?
            ORDER BY id
            """,
            (owned_pokemon_id,),
        ).fetchall()
        return [OwnedPokemonAbility.from_row(row) for row in rows]


def add_owned_pokemon_ability(
    owned_pokemon_id: int,
    ability_name: str,
    element: str = "Normal",
) -> bool:
    with _connect() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO owned_pokemon_abilities (
                owned_pokemon_id, ability_name, element, xp, level
            )
            VALUES (?, ?, ?, 0, 1)
            """,
            (owned_pokemon_id, ability_name, element),
        )
        row = conn.execute(
            "SELECT ability FROM owned_pokemon WHERE id = ?",
            (owned_pokemon_id,),
        ).fetchone()
        if row is not None:
            current = [part.strip() for part in str(row["ability"]).split(",") if part.strip()]
            if ability_name not in current:
                current.append(ability_name)
                conn.execute(
                    "UPDATE owned_pokemon SET ability = ? WHERE id = ?",
                    (", ".join(current), owned_pokemon_id),
                )
        return cursor.rowcount > 0


def update_owned_pokemon_ability_progress(
    owned_pokemon_id: int,
    ability_name: str,
    level: int,
    xp: int,
) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE owned_pokemon_abilities
            SET level = ?, xp = ?
            WHERE owned_pokemon_id = ? AND ability_name = ?
            """,
            (level, xp, owned_pokemon_id, ability_name),
        )


def update_owned_pokemon_progress(pokemon_id: int, level: int, xp: int) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE owned_pokemon
            SET level = ?, xp = ?
            WHERE pokemon_id = ?
            """,
            (level, xp, pokemon_id),
        )


def update_owned_pokemon_friendship(
    pokemon_id: int,
    friendship_level: int,
    friendship_xp: int,
) -> None:
    with _connect() as conn:
        conn.execute(
            """
            UPDATE owned_pokemon
            SET friendship_level = ?, friendship_xp = ?
            WHERE pokemon_id = ?
            """,
            (friendship_level, friendship_xp, pokemon_id),
        )


def update_owned_pokemon_buffs(pokemon_id: int, buffs: str) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE owned_pokemon SET buffs = ? WHERE pokemon_id = ?",
            (buffs, pokemon_id),
        )


def clear_owned_pokemon_buffs(pokemon_id: int) -> None:
    update_owned_pokemon_buffs(pokemon_id, "")


def update_owned_pokemon_hp(pokemon_id: int, hp: int) -> int:
    new_hp = max(0, int(hp))
    with _connect() as conn:
        conn.execute(
            "UPDATE owned_pokemon SET hp = MIN(max_hp, ?) WHERE pokemon_id = ?",
            (new_hp, pokemon_id),
        )
    return new_hp


def add_owned_pokemon(name: str) -> bool:
    with _connect() as conn:
        pokemon_row = conn.execute(
            "SELECT id FROM pokemon WHERE name = ?",
            (name,),
        ).fetchone()
        if pokemon_row is None:
            return False
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO owned_pokemon (pokemon_id)
            VALUES (?)
            """,
            (int(pokemon_row["id"]),),
        )
        if cursor.rowcount > 0:
            conn.execute(
                """
                INSERT OR IGNORE INTO owned_pokemon_abilities (owned_pokemon_id, ability_name)
                VALUES (?, 'hit')
                """,
                (int(cursor.lastrowid),),
            )
            return True
        return False


def get_inventory() -> list[InventoryItem]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, item_name, quantity, category, asset_path
            FROM inventory
            WHERE quantity > 0
            ORDER BY category, item_name
            """
        ).fetchall()
        return [InventoryItem.from_row(row) for row in rows]


def get_inventory_item(item_name: str) -> InventoryItem | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT id, item_name, quantity, category, asset_path
            FROM inventory
            WHERE item_name = ?
            """,
            (item_name,),
        ).fetchone()
        return InventoryItem.from_row(row) if row is not None else None


def add_inventory_item(
    item_name: str,
    quantity: int = 1,
    category: str = "",
    asset_path: str = "",
) -> int:
    if quantity <= 0:
        item = get_inventory_item(item_name)
        return item.quantity if item is not None else 0

    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO inventory (item_name, quantity, category, asset_path)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(item_name) DO UPDATE SET
                quantity = quantity + excluded.quantity,
                category = CASE
                    WHEN excluded.category != '' THEN excluded.category
                    ELSE inventory.category
                END,
                asset_path = CASE
                    WHEN excluded.asset_path != '' THEN excluded.asset_path
                    ELSE inventory.asset_path
                END
            """,
            (item_name, quantity, category, asset_path),
        )
        row = conn.execute(
            "SELECT quantity FROM inventory WHERE item_name = ?",
            (item_name,),
        ).fetchone()
        return int(row["quantity"]) if row is not None else 0


def remove_inventory_item(item_name: str, quantity: int = 1) -> bool:
    if quantity <= 0:
        return True

    with _connect() as conn:
        row = conn.execute(
            "SELECT quantity FROM inventory WHERE item_name = ?",
            (item_name,),
        ).fetchone()
        if row is None or int(row["quantity"]) < quantity:
            return False

        new_qty = int(row["quantity"]) - quantity
        if new_qty == 0:
            conn.execute("DELETE FROM inventory WHERE item_name = ?", (item_name,))
        else:
            conn.execute(
                "UPDATE inventory SET quantity = ? WHERE item_name = ?",
                (new_qty, item_name),
            )
        return True


def get_shop_items() -> list[ShopItem]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, name, asset_path, price, description
            FROM shop_items
            ORDER BY COALESCE(price, 999999), name
            """
        ).fetchall()
        return [ShopItem.from_row(row) for row in rows]


def get_shop_item_by_name(name: str) -> ShopItem | None:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT id, name, asset_path, price, description
            FROM shop_items
            WHERE name = ?
            """,
            (name,),
        ).fetchone()
        return ShopItem.from_row(row) if row is not None else None


def set_shop_item_price(name: str, price: int | None) -> bool:
    value = max(0, price) if price is not None else None
    with _connect() as conn:
        cursor = conn.execute(
            "UPDATE shop_items SET price = ? WHERE name = ?",
            (value, name),
        )
        return cursor.rowcount > 0


def evolve_owned_pokemon(owned_pokemon_id: int, target_pokemon_name: str) -> bool:
    """Replace an owned Pokémon's species with its evolved form in-place."""
    try:
        from ..scripts.code.hp_progression import calculate_max_hp
    except ImportError:
        from scripts.code.hp_progression import calculate_max_hp

    with _connect() as conn:
        owned_row = conn.execute(
            """
            SELECT op.id, op.level, op.hp, op.max_hp, p.name AS current_name
            FROM owned_pokemon op
            JOIN pokemon p ON p.id = op.pokemon_id
            WHERE op.id = ?
            """,
            (owned_pokemon_id,),
        ).fetchone()
        if owned_row is None:
            return False

        target_row = conn.execute(
            "SELECT id, name, rarity, stage FROM pokemon WHERE name = ?",
            (target_pokemon_name,),
        ).fetchone()
        if target_row is None:
            return False

        already_owned = conn.execute(
            "SELECT 1 FROM owned_pokemon WHERE pokemon_id = ?",
            (int(target_row["id"]),),
        ).fetchone()
        if already_owned is not None:
            return False

        new_max_hp = calculate_max_hp(
            int(owned_row["level"]),
            str(target_row["rarity"]),
            stage=int(target_row["stage"]),
        )
        old_max_hp = max(1, int(owned_row["max_hp"]))
        hp_ratio = min(1.0, max(0.0, int(owned_row["hp"]) / old_max_hp))
        new_hp = max(1, round(new_max_hp * hp_ratio))

        conn.execute(
            """
            UPDATE owned_pokemon
            SET pokemon_id = ?, max_hp = ?, hp = ?
            WHERE id = ?
            """,
            (int(target_row["id"]), new_max_hp, new_hp, owned_pokemon_id),
        )

        player_row = conn.execute(
            "SELECT active_pokemon FROM player WHERE id = 1",
        ).fetchone()
        if player_row is not None and str(player_row["active_pokemon"]) == str(
            owned_row["current_name"]
        ):
            conn.execute(
                "UPDATE player SET active_pokemon = ? WHERE id = 1",
                (str(target_row["name"]),),
            )

        return True


def update_pokemon_power(pokemon_id: int, power: float) -> float:
    new_power = max(0.0, float(power))
    with _connect() as conn:
        conn.execute(
            "UPDATE pokemon SET power = ? WHERE id = ?",
            (new_power, pokemon_id),
        )
    return new_power
