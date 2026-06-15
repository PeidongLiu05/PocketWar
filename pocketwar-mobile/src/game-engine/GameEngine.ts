import type { GameState, Piece, Position, Action, ActionLog, Player } from '../types/game';

export class GameEngine {
  private state: GameState;
  private moveHistory: ActionLog[] = [];
  private gameMode: 'human_vs_human' | 'human_vs_ai' = 'human_vs_human';
  
  private static readonly BOARD_SIZE = 6;
  
  constructor() {
    this.state = this.createInitialState();
  }
  
  private createInitialState(): GameState {
    const mountains = this.generateMountains();
    const pieces = this.initializePieces(mountains);
    return {
      gameId: crypto.randomUUID(),
      currentTurn: 'PLAYER_A',
      pieces,
      isGameOver: false,
      winner: null,
      mountains
    };
  }
  
  private generateMountains(): Position[] {
    return [
      { x: 1, y: 2 },
      { x: 2, y: 3 },
      { x: 4, y: 1 },
      { x: 3, y: 4 }
    ];
  }

  private initializePieces(mountains: Position[]): Piece[] {
    const pieces: Piece[] = [
      { id: 'A1', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 0, y: 0 } },
      { id: 'A2', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 2, y: 0 } },
      { id: 'A3', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 4, y: 0 } },
      { id: 'B1', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 1, y: 5 } },
      { id: 'B2', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 3, y: 5 } },
      { id: 'B3', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 5, y: 5 } }
    ];
    for (const piece of pieces) {
      const onMountain = mountains.some(m => m.x === piece.pos.x && m.y === piece.pos.y);
      if (onMountain) {
        piece.mountStunTurns = 3;
      }
    }
    return pieces;
  }
  
  init(mode: 'human_vs_human' | 'human_vs_ai'): void {
    this.gameMode = mode;
    this.state = this.createInitialState();
    this.moveHistory = [];
  }
  
  getState(): GameState {
    return { ...this.state, pieces: [...this.state.pieces.map(p => ({ ...p, pos: { ...p.pos } }))] };
  }
  
  getHistory(): ActionLog[] {
    return [...this.moveHistory];
  }
  
  getGameMode(): 'human_vs_human' | 'human_vs_ai' {
    return this.gameMode;
  }
  
  executeAction(action: Action): GameState {
    if (this.state.isGameOver) {
      throw new Error('Game is already over');
    }
    
    switch (action.type) {
      case 'MOVE':
        return this.processMove(action);
      case 'ATTACK':
        return this.processAttack(action);
      case 'END_TURN':
        return this.processEndTurn();
      default:
        throw new Error('Unknown action type');
    }
  }
  
  private processMove(action: Action): GameState {
    if (!action.pieceId || action.toX === undefined || action.toY === undefined) {
      throw new Error('Invalid move action');
    }
    
    const piece = this.findPieceById(action.pieceId);
    if (!piece) {
      throw new Error('Piece not found');
    }
    
    if (piece.owner !== this.state.currentTurn) {
      throw new Error('Not your piece');
    }
    
    if (piece.actionType != null) {
      throw new Error('Piece has already acted this turn');
    }
    
    const targetPos: Position = { x: action.toX, y: action.toY };
    
    if (!this.isValidMove(piece, targetPos)) {
      throw new Error('Invalid move');
    }
    
    const piecesAtTarget = this.state.pieces.filter(p => p.pos.x === targetPos.x && p.pos.y === targetPos.y);
    for (const p of piecesAtTarget) {
      if (p.owner !== piece.owner) {
        throw new Error('Use ATTACK to capture enemy piece');
      }
    }
    if (piecesAtTarget.length >= 3) {
      throw new Error('Stack limit reached');
    }
    
    const oldPos = { ...piece.pos };
    piece.pos = { ...targetPos };
    piece.hasMoved = true;
    piece.actionType = 'MOVE';

    // If the target is a mountain, the piece skips one turn
    const onMountain = this.state.mountains?.some(m => m.x === targetPos.x && m.y === targetPos.y);
    if (onMountain) {
      piece.mountStunTurns = 3;
    }

    this.moveHistory.push({
      moveNumber: this.moveHistory.length + 1,
      actionType: 'MOVE',
      pieceId: piece.id,
      fromX: oldPos.x,
      fromY: oldPos.y,
      toX: targetPos.x,
      toY: targetPos.y
    });
    
    return this.checkGameOverAndSwitchTurn();
  }
  
  private processAttack(action: Action): GameState {
    if (!action.pieceId || action.toX === undefined || action.toY === undefined) {
      throw new Error('Invalid attack action');
    }
    
    const attacker = this.findPieceById(action.pieceId);
    if (!attacker) {
      throw new Error('Piece not found');
    }
    
    if (attacker.owner !== this.state.currentTurn) {
      throw new Error('Not your piece');
    }
    
    if (attacker.actionType != null) {
      throw new Error('Piece has already acted this turn');
    }
    
    const targetPos: Position = { x: action.toX, y: action.toY };
    
    if (!this.isValidAttack(attacker, targetPos)) {
      throw new Error('Invalid attack');
    }
    
    const target = this.findPieceAt(targetPos);
    const oldPos = { ...attacker.pos };
    
    this.state.pieces = this.state.pieces.filter(p => p.id !== target?.id);
    attacker.hasMoved = true;
    attacker.actionType = 'ATTACK';
    
    this.moveHistory.push({
      moveNumber: this.moveHistory.length + 1,
      actionType: 'ATTACK',
      pieceId: attacker.id,
      fromX: oldPos.x,
      fromY: oldPos.y,
      toX: targetPos.x,
      toY: targetPos.y
    });
    
    return this.checkGameOverAndSwitchTurn();
  }
  
  private processEndTurn(): GameState {
    this.moveHistory.push({
      moveNumber: this.moveHistory.length + 1,
      actionType: 'END_TURN'
    });
    
    return this.switchTurn();
  }
  
  private checkGameOverAndSwitchTurn(): GameState {
    if (this.isGameOver()) {
      this.state.isGameOver = true;
      this.state.winner = this.state.currentTurn;
      return this.getState();
    }
    
    if (this.hasLegalActions()) {
      return this.getState();
    }
    
    return this.switchTurn();
  }
  
  private switchTurn(): GameState {
    this.state.currentTurn = this.state.currentTurn === 'PLAYER_A' ? 'PLAYER_B' : 'PLAYER_A';
    
    // Decrement mount stun counters
    for (const piece of this.state.pieces) {
      if ((piece.mountStunTurns ?? 0) > 0) {
        piece.mountStunTurns = (piece.mountStunTurns ?? 0) - 1;
      }
    }

    // Reset action flags for all pieces of the new current player
    for (const piece of this.state.pieces) {
      if (piece.owner === this.state.currentTurn) {
        piece.hasMoved = false;
        piece.actionType = undefined;
      }
    }
    
    // AI turn
    if (this.gameMode === 'human_vs_ai' && this.state.currentTurn === 'PLAYER_B') {
      return this.executeAIAction();
    }
    
    return this.getState();
  }
  
  private executeAIAction(): GameState {
    const legalActions = this.getLegalActions();
    if (legalActions.length === 0) {
      return this.switchTurn();
    }
    
    const randomIndex = Math.floor(Math.random() * legalActions.length);
    const selectedAction = legalActions[randomIndex];
    
    return this.executeAction(selectedAction);
  }
  
  isValidMove(piece: Piece, targetPos: Position): boolean {
    // Mount stun — cannot move
    if ((piece.mountStunTurns ?? 0) > 0) {
      return false;
    }

    // Check bounds
    if (targetPos.x < 0 || targetPos.x >= GameEngine.BOARD_SIZE ||
        targetPos.y < 0 || targetPos.y >= GameEngine.BOARD_SIZE) {
      return false;
    }
    
    // Check distance (must be adjacent)
    const distance = Math.abs(piece.pos.x - targetPos.x) + Math.abs(piece.pos.y - targetPos.y);
    if (distance !== 1) {
      return false;
    }
    
    // Check stacking: no enemies, max 3 friendlies
    const piecesAtTarget = this.state.pieces.filter(p => p.pos.x === targetPos.x && p.pos.y === targetPos.y);
    for (const p of piecesAtTarget) {
      if (p.owner !== piece.owner) return false;
    }
    if (piecesAtTarget.length >= 3) return false;
    
    return true;
  }
  
  isValidAttack(attacker: Piece, targetPos: Position): boolean {
    // Check bounds
    if (targetPos.x < 0 || targetPos.x >= GameEngine.BOARD_SIZE ||
        targetPos.y < 0 || targetPos.y >= GameEngine.BOARD_SIZE) {
      return false;
    }
    
    // Check distance (must be adjacent)
    const distance = Math.abs(attacker.pos.x - targetPos.x) + Math.abs(attacker.pos.y - targetPos.y);
    if (distance !== 1) {
      return false;
    }
    
    // Check target exists and is enemy
    const target = this.findPieceAt(targetPos);
    if (!target || target.owner === attacker.owner) {
      return false;
    }
    
    return true;
  }
  
  isGameOver(): boolean {
    const aHasPieces = this.state.pieces.some(p => p.owner === 'PLAYER_A');
    const bHasPieces = this.state.pieces.some(p => p.owner === 'PLAYER_B');
    
    return !aHasPieces || !bHasPieces;
  }
  
  private hasLegalActions(): boolean {
    for (const piece of this.state.pieces) {
      if (piece.owner !== this.state.currentTurn) continue;
      if (piece.actionType != null) continue;
      const directions = [[-1, 0], [1, 0], [0, -1], [0, 1]];
      for (const [dx, dy] of directions) {
        const newPos: Position = { x: piece.pos.x + dx, y: piece.pos.y + dy };
        if (this.isValidMove(piece, newPos) || this.isValidAttack(piece, newPos)) {
          return true;
        }
      }
    }
    return false;
  }
  
  getLegalActions(): Action[] {
    const actions: Action[] = [];
    
    for (const piece of this.state.pieces) {
      if (piece.owner !== this.state.currentTurn) continue;
      if (piece.actionType != null) continue;
      const directions = [[-1, 0], [1, 0], [0, -1], [0, 1]];
      
      for (const [dx, dy] of directions) {
        const newPos: Position = { x: piece.pos.x + dx, y: piece.pos.y + dy };
        
        if (this.isValidMove(piece, newPos)) {
          const existingPiece = this.findPieceAt(newPos);
          if (!existingPiece) {
            actions.push({
              type: 'MOVE',
              pieceId: piece.id,
              toX: newPos.x,
              toY: newPos.y
            });
          }
        }
        
        if (this.isValidAttack(piece, newPos)) {
          actions.push({
            type: 'ATTACK',
            pieceId: piece.id,
            toX: newPos.x,
            toY: newPos.y
          });
        }
      }
    }
    
    actions.push({ type: 'END_TURN' });
    return actions;
  }
  
  private findPieceById(pieceId: string): Piece | undefined {
    return this.state.pieces.find(p => p.id === pieceId);
  }
  
  private findPieceAt(pos: Position): Piece | undefined {
    return this.state.pieces.find(p => p.pos.x === pos.x && p.pos.y === pos.y);
  }
}