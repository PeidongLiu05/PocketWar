<script setup lang="ts">import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue';
import type { GameState, Piece, ActionLog, GameRecord, TurnData, TurnSnapshot, PieceType } from './types/game';
import { api } from './services/api';
import Chessboard from './components/Chessboard.vue';
import GameSidebar from './components/GameSidebar.vue';
import HistoryPanel from './components/HistoryPanel.vue';
import HomePage from './components/HomePage.vue';
import HistoryList from './components/HistoryList.vue';

const currentPage = ref<'home' | 'game' | 'history'>('home');
const gameState = reactive<GameState>({
  gameId: '',
  currentTurn: 'PLAYER_A',
  pieces: [],
  destroyedHeadquarters: [],
  towns: [],
  mountains: [],
  lastTurnAttacks: [],
  gameOver: false,
  winner: null
});
const selectedPiece = ref<Piece | null>(null);
const hoveredPiece = ref<Piece | null>(null);
const showHistory = ref(false);
const history = ref<GameRecord[]>([]);
const gameMode = ref<'human_vs_human' | 'human_vs_ai'>('human_vs_human');
const toast = ref<{
  message: string;
  type: 'success' | 'error';
} | null>(null);
const isReplayMode = ref(false);
const turnsData = ref<TurnData[]>([]);
const currentTurnIndex = ref(-1);
const currentTurnActions = ref<ActionLog[]>([]);
const initialReplayPieces = ref<Piece[]>([]);
const panelSide = computed(() => {
  if (!hoveredPiece.value) return 'right';
  return hoveredPiece.value.pos.x <= 12 ? 'right' : 'left';
});
const replayState = reactive<GameState>({
  gameId: '',
  currentTurn: 'PLAYER_A',
  pieces: [],
  towns: [],
  mountains: [],
  lastTurnAttacks: [],
  gameOver: false,
  winner: null
});
const validMoves = computed(() => {
  const piece = selectedPiece.value;
  if (!piece || !gameState.gameId || piece.actionType != null || piece.owner !== gameState.currentTurn)
    return [];
  const moveRange = piece.moveRange || 1;
  const moves: { x: number; y: number }[] = [];
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 26; x++) {
      if (x === piece.pos.x && y === piece.pos.y) continue;
      if (hexDistance(piece.pos, { x, y }) <= moveRange && isValidMove(x, y)) {
        moves.push({ x, y });
      }
    }
  }
  return moves;
});

const pieceTypeName: Record<string, string> = {
  DIVISION: '步兵师',
  TANK_BRIGADE: '坦克旅',
  ARTILLERY_REGIMENT: '炮兵团',
  DIVISION_HQ: '师部',
  ARMY_HQ: '军部',
  PLAYER_HQ: '总部',
};

function getCurrentBoard(): GameState {
  return isReplayMode.value ? replayState : gameState;
}

function isOnTown(piece: Piece): boolean {
  const board = getCurrentBoard();
  return board.towns?.some(t => t.x === piece.pos.x && t.y === piece.pos.y) ?? false;
}

function isOnMountain(piece: Piece): boolean {
  const board = getCurrentBoard();
  return board.mountains?.some(m => m.x === piece.pos.x && m.y === piece.pos.y) ?? false;
}

function getTerrainMultiplier(piece: Piece): number {
  let mult = 1;
  if (isOnTown(piece)) mult *= 1.6;
  if (isOnMountain(piece)) mult *= 1.3;
  return mult;
}

function getEffectiveAtk(piece: Piece): number {
  let mult = 1;
  const board = getCurrentBoard();
  if (board.destroyedHeadquarters?.includes(piece.parentPieceId)) mult *= 0.6;
  const playerHQ = piece.owner === 'PLAYER_A' ? 'A-总部' : 'B-总部';
  if (board.destroyedHeadquarters?.includes(playerHQ)) mult *= 0.6;
  mult *= getTerrainMultiplier(piece);
  return Math.round(piece.atk * mult);
}

function getEffectiveDef(piece: Piece): number {
  let mult = 1;
  const board = getCurrentBoard();
  if (board.destroyedHeadquarters?.includes(piece.parentPieceId)) mult *= 0.6;
  const playerHQ = piece.owner === 'PLAYER_A' ? 'A-总部' : 'B-总部';
  if (board.destroyedHeadquarters?.includes(playerHQ)) mult *= 0.6;
  mult *= getTerrainMultiplier(piece);
  return Math.round(piece.def * mult);
}

