<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue';
import type { Piece } from '../types/game';

defineOptions({ inheritAttrs: false });


interface Props {
  x: number;
  y: number;
  pieces: Piece[];
  isLight: boolean;
  isSelected: boolean;
  isValidMove: boolean;
  isValidAttack: boolean;
  isTown: boolean;
  isMountain: boolean;
  isActionable: boolean;
  currentTurn: string;
  hexR: number;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  (e: 'cell-click', x: number, y: number): void;
  (e: 'piece-click', piece: Piece): void;
  (e: 'piece-hover', piece: Piece | null): void;
}>();

const hover = ref(false);
const cellRef = ref<HTMLElement | null>(null);
const popupStyle = ref<Record<string, string>>({});

interface ClusterPos { x: number; y: number }
interface ClusterInfo { positions: ClusterPos[]; width: number; height: number }

function getClusterInfo(count: number, r: number): ClusterInfo {
  const hexW = Math.sqrt(3) * r;
  const hexH = 2 * r;
  const vDist = hexH * 0.75;
  const axial: { q: number; r: number }[] = [];
  if (count <= 0) return { positions: [], width: 0, height: 0 };
  let ring = 0;
  while (axial.length < count) {
    if (ring === 0) {
      axial.push({ q: 0, r: 0 });
    } else {
      let q = ring, cr = 0;
      const dirs: [number, number][] = [
        [0, -1], [-1, 0], [-1, 1],
        [0, 1], [1, 0], [1, -1]
      ];
      for (const [dq, dr] of dirs) {
        for (let step = 0; step < ring; step++) {
          if (axial.length >= count) break;
          axial.push({ q, r: cr });
          q += dq;
          cr += dr;
        }
        if (axial.length >= count) break;
      }
    }
    ring++;
  }
  const positions = axial.map(({ q, r }) => ({
    x: hexW * (q + r / 2),
    y: vDist * r
  }));
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const p of positions) {
    if (p.x < minX) minX = p.x;
    if (p.x + hexW > maxX) maxX = p.x + hexW;
    if (p.y < minY) minY = p.y;
    if (p.y + hexH > maxY) maxY = p.y + hexH;
  }
  const shifted = positions.map(p => ({
    x: p.x - minX,
    y: p.y - minY
  }));
  return { positions: shifted, width: maxX - minX, height: maxY - minY };
}

const clusterInfo = computed<ClusterInfo>(() => {
  return getClusterInfo(stackCount.value, props.hexR);
});

function recalcPopup() {
  if (!cellRef.value) return;
  const rect = cellRef.value.getBoundingClientRect();
  const info = clusterInfo.value;
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;
  let left = cx - info.width / 2;
  let top = cy - info.height / 2;
  if (left < 2) left = 2;
  if (top < 2) top = 2;
  if (left + info.width > window.innerWidth - 2)
    left = window.innerWidth - info.width - 2;
  if (top + info.height > window.innerHeight - 2)
    top = window.innerHeight - info.height - 2;
  popupStyle.value = { position: 'fixed', left: `${left}px`, top: `${top}px` };
}

function onCellEnter() {
  hover.value = true;
  recalcPopup();
}

function onCellLeave() {
  hover.value = false;
}

const pieceSize = computed(() => {
  const w = Math.sqrt(3) * props.hexR;
  const h = 2 * props.hexR;
  return { width: `${w}px`, height: `${h}px` };
});

const pieceFontSize = computed(() => {
  const h = 2 * props.hexR;
  return `${Math.round(h * 0.26)}px`;
});

const topPiece = computed(() => props.pieces[props.pieces.length - 1] || null);

const topPieceIsActionable = computed(() => {
  if (!topPiece.value) return false;
  return topPiece.value.owner === props.currentTurn && topPiece.value.actionType == null;
});

const stackCount = computed(() => props.pieces.length);

watch(stackCount, () => {
  if (hover.value) {
    nextTick(recalcPopup);
  }
});

function handleCellClick() {
  emit('cell-click', props.x, props.y);
}

function handlePieceClick(piece: Piece) {
  emit('piece-click', piece);
}

function getHpColor(piece: Piece): string {
  const pct = piece.hp / piece.maxHp;
  if (pct > 0.6) return 'rgba(34, 197, 94, 0.2)';
  if (pct > 0.3) return 'rgba(234, 179, 8, 0.25)';
  return 'rgba(239, 68, 68, 0.3)';
}

function getShortName(id: string): string {
  const parts = id.split('-');
  return parts[parts.length - 1];
}

function getDisplayLines(id: string): string[] {
  const name = getShortName(id);
  if (name.length <= 2) return [name];
  const lines: string[] = [];
  for (let i = 0; i < name.length; i += 2) {
    lines.push(name.substring(i, i + 2));
  }
  return lines;
}
</script>

