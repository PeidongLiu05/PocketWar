<script setup lang="ts">
import { ref } from 'vue';

interface Props {
  isVisible: boolean;
}

defineProps<Props>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'save', name: string): void;
}>();

const saveName = ref('');

function handleSave() {
  if (saveName.value.trim()) {
    emit('save', saveName.value.trim());
    saveName.value = '';
  }
}
</script>

<template>
  <div v-if="isVisible" class="modal-overlay" @click.self="emit('close')">
    <div class="modal-content">
      <h3>保存对局</h3>
      <input
        v-model="saveName"
        type="text"
        placeholder="输入保存名称"
        @keyup.enter="handleSave"
      />
      <div class="modal-buttons">
        <button class="btn btn-secondary" @click="emit('close')">
          取消
        </button>
        <button class="btn btn-primary" @click="handleSave">
          保存
        </button>
      </div>
    </div>
  </div>
</template>