import React, { useEffect, useState } from 'react';
import { ArrowRight, Orbit, Sun, Moon, User, Sparkles, X, Check } from 'lucide-react';
import InteractiveAI from './InteractiveAI';
import TriviaView from './trivia/TriviaView';
import DeepDiveView from './deepdive/DeepDiveView';
import CelestialSortingView from './tokens/CelestialSortingView';
import ErrorBoundary from './components/ErrorBoundary';
import VoiceNameButton from './components/VoiceNameButton';
import WelcomeSetupScreen from './components/WelcomeSetupScreen';
import { getVoiceCharacterPreset, normalizeVoiceCharacterId } from './audio/voiceCharacters';
import { applyThemeScheme, readNightPreference, subscribeThemeStorage } from './theme/themePreference';
import './trivia/trivia.css';
import './tokens/tokens.css';

export default function App() {
  const [mode, setMode] = useState('home');
  const [night, setNight] = useState(readNightPreference);
  
  // Platform-wide Explorer Name & AI Voice Persona Identity
  const [explorerName, setExplorerName] = useState(() => {
    try { return localStorage.getItem('astrosage-explorer-name') || ''; }
    catch { return ''; }
  });
  const [voiceCharacter, setVoiceCharacter] = useState(() => {
    try { return normalizeVoiceCharacterId(localStorage.getItem('astrosage-voice-character')); }
    catch { return normalizeVoiceCharacterId(null); }
  });
  const [showSetupScreen, setShowSetupScreen] = useState(() => {
    try { return localStorage.getItem('astrosage-setup-complete') !== '1'; }
    catch { return true; }
  });
  const [showCallsignModal, setShowCallsignModal] = useState(false);
  const [tempCallsign, setTempCallsign] = useState('');

  useEffect(() => {
    applyThemeScheme(night);
  }, [night]);

  useEffect(() => subscribeThemeStorage(setNight), []);

  useEffect(() => {
    if (!showCallsignModal) return;
    const handleEscape = (e) => {
      if (e.key === 'Escape') setShowCallsignModal(false);
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [showCallsignModal]);

  const updateExplorerName = (name) => {
    const clean = (name || '').trim();
    setExplorerName(clean);
    try {
      if (clean) localStorage.setItem('astrosage-explorer-name', clean);
      else localStorage.removeItem('astrosage-explorer-name');
    } catch {}
  };

  const updateVoiceCharacter = (cid) => {
    const clean = normalizeVoiceCharacterId(cid);
    setVoiceCharacter(clean);
    try { localStorage.setItem('astrosage-voice-character', clean); } catch {}
  };

  const handleCompleteSetup = ({ explorerName: nextName, voiceCharacter: nextChar }) => {
    updateExplorerName(nextName);
    updateVoiceCharacter(nextChar);
    try { localStorage.setItem('astrosage-setup-complete', '1'); } catch {}
    setShowSetupScreen(false);
  };

  const navigate = next => {
    try { setNight(localStorage.getItem('astrosage-planetarium-theme') !== 'day'); } catch {}
    setMode(next); window.scrollTo(0, 0);
  };

  if (showSetupScreen && mode === 'home') {
    return (
      <WelcomeSetupScreen
        initialName={explorerName}
        initialCharacter={voiceCharacter}
        night={night}
        allowBack={(() => { try { return localStorage.getItem('astrosage-setup-complete') === '1'; } catch { return false; } })()}
        onBack={() => setShowSetupScreen(false)}
        onToggleTheme={() => setNight(v => !v)}
        onComplete={handleCompleteSetup}
      />
    );
  }

  if (mode === 'ai') return <ErrorBoundary onReset={() => setMode('home')}><InteractiveAI explorerName={explorerName} voiceCharacter={voiceCharacter} onChangeVoiceCharacter={updateVoiceCharacter} onNavigate={navigate} /></ErrorBoundary>;
  if (mode === 'deepdive') return <ErrorBoundary onReset={() => setMode('home')}><DeepDiveView explorerName={explorerName} voiceCharacter={voiceCharacter} onChangeVoiceCharacter={updateVoiceCharacter} onNavigate={navigate} /></ErrorBoundary>;
  if (mode === 'sorting') return <ErrorBoundary onReset={() => setMode('home')}><CelestialSortingView explorerName={explorerName} onUpdateExplorerName={updateExplorerName} onNavigate={navigate} /></ErrorBoundary>;
  if (mode === 'trivia') return <ErrorBoundary onReset={() => setMode('home')}><TriviaView explorerName={explorerName} onUpdateExplorerName={updateExplorerName} onNavigate={navigate} /></ErrorBoundary>;

  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to experiences</a>
    
    <header className="masthead">
      <div className="brand">
        <Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" />
        <span translate="no">AstroSage<span className="brand-period">.</span></span>
      </div>
      <p className="brand-description">Your personal<br />planetarium.</p>
      
      <div className="header-controls">
        <button
          className="theme-button masthead-callsign-btn"
          data-testid="open-voice-setup-btn"
          onClick={() => setShowSetupScreen(true)}
          title="Change explorer name and AI voice character"
          aria-label="Open Name and AI Voice Setup"
        >
          <Sparkles size={14} />
          <span>Voice: {getVoiceCharacterPreset(voiceCharacter).name}</span>
        </button>
        {explorerName ? (
          <button 
            className="theme-button masthead-callsign-btn" 
            onClick={() => { setTempCallsign(explorerName); setShowCallsignModal(true); }}
            title="Current explorer callsign. Click to change."
            aria-label={`Explorer Callsign: ${explorerName}. Click to change.`}
          >
            <User size={15} />
            <span>{explorerName}</span>
          </button>
        ) : (
          <button 
            className="theme-button masthead-callsign-btn unassigned" 
            onClick={() => { setTempCallsign(''); setShowCallsignModal(true); }}
            title="Set your explorer callsign"
            aria-label="Set your explorer callsign"
          >
            <User size={15} />
            <span>Enter Callsign</span>
          </button>
        )}
        <button 
          className="theme-button" 
          onClick={() => setNight(v => !v)} 
          aria-label={night ? 'Switch to day view' : 'Switch to night view'}
        >
          {night ? <Sun size={17} /> : <Moon size={17} />}
          <span>{night ? 'Day view' : 'Night view'}</span>
        </button>
      </div>
    </header>

    <main id="main-content">
      <section className="experience-welcome">
        <div className="welcome-intro">
          <div className="welcome-headline">
            <h1>Explore the cosmos.</h1>
            <p>
              {explorerName 
                ? `Explorer ${explorerName} recognized. Select an experience to begin.`
                : 'Select an experience to begin, or register your explorer callsign.'}
            </p>
          </div>

          {!explorerName ? (
            <form 
              className="welcome-callsign-bar" 
              onSubmit={(e) => {
                e.preventDefault();
                updateExplorerName(tempCallsign.trim() || 'Stargazer');
                setTempCallsign('');
              }}
            >
              <span className="callsign-bar-tag">CALLSIGN</span>
              <input
                type="text"
                className="callsign-bar-input"
                placeholder="Enter callsign..."
                value={tempCallsign}
                onChange={(e) => setTempCallsign(e.target.value)}
                maxLength={24}
              />
              <VoiceNameButton 
                onVoiceName={(spoken) => setTempCallsign(spoken)} 
                title="Speak callsign" 
              />
              <button type="submit" className="callsign-bar-btn">
                Register <ArrowRight size={13} />
              </button>
            </form>
          ) : (
            <div className="welcome-callsign-pill">
              <span className="pill-tag">CALLSIGN //</span>
              <span className="pill-name">{explorerName}</span>
              <button 
                type="button" 
                className="pill-change-btn"
                onClick={() => { setTempCallsign(explorerName); setShowCallsignModal(true); }}
              >
                Change
              </button>
            </div>
          )}
        </div>

        <div className="experience-choices">
          <button className="experience-choice" onClick={() => navigate('trivia')}>
            <div className="choice-top">
              <span className="choice-index">01</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Interactive<br />trivia.</h2>
            <p>Six questions per round. Timed choices and spoken explanations.</p>
          </button>
          
          <button className="experience-choice" onClick={() => navigate('deepdive')}>
            <div className="choice-top">
              <span className="choice-index">02</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Deep<br />dive.</h2>
            <p>Six topics with high-resolution imagery and audio narration.</p>
          </button>
          
          <button className="experience-choice" onClick={() => navigate('ai')}>
            <div className="choice-top">
              <span className="choice-index">03</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Interactive<br />AI.</h2>
            <p>Open voice and text conversation with the astronomy model.</p>
          </button>

          <button className="experience-choice" onClick={() => navigate('sorting')}>
            <div className="choice-top">
              <span className="choice-index">04</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Celestial<br />sorting.</h2>
            <p>Astrophysical house alignment and archival digital token.</p>
          </button>
        </div>
      </section>
    </main>

    {/* Callsign Modal for Masthead Editing */}
    {showCallsignModal && (
      <div className="callsign-modal-backdrop" onClick={() => setShowCallsignModal(false)}>
        <div
          className="callsign-modal-card swiss-frame"
          role="dialog"
          aria-modal="true"
          aria-labelledby="callsign-modal-title"
          onClick={e => e.stopPropagation()}
        >
          <div className="corner-tl" /><div className="corner-br" />
          <div className="modal-header">
            <h3 id="callsign-modal-title">Update Explorer Callsign</h3>
            <button
              type="button"
              className="modal-close-btn"
              onClick={() => setShowCallsignModal(false)}
              aria-label="Close modal"
            >
              <X size={16} />
            </button>
          </div>
          <form onSubmit={(e) => {
            e.preventDefault();
            updateExplorerName(tempCallsign);
            setShowCallsignModal(false);
          }}>
            <div className="modal-input-group">
              <input
                type="text"
                className="modal-input"
                placeholder="Enter your name or callsign..."
                value={tempCallsign}
                onChange={(e) => setTempCallsign(e.target.value)}
                maxLength={24}
                autoFocus
                aria-label="Explorer callsign"
              />
              <VoiceNameButton
                onVoiceName={(spoken) => setTempCallsign(spoken)}
                title="Speak callsign"
              />
            </div>
            <p className="modal-hint">Type or speak your callsign, or save empty to clear.</p>
            <div className="modal-actions">
              <button type="button" className="toolbar-btn modal-cancel-btn" onClick={() => setShowCallsignModal(false)}>
                Cancel
              </button>
              <button type="submit" className="swiss-btn-primary modal-save-btn">
                Save Callsign
              </button>
            </div>
          </form>
        </div>
      </div>
    )}

    <footer className="page-footer">
      <span className="footer-brand"><Orbit size={14} aria-hidden="true" />AstroSage</span>
      <span>CU Boulder Astrophysics · Fiske Planetarium</span>
    </footer>
  </div>;
}
