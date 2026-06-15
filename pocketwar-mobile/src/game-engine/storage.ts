import type { SavedGame, ActionLog } from '../types/game';

const STORAGE_KEY = 'pocketwar_saved_games';

export const storage = {
  saveGame(game: Omit<SavedGame, 'createdAt'>): void {
    const savedGames = this.getAllGames();
    savedGames.push({
      ...game,
      createdAt: Date.now()
    });
    localStorage.setItem(STORAGE_KEY, JSON.stringify(savedGames));
  },
  
  getAllGames(): SavedGame[] {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      return data ? JSON.parse(data) : [];
    } catch {
      return [];
    }
  },
  
  getGameById(id: string): SavedGame | undefined {
    return this.getAllGames().find(game => game.id === id);
  },
  
  deleteGame(id: string): void {
    const savedGames = this.getAllGames().filter(game => game.id !== id);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(savedGames));
  },
  
  clearAll(): void {
    localStorage.removeItem(STORAGE_KEY);
  }
};