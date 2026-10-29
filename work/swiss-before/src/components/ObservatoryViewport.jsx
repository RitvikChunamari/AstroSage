import React, { useState, useEffect } from 'react';
import { Maximize2, Minimize2 } from 'lucide-react';

export default function ObservatoryViewport({ visual, appState, streamingText }) {
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [imgLoaded, setImgLoaded] = useState(false);

  const defaultVisual = {
    title: "Deep Space Survey",
    agency: "James Webb",
    observatory: "NIRCam Array",
    target: "SMACS 0723",
    coordinates: "RA 07h 23m · Dec -73° 26′",
    distance: "13.1B Light-Years",
    caption: "Deepest and sharpest infrared view of the early universe captured by Webb's Near-Infrared Camera.",
    image_url: "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b6/Webb%27s_First_Deep_Field.jpg/1280px-Webb%27s_First_Deep_Field.jpg"
  };

  const current = visual || defaultVisual;

  useEffect(() => {
    if (current?.image_url) {
      setImgLoaded(false);
      const img = new Image();
      img.src = current.image_url;
      img.onload = () => setImgLoaded(true);
      img.onerror = () => setImgLoaded(true);
    }
  }, [current?.image_url]);

  return (
    <div className={`h-full flex flex-col justify-between bg-[#08090e]/80 border border-white/10 rounded-2xl md:rounded-3xl p-4 md:p-5 backdrop-blur-2xl shadow-2xl transition-all duration-300 relative overflow-hidden group ${
      isFullscreen ? 'fixed inset-0 z-50 bg-black/95 p-6 md:p-10 rounded-none' : ''
    }`}>
      
      {/* Box Header */}
      <div className="flex items-center justify-between pb-3 border-b border-white/[0.06] shrink-0">
        <div className="flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
          <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-300 uppercase">
            CELESTIAL VIEWPORT
          </span>
        </div>

        <button
          onClick={() => setIsFullscreen(!isFullscreen)}
          className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-neutral-400 hover:text-white transition-all cursor-pointer"
          title={isFullscreen ? "Exit Fullscreen" : "Fullscreen View"}
        >
          {isFullscreen ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
        </button>
      </div>

      {/* Main Celestial Frame */}
      <div className="flex-1 min-h-[220px] my-3 relative rounded-xl md:rounded-2xl overflow-hidden border border-white/10 bg-black flex items-center justify-center">
        {current.image_url && (
          <img
            key={current.image_url}
            src={current.image_url}
            alt={current.title}
            referrerPolicy="no-referrer"
            onError={() => setImgLoaded(true)}
            className={`w-full h-full object-cover transition-opacity duration-700 ease-out ${
              imgLoaded ? 'opacity-100' : 'opacity-0'
            }`}
          />
        )}

        {/* Loading shimmer fallback */}
        {!imgLoaded && (
          <div className="absolute inset-0 flex items-center justify-center text-neutral-600 font-mono text-xs">
            Aligning optical telemetry...
          </div>
        )}

        {/* Floating Subtitle Caption in Fullscreen mode so speech text is never lost */}
        {isFullscreen && streamingText && (
          <div className="absolute bottom-8 inset-x-8 max-w-3xl mx-auto p-4 rounded-2xl bg-black/85 border border-white/15 backdrop-blur-xl text-center text-white text-base md:text-lg font-light shadow-2xl animate-fade-in">
            {streamingText}
            <span className="inline-block w-1.5 h-4 bg-cyan-400 ml-1.5 animate-pulse align-middle" />
          </div>
        )}
      </div>

      {/* Box Footer / Clean Swiss Caption */}
      <div className="pt-2 border-t border-white/[0.06] shrink-0 flex flex-col gap-1">
        <div className="flex items-baseline justify-between gap-3">
          <div className="flex items-baseline gap-2.5">
            <h2 className="text-lg md:text-xl font-light tracking-tight text-white font-sans">
              {current.title}
            </h2>
            {current.target && current.target.toLowerCase() !== current.title.toLowerCase() && (
              <span className="text-xs font-mono text-neutral-400 tracking-wider">
                {current.target}
              </span>
            )}
          </div>
          {current.distance && (
            <span className="text-xs font-mono text-neutral-400 tracking-wider shrink-0">
              {current.distance}
            </span>
          )}
        </div>

        {current.caption && (
          <p className="text-xs font-light text-neutral-400 line-clamp-2 leading-relaxed mt-0.5">
            {current.caption}
          </p>
        )}
      </div>

    </div>
  );
}
