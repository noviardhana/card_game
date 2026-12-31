"""Card scoring and win chance."""
from functools import lru_cache
from math import perm

from .config import *

def blue_value(cards):
    """Numeric value of a Blue card for tie-breaks (Joker counts as 11)."""
    return 11 if cards == 'Joker' else cards


def calculate_score(red, blue):
    """
    Calculates a player's final hand score from their Red and Blue cards.

    Rules, in order:
    1. Red=Joker AND Blue=Joker -> +inf (wins outright)
    2. (Red=Joker AND Blue=10) OR (Blue=Joker AND Red=10)
       -> -inf ("Joker Bomb": loses outright)
    3. Only one Joker -> the other card x 2
    4. No Joker -> Red + Blue
    """
    if red == 'Joker' and blue == 'Joker':
        return float('inf')
    elif (red == 'Joker' and blue == 10) or (blue == 'Joker' and red == 10):
        return float('-inf')
    elif red == 'Joker':
        return blue * 2
    elif blue == 'Joker':
        return red * 2
    else:
        return red + blue


def win_chance(red, blue, opponent_reds):
    """
    Exact chance that this hand beats every opponent still in.
    Opponents' Blue cards are drawn without replacement from cards other than
    your own Blue card.
    """
    # calculate_score is part of the cache key because experiments can replace it
    return _chance(red, blue, tuple(sorted(opponent_reds, key=blue_value)), calculate_score)


@lru_cache(maxsize=None)
def _chance(red, blue, opponent_reds, score):
    mine_key = (score(red, blue), blue_value(blue))
    if mine_key[0] == float('-inf'):
        return 0.0
    possible = [b for b in BASE_DECK if b != blue]
    # ways[mask] = number of Blue card deals (mask) that all lose
    ways = {0: 1}
    for m in opponent_reds:
        losing = [1 << k for k, b in enumerate(possible) if (score(m, b), blue_value(b)) < mine_key]
        updated = {}
        for mask, total in ways.items():
            for bit in losing:
                if not mask & bit:
                    updated[mask | bit] = updated.get(mask | bit, 0) + total
        ways = updated
    return sum(ways.values()) / perm(len(possible), len(opponent_reds))
