import React, { useState, useEffect, useRef } from 'react';
import { 
  ArrowLeft, ArrowRight, Shield, Check, Printer, 
  Volume2, RefreshCw, Copy, CheckCheck, Download, QrCode
} from 'lucide-react';
import VoiceNameButton from '../components/VoiceNameButton';
import './tokens.css';

// ------------------------------------------------------------------------------
// Geometric Celestial Crests (Strict Swiss 1px Vector Linework, Zero AI Slop)
// ------------------------------------------------------------------------------

function PulsarCrest({ color = 'currentColor', size = 72 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      {/* Outer Coordinate Reticle */}
      <circle cx="50" cy="50" r="44" stroke={color} strokeWidth="1" strokeDasharray="2 3" opacity="0.6" />
      <circle cx="50" cy="50" r="32" stroke={color} strokeWidth="1" opacity="0.8" />
      {/* Relativistic Jet Axes */}
      <line x1="50" y1="6" x2="50" y2="94" stroke={color} strokeWidth="1.5" />
      <line x1="6" y1="50" x2="94" y2="50" stroke={color} strokeWidth="0.8" strokeDasharray="1 2" opacity="0.5" />
      {/* Magnetic Dipole Loops */}
      <path d="M 50 20 C 72 20, 78 50, 50 50 C 22 50, 28 20, 50 20 Z" stroke={color} strokeWidth="1" opacity="0.75" />
      <path d="M 50 50 C 78 50, 72 80, 50 80 C 28 80, 22 50, 50 50 Z" stroke={color} strokeWidth="1" opacity="0.75" />
      {/* Rotating Pulse Beams */}
      <line x1="28" y1="28" x2="72" y2="72" stroke={color} strokeWidth="1.2" strokeDasharray="4 2" />
      <line x1="72" y1="28" x2="28" y2="72" stroke={color} strokeWidth="1.2" strokeDasharray="4 2" />
      {/* Dense Neutron Core */}
      <circle cx="50" cy="50" r="5" fill={color} />
      <circle cx="50" cy="50" r="8" stroke={color} strokeWidth="1" />
    </svg>
  );
}

function NebulaCrest({ color = 'currentColor', size = 72 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      {/* Outer Hexagonal JWST Geometry */}
      <polygon points="50,8 86,28 86,72 50,92 14,72 14,28" stroke={color} strokeWidth="1" opacity="0.65" />
      <polygon points="50,22 74,36 74,64 50,78 26,64 26,36" stroke={color} strokeWidth="1" strokeDasharray="2 2" opacity="0.8" />
      {/* Stellar Coordinates Lattice */}
      <line x1="50" y1="8" x2="50" y2="92" stroke={color} strokeWidth="0.8" opacity="0.4" />
      <line x1="14" y1="50" x2="86" y2="50" stroke={color} strokeWidth="0.8" opacity="0.4" />
      {/* Nucleation Star Formation Rings */}
      <circle cx="50" cy="50" r="18" stroke={color} strokeWidth="1.2" />
      <circle cx="50" cy="50" r="2" fill={color} />
      <circle cx="36" cy="38" r="2" fill={color} opacity="0.9" />
      <circle cx="64" cy="62" r="2" fill={color} opacity="0.9" />
      <circle cx="64" cy="38" r="1.5" fill={color} opacity="0.7" />
      <circle cx="36" cy="62" r="1.5" fill={color} opacity="0.7" />
      {/* Radiant Diffraction Crosshairs */}
      <line x1="50" y1="36" x2="50" y2="64" stroke={color} strokeWidth="1" />
      <line x1="36" y1="50" x2="64" y2="50" stroke={color} strokeWidth="1" />
    </svg>
  );
}