function hexDistance(a: { x: number, y: number }, b: { x: number, y: number }) {
  const ax = a.x - (a.y - (a.y & 1)) / 2, az = a.y, ay = -ax - az;
  const bx = b.x - (b.y - (b.y & 1)) / 2, bz = b.y, by = -bx - bz;
  return (Math.abs(ax - bx) + Math.abs(ay - by) + Math.abs(az - bz)) / 2;
}

function getArmyLabel(piece: Piece): string {
  if (piece.parentPieceId) {
    const parts = piece.parentPieceId.split('-');
    return parts[parts.length - 1];
  }
  return '总部';
}

const validAttacks = computed(() => {
  const piece = selectedPiece.value;
  if (!piece || !gameState.gameId || piece.actionType != null || piece.owner !== gameState.currentTurn)
    return [];
  const attacks: { x: number; y: number }[] = [];
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 26; x++) {
      if ((x === piece.pos.x && y === piece.pos.y)) continue;
      const dist = hexDistance(piece.pos, { x, y });
      if (dist <= (piece.attackRange || 1) && isValidAttack(x, y, piece)) {
        attacks.push({ x, y });
      }
    }
  }
  return attacks;
});

function isValidPosition(x: number, y: number): boolean {
 return x >= 0 && x < 26 && y >= 0 && y < 16;
}
function isValidMove(x: number, y: number): boolean {
 if (!selectedPiece.value)
 return false;
 if ((selectedPiece.value.mountStunTurns ?? 0) > 0) return false;
 const piecesAtTarget = gameState.pieces.filter(p => p.pos.x === x && p.pos.y === y);
 // Cannot move onto enemy
 for (const p of piecesAtTarget) {
   if (p.owner !== selectedPiece.value.owner) return false;
 }
 // Check stacking limit
 if (piecesAtTarget.length >= 3) return false;
 return true;
}
function isValidAttack(x: number, y: number, piece?: Piece): boolean {
 const attacker = piece || selectedPiece.value;
 if (!attacker)
 return false;
 const piecesAtTarget = gameState.pieces.filter(p => p.pos.x === x && p.pos.y === y);
 return piecesAtTarget.some(p => p.owner !== attacker.owner);
}

function persistSession() {
  try {
    localStorage.setItem('pocketwar_page', currentPage.value);
    localStorage.setItem('pocketwar_gameId', gameState.gameId);
    localStorage.setItem('pocketwar_gameMode', gameMode.value);
  } catch {}
}

function clearSession() {
  try {
    localStorage.removeItem('pocketwar_page');
    localStorage.removeItem('pocketwar_gameId');
    localStorage.removeItem('pocketwar_gameMode');
    localStorage.removeItem('pocketwar_replayGameId');
    localStorage.removeItem('pocketwar_isReplay');
  } catch {}
}

watch(currentPage, (page) => {
  try {
    localStorage.setItem('pocketwar_page', page);
    if (page !== 'game') {
      localStorage.removeItem('pocketwar_gameId');
      localStorage.removeItem('pocketwar_gameMode');
      if (page !== 'history') {
        localStorage.removeItem('pocketwar_replayGameId');
        localStorage.removeItem('pocketwar_isReplay');
      }
    }
  } catch {}
});

