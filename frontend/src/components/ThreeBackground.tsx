import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { MotionValue } from 'framer-motion';
import * as THREE from 'three';

// Dynamic 3D Logo that morphs based on scroll position
function AnimatedLogo({ scrollProgress }: { scrollProgress?: MotionValue<number> }) {
  const groupRef = useRef<any>(null);

  // The three states of the FinOS logo
  const diamondRef = useRef<any>(null); // Wealth / Premium
  const vaultRef = useRef<any>(null);   // Security / Infrastructure
  const swarmRef = useRef<any>(null);   // Multi-agent network

  useFrame((_, delta) => {
    // Base gentle rotation for the whole logo group
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.3;
      groupRef.current.rotation.x += delta * 0.1;
    }

    const scroll = scrollProgress ? scrollProgress.get() : 0;

    // Zoom out effect as we scroll deeper into the page
    if (groupRef.current) {
      groupRef.current.position.z = THREE.MathUtils.lerp(-3, 1, scroll);
    }

    // State 1: The FinOS Diamond (Visible in Hero section 0 to 0.4)
    if (diamondRef.current) {
      const targetScale = scroll < 0.4 ? 1 - (scroll / 0.4) : 0;
      diamondRef.current.scale.setScalar(THREE.MathUtils.lerp(diamondRef.current.scale.x, targetScale, 0.1));
    }

    // State 2: The Vault Cube (Visible in Features/Security section 0.3 to 0.7)
    if (vaultRef.current) {
      vaultRef.current.rotation.z -= delta * 0.2;
      let targetScale = 0;
      if (scroll > 0.3 && scroll < 0.7) {
        targetScale = 1 - Math.abs(scroll - 0.5) * 2.5;
      }
      targetScale = Math.max(0, targetScale);
      vaultRef.current.scale.setScalar(THREE.MathUtils.lerp(vaultRef.current.scale.x, targetScale, 0.1));
    }

    // State 3: The Agent Swarm Network (Visible in Agents section > 0.6)
    if (swarmRef.current) {
      swarmRef.current.rotation.x -= delta * 0.2;
      const targetScale = scroll > 0.6 ? Math.min(1, (scroll - 0.6) / 0.4) : 0;
      swarmRef.current.scale.setScalar(THREE.MathUtils.lerp(swarmRef.current.scale.x, targetScale, 0.1));
    }
  });

  return (
    <group ref={groupRef}>
      {/* 1. The Diamond (Hero) */}
      <mesh ref={diamondRef}>
        <octahedronGeometry args={[2, 0]} />
        <meshBasicMaterial color="#ffffff" wireframe={true} transparent opacity={0.8} />
      </mesh>

      {/* 2. The Vault (Features) */}
      <mesh ref={vaultRef} scale={0}>
        <boxGeometry args={[2.5, 2.5, 2.5]} />
        <meshBasicMaterial color="#ffffff" wireframe={true} transparent opacity={0.6} />
      </mesh>

      {/* 3. The Swarm (Agents) */}
      <mesh ref={swarmRef} scale={0}>
        <icosahedronGeometry args={[3, 1]} />
        <meshBasicMaterial color="#ffffff" wireframe={true} transparent opacity={0.4} />
      </mesh>
    </group>
  );
}

export const ThreeBackground: React.FC<{ scrollProgress?: MotionValue<number> }> = ({ scrollProgress }) => {
  return (
    <div className="absolute inset-0 z-0 pointer-events-none mix-blend-screen opacity-100">
      <Canvas camera={{ position: [0, 0, 3], fov: 60 }}>
        <AnimatedLogo scrollProgress={scrollProgress} />
      </Canvas>
    </div>
  );
};
