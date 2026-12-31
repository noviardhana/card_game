"""Single-round engine, side pots and tournament loop."""
from .profiles import calculate_bet, non_ai_action, apply_bluff
from . import cards
from .cards import blue_value
from .config import *
import random
from .config import BASE_DECK

def split_pot(contributions, score, blue):
    """
    Splits the pot with side pots: a player can only win as much from each
    opponent as they have contributed themselves.

    score: {player_id: score} for players who have not folded.
    Returns (payouts, pot_list).
    pot_list holds (total, winner, or None for a Joker Bomb tie).
    """
    payouts = [0] * len(contributions)
    pot_list = []
    limits = sorted({contributions[i] for i in score})
    lower_bound = 0
    for level in limits:
        total = sum(min(k, level) - min(k, lower_bound) for k in contributions)
        if level == limits[-1]:
            # remainder from the folded player with the largest contribution
            total += sum(max(0, k - level) for k in contributions)
        eligible = [i for i in score if contributions[i] >= level]
        winner = max(eligible, key=lambda i: (score[i], blue_value(blue[i])))
        # a sole remaining player always takes the pot, even with a Joker Bomb
        if score[winner] == float('-inf') and len(score) > 1:
            # Joker Bomb tie: each remaining player gets their share back
            for i in eligible:
                payouts[i] += level - lower_bound
            pot_list.append((total, None))
        else:
            payouts[winner] += total
            pot_list.append((total, winner))
        lower_bound = level
    return payouts, pot_list


