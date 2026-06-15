<script setup lang="ts">
import { ref, onMounted } from 'vue';
import type { GameRecord } from '../types/game';
import { api } from '../services/api';

const emit = defineEmits<{
  (e: 'back'): void;
  (e: 'select-game', gameId: string): void;
}>();

const records = ref<GameRecord[]>([]);
const loading = ref(true);
const renamingId = ref<string | null>(null);
const renameInput = ref('');

async function load() {
  loading.value = true;
  try {
    records.value = await api.getHistory();
  } catch {
    records.value = [];
  } finally {
    loading.value = false;
  }
}

async function remove(gameId: string) {
  if (!confirm('确定删除此记录？')) return;
  try {
    await api.deleteGame(gameId);
    records.value = records.value.filter(r => r.id !== gameId);
  } catch {
    alert('删除失败');
  }
}

function startRename(record: GameRecord) {
  renamingId.value = record.id;
  renameInput.value = record.saveName;
}

async function confirmRename(gameId: string) {
  const name = renameInput.value.trim();
  if (!name) return;
  try {
    await api.renameGame(gameId, name);
    const rec = records.value.find(r => r.id === gameId);
    if (rec) rec.saveName = name;
  } catch {
    alert('重命名失败');
  } finally {
    renamingId.value = null;
  }
}

function cancelRename() {
  renamingId.value = null;
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr);
  return d.toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  });
}

function winnerLabel(w: string | null): string {
  if (!w) return '进行中';
  if (w === 'PLAYER_A') return '蓝方胜';
  if (w === 'PLAYER_B') return '红方胜';
  return w;
}

onMounted(load);
</script>

<template>
  <div class="history-page">
    <div class="history-card">
      <div class="history-header">
        <button class="btn btn-ghost" @click="emit('back')">⬅ 返回</button>
        <h2>历史记录</h2>
      </div>

      <div v-if="loading" class="history-empty">加载中...</div>
      <div v-else-if="records.length === 0" class="history-empty">暂无历史记录</div>

      <div v-else class="history-list">
        <div
          v-for="rec in records"
          :key="rec.id"
          class="history-item"
          @click="emit('select-game', rec.id)"
        >
          <div class="history-item-info">
            <template v-if="renamingId === rec.id">
              <input
                v-model="renameInput"
                class="rename-input"
                autofocus
                @keydown.enter="confirmRename(rec.id)"
                @keydown.esc="cancelRename"
                @click.stop
              />
              <div class="rename-actions">
                <button class="btn btn-sm" @click.stop="confirmRename(rec.id)">确认</button>
                <button class="btn btn-sm btn-ghost" @click.stop="cancelRename">取消</button>
              </div>
            </template>
            <template v-else>
              <div class="history-item-name">{{ rec.saveName }}</div>
              <div class="history-item-meta">
                {{ formatDate(rec.createdAt) }} · {{ winnerLabel(rec.winner) }}
              </div>
            </template>
          </div>
          <div class="history-item-actions" @click.stop>
            <button class="btn btn-sm btn-ghost" @click="startRename(rec)">✏️</button>
            <button class="btn btn-sm btn-danger" @click="remove(rec.id)">🗑️</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.history-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 40px 20px;
  background: url('/bg-history.jpg') center / cover no-repeat;
}

.history-card {
  width: 100%;
  max-width: 600px;
  background: rgba(255, 255, 255, 0.6);
  backdrop-filter: blur(12px);
  border-radius: 16px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
  padding: 24px;
}

.history-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.history-header h2 {
  margin: 0;
  font-size: 1.4rem;
  color: #2d5a87;
}

.history-empty {
  text-align: center;
  color: #9ca3af;
  padding: 40px 0;
  font-size: 0.95rem;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: 10px;
  background: #f9fafb;
  cursor: pointer;
  transition: background 0.2s;
}

.history-item:hover {
  background: #eff6ff;
}

.history-item-info {
  flex: 1;
  min-width: 0;
}

.history-item-name {
  font-weight: 600;
  color: #1f2937;
  font-size: 0.95rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-item-meta {
  font-size: 0.8rem;
  color: #9ca3af;
  margin-top: 2px;
}

.history-item-actions {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
  margin-left: 12px;
}

.rename-input {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid #3b82f6;
  border-radius: 6px;
  font-size: 0.9rem;
  outline: none;
  box-sizing: border-box;
}

.rename-actions {
  display: flex;
  gap: 6px;
  margin-top: 6px;
}

.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-sm {
  padding: 4px 10px;
  font-size: 0.8rem;
}

.btn-ghost {
  background: transparent;
  color: #374151;
}

.btn-ghost:hover {
  background: rgba(0, 0, 0, 0.05);
}

.btn-danger {
  background: transparent;
  color: #ef4444;
}

.btn-danger:hover {
  background: rgba(239, 68, 68, 0.1);
}
</style>
