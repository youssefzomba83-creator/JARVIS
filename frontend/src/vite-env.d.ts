/// <reference types="vite/client" />

interface Window {
  jarvis?: {
    backendUrl: string;
    token?: string;
    platform: string;
    minimize: () => void;
    maximize: () => void;
    close: () => void;
    setAlwaysOnTop: (value: boolean) => void;
    openExternal: (url: string) => void;
  };
}
