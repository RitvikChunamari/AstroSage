import React, { useState, useEffect } from 'react';
import { Telescope, Compass, Radio, Satellite, Sparkles, ExternalLink } from 'lucide-react';

export default function SpaceHUD({ visual, appState }) {
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    if (visual?.image_url) {
      setIsLoaded(false);
      const img = new Image();
      img.src = visual.image_url;
      img.onload = () => setIsLoaded(true);
    }
  }, [visual?.image_url]);

  if (!visual) {
    return (
      <div className="relative w-full h-full rounded-2xl border border-gray-800 bg-gray-900/60 backdrop-blur-xl flex flex-col items-center justify-center p-8 text-center overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-cyan-500/5 via-transparent to-transparent pointer-events-none" />
        <div className="relative z-10 flex flex-col items-center">
          <div className="w-16 h-16 rounded-full bg-cyan-950/60 border border-cyan-500/30 flex items-center justify-center mb-4 text-cyan-400 animate-pulse">
            <Telescope size={28} />
          </div>
          <h3 className="text-lg font-semibold text-gray-200 tracking-wide font-mono">OBSERVATORY HUD STANDBY</h3>
          <p className="text-xs text-gray-400 max-w-sm mt-2">
            Ask about any galaxy, nebula, black hole, or space agency mission (NASA, ISRO, JWST) to project telemetry.
          </p>
        </div>
        {/* Reticle grid overlay */}
        <div className="absolute inset-4 border border-dashed border-gray-800/80 pointer-events-none rounded-xl" />
      </div>
    );
  }

  return (
    <div className="relative w-full h-full rounded-2xl border border-cyan-500/30 bg-gray-950 overflow-hidden shadow-2xl flex flex-col justify-between group">
      {/* Background Image with Ken Burns zoom */}
      <div className="absolute inset-0 overflow-hidden">
        {visual.image_url && (
          <img
            src={visual.image_url}
            alt={visual.title}
            className={`w-full h-full object-cover transition-opacity duration-1000 animate-kenburns ${
              isLoaded ? 'opacity-75' : 'opacity-20'
            }`}
          />
        )}
        {/* Cinematic Vignette Gradients */}
        <div className="absolute inset-0 bg-gradient-to-t from-gray-950 via-gray-950/40 to-gray-950/70" />
        <div className="absolute inset-0 bg-gradient-to-r from-gray-950/80 via-transparent to-gray-950/80" />
        {/* Scanline Effect */}
        <div className="absolute inset-0 bg-[radial-gradient(#00f0ff_1px,transparent_1px)] [background-size:24px_24px] opacity-15 pointer-events-none" />
      </div>

      {/* Top HUD Header: Telemetry & Mission Agency */}
      <div className="relative z-10 p-5 flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-mono font-semibold uppercase tracking-wider bg-cyan-950/80 border border-cyan-500/40 text-cyan-300 backdrop-blur-md">
              <Satellite size={12} className="animate-spin-slow" />
              {visual.agency || 'DEEP SPACE OBSERVATORY'}
            </span>
            {visual.observatory && (
              <span className="px-2.5 py-1 rounded-full text-[10px] font-mono text-gray-300 bg-gray-900/80 border border-gray-700/50 backdrop-blur-md">
                {visual.observatory}
              </span>
            )}
          </div>
          <h2 className="text-xl md:text-2xl font-bold tracking-tight text-white mt-2 drop-shadow-md">
            {visual.title}
          </h2>
        </div>

        {/* Optical status badge */}
        <div className="flex flex-col items-end gap-1 font-mono text-[10px] text-cyan-400/80">
          <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-black/60 border border-cyan-500/20 backdrop-blur-sm">
            <Radio size={10} className="text-cyan-400 animate-pulse" />
            <span>OPTICAL LINK: ACTIVE</span>
          </div>
          {visual.instrument && (
            <span className="text-gray-400 text-[9px]">{visual.instrument}</span>
          )}
        </div>
      </div>

      {/* Target Reticle in Center */}
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-40">
        <div className="w-24 h-24 border border-cyan-400/30 rounded-full flex items-center justify-center">
          <div className="w-3 h-3 border-t border-l border-cyan-400" />
          <div className="w-1 h-1 bg-cyan-400 rounded-full" />
        </div>
      </div>

      {/* Bottom Telemetry Bar */}
      <div className="relative z-10 p-5 bg-gradient-to-t from-gray-950/95 via-gray-950/80 to-transparent">
        <p className="text-xs text-gray-300 leading-relaxed font-sans line-clamp-2 drop-shadow-sm mb-3">
          {visual.caption}
        </p>

        <div className="grid grid-cols-2 md:grid-cols-3 gap-2 pt-3 border-t border-cyan-500/20 font-mono text-[11px]">
          {visual.target && (
            <div className="flex flex-col">
              <span className="text-gray-500 text-[9px] uppercase tracking-wider">TARGET</span>
              <span className="text-gray-200 font-medium truncate">{visual.target}</span>
            </div>
          )}
          {visual.coordinates && (
            <div className="flex flex-col">
              <span className="text-gray-500 text-[9px] uppercase tracking-wider">COORDINATES</span>
              <span className="text-cyan-300 font-medium truncate">{visual.coordinates}</span>
            </div>
          )}
          {visual.distance && (
            <div className="flex flex-col col-span-2 md:col-span-1">
              <span className="text-gray-500 text-[9px] uppercase tracking-wider">DISTANCE / ERA</span>
              <span className="text-emerald-300 font-medium truncate">{visual.distance}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
