"""Raise sizes, bluffing and rule-based player decisions."""
import random
from .cards import blue_value
from .config import *

def raise_amount(coins_left, minimum=None, style_name='normal'):
    """
    Calculates the bet size for a 'raise'.
    """
    if minimum is None:
        minimum = BET_VALUES['raise']

    if coins_left <= minimum:
        return coins_left

    if style_name == 'small':
        fraction = random.random() ** 3       # skewed towards 0 (near the minimum)
    elif style_name == 'large':
        fraction = random.random() ** 0.3     # skewed towards 1 (near all-in)
    else:
        fraction = random.random()            # uniform

    amount = minimum + (coins_left - minimum) * fraction
    return int(round(amount))


def kelly_raise_amount(blue_card, coins_left, minimum=None):
    """
    Raise size for the Kelly_like profile: proportional to card strength and
    bankroll.
    """
    if minimum is None:
        minimum = BET_VALUES['raise']

    if coins_left <= minimum:
        return coins_left

    strength = blue_value(blue_card) / 11.0
    amount = minimum + (coins_left - minimum) * strength
    return int(round(min(coins_left, max(minimum, amount))))


def calculate_bet(action, profile, blue_card, coins_left):
    """
    Turns an action ('fold'/'call'/'raise') into the number of coins to pay.
    """
    if action == 'fold' or coins_left <= 0:
        return 0
    if action == 'call':
        return min(BET_VALUES['call'], coins_left)

    if profile == 'Kelly_like':
        return kelly_raise_amount(blue_card, coins_left)

    style_name = PROFILE_RAISE_STYLE.get(profile, 'normal')
    return raise_amount(coins_left, style_name=style_name)


def apply_bluff(action, profile, coins_left):
    """
    Gives EVERY profile (including Learning_AI) a chance to BLUFF by
    overriding an original 'fold' with a 'raise'.

    Returns a tuple: (final_action, is_bluff)
    is_bluff = True if an original fold was overridden with a raise.
    """
    if action != 'fold' or coins_left <= 0:
        return action, False

    chance = BLUFF_CHANCE.get(profile, 0.05)
    if random.random() < chance:
        return 'raise', True
    return action, False


def rock_action(blue_card):
    if blue_card == 'Joker' or blue_card == 10:
        return 'call'
    elif blue_card >= 8:
        if random.random() < 0.5:
            return 'call'
        return 'fold'
    else:
        return 'fold'


def calling_station_action(blue_card):
    strength = blue_value(blue_card)

    # [FIX v2.2] This function used to NEVER return 'fold'
    # (always 'call', sometimes 'raise'). Because apply_bluff()
    # can only override decisions that were ORIGINALLY 'fold', this made
    # BLUFF_CHANCE['Calling_Station'] (5%) a setting that was never
    # actually used, contradicting this profile's description
    # in the documentation ("rarely folds", not "never folds").
    # A small chance to fold with very weak cards was added so that
    # behaviour matches the description and this profile can bluff.
    if strength <= 2 and random.random() < 0.05:
        return 'fold'

    if random.random() < 0.1:
        if strength >= 8:
            return 'raise'

    return 'call'


def maniac_action(blue_card):
    if blue_card == 'Joker':
        return 'raise'
    if random.random() < 0.6:
        return 'raise'
    if random.random() < 0.3:
        return 'call'
    return 'fold'


def bomb_fearer_action(blue_card):
    if blue_card == 'Joker' or blue_card == 10:
        return 'fold'

    if blue_card >= 7:
        return 'raise'
    if blue_card >= 5:
        return 'call'
    return 'fold'


def trapper_action(blue_card, is_early_round=True):
    if blue_card == 'Joker':
        if is_early_round and random.random() < 0.7:
            return 'call'
        return 'raise'

    if blue_card >= 8:
        if is_early_round and random.random() < 0.5:
            return 'call'
        return 'raise'

    if blue_card >= 6:
        return 'call'

    return 'fold'


def pressure_sensitive_action(blue_card, has_prior_raise=False):
    strength = blue_value(blue_card)

    if has_prior_raise:
        if strength >= 8:
            return 'call'
        return 'fold'
    else:
        if strength >= 7:
            if random.random() < 0.4:
                return 'raise'
            return 'call'
        if strength >= 4:
            return 'call'
        return 'fold'


def copycat_action(blue_card, round_trend='neutral'):
    strength = blue_value(blue_card)

    if round_trend == 'aggressive':
        if strength >= 6:
            return 'raise'
        if strength >= 4:
            return 'call'
        return 'fold'

    if round_trend == 'passive':
        if strength >= 5:
            if random.random() < 0.6:
                return 'raise'
            return 'call'
        return 'fold'

    if strength >= 7:
        return 'call'
    if strength >= 4:
        return 'call'
    return 'fold'


def kelly_like_action(blue_card, coins_left):
    strength = blue_card / 11.0 if isinstance(blue_card, int) else 1.0

    if blue_card == 'Joker':
        return 'raise'

    if strength > 0.7:
        return 'raise'

    if strength > 0.4:
        return 'call'

    if strength > 0.2 and coins_left > 50:
        return 'call'

    return 'fold'


def non_ai_action(profile, blue_card, coins_left, round_number=1,
                          has_raise=False, trend='neutral', allow_bluff=True):
    """
    Chooses a non-AI player's action from its profile, then:
      1. Applies a possible BLUFF.
      2. Calculates the actual bet.

    Returns a tuple: (final_action, bet_value, is_bluff)
    """
    if profile == 'Rock':
        action = rock_action(blue_card)
    elif profile == 'Calling_Station':
        action = calling_station_action(blue_card)
    elif profile == 'Maniac':
        action = maniac_action(blue_card)
    elif profile == 'Bomb_Fearer':
        action = bomb_fearer_action(blue_card)
    elif profile == 'Trapper':
        is_early_round = round_number <= 5
        action = trapper_action(blue_card, is_early_round)
    elif profile == 'Pressure_Sensitive':
        action = pressure_sensitive_action(blue_card, has_raise)
    elif profile == 'Copycat':
        action = copycat_action(blue_card, trend)
    elif profile == 'Kelly_like':
        action = kelly_like_action(blue_card, coins_left)
    else:
        action = 'fold'

    is_bluff = False
    if allow_bluff:
        action, is_bluff = apply_bluff(action, profile, coins_left)
    bet_value = calculate_bet(action, profile, blue_card, coins_left)
    return action, bet_value, is_bluff
