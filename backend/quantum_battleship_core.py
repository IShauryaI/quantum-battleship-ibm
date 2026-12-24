"""The five-cell quantum game.

Each player hides three ships. On a turn you attack a cell or scan it.

Attack: every hit turns the ship's qubit a third of the way from 0 to 1. The chance of
measuring 1 is the damage, so three hits sink a ship.

Scan: the Elitzur-Vaidman bomb tester. It can show that a ship is there without touching it.
"""

from math import cos, pi

from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from qiskit_aer import AerSimulator

GRID = 5
SHIPS = 3
SUNK = 95.0
HITS_TO_SINK = 3
SCAN_STEPS = 12
SHOTS = 1024


def damage_circuit(hits: list[int]) -> QuantumCircuit:
    circuit = QuantumCircuit(GRID, GRID)
    for cell, count in enumerate(hits):
        if count:
            circuit.ry(pi / HITS_TO_SINK * min(count, HITS_TO_SINK), cell)
    circuit.measure(range(GRID), range(GRID))
    return circuit


def scan_circuit(ship: bool, steps: int = SCAN_STEPS) -> QuantumCircuit:
    """Turn a photon a little at a time from "stay away" (0) to "visit the cell" (1).

    With an empty cell nothing looks at the photon, so the small turns add up and it ends at 1.
    A ship checks for the photon after every turn. Each check almost always finds nothing and
    puts the photon back to 0. Ending at 0 proves that a ship is there, and it was never touched.
    """
    photon, ship_sensor = QuantumRegister(1, "photon"), QuantumRegister(1, "ship")
    end, alarms = ClassicalRegister(1, "end"), ClassicalRegister(steps, "alarms")
    circuit = QuantumCircuit(photon, ship_sensor, end, alarms)
    for step in range(steps):
        circuit.ry(pi / steps, photon)
        if ship:
            circuit.cx(photon, ship_sensor)
            circuit.measure(ship_sensor, alarms[step])
            circuit.reset(ship_sensor)
    circuit.measure(photon, end)
    return circuit


def scan_success(steps: int = SCAN_STEPS) -> float:
    """The chance to find a ship without touching it, worked out by hand."""
    return cos(pi / (2 * steps)) ** (2 * steps)


class QuantumBattleshipGame:
    def __init__(self, game_id: str, simulator: AerSimulator | None = None):
        self.game_id = game_id
        self.simulator = simulator or AerSimulator()
        self.ships: dict[int, list[int]] = {1: [], 2: []}
        self.hits = {1: [0] * GRID, 2: [0] * GRID}
        self.damage = {1: [0.0] * GRID, 2: [0.0] * GRID}
        self.turn = 1
        self.round = 1
        self.winner: int | None = None

    @property
    def game_over(self) -> bool:
        return self.winner is not None

    def set_ships(self, player: int, positions: list[int]) -> None:
        if self.ships[player]:
            raise ValueError("Your ships are already placed")
        if len(positions) != SHIPS or len(set(positions)) != SHIPS or any(type(p) is not int or not 0 <= p < GRID for p in positions):
            raise ValueError("Choose 3 different positions from 0 to 4")
        self.ships[player] = sorted(positions)

    def _start_turn(self, player: int, position: int) -> int:
        if not (self.ships[1] and self.ships[2]):
            raise ValueError("Both players must place their ships first")
        if self.game_over:
            raise ValueError("The game is over")
        if player != self.turn:
            raise ValueError("It is not your turn")
        if type(position) is not int or not 0 <= position < GRID:
            raise ValueError("Position must be 0 to 4")
        self.turn = 3 - player
        self.round += player == 2
        return 3 - player

    def bomb(self, player: int, position: int) -> dict:
        opponent = self._start_turn(player, position)
        hit = position in self.ships[opponent]
        self.hits[opponent][position] += hit
        circuit = damage_circuit(self.hits[opponent])
        counts = self.simulator.run(circuit, shots=SHOTS).result().get_counts()
        chances = [sum(n for bits, n in counts.items() if bits[-1 - cell] == "1") / SHOTS for cell in range(GRID)]
        self.damage[opponent] = [round(chance * 100, 1) for chance in chances]
        sunk = [cell for cell in self.ships[opponent] if self.damage[opponent][cell] >= SUNK]
        if len(sunk) == SHIPS:
            self.winner = player
        return {
            "player": player,
            "bomb_position": position,
            "hit_ship": hit,
            "quantum_measurements": {"probabilities": chances, "total_shots": SHOTS},
            "damage_results": {"updated_damage": self.damage[opponent], "destroyed_ships": sunk},
            "game_over": self.game_over,
            "winner": self.winner,
            "round": self.round,
        }

    def scan(self, player: int, position: int) -> dict:
        opponent = self._start_turn(player, position)
        bits = self.simulator.run(scan_circuit(position in self.ships[opponent]), shots=1, memory=True).result().get_memory()[0]
        alarms, end = bits.split()
        result = "touched" if "1" in alarms else "empty" if end == "1" else "ship"
        return {"player": player, "scan_position": position, "result": result, "success_chance": round(scan_success(), 3), "round": self.round}

    def state(self, player: int) -> dict:
        """What one player may know. The other player's ships are never included."""
        return {
            "game_id": self.game_id,
            "grid_size": GRID,
            "round": self.round,
            "turn": self.turn,
            "game_over": self.game_over,
            "winner": self.winner,
            "my_ships": self.ships[player],
            "my_damage": self.damage[player],
            "opponent_damage": self.damage[3 - player],
        }
