import React, { useRef, useEffect, useState } from 'react';
import { ArrowUpRight, RotateCcw, Crosshair } from 'lucide-react';

const QUESTIONS = [
  'Show me Jupiter and point out the Great Red Spot',
  'Why do stars shimmer and explode as supernovae?',
];

export default function ConversationBox({
  messages,
  streamingText,
  isStreaming,
  appState,
  onClear,
  onUndo,
  canUndo,
  onSendText,
  connected,
  children,
}) {
  const scrollRef = useRef(null);
  const [follow, setFollow] = useState(true);
  useEffect(() => {
    if (follow && scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, streamingText, isStreaming, appState, follow]);
  const empty = messages.length === 0 && !streamingText;

  return <section className="conversation" aria-labelledby="conversation-heading">
    <div className="panel-heading">
      <h2 id="conversation-heading">Ask AstroSage</h2>
      {(canUndo || messages.length > 0) && (
        <button className="text-button reset-button" onClick={canUndo ? onUndo : onClear} disabled={!canUndo && (isStreaming || appState === 'PROCESSING')}><RotateCcw size={14} aria-hidden="true" />{canUndo ? 'Undo clear' : 'Clear'}</button>
      )}
    </div>
    <div className={`conversation-feed ${empty ? 'is-empty' : ''}`} ref={scrollRef} tabIndex={0} aria-label="Conversation messages" onScroll={e => { const node = e.currentTarget; setFollow(node.scrollHeight - node.scrollTop - node.clientHeight < 70); }}>
      {empty ? <div className="conversation-welcome"><div className="welcome-heading"><h3>The universe.<br /><span>Within reach.</span></h3></div><p>Talk naturally or ask a question below.</p><div className="suggested-questions"><span className="suggestion-label">Try asking</span>{QUESTIONS.map(q => <button key={q} disabled={!connected} onClick={() => onSendText(q)}><span>{q}</span><ArrowUpRight size={18} aria-hidden="true" /></button>)}</div></div> : <div className="message-list" role="log" aria-live="polite" aria-relevant="additions">
        {messages.map((msg, idx) => (
          <article className={`message message-${msg.role === 'user' ? 'user' : 'assistant'}`} key={idx}>
            <span className="message-author">
              {msg.role === 'user' ? 'You' : 'AstroSage'}
              {msg.role === 'assistant' && msg.callout?.label && (
                <span className="msg-callout-tag"><Crosshair size={11} aria-hidden="true" /> {msg.callout.label}</span>
              )}
            </span>
            <p>{msg.text}</p>
          </article>
        ))}
        {streamingText && <article className="message message-assistant"><span className="message-author">AstroSage</span><p>{streamingText}{isStreaming && <span className="typing-mark" aria-hidden="true" />}</p></article>}
      </div>}
    </div>
    {children}
  </section>;
}
