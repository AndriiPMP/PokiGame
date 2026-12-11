from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )
except ImportError:
    from database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )


def _has_negative_buff(buffs: str) -> bool:
    return any(part.strip().startswith("-") for part in buffs.split(",") if part.strip())


@dataclass(frozen=True)
class MedicineSpec:
    heal_amount: int = 0
    full_heal_hp: bool = False
    heal_ratio: float = 0.0
    clears_debuffs: bool = False
    revive_only: bool = False


MEDICINE_SPECS: dict[str, MedicineSpec] = {
    "Potion": MedicineSpec(heal_amount=20),
    "Fresh Water": MedicineSpec(heal_amount=30),
    "Soda Pop": MedicineSpec(heal_amount=50),
    "Super Potion": MedicineSpec(heal_amount=60),
    "Lemonade": MedicineSpec(heal_amount=70),
    "Moomoo Milk": MedicineSpec(heal_amount=100),
    "Hyper Potion": MedicineSpec(heal_amount=120),
    "Max Potion": MedicineSpec(full_heal_hp=True),
    "Full Heal": MedicineSpec(clears_debuffs=True),
    "Full Restore": MedicineSpec(full_heal_hp=True, clears_debuffs=True),
    "Revive": MedicineSpec(heal_ratio=0.5, revive_only=True),
    "Max Revive": MedicineSpec(full_heal_hp=True, revive_only=True),
}


@dataclass(frozen=True)
class MedicineUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    hp_restored: int = 0
    new_hp: int = 0
    debuffs_cleared: bool = False


def _can_use_medicine_on(spec: MedicineSpec, owned: OwnedPokemon) -> bool:
    if spec.revive_only:
        return owned.hp <= 0
    needs_hp = (spec.heal_amount > 0 or spec.full_heal_hp or spec.heal_ratio > 0) and (
        owned.hp < owned.max_hp
    )
    needs_cleanse = spec.clears_debuffs and _has_negative_buff(owned.buffs)
    return needs_hp or needs_cleanse


def get_medicine_candidates(item_name: str) -> list[OwnedPokemon]:
    """Return owned Pokémon eligible for `item_name` (e.g. HP < 100%, fainted, or debuffed)."""
    spec = MEDICINE_SPECS.get(item_name)
    if spec is None:
        return []
    return [owned for owned in get_owned_pokemon() if _can_use_medicine_on(spec, owned)]


def use_medicine(
    item: InventoryItem,
    target_pokemon: OwnedPokemon | None = None,
) -> MedicineUseResult:
    """Apply a medicine item to `target_pokemon` (or active Pokémon)."""
    spec = MEDICINE_SPECS.get(item.item_name)
    if spec is None:
        return MedicineUseResult(
            success=False,
            message=f"Неизвестное лекарство: {item.item_name}.",
        )

    owned = target_pokemon
    if owned is None:
        player = get_player()
        owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return MedicineUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if not _can_use_medicine_on(spec, owned):
        return MedicineUseResult(
            success=False,
            message=f"Нельзя применить {item.item_name} к {owned.name}.",
            pokemon_name=owned.name,
            new_hp=owned.hp,
        )

    if not remove_inventory_item(item.item_name, 1):
        return MedicineUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    new_hp = owned.hp
    if spec.full_heal_hp:
        new_hp = owned.max_hp
    elif spec.heal_ratio > 0:
        new_hp = min(owned.max_hp, max(1, round(owned.max_hp * spec.heal_ratio)))
    elif spec.heal_amount > 0:
        new_hp = min(owned.max_hp, owned.hp + spec.heal_amount)

    hp_restored = max(0, new_hp - owned.hp)
    if hp_restored > 0:
        update_owned_pokemon_hp(owned.pokemon_id, new_hp)

    debuffs_cleared = False
    if spec.clears_debuffs and _has_negative_buff(owned.buffs):
        remaining_buffs = [
            part.strip()
            for part in owned.buffs.split(",")
            if part.strip() and not part.strip().startswith("-")
        ]
        update_owned_pokemon_buffs(owned.pokemon_id, ", ".join(remaining_buffs))
        debuffs_cleared = True

    parts: list[str] = []
    if hp_restored > 0:
        parts.append(f"+{hp_restored} HP ({new_hp}/{owned.max_hp})")
    if debuffs_cleared:
        parts.append("сняты негативные эффекты")

    details = ", ".join(parts) if parts else "применено"
    return MedicineUseResult(
        success=True,
        message=f"{owned.name}: {details}.",
        pokemon_name=owned.name,
        hp_restored=hp_restored,
        new_hp=new_hp,
        debuffs_cleared=debuffs_cleared,
    )
