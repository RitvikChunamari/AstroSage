import React, { useRef, useEffect } from 'react';
import { X, Trash2, Radio, Sparkles } from 'lucide-react';

export default function TransmissionLogs({ isOpen, onClose, messages, onClear }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current && isOpen) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-y-0 right-0 w-full sm:w-[460px] bg-[#090a0f]/95 border-l border-white/10 backdrop-blur-3xl z-50 flex flex-col shadow-2xl transition-all duration-300">
      {/* Header */}
      <div className="h-16 px-6 border-b border-white/10 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <h2 className="text-xs font-mono font-semibold tracking-[0.2em] text-white uppercase">
            HISTORY
          </h2>
          {messages.length > 0 && (
            <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/5 text-neutral-400 border border-white/10">
              {messages.length}
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          {messages.length > 0 && onClear && (
            <button
              onClick={onClear}
              className="p-2 rounded-full bg-white/5 hover:bg-white/10 text-neutral-400 hover:text-rose-400 transition-colors"
              title="Clear Logs"
            >
              <Trash2 size={14} />
            </button>
          )}
          <button
            onClick={onClose}
            className="p-2 rounded-full bg-white/5 hover:bg-white/10 text-neutral-400 hover:text-white transition-colors"
          >
            <X size={15} />
          </button>
        </div>
      </div>

      {/* Message Feed */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-neutral-500 py-20">
            <p className="text-xs font-mono tracking-wider text-neutral-400">
              No previous transmissions
            </p>
            <p className="text-[11px] text-neutral-500 max-w-xs mt-1.5 leading-relaxed">
              Ask anything about planets, nebulae, galaxies, or celestial missions.
            </p>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className="flex flex-col gap-1.5 text-sm">
              <div className="flex items-center gap-2">
                <span
                  className={`text-[9px] font-mono tracking-wider uppercase font-semibold ${
                    msg.role === 'user' ? 'text-cyan-400' : 'text-neutral-400'
                  }`}
                >
                  {msg.role === 'user' ? 'YOU' : 'ASTROSAGE'}
                </span>
              </div>
              <div
                className={`p-4 rounded-xl border leading-relaxed font-sans ${
                  msg.role === 'user'
                    ? 'bg-white/[0.04] border-cyan-500/30 text-neutral-100'
                    : 'bg-black/40 border-white/5 text-neutral-300'
                }`}
              >
                <p className="text-xs md:text-sm font-light whitespace-pre-wrap">{msg.text}</p>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
