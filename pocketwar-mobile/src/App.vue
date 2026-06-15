<script setup lang="ts">import { ref, reactive, computed } from 'vue';
import type { GameState, Piece, ActionLog, SavedGame } from './types/game';
import { GameEngine } from './game-engine/GameEngine';
import { storage } from './game-engine/storage';
import Chessboard from './components/Chessboard.vue';
import StatusBar from './components/StatusBar.vue';
import ModeSelector from './components/ModeSelector.vue';
import SaveModal from './components/SaveModal.vue';
import HistoryPanel from './components/HistoryPanel.vue';
const gameEngine = new GameEngine();
const gameState = reactive<GameState>({
  gameId: '',
  currentTurn: 'PLAYER_A',
  pieces: [],
  isGameOver: false,
  winner: null
});
const selectedPiece = ref<Piece | null>(null);
const showHistory = ref(false);
const history = ref<SavedGame[]>([]);
const gameMode = ref<'human_vs_human' | 'human_vs_ai'>('human_vs_human');
const toast = ref<{
 message: string;
 type: 'success' | 'error';
} | null>(null);
const showSaveModal = ref(false);
const isReplayMode = ref(false);
const replayMoves = ref<ActionLog[]>([]);
const replayIndex = ref(0);
const replayState = reactive<GameState>({
  gameId: '',
  currentTurn: 'PLAYER_A',
  pieces: [],
  isGameOver: false,
  winner: null
});
const validMoves = computed(() => {
 if (!selectedPiece.value || !gameState.gameId)
 return [];
 const moves: {
 x: number;
 y: number;
 }[] = [];
 const dx = [-1, 1, 0, 0];
 const dy = [0, 0, -1, 1];
 for (let i = 0; i < 4; i++) {
 const newX = selectedPiece.value.pos.x + dx[i];
 const newY = selectedPiece.value.pos.y + dy[i];
 if (isValidPosition(newX, newY) && isValidMove(newX, newY)) {
 moves.push({ x: newX, y: newY });
 }
 }
 return moves;
});
const validAttacks = computed(() => {
 if (!selectedPiece.value || !gameState.gameId)
 return [];
 const attacks: {
 x: number;
 y: number;
 }[] = [];
 const dx = [-1, 1, 0, 0];
 const dy = [0, 0, -1, 1];
 for (let i = 0; i < 4; i++) {
 const newX = selectedPiece.value.pos.x + dx[i];
 const newY = selectedPiece.value.pos.y + dy[i];
 if (isValidAttack(newX, newY)) {
 attacks.push({ x: newX, y: newY });
 }
 }
 return attacks;
});
function isValidPosition(x: number, y: number): boolean {
 return x >= 0 && x < 6 && y >= 0 && y < 6;
}
function isValidMove(x: number, y: number): boolean {
 if (!selectedPiece.value)
 return false;
 if ((selectedPiece.value.mountStunTurns ?? 0) > 0) return false;
 const piecesAtTarget = gameState.pieces.filter(p => p.pos.x === x && p.pos.y === y);
 for (const p of piecesAtTarget) {
   if (p.owner !== selectedPiece.value.owner) return false;
 }
 return piecesAtTarget.length < 3;
}
function isValidAttack(x: number, y: number): boolean {
 if (!selectedPiece.value)
 return false;
 return gameState.pieces.some(p => p.pos.x === x && p.pos.y === y && p.owner !== selectedPiece.value.owner);
}
function createNewGame() {
 gameEngine.init(gameMode.value);
 const state = gameEngine.getState();
 Object.assign(gameState, state);
 selectedPiece.value = null;
 isReplayMode.value = false;
 showToast('游戏创建成功！', 'success');
}
function handlePieceClick(piece: Piece) {
 if (gameState.isGameOver || isReplayMode.value)
 return;
 if (piece.owner !== gameState.currentTurn) {
 showToast('不是你的棋子！', 'error');
 return;
 }
 if (selectedPiece.value?.id === piece.id) {
 selectedPiece.value = null;
 }
 else {
 selectedPiece.value = piece;
 }
}
function handleCellClick(x: number, y: number) {
 if (!selectedPiece.value || gameState.isGameOver || isReplayMode.value)
 return;
 const isValidMoveTarget = validMoves.value.some(m => m.x === x && m.y === y);
 const isValidAttackTarget = validAttacks.value.some(a => a.x === x && a.y === y);
 if (isValidMoveTarget) {
 executeMove(x, y);
 }
 else if (isValidAttackTarget) {
 executeAttack(x, y);
 }
 else {
 showToast('无效的移动！', 'error');
 }
}
function executeMove(toX: number, toY: number) {
 try {
 const result = gameEngine.executeAction({
 type: 'MOVE',
 pieceId: selectedPiece.value?.id,
 toX,
 toY
 });
 Object.assign(gameState, result);
 selectedPiece.value = null;
 }
 catch (error: any) {
 showToast(error.message || '移动失败', 'error');
 }
}
function executeAttack(toX: number, toY: number) {
 try {
 const result = gameEngine.executeAction({
 type: 'ATTACK',
 pieceId: selectedPiece.value?.id,
 toX,
 toY
 });
 Object.assign(gameState, result);
 selectedPiece.value = null;
 }
 catch (error: any) {
 showToast(error.message || '攻击失败', 'error');
 }
}
function endTurn() {
 if (gameState.isGameOver || isReplayMode.value)
 return;
 try {
 const result = gameEngine.executeAction({ type: 'END_TURN' });
 Object.assign(gameState, result);
 selectedPiece.value = null;
 }
 catch (error: any) {
 showToast(error.message || '结束回合失败', 'error');
 }
}
function openSaveModal() {
 showSaveModal.value = true;
}
function saveGame(saveName: string) {
 try {
 storage.saveGame({
 id: gameState.gameId,
 saveName,
 mode: gameMode.value,
 winner: gameState.winner,
 moves: gameEngine.getHistory()
 });
 showSaveModal.value = false;
 showToast('游戏保存成功！', 'success');
 }
 catch (error) {
 showToast('保存失败', 'error');
 }
}
function loadHistory() {
 history.value = storage.getAllGames();
}
function selectHistoryGame(gameId: string) {
 const savedGame = storage.getGameById(gameId);
 if (!savedGame) {
 showToast('对局不存在', 'error');
 return;
 }
  replayMoves.value = savedGame.moves;
  replayIndex.value = 0;
  replayState.gameId = gameId;
  replayState.currentTurn = 'PLAYER_A';
  replayState.pieces = initializePieces();
  replayState.isGameOver = false;
  replayState.winner = null;
 isReplayMode.value = true;
 showHistory.value = false;
}
function initializePieces(): Piece[] {
  return [
  { id: 'A1', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 0, y: 0 } },
  { id: 'A2', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 2, y: 0 } },
  { id: 'A3', owner: 'PLAYER_A', type: 'DIVISION', pos: { x: 4, y: 0 } },
  { id: 'B1', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 1, y: 5 } },
  { id: 'B2', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 3, y: 5 } },
  { id: 'B3', owner: 'PLAYER_B', type: 'DIVISION', pos: { x: 5, y: 5 } }
  ];
}
function replayNext() {
 if (replayIndex.value >= replayMoves.value.length)
 return;
 const move = replayMoves.value[replayIndex.value];
 applyMove(move);
 replayIndex.value++;
}
function replayPrev() {
 if (replayIndex.value <= 0)
 return;
  replayIndex.value--;
  replayState.currentTurn = 'PLAYER_A';
  replayState.pieces = initializePieces();
  replayState.isGameOver = false;
  replayState.winner = null;
 for (let i = 0; i < replayIndex.value; i++) {
 applyMove(replayMoves.value[i]);
 }
}
function applyMove(move: ActionLog) {
  if (move.actionType === 'MOVE' && move.pieceId && move.toX !== undefined && move.toY !== undefined) {
  const piece = replayState.pieces.find(p => p.id === move.pieceId);
  if (piece) {
  piece.pos = { x: move.toX, y: move.toY };
  }
  }
  else if (move.actionType === 'ATTACK' && move.pieceId && move.toX !== undefined && move.toY !== undefined) {
  replayState.pieces = replayState.pieces.filter(p => !(p.pos.x === move.toX && p.pos.y === move.toY));
  }
  else if (move.actionType === 'END_TURN') {
  replayState.currentTurn = replayState.currentTurn === 'PLAYER_A' ? 'PLAYER_B' : 'PLAYER_A';
  }
 const aHasPieces = replayState.pieces.some(p => p.owner === 'PLAYER_A');
 const bHasPieces = replayState.pieces.some(p => p.owner === 'PLAYER_B');
 if (!aHasPieces || !bHasPieces) {
 replayState.isGameOver = true;
 replayState.winner = aHasPieces ? 'PLAYER_A' : 'PLAYER_B';
 }
}
function exitReplay() {
 isReplayMode.value = false;
}
function showToast(message: string, type: 'success' | 'error') {
 toast.value = { message, type };
 setTimeout(() => {
 toast.value = null;
 }, 3000);
}
function handleModeChange(mode: 'human_vs_human' | 'human_vs_ai') {
 gameMode.value = mode;
}
</script>

