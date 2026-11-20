import React, { useState, useEffect } from 'react';
import ObservatoryViewport from './components/ObservatoryViewport';
import ConversationBox from './components/ConversationBox';
import AcousticDock from './components/AcousticDock';
import SpeechSetup from './components/SpeechSetup';
import { useS2SVoiceSession } from './audio/useS2SVoiceSession';
import { applyThemeScheme, readNightPreference, subscribeThemeStorage } from './theme/themePreference';
import { Moon, Sun, Orbit } from 'lucide-react';

export default function InteractiveAI({
  explorerName = '',
  voiceCharacter = 'experienced_astrophysicist',
  onChangeVoiceCharacter = null,
  onNavigate,
}) {
  const [showSpeechSetup, setShowSpeechSetup] = useState(false);
  const [nightMode, setNightMode] = useState(readNightPreference);

  useEffect(() => {
    applyThemeScheme(nightMode);
  }, [nightMode]);

  useEffect(() => subscribeThemeStorage(setNightMode), []);

  const {
    voiceMode,
    changeVoiceMode,
    voiceNotice,
    isActive,
    appState,
    messages,
    isStreaming,
    streamingText,
    activeVisual,
    activeCallout,
    setActiveCallout,
    inspectVisualRegion,
    connected,
    error,
    clearedMessages,
    textInput,
    setTextInput,
    stream,
    audioContext,
    toggleAssistant,
    manualRecord,
    commitCurrentTurn,
    sendTextQuery,
    bargeIn,
    clearConversation,
    undoClear,
  } = useS2SVoiceSession({
    explorerName,
    voiceCharacter,
    onChangeVoiceCharacter,
  });

  return (
    <div className="app-shell">
      <a className="skip-link" href="#cosmic-question">Skip to your question</a>
      <header className="masthead">
        <div className="brand">
          <Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" />
          <span translate="no">AstroSage<span className="brand-period">.</span></span>
        </div>
        <p className="brand-description">Your personal<br />planetarium.</p>
        <div className="header-controls">
          <span className={`connection-state ${connected ? 'is-connected' : ''}`} role="status">
            <span className="status-dot" />
            {connected ? 'Ready to explore' : 'Connecting…'}
          </span>
          <button
            className="theme-button"
            onClick={() => setNightMode((v) => !v)}
            aria-label={nightMode ? 'Switch to day view' : 'Switch to night view'}
            aria-pressed={nightMode}
          >
            {nightMode ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
            <span>{nightMode ? 'Day view' : 'Night view'}</span>
          </button>
        </div>
      </header>
      <main id="main-content">
        <nav className="mode-nav" aria-label="Experience">
          <button onClick={() => onNavigate('home')}>All experiences</button>
          <button onClick={() => onNavigate('trivia')}>Play interactive trivia <span aria-hidden="true">→</span></button>
        </nav>
        <div className="section-intro">
          <h1>A closer look at the cosmos.</h1>
          <span>Astronomy. Conversation. Discovery.</span>
        </div>
        <div className="workspace">
          <ObservatoryViewport
            visual={activeVisual}
            appState={appState}
            streamingText={streamingText}
            onExplore={sendTextQuery}
            connected={connected}
            activeCallout={activeCallout}
            onClearCallout={() => setActiveCallout(null)}
            onInspectRegion={inspectVisualRegion}
          />
          <ConversationBox
            messages={messages}
            streamingText={streamingText}
            isStreaming={isStreaming}
            appState={appState}
            onClear={clearConversation}
            onUndo={undoClear}
            canUndo={!!clearedMessages}
            onSendText={sendTextQuery}
            connected={connected}
          >
            <AcousticDock
              voiceMode={voiceMode}
              onVoiceMode={changeVoiceMode}
              onManualRecord={manualRecord}
              onCommitTurn={commitCurrentTurn}
              voiceNotice={voiceNotice}
              onSpeechSetup={() => setShowSpeechSetup(true)}
              isActive={isActive}
              appState={appState}
              onToggle={toggleAssistant}
              onInterrupt={bargeIn}
              stream={stream}
              audioContext={audioContext}
              textInput={textInput}
              setTextInput={setTextInput}
              onSendText={sendTextQuery}
              connected={connected}
              error={error}
              voiceCharacter={voiceCharacter}
              onSelectVoiceCharacter={onChangeVoiceCharacter}
            />
          </ConversationBox>
        </div>
      </main>
      {showSpeechSetup && <SpeechSetup onClose={() => setShowSpeechSetup(false)} />}
      <footer className="page-footer">
        <span className="footer-brand"><Orbit size={14} aria-hidden="true" />A universe of questions.</span>
        <span>
          {isActive ? 'Microphone on' : 'Microphone off'}
          <span className="footer-divider">/</span>
          Text & voice
        </span>
      </footer>
    </div>
  );
}
