import React, { useRef, useEffect } from 'react';
import { Trash2, MessageSquare, Radio } from 'lucide-react';

export default function ConversationBox({ 
  messages, 
  streamingText, 
  isStreaming, 
  appState, 
  onClear 
}) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, streamingText, appState]);

  return (
    <div className="h-full flex flex-col justify-between bg-[#08090e]/80 border border-white/10 rounded-2xl md:rounded-3xl p-4 md:p-5 backdrop-blur-2xl shadow-2xl relative overflow-hidden">
      
      {/* Box Header */}
      <div className="flex items-center justify-between pb-3 border-b border-white/[0.06] shrink-0">
        <div className="flex items-center gap-2">
          <span className={`w-1.5 h-1.5 rounded-full ${
            appState === 'SPEAKING' || appState === 'SPEAKING_TAIL'
              ? 'bg-emerald-400 animate-pulse'
              : appState === 'RECORDING'
              ? 'bg-rose-400 animate-pulse'
              : appState === 'PROCESSING'
              ? 'bg-amber-400 animate-pulse'
              : 'bg-cyan-400'
          }`} />
          <span className="text-[10px] font-mono tracking-[0.25em] text-neutral-300 uppercase">
            CONVERSATION
          </span>
          {messages.length > 0 && (
            <span className="text-[9px] font-mono px-2 py-0.5 rounded-full bg-white/5 text-neutral-400 border border-white/10">
              {messages.length}
            </span>
          )}
        </div>

        {messages.length > 0 && onClear && (
          <button
            onClick={onClear}
            className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-neutral-400 hover:text-rose-400 transition-colors cursor-pointer"
            title="Clear Chat History"
          >
            <Trash2 size={13} />
          </button>
        )}
      </div>

      {/* Message Stream Feed */}
      <div 
        ref={scrollRef} 
        className="flex-1 overflow-y-auto my-3 pr-2 space-y-3.5 scroll-smooth"
      >
        {messages.length === 0 && !streamingText && (
          <div className="h-full flex flex-col items-center justify-center text-center p-6 text-neutral-500">
            <div className="w-9 h-9 rounded-full bg-white/5 border border-white/10 flex items-center justify-center text-neutral-400 mb-2.5">
              <MessageSquare size={15} />
            </div>
            <p className="text-xs font-mono tracking-wider text-neutral-300 uppercase mb-1">
              Live Dialogue
            </p>
            <p className="text-[11px] text-neutral-500 max-w-xs leading-relaxed">
              Ask anything with your voice or type below to observe planets, star clusters, and galaxies.
            </p>
          </div>
        )}

        {messages.map((msg, idx) => (
          <div 
            key={idx} 
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div className="flex items-center gap-1.5 mb-1 px-1">
              {msg.role !== 'user' && (
                <span className="w-1 h-1 rounded-full bg-cyan-400" />
              )}
              <span className="text-[9px] font-mono tracking-wider text-neutral-400 uppercase">
                {msg.role === 'user' ? 'YOU' : 'ASTROSAGE'}
              </span>
            </div>
            <div
              className={`px-3.5 py-2.5 rounded-2xl text-xs md:text-sm leading-relaxed font-sans shadow-sm ${
                msg.role === 'user'
                  ? 'bg-white/10 hover:bg-white/[0.13] border border-white/15 text-white rounded-tr-sm max-w-[85%]'
                  : 'bg-white/[0.03] hover:bg-white/[0.05] border border-white/10 text-neutral-200 rounded-tl-sm max-w-[95%] font-light'
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.text}</p>
            </div>
          </div>
        ))}

        {/* Real-time Streaming AI Response */}
        {streamingText && (
          <div className="flex flex-col items-start animate-fade-in">
            <div className="flex items-center gap-1.5 mb-1 px-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span className="text-[9px] font-mono tracking-wider text-emerald-400 uppercase">
                ASTROSAGE // SPEAKING
              </span>
            </div>
            <div className="px-3.5 py-2.5 rounded-2xl rounded-tl-sm bg-white/[0.05] border border-cyan-400/30 text-neutral-100 text-xs md:text-sm font-light leading-relaxed font-sans shadow-lg max-w-[95%]">
              <p className="whitespace-pre-wrap">
                {streamingText}
                <span className="inline-block w-1.5 h-3.5 bg-cyan-400 ml-1.5 animate-pulse align-middle" />
              </p>
            </div>
          </div>
        )}

        {/* State Cues (Listening / Processing) */}
        {appState === 'RECORDING' && (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-rose-500/10 border border-rose-500/30 text-rose-300 text-[11px] w-fit animate-pulse">
            <span className="w-1.5 h-1.5 rounded-full bg-rose-500" />
            <span className="font-mono tracking-wider uppercase">Listening to you...</span>
          </div>
        )}

        {appState === 'PROCESSING' && (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-[11px] w-fit animate-pulse">
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
            <span className="font-mono tracking-wider uppercase">Exploring deep space...</span>
          </div>
        )}
      </div>

      {/* Subtle indicator strip at bottom of conversation */}
      <div className="pt-2 border-t border-white/[0.06] shrink-0 flex items-center justify-between text-[10px] font-mono text-neutral-500">
        <span>{messages.length} exchanges</span>
        <span className="text-neutral-400">Continuous S2S Voice Active</span>
      </div>

    </div>
  );
}
