export type Player = 'PLAYER_A' | 'PLAYER_B';

export type PieceType = 'ARMY' | 'DIVISION' | 'DIVISION_HQ' | 'ARMY_HQ' | 'PLAYER_HQ' | 'TANK_BRIGADE' | 'ARTILLERY_REGIMENT';

export type ActionType = 'MOVE' | 'ATTACK' | 'END_TURN';

export interface Position {
  x: number;
  y: number;
}

export interface Piece {
  id: string;
  owner: 'PLAYER_A' | 'PLAYER_B';
  type: PieceType;
  pos: Position;
  hasMoved?: boolean;
  actionType?: string;
  parentPieceId?: string;
  hp: number;
  maxHp: number;
  atk: number;
  def: number;
  isHeadquarters?: boolean;
  attackRange?: number;
  moveRange?: number;
  mountStunTurns?: number;
}

export interface AttackRecord {
  from: Position;
  to: Position;
  attackerId: string;
  targetIds: string[];
}

export interface GameState {
  gameId: string;
  currentTurn: Player;
  pieces: Piece[];
  destroyedHeadquarters?: string[];
  towns: Position[];
  mountains: Position[];
  lastTurnAttacks: AttackRecord[];
  gameOver: boolean;
  winner: Player | null;
}

export interface ActionRequest {
  actionType: ActionType;
  pieceId?: string;
  toX?: number;
  toY?: number;
}

export interface ActionResult {
  newState: GameState;
  legalActions: string[];
}

export interface CreateGameRequest {
  mode: 'human_vs_human' | 'human_vs_ai';
}

export interface SaveGameRequest {
  saveName: string;
}

export interface ActionLog {
  turnNumber: number;
  moveNumber: number;
  actionType: ActionType;
  pieceId?: string;
  owner?: string;
  fromX?: number;
  fromY?: number;
  toX?: number;
  toY?: number;
  hp?: number;
  atk?: number;
  def?: number;
  alive?: boolean;
}

export interface TurnSnapshot {
  turnNumber: number;
  player: string;
  pieceId: string;
  pieceType: PieceType;
  posX: number;
  posY: number;
  hp: number;
  maxHp: number;
  atk: number;
  defense: number;
  alive: boolean;
}

export interface TurnData {
  turnNumber: number;
  player: string;
  actions: ActionLog[];
  snapshots: TurnSnapshot[];
}

export interface GameRecord {
  id: string;
  saveName: string;
  mode: string;
  winner: string | null;
  createdAt: string;
}