async function createNewGame() {
 try {
 const state = await api.createGame(gameMode.value);
  Object.assign(gameState, state);
  selectedPiece.value = null;
  isReplayMode.value = false;
  persistSession();
  try {
    localStorage.removeItem('pocketwar_replayGameId');
    localStorage.removeItem('pocketwar_isReplay');
  } catch {}
  showToast('游戏创建成功！', 'success');
 } catch (error: any) {
 console.error('Create game failed:', error);
 showToast('创建游戏失败', 'error');
 }
}
async function handlePieceClick(piece: Piece) {
  if (gameState.gameOver || isReplayMode.value)
  return;

  // Attack: 已有选中棋子，点击敌方棋子
  if (selectedPiece.value && selectedPiece.value.id !== piece.id && piece.owner !== selectedPiece.value.owner) {
    const isValidAttackTarget = validAttacks.value.some(a => a.x === piece.pos.x && a.y === piece.pos.y);
    if (isValidAttackTarget) {
      await executeAttack(piece.pos.x, piece.pos.y);
      return;
    }
  }

  // Stack: 已有选中棋子，点击有友方棋子的格子 → 移动堆叠
  if (selectedPiece.value && selectedPiece.value.id !== piece.id && piece.owner === selectedPiece.value.owner) {
    const isValidMoveTarget = validMoves.value.some(m => m.x === piece.pos.x && m.y === piece.pos.y);
    if (isValidMoveTarget) {
      await executeMove(piece.pos.x, piece.pos.y);
      return;
    }
  }

  // Always allow info display for any piece
  const freshPiece = gameState.pieces.find(p => p.id === piece.id);
  if (!freshPiece) return;

  if (selectedPiece.value?.id === freshPiece.id) {
    selectedPiece.value = null;
  } else {
    selectedPiece.value = freshPiece;
  }
}
function handlePieceHover(piece: Piece | null) {
  if (piece) {
    const board = getCurrentBoard();
    const freshPiece = board.pieces.find(p => p.id === piece.id);
    hoveredPiece.value = freshPiece || null;
  } else {
    hoveredPiece.value = null;
  }
}
async function handleCellClick(x: number, y: number) {
  if (!selectedPiece.value || gameState.gameOver || isReplayMode.value)
  return;
  const isValidMoveTarget = validMoves.value.some(m => m.x === x && m.y === y);
  const isValidAttackTarget = validAttacks.value.some(a => a.x === x && a.y === y);
  if (isValidMoveTarget) {
  await executeMove(x, y);
  }
  else if (isValidAttackTarget) {
  await executeAttack(x, y);
  }
  else {
  showToast('无效的移动！', 'error');
  }
 }

async function executeMove(toX: number, toY: number) {
  try {
  const result = await api.executeAction(gameState.gameId, {
  actionType: 'MOVE',
  pieceId: selectedPiece.value?.id,
  toX,
  toY
  });
  Object.assign(gameState, result.newState);
  selectedPiece.value = null;
  }
  catch (error: any) {
  showToast(error.response?.data?.message || '移动失败', 'error');
  }
}
async function executeAttack(toX: number, toY: number) {
  try {
  const result = await api.executeAction(gameState.gameId, {
  actionType: 'ATTACK',
  pieceId: selectedPiece.value?.id,
  toX,
  toY
  });
  Object.assign(gameState, result.newState);
  selectedPiece.value = null;
  }
  catch (error: any) {
  showToast(error.response?.data?.message || '攻击失败', 'error');
  }
}
async function endTurn() {
 if (gameState.gameOver || isReplayMode.value)
 return;
 try {
 const result = await api.executeAction(gameState.gameId, {
 actionType: 'END_TURN'
 });
 Object.assign(gameState, result.newState);
 selectedPiece.value = null;
 }
 catch (error: any) {
 showToast(error.response?.data?.message || '结束回合失败', 'error');
 }
}
async function saveGame() {
 const saveName = prompt('请输入保存名称：');
 if (!saveName)
 return;
 try {
 await api.saveGame(gameState.gameId, saveName);
 showToast('游戏保存成功！', 'success');
 }
 catch (error: any) {
 showToast(error.response?.data?.message || '保存失败', 'error');
 }
}
async function loadHistory() {
 try {
 history.value = await api.getHistory();
 }
 catch (error) {
 showToast('加载历史记录失败', 'error');
 }
}
function snapshotToPiece(s: TurnSnapshot): Piece {
  const parts = s.pieceId.split('-');
  const parentPieceId = parts.length >= 2 ? parts.slice(0, -1).join('-') : undefined;
  return {
    id: s.pieceId,
    owner: s.player as 'PLAYER_A' | 'PLAYER_B',
    type: s.pieceType as PieceType,
    pos: { x: s.posX, y: s.posY },
    hp: s.hp,
    maxHp: s.maxHp,
    atk: s.atk,
    def: s.defense,
    isHeadquarters: s.pieceType === 'PLAYER_HQ' || s.pieceType === 'ARMY_HQ' || s.pieceType === 'DIVISION_HQ',
    parentPieceId,
    moveRange: s.pieceType === 'TANK_BRIGADE' ? 2 : 1,
    attackRange: s.pieceType === 'TANK_BRIGADE' ? 2 : s.pieceType === 'ARTILLERY_REGIMENT' ? 3 : 1,
  };
}

