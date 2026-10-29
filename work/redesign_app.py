from pathlib import Path
p=Path('AstroSage-Web-S2S/frontend/src/App.jsx')
s=p.read_text().replace("import AcousticDock from './components/AcousticDock';", "import AcousticDock from './components/AcousticDock';\nimport { Moon, Sun, Orbit } from 'lucide-react';")
s=s.replace("  const [isLogsOpen, setIsLogsOpen] = useState(false);", "  const [connected, setConnected] = useState(false);\n  const [error, setError] = useState('');\n  const [clearedMessages, setClearedMessages] = useState(null);\n  const [nightMode, setNightMode] = useState(() => { try { return localStorage.getItem('astrosage-theme') === 'night'; } catch { return false; } });\n  const reconnectRef = useRef(null);\n  const disposedRef = useRef(false);\n  useEffect(() => {\n    document.documentElement.dataset.theme = nightMode ? 'night' : 'day';\n    try { localStorage.setItem('astrosage-theme', nightMode ? 'night' : 'day'); } catch {}\n    document.querySelector('meta[name=\"theme-color\"]')?.setAttribute('content', nightMode ? '#191e1c' : '#f2f1ed');\n  }, [nightMode]);")
s=s.replace('          URL.revokeObjectURL(audioUrl);\n          URL.revokeObjectURL(audioUrl);','          URL.revokeObjectURL(audioUrl);')
s=s.replace('    setIsStreaming(false);\n\n    if (wsRef.current',"    setIsStreaming(false);\n    setAppState('IDLE');\n\n    if (wsRef.current",1)
s=s.replace('    if (!text || !text.trim()) return;\n    bargeIn();', "    if (!text || !text.trim()) return;\n    if (wsRef.current?.readyState !== WebSocket.OPEN) { setError('Connection lost. Your question is saved above; try again once reconnected.'); return; }\n    setError('');\n    setClearedMessages(null);\n    bargeIn();")
s=s.replace('    ws.onopen = () => console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`);',"    ws.onopen = () => { setConnected(true); setError(''); console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`); };")
s=s.replace("          console.error(data.message);\n          setAppState('LISTENING');", "          console.error(data.message);\n          setError(data.message || 'Something went wrong. Please try again.');\n          setAppState('LISTENING');")
s=s.replace('      setTimeout(connectWebSocket, 2000);',"      setConnected(false);\n      setAppState('IDLE');\n      if (!disposedRef.current) reconnectRef.current = setTimeout(connectWebSocket, 2000);")
s=s.replace('    connectWebSocket();\n    return () => {\n      if (wsRef.current) wsRef.current.close();', '    disposedRef.current = false;\n    connectWebSocket();\n    return () => {\n      disposedRef.current = true;\n      clearTimeout(reconnectRef.current);\n      if (wsRef.current) { wsRef.current.onclose = null; wsRef.current.close(); }')
s=s.replace("      console.error('Microphone initialization error:', err);", "      console.error('Microphone initialization error:', err);\n      setError('Microphone unavailable. Allow microphone access in your browser settings, or type your question.');")
a=s.index('  return (\n    <div className="relative h-screen')
s=s[:a]+'''  const clearConversation = () => { setClearedMessages(messages); setMessages([]); setStreamingText(''); };
  const undoClear = () => { setMessages(clearedMessages || []); setClearedMessages(null); };

  return (
    <div className="app-shell">
      <a className="skip-link" href="#cosmic-question">Skip to your question</a>
      <header className="masthead">
        <div className="brand"><Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" /><span translate="no">AstroSage<span className="brand-period">.</span></span></div>
        <p className="brand-description">A conversation<br />with the cosmos.</p>
        <div className="header-controls">
          <span className={`connection-state ${connected ? 'is-connected' : ''}`} role="status"><span className="status-dot" />{connected ? 'Connected' : 'Reconnecting…'}</span>
          <button className="theme-button" onClick={() => setNightMode(v => !v)} aria-label={nightMode ? 'Switch to day view' : 'Switch to night view'} aria-pressed={nightMode}>{nightMode ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}<span>{nightMode ? 'Day view' : 'Night view'}</span></button>
        </div>
      </header>
      <main id="main-content">
        <div className="section-intro"><h1>The universe, in perspective.</h1><span>Look closer. Ask further.</span></div>
        <div className="workspace">
          <ObservatoryViewport visual={activeVisual} appState={appState} streamingText={streamingText} onExplore={sendTextQuery} connected={connected} />
          <ConversationBox messages={messages} streamingText={streamingText} isStreaming={isStreaming} appState={appState} onClear={clearConversation} onUndo={undoClear} canUndo={!!clearedMessages} onSendText={sendTextQuery} connected={connected}>
            <AcousticDock isActive={isActive} appState={appState} onToggle={toggleAssistant} onInterrupt={bargeIn} stream={mediaStreamRef.current} textInput={textInput} setTextInput={setTextInput} onSendText={sendTextQuery} connected={connected} error={error} />
          </ConversationBox>
        </div>
      </main>
      <footer className="page-footer"><span>Astronomy, through dialogue.</span><span>{isActive ? 'Microphone on' : 'Microphone off'}<span className="footer-divider">/</span>Text & voice</span></footer>
    </div>
  );
}
'''
p.write_text(s)
p=Path('AstroSage-Web-S2S/frontend/src/components/ConversationBox.jsx')
s=p.read_text().replace('ArrowUpRight, RotateCcw','ArrowUpRight, RotateCcw, Asterisk').replace('<span className="welcome-asterisk" aria-hidden="true">✳</span>','<Asterisk className="welcome-asterisk" size={52} strokeWidth={1.5} aria-hidden="true" />')
p.write_text(s)
