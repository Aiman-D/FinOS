import React, { useRef, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Stars, Text, Float } from '@react-three/drei';
import * as THREE from 'three';

const Building = ({ position, color, height, label }: { position: [number, number, number], color: string, height: number, label: string }) => {
  const meshRef = useRef<THREE.Mesh>(null);
  const [hovered, setHover] = useState(false);

  return (
    <group position={position}>
      <mesh
        ref={meshRef}
        position={[0, height / 2, 0]}
        onPointerOver={() => setHover(true)}
        onPointerOut={() => setHover(false)}
      >
        <boxGeometry args={[1, height, 1]} />
        <meshStandardMaterial color={hovered ? '#ffffff' : color} metalness={0.8} roughness={0.2} />
      </mesh>
      {/* Label above building */}
      <Float speed={2} rotationIntensity={0} floatIntensity={0.5}>
        <Text
          position={[0, height + 0.8, 0]}
          fontSize={0.4}
          color="white"
          anchorX="center"
          anchorY="middle"
        >
          {label}
        </Text>
        <Text
          position={[0, height + 0.3, 0]}
          fontSize={0.25}
          color="#888"
          anchorX="center"
          anchorY="middle"
        >
          ₹{height * 10}L
        </Text>
      </Float>
    </group>
  );
};

export const WealthCity: React.FC = () => {
  return (
    <div className="w-full h-full bg-[#0a0a0a] relative flex flex-col">
      <header className="px-6 py-4 border-b border-border bg-[#0a0a0a]/80 backdrop-blur-md absolute top-0 w-full z-10 flex justify-between items-center">
        <div>
          <h1 className="text-lg font-bold text-white">Wealth City (WebGL)</h1>
          <p className="text-xs text-secondaryText">Real-time 3D visualization of your net worth</p>
        </div>
      </header>

      <div className="flex-1 w-full h-full">
        <Canvas camera={{ position: [5, 5, 8], fov: 50 }}>
          <color attach="background" args={['#050505']} />
          <ambientLight intensity={0.5} />
          <pointLight position={[10, 10, 10]} intensity={1} />
          <spotLight position={[-10, 10, 10]} angle={0.15} penumbra={1} intensity={1} castShadow />
          
          <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />
          
          {/* Ground */}
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
            <planeGeometry args={[50, 50]} />
            <meshStandardMaterial color="#111111" metalness={0.9} roughness={0.1} />
          </mesh>

          {/* Grid Helper */}
          <gridHelper args={[50, 50, '#333333', '#222222']} />

          {/* Portfolio Assets as Buildings */}
          <Building position={[-2, 0, 0]} color="#3b82f6" height={5.5} label="Equities" />
          <Building position={[0, 0, 2]} color="#10b981" height={3.2} label="Mutual Funds" />
          <Building position={[2, 0, -1]} color="#f59e0b" height={1.8} label="Crypto" />
          <Building position={[-1, 0, -3]} color="#8b5cf6" height={4.0} label="Real Estate" />
          <Building position={[3, 0, 3]} color="#ef4444" height={1.2} label="Debt" />

          <OrbitControls 
            enablePan={true}
            enableZoom={true}
            enableRotate={true}
            maxPolarAngle={Math.PI / 2 - 0.05} // don't go below ground
          />
        </Canvas>
      </div>
    </div>
  );
};
