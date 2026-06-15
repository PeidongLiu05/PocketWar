<script setup lang="ts">
import type { GameRecord } from '../types/game';

interface Props {
  history: GameRecord[];
  isVisible: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'select-game', gameId: string): void;
}>();

function formatDate(dateString: string): string {
  const date = new Date(dateString);
  return date.toLocaleString('zh-CN');
}

function getWinnerName(winner: string | null): string {
  if (!winner) return '未完成';
  return winner === 'PLAYER_A' ? '玩家 A' : '玩家 B';
}
</script>

<template>
  <div v-if="isVisible" class="history-panel">
    <h3>历史对局</h3>
    
    <div v-if="history.length === 0" class="empty-history">
      <p>暂无保存的对局</p>
    </div>
    
    <ul v-else class="history-list">
      <li
        v-for="record in history"
        :key="record.id"
        class="history-item"
        @click="emit('select-game', record.id)"
      >
        <div class="name">{{ record.saveName }}</div>
        <div class="meta">
          <span>获胜者: {{ getWinnerName(record.winner) }}</span> |
          <span>{{ formatDate(record.createdAt) }}</span>
        </div>
      </li>
    </ul>
    
    <button class="btn btn-secondary" @click="emit('close')">
      关闭
    </button>
  </div>
</template>