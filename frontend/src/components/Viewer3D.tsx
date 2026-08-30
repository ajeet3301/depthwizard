import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

export default function Viewer3D({ glbUrl }: { glbUrl: string }) {
  const mountRef = useRef<HTMLDivElement>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const flythroughRef = useRef(false);
  const keysRef = useRef<Record<string, boolean>>({});

  useEffect(() => {
    const mount = mountRef.current!;
    const width = mount.clientWidth;
    const height = 520;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x05070a);
    scene.fog = new THREE.Fog(0x05070a, 200, 900);

    const camera = new THREE.PerspectiveCamera(55, width / height, 0.1, 5000);
    camera.position.set(0, 180, 260);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    mount.appendChild(renderer.domElement);

    const hemi = new THREE.HemisphereLight(0xffffff, 0x222233, 1.1);
    scene.add(hemi);
    const sun = new THREE.DirectionalLight(0xffffff, 1.2);
    sun.position.set(200, 400, 150);
    scene.add(sun);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    const loader = new GLTFLoader();
    let terrainCenter = new THREE.Vector3();
    let flightAngle = 0;
    let flightRadius = 300;

    loader.load(
      glbUrl,
      (gltf) => {
        scene.add(gltf.scene);
        const box = new THREE.Box3().setFromObject(gltf.scene);
        const size = box.getSize(new THREE.Vector3());
        const center = box.getCenter(new THREE.Vector3());
        terrainCenter = center;
        flightRadius = Math.max(size.x, size.y, size.z) * 0.9;
        camera.position.set(center.x, size.y + Math.max(size.x, size.z) * 0.4, center.z + Math.max(size.x, size.z) * 0.8);
        controls.target.copy(center);
        controls.update();
        setLoading(false);
      },
      undefined,
      (err) => { console.error(err); setError("Could not load terrain mesh."); setLoading(false); }
    );

    const onKeyDown = (e: KeyboardEvent) => { keysRef.current[e.key.toLowerCase()] = true; };
    const onKeyUp = (e: KeyboardEvent) => { keysRef.current[e.key.toLowerCase()] = false; };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);

    let raf = 0;
    const clock = new THREE.Clock();
    const animate = () => {
      raf = requestAnimationFrame(animate);
      const dt = clock.getDelta();
      const speed = 120 * dt;
      const forward = new THREE.Vector3();
      camera.getWorldDirection(forward);
      const right = new THREE.Vector3().crossVectors(forward, camera.up).normalize();

      if (!flythroughRef.current) {
        const k = keysRef.current;
        if (k["w"]) camera.position.addScaledVector(forward, speed);
        if (k["s"]) camera.position.addScaledVector(forward, -speed);
        if (k["a"]) camera.position.addScaledVector(right, -speed);
        if (k["d"]) camera.position.addScaledVector(right, speed);
        controls.update();
      } else {
        flightAngle += dt * 0.25;
        camera.position.x = terrainCenter.x + Math.cos(flightAngle) * flightRadius;
        camera.position.z = terrainCenter.z + Math.sin(flightAngle) * flightRadius;
        camera.position.y = terrainCenter.y + flightRadius * 0.35;
        camera.lookAt(terrainCenter);
      }

      renderer.render(scene, camera);
    };
    animate();

    const onResize = () => {
      const w = mount.clientWidth;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener("resize", onResize);

    (mount as any)._reset = () => {
      flythroughRef.current = false;
      controls.target.copy(terrainCenter);
      camera.position.set(terrainCenter.x, flightRadius * 0.5, terrainCenter.z + flightRadius);
      controls.update();
    };
    (mount as any)._toggleFlight = () => { flythroughRef.current = !flythroughRef.current; };

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
      mount.removeChild(renderer.domElement);
    };
  }, [glbUrl]);

  return (
    <div className="viewer-wrap">
      <div className="viewer-hint">
        Drag: rotate · Scroll: zoom · Right-drag: pan · WASD: fly {loading && "· loading mesh…"}
        {error && ` · ${error}`}
      </div>
      <div ref={mountRef} style={{ width: "100%", height: 520 }} />
      <div className="viewer-controls">
        <button className="btn secondary" onClick={() => (mountRef.current as any)?._toggleFlight()}>
          Toggle flythrough
        </button>
        <button className="btn secondary" onClick={() => (mountRef.current as any)?._reset()}>
          Reset camera
        </button>
      </div>
    </div>
  );
}
