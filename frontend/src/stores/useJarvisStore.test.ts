import { describe, expect, it } from 'vitest';
import { useJarvisStore } from './useJarvisStore';

 describe('JARVIS store', () => {
  it('clamps globe zoom and accumulates rotation', () => {
    useJarvisStore.getState().resetGlobe();
    useJarvisStore.getState().rotateGlobe(0.5);
    useJarvisStore.getState().zoomGlobe(10);
    expect(useJarvisStore.getState().globeRotation).toBe(0.5);
    expect(useJarvisStore.getState().globeZoom).toBe(2.5);
    useJarvisStore.getState().zoomGlobe(-10);
    expect(useJarvisStore.getState().globeZoom).toBe(0.55);
  });

  it('appends conversation messages', () => {
    const before = useJarvisStore.getState().messages.length;
    useJarvisStore.getState().addMessage({ id: 'test', role: 'user', content: 'Hello' });
    expect(useJarvisStore.getState().messages).toHaveLength(before + 1);
  });
});
