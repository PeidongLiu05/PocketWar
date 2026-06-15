<script setup lang="ts">
import type { Piece } from '../types/game';

interface Props {
  x: number;
  y: number;
  piece: Piece | null;
  isLight: boolean;
  isSelected: boolean;
  isValidMove: boolean;
  isValidAttack: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'cell-click', x: number, y: number): void;
  (e: 'piece-click', piece: Piece): void;
}>();

function handleClick(piece: Piece | null, x: number, y: number) {
  if (piece) {
    emit('piece-click', piece);
  } else {
    emit('cell-click', x, y);
  }
}
</script>

<template>
  <div
    class="cell"
    :class="{
      light: isLight,
      dark: !isLight,
      selected: isSelected,
      'valid-move': isValidMove,
      'valid-attack': isValidAttack
    }"
    @click="handleClick(piece, x, y)"
  >
    <div
      v-if="piece"
      class="piece"
      :class="[piece.owner.toLowerCase(), { selected: isSelected, stunned: (piece.mountStunTurns ?? 0) > 0 }]"
    >
      <span class="piece-label">{{ piece.id }}</span>
      <span v-if="(piece.mountStunTurns ?? 0) > 0" class="stun-text">S</span>
    </div>
  </div>
</template>