<template>
  <div
    ref="cellRef"
    v-bind="$attrs"
    class="cell"
    :class="{
      light: isLight,
      dark: !isLight,
      selected: isSelected,
      'valid-move': isValidMove,
      'valid-attack': isValidAttack,
      'has-pieces': stackCount > 0,
      stacked: stackCount > 1,
      town: isTown && !isMountain,
      mountain: isMountain && !isTown,
      'town-mountain': isTown && isMountain,
      actionable: isActionable
    }"
    @click="handleCellClick()"
    @mouseenter="onCellEnter"
    @mouseleave="onCellLeave"
  >
    <div
      v-if="topPiece && !(hover && stackCount > 1)"
      class="piece"
      :class="[topPiece.owner.toLowerCase(), topPiece.type.toLowerCase(), { actionable: topPieceIsActionable }]"
      :style="pieceSize"
      @click.stop="handlePieceClick(topPiece)"
      @mouseenter="emit('piece-hover', topPiece)"
      @mouseleave="emit('piece-hover', null)"
    >
      <div v-if="topPieceIsActionable" class="piece-glow">
        <svg viewBox="0 0 86.6 100" preserveAspectRatio="none">
          <polygon points="43.3,0 86.6,25 86.6,75 43.3,100 0,75 0,25" fill="none" stroke="#22c55e" stroke-width="8" />
        </svg>
      </div>
      <div class="piece-inner" :style="{ background: topPiece ? getHpColor(topPiece) : undefined }">
        <span
          v-for="(line, i) in getDisplayLines(topPiece.id)"
          :key="i"
          class="piece-name"
          :style="{ fontSize: pieceFontSize }"
        >{{ line }}</span>
      </div>
    </div>
    <div v-if="stackCount > 1" class="stack-badge" :class="topPiece?.owner.toLowerCase()">{{ stackCount }}</div>
    <div v-if="pieces.length === 0 && isValidMove" class="move-indicator">
      <span class="move-dot"></span>
    </div>
  </div>
  <div
    v-if="hover && stackCount > 1"
    class="stack-popup"
    :style="{ ...popupStyle, width: clusterInfo.width + 'px', height: clusterInfo.height + 'px' }"
    @mouseenter="hover = true"
    @mouseleave="onCellLeave"
  >
    <div
      v-for="(piece, i) in pieces"
      :key="piece.id"
      class="piece stack-piece"
      :style="{ ...pieceSize, position: 'absolute', left: clusterInfo.positions[i]?.x + 'px', top: clusterInfo.positions[i]?.y + 'px' }"
      :class="[piece.owner.toLowerCase(), piece.type.toLowerCase(), { actionable: piece.owner === currentTurn && piece.actionType == null }]"
      @click.stop="handlePieceClick(piece)"
      @mouseenter="emit('piece-hover', piece)"
      @mouseleave="emit('piece-hover', null)"
    >
      <div v-if="piece.owner === currentTurn && piece.actionType == null" class="piece-glow">
        <svg viewBox="0 0 86.6 100" preserveAspectRatio="none" style="overflow: visible">
          <polygon points="43.3,0 86.6,25 86.6,75 43.3,100 0,75 0,25" fill="none" stroke="#22c55e" stroke-width="8" />
        </svg>
      </div>
      <div class="piece-inner" :style="{ background: getHpColor(piece) }">
        <span
          v-for="(line, j) in getDisplayLines(piece.id)"
          :key="j"
          class="piece-name"
          :style="{ fontSize: pieceFontSize }"
        >{{ line }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.cell {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
}

.piece {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.piece-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  width: 100%;
  height: 100%;
  clip-path: polygon(50% 0%, 100% 25%, 100% 75%, 50% 100%, 0% 75%, 0% 25%);
}



.piece-glow {
  position: absolute;
  inset: 0;
  z-index: -1;
}
.piece-glow svg {
  width: 100%;
  height: 100%;
  display: block;
  overflow: visible;
}

.piece-name {
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
  text-align: center;
}

.piece.player_a .piece-name {
  color: #60a5fa;
}

.piece.player_b .piece-name {
  color: #ef4444;
}

.piece:hover {
  transform: scale(1.15);
  z-index: 20 !important;
}

.cell.stacked {
  outline: 1px dashed rgba(255, 255, 255, 0.3);
  outline-offset: -1px;
}

.cell.town {
  background: rgba(139, 92, 246, 0.25);
  border-radius: 8px;
}

.cell.mountain {
  background: rgba(180, 130, 70, 0.25);
  border-radius: 8px;
}

.cell.town-mountain {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.25) 50%, rgba(180, 130, 70, 0.25) 50%);
  border-radius: 8px;
}

.cell.valid-move {
  background: rgba(100, 200, 255, 0.25);
  border-radius: 8px;
}

.cell.valid-attack {
  background: rgba(255, 70, 70, 0.3);
  border-radius: 8px;
}



.stack-badge {
  position: absolute;
  bottom: 0;
  left: 50%;
  transform: translateX(-50%);
  font-size: 9px;
  font-weight: bold;
  line-height: 1;
  z-index: 15;
  pointer-events: none;
}

.stack-badge.player_a {
  color: #60a5fa;
}

.stack-badge.player_b {
  color: #ef4444;
}

.stack-popup {
  z-index: 1000;
  pointer-events: none;
}

.stack-piece {
  pointer-events: auto;
  z-index: 1;
}

.stack-piece:hover {
  transform: scale(1.15);
  z-index: 1001 !important;
}

.move-indicator {
  display: flex;
  align-items: center;
  justify-content: center;
}

.move-dot {
  width: 12px;
  height: 12px;
  background: rgba(100, 200, 255, 0.6);
  border-radius: 50%;
}
</style>
