import React, { useState, useEffect, useRef } from 'react';
import { 
  ArrowLeft, ArrowRight, Sparkles, Orbit, Zap, Sun, Shield, 
  Send, Check, Printer, Volume2, User, Award, RefreshCw, Copy, CheckCheck
} from 'lucide-react';
import './tokens.css';

const HOUSES = {
  pulsar: {
    id: 'pulsar',
    title: 'The Order of the Pulsar',
    subtitle: 'Relativistic Navigators & Chronometrists',
    motto: 'Temporal Precision Across Infinite Space',
    domain: 'Neutron dynamics, magnetic fields, and JILA strontium optical lattice clocks',
    color: '#00e5ff',
    colorSecondary: '#7c4dff',
    icon: Zap,
    description: 'You are attuned to the relentless pulse of the cosmos. Like Jun Ye’s 3D optical lattice atomic clocks at CU Boulder’s JILA, you prize absolute precision, analytical clarity, and enduring signals through the deep void.',
    cuAffiliation: 'JILA Optical Lattice Atomic Clocks & Deep Space Navigation'
  },
  nebula: {
    id: 'nebula',
    title: 'The Nebula Concord',
    subtitle: 'Stellar Weavers & Spectroscopists',
    motto: 'From Cosmic Stardust, Infinite Forms',
    domain: 'Stellar nurseries, JWST spectroscopy, and chemical element synthesis',
    color: '#ff4081',
    colorSecondary: '#ffab40',
    icon: Sparkles,
    description: 'You perceive the cosmos as an interconnected crucible of creation. You are drawn to the birth of stars within Carina and Orion, the infrared visions of Webb, and the cosmic origin of every atom in our bodies.',
    cuAffiliation: 'CASA & Sommers-Bausch Research Observatories'
  },
  horizon: {
    id: 'horizon',
    title: 'The Event Horizon Vanguard',
    subtitle: 'Spacetime Pioneers & Singularity Explorers',
    motto: 'Where Light Bends, Courage Prevails',
    domain: 'Supermassive black holes, gravitational lensing, and extreme spacetime',
    color: '#ffd700',
    colorSecondary: '#ff6d00',
    icon: Orbit,
    description: 'You confront the ultimate frontiers of physical law. Unflinching before Sagittarius A*, TON 618, and relativistic jets, you seek answers where light itself yields to the curvature of spacetime.',
    cuAffiliation: 'CU Boulder Theoretical Astrophysics & Black Hole Dynamics'
  },
  heliosphere: {
    id: 'heliosphere',
    title: 'The Heliosphere Dominion',
    subtitle: 'Planetary Guardians & Solar Physicists',
    motto: 'Guiding Light Across Planetary Shores',
    domain: 'Solar wind, planetary atmospheres, and LASP deep space missions',
    color: '#00e676',
    colorSecondary: '#ffd600',
    icon: Sun,
    description: 'You safeguard and explore planetary realms. Walking the path of LASP, which has flown instruments to every planet in the solar system and beyond, your spirit explores the solar wind and habitable worlds.',
    cuAffiliation: 'Laboratory for Atmospheric and Space Physics (LASP)'
  }
};