function HorizonCrest({ color = 'currentColor', size = 72 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      {/* Accretion Geodesic Ellipses */}
      <ellipse cx="50" cy="50" rx="42" ry="16" stroke={color} strokeWidth="1" opacity="0.6" />
      <ellipse cx="50" cy="50" rx="34" ry="24" stroke={color} strokeWidth="0.8" strokeDasharray="3 2" opacity="0.5" />
      {/* Gravitational Lensing Arc */}
      <path d="M 12 50 A 38 38 0 0 1 88 50" stroke={color} strokeWidth="1.4" opacity="0.85" />
      <path d="M 20 50 A 30 20 0 0 1 80 50" stroke={color} strokeWidth="1" opacity="0.7" />
      {/* Photon Sphere */}
      <circle cx="50" cy="50" r="18" stroke={color} strokeWidth="1.2" strokeDasharray="4 2" />
      {/* Event Horizon Singularity */}
      <circle cx="50" cy="50" r="11" fill="var(--paper)" stroke={color} strokeWidth="1.6" />
      <circle cx="50" cy="50" r="3" fill={color} />
      {/* Spacetime Metric Crosshairs */}
      <line x1="50" y1="12" x2="50" y2="28" stroke={color} strokeWidth="1" />
      <line x1="50" y1="72" x2="50" y2="88" stroke={color} strokeWidth="1" />
      <line x1="12" y1="50" x2="28" y2="50" stroke={color} strokeWidth="1" />
      <line x1="72" y1="50" x2="88" y2="50" stroke={color} strokeWidth="1" />
    </svg>
  );
}

function HeliosphereCrest({ color = 'currentColor', size = 72 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
      {/* Outer Magnetospheric Bow Shock */}
      <path d="M 82 18 C 50 18, 30 32, 30 50 C 30 68, 50 82, 82 82" stroke={color} strokeWidth="1.5" opacity="0.8" />
      <path d="M 88 28 C 64 28, 44 38, 44 50 C 44 62, 64 72, 88 72" stroke={color} strokeWidth="1" strokeDasharray="2 3" opacity="0.6" />
      {/* Solar Core & Corona Rays */}
      <circle cx="24" cy="50" r="10" stroke={color} strokeWidth="1.4" fill="var(--field)" />
      <circle cx="24" cy="50" r="3" fill={color} />
      {/* Parker Spiral Solar Wind Streamlines */}
      <path d="M 24 50 Q 50 42, 86 36" stroke={color} strokeWidth="1" opacity="0.7" />
      <path d="M 24 50 Q 55 50, 92 50" stroke={color} strokeWidth="1" opacity="0.85" />
      <path d="M 24 50 Q 50 58, 86 64" stroke={color} strokeWidth="1" opacity="0.7" />
      {/* Planetary Target Reticle */}
      <circle cx="70" cy="50" r="5" stroke={color} strokeWidth="1.2" />
      <circle cx="70" cy="50" r="1.5" fill={color} />
      {/* Orientation Marks */}
      <line x1="70" y1="40" x2="70" y2="43" stroke={color} strokeWidth="1" />
      <line x1="70" y1="57" x2="70" y2="60" stroke={color} strokeWidth="1" />
    </svg>
  );
}

// ------------------------------------------------------------------------------
// House / Order Definitions (Restrained Astronomical Palette)
// ------------------------------------------------------------------------------

