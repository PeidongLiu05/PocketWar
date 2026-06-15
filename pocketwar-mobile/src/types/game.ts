export type Player = 'PLAYER_A' | 'PLAYER_B';

export type PieceType = 'ARMY' | 'DIVISION' | 'TANK_BRIGADE' | 'ARTILLERY_REGIMENT';

export type ActionType = 'MOVE' | 'ATTACK' | 'END_TURN';

export interface Position {
  x: number;
  y: number;
}

export interface Piece {
  id: string;
  owner: Player;
  type: PieceType;
  pos: Position;
  hasMoved?: boolean;
  actionType?: string;
  mountStunTurns?: number;
}

export interface GameState {
  gameId: string;
  currentTurn: Player;
  pieces: Piece[];
  isGameOver: boolean;
  winner: Player | null;
  towns?: Position[];
  mountains?: Position[];
  lastTurnAttacks?: AttackRecord[];
}

export interface AttackRecord {
  from: Position;
  to: Position;
  attackerId: string;
  targetIds: string[];
}

export interface Action {
  type: ActionType;
  pieceId?: string;
  toX?: number;
  toY?: number;
}

export interface ActionLog {
  moveNumber: number;
  actionType: ActionType;
  pieceId?: string;
  fromX?: number;
  fromY?: number;
  toX?: number;
  toY?: number;
}

export interface SavedGame {
  id: string;
  saveName: string;
  mode: 'human_vs_human' | 'human_vs_ai';
  winner: Player | null;
  moves: ActionLog[];
  createdAt: number;
}