const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:5001/api/quantum';

export interface BombResult {
  player: number;
  bomb_position: number;
  hit_ship: boolean;
  quantum_measurements: { probabilities: number[]; total_shots: number };
  damage_results: { updated_damage: number[]; destroyed_ships: number[] };
  game_over: boolean;
  winner: number | null;
  round: number;
}

export type ScanAnswer = 'ship' | 'empty' | 'touched';

export interface ScanResult {
  player: number;
  scan_position: number;
  result: ScanAnswer;
  success_chance: number;
}

const post = async <T>(path: string, body: object = {}): Promise<T> => {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.message);
  return data;
};

export const quantumApi = {
  createGame: () => post<{ game_id: string }>('/game/new'),
  setShips: (game: string, player: number, positions: number[]) => post(`/game/${game}/set-ships`, { player, positions }),
  hideOpponentShips: (game: string) => post(`/game/${game}/auto-setup`),
  bomb: (game: string, player: number, position: number) => post<BombResult>(`/game/${game}/bomb`, { player, position }),
  scan: (game: string, player: number, position: number) => post<ScanResult>(`/game/${game}/scan`, { player, position }),
};
