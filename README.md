# Quantum Battleship

A battleship game that runs on simulated quantum circuits, built with IBM's Qiskit. It started at the Qiskit 2025 hackathon.

<img width="1728" alt="The Quantum Battleship game screen" src="https://github.com/user-attachments/assets/6d4bccd5-ff8c-44fa-8651-e66ec393a139" />

## Screenshot

![The middle of a battle. The computer hit the destroyer, and position 1 holds a damaged enemy ship.](docs/screenshots/battle.png)

*The middle of a battle. The computer hit the destroyer, and position 1 holds a damaged enemy ship.*

## The game

You and the computer each hide three ships in five cells. On your turn you can:

- **Attack.** Every hit turns the ship's qubit a third of the way from 0 to 1. The chance of measuring 1 is the damage, so the damage is about 25%, then 75%, then 100%.
- **Scan without touching.** You learn if a ship is there, and the ship does not notice.

### How the scan works

The scan is the [Elitzur-Vaidman bomb tester](https://en.wikipedia.org/wiki/Elitzur%E2%80%93Vaidman_bomb_tester), a real quantum experiment.

1. A photon starts at "stay away" and is turned toward "visit the cell" in 12 small steps.
2. In an empty cell nothing looks at the photon. The small turns add up and it ends at "visit".
3. A ship checks for the photon after every step. Each check almost always finds nothing, and that puts the photon back to "stay away".
4. So if the photon ends at "stay away", a ship must be there, even though it was never touched.

| Steps | Chance to find a ship without touching it |
| --- | --- |
| 2 | 25% |
| 6 | 66% |
| 12, used in the game | 81% |

An empty cell is never reported as a ship. The tests compare 4,000 simulated scans with these numbers.

## The computer player

The server also has a classic 10 by 10 game with its own web routes. There the computer counts every way your ships could still lie, puts those counts into a quantum state, and measures one target.

| Player | Average shots to sink all five ships, 200 games |
| --- | --- |
| Random guesses | 95.3 |
| First version | 67.3 |
| This version | **46.8** |

The smart part is the counting, which is normal code. The quantum circuit makes the random choice, so the moves are hard to predict.

## Run it

You need Python 3.11 or newer and Node.js 20 or newer.

```bash
git clone https://github.com/IShauryaI/quantum-battleship-ibm.git
cd quantum-battleship-ibm
bash backend/run.sh
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Test it

```bash
cd backend
python -m pytest
```

## Folders

| File | What it does |
| --- | --- |
| `backend/quantum_battleship_core.py` | The five-cell game, the damage circuit and the scan |
| `backend/quantum_ai.py` | Quantum random numbers and the computer player |
| `backend/app.py`, `backend/app_quantum.py` | Web routes for both games |
| `frontend` | React and TypeScript website |

## Limits

- Circuits run on the Qiskit Aer simulator, not on a real quantum computer.
- In the five-cell game the computer attacks a random cell.
- Games are kept in memory and are lost when the server stops.

## Team

Ali, Daniel, Shaurya and Mujtaba
