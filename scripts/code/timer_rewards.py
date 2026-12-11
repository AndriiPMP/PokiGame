from __future__ import annotations

from dataclasses import dataclass

try:
    from ...database import add_coins, get_coins
except ImportError:
    from database import add_coins, get_coins

SECONDS_PER_COIN = 10


@dataclass(frozen=True)
class TimerRewardResult:
    elapsed_seconds: int
    coins_earned: int
    new_total_coins: int


def calculate_timer_coins(elapsed_seconds: int) -> int:
    """Convert elapsed stopwatch seconds to coins (1 coin per 10 seconds)."""
    return max(0, int(elapsed_seconds)) // SECONDS_PER_COIN


def claim_timer_rewards(elapsed_seconds: int) -> TimerRewardResult:
    """Award coins for `elapsed_seconds` and persist to the player's balance."""
    safe_seconds = max(0, int(elapsed_seconds))
    coins = calculate_timer_coins(safe_seconds)
    new_total = add_coins(coins) if coins > 0 else get_coins()
    return TimerRewardResult(
        elapsed_seconds=safe_seconds,
        coins_earned=coins,
        new_total_coins=new_total,
    )
