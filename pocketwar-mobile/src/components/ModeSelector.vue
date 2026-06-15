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
  <div class="mode-selector">
    <button
      class="mode-btn"
      :class="{ active: currentMode === 'human_vs_human' }"
      @click="emit('mode-change', 'human_vs_human')"
    >
      双人对战
    </button>
    <button
      class="mode-btn"
      :class="{ active: currentMode === 'human_vs_ai' }"
      @click="emit('mode-change', 'human_vs_ai')"
    >
      人机对战
    </button>
  </div>
</template>