const SORTING_QUESTIONS = [
  {
    id: 1,
    prompt: 'When you look into the night sky, what calls to your intellect most deeply?',
    choices: [
      { key: '1', house: 'horizon', text: 'The extreme boundary where spacetime warps and known physics breaks down.' },
      { key: '2', house: 'nebula', text: 'The luminous dust clouds where gravity collapses stardust into new worlds.' },
      { key: '3', house: 'pulsar', text: 'The unbroken clockwork rhythm of neutron stars pulsing across the galaxy.' },
      { key: '4', house: 'heliosphere', text: 'The planetary atmospheres, solar wind, and the conditions for life.' },
    ]
  },
  {
    id: 2,
    prompt: 'At the edge of discovery, which scientific instrument would you choose to command?',
    choices: [
      { key: '1', house: 'heliosphere', text: 'An interplanetary probe braving space radiation to sample planetary geysers.' },
      { key: '2', house: 'pulsar', text: 'An ultra-stable strontium atomic clock measuring gravitational time dilation.' },
      { key: '3', house: 'nebula', text: 'A deep-field infrared space observatory resolving prebiotic molecules.' },
      { key: '4', house: 'horizon', text: 'A worldwide interferometry array imaging the shadow of a supermassive singularity.' },
    ]
  },
  {
    id: 3,
    prompt: 'What fundamental cosmological insight inspires your scientific journey?',
    choices: [
      { key: '1', house: 'nebula', text: 'Stellar nucleosynthesis: every heavy atom in our blood was forged in an exploding star.' },
      { key: '2', house: 'pulsar', text: 'Universal invariance: fundamental constants and cosmic frequencies remain constant.' },
      { key: '3', house: 'horizon', text: 'Hawking radiation and the profound paradox of information within black holes.' },
      { key: '4', house: 'heliosphere', text: 'Planetary resilience: magnetic shields enabling fragile life to flourish beside a star.' },
    ]
  },
  {
    id: 4,
    prompt: 'Your research team records an unexpected observational anomaly. Your first instinct is to:',
    choices: [
      { key: '1', house: 'pulsar', text: 'Re-calibrate timing frequencies to sub-picosecond accuracy to isolate micro-drift.' },
      { key: '2', house: 'horizon', text: 'Test whether general relativity or quantum mechanics is being violated.' },
      { key: '3', house: 'nebula', text: 'Dissect the absorption spectra to identify unexpected elements or ionization.' },
      { key: '4', house: 'heliosphere', text: 'Deploy orbital sensors directly into the magnetospheric boundary to measure particle flux.' },
    ]
  }
];

