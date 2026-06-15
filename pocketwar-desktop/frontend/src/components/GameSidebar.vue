<script setup lang="ts">
import type { GameState } from '../types/game';
import GameControls from './GameControls.vue';

interface Props {
  gameState: GameState;
  gameId: string;
  isGameOver: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'end-turn'): void;
  (e: 'save-game'): void;
  (e: 'new-game'): void;
  (e: 'go-home'): void;
}>();

function getPlayerName(player: string): string {
  return player === 'PLAYER_A' ? '蓝方' : '红方';
}
</script>

<template>
  <div class="sidebar-wrapper">
    <div class="sidebar">
      <div class="sidebar-section">
        <div class="turn-display">
          <span class="turn-label">当前回合</span>
          <span
            class="turn-value"
            :class="[gameState.currentTurn.toLowerCase(), { 'game-over': gameState.gameOver }]"
          >
            {{ gameState.gameOver ? '游戏结束' : getPlayerName(gameState.currentTurn) }}
          </span>
        </div>
        <div v-if="gameState.gameOver" class="winner-display">
          <span class="turn-label">获胜者</span>
          <span class="turn-value" :class="[gameState.winner?.toLowerCase() || '']">
            {{ gameState.winner ? getPlayerName(gameState.winner) : '平局' }}
          </span>
        </div>
      </div>
      <div v-if="gameId" style="font-size: 0.65rem; color: #9ca3af; text-align: center; word-break: break-all; padding: 4px 0;">
        游戏ID: {{ gameId }}
      </div>
      <hr class="sidebar-divider">
      <div class="sidebar-section">
        <GameControls
          :game-id="gameId"
          :is-game-over="isGameOver"
          vertical
          @end-turn="emit('end-turn')"
          @save-game="emit('save-game')"
          @new-game="emit('new-game')"
          @go-home="emit('go-home')"
        />
      </div>
    </div>
    <div class="sidebar-tab">▶</div>
  </div>
</template>

<style scoped>
.sidebar-wrapper {
  position: fixed;
  left: 20px;
  top: 50%;
  transform: translateY(-50%);
  z-index: 100;
  width: 36px;
  height: 64px;
}

.sidebar {
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%) translateX(calc(-100% - 20px));
  transition: transform 0.3s ease;
  background: rgba(255, 255, 255, 0.97);
  border-radius: 12px;
  box-shadow: 4px 4px 20px rgba(0, 0, 0, 0.15);
  padding: 20px;
  min-width: 180px;
  overflow-y: auto;
}

.sidebar-wrapper:hover .sidebar {
  transform: translateY(-50%) translateX(0);
}

.sidebar-wrapper:hover .sidebar-tab {
  opacity: 0;
}

.sidebar-tab {
  width: 36px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(107, 114, 128, 0.2);
  border-radius: 10px;
  cursor: pointer;
  font-size: 1rem;
  color: #6b7280;
  box-shadow: 2px 2px 8px rgba(0, 0, 0, 0.1);
  user-select: none;
  line-height: 1;
}

.sidebar-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sidebar-divider {
  border: none;
  border-top: 1px solid rgba(107, 114, 128, 0.15);
  margin: 16px 0;
}

.turn-display, .winner-display {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.turn-label {
  font-size: 0.8rem;
  color: #6b7280;
}

.turn-value {
  font-size: 1.2rem;
  font-weight: bold;
  color: #1f2937;
}

.turn-value.player_a {
  color: #2563eb;
}

.turn-value.player_b {
  color: #dc2626;
}

.turn-value.game-over {
  color: #d97706;
  font-size: 1.5rem;
}
</style>
