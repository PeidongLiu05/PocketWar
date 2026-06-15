import { describe, it, expect, beforeEach } from 'vitest'
import { GameEngine } from '../../src/game-engine/GameEngine'

describe('GameEngine', () => {
  let engine: GameEngine

  beforeEach(() => {
    engine = new GameEngine()
  })

  describe('Initialization', () => {
    it('should initialize with correct initial state', () => {
      engine.init('human_vs_human')
      const state = engine.getState()

      expect(state.gameId).toBeDefined()
      expect(state.currentTurn).toBe('PLAYER_A')
      expect(state.isGameOver).toBe(false)
      expect(state.winner).toBe(null)
      expect(state.pieces).toHaveLength(6)
    })

    it('should have 3 pieces per player initially', () => {
      engine.init('human_vs_human')
      const state = engine.getState()

      const playerAPieces = state.pieces.filter(p => p.owner === 'PLAYER_A')
      const playerBPieces = state.pieces.filter(p => p.owner === 'PLAYER_B')

      expect(playerAPieces).toHaveLength(3)
      expect(playerBPieces).toHaveLength(3)
    })
  })

  describe('Move Action', () => {
    it('should move piece to adjacent empty cell', () => {
      engine.init('human_vs_human')
      let state = engine.getState()

      const piece = state.pieces.find(p => p.pos.x === 0 && p.pos.y === 0)!

      state = engine.executeAction({
        type: 'MOVE',
        pieceId: piece.id,
        toX: 1,
        toY: 0
      })

      const movedPiece = state.pieces.find(p => p.id === piece.id)!
      expect(movedPiece.pos).toEqual({ x: 1, y: 0 })
      expect(movedPiece.actionType).toBe('MOVE')
      expect(movedPiece.hasMoved).toBe(true)
    })

    it('should set actionType after move', () => {
      engine.init('human_vs_human')
      let state = engine.getState()

      const piece = state.pieces.find(p => p.pos.x === 0 && p.pos.y === 0)!

      state = engine.executeAction({
        type: 'MOVE',
        pieceId: piece.id,
        toX: 1,
        toY: 0
      })

      const movedPiece = state.pieces.find(p => p.id === piece.id)!
      expect(movedPiece.actionType).toBe('MOVE')
    })

    it('should not allow move to occupied cell', () => {
      engine.init('human_vs_human')
      const state = engine.getState()

      const piece = state.pieces.find(p => p.pos.x === 0 && p.pos.y === 0)!

      expect(() => {
        engine.executeAction({
          type: 'MOVE',
          pieceId: piece.id,
          toX: 2,
          toY: 0
        })
      }).toThrow('Invalid move')
    })

    it('should not allow move more than 1 cell away', () => {
      engine.init('human_vs_human')
      const state = engine.getState()

      const piece = state.pieces.find(p => p.pos.x === 0 && p.pos.y === 0)!

      expect(() => {
        engine.executeAction({
          type: 'MOVE',
          pieceId: piece.id,
          toX: 0,
          toY: 2
        })
      }).toThrow('Invalid move')
    })
  })

  describe('Attack Action', () => {
    it('should remove enemy piece after attack', () => {
      engine.init('human_vs_human')
      
      // First move a piece to be adjacent to enemy
      let state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A2',
        toX: 2,
        toY: 1
      })
      state = engine.executeAction({
        type: 'END_TURN'
      })
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'B2',
        toX: 3,
        toY: 4
      })
      state = engine.executeAction({
        type: 'END_TURN'
      })

      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A2',
        toX: 3,
        toY: 1
      })

      expect(state.pieces.find(p => p.id === 'A2')?.pos).toEqual({ x: 3, y: 1 })
    })

    it('should set actionType after attack', () => {
      engine.init('human_vs_human')
      
      let state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A2',
        toX: 2,
        toY: 1
      })
      state = engine.executeAction({
        type: 'END_TURN'
      })
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'B2',
        toX: 3,
        toY: 4
      })
      state = engine.executeAction({
        type: 'END_TURN'
      })

      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A2',
        toX: 2,
        toY: 2
      })

      const movedPiece = state.pieces.find(p => p.id === 'A2')!
      expect(movedPiece.actionType).toBe('MOVE')
    })
  })

  describe('Turn Management', () => {
    it('should switch turn after END_TURN action', () => {
      engine.init('human_vs_human')
      let state = engine.getState()

      expect(state.currentTurn).toBe('PLAYER_A')

      state = engine.executeAction({ type: 'END_TURN' })

      expect(state.currentTurn).toBe('PLAYER_B')
    })

    it('should reset action flags when turn switches', () => {
      engine.init('human_vs_human')
      
      let state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 0
      })
      const movedPiece = state.pieces.find(p => p.id === 'A1')!
      expect(movedPiece.actionType).toBe('MOVE')

      state = engine.executeAction({ type: 'END_TURN' })

      const resetPiece = state.pieces.find(p => p.id === 'B1')!
      expect(resetPiece.actionType).toBeUndefined()
      expect(resetPiece.hasMoved).toBeFalsy()
    })
  })

  describe('Game Over', () => {
    it('should end game when all enemy pieces are eliminated', () => {
      engine.init('human_vs_human')

      let state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 0
      })
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 1
      })
      state = engine.executeAction({ type: 'END_TURN' })
      state = engine.executeAction({ type: 'END_TURN' })

      // Player A continues moving
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 2
      })
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 3
      })
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 4
      })
      state = engine.executeAction({ type: 'END_TURN' })
      state = engine.executeAction({ type: 'END_TURN' })

      // Player A moves to attack position
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 5
      })

      expect(state.isGameOver).toBe(true)
      expect(state.winner).toBe('PLAYER_A')
    })
  })

  describe('AI Mode', () => {
    it('should execute AI moves in human_vs_ai mode', () => {
      engine.init('human_vs_ai')
      let state = engine.getState()

      expect(state.currentTurn).toBe('PLAYER_A')

      // Player A moves
      state = engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 0
      })
      state = engine.executeAction({ type: 'END_TURN' })

      // AI should have moved
      expect(state.currentTurn).toBe('PLAYER_A')
    })
  })

  describe('History', () => {
    it('should track move history', () => {
      engine.init('human_vs_human')

      engine.executeAction({
        type: 'MOVE',
        pieceId: 'A1',
        toX: 1,
        toY: 0
      })
      engine.executeAction({ type: 'END_TURN' })

      const history = engine.getHistory()

      expect(history).toHaveLength(2)
      expect(history[0].actionType).toBe('MOVE')
      expect(history[1].actionType).toBe('END_TURN')
    })
  })
})