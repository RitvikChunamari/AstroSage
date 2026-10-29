import React, { useRef, useEffect, useState } from 'react';
import { ArrowUpRight, RotateCcw, Asterisk } from 'lucide-react';

const QUESTIONS = ['What happens inside a black hole?', 'How are stars born?', 'Could there be life beyond Earth?'];
export default function ConversationBox({ messages, streamingText, isStreaming, appState, onClear, onUndo, canUndo, onSendText, connected, children }) {
  const scrollRef = useRef(null);
  const [follow, setFollow] = useState(true);
  useEffect(() => {
    if (follow && scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, streamingText, appState, follow]);
  const empty = messages.length === 0 && !streamingText;
  return <section className="conversation" aria-labelledby="conversation-heading">
    <div className="panel-heading"><h2 id="conversation-heading">Conversation</h2><button className="text-button reset-button" onClick={canUndo ? onUndo : onClear} disabled={!canUndo && (!messages.length || isStreaming || appState === 'PROCESSING')}><RotateCcw size={14} aria-hidden="true" />{canUndo ? 'Undo clear' : 'Clear'}</button></div>
    <div className={`conversation-feed ${empty ? 'is-empty' : ''}`} ref={scrollRef} tabIndex={0} aria-label="Conversation messages" onScroll={e => { const node = e.currentTarget; setFollow(node.scrollHeight - node.scrollTop - node.clientHeight < 70); }}>
      {empty ? <div className="conversation-welcome"><div className="welcome-heading"><Asterisk className="welcome-asterisk" size={52} strokeWidth={1.5} aria-hidden="true" /><h3>Space for<br />your curiosity.</h3></div><p>From the nearest planet to the furthest galaxy.<br className="desktop-break" /> Ask a question. See where it takes you.</p><div className="suggested-questions"><span className="suggestion-label">A place to begin</span>{QUESTIONS.map(q => <button key={q} disabled={!connected} onClick={() => onSendText(q)}><span>{q}</span><ArrowUpRight size={18} aria-hidden="true" /></button>)}</div></div> : <div className="message-list" role="log" aria-live="polite" aria-relevant="additions">
        {messages.map((msg, idx) => <article className={`message message-${msg.role === 'user' ? 'user' : 'assistant'}`} key={idx}><span className="message-author">{msg.role === 'user' ? 'You' : 'AstroSage'}</span><p>{msg.text}</p></article>)}
        {streamingText && <article className="message message-assistant"><span className="message-author">AstroSage <span className="reply-status">{isStreaming ? 'Responding' : ''}</span></span><p>{streamingText}{isStreaming && <span className="typing-mark" aria-hidden="true" />}</p></article>}
      </div>}
      {appState === 'PROCESSING' && <p className="conversation-status" role="status"><span className="status-dot" />Exploring your question…</p>}
      {appState === 'RECORDING' && <p className="conversation-status" role="status"><span className="status-dot" />Listening to you…</p>}
    </div>
    {children}
  </section>;
}
