import { useEffect, useRef } from 'react';

export default function AudioVisualizer({ active, speaking }: { active: boolean; speaking: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    let analyser: AnalyserNode | null = null;
    let context: AudioContext | null = null;
    let frame = 0;
    let cancelled = false;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const draw = () => {
      if (cancelled) return;
      const drawing = canvas.getContext('2d');
      if (!drawing) return;
      const width = canvas.width = canvas.clientWidth * window.devicePixelRatio;
      const height = canvas.height = canvas.clientHeight * window.devicePixelRatio;
      drawing.clearRect(0, 0, width, height);
      const centerX = width / 2;
      const centerY = height / 2;
      const values = new Uint8Array(analyser?.frequencyBinCount || 64);
      analyser?.getByteFrequencyData(values);
      const count = 72;
      for (let index = 0; index < count; index += 1) {
        const value = values.length ? values[Math.floor((index / count) * values.length)] / 255 : 0;
        const amplitude = active ? Math.max(0.025, value) : 0.025 + Math.sin(index * 0.5 + performance.now() / 700) * 0.012;
        const angle = (index / count) * Math.PI * 2;
        const inner = Math.min(width, height) * 0.31;
        const outer = inner + amplitude * Math.min(width, height) * (speaking ? 0.24 : 0.15);
        drawing.strokeStyle = speaking ? '#00FFCC' : '#00F0FF';
        drawing.globalAlpha = 0.25 + amplitude * 0.75;
        drawing.lineWidth = 2 * window.devicePixelRatio;
        drawing.beginPath();
        drawing.moveTo(centerX + Math.cos(angle) * inner, centerY + Math.sin(angle) * inner);
        drawing.lineTo(centerX + Math.cos(angle) * outer, centerY + Math.sin(angle) * outer);
        drawing.stroke();
      }
      frame = requestAnimationFrame(draw);
    };
    const start = async () => {
      if (!active) {
        draw();
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = stream;
        context = new AudioContext();
        const source = context.createMediaStreamSource(stream);
        analyser = context.createAnalyser();
        analyser.fftSize = 128;
        analyser.smoothingTimeConstant = 0.82;
        source.connect(analyser);
        draw();
      } catch {
        draw();
      }
    };
    start();
    return () => {
      cancelled = true;
      cancelAnimationFrame(frame);
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      context?.close();
    };
  }, [active, speaking]);

  return <canvas className="audio-visualizer" ref={canvasRef} aria-label="Live microphone frequency visualizer" />;
}