export default function CelestialSortingView({ 
  onNavigate, 
  explorerName = '', 
  onUpdateExplorerName, 
  initialHouse = null 
}) {
  const [phase, setPhase] = useState(initialHouse ? 'token' : 'intro'); // intro | quiz | aligning | token
  const [currentQIndex, setCurrentQIndex] = useState(0);
  const [scores, setScores] = useState({ pulsar: 0, nebula: 0, horizon: 0, heliosphere: 0 });
  const [assignedHouse, setAssignedHouse] = useState(initialHouse || 'pulsar');
  const [tokenId, setTokenId] = useState('');
  const [localName, setLocalName] = useState(explorerName || '');
  const [isEditingName, setIsEditingName] = useState(false);
  
  // Email dispatch state
  const [emailInput, setEmailInput] = useState('');
  const [dispatchStatus, setDispatchStatus] = useState('idle'); // idle | sending | sent | error
  const [copiedToken, setCopiedToken] = useState(false);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const audioRef = useRef(null);

  useEffect(() => {
    if (explorerName && !localName) {
      setLocalName(explorerName);
    }
  }, [explorerName]);

  // Keyboard navigation for quiz options [1-4]
  useEffect(() => {
    if (phase !== 'quiz') return;
    const handleKeyDown = (e) => {
      if (['1', '2', '3', '4'].includes(e.key)) {
        const choice = SORTING_QUESTIONS[currentQIndex]?.choices.find(c => c.key === e.key);
        if (choice) {
          handleSelectChoice(choice.house);
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [phase, currentQIndex, scores]);

  const handleStartQuiz = () => {
    const effectiveName = localName.trim() || 'Stargazer Explorer';
    setLocalName(effectiveName);
    onUpdateExplorerName?.(effectiveName);
    try { localStorage.setItem('astrosage-explorer-name', effectiveName); } catch {}
    setScores({ pulsar: 0, nebula: 0, horizon: 0, heliosphere: 0 });
    setCurrentQIndex(0);
    setPhase('quiz');
  };

  const handleSelectChoice = (houseId) => {
    const nextScores = { ...scores, [houseId]: scores[houseId] + 1 };
    setScores(nextScores);

    if (currentQIndex + 1 < SORTING_QUESTIONS.length) {
      setCurrentQIndex(currentQIndex + 1);
    } else {
      // Calculate winner
      finishSorting(nextScores);
    }
  };

  const finishSorting = (finalScores) => {
    setPhase('aligning');
    
    // Determine highest score
    let bestHouse = 'pulsar';
    let maxPts = -1;
    for (const [house, pts] of Object.entries(finalScores)) {
      if (pts > maxPts) {
        maxPts = pts;
        bestHouse = house;
      }
    }

    const houseInfo = HOUSES[bestHouse];
    const prefix = bestHouse.toUpperCase().slice(0, 4);
    const randHex = Math.floor(Math.random() * 0xffffff).toString(16).toUpperCase().padStart(6, '0');
    const genTokenId = `FSK-${prefix}-${randHex}`;

    setTimeout(() => {
      setAssignedHouse(bestHouse);
      setTokenId(genTokenId);
      setPhase('token');
      // Proclaim induction via audio
      playProclamation(bestHouse, localName || 'Explorer');
    }, 2200);
  };

  const playProclamation = async (houseKey, name) => {
    try {
      setIsPlayingAudio(true);
      const res = await fetch('/api/token/proclaim', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_name: name || 'Explorer',
          association_id: houseKey
        })
      });
      if (!res.ok) {
        setIsPlayingAudio(false);
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      if (audioRef.current) {
        audioRef.current.pause();
      }
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => setIsPlayingAudio(false);
      audio.onerror = () => setIsPlayingAudio(false);
      await audio.play();
    } catch {
      setIsPlayingAudio(false);
    }
  };

  const handleDispatchEmail = async (e) => {
    e.preventDefault();
    if (!emailInput.trim() || !emailInput.includes('@')) return;
    
    setDispatchStatus('sending');
    try {
      const houseInfo = HOUSES[assignedHouse];
      const res = await fetch('/api/token/dispatch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_name: localName || 'Explorer',
          association_id: assignedHouse,
          association_title: houseInfo.title,
          email: emailInput.trim()
        })
      });
      const data = await res.json();
      if (res.ok && data.dispatched) {
        setDispatchStatus('sent');
        if (data.token_id) setTokenId(data.token_id);
      } else {
        setDispatchStatus('error');
      }
    } catch {
      setDispatchStatus('error');
    }
  };

  const handleCopyToken = () => {
    if (!tokenId) return;
    navigator.clipboard?.writeText(tokenId);
    setCopiedToken(true);
    setTimeout(() => setCopiedToken(false), 2000);
  };

  const activeHouse = HOUSES[assignedHouse] || HOUSES.pulsar;
  const HouseIcon = activeHouse.icon;

  return (
    <div className="sorting-viewport" style={{ '--house-color': activeHouse.color }}>
      {/* Navigation Bar */}
      <nav className="sorting-nav" aria-label="Celestial Sorting Navigation">
        <div className="sorting-nav-left">
          <button className="sorting-back-btn" onClick={() => onNavigate('home')}>
            <ArrowLeft size={16} /> All experiences
          </button>
          <span className="sorting-callsign-pill">
            <User size={13} /> {localName || 'Explorer'}
          </span>
        </div>
        <div className="sorting-nav-right">
          <button className="sorting-aux-btn" onClick={() => onNavigate('trivia')}>
            Interactive Trivia <ArrowRight size={14} />
          </button>
        </div>
      </nav>

      {/* Main Container */}
      <div className="ceremony-container">

        {/* PHASE 1: INTRO / NAME SETUP */}
        {phase === 'intro' && (
          <div className="intro-card">
            <div className="ceremony-header">
              <span className="ceremony-eyebrow">
                <Sparkles size={14} /> Fiske Planetarium · Celestial Sorting
              </span>
              <h1 className="ceremony-title">Discover Your Cosmic Order.</h1>
              <p className="ceremony-subtitle">
                Just as ancient stargazers aligned with the constellations, every explorer at AstroSage belongs to a distinguished astrophysical house. Take the Celestial Sorting Rite to claim your verified digital token.
              </p>
            </div>

            <div className="sorting-question-card" style={{ maxWidth: 540, margin: '0 auto' }}>
              <div style={{ marginBottom: '1.25rem' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, color: '#94a3b8', marginBottom: '0.5rem' }}>
                  Explorer Callsign / Name
                </label>
                <div style={{ display: 'flex', gap: '0.5rem' }}>
                  <input
                    type="text"
                    className="dispatch-input"
                    placeholder="Enter your name or callsign..."
                    value={localName}
                    onChange={(e) => setLocalName(e.target.value)}
                    maxLength={24}
                    autoFocus
                  />
                </div>
                <div style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.5rem' }}>
                  Your name will be inscribed on your verified Planetarium digital token.
                </div>
              </div>

              <button 
                className="dispatch-submit-btn" 
                style={{ width: '100%', justifyContent: 'center' }}
                onClick={handleStartQuiz}
              >
                Begin Celestial Sorting Rite <ArrowRight size={16} />
              </button>
            </div>
          </div>
        )}

        {/* PHASE 2: SORTING QUIZ */}
        {phase === 'quiz' && (
          <div className="quiz-container">
            <div className="sorting-progress-bar">
              {SORTING_QUESTIONS.map((q, idx) => (
                <div 
                  key={q.id} 
                  className={`progress-step ${idx < currentQIndex ? 'completed' : idx === currentQIndex ? 'active' : ''}`}
                />
              ))}
            </div>

            <div className="sorting-question-card">
              <div className="ceremony-eyebrow">
                Inquiry {currentQIndex + 1} of {SORTING_QUESTIONS.length}
              </div>
              <h2 className="sorting-question-prompt">
                {SORTING_QUESTIONS[currentQIndex].prompt}
              </h2>

              <div className="sorting-choices-grid">
                {SORTING_QUESTIONS[currentQIndex].choices.map((c) => (
                  <button 
                    key={c.key} 
                    className="sorting-choice-btn"
                    onClick={() => handleSelectChoice(c.house)}
                  >
                    <span className="sorting-choice-key">{c.key}</span>
                    <span>{c.text}</span>
                  </button>
                ))}
              </div>

              <div style={{ marginTop: '1.25rem', fontSize: '0.78rem', color: '#64748b', textAlign: 'center' }}>
                Press keyboard keys [1–4] to select your response
              </div>
            </div>
          </div>
        )}

        {/* PHASE 3: ALIGNING ANIMATION */}
        {phase === 'aligning' && (
          <div className="aligning-screen">
            <div className="cosmic-alignment-orb">
              <div className="orb-ring orb-ring-1" />
              <div className="orb-ring orb-ring-2" />
              <div className="orb-core" />
            </div>
            <div className="ceremony-eyebrow">Harmonizing Fiske Planetarium Telemetry</div>
            <h2 className="ceremony-title" style={{ fontSize: '1.8rem' }}>The Cosmos is Deciding…</h2>
            <p className="ceremony-subtitle">
              Evaluating your astrophysical affinities, curiosity vectors, and cosmic temperament.
            </p>
          </div>
        )}

        {/* PHASE 4: TOKEN PRESENTATION */}
        {phase === 'token' && (
          <div className="token-presentation-wrap">
            <div className="ceremony-header" style={{ marginBottom: '1.25rem' }}>
              <span className="ceremony-eyebrow" style={{ color: activeHouse.color }}>
                <Award size={14} /> Official Planetarium Induction
              </span>
              <h1 className="ceremony-title" style={{ fontSize: '2rem' }}>
                Welcome to {activeHouse.title}
              </h1>
              <p className="ceremony-subtitle">
                The sorting rite is complete. Explorer <strong>{localName || 'Explorer'}</strong> has been formally inducted into the cosmic annals of Fiske Planetarium.
              </p>
            </div>

            {/* THE DIGITAL TOKEN CARD */}
            <div className="cosmic-digital-token">
              <div className="token-halo-bg" />
              <div className="token-header">
                <div className="token-seal-group">
                  <Orbit size={28} color={activeHouse.color} strokeWidth={1.7} />
                  <div className="token-fiske-seal">
                    Fiske Planetarium · CU Boulder<br />
                    Autonomous Astrophysical Observatories
                  </div>
                </div>
                <div className="token-id-badge" title="Unique Digital Token ID">
                  {tokenId}
                </div>
              </div>

              <div className="token-body-grid">
                <div className="token-crest-container">
                  <HouseIcon size={52} color={activeHouse.color} strokeWidth={1.5} className="token-crest-svg" />
                </div>
                <div className="token-text-col">
                  <h2 className="token-assigned-name">
                    {localName || 'Explorer'}
                  </h2>
                  <h3 className="token-order-title">
                    {activeHouse.title}
                  </h3>
                  <div className="token-motto">
                    “{activeHouse.motto}”
                  </div>
                  <div className="token-domain-tag">
                    <strong>Domain:</strong> {activeHouse.domain}
                  </div>
                </div>
              </div>

              <div className="token-footer">
                <span>Academic Affiliation: <strong>{activeHouse.cuAffiliation}</strong></span>
                <span>Verified by AstroSage Engine · Relocatable Planetarium</span>
              </div>
            </div>

            {/* EMAIL DISPATCH CARD WITH STRICT ZERO-STORAGE GUARANTEE */}
            <div className="token-dispatch-card">
              <div className="dispatch-title-row">
                <Send size={18} color={activeHouse.color} />
                <span>Receive Your Official Digital Token via Email</span>
              </div>
              <p className="dispatch-description">
                Receive a commemorative HTML digital certificate and high-resolution credentials directly in your personal inbox.
              </p>

              {dispatchStatus === 'sent' ? (
                <div className="dispatch-success-box">
                  <Check size={20} />
                  <span>Token dispatched! Check your inbox for your official AstroSage induction certificate.</span>
                </div>
              ) : (
                <form onSubmit={handleDispatchEmail} className="dispatch-form">
                  <input
                    type="email"
                    className="dispatch-input"
                    placeholder="Enter your email address..."
                    value={emailInput}
                    onChange={(e) => setEmailInput(e.target.value)}
                    required
                  />
                  <button 
                    type="submit" 
                    className="dispatch-submit-btn"
                    disabled={dispatchStatus === 'sending'}
                  >
                    {dispatchStatus === 'sending' ? 'Dispatching…' : 'Send Digital Token'}
                  </button>
                </form>
              )}

              <div className="strict-privacy-banner">
                <Shield size={16} style={{ flexShrink: 0, marginTop: 2 }} color="#60a5fa" />
                <span>
                  <strong>Strict Privacy Guarantee:</strong> Your email address is strictly used in memory to dispatch this token and is <strong>never stored in the database, server cache, or telemetry</strong>. Only your name and token identifier are registered in the planetarium archives.
                </span>
              </div>
            </div>

            {/* ACTION BUTTONS */}
            <div className="token-actions-row">
              <button 
                className="token-action-btn"
                onClick={() => playProclamation(assignedHouse, localName)}
                disabled={isPlayingAudio}
              >
                <Volume2 size={16} /> {isPlayingAudio ? 'Proclaiming…' : 'Listen to Proclamation'}
              </button>
              <button 
                className="token-action-btn"
                onClick={handleCopyToken}
              >
                {copiedToken ? <CheckCheck size={16} color="#00e676" /> : <Copy size={16} />}
                {copiedToken ? 'Token ID Copied' : 'Copy Token ID'}
              </button>
              <button 
                className="token-action-btn"
                onClick={() => window.print()}
              >
                <Printer size={16} /> Print / Save Certificate
              </button>
              <button 
                className="token-action-btn"
                onClick={() => {
                  setPhase('quiz');
                  setCurrentQIndex(0);
                }}
              >
                <RefreshCw size={16} /> Retake Sorting Rite
              </button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
}
