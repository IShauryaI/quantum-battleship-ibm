"""The computer player for the 10 by 10 game, and its quantum random numbers."""

from collections import deque

import numpy as np
from models import CellState, GameBoard, Ship, Orientation, ShipType
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

SIMULATOR = AerSimulator()
_coins: deque[int] = deque()


def quantum_coin() -> int:
    """0 or 1 with equal chance. A qubit in equal superposition is measured, many at a time."""
    if not _coins:
        circuit = QuantumCircuit(20, 20)
        circuit.h(range(20))
        circuit.measure(range(20), range(20))
        for bits in SIMULATOR.run(circuit, shots=200, memory=True).result().get_memory():
            _coins.extend(int(bit) for bit in bits)
    return _coins.popleft()


def quantum_number(limit: int) -> int:
    """A fair number from 0 up to limit - 1. Numbers that are too large are thrown away."""
    while True:
        number = 0
        for _ in range((limit - 1).bit_length()):
            number = number * 2 + quantum_coin()
        if number < limit:
            return number


def quantum_choice(weights: np.ndarray) -> int:
    """Pick a position with a chance equal to its weight.

    The weights become the state of a few qubits, so one measurement gives one position.
    """
    qubits = max(1, (len(weights) - 1).bit_length())
    amplitudes = np.zeros(2**qubits)
    amplitudes[: len(weights)] = np.sqrt(weights / weights.sum())
    circuit = QuantumCircuit(qubits, qubits)
    circuit.initialize(amplitudes / np.linalg.norm(amplitudes), range(qubits))
    circuit.measure(range(qubits), range(qubits))
    bits = SIMULATOR.run(circuit, shots=1, memory=True).result().get_memory()[0]
    position = int(bits, 2)
    return position if position < len(weights) and weights[position] > 0 else int(np.argmax(weights))


class QuantumAI:
    """Counts every way the remaining ships could lie, then measures a target from those counts."""

    FOCUS = 6  # Higher means the best cells are picked more often

    def __init__(self, board_size: int = 10):
        self.size = board_size

    def chances(self, board: GameBoard) -> np.ndarray:
        """How many possible ship positions cover each cell, given the hits and misses so far."""
        sunk = {cell for ship in board.ships if ship.is_sunk() for cell in ship.get_coordinates()}
        shots = set(board.shots_taken)
        hits = {(x, y) for x, y in shots if board.grid[x][y] == CellState.HIT} - sunk
        blocked = shots - hits
        counts = np.zeros((self.size, self.size))
        for ship in board.ships:
            if ship.is_sunk():
                continue
            for x in range(self.size):
                for y in range(self.size):
                    for dx, dy in ((0, 1), (1, 0)):
                        cells = [(x + dx * i, y + dy * i) for i in range(ship.length)]
                        if max(cells[-1]) >= self.size or blocked.intersection(cells):
                            continue
                        # A position that explains several hits is far more likely
                        weight = 50 ** len(hits.intersection(cells))
                        for cell in cells:
                            counts[cell] += weight
        for cell in shots:
            counts[cell] = 0
        return counts

    def make_move(self, board: GameBoard) -> tuple[int, int]:
        counts = self.chances(board).ravel()
        if counts.sum() == 0:
            counts = np.array([0.0 if divmod(i, self.size) in board.shots_taken else 1.0 for i in range(self.size**2)])
        x, y = divmod(quantum_choice((counts / counts.max()) ** self.FOCUS), self.size)
        return x, y


class QuantumShipPlacer:
    def __init__(self, board_size: int = 10):
        self.size = board_size

    def place(self, board: GameBoard, ship_type: ShipType) -> None:
        """Every position on the board has the same chance."""
        while True:
            along, across = quantum_number(self.size - ship_type.length + 1), quantum_number(self.size)
            if quantum_coin():
                ship = Ship(ship_type, (across, along), Orientation.HORIZONTAL)
            else:
                ship = Ship(ship_type, (along, across), Orientation.VERTICAL)
            if board.place_ship(ship):
                return
