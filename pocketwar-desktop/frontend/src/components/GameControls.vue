<script setup lang="ts">
interface Props {
  gameId: string;
  isGameOver: boolean;
  vertical?: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'end-turn'): void;
  (e: 'save-game'): void;
  (e: 'new-game'): void;
  (e: 'go-home'): void;
}>();
</script>

<template>
  <div class="game-controls" :class="{ vertical: vertical }">
    <button
      class="btn btn-secondary"
      @click="emit('end-turn')"
      :disabled="isGameOver"
    >
      结束回合
    </button>
    
    <button
      class="btn btn-primary"
      @click="emit('save-game')"
      :disabled="!gameId"
    >
      保存对局
    </button>
    
    <button
      class="btn btn-danger"
      @click="emit('new-game')"
    >
      新游戏
    </button>
    
    <button
      class="btn btn-secondary"
      @click="emit('go-home')"
    >
      返回首页
    </button>
  </div>
</template>

<style scoped>
.game-controls {
  display: flex;
  flex-direction: row;
  gap: 15px;
  flex-wrap: wrap;
  justify-content: center;
}

.game-controls.vertical {
  flex-direction: column;
  flex-wrap: nowrap;
}

.game-controls.vertical button:first-child {
  background: #F5AD65;
  color: white;
}
.game-controls.vertical button:nth-child(2) {
  background: #F6DCCE;
  color: white;
}
.game-controls.vertical button:nth-child(3) {
  background: #BDCBD2;
  color: white;
}
.game-controls.vertical button:last-child {
  background: #A1AFC9;
  color: white;
}
</style>