<template>
  <div class="game-container">
    <header class="game-header">
      <h1 class="game-title">⚔️ PocketWar</h1>
      <p class="game-subtitle">纯策略兵棋推演</p>
    </header>
    
    <div v-if="!isReplayMode" class="mode-selector-wrapper">
      <ModeSelector 
        :current-mode="gameMode" 
        @mode-change="handleModeChange" 
      />
    </div>
    
    <StatusBar :game-state="isReplayMode ? replayState : gameState" />
    
    <div class="board-container">
      <Chessboard
        :game-state="isReplayMode ? replayState : gameState"
        :selected-piece="selectedPiece"
        :valid-moves="validMoves"
        :valid-attacks="validAttacks"
        @cell-click="handleCellClick"
        @piece-click="handlePieceClick"
      />
      
      <div v-if="!isReplayMode" class="game-controls">
        <button class="btn btn-secondary" @click="endTurn" :disabled="gameState.isGameOver">
          结束回合
        </button>
        <button class="btn btn-primary" @click="openSaveModal" :disabled="!gameState.gameId">
          保存对局
        </button>
        <button class="btn btn-danger" @click="createNewGame">
          新游戏
        </button>
      </div>
      
      <div v-if="isReplayMode" class="game-controls">
        <button class="btn btn-secondary" @click="replayPrev" :disabled="replayIndex === 0">
          ⬅️ 上一步
        </button>
        <button class="btn btn-primary" @click="replayNext" :disabled="replayIndex >= replayMoves.length">
          下一步 ➡️
        </button>
        <button class="btn btn-danger" @click="exitReplay">
          退出复盘
        </button>
      </div>
      
      <div v-if="!isReplayMode" class="game-controls">
        <button class="btn btn-secondary" @click="showHistory = true; loadHistory()">
          历史记录
        </button>
      </div>
      
      <HistoryPanel
        :history="history"
        :is-visible="showHistory"
        @close="showHistory = false"
        @select-game="selectHistoryGame"
      />
    </div>
    
    <div v-if="!gameState.gameId && !isReplayMode" style="margin-top: 16px;">
      <button class="btn btn-primary" @click="createNewGame">
        开始新游戏
      </button>
    </div>
    
    <div v-if="toast" class="toast" :class="toast.type">
      {{ toast.message }}
    </div>
    
    <SaveModal
      :is-visible="showSaveModal"
      @close="showSaveModal = false"
      @save="saveGame"
    />
  </div>
</template>