import React, { useEffect, useState } from 'react';
import { ArrowRight, Orbit, Sun, Moon } from 'lucide-react';
import InteractiveAI from './InteractiveAI';
import TriviaView from './trivia/TriviaView';
import DeepDiveView from './deepdive/DeepDiveView';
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
  if (mode === 'ai') return <InteractiveAI onNavigate={navigate} />;
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to experiences</a>
    <header className="masthead"><div className="brand"><Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" /><span translate="no">AstroSage<span className="brand-period">.</span></span></div><p className="brand-description">Your personal<br />planetarium.</p><div className="header-controls"><button className="theme-button" onClick={() => setNight(v => !v)} aria-label={night ? 'Switch to day view' : 'Switch to night view'}>{night ? <Sun size={17} /> : <Moon size={17} />}<span>{night ? 'Day view' : 'Night view'}</span></button></div></header>
    <main id="main-content">
      {mode === 'trivia' ? <TriviaView onNavigate={navigate} /> : 
       mode === 'deepdive' ? <DeepDiveView onNavigate={navigate} /> : <section className="experience-welcome">
        <div className="welcome-intro"><h1>A universe of questions.<br /><span>How will you explore?</span></h1><p>Follow your curiosity in a conversation, dive into curated exhibits,<br />or put it to the test. There’s always more to discover.</p></div>
        <div className="experience-choices">
          <button className="experience-choice" onClick={() => navigate('trivia')}><div className="choice-top"><span>Listen. Choose. Discover.</span><ArrowRight size={30} strokeWidth={1.4} /></div><h2>Interactive{' '}<br />trivia.</h2><p>Four possibilities. Ten seconds.<br />A new perspective after every answer.</p><span className="choice-cta">Start exploring <ArrowRight size={18} /></span></button>
          <button className="experience-choice deepdive-choice" onClick={() => navigate('deepdive')}><div className="choice-top"><span>Curated frontiers. Voiced exhibits.</span><ArrowRight size={30} strokeWidth={1.4} /></div><h2>Deep{' '}<br />dive.</h2><p>Six curated cosmic frontiers.<br />Pre-saved imagery, rich dossiers & spoken inquiry.</p><span className="choice-cta">Enter exhibits <ArrowRight size={18} /></span></button>
          <button className="experience-choice ai-choice" onClick={() => navigate('ai')}><div className="choice-top"><span>A conversation with the cosmos.</span><ArrowRight size={30} strokeWidth={1.4} /></div><h2>Interactive{' '}<br />AI.</h2><p>Ask about distant worlds, new discoveries,<br />or the things you’ve always wondered.</p><span className="choice-cta">Let’s talk <ArrowRight size={18} /></span></button>
        </div>
        <div className="welcome-bottom"><span>Use your voice or touch the screen.</span><span>Switch experiences whenever curiosity takes you elsewhere.</span></div>
      </section>}
    </main>
    <footer className="page-footer"><span className="footer-brand"><Orbit size={14} aria-hidden="true" />A universe of questions.</span><span>Listen. Learn. Explore.</span></footer>
  </div>;
}
