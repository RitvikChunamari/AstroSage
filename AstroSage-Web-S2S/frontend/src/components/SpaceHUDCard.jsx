import React, { useState } from 'react';
import { Satellite, Radio, Maximize2, Minimize2, X, Compass, ExternalLink } from 'lucide-react';

export default function SpaceHUDCard({ visual, onClose }) {
  const [isFullscreen, setIsFullscreen] = useState(false);

  if (!visual) return null;

  return (
    <>
      {/* Floating Glassmorphic HUD Card */}
      <div 
        className={`transition-all duration-500 z-30 ${
          isFullscreen 
            ? 'fixed inset-4 md:inset-8 bg-gray-950/95 border border-cyan-500/40 rounded-3xl p-6 md:p-8 flex flex-col justify-between backdrop-blur-3xl shadow-2xl' 
            : 'absolute top-20 right-6 w-80 md:w-96 bg-gray-950/80 border border-white/10 hover:border-cyan-500/40 rounded-2xl p-5 backdrop-blur-2xl shadow-2xl text-left'
        }`}
      >
        {/* Reticle Accents */}
        <div className="absolute top-2 left-2 w-2 h-2 border-t-2 border-l-2 border-cyan-400 opacity-60" />
        <div className="absolute top-2 right-2 w-2 h-2 border-t-2 border-r-2 border-cyan-400 opacity-60" />
        <div className="absolute bottom-2 left-2 w-2 h-2 border-b-2 border-l-2 border-cyan-400 opacity-60" />
        <div className="absolute bottom-2 right-2 w-2 h-2 border-b-2 border-r-2 border-cyan-400 opacity-60" />

        {/* Card Header */}
        <div className="flex items-start justify-between gap-3 mb-3">
          <div>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[9px] font-mono font-semibold uppercase tracking-wider bg-cyan-950/90 border border-cyan-500/40 text-cyan-300">
                <Satellite size={10} className="animate-spin-slow" />
                {visual.agency || 'DEEP SPACE OBSERVATORY'}
              </span>
              {visual.observatory && (
                <span className="px-2 py-0.5 rounded-full text-[9px] font-mono text-gray-400 bg-white/5 border border-white/10">
                  {visual.observatory}
                </span>
              )}
            </div>
            <h3 className="text-base md:text-lg font-bold text-white tracking-tight mt-1.5 line-clamp-1">
              {visual.title}
            </h3>
          </div>

          <div className="flex items-center gap-1">
            <button
              onClick={() => setIsFullscreen(!isFullscreen)}
              className="p-1.5 rounded-lg bg-white/5 hover:bg-white/15 text-gray-400 hover:text-white transition-colors"
              title={isFullscreen ? "Exit Fullscreen" : "Fullscreen HUD"}
            >
              {isFullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
            </button>
            {onClose && (
              <button
                onClick={onClose}
                className="p-1.5 rounded-lg bg-white/5 hover:bg-white/15 text-gray-400 hover:text-white transition-colors"
                title="Dismiss"
              >
                <X size={14} />
              </button>
            )}
          </div>
        </div>

        {/* Fullscreen Image Preview */}
        {isFullscreen && visual.image_url && (
          <div className="flex-1 my-4 relative rounded-2xl overflow-hidden border border-white/10 bg-black">
            <img 
              src={visual.image_url} 
              alt={visual.title} 
              className="w-full h-full object-contain"
            />
          </div>
        )}

        {/* Scientific Caption */}
        <p className="text-xs text-gray-300 font-sans leading-relaxed line-clamp-3 mb-3">
          {visual.caption}
        </p>

        {/* Telemetry Grid */}
        <div className="grid grid-cols-2 gap-2 pt-2.5 border-t border-white/10 font-mono text-[10px]">
          {visual.target && (
            <div>
              <span className="text-gray-500 uppercase tracking-wider block text-[8px]">TARGET</span>
              <span className="text-gray-200 font-medium truncate block">{visual.target}</span>
            </div>
          )}
          {visual.coordinates && (
            <div>
              <span className="text-gray-500 uppercase tracking-wider block text-[8px]">COORDINATES</span>
              <span className="text-cyan-300 font-medium truncate block">{visual.coordinates}</span>
            </div>
          )}
          {visual.distance && (
            <div className="col-span-2">
              <span className="text-gray-500 uppercase tracking-wider block text-[8px]">DISTANCE / LIGHT-TRAVEL</span>
              <span className="text-emerald-300 font-medium truncate block">{visual.distance}</span>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
