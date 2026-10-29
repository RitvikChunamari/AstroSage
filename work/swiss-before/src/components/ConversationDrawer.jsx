import React, { useRef, useEffect } from 'react';
import { X, Sparkles, User, Trash2 } from 'lucide-react';

export default function ConversationDrawer({ isOpen, onClose, messages, onClear }) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current && isOpen) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isOpen]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-y-0 right-0 w-full sm:w-[420px] bg-gray-950/90 border-l border-white/10 backdrop-blur-3xl z-50 flex flex-col shadow-2xl transition-all duration-300">
      {/* Drawer Header */}
      <div className="h-16 px-6 border-b border-white/10 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-cyan-400" />
          <h2 className="text-sm font-bold tracking-tight font-mono text-white uppercase">
            Cosmic Logs
          </h2>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-white/5 text-gray-400 border border-white/10">
            {messages.length} ENTRIES
          </span>
        </div>

        <div className="flex items-center gap-2">
          {messages.length > 0 && onClear && (
            <button
              onClick={onClear}
              className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-gray-400 hover:text-red-400 transition-colors"
              title="Clear Logs"
            >
              <Trash2 size={14} />
            </button>
          )}
          <button
            onClick={onClose}
            className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-gray-400 hover:text-white transition-colors"
          >
            <X size={16} />
          </button>
        </div>
      </div>

      {/* Messages List */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center text-gray-500 py-12">
            <p className="text-xs font-mono uppercase tracking-wider text-gray-400">
              No Recorded Transmissions
            </p>
            <p className="text-[11px] text-gray-500 max-w-xs mt-1">
              Speak into the microphone to converse with AstroSage.
            </p>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3 text-sm ${
                msg.role === 'user' ? 'justify-end' : 'justify-start'
              }`}
            >
              {msg.role === 'assistant' && (
                <div className="w-7 h-7 rounded-xl bg-cyan-950 border border-cyan-500/30 flex items-center justify-center text-cyan-400 shrink-0 mt-0.5">
                  <Sparkles size={13} />
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-cyan-600 text-white rounded-br-sm shadow-md'
                    : 'bg-white/5 border border-white/10 text-gray-200 rounded-bl-sm shadow-sm'
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className={`text-[9px] font-mono uppercase tracking-widest ${
                      msg.role === 'user' ? 'text-cyan-200' : 'text-cyan-400 font-semibold'
                    }`}
                  >
                    {msg.role === 'user' ? 'You' : 'AstroSage'}
                  </span>
                </div>
                <p className="text-xs md:text-sm whitespace-pre-wrap leading-relaxed">{msg.text}</p>
              </div>

              {msg.role === 'user' && (
                <div className="w-7 h-7 rounded-xl bg-cyan-900 border border-cyan-400/30 flex items-center justify-center text-cyan-200 shrink-0 mt-0.5">
                  <User size={13} />
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
