<script setup lang="ts">
interface Props {
  currentMode: 'human_vs_human' | 'human_vs_ai';
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'mode-change', mode: 'human_vs_human' | 'human_vs_ai'): void;
}>();
</script>

<template>
  <div class="mode-toggle">
    <button
      class="toggle-btn"
      :class="{ active: currentMode === 'human_vs_human' }"
      @click="emit('mode-change', 'human_vs_human')"
    >
      双人对战
    </button>
    <button
      class="toggle-btn"
      :class="{ active: currentMode === 'human_vs_ai' }"
      @click="emit('mode-change', 'human_vs_ai')"
    >
      人机对战
    </button>
  </div>
</template>

<style scoped>
.mode-toggle {
  display: flex;
  background: rgba(107, 114, 128, 0.1);
  border-radius: 8px;
  padding: 3px;
}

.toggle-btn {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: #374151;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.3s ease;
}

.toggle-btn.active {
  background: #3b82f6;
  color: white;
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.3);
}

.toggle-btn:hover:not(.active) {
  background: rgba(107, 114, 128, 0.15);
}
</style>