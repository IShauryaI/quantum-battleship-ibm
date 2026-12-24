"""Web routes for the five-cell quantum game."""

import uuid

from flask import Blueprint, jsonify, request
from quantum_ai import quantum_number
from quantum_battleship_core import GRID, SHIPS, QuantumBattleshipGame

quantum = Blueprint("quantum", __name__, url_prefix="/api/quantum")
games: dict[str, QuantumBattleshipGame] = {}
MAX_GAMES = 500


@quantum.errorhandler(ValueError)
def bad_request(error):
    return jsonify(success=False, message=str(error)), 400


@quantum.errorhandler(KeyError)
def missing(error):
    return jsonify(success=False, message="Game not found, or a field is missing"), 404


def body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def player_of(data: dict) -> int:
    if data.get("player") not in (1, 2):
        raise ValueError("Player must be 1 or 2")
    return data["player"]


@quantum.post("/game/new")
def new_game():
    while len(games) >= MAX_GAMES:
        games.pop(next(iter(games)))
    game = QuantumBattleshipGame(str(uuid.uuid4()))
    games[game.game_id] = game
    return jsonify(success=True, game_id=game.game_id), 201


@quantum.get("/game/<game_id>")
def state(game_id):
    return jsonify(success=True, state=games[game_id].state(player_of({"player": request.args.get("player", 1, int)})))


@quantum.post("/game/<game_id>/set-ships")
def set_ships(game_id):
    data = body()
    positions = data["positions"] if isinstance(data.get("positions"), list) else []
    games[game_id].set_ships(player_of(data), positions)
    return jsonify(success=True, positions=games[game_id].ships[data["player"]])


@quantum.post("/game/<game_id>/auto-setup")
def auto_setup(game_id):
    """Place ships for any player who has none. Where they are is not in the answer."""
    game = games[game_id]
    for player in (1, 2):
        if not game.ships[player]:
            cells = list(range(GRID))
            game.set_ships(player, [cells.pop(quantum_number(len(cells))) for _ in range(SHIPS)])
    return jsonify(success=True)


@quantum.post("/game/<game_id>/bomb")
def bomb(game_id):
    data = body()
    return jsonify(success=True, **games[game_id].bomb(player_of(data), data.get("position")))


@quantum.post("/game/<game_id>/scan")
def scan(game_id):
    data = body()
    return jsonify(success=True, **games[game_id].scan(player_of(data), data.get("position")))
