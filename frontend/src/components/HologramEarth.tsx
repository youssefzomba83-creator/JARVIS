import { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { feature } from 'topojson-client';
import worldData from 'world-atlas/countries-110m.json';
import { useJarvisStore } from '../stores/useJarvisStore';
import type { AIState } from '../types';

function coordinates(value: unknown, output: number[][]): number[][] {
  if (typeof value === 'number') return output;
  if (Array.isArray(value)) {
    if (value.length >= 2 && typeof value[0] === 'number' && typeof value[1] === 'number') {
      output.push(value as number[]);
    } else {
      value.forEach((entry) => coordinates(entry, output));
    }
  }
  return output;
}

function pointOnSphere(longitude: number, latitude: number, radius = 1.015) {
  const phi = (90 - latitude) * (Math.PI / 180);
  const theta = (longitude + 180) * (Math.PI / 180);
  return new THREE.Vector3(
    -radius * Math.sin(phi) * Math.cos(theta),
    radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.sin(theta),
  );
}

function circle(radius: number, color: string | number, opacity: number) {
  const points: THREE.Vector3[] = [];
  for (let index = 0; index <= 128; index += 1) {
    const angle = (index / 128) * Math.PI * 2;
    points.push(new THREE.Vector3(Math.cos(angle) * radius, Math.sin(angle) * radius, 0));
  }
  const geometry = new THREE.BufferGeometry().setFromPoints(points);
  const material = new THREE.LineBasicMaterial({ color, transparent: true, opacity });
  return new THREE.LineLoop(geometry, material);
}

export default function HologramEarth({ state }: { state: AIState }) {
  const mount = useRef<HTMLDivElement>(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    if (!mount.current) return;
    const container = mount.current;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    camera.position.z = 4.2;
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setClearColor(0x000000, 0);
    container.appendChild(renderer.domElement);

    const globe = new THREE.Group();
    scene.add(globe);
    const sphere = new THREE.Mesh(
      new THREE.SphereGeometry(1, 64, 64),
      new THREE.MeshBasicMaterial({ color: 0x06121f, transparent: true, opacity: 0.72 }),
    );
    globe.add(sphere);
    const grid = new THREE.Mesh(
      new THREE.SphereGeometry(1.003, 24, 16),
      new THREE.MeshBasicMaterial({ color: 0x0077ff, wireframe: true, transparent: true, opacity: 0.16 }),
    );
    globe.add(grid);

    const geography = feature(worldData as any, (worldData as any).objects.countries) as any;
    const positions: number[] = [];
    geography.features.forEach((entry: any) => {
      coordinates(entry.geometry.coordinates, []).forEach((coordinate, index) => {
        if (index % 3 !== 0) return;
        const point = pointOnSphere(coordinate[0], coordinate[1]);
        positions.push(point.x, point.y, point.z);
      });
    });
    const pointsGeometry = new THREE.BufferGeometry();
    pointsGeometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    const pointsMaterial = new THREE.PointsMaterial({ color: 0x00f0ff, size: 0.012, transparent: true, opacity: 0.9 });
    globe.add(new THREE.Points(pointsGeometry, pointsMaterial));

    const atmosphere = new THREE.Mesh(
      new THREE.SphereGeometry(1.09, 48, 48),
      new THREE.MeshBasicMaterial({ color: 0x0077ff, transparent: true, opacity: 0.07, side: THREE.BackSide }),
    );
    scene.add(atmosphere);
    const rings = [circle(1.35, 0x00f0ff, 0.42), circle(1.52, 0x0077ff, 0.25), circle(1.72, 0x00f0ff, 0.15)];
    rings.forEach((ring, index) => {
      ring.rotation.x = Math.PI / 2 + index * 0.22;
      ring.rotation.y = index * 0.35;
      scene.add(ring);
    });

    const arcMaterial = new THREE.LineBasicMaterial({ color: 0x00f0ff, transparent: true, opacity: 0.5 });
    const arcs: THREE.Line[] = [];
    [[-74, 40, 2, 48], [10, 50, 100, 35], [-150, -20, 20, -35]].forEach(([fromLon, fromLat, toLon, toLat]) => {
      const start = pointOnSphere(fromLon, fromLat, 1.04);
      const end = pointOnSphere(toLon, toLat, 1.04);
      const midpoint = start.clone().lerp(end, 0.5).normalize().multiplyScalar(1.45);
      const curve = new THREE.QuadraticBezierCurve3(start, midpoint, end);
      const arc = new THREE.Line(new THREE.BufferGeometry().setFromPoints(curve.getPoints(40)), arcMaterial.clone());
      arcs.push(arc);
      globe.add(arc);
    });

    const starPositions: number[] = [];
    for (let index = 0; index < 180; index += 1) {
      const vector = new THREE.Vector3().randomDirection().multiplyScalar(2.2 + Math.random() * 2.5);
      starPositions.push(vector.x, vector.y, vector.z);
    }
    const starGeometry = new THREE.BufferGeometry();
    starGeometry.setAttribute('position', new THREE.Float32BufferAttribute(starPositions, 3));
    scene.add(new THREE.Points(starGeometry, new THREE.PointsMaterial({ color: 0x87a9c4, size: 0.012, transparent: true, opacity: 0.55 })));

    let dragging = false;
    let previousX = 0;
    const onPointerDown = (event: PointerEvent) => {
      dragging = true;
      previousX = event.clientX;
      renderer.domElement.setPointerCapture(event.pointerId);
    };
    const onPointerMove = (event: PointerEvent) => {
      if (!dragging) return;
      useJarvisStore.getState().rotateGlobe((event.clientX - previousX) * 0.008);
      previousX = event.clientX;
    };
    const onPointerUp = () => { dragging = false; };
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      useJarvisStore.getState().zoomGlobe(event.deltaY > 0 ? -0.08 : 0.08);
    };
    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointermove', onPointerMove);
    renderer.domElement.addEventListener('pointerup', onPointerUp);
    renderer.domElement.addEventListener('wheel', onWheel, { passive: false });

    const resize = () => {
      const width = container.clientWidth || 600;
      const height = container.clientHeight || 600;
      renderer.setSize(width, height);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(container);
    resize();
    const clock = new THREE.Clock();
    let frame = 0;
    const animate = () => {
      frame = requestAnimationFrame(animate);
      const delta = clock.getDelta();
      const current = useJarvisStore.getState();
      const thinking = stateRef.current === 'thinking';
      const speaking = stateRef.current === 'speaking';
      globe.rotation.y += delta * (thinking ? 0.42 : speaking ? 0.18 : 0.07);
      globe.rotation.y += (current.globeRotation - globe.rotation.y) * 0.08;
      const zoom = current.globeZoom;
      camera.position.z += (4.2 / zoom - camera.position.z) * 0.08;
      rings.forEach((ring, index) => {
        ring.rotation.z += delta * (thinking ? 0.8 : 0.18) * (index % 2 ? -1 : 1);
        const material = ring.material as THREE.LineBasicMaterial;
        material.opacity = 0.18 + Math.sin(clock.elapsedTime * 2 + index) * 0.1 + (speaking ? 0.2 : 0);
      });
      arcs.forEach((arc, index) => {
        (arc.material as THREE.LineBasicMaterial).opacity = 0.25 + Math.sin(clock.elapsedTime * 1.5 + index) * 0.2;
      });
      pointsMaterial.opacity = stateRef.current === 'error' ? 0.35 : 0.9;
      renderer.render(scene, camera);
    };
    animate();
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointermove', onPointerMove);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);
      renderer.domElement.removeEventListener('wheel', onWheel);
      scene.traverse((object) => {
        if (object instanceof THREE.Mesh || object instanceof THREE.Line || object instanceof THREE.Points) {
          object.geometry.dispose();
          const material = object.material as THREE.Material | THREE.Material[];
          Array.isArray(material) ? material.forEach((item) => item.dispose()) : material.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, []);

  return (
    <div className="hologram-earth">
      <div className="earth-canvas" ref={mount} />
      <div className="earth-reticle" aria-hidden="true"><span /><span /><span /><span /></div>
      <div className="earth-label">GEOSYNC // LIVE</div>
      <button className="icon-button earth-reset" onClick={() => useJarvisStore.getState().resetGlobe()} title="Reset globe orientation">↺</button>
    </div>
  );
}
