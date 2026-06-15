<script setup lang="ts">
import { computed, ref } from 'vue';
import type { GameState, Piece } from '../types/game';
import Cell from './Cell.vue';

interface Props {
  gameState: GameState;
  selectedPiece: Piece | null;
  validMoves: { x: number; y: number }[];
  validAttacks: { x: number; y: number }[];
}

const props = defineProps<Props>();

const emit = defineEmits<{
  (e: 'cell-click', x: number, y: number): void;
  (e: 'piece-click', piece: Piece): void;
  (e: 'piece-hover', piece: Piece | null): void;
}>();

const boardWidth = 26;
const boardHeight = 16;
const hexR = ref(24);



function getHexPosition(x: number, y: number): { left: string; top: string } {
  const r = hexR.value;
  const hexWidth = r * Math.sqrt(3);
  const hexHeight = r * 2;
  const horizDist = hexWidth;
  const vertDist = hexHeight * 3 / 4;
  const offset = y % 2 === 1 ? hexWidth / 2 : 0;
  const left = offset + x * horizDist;
  const top = y * vertDist;
  return { left: `${left}px`, top: `${top}px` };
}

function getHexCenter(pos: { x: number; y: number }): { x: number; y: number } {
  const r = hexR.value;
  const hexWidth = r * Math.sqrt(3);
  const hexHeight = r * 2;
  const horizDist = hexWidth;
  const vertDist = hexHeight * 3 / 4;
  const offset = pos.y % 2 === 1 ? hexWidth / 2 : 0;
  return { x: offset + pos.x * horizDist + hexWidth / 2, y: pos.y * vertDist + hexHeight / 2 };
}

function getBoardDimensions(): { width: string; height: string; widthNum: number; heightNum: number } {
  const r = hexR.value;
  const hexWidth = r * Math.sqrt(3);
  const hexHeight = r * 2;
  const horizDist = hexWidth;
  const vertDist = hexHeight * 3 / 4;
  const maxOffset = hexWidth / 2;
  const widthNum = maxOffset + (boardWidth - 1) * horizDist + hexWidth / 2;
  const heightNum = (boardHeight - 1) * vertDist + hexHeight;
  return { width: `${widthNum}px`, height: `${heightNum}px`, widthNum, heightNum };
}

function isLightCell(x: number, y: number): boolean {
  return (x + y) % 2 === 0;
}

function getPiecesAt(x: number, y: number): Piece[] {
  return props.gameState.pieces.filter(
    p => p.pos.x === x && p.pos.y === y
  );
}

function isCellSelected(x: number, y: number): boolean {
  if (!props.selectedPiece) return false;
  return props.selectedPiece.pos.x === x && props.selectedPiece.pos.y === y;
}

function isValidMoveCell(x: number, y: number): boolean {
  return props.validMoves.some(m => m.x === x && m.y === y);
}

function isValidAttackCell(x: number, y: number): boolean {
  return props.validAttacks.some(a => a.x === x && a.y === y);
}

function isTownCell(x: number, y: number): boolean {
  return props.gameState.towns?.some(t => t.x === x && t.y === y) ?? false;
}

function isMountainCell(x: number, y: number): boolean {
  return props.gameState.mountains?.some(m => m.x === x && m.y === y) ?? false;
}

const cells = computed(() => {
  const result = [];
  const r = hexR.value;
  const hexWidth = r * Math.sqrt(3);
  const hexHeight = r * 2;
    for (let y = 0; y < boardHeight; y++) {
    for (let x = 0; x < boardWidth; x++) {
      const pos = getHexPosition(x, y);
      const pieces = getPiecesAt(x, y);
      result.push({
        x, y,
        pieces,
        isLight: isLightCell(x, y),
        isSelected: isCellSelected(x, y),
        isValidMove: isValidMoveCell(x, y),
        isValidAttack: isValidAttackCell(x, y),
        isTown: isTownCell(x, y),
        isMountain: isMountainCell(x, y),
        isActionable: pieces.some(p => p.owner === props.gameState.currentTurn && p.actionType == null && (p.mountStunTurns ?? 0) === 0),
        style: {
          left: pos.left,
          top: pos.top,
          width: `${hexWidth}px`,
          height: `${hexHeight}px`
        }
      });
    }
  }
  return result;
});

const boardDims = computed(() => getBoardDimensions());

const boardStyle = computed(() => {
  return { width: boardDims.value.width, height: boardDims.value.height };
});

interface AttackLine { x1: number; y1: number; x2: number; y2: number }

const attackLines = computed<AttackLine[]>(() => {
  const lines: AttackLine[] = [];
  for (const attack of props.gameState.lastTurnAttacks) {
    const fromPiece = props.gameState.pieces.find(p => p.id === attack.attackerId);
    const from = fromPiece ? fromPiece.pos : attack.from;
    const c1 = getHexCenter(from);
    if (attack.targetIds.length === 0) {
      const c2 = getHexCenter(attack.to);
      lines.push({ x1: c1.x, y1: c1.y, x2: c2.x, y2: c2.y });
    } else {
      for (const targetId of attack.targetIds) {
        const toPiece = props.gameState.pieces.find(p => p.id === targetId);
        const to = toPiece ? toPiece.pos : attack.to;
        const c2 = getHexCenter(to);
        lines.push({ x1: c1.x, y1: c1.y, x2: c2.x, y2: c2.y });
      }
    }
  }
  return lines;
});
</script>

<template>
  <div class="chessboard" :style="boardStyle">
    <Cell
      v-for="cell in cells"
      :key="`${cell.x}-${cell.y}`"
      :x="cell.x"
      :y="cell.y"
      :pieces="cell.pieces"
      :is-light="cell.isLight"
      :is-selected="cell.isSelected"
      :is-valid-move="cell.isValidMove"
      :is-valid-attack="cell.isValidAttack"
      :is-town="cell.isTown"
      :is-mountain="cell.isMountain"
      :is-actionable="cell.isActionable"
      :current-turn="props.gameState.currentTurn"
      :hex-r="hexR"
      :style="cell.style"
      @cell-click="(x, y) => emit('cell-click', x, y)"
      @piece-click="(piece) => emit('piece-click', piece)"
      @piece-hover="(piece) => emit('piece-hover', piece)"
    />
    <svg class="attack-lines" :width="boardDims.widthNum" :height="boardDims.heightNum" :style="boardStyle">
      <line
        v-for="(line, i) in attackLines"
        :key="i"
        :x1="line.x1"
        :y1="line.y1"
        :x2="line.x2"
        :y2="line.y2"
        stroke="#ff4757"
        stroke-width="2.5"
        stroke-dasharray="8,6"
        stroke-opacity="0.8"
      />
    </svg>
  </div>
</template>

<style scoped>
.attack-lines {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
  z-index: 100;
}
</style>