async function selectHistoryGame(gameId: string) {
  try {
    const [turns, state] = await Promise.all([api.getTurns(gameId), api.getGameState(gameId)]);
    const turn0 = turns.find(t => t.turnNumber === 0);
    turnsData.value = turns.filter(t => t.turnNumber > 0);
    currentTurnIndex.value = -1;
    currentTurnActions.value = [];
    replayState.gameId = gameId;
    replayState.currentTurn = 'PLAYER_A';
    replayState.towns = state.towns || [];
    replayState.mountains = state.mountains || [];
    replayState.gameOver = false;
    replayState.winner = null;

    if (turn0) {
      replayState.pieces = turn0.snapshots.map(snapshotToPiece);
    } else {
      replayState.pieces = [];
    }
    initialReplayPieces.value = [...replayState.pieces];
    isReplayMode.value = true;
    showHistory.value = false;
    try {
      localStorage.setItem('pocketwar_replayGameId', gameId);
      localStorage.setItem('pocketwar_isReplay', 'true');
    } catch {}
  }
  catch (error) {
    showToast('加载对局失败', 'error');
  }
}
const DIV_HP = 3500, DIV_ATK = 500, DIV_DEF = 300;
const PLAYER_HQ_HP = 500, PLAYER_HQ_ATK = 100, PLAYER_HQ_DEF = 100;
const ARMY_HQ_HP = 300, ARMY_HQ_ATK = 80, ARMY_HQ_DEF = 80;

const TB_HP = 2000, TB_ATK = 800, TB_DEF = 400;
const ART_HP = 1000, ART_ATK = 400, ART_DEF = 200;

function makeDiv(id: string, owner: 'PLAYER_A' | 'PLAYER_B', x: number, y: number, parentId: string): Piece {
  return { id, owner, type: 'DIVISION', pos: { x, y }, parentPieceId: parentId, hp: DIV_HP, maxHp: DIV_HP, atk: DIV_ATK, def: DIV_DEF };
}

function makeTank(id: string, owner: 'PLAYER_A' | 'PLAYER_B', x: number, y: number, parentId: string): Piece {
  return { id, owner, type: 'TANK_BRIGADE', pos: { x, y }, parentPieceId: parentId, hp: TB_HP, maxHp: TB_HP, atk: TB_ATK, def: TB_DEF, attackRange: 2, moveRange: 2 };
}

function makeArt(id: string, owner: 'PLAYER_A' | 'PLAYER_B', x: number, y: number, parentId: string): Piece {
  return { id, owner, type: 'ARTILLERY_REGIMENT', pos: { x, y }, parentPieceId: parentId, hp: ART_HP, maxHp: ART_HP, atk: ART_ATK, def: ART_DEF, attackRange: 3 };
}

function makeHQ(id: string, owner: 'PLAYER_A' | 'PLAYER_B', x: number, y: number, type: 'DIVISION_HQ' | 'ARMY_HQ' | 'PLAYER_HQ'): Piece {
  if (type === 'PLAYER_HQ') {
    return { id, owner, type, pos: { x, y }, hp: PLAYER_HQ_HP, maxHp: PLAYER_HQ_HP, atk: PLAYER_HQ_ATK, def: PLAYER_HQ_DEF, isHeadquarters: true };
  }
  return { id, owner, type, pos: { x, y }, hp: ARMY_HQ_HP, maxHp: ARMY_HQ_HP, atk: ARMY_HQ_ATK, def: ARMY_HQ_DEF, isHeadquarters: true };
}

function positionsInCols(colStart: number, colEnd: number): { x: number; y: number }[] {
  const ps: { x: number; y: number }[] = [];
  for (let x = colStart; x <= colEnd; x++) {
    for (let y = 0; y < 16; y++) {
      ps.push({ x, y });
    }
  }
  return ps;
}

