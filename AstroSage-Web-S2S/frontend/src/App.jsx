import React, { useEffect, useState } from 'react';
import { ArrowRight, Orbit, Sun, Moon, User, Sparkles, X, Check } from 'lucide-react';
import InteractiveAI from './InteractiveAI';
import TriviaView from './trivia/TriviaView';
import DeepDiveView from './deepdive/DeepDiveView';
import CelestialSortingView from './tokens/CelestialSortingView';
import ErrorBoundary from './components/ErrorBoundary';
import './trivia/trivia.css';
import './tokens/tokens.css';

export default function App() {
  const [mode, setMode] = useState('home');
  const [night, setNight] = useState(() => { try { return localStorage.getItem('astrosage-planetarium-theme') !== 'day'; } catch { return true; } });
  
  // Platform-wide Explorer Name Identity
  const [explorerName, setExplorerName] = useState(() => {
    try { return localStorage.getItem('astrosage-explorer-name') || ''; }
    catch { return ''; }
  });
  const [showCallsignModal, setShowCallsignModal] = useState(false);
  const [tempCallsign, setTempCallsign] = useState('');

  useEffect(() => {
    document.documentElement.dataset.theme = night ? 'night' : 'day';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', night ? '#101417' : '#eeece5');
    try { localStorage.setItem('astrosage-planetarium-theme', night ? 'night' : 'day'); } catch {}
  }, [night]);

  const updateExplorerName = (name) => {
    const clean = (name || '').trim();
    setExplorerName(clean);
    try {
      if (clean) localStorage.setItem('astrosage-explorer-name', clean);
      else localStorage.removeItem('astrosage-explorer-name');
    } catch {}
  };

  const navigate = next => {
    try { setNight(localStorage.getItem('astrosage-planetarium-theme') !== 'day'); } catch {}
    setMode(next); window.scrollTo(0, 0);
  };

  if (mode === 'ai') return <ErrorBoundary onReset={() => setMode('home')}><InteractiveAI explorerName={explorerName} onNavigate={navigate} /></ErrorBoundary>;
  if (mode === 'deepdive') return <ErrorBoundary onReset={() => setMode('home')}><DeepDiveView explorerName={explorerName} onNavigate={navigate} /></ErrorBoundary>;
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
          <h1>Explore the cosmos.</h1>
          <p>
            {explorerName 
              ? `Welcome back, Explorer ${explorerName}. Select an experience to begin.`
              : 'Identify your callsign and select an experience to begin.'}
          </p>
        </div>

        {/* Platform Entry Callsign Card (if not yet registered) */}
        {!explorerName && (
          <div className="welcome-callsign-prompt" role="region" aria-label="Explorer Registration">
            <div className="prompt-left">
              <span className="prompt-eyebrow"><User size={13} /> Explorer Callsign</span>
              <h3>Identify yourself before entering the cosmos.</h3>
              <p>Your callsign personalizes your planetarium telemetry, leaderboard distinctions, and official observatory house token.</p>
            </div>
            <form 
              className="prompt-right-form" 
              onSubmit={(e) => {
                e.preventDefault();
                updateExplorerName(tempCallsign || 'Stargazer');
                setTempCallsign('');
              }}
            >
              <div className="prompt-input-row">
                <input
                  type="text"
                  className="welcome-callsign-input"
                  placeholder="Enter your name or callsign..."
                  value={tempCallsign}
                  onChange={(e) => setTempCallsign(e.target.value)}
                  maxLength={24}
                  autoFocus
                />
                <button type="submit" className="prompt-save-btn">
                  Continue <ArrowRight size={14} />
                </button>
              </div>
              <button 
                type="button" 
                className="prompt-guest-link"
                onClick={() => updateExplorerName('Guest Explorer')}
              >
                Continue as Guest
              </button>
            </form>
          </div>
        )}

        <div className="experience-choices experience-choices-grid">
          <button className="experience-choice" onClick={() => navigate('trivia')}>
            <div className="choice-top">
              <span className="choice-index">01</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Interactive<br />trivia.</h2>
            <p>Six questions per round. Timed choices and spoken explanations.</p>
          </button>
          
          <button className="experience-choice deepdive-choice" onClick={() => navigate('deepdive')}>
            <div className="choice-top">
              <span className="choice-index">02</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Deep<br />dive.</h2>
            <p>Six topics with high-resolution imagery and audio narration.</p>
          </button>
          
          <button className="experience-choice ai-choice" onClick={() => navigate('ai')}>
            <div className="choice-top">
              <span className="choice-index">03</span>
              <ArrowRight size={24} strokeWidth={1.5} />
            </div>
            <h2>Interactive<br />AI.</h2>
            <p>Open voice and text conversation with the astronomy model.</p>
          </button>

          <button className="experience-choice sorting-choice" onClick={() => navigate('sorting')}>
            <div className="choice-top">
              <span className="choice-index">04</span>
              <Sparkles size={24} strokeWidth={1.5} />
            </div>
            <h2>Celestial<br />Sorting.</h2>
            <p>Discover your astrophysical house and claim your verified digital token.</p>
          </button>
        </div>
      </section>
    </main>

    {/* Callsign Modal for Masthead Editing */}
    {showCallsignModal && (
      <div className="callsign-modal-backdrop" onClick={() => setShowCallsignModal(false)}>
        <div className="callsign-modal-card" onClick={e => e.stopPropagation()}>
          <div className="modal-header">
            <h3>Update Explorer Callsign</h3>
            <button className="modal-close-btn" onClick={() => setShowCallsignModal(false)}>
              <X size={18} />
            </button>
          </div>
          <form onSubmit={(e) => {
            e.preventDefault();
            updateExplorerName(tempCallsign);
            setShowCallsignModal(false);
          }}>
            <input
              type="text"
              className="modal-input"
              placeholder="Enter your name or callsign..."
              value={tempCallsign}
              onChange={(e) => setTempCallsign(e.target.value)}
              maxLength={24}
              autoFocus
            />
            <div className="modal-actions">
              <button type="submit" className="primary-action">
                Save Callsign
              </button>
              <button type="button" className="secondary-action" onClick={() => setShowCallsignModal(false)}>
                Cancel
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
