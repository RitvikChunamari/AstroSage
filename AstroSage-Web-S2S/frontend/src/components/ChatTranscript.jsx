import React, { useEffect, useRef } from 'react';
import { User, Sparkles } from 'lucide-react';

export default function ChatTranscript({ messages, streamingText }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, streamingText]);

  return (
    <div ref={scrollRef} className="h-full overflow-y-auto space-y-4 pr-1">
      {messages.length === 0 && !streamingText && (
        <div className="h-full flex flex-col items-center justify-center text-center p-6 text-gray-500">
          <Sparkles size={24} className="text-cyan-400 mb-2 opacity-60 animate-bounce" />
          <p className="text-xs font-mono tracking-wider uppercase text-gray-400">
            Awaiting Cosmic Communication
          </p>
          <p className="text-[11px] text-gray-500 max-w-xs mt-1">
            Activate the microphone and ask: "Tell me about the Pillars of Creation" or "What is dark matter?"
          </p>
        </div>
      )}

      {messages.map((msg, idx) => (
        <div
          key={idx}
          className={`flex gap-3 text-sm ${
            msg.role === 'user' ? 'justify-end' : 'justify-start'
          }`}
        >
          {msg.role === 'assistant' && (
            <div className="w-7 h-7 rounded-lg bg-cyan-950 border border-cyan-500/30 flex items-center justify-center text-cyan-400 shrink-0 mt-0.5">
              <Sparkles size={14} />
            </div>
          )}

          <div
            className={`max-w-[85%] rounded-2xl px-4 py-3 leading-relaxed ${
              msg.role === 'user'
                ? 'bg-blue-600 text-white rounded-br-sm shadow-md'
                : 'bg-gray-900 border border-gray-800 text-gray-200 rounded-bl-sm shadow-sm'
            }`}
          >
            <div className="flex items-center gap-2 mb-1">
              <span
                className={`text-[9px] font-mono uppercase tracking-widest ${
                  msg.role === 'user' ? 'text-blue-200' : 'text-cyan-400 font-semibold'
                }`}
              >
                {msg.role === 'user' ? 'Voice Input' : 'AstroSage'}
              </span>
            </div>
            <p className="text-xs md:text-sm whitespace-pre-wrap">{msg.text}</p>
          </div>

          {msg.role === 'user' && (
            <div className="w-7 h-7 rounded-lg bg-blue-900 border border-blue-400/30 flex items-center justify-center text-blue-200 shrink-0 mt-0.5">
              <User size={14} />
            </div>
          )}
        </div>
      ))}

      {streamingText && (
        <div className="flex gap-3 text-sm justify-start">
          <div className="w-7 h-7 rounded-lg bg-cyan-950 border border-cyan-500/30 flex items-center justify-center text-cyan-400 shrink-0 mt-0.5 animate-pulse">
            <Sparkles size={14} />
          </div>
          <div className="max-w-[85%] rounded-2xl px-4 py-3 bg-gray-900 border border-cyan-500/30 text-gray-200 rounded-bl-sm shadow-sm">
            <div className="flex items-center gap-2 mb-1">
              <span className="text-[9px] font-mono uppercase tracking-widest text-cyan-400 font-semibold flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping" />
                Synthesizing Response...
              </span>
            </div>
            <p className="text-xs md:text-sm whitespace-pre-wrap">
              {streamingText}
              <span className="inline-block w-1.5 h-3.5 bg-cyan-400 ml-1 animate-pulse align-middle" />
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