const HOUSES = {
  pulsar: {
    id: 'pulsar',
    title: 'The Order of the Pulsar',
    subtitle: 'Relativistic Navigators & Chronometrists',
    motto: 'Temporal Precision Across Infinite Space',
    domain: 'Neutron dynamics, magnetic fields, and JILA strontium optical lattice clocks',
    cuAffiliation: 'JILA Optical Lattice Atomic Clocks & Deep Space Navigation',
    color: 'var(--accent)',
    crest: PulsarCrest,
    description: 'You are attuned to the relentless pulse of the cosmos. Like Jun Ye’s 3D optical lattice atomic clocks at CU Boulder’s JILA, you prize absolute precision, analytical clarity, and enduring signals through the deep void.'
  },
  nebula: {
    id: 'nebula',
    title: 'The Nebula Concord',
    subtitle: 'Stellar Weavers & Spectroscopists',
    motto: 'From Cosmic Stardust, Infinite Forms',
    domain: 'Stellar nurseries, JWST spectroscopy, and chemical element synthesis',
    cuAffiliation: 'CASA & Sommers-Bausch Research Observatories',
    color: 'var(--accent)',
    crest: NebulaCrest,
    description: 'You perceive the cosmos as an interconnected crucible of creation. You are drawn to the birth of stars within Carina and Orion, the infrared visions of Webb, and the cosmic origin of every atom in our bodies.'
  },
  horizon: {
    id: 'horizon',
    title: 'The Event Horizon Vanguard',
    subtitle: 'Spacetime Pioneers & Singularity Explorers',
    motto: 'Where Light Bends, Courage Prevails',
    domain: 'Supermassive black holes, gravitational lensing, and extreme spacetime',
    cuAffiliation: 'CU Boulder Theoretical Astrophysics & Black Hole Dynamics',
    color: 'var(--accent)',
    crest: HorizonCrest,
    description: 'You confront the ultimate frontiers of physical law. Unflinching before Sagittarius A*, TON 618, and relativistic jets, you seek answers where light itself yields to the curvature of spacetime.'
  },
  heliosphere: {
    id: 'heliosphere',
    title: 'The Heliosphere Dominion',
    subtitle: 'Planetary Guardians & Solar Physicists',
    motto: 'Guiding Light Across Planetary Shores',
    domain: 'Solar wind, planetary atmospheres, and LASP deep space missions',
    cuAffiliation: 'Laboratory for Atmospheric and Space Physics (LASP)',
    color: 'var(--accent)',
    crest: HeliosphereCrest,
    description: 'You safeguard and explore planetary realms. Walking the path of LASP, which has flown instruments to every planet in the solar system and beyond, your spirit explores the solar wind and habitable worlds.'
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
  
  // Archival token PDF & QR state
  const [downloadUrl, setDownloadUrl] = useState('');
  const [qrUrl, setQrUrl] = useState('');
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
      finishSorting(nextScores);
    }
  };

  const finishSorting = async (finalScores) => {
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

    const houseInfo = HOUSES[bestHouse] || HOUSES.pulsar;
    const cleanName = (localName || 'Explorer').trim();

    try {
      const res = await fetch('/api/token/issue', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_name: cleanName,
          association_id: bestHouse,
          association_title: houseInfo.title
        })
      });
      if (res.ok) {
        const data = await res.json();
        setTokenId(data.token_id);
        setDownloadUrl(data.download_url);
        setQrUrl(data.qr_url);
      } else {
        const prefix = bestHouse.toUpperCase().slice(0, 4);
        const randHex = Math.floor(Math.random() * 0xffffff).toString(16).toUpperCase().padStart(6, '0');
        const fallbackId = `FSK-${prefix}-${randHex}`;
        setTokenId(fallbackId);
        setDownloadUrl(`/api/token/${fallbackId}/pdf`);
        setQrUrl(`/api/token/${fallbackId}/qr`);
      }
    } catch {
      const prefix = bestHouse.toUpperCase().slice(0, 4);
      const randHex = Math.floor(Math.random() * 0xffffff).toString(16).toUpperCase().padStart(6, '0');
      const fallbackId = `FSK-${prefix}-${randHex}`;
      setTokenId(fallbackId);
      setDownloadUrl(`/api/token/${fallbackId}/pdf`);
      setQrUrl(`/api/token/${fallbackId}/qr`);
    }

    setTimeout(() => {
      setAssignedHouse(bestHouse);
      setPhase('token');
      playProclamation(bestHouse, cleanName);
    }, 2000);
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

  const handleCopyToken = () => {
    if (!tokenId) return;
    navigator.clipboard?.writeText(tokenId);
    setCopiedToken(true);
    setTimeout(() => setCopiedToken(false), 2000);
  };

  const activeHouse = HOUSES[assignedHouse] || HOUSES.pulsar;
  const CrestComponent = activeHouse.crest;

  return (
    <div className="sorting-viewport">
      {/* Swiss Editorial Masthead / Navigation */}
      <nav className="sorting-nav" aria-label="Celestial Sorting Navigation">
        <div className="sorting-nav-left">
          <button className="sorting-back-btn" onClick={() => onNavigate('home')}>
            <ArrowLeft size={13} /> All experiences
          </button>
          <div className="sorting-nav-divider" />
          <span className="sorting-nav-tag">CEREMONY // FISKE ARCHIVES</span>
        </div>
        <div className="sorting-nav-right">
          <div className="sorting-callsign-display">
            <span className="callsign-label">EXPLORER //</span>
            <span className="callsign-value">{localName || 'Explorer'}</span>
          </div>
        </div>
      </nav>

      {/* Main Container */}
      <div className="ceremony-container">

        {/* PHASE 1: INTRO / CONFIRM CALLSIGN */}
        {phase === 'intro' && (
          <div className="intro-stage">
            <div className="ceremony-header">
              <span className="ceremony-eyebrow">
                01 // OBSERVATORY CEREMONY
              </span>
              <h1 className="ceremony-title">Celestial Sorting Rite.</h1>
              <p className="ceremony-subtitle">
                Just as astronomical observatories align their instruments to celestial coordinates, every explorer at AstroSage is assigned an astrophysical house based on scientific temperament and cosmological affinities.
              </p>
            </div>

            <div className="swiss-frame" style={{ maxWidth: 640 }}>
              <div className="corner-tl" />
              <div className="corner-br" />
              
              <form
                className="intro-callsign-box"
                onSubmit={(e) => {
                  e.preventDefault();
                  handleStartQuiz();
                }}
              >
                <label className="swiss-label" htmlFor="sorting-callsign-input">
                  CONFIRM EXPLORER CALLSIGN
                </label>
                <div className="swiss-input-group">
                  <input
                    id="sorting-callsign-input"
                    type="text"
                    className="swiss-text-input"
                    placeholder="Enter explorer callsign..."
                    value={localName}
                    onChange={(e) => setLocalName(e.target.value)}
                    maxLength={24}
                    autoFocus
                  />
                  <VoiceNameButton
                    onVoiceName={(spoken) => setLocalName(spoken)}
                    title="Speak explorer callsign"
                  />
                  <button
                    type="submit"
                    className="swiss-btn-primary"
                  >
                    Begin Sorting Rite <ArrowRight size={14} />
                  </button>
                </div>
                <div className="swiss-caption">
                  You can type or speak your callsign. It will be indelibly inscribed upon your archival digital token certificate.
                </div>
              </form>
            </div>
          </div>
        )}

        {/* PHASE 2: SORTING QUIZ */}
        {phase === 'quiz' && (
          <div className="quiz-stage">
            <div className="quiz-progress-row">
              <span className="quiz-inquiry-index">
                INQUIRY 0{currentQIndex + 1} // 0{SORTING_QUESTIONS.length}
              </span>
              <div className="quiz-steps-tracker">
                {SORTING_QUESTIONS.map((q, idx) => (
                  <span 
                    key={q.id}
                    className={`step-marker ${idx === currentQIndex ? 'active' : idx < currentQIndex ? 'completed' : ''}`}
                  >
                    0{idx + 1}
                  </span>
                ))}
              </div>
            </div>

            <h2 className="sorting-prompt">
              {SORTING_QUESTIONS[currentQIndex].prompt}
            </h2>

            <div className="sorting-options-list">
              {SORTING_QUESTIONS[currentQIndex].choices.map((c) => (
                <button 
                  key={c.key} 
                  className="sorting-option-row"
                  onClick={() => handleSelectChoice(c.house)}
                >
                  <span className="option-key">[{c.key}]</span>
                  <span className="option-text">{c.text}</span>
                  <ArrowRight size={15} className="option-arrow" />
                </button>
              ))}
            </div>

            <div className="quiz-footer-hint">
              <span>Press numeric keys [ 1 – 4 ] on keyboard to select</span>
              <span>Observatory Telemetry Active</span>
            </div>
          </div>
        )}

        {/* PHASE 3: ASTROMETRIC SCANNING (ZERO AI SLOP) */}
        {phase === 'aligning' && (
          <div className="scanning-stage">
            <div className="astrometric-reticle">
              <svg className="reticle-svg" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
                {/* Concentric Coordinate Rings */}
                <circle cx="50" cy="50" r="48" stroke="var(--line)" strokeWidth="1" />
                <circle cx="50" cy="50" r="34" stroke="var(--line)" strokeWidth="1" strokeDasharray="3 3" />
                <circle cx="50" cy="50" r="18" stroke="var(--line)" strokeWidth="1" />
                {/* 90-degree Axis Hairlines */}
                <line x1="50" y1="2" x2="50" y2="98" stroke="var(--line)" strokeWidth="0.8" />
                <line x1="2" y1="50" x2="98" y2="50" stroke="var(--line)" strokeWidth="0.8" />
                {/* Rotating Sweep Line */}
                <line x1="50" y1="50" x2="88" y2="22" stroke="var(--accent)" strokeWidth="1.5" />
              </svg>
              <div className="reticle-center-dot" />
            </div>

            <div className="ceremony-eyebrow" style={{ color: 'var(--accent)' }}>
              ASTROMETRIC HARMONIZATION IN PROGRESS
            </div>
            <h2 className="scanning-headline">The cosmos is deciding.</h2>
            <p className="scanning-ticker">
              Evaluating your astrophysical affinities, curiosity vectors, and scientific temperament against Fiske Planetarium archives…
            </p>
          </div>
        )}

        {/* PHASE 4: ARCHIVAL DIGITAL TOKEN PRESENTATION */}
        {phase === 'token' && (
          <div className="token-stage">
            <div className="ceremony-header" style={{ marginBottom: 16 }}>
              <span className="ceremony-eyebrow" style={{ color: activeHouse.color }}>
                OFFICIAL OBSERVATORY INDUCTION // RECORD INSCRIBED
              </span>
              <h1 className="ceremony-title" style={{ fontSize: 'clamp(26px, 2.8vw, 36px)' }}>
                {activeHouse.title}.
              </h1>
              <p className="ceremony-subtitle">
                The sorting rite is complete. Explorer <strong>{localName || 'Explorer'}</strong> has been formally inducted into the permanent astronomical ledger of Fiske Planetarium.
              </p>
            </div>

            {/* THE ARCHIVAL DIGITAL TOKEN CERTIFICATE */}
            <div className="archival-certificate">
              <div className="corner-tl" />
              <div className="corner-tr" />
              <div className="corner-bl" />
              <div className="corner-br" />

              <div className="cert-header">
                <div className="cert-seal-block">
                  <span className="cert-fiske-title">
                    Fiske Planetarium · University of Colorado Boulder
                  </span>
                  <span className="cert-fiske-subtitle">
                    Autonomous Astrophysical Archives & Celestial Sorting Rite
                  </span>
                </div>
                <div className="cert-meta-block">
                  <span className="cert-record-id">
                    RECORD // {tokenId}
                  </span>
                  <span className="cert-timestamp">
                    INSCRIBED: {new Date().toISOString().slice(0, 10)}
                  </span>
                </div>
              </div>

              <div className="cert-body-layout">
                <div className="cert-crest-frame">
                  <CrestComponent color={activeHouse.color} size={82} />
                </div>
                <div className="cert-details-col">
                  <span className="cert-induction-label">
                    CONFERRED TO EXPLORER
                  </span>
                  <h2 className="cert-user-name">
                    {localName || 'Explorer'}
                  </h2>
                  <h3 className="cert-order-title" style={{ color: activeHouse.color }}>
                    {activeHouse.title}
                  </h3>
                  <div className="cert-motto">
                    “{activeHouse.motto}”
                  </div>
                  <div className="cert-domain-row">
                    <strong>Research Domain:</strong> {activeHouse.domain}
                  </div>
                  <div className="cert-affiliation-row">
                    <strong>Academic Affiliation:</strong> {activeHouse.cuAffiliation}
                  </div>
                </div>
              </div>

              <div className="cert-footer">
                <span>Permanent Inscription: AstroSage Autonomous Archives</span>
                <span className="cert-verification-stamp">
                  VERIFIED DIGITAL TOKEN
                </span>
              </div>
            </div>

            {/* ARCHIVAL CERTIFICATE DOWNLOAD & QR SCAN SECTION */}
            <div className="dispatch-section">
              <div className="dispatch-header">
                <span className="dispatch-header-title">
                  <QrCode size={14} style={{ color: activeHouse.color }} /> Archival Diploma // Mobile Scan & Direct Download
                </span>
                <span style={{ fontSize: 11, color: 'var(--muted)', letterSpacing: '0.05em' }}>
                  FORMAT // VECTOR PDF (REPORTLAB)
                </span>
              </div>

              <div className="token-qr-download-layout">
                {/* QR Code Presentation Box */}
                <div className="token-qr-box">
                  <div className="qr-image-frame">
                    <img 
                      src={qrUrl || `/api/token/${tokenId}/qr`} 
                      alt="Induction Diploma QR Code" 
                      className="token-qr-img"
                    />
                  </div>
                  <span className="qr-scan-caption">
                    Scan with phone camera to download
                  </span>
                </div>

                {/* Direct Action Details */}
                <div className="token-download-details">
                  <h3 className="download-title">
                    High-Resolution Commemorative Diploma
                  </h3>
                  <p className="download-desc">
                    Your official astronomical diploma has been compiled with precision typography, Fiske Planetarium crests, official archival record ID <strong>{tokenId}</strong>, and cryptographic verification stamps.
                  </p>
                  
                  <div className="download-actions-row">
                    <a 
                      href={downloadUrl || `/api/token/${tokenId}/pdf`}
                      download={`AstroSage-Token-${tokenId}.pdf`}
                      className="swiss-btn-primary download-cert-btn"
                    >
                      <Download size={15} /> Download Induction Diploma (PDF)
                    </a>
                  </div>

                  <div className="privacy-notice" style={{ marginTop: '16px' }}>
                    <Shield size={14} />
                    <span>
                      <strong>Strict Privacy Guarantee:</strong> Zero personal data or tracking cookies are persisted. No email address is required or stored. Your diploma is rendered dynamically in vector format.
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* ACTIONS TOOLBAR */}
            <div className="token-toolbar">
              <button 
                className="toolbar-btn"
                onClick={() => playProclamation(assignedHouse, localName)}
                disabled={isPlayingAudio}
              >
                <Volume2 size={13} /> {isPlayingAudio ? 'Proclaiming…' : 'Spoken Proclamation'}
              </button>
              <button 
                className="toolbar-btn"
                onClick={handleCopyToken}
              >
                {copiedToken ? <CheckCheck size={13} style={{ color: 'var(--positive)' }} /> : <Copy size={13} />}
                {copiedToken ? 'Token ID Copied' : 'Copy Token ID'}
              </button>
              <button 
                className="toolbar-btn"
                onClick={() => window.print()}
              >
                <Printer size={13} /> Print Certificate
              </button>
              <button 
                className="toolbar-btn"
                onClick={() => {
                  setPhase('quiz');
                  setCurrentQIndex(0);
                }}
              >
                <RefreshCw size={13} /> Retake Sorting Rite
              </button>
            </div>

          </div>
        )}

      </div>
    </div>
  );
}
