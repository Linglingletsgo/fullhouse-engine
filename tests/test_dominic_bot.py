"""Behavior tests for the tournament bot submission."""

import importlib.util
from pathlib import Path


BOT_PATH = Path(__file__).resolve().parents[1] / "bots" / "dominic" / "bot.py"
VALID_ACTIONS = {"fold", "check", "call", "raise", "all_in"}


def load_bot():
    spec = importlib.util.spec_from_file_location("dominic_bot", BOT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def base_state(**overrides):
    state = {
        "type": "action_request",
        "hand_id": "test_001",
        "street": "preflop",
        "seat_to_act": 0,
        "pot": 150,
        "community_cards": [],
        "current_bet": 100,
        "min_raise_to": 200,
        "amount_owed": 100,
        "can_check": False,
        "your_cards": ["As", "Kh"],
        "your_stack": 9900,
        "your_bet_this_street": 0,
        "players": [
            {
                "seat": 0,
                "bot_id": "hero",
                "stack": 9900,
                "state": "active",
                "is_folded": False,
                "is_all_in": False,
                "bet_this_street": 0,
                "hole_cards": None,
            },
            {
                "seat": 1,
                "bot_id": "villain",
                "stack": 9900,
                "state": "active",
                "is_folded": False,
                "is_all_in": False,
                "bet_this_street": 100,
                "hole_cards": None,
            },
        ],
        "action_log": [
            {"seat": 0, "action": "small_blind", "amount": 50},
            {"seat": 1, "action": "big_blind", "amount": 100},
        ],
        "match_action_log": [],
    }
    state.update(overrides)
    return state


def assert_legal_action(action, state):
    assert isinstance(action, dict)
    assert action.get("action") in VALID_ACTIONS
    if action["action"] == "raise":
        assert isinstance(action.get("amount"), int)
        assert action["amount"] >= state["min_raise_to"]
        assert action["amount"] <= state["your_stack"] + state["your_bet_this_street"]
    if state["can_check"]:
        assert action["action"] != "fold"


def test_decide_returns_legal_actions_for_core_scenarios():
    bot = load_bot()
    scenarios = [
        base_state(),
        base_state(
            street="flop",
            community_cards=["7s", "Td", "2h"],
            current_bet=0,
            min_raise_to=100,
            amount_owed=0,
            can_check=True,
            your_cards=["Ah", "Kd"],
        ),
        base_state(
            street="river",
            community_cards=["7s", "Td", "2h", "Kc", "5d"],
            current_bet=2000,
            min_raise_to=4000,
            amount_owed=2000,
            can_check=False,
            your_cards=["2c", "3d"],
            your_stack=6000,
            pot=4000,
            action_log=[],
        ),
        base_state(
            your_cards=["Qh", "Qs"],
            your_stack=80,
            your_bet_this_street=20,
            amount_owed=100,
            pot=200,
        ),
    ]
    for state in scenarios:
        assert_legal_action(bot.decide(state), state)


def test_premium_preflop_hand_raises_when_stack_allows_it():
    bot = load_bot()
    state = base_state(your_cards=["As", "Ah"], pot=350, min_raise_to=300)
    action = bot.decide(state)
    assert action["action"] in {"raise", "all_in"}
    if action["action"] == "raise":
        assert action["amount"] >= 300


def test_preflop_strength_uses_loaded_blueprint_data():
    bot = load_bot()
    assert bot.BLUEPRINT["metadata"]["combo_count"] == 1326
    assert bot._preflop_strength("72o") == bot.BLUEPRINT["preflop"]["72o"]["strength"]


def test_position_label_is_inferred_from_blinds():
    bot = load_bot()
    state = base_state(
        seat_to_act=2,
        action_log=[
            {"seat": 4, "action": "small_blind", "amount": 50},
            {"seat": 5, "action": "big_blind", "amount": 100},
        ],
        players=[
            {"seat": 0, "bot_id": "p0", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None},
            {"seat": 1, "bot_id": "p1", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None},
            {"seat": 2, "bot_id": "hero", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None},
            {"seat": 3, "bot_id": "p3", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None},
            {"seat": 4, "bot_id": "p4", "stack": 9950, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 50, "hole_cards": None},
            {"seat": 5, "bot_id": "p5", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 100, "hole_cards": None},
        ],
    )
    assert bot._position_label(state) == "CO"


def test_lj_uses_tight_gto_rfi_range_first_in():
    bot = load_bot()
    state = base_state(
        your_cards=["Ks", "7s"],
        amount_owed=0,
        current_bet=0,
        min_raise_to=100,
        can_check=True,
        seat_to_act=0,
        action_log=[
            {"seat": 4, "action": "small_blind", "amount": 50},
            {"seat": 5, "action": "big_blind", "amount": 100},
        ],
        players=[
            {"seat": seat, "bot_id": "p%d" % seat, "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None}
            for seat in range(6)
        ],
    )
    assert bot.decide(state)["action"] == "check"


def test_weak_river_pair_folds_to_large_bet():
    bot = load_bot()
    state = base_state(
        street="river",
        community_cards=["7s", "Td", "2h", "Kc", "5d"],
        current_bet=3200,
        min_raise_to=6400,
        amount_owed=3200,
        can_check=False,
        your_cards=["3c", "4d"],
        your_stack=6800,
        pot=4000,
        action_log=[],
    )
    assert bot.decide(state)["action"] == "fold"


def test_top_pair_folds_to_river_overbet_when_not_short():
    bot = load_bot()
    state = base_state(
        street="river",
        community_cards=["Kd", "9s", "6c", "2h", "3d"],
        current_bet=9000,
        min_raise_to=18000,
        amount_owed=9000,
        can_check=False,
        your_cards=["Ac", "Kh"],
        your_stack=12000,
        your_bet_this_street=0,
        pot=5000,
        action_log=[],
    )
    assert bot.decide(state)["action"] == "fold"


def test_bottom_pair_folds_to_half_pot_river_bet_without_maniac_read():
    bot = load_bot()
    state = base_state(
        street="river",
        community_cards=["7s", "Td", "2h", "Kc", "5d"],
        current_bet=2000,
        min_raise_to=4000,
        amount_owed=2000,
        can_check=False,
        your_cards=["2c", "3d"],
        your_stack=6000,
        your_bet_this_street=0,
        pot=4000,
        action_log=[],
    )
    assert bot.decide(state)["action"] == "fold"


def test_short_stack_suited_broadway_folds_to_large_preflop_raise():
    bot = load_bot()
    state = base_state(
        your_cards=["Kc", "Jc"],
        your_stack=900,
        your_bet_this_street=100,
        current_bet=700,
        min_raise_to=1300,
        amount_owed=600,
        pot=1200,
        can_check=False,
    )
    assert bot.decide(state)["action"] == "fold"


def test_big_slick_calls_instead_of_shoving_over_large_preflop_raise():
    bot = load_bot()
    state = base_state(
        your_cards=["Ac", "Kh"],
        your_stack=9850,
        your_bet_this_street=810,
        current_bet=4560,
        min_raise_to=8310,
        amount_owed=3750,
        pot=5520,
        can_check=False,
    )
    assert bot.decide(state)["action"] == "call"


def test_opponent_profile_detects_maniac_and_overfolder():
    bot = load_bot()
    log = []
    for hand_num in range(20):
        log.append({"hand_num": hand_num, "seat": 1, "bot_id": "villain", "action": "raise", "amount": 900})
    for hand_num in range(20, 35):
        log.append({"hand_num": hand_num, "seat": 1, "bot_id": "villain", "action": "fold", "amount": None})

    profile = bot._build_opponent_profile(base_state(match_action_log=log))

    assert profile["aggression"] > 0.5
    assert profile["fold_rate"] > 0.3
    assert profile["table_type"] == "volatile"


def test_action_guard_converts_impossible_raise_to_all_in():
    bot = load_bot()
    state = base_state(your_stack=120, your_bet_this_street=50, min_raise_to=500)
    guarded = bot._legalize({"action": "raise", "amount": 500}, state)
    assert guarded == {"action": "all_in"}
