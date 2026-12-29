import { useEffect, useRef } from "react";
import * as THREE from "three";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

// Previews a staged STL file of the Change Set.
export default function StlViewer({ url }: { url: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const w = el.clientWidth || 480, h = 320;
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(w, h);
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf3f4f6);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x444444, 2.5));
    const camera = new THREE.PerspectiveCamera(45, w / h, 0.1, 10000);
    const controls = new OrbitControls(camera, renderer.domElement);
    let frame = 0;
    new STLLoader().load(url, (geo) => {
      geo.computeVertexNormals();
      geo.center();
      geo.computeBoundingSphere();
      const r = geo.boundingSphere?.radius || 10;
      scene.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x4a7bd0 })));
      camera.position.set(r * 1.8, r * 1.4, r * 1.8);
      camera.far = r * 100;
      camera.updateProjectionMatrix();
    });
    const loop = () => { controls.update(); renderer.render(scene, camera); frame = requestAnimationFrame(loop); };
    loop();
    return () => { cancelAnimationFrame(frame); controls.dispose(); renderer.dispose(); el.removeChild(renderer.domElement); };
  }, [url]);
  return <div className="stl" ref={ref} />;
}