def play_round(player_profiles, player_coins, active_players, red_card,
                  blue_card, agent, round_number, trend, log=None,
                  previous_first=-1):
    """
    Plays one full round. player_coins is modified in place.

    The first turn passes to the next active player each round.
    Raises are limited to the pot (except all_in), and after 1 raise
    + MAX_RERAISE re-raises only call or fold is allowed.
    """
    note = log or (lambda message: None)
    # `agent` may be one agent (used by every AI seat) or a dict {seat: agent}
    seat_agent = agent.get if isinstance(agent, dict) else (lambda i: agent)
    all_agents = list({id(a): a for a in (agent.values() if isinstance(agent, dict)
                                          else [agent])}.values())
    n = len(player_profiles)
    active = [i for i in range(n) if active_players[i]]
    starting_coins = list(player_coins)
    contributions = [0] * n
    bets = [0] * n              # excluding the ante
    still_in = set(active)
    round_actions = [[] for _ in range(n)]
    raise_info = []                # (id, bet level, is_bluff)
    turn_order = sorted(active, key=lambda j: (j - previous_first - 1) % n)
    ai_decisions = []              # (id, state, action, legal)
    fold_intent = {}                 # id -> True if drawn to bluff
    highest_bet = 0
    raise_count = 0                # full raises only
    has_acted = set()
    restricted = set()               # call/fold only (after a short all-in)

    def pay(i, total):
        player_coins[i] -= total
        contributions[i] += total

    for i in active:
        pay(i, min(ANTE_VALUE, player_coins[i]))

    def decide(i):
        """One turn for player i. Returns True if they raise."""
        nonlocal highest_bet, raise_count
        profile = player_profiles[i]
        coins = player_coins[i]
        price = max(BET_VALUES['call'], highest_bet) - bets[i]
        can_raise = (raise_count < 1 + MAX_RERAISE
                       and i not in restricted
                       and coins > highest_bet - bets[i])
        is_bluff = False
        ai_choice = None

        if profile == 'Learning_AI':
            opponent_ids = [j for j in sorted(still_in) if j != i]
            a = seat_agent(i)
            state = a.get_state(red_card[i], blue_card[i],
                                     [red_card[j] for j in opponent_ids],
                                     sum(contributions), min(price, coins), coins,
                                     opponent_ids=opponent_ids)
            legal = ('fold', 'call') + (AI_RAISE_ACTIONS if can_raise else ())
            action = ai_choice = a.choose_action(state, legal)
        else:
            action, _, _ = non_ai_action(
                profile, blue_card[i], coins, round_number,
                bool(raise_info), trend, allow_bluff=False)

        # A bluff is drawn at most once per round, when the player means to fold AND
        # a raise is possible, so both A/B test groups are comparable.
        if action == 'fold' and can_raise and i not in fold_intent:
            action, is_bluff = apply_bluff(action, profile, coins)
            fold_intent[i] = is_bluff
            if is_bluff:
                ai_choice = None      # random outcome, not learnt by the AI

        level = 0                      # total bet after the raise
        is_full = False
        if action == 'raise' or action in AI_RAISE_ACTIONS:
            if not can_raise:
                action = 'call'
            else:
                minimum = highest_bet + BET_VALUES['raise']
                pot_limit = highest_bet + sum(contributions) + price
                if action == 'all_in':               # the only one allowed to exceed the pot
                    level = bets[i] + coins
                else:
                    if action == 'small_raise':
                        level = minimum
                    elif action == 'pot_raise':
                        level = pot_limit
                    else:
                        level = bets[i] + calculate_bet(
                            'raise', profile, blue_card[i], coins)
                    level = min(max(level, minimum), pot_limit)
                level = min(level, bets[i] + coins)
                if level <= highest_bet:
                    action, is_bluff = 'call', False
                else:
                    action = 'raise'
                    is_full = level >= minimum

        if action == 'fold':
            still_in.discard(i)
            paid = 0
        elif action == 'call':
            paid = min(price, coins)
        else:
            paid = level - bets[i]
            raise_info.append((i, level, is_bluff))
            raise_count += is_full

        pay(i, paid)
        bets[i] += paid
        highest_bet = max(highest_bet, bets[i])
        round_actions[i].append(action)
        for observer in all_agents:      # actions are public
            observer.observe(i, action)
        if ai_choice is not None:
            ai_decisions.append((i, state, ai_choice, legal, coins))

        marker_text = ' 🎭[BLUFF]' if is_bluff else ''
        note(f"   Player {i} ({profile}): {action.upper():<5} paid {paid} coins, "
              f"left {player_coins[i]}{marker_text}")
        has_acted.add(i)
        if action != 'raise':
            return None
        return 'full' if is_full else 'short'

    def after(i):
        """Other active players, in order from player i's left."""
        return sorted((j for j in active if j != i), key=lambda j: (j - i) % n)

    for i in active:
        if player_coins[i] == 0:
            round_actions[i].append('call')
            note(f"   Player {i} ({player_profiles[i]}): ALL-IN from the ante")

    # Turn queue. Every raise gives all other players still in
    # another turn.
    queue = [i for i in turn_order if player_coins[i] > 0]
    # The round ends once one player is left: they need not (and must not)
    # fold.
    while queue and len(still_in) > 1:
        i = queue.pop(0)
        kind = decide(i)
        if kind:
            next_turns = [j for j in after(i)
                            if j in still_in and player_coins[j] > 0]
            if kind == 'full':
                restricted.clear()
            else:                      # all-in below the minimum raise
                restricted.update(j for j in next_turns
                                if j in has_acted and j not in queue)
            queue = next_turns

    # Copycat uses this round's trend in the next round. Only active players
    # count, not players already eliminated.
    fold_count = len(active) - len(still_in)
    new_trend = 'neutral'
    if raise_count >= 3:
        new_trend = 'aggressive'
    if fold_count * 2 >= len(active):
        new_trend = 'passive'

    pot = sum(contributions)
    score = {i: cards.calculate_score(red_card[i], blue_card[i])
            for i in sorted(still_in)}
    if score:
        payouts, pot_list = split_pot(contributions, score, blue_card)
    else:
        payouts, pot_list = list(contributions), []   # everyone folded: refund

    for i in range(n):
        player_coins[i] += payouts[i]

    # AI reward = change in coins since the decision point. Coins already staked
    # are not counted, so folding is worth 0.
    for a in all_agents:
        a.end_round([(i, state, action, legal, player_coins[i] - coins_then)
                        for i, state, action, legal, coins_then in ai_decisions
                        if seat_agent(i) is a])

    return {
        'pot': pot,
        'score': score,
        'pot_list': pot_list,
        'winner': pot_list[0][1] if pot_list else None,
        'action': round_actions,
        'raise_info': raise_info,
        'fold_intent': fold_intent,
        'profit': [player_coins[i] - starting_coins[i] for i in range(n)],
        'trend': new_trend,
        'first_seat': turn_order[0],
    }


def play_table(profile, coins, active, agent, first_seat=-1, max_rounds=None,
               log=None, before=None):
    """
    Generator for one tournament. `coins` and `active` are modified in place.

    before(round_no, red, blue) is called after the cards are dealt.
    Yields (round_no, red, blue, round_result, eliminated_seats).
    """
    n = len(profile)
    for a in (agent.values() if isinstance(agent, dict) else [agent]):
        a.start_table()
    round_no, trend = 0, 'neutral'
    while sum(active) > 1 and (max_rounds is None or round_no < max_rounds):
        round_no += 1
        red = random.sample(BASE_DECK, n)
        blue = random.sample(BASE_DECK, n)
        if before:
            before(round_no, red, blue)
        r = play_round(profile, coins, active, red, blue, agent, round_no, trend,
                          log=log, previous_first=first_seat)
        trend, first_seat = r['trend'], r['first_seat']
        eliminated = [i for i in range(n) if active[i] and coins[i] <= 0]
        for i in eliminated:
            active[i] = False
        yield round_no, red, blue, r, eliminated
