from collections import Counter

import numpy as np
import pytest
from app import app
from models import GameBoard, ShipType
from qiskit_aer import AerSimulator
from quantum_ai import QuantumAI, QuantumShipPlacer, quantum_choice, quantum_number
from quantum_battleship_core import GRID, SCAN_STEPS, QuantumBattleshipGame, scan_circuit, scan_success

API = "/api/quantum/game"


@pytest.fixture
def game():
    game = QuantumBattleshipGame("test", AerSimulator(seed_simulator=1))
    game.set_ships(1, [0, 1, 2])
    game.set_ships(2, [2, 3, 4])
    return game


def scan_results(ship: bool, steps: int) -> Counter:
    counts = AerSimulator(seed_simulator=7).run(scan_circuit(ship, steps), shots=4000).result().get_counts()
    results = Counter()
    for bits, number in counts.items():
        alarms, end = bits.split()
        results["touched" if "1" in alarms else "empty" if end == "1" else "ship"] += number / 4000
    return results


def test_scan_never_reports_a_ship_in_an_empty_cell():
    assert scan_results(False, SCAN_STEPS) == {"empty": pytest.approx(1)}


@pytest.mark.parametrize("steps", [2, 6, SCAN_STEPS])
def test_scan_finds_ships_without_touching_them_as_often_as_theory_says(steps):
    assert scan_results(True, steps)["ship"] == pytest.approx(scan_success(steps), abs=0.03)


def test_more_steps_make_the_scan_safer():
    assert scan_success(2) == pytest.approx(0.25)
    assert scan_success(2) < scan_success(6) < scan_success(SCAN_STEPS) < scan_success(200) < 1


def test_three_hits_sink_a_ship_and_misses_do_nothing(game):
    damage = []
    for _ in range(3):
        damage.append(game.bomb(1, 2)["damage_results"]["updated_damage"][2])
        assert not game.bomb(2, 4)["hit_ship"]
    assert damage == [pytest.approx(25, abs=5), pytest.approx(75, abs=5), 100]
    assert game.damage[1] == [0] * GRID


def test_win(game):
    for cell in (2, 3, 4):
        for _ in range(3):
            result = game.bomb(1, cell)
            if not result["game_over"]:
                game.bomb(2, 4)
    assert (result["winner"], game.winner) == (1, 1)
    with pytest.raises(ValueError, match="over"):
        game.bomb(2, 0)


def test_turns_and_positions(game):
    with pytest.raises(ValueError, match="not your turn"):
        game.bomb(2, 0)
    for wrong in (5, -1, "2", None, True):
        with pytest.raises(ValueError):
            game.scan(1, wrong)
    game.scan(1, 0)
    assert game.turn == 2


def test_web_game_keeps_my_ships_and_hides_theirs():
    client = app.test_client()
    game = f"{API}/{client.post(API + '/new').json['game_id']}"
    assert client.post(game + "/bomb", json={"player": 1, "position": 0}).status_code == 400
    client.post(game + "/set-ships", json={"player": 1, "positions": [0, 2, 4]})
    assert client.post(game + "/set-ships", json={"player": 2, "positions": [0, 0, 1]}).status_code == 400
    assert client.post(game + "/auto-setup").json == {"success": True}
    state = client.get(game).json["state"]
    assert state["my_ships"] == [0, 2, 4]
    assert not any("ships" in key and key != "my_ships" for key in state)
    assert client.post(game + "/scan", json={"player": 1, "position": 3}).json["result"] in ("ship", "empty", "touched")
    assert client.get(API + "/unknown").status_code == 404


def test_random_numbers_are_fair():
    counts = Counter(quantum_number(10) for _ in range(5000))
    assert set(counts) == set(range(10))
    assert max(counts.values()) < 620 and min(counts.values()) > 380


def test_choice_follows_the_weights():
    picks = Counter(quantum_choice(np.array([0.0, 1.0, 3.0])) for _ in range(600))
    assert picks[0] == 0
    assert picks[2] / 600 == pytest.approx(0.75, abs=0.07)


def test_ships_use_the_whole_board():
    starts = set()
    for _ in range(80):
        board = GameBoard()
        QuantumShipPlacer().place(board, ShipType.DESTROYER)
        starts.add(board.ships[0].start_pos)
    assert max(x for x, _ in starts) >= 8 and max(y for _, y in starts) >= 8


def test_computer_never_repeats_a_shot_and_finishes_what_it_hits():
    board, ai = GameBoard(), QuantumAI()
    for ship in ShipType:
        QuantumShipPlacer().place(board, ship)
    while not board.all_ships_sunk():
        assert board.receive_shot(ai.make_move(board))["result"] != "already_shot"
    assert len(board.shots_taken) <= 100


def test_classic_game_through_the_web():
    client = app.test_client()
    game = f"/api/game/{client.post('/api/game/new').json['game_id']}"
    assert not client.post(game + "/shoot", json={"x": 0, "y": 0}).json["success"]
    client.post(game + "/setup")
    client.post(game + "/auto-place")
    assert client.post(game + "/shoot", json={"x": 0, "y": 0}).json["success"]
    assert client.post(game + "/ai-turn").json["success"]
    assert not client.post(game + "/shoot", json={"x": 0, "y": 0}).json["success"]
    assert client.post(game + "/shoot", json={"x": "a", "y": 0}).status_code == 400
