import { useEffect, useRef, useState } from 'react';
import { Camera, CameraOff, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { useJarvisStore } from '../stores/useJarvisStore';

type Landmark = number[];

export default function HandTracking() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const frameRef = useRef<number | null>(null);
  const lastGestureRef = useRef('');
  const [enabled, setEnabled] = useState(false);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [deviceId, setDeviceId] = useState('');
  const [gesture, setGesture] = useState('Camera off');
  const [error, setError] = useState('');
  const [landmarks, setLandmarks] = useState<Landmark[]>([]);
  const rotateGlobe = useJarvisStore((state) => state.rotateGlobe);
  const zoomGlobe = useJarvisStore((state) => state.zoomGlobe);
  const toggleMedia = useJarvisStore((state) => state.toggleMedia);
  const setAIState = useJarvisStore((state) => state.setAIState);

  const stop = () => {
    if (frameRef.current) window.clearTimeout(frameRef.current);
    frameRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setEnabled(false);
    setLandmarks([]);
    lastGestureRef.current = '';
    setGesture('Camera off');
  };

  useEffect(() => () => {
    if (frameRef.current) window.clearTimeout(frameRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  const start = async () => {
    setError('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: deviceId ? { deviceId: { exact: deviceId } } : true, audio: false });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setEnabled(true);
      setGesture('Open palm to activate');
      const cameraDevices = (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === 'videoinput');
      setDevices(cameraDevices);
      const capture = async () => {
        if (!streamRef.current || !videoRef.current || !canvasRef.current) return;
        const video = videoRef.current;
        if (video.readyState >= 2) {
          const canvas = canvasRef.current;
          canvas.width = 320;
          canvas.height = 240;
          const context = canvas.getContext('2d');
          context?.drawImage(video, 0, 0, canvas.width, canvas.height);
          try {
            const result = await api<{ gesture: string; hands: Landmark[][] }>('/api/vision/gesture', {
              method: 'POST',
              body: JSON.stringify({ image: canvas.toDataURL('image/jpeg', 0.65) }),
            });
            setGesture(result.gesture.replaceAll('_', ' '));
            setLandmarks(result.hands[0] || []);
            if (result.gesture !== lastGestureRef.current) {
              if (result.gesture === 'pinch') rotateGlobe(0.025);
              if (result.gesture === 'two_hands') zoomGlobe(0.01);
              if (result.gesture === 'thumbs_up') setAIState('listening');
              if (result.gesture === 'closed_fist') setAIState('idle');
              if (result.gesture === 'victory') toggleMedia();
              lastGestureRef.current = result.gesture;
            }
          } catch (reason) {
            setError(reason instanceof Error ? reason.message : 'Hand tracking is unavailable');
          }
        }
        frameRef.current = window.setTimeout(capture, 400);
      };
      capture();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Camera permission was not granted');
    }
  };

  const connections = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];

  return (
    <section className="panel hand-panel">
      <div className="panel-title"><span>HAND TRACKING</span><button className="text-button" onClick={enabled ? stop : start}>{enabled ? <CameraOff size={13} /> : <Camera size={13} />}{enabled ? 'Disable' : 'Enable'}</button></div>
      <div className="camera-preview">
        <video ref={videoRef} muted playsInline />
        <canvas ref={canvasRef} hidden />
        {enabled && <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="landmark-overlay">
          {connections.map(([from, to], index) => landmarks[from] && landmarks[to] ? <line key={index} x1={landmarks[from][0] * 100} y1={landmarks[from][1] * 100} x2={landmarks[to][0] * 100} y2={landmarks[to][1] * 100} /> : null)}
          {landmarks.map((point, index) => <circle key={index} cx={point[0] * 100} cy={point[1] * 100} r="1.4" />)}
        </svg>}
        {!enabled && <div className="camera-off"><Camera size={28} /><span>Camera is private and off</span></div>}
      </div>
      <div className="camera-controls">
        <select aria-label="Camera selection" value={deviceId} onChange={(event) => setDeviceId(event.target.value)}>
          <option value="">Default camera</option>
          {devices.map((device, index) => <option key={device.deviceId} value={device.deviceId}>Camera {index + 1}</option>)}
        </select>
        <button className="icon-button" title="Refresh cameras" onClick={async () => setDevices((await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === 'videoinput'))}><RefreshCw size={13} /></button>
      </div>
      <div className="gesture-readout"><span>GESTURE</span><strong>{gesture}</strong></div>
      {error && <p className="error-text">{error}</p>}
      <p className="panel-hint">Pinch: rotate · Two hands: zoom · Thumbs up: listen · Fist: sleep · Victory: media</p>
    </section>
  );
}
