<script setup lang="ts">
import { computed } from 'vue';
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
}>();

const boardSize = 6;

function isLightCell(x: number, y: number): boolean {
  return (x + y) % 2 === 0;
}

function getPieceAt(x: number, y: number): Piece | null {
  return props.gameState.pieces.find(
    p => p.pos.x === x && p.pos.y === y
  ) || null;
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

const cells = computed(() => {
  const result = [];
  for (let y = 0; y < boardSize; y++) {
    for (let x = 0; x < boardSize; x++) {
      result.push({
        x,
        y,
        piece: getPieceAt(x, y),
        isLight: isLightCell(x, y),
        isSelected: isCellSelected(x, y),
        isValidMove: isValidMoveCell(x, y),
        isValidAttack: isValidAttackCell(x, y)
      });
    }
  }
  return result;
});
</script>

<template>
  <div class="chessboard">
    <Cell
      v-for="cell in cells"
      :key="`${cell.x}-${cell.y}`"
      :x="cell.x"
      :y="cell.y"
      :piece="cell.piece"
      :is-light="cell.isLight"
      :is-selected="cell.isSelected"
      :is-valid-move="cell.isValidMove"
      :is-valid-attack="cell.isValidAttack"
      @cell-click="(x, y) => emit('cell-click', x, y)"
      @piece-click="(piece) => emit('piece-click', piece)"
    />
  </div>
</template>