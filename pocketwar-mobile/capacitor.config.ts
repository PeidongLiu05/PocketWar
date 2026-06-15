import { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.pocketwar.app',
  appName: 'PocketWar',
  webDir: 'dist',
  bundledWebRuntime: false,
  plugins: {
    Preferences: {
      syncInterval: 3000
    }
  }
};

export default config;