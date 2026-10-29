import React, { useEffect, useRef } from 'react';

export default function CosmicOrb({ appState, isSpeaking, isActive, onClick }) {
  const canvasRef = useRef(null);
  const animFrameRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let angle = 0;

    const render = () => {
      animFrameRef.current = requestAnimationFrame(render);
      const width = canvas.width;
      const height = canvas.height;
      const centerX = width / 2;
      const centerY = height / 2;

      ctx.clearRect(0, 0, width, height);

      // Base radius and pulse parameters based on state
      let baseRadius = 60;
      let pulseSpeed = 0.03;
      let primaryColor = 'rgba(56, 189, 248, '; // Cyan/sky
      let secondaryColor = 'rgba(139, 92, 246, '; // Violet
      let particleCount = 6;

      if (!isActive) {
        baseRadius = 45;
        pulseSpeed = 0.01;
        primaryColor = 'rgba(100, 116, 139, '; // Slate
        secondaryColor = 'rgba(71, 85, 105, ';
      } else if (appState === 'RECORDING') {
        baseRadius = 70;
        pulseSpeed = 0.08;
        primaryColor = 'rgba(244, 63, 94, '; // Rose / Red
        secondaryColor = 'rgba(251, 146, 60, '; // Orange
        particleCount = 12;
      } else if (appState === 'PROCESSING') {
        baseRadius = 65;
        pulseSpeed = 0.06;
        primaryColor = 'rgba(245, 158, 11, '; // Amber
        secondaryColor = 'rgba(236, 72, 153, '; // Pink
        particleCount = 16;
      } else if (appState === 'SPEAKING' || appState === 'SPEAKING_TAIL') {
        baseRadius = 75;
        pulseSpeed = 0.07;
        primaryColor = 'rgba(16, 185, 129, '; // Emerald
        secondaryColor = 'rgba(6, 182, 212, '; // Cyan
        particleCount = 14;
      }

      angle += pulseSpeed;

      // Outer ethereal glow ring
      const outerGlow = ctx.createRadialGradient(
        centerX, centerY, baseRadius * 0.5,
        centerX, centerY, baseRadius * 2.2
      );
      outerGlow.addColorStop(0, primaryColor + '0.4)');
      outerGlow.addColorStop(0.5, secondaryColor + '0.15)');
      outerGlow.addColorStop(1, 'rgba(0, 0, 0, 0)');
      
      ctx.fillStyle = outerGlow;
      ctx.beginPath();
      ctx.arc(centerX, centerY, baseRadius * 2.2, 0, Math.PI * 2);
      ctx.fill();

      // Fluid harmonic layers
      for (let layer = 0; layer < 3; layer++) {
        ctx.beginPath();
        const layerRadius = baseRadius + Math.sin(angle + layer * 1.5) * (layer === 0 ? 8 : 14);
        
        for (let a = 0; a < Math.PI * 2; a += 0.1) {
          const distortion = Math.sin(a * particleCount + angle * (layer + 1)) * 6;
          const r = layerRadius + distortion;
          const x = centerX + Math.cos(a) * r;
          const y = centerY + Math.sin(a) * r;
          if (a === 0) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.closePath();

        const grad = ctx.createLinearGradient(
          centerX - layerRadius, centerY - layerRadius,
          centerX + layerRadius, centerY + layerRadius
        );
        grad.addColorStop(0, primaryColor + (layer === 0 ? '0.7)' : '0.3)'));
        grad.addColorStop(1, secondaryColor + (layer === 0 ? '0.7)' : '0.3)'));
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // Core star nucleus
      const coreGrad = ctx.createRadialGradient(
        centerX, centerY, 0,
        centerX, centerY, baseRadius * 0.7
      );
      coreGrad.addColorStop(0, 'rgba(255, 255, 255, 0.95)');
      coreGrad.addColorStop(0.3, primaryColor + '0.8)');
      coreGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');

      ctx.fillStyle = coreGrad;
      ctx.beginPath();
      ctx.arc(centerX, centerY, baseRadius * 0.7, 0, Math.PI * 2);
      ctx.fill();

      // Orbiting starlight sparks when active
      if (isActive) {
        for (let i = 0; i < 4; i++) {
          const sparkAngle = angle * (i % 2 === 0 ? 1 : -1) + (i * Math.PI) / 2;
          const sparkDist = baseRadius * 1.3 + Math.sin(angle * 2 + i) * 10;
          const sx = centerX + Math.cos(sparkAngle) * sparkDist;
          const sy = centerY + Math.sin(sparkAngle) * sparkDist;

          ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
          ctx.beginPath();
          ctx.arc(sx, sy, 2, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    };

    render();

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
    };
  }, [appState, isSpeaking, isActive]);

  return (
    <div 
      onClick={onClick}
      className="relative flex items-center justify-center cursor-pointer group"
    >
      <canvas
        ref={canvasRef}
        width={340}
        height={340}
        className="w-56 h-56 md:w-72 md:h-72 transition-transform duration-500 group-hover:scale-105"
      />
      
      {/* Center status prompt */}
      <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none select-none">
        <span className="text-[10px] font-mono tracking-widest uppercase font-semibold text-white/80 drop-shadow-md">
          {!isActive 
            ? "TAP TO CONNECT" 
            : appState === 'RECORDING' 
            ? "HEARING YOU..." 
            : appState === 'PROCESSING' 
            ? "THINKING..." 
            : appState === 'SPEAKING' 
            ? "SPEAKING" 
            : "LISTENING"}
        </span>
      </div>
    </div>
  );
}
