<script setup lang="ts">
const emit = defineEmits<{
  (e: 'start-game', mode: 'human_vs_human' | 'human_vs_ai'): void;
  (e: 'show-history'): void;
}>();
</script>

<template>
  <div class="home-page">
    <div class="home-card">
      <h1 class="home-title">⚔️ PocketWar</h1>
      <div class="mode-selector">
        <button
          class="mode-btn"
          @click="emit('start-game', 'human_vs_human')"
        >
          👤 双人对战
        </button>
        <button
          class="mode-btn"
          @click="emit('start-game', 'human_vs_ai')"
        >
          🤖 人机对战
        </button>
      </div>
      <button class="btn btn-secondary history-btn" @click="emit('show-history')">
        📋 历史记录
      </button>
    </div>
  </div>
</template>

<style scoped>
.home-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: url('/bg-home.jpg') center / cover no-repeat;
}

.home-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-evenly;
  min-height: 420px;
  padding: 40px 80px;
  background: rgba(255, 255, 255, 0.65);
  backdrop-filter: blur(12px);
  border-radius: 20px;
  box-shadow: 0 0 100px 40px rgba(255, 255, 255, 0.5), 0 0 200px 80px rgba(210, 150, 100, 0.25);
}

.home-title {
  font-size: 3.5rem;
  color: #2d5a87;
  text-shadow: 0 0 10px rgba(45, 90, 135, 0.2);
  margin: 0;
}

.mode-selector {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.mode-btn {
  padding: 14px 32px;
  border: 2px solid rgba(107, 114, 128, 0.2);
  border-radius: 10px;
  background: rgba(107, 114, 128, 0.05);
  color: #374151;
  font-size: 1rem;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.3s ease;
}

.mode-btn:hover {
  background: rgba(107, 114, 128, 0.1);
}

.history-btn {
  padding: 12px 40px;
  font-size: 1rem;
}

.btn-secondary {
  background: transparent;
  color: #374151;
  border: 2px solid rgba(107, 114, 128, 0.3);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.btn-secondary:hover {
  border-color: #3b82f6;
  color: #2563eb;
}
</style>
