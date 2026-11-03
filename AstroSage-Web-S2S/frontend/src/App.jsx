import React, { useEffect, useState } from 'react';
import { ArrowRight, Orbit, Sun, Moon } from 'lucide-react';
import InteractiveAI from './InteractiveAI';
import TriviaView from './trivia/TriviaView';
import DeepDiveView from './deepdive/DeepDiveView';
import ErrorBoundary from './components/ErrorBoundary';
import './trivia/trivia.css';

export default function App() {
  const [mode, setMode] = useState('home');
  const [night, setNight] = useState(() => { try { return localStorage.getItem('astrosage-planetarium-theme') !== 'day'; } catch { return true; } });
  useEffect(() => {
    document.documentElement.dataset.theme = night ? 'night' : 'day';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', night ? '#101417' : '#eeece5');
    try { localStorage.setItem('astrosage-planetarium-theme', night ? 'night' : 'day'); } catch {}
  }, [night]);
  const navigate = next => {
    try { setNight(localStorage.getItem('astrosage-planetarium-theme') !== 'day'); } catch {}
    setMode(next); window.scrollTo(0, 0);
  };
  if (mode === 'ai') return <ErrorBoundary onReset={() => setMode('home')}><InteractiveAI onNavigate={navigate} /></ErrorBoundary>;
  if (mode === 'deepdive') return <ErrorBoundary onReset={() => setMode('home')}><DeepDiveView onNavigate={navigate} /></ErrorBoundary>;
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to experiences</a>
    <header className="masthead"><div className="brand"><Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" /><span translate="no">AstroSage<span className="brand-period">.</span></span></div><p className="brand-description">Your personal<br />planetarium.</p><div className="header-controls"><button className="theme-button" onClick={() => setNight(v => !v)} aria-label={night ? 'Switch to day view' : 'Switch to night view'}>{night ? <Sun size={17} /> : <Moon size={17} />}<span>{night ? 'Day view' : 'Night view'}</span></button></div></header>
    <main id="main-content">
      {mode === 'trivia' ? <ErrorBoundary onReset={() => setMode('home')}><TriviaView onNavigate={navigate} /></ErrorBoundary> : <section className="experience-welcome">
        <div className="welcome-intro">
          <h1>Explore the cosmos.</h1>
          <p>Select an experience to begin.</p>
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
        </div>
      </section>}
    </main>
    <footer className="page-footer">
      <span className="footer-brand"><Orbit size={14} aria-hidden="true" />AstroSage</span>
      <span>CU Boulder Astrophysics · Fiske Planetarium</span>
    </footer>
  </div>;
}
