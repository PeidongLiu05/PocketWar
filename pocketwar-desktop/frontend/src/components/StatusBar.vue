<script setup lang="ts">
import type { GameState } from '../types/game';

interface Props {
  gameState: GameState;
}

defineProps<Props>();

function getPlayerName(player: string): string {
  return player === 'PLAYER_A' ? '玩家 A' : '玩家 B';
}
</script>

<template>
  <div class="status-bar">
    <div class="status-item">
      <span class="status-label">当前回合</span>
      <span 
        class="status-value"
        :class="[gameState.currentTurn.toLowerCase(), { 'game-over': gameState.gameOver }]"
      >
        {{ gameState.gameOver ? '游戏结束' : getPlayerName(gameState.currentTurn) }}
      </span>
    </div>
    
    <div v-if="gameState.gameOver" class="status-item">
      <span class="status-label">获胜者</span>
      <span 
        class="status-value"
        :class="[gameState.winner?.toLowerCase() || '']"
      >
        {{ gameState.winner ? getPlayerName(gameState.winner) : '平局' }}
      </span>
    </div>
  </div>
</template>