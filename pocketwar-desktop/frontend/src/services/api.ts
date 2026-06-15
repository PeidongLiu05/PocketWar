import axios from 'axios';
import type { GameState, ActionRequest, ActionResult, CreateGameRequest, SaveGameRequest, ActionLog, GameRecord, TurnData } from '../types/game';

const apiClient = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json'
  }
});

export const api = {
  async createGame(mode: 'human_vs_human' | 'human_vs_ai'): Promise<GameState> {
    const response = await apiClient.post<GameState>('/game/new', { mode });
    return response.data;
  },

  async executeAction(gameId: string, action: Omit<ActionRequest, 'actionType'> & { actionType: string }): Promise<ActionResult> {
    const response = await apiClient.post<ActionResult>(`/game/${gameId}/action`, action);
    return response.data;
  },

  async getGameState(gameId: string): Promise<GameState> {
    const response = await apiClient.get<GameState>(`/game/${gameId}/state`);
    return response.data;
  },

  async saveGame(gameId: string, saveName: string): Promise<void> {
    await apiClient.post(`/history/${gameId}/save`, { saveName });
  },

  async getHistory(): Promise<GameRecord[]> {
    const response = await apiClient.get<GameRecord[]>('/history');
    return response.data;
  },

  async getMoves(gameId: string): Promise<ActionLog[]> {
    const response = await apiClient.get<ActionLog[]>(`/history/${gameId}/moves`);
    return response.data;
  },

  async getTurns(gameId: string): Promise<TurnData[]> {
    const response = await apiClient.get<TurnData[]>(`/history/${gameId}/turns`);
    return response.data;
  },

  async deleteGame(gameId: string): Promise<void> {
    await apiClient.delete(`/history/${gameId}`);
  },

  async renameGame(gameId: string, saveName: string): Promise<void> {
    await apiClient.put(`/history/${gameId}/rename`, { saveName });
  }
};