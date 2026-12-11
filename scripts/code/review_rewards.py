from __future__ import annotations

from collections.abc import Callable
from typing import Any

from aqt import gui_hooks

try:
    from ...database import add_coins, init_db
    from .item_scripts import consume_amulet_coin_card, consume_shell_bell_card
except ImportError:
    from database import add_coins, init_db
    from scripts.code.item_scripts import consume_amulet_coin_card, consume_shell_bell_card

CARD_TYPE_NEW = 0
CARD_TYPE_REV = 2
EASE_AGAIN = 1

REWARD_CORRECT = 1
REWARD_KNOWN = 5
REWARD_NEW_LEARNED = 10

_pending_card_types: dict[int, int] = {}
_registered = False


def calculate_reward(card_type: int, ease: int) -> int:
    if ease <= EASE_AGAIN:
        return 0
    if card_type == CARD_TYPE_NEW:
        return REWARD_NEW_LEARNED
    if card_type == CARD_TYPE_REV:
        return REWARD_KNOWN
    return REWARD_CORRECT


def register_review_rewards(
    on_coins_updated: Callable[[int], None] | None = None,
) -> None:
    global _registered
    if _registered:
        return

    init_db()

    def on_will_answer(
        ease_tuple: tuple[bool, int],
        reviewer: Any,
        card: Any,
    ) -> tuple[bool, int]:
        _pending_card_types[int(card.id)] = int(card.type)
        return ease_tuple

    def on_did_answer(reviewer: Any, card: Any, ease: int) -> None:
        card_type = _pending_card_types.pop(int(card.id), int(card.type))
        multiplier = consume_amulet_coin_card()
        if int(ease) > EASE_AGAIN:
            consume_shell_bell_card()
        reward = calculate_reward(card_type, int(ease)) * multiplier
        if reward <= 0:
            return
        new_total = add_coins(reward)
        if on_coins_updated is not None:
            on_coins_updated(new_total)

    gui_hooks.reviewer_will_answer_card.append(on_will_answer)
    gui_hooks.reviewer_did_answer_card.append(on_did_answer)
    _registered = True
