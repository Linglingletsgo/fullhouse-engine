"""Tests for local blueprint generation and benchmark opponents."""

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VALID_ACTIONS = {"fold", "check", "call", "raise", "all_in"}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sample_state(**overrides):
    state = {
        "type": "action_request",
        "hand_id": "opp_test",
        "street": "preflop",
        "seat_to_act": 0,
        "pot": 150,
        "community_cards": [],
        "current_bet": 100,
        "min_raise_to": 200,
        "amount_owed": 100,
        "can_check": False,
        "your_cards": ["Ah", "Kd"],
        "your_stack": 9900,
        "your_bet_this_street": 0,
        "players": [
            {"seat": 0, "bot_id": "hero", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 0, "hole_cards": None},
            {"seat": 1, "bot_id": "villain", "stack": 9900, "state": "active", "is_folded": False, "is_all_in": False, "bet_this_street": 100, "hole_cards": None},
        ],
        "action_log": [],
        "match_action_log": [],
    }
    state.update(overrides)
    return state


def test_blueprint_builder_covers_all_starting_combos():
    module = load_module(ROOT / "tools" / "generate_blueprint.py", "generate_blueprint")
    blueprint = module.build_blueprint()

    assert blueprint["metadata"]["combo_count"] == 1326
    assert blueprint["metadata"]["hand_class_count"] == 169
    assert blueprint["preflop"]["AA"]["class"] == "premium_pair"
    assert blueprint["preflop"]["72o"]["open_threshold"] > blueprint["preflop"]["AKs"]["open_threshold"]
    assert "river" in blueprint["postflop_thresholds"]


def test_blueprint_includes_position_based_rfi_ranges():
    module = load_module(ROOT / "tools" / "generate_blueprint.py", "generate_blueprint")
    ranges = module.build_blueprint()["rfi_ranges"]

    assert ranges["LJ"]["percent"] == 17.6
    assert "K8s" in ranges["LJ"]["hands"]
    assert "K7s" not in ranges["LJ"]["hands"]
    assert "Q9o" in ranges["BTN"]["hands"]
    assert "Q8o" not in ranges["BTN"]["hands"]
    assert "K4o" in ranges["SB"]["hands"]
    assert "72o" not in ranges["SB"]["hands"]


def test_benchmark_opponents_return_legal_actions():
    opponent_dir = ROOT / "bots" / "benchmark"
    bot_files = sorted(opponent_dir.glob("*/bot.py"))
    assert len(bot_files) >= 6

    for index, path in enumerate(bot_files):
        bot = load_module(path, "benchmark_bot_%d" % index)
        action = bot.decide(sample_state())
        assert isinstance(action, dict)
        assert action.get("action") in VALID_ACTIONS
        if action["action"] == "raise":
            assert isinstance(action.get("amount"), int)


def test_sweep_configs_are_named_and_have_environment_overrides():
    module = load_module(ROOT / "tools" / "sweep_parameters.py", "sweep_parameters")
    configs = module.sweep_configs()

    assert len(configs) >= 3
    assert all("name" in config for config in configs)
    assert all("env" in config for config in configs)
    assert any(config["env"].get("DOMINIC_RFI_EXPLOIT_FOLD_RATE") == "0.35" for config in configs)