function shuffleArray<T>(arr: T[]): T[] {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function pickRandom(positions: { x: number; y: number }[], count: number): { x: number; y: number }[] {
  return shuffleArray(positions).slice(0, count);
}

function initializePieces(): Piece[] {
  const pieces: Piece[] = [];

  // ===== PLAYER_A (left side) =====
  // 总部随机分布在 col 0-1
  const aHQPos = pickRandom(positionsInCols(0, 1), 1)[0];
  pieces.push(makeHQ('A-总部', 'PLAYER_A', aHQPos.x, aHQPos.y, 'PLAYER_HQ'));

  // 军部随机分布在 col 2-3
  const aArmyPositions = pickRandom(positionsInCols(2, 3), 3);
  pieces.push(makeHQ('A-1军', 'PLAYER_A', aArmyPositions[0].x, aArmyPositions[0].y, 'ARMY_HQ'));
  pieces.push(makeHQ('A-2军', 'PLAYER_A', aArmyPositions[1].x, aArmyPositions[1].y, 'ARMY_HQ'));
  pieces.push(makeHQ('A-3军', 'PLAYER_A', aArmyPositions[2].x, aArmyPositions[2].y, 'ARMY_HQ'));

  // 其余棋子随机分布在 col 4-10
  const aFront: Piece[] = [
    makeTank('A-1军-坦克旅', 'PLAYER_A', 0, 0, 'A-1军'),
    makeArt('A-1军-炮团', 'PLAYER_A', 0, 0, 'A-1军'),
    makeDiv('A-1军-1师', 'PLAYER_A', 0, 0, 'A-1军'),
    makeDiv('A-1军-2师', 'PLAYER_A', 0, 0, 'A-1军'),
    makeDiv('A-1军-3师', 'PLAYER_A', 0, 0, 'A-1军'),
    makeTank('A-2军-坦克旅', 'PLAYER_A', 0, 0, 'A-2军'),
    makeArt('A-2军-炮团', 'PLAYER_A', 0, 0, 'A-2军'),
    makeDiv('A-2军-1师', 'PLAYER_A', 0, 0, 'A-2军'),
    makeDiv('A-2军-2师', 'PLAYER_A', 0, 0, 'A-2军'),
    makeDiv('A-2军-3师', 'PLAYER_A', 0, 0, 'A-2军'),
    makeTank('A-3军-坦克旅', 'PLAYER_A', 0, 0, 'A-3军'),
    makeArt('A-3军-炮团', 'PLAYER_A', 0, 0, 'A-3军'),
    makeDiv('A-3军-1师', 'PLAYER_A', 0, 0, 'A-3军'),
    makeDiv('A-3军-2师', 'PLAYER_A', 0, 0, 'A-3军'),
    makeDiv('A-3军-3师', 'PLAYER_A', 0, 0, 'A-3军'),
  ];
  const aFrontPositions = pickRandom(positionsInCols(4, 10), aFront.length);
  aFrontPositions.forEach((pos, i) => { aFront[i].pos = { x: pos.x, y: pos.y }; });
  pieces.push(...aFront);

  // ===== PLAYER_B (right side) =====
  // 总部随机分布在 col 24-25
  const bHQPos = pickRandom(positionsInCols(24, 25), 1)[0];
  pieces.push(makeHQ('B-总部', 'PLAYER_B', bHQPos.x, bHQPos.y, 'PLAYER_HQ'));

  // 军部随机分布在 col 22-23
  const bArmyPositions = pickRandom(positionsInCols(22, 23), 3);
  pieces.push(makeHQ('B-1军', 'PLAYER_B', bArmyPositions[0].x, bArmyPositions[0].y, 'ARMY_HQ'));
  pieces.push(makeHQ('B-2军', 'PLAYER_B', bArmyPositions[1].x, bArmyPositions[1].y, 'ARMY_HQ'));
  pieces.push(makeHQ('B-3军', 'PLAYER_B', bArmyPositions[2].x, bArmyPositions[2].y, 'ARMY_HQ'));

  // 其余棋子随机分布在 col 15-21
  const bFront: Piece[] = [
    makeTank('B-1军-坦克旅', 'PLAYER_B', 0, 0, 'B-1军'),
    makeArt('B-1军-炮团', 'PLAYER_B', 0, 0, 'B-1军'),
    makeDiv('B-1军-1师', 'PLAYER_B', 0, 0, 'B-1军'),
    makeDiv('B-1军-2师', 'PLAYER_B', 0, 0, 'B-1军'),
    makeDiv('B-1军-3师', 'PLAYER_B', 0, 0, 'B-1军'),
    makeTank('B-2军-坦克旅', 'PLAYER_B', 0, 0, 'B-2军'),
    makeArt('B-2军-炮团', 'PLAYER_B', 0, 0, 'B-2军'),
    makeDiv('B-2军-1师', 'PLAYER_B', 0, 0, 'B-2军'),
    makeDiv('B-2军-2师', 'PLAYER_B', 0, 0, 'B-2军'),
    makeDiv('B-2军-3师', 'PLAYER_B', 0, 0, 'B-2军'),
    makeTank('B-3军-坦克旅', 'PLAYER_B', 0, 0, 'B-3军'),
    makeArt('B-3军-炮团', 'PLAYER_B', 0, 0, 'B-3军'),
    makeDiv('B-3军-1师', 'PLAYER_B', 0, 0, 'B-3军'),
    makeDiv('B-3军-2师', 'PLAYER_B', 0, 0, 'B-3军'),
    makeDiv('B-3军-3师', 'PLAYER_B', 0, 0, 'B-3军'),
  ];
  const bFrontPositions = pickRandom(positionsInCols(15, 21), bFront.length);
  bFrontPositions.forEach((pos, i) => { bFront[i].pos = { x: pos.x, y: pos.y }; });
  pieces.push(...bFront);

  return pieces;
}
function replayNext() {
  if (currentTurnIndex.value >= turnsData.value.length - 1) return;
  currentTurnIndex.value++;
  const turn = turnsData.value[currentTurnIndex.value];
  if (turn.snapshots.length > 0) {
    replayState.pieces = turn.snapshots.map(snapshotToPiece);
  }
  replayState.currentTurn = (turn.player === 'PLAYER_B' ? 'PLAYER_A' : 'PLAYER_B') as 'PLAYER_A' | 'PLAYER_B';
  currentTurnActions.value = turn.actions.filter(a => a.actionType !== 'END_TURN');
  const aAlive = replayState.pieces.some(p => p.owner === 'PLAYER_A');
  const bAlive = replayState.pieces.some(p => p.owner === 'PLAYER_B');
  replayState.gameOver = !aAlive || !bAlive;
  replayState.winner = !aAlive ? 'PLAYER_B' : !bAlive ? 'PLAYER_A' : null;
}
function replayPrev() {
  if (currentTurnIndex.value < 0) return;
  currentTurnIndex.value--;
  if (currentTurnIndex.value < 0) {
    replayState.pieces = [...initialReplayPieces.value];
    replayState.currentTurn = 'PLAYER_A';
    replayState.gameOver = false;
    replayState.winner = null;
    currentTurnActions.value = [];
  } else {
    const turn = turnsData.value[currentTurnIndex.value];
    if (turn.snapshots.length > 0) {
      replayState.pieces = turn.snapshots.map(snapshotToPiece);
    }
    replayState.currentTurn = (turn.player === 'PLAYER_B' ? 'PLAYER_A' : 'PLAYER_B') as 'PLAYER_A' | 'PLAYER_B';
    currentTurnActions.value = turn.actions.filter(a => a.actionType !== 'END_TURN');
    const aAlive = replayState.pieces.some(p => p.owner === 'PLAYER_A');
    const bAlive = replayState.pieces.some(p => p.owner === 'PLAYER_B');
    replayState.gameOver = !aAlive || !bAlive;
    replayState.winner = !aAlive ? 'PLAYER_B' : !bAlive ? 'PLAYER_A' : null;
  }
}
watch(currentTurnIndex, () => {
  if (!isReplayMode.value || currentTurnIndex.value < 0 || currentTurnIndex.value >= turnsData.value.length) {
    replayState.lastTurnAttacks = [];
    return;
  }
  const turn = turnsData.value[currentTurnIndex.value];
  replayState.lastTurnAttacks = turn.actions
    .filter(a => a.actionType === 'ATTACK')
    .map(a => ({
      from: { x: a.fromX ?? 0, y: a.fromY ?? 0 },
      to: { x: a.toX ?? 0, y: a.toY ?? 0 },
      attackerId: a.pieceId || '',
      targetIds: [],
    }));
});

function exitReplay() {
  isReplayMode.value = false;
  currentPage.value = 'history';
  try {
    localStorage.removeItem('pocketwar_replayGameId');
    localStorage.removeItem('pocketwar_isReplay');
  } catch {}
}
function showToast(message: string, type: 'success' | 'error') {
 toast.value = { message, type };
 setTimeout(() => {
 toast.value = null;
 }, 3000);
}

function startGame(mode: 'human_vs_human' | 'human_vs_ai') {
  gameMode.value = mode;
  currentPage.value = 'game';
  createNewGame();
}

function showHistoryPage() {
  currentPage.value = 'history';
}

async function selectFromHistory(gameId: string) {
  currentPage.value = 'game';
  await selectHistoryGame(gameId);
}

onMounted(async () => {
  const savedPage = localStorage.getItem('pocketwar_page');
  const savedGameId = localStorage.getItem('pocketwar_gameId');
  const savedMode = localStorage.getItem('pocketwar_gameMode');
  const savedReplayId = localStorage.getItem('pocketwar_replayGameId');
  const savedIsReplay = localStorage.getItem('pocketwar_isReplay');
  if (savedIsReplay === 'true' && savedReplayId) {
    currentPage.value = 'game';
    await selectHistoryGame(savedReplayId);
  } else if (savedPage === 'game' && savedGameId) {
    try {
      if (savedMode === 'human_vs_human' || savedMode === 'human_vs_ai') {
        gameMode.value = savedMode;
      }
      currentPage.value = 'game';
      const state = await api.getGameState(savedGameId);
      Object.assign(gameState, state);
    } catch {
      clearSession();
      currentPage.value = 'home';
    }
  } else if (savedPage === 'history') {
    currentPage.value = 'history';
    loadHistory();
  } else {
    currentPage.value = 'home';
    loadHistory();
  }
});

const chessAreaRef = ref<HTMLElement | null>(null);
const panelMaxHeight = ref<string>('none');
let areaObserver: ResizeObserver | null = null;

onMounted(() => {
  areaObserver = new ResizeObserver((entries) => {
    for (const e of entries) {
      const h = e.contentRect.height;
      panelMaxHeight.value = h > 0 ? h + 'px' : 'none';
    }
  });
});

onUnmounted(() => {
  if (areaObserver) areaObserver.disconnect();
});

watch(chessAreaRef, (el) => {
  if (areaObserver) { areaObserver.disconnect(); if (el) areaObserver.observe(el); }
});
</script>

<template>
  <HomePage
    v-if="currentPage === 'home'"
    @start-game="startGame"
    @show-history="showHistoryPage"
  />
  
  <HistoryList
    v-if="currentPage === 'history'"
    @back="currentPage = 'home'"
    @select-game="selectFromHistory"
  />
  
  <div v-if="currentPage === 'game'" class="game-container">
    <GameSidebar
      :game-state="isReplayMode ? replayState : gameState"
      :game-id="gameState.gameId"
      :is-game-over="gameState.gameOver"
      @end-turn="endTurn"
      @save-game="saveGame"
      @new-game="createNewGame"
      @go-home="currentPage = 'home'"
    />
    
    <div class="main-content">
      <div ref="chessAreaRef" class="chessboard-area">
        <Chessboard
          :game-state="isReplayMode ? replayState : gameState"
          :selected-piece="selectedPiece"
          :valid-moves="validMoves"
          :valid-attacks="validAttacks"
          @cell-click="handleCellClick"
          @piece-click="handlePieceClick"
          @piece-hover="handlePieceHover"
        />
        
        <div v-if="hoveredPiece" class="piece-info-panel" :class="panelSide">
          <h3>{{ hoveredPiece.id }}</h3>
          <div class="piece-info-subtitle">{{ pieceTypeName[hoveredPiece.type] || hoveredPiece.type }} · {{ hoveredPiece.owner === 'PLAYER_A' ? '蓝方' : '红方' }}</div>
          <div v-if="!isReplayMode" class="piece-info-status" :class="hoveredPiece.actionType ? 'acted' : 'ready'">
            {{ hoveredPiece.actionType ? '已行动' : '待行动' }}
          </div>
          <div class="piece-info-stat">
            <span class="label">所属</span>
            <span class="value">{{ getArmyLabel(hoveredPiece) }}</span>
          </div>
          <hr class="piece-info-divider">
          <div class="piece-info-stat">
            <span class="label">生命值</span>
            <span class="value">{{ Math.round(hoveredPiece.hp) }} / {{ Math.round(hoveredPiece.maxHp) }}</span>
          </div>
          <div class="piece-info-hp-bar">
            <div class="piece-info-hp-fill" :style="{ width: (hoveredPiece.hp / hoveredPiece.maxHp * 100) + '%', background: hoveredPiece.hp / hoveredPiece.maxHp > 0.5 ? '#10b981' : hoveredPiece.hp / hoveredPiece.maxHp > 0.25 ? '#f59e0b' : '#ef4444' }"></div>
          </div>
          <div v-if="isOnTown(hoveredPiece) && isOnMountain(hoveredPiece)" class="piece-info-terrain-badge combined">
            城镇+山地 {{ getTerrainMultiplier(hoveredPiece).toFixed(2) }}x
          </div>
          <div v-else-if="isOnTown(hoveredPiece)" class="piece-info-terrain-badge town">
            城镇加成 1.6x
          </div>
          <div v-else-if="isOnMountain(hoveredPiece)" class="piece-info-terrain-badge mountain">
            山地加成 1.3x
          </div>
          <div class="piece-info-stat">
            <span class="label">攻击力</span>
            <span class="value">{{ getEffectiveAtk(hoveredPiece) }}{{ getEffectiveAtk(hoveredPiece) !== Math.round(hoveredPiece.atk) ? ' (' + Math.round(hoveredPiece.atk) + ')' : '' }}</span>
          </div>
          <div class="piece-info-stat">
            <span class="label">防御力</span>
            <span class="value">{{ getEffectiveDef(hoveredPiece) }}{{ getEffectiveDef(hoveredPiece) !== Math.round(hoveredPiece.def) ? ' (' + Math.round(hoveredPiece.def) + ')' : '' }}</span>
          </div>
          <hr class="piece-info-divider">
          <div class="piece-info-stat">
            <span class="label">移动范围</span>
            <span class="value">{{ hoveredPiece.moveRange ?? 1 }}</span>
          </div>
          <div class="piece-info-stat">
            <span class="label">攻击范围</span>
            <span class="value">{{ hoveredPiece.attackRange ?? 1 }}</span>
          </div>
        </div>
      </div>
      
      <div v-if="isReplayMode" class="side-panel" :style="{ maxHeight: panelMaxHeight }">
        <div class="side-panel-header">
          <h3>复盘模式</h3>
          <div class="replay-controls">
            <button class="replay-btn" @click="replayPrev" :disabled="currentTurnIndex < 0">
              ⬅️
            </button>
            <span>{{ currentTurnIndex < 0 ? '初始' : '回合 ' + turnsData[currentTurnIndex]?.turnNumber }}</span>
            <span style="font-size:12px;color:#888;margin-left:4px">
              ({{ currentTurnIndex + 1 }} / {{ turnsData.length }})
            </span>
            <button class="replay-btn" @click="replayNext" :disabled="currentTurnIndex >= turnsData.length - 1">
              ➡️
            </button>
          </div>
        </div>
        <div v-show="currentTurnActions.length > 0" class="replay-actions">
          <h4>本回合作战</h4>
          <div v-for="a in currentTurnActions" :key="a.moveNumber" class="replay-action">
            <span class="action-badge" :class="a.actionType === 'MOVE' ? 'move' : 'attack'">{{ a.actionType === 'MOVE' ? '移' : '攻' }}</span>
            <span class="action-piece">{{ a.pieceId }}</span>
            <span class="action-detail">→ ({{ a.toX }},{{ a.toY }})</span>
          </div>
        </div>
        <button class="btn" @click="exitReplay" style="margin-top: 8px; background: #F3993A; color: white; border: none;">
          退出复盘
        </button>
      </div>
      
      <HistoryPanel
        :history="history"
        :is-visible="showHistory"
        @close="showHistory = false"
        @select-game="selectHistoryGame"
      />
    </div>
    
    <div 
      v-if="!gameState.gameId && !isReplayMode" 
      style="margin-top: 20px;"
    >
      <button class="btn btn-primary" @click="createNewGame">
        开始新游戏
      </button>
    </div>
    
    <div v-if="toast" class="toast" :class="toast.type">
      {{ toast.message }}
    </div>
  </div>
</template>
