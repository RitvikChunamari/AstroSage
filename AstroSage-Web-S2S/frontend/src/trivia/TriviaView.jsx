import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, X, Mic, MicOff, Pause, Play, Volume2, Zap, RotateCcw, Compass, Sparkles, User, Trophy, Award, RefreshCw } from 'lucide-react';
import useTrivia from './useTrivia';
import { generateUniqueAstroTitle, getLeaderboard, saveLeaderboardEntry } from './leaderboard';

export const TRIVIA_MODES = [
  {
    id: 'everything',
    title: 'Everything Under the Sun',
    shortTitle: 'All Cosmos',
    icon: '☀️',
    badge: 'Comprehensive',
    subtitle: 'Cosmic all-rounder spanning all realms & eras',
    description: 'Solar System, Deep Galaxy, General Relativity & CU Boulder discoveries.',
  },
  {
    id: 'solar-system',
    title: 'Our Solar System',
    shortTitle: 'Solar System',
    icon: '🪐',
    badge: 'Planetary',
    subtitle: 'Sun, inner rocky worlds, gas giants & moons',
    description: 'Orbital mechanics, Martian rovers, Saturnian rings & LASP missions.',
  },
  {
    id: 'galaxy',
    title: 'Our Galaxy',
    shortTitle: 'Milky Way',
    icon: '🌌',
    badge: 'Galactic',
    subtitle: 'Milky Way spiral arms, nebulae & stellar remnants',
    description: 'Stellar lifecycles, pulsars, exoplanets & Sagittarius A*.',
  },
  {
    id: 'universe',
    title: 'Universe & Multiverse',
    shortTitle: 'Cosmology',
    icon: '🔭',
    badge: 'Cosmology',
    subtitle: 'Big Bang, cosmic microwave background & multiverse',
    description: 'Dark energy, cosmic inflation, quantum multiverses & Einsteinian physics.',
  },
];

const DIFFICULTIES = [
  { id: 'easy', label: 'Stargazer', desc: 'Easy' },
  { id: 'medium', label: 'Astronomer', desc: 'Medium' },
  { id: 'hard', label: 'Astrophysicist', desc: 'Hard' },
  { id: 'all', label: 'All Levels', desc: 'Curated mix' },
];

const DIFFICULTY_OPTIONS = [
  {
    id: 'easy',
    levelName: 'Easy',
    stars: '★',
    title: 'Stargazer',
    subtitle: 'Planetary Wonders & Celestial Mechanics',
    pointsLabel: '100 base pts',
  },
  {
    id: 'medium',
    levelName: 'Medium',
    stars: '★★',
    title: 'Astronomer',
    subtitle: 'Stellar Evolution & Galactic Astrobiology',
    pointsLabel: '150 base pts',
  },
  {
    id: 'hard',
    levelName: 'Hard',
    stars: '★★★',
    title: 'Astrophysicist',
    subtitle: 'General Relativity, Quantum Fields & Cosmology',
    pointsLabel: '250 base pts',
  },
  {
    id: 'all',
    levelName: 'Curated Mix',
    stars: '✦',
    title: 'All Levels',
    subtitle: 'Multi-Tier Cosmic Expedition',
    pointsLabel: 'Dynamic pts',
  },
];

function StardustCelebration() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    let animId;
    const width = (canvas.width = canvas.parentElement?.offsetWidth || window.innerWidth);
    const height = (canvas.height = canvas.parentElement?.offsetHeight || 320);

    const colors = ['#e5b77b', '#cfb87c', '#60a5fa', '#a78bfa', '#34d399', '#f472b6', '#ffffff'];
    const particles = Array.from({ length: 75 }).map(() => ({
      x: width * 0.5 + (Math.random() - 0.5) * 180,
      y: height * 0.35 + (Math.random() - 0.5) * 80,
      vx: (Math.random() - 0.5) * 8,
      vy: -Math.random() * 7 - 2,
      gravity: 0.12,
      size: Math.random() * 4.5 + 2,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1,
      decay: Math.random() * 0.012 + 0.007,
      rotation: Math.random() * 360,
      vRot: (Math.random() - 0.5) * 10,
    }));

    const render = () => {
      ctx.clearRect(0, 0, width, height);
      let alive = false;
      particles.forEach(p => {
        if (p.alpha <= 0) return;
        alive = true;
        p.x += p.vx;
        p.vy += p.gravity;
        p.y += p.vy;
        p.alpha -= p.decay;
        p.rotation += p.vRot;

        ctx.save();
        ctx.globalAlpha = Math.max(0, p.alpha);
        ctx.translate(p.x, p.y);
        ctx.rotate((p.rotation * Math.PI) / 180);
        ctx.fillStyle = p.color;
        ctx.shadowColor = p.color;
        ctx.shadowBlur = 6;
        ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
        ctx.restore();
      });

      if (alive) {
        animId = requestAnimationFrame(render);
      }
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, []);

  return <canvas ref={canvasRef} className="stardust-canvas" aria-hidden="true" />;
}

export default function TriviaView({ onNavigate }) {
  const game = useTrivia();
  const { question: q, result, phase, actions } = game;
  const [advance, setAdvance] = useState(4);
  const heading = useRef(null);
  const nameInputRef = useRef(null);

  // Player Name State - MUST NOT be pre-filled per user constraint
  const [playerName, setPlayerName] = useState('');
  const [hasEnteredName, setHasEnteredName] = useState(false);
  const [nameInput, setNameInput] = useState(''); // Strict empty string initial value

  // Leaderboard & Distinction State
  const [savedResult, setSavedResult] = useState(null);
  const [leaderboard, setLeaderboard] = useState(() => getLeaderboard());

  const currentDiff = DIFFICULTY_OPTIONS.find(d => d.id === (game.difficulty || 'all')) || DIFFICULTY_OPTIONS[3];
  const currentMode = TRIVIA_MODES.find(m => m.id === (game.mode || 'everything')) || TRIVIA_MODES[0];

  useEffect(() => {
    if (q) heading.current?.focus();
  }, [q?.id]);

  // Block 1-4 shortcuts when on Name Entry screen, or select mode 1-4 when on setup
  useEffect(() => {
    const handleKeyNav = (e) => {
      if (e.altKey || e.metaKey || e.ctrlKey || /INPUT|TEXTAREA|SELECT/.test(e.target?.tagName)) return;
      if (!hasEnteredName && phase === 'setup' && /^[1-4]$/.test(e.key)) {
        e.stopPropagation();
        return;
      }
      if (hasEnteredName && phase === 'setup') {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          actions.current.start?.(game.difficulty || 'all', game.mode || 'everything');
        } else if (/^[1-4]$/.test(e.key)) {
          e.preventDefault();
          const idx = Number(e.key) - 1;
          if (TRIVIA_MODES[idx]) {
            actions.current.chooseMode?.(TRIVIA_MODES[idx].id);
          }
        }
      }
    };
    window.addEventListener('keydown', handleKeyNav, true);
    return () => window.removeEventListener('keydown', handleKeyNav, true);
  }, [hasEnteredName, phase, game.difficulty, game.mode, actions]);

  // Round completion: generate unique title and save to leaderboard
  useEffect(() => {
    if (game.roundComplete && !savedResult) {
      const cuMastered = (game.roundCorrect || 0) >= 4;
      const title = generateUniqueAstroTitle(playerName || 'Stargazer', game.accuracy || 100, cuMastered);
      const res = saveLeaderboardEntry({
        name: playerName || 'Stargazer',
        astroTitle: title,
        score: game.points || 0,
        accuracy: game.accuracy || 0,
        difficulty: currentDiff.title,
        mode: currentMode.title,
      });
      setSavedResult({
        astroTitle: title,
        userRank: res.userRank,
        entry: res.entry,
      });
      setLeaderboard(res.leaderboard);
    } else if (!game.roundComplete && savedResult) {
      setSavedResult(null);
    }
  }, [game.roundComplete, playerName, game.accuracy, game.points, game.roundCorrect, currentDiff.title, currentMode.title, savedResult]);

  useEffect(() => {
    if (phase !== 'feedback' || game.roundComplete) { setAdvance(4); return; }
    const start = performance.now();
    const timer = setInterval(() => {
      const left = 4 - Math.floor((performance.now() - start) / 1000); setAdvance(Math.max(0, left));
      if (left <= 0) { clearInterval(timer); actions.current.next(); }
    }, 150);
    return () => clearInterval(timer);
  }, [phase, game.roundComplete]);

  const handleNameSubmit = (e) => {
    e?.preventDefault();
    const clean = nameInput.trim() || 'Stargazer';
    setPlayerName(clean);
    setHasEnteredName(true);
  };

  const handleGuest = () => {
    setPlayerName('Guest Explorer');
    setHasEnteredName(true);
  };

  const handleChangeName = () => {
    setNameInput('');
    setHasEnteredName(false);
  };

  const waiting = ['connecting', 'loading'].includes(phase);
  const isUrgent = phase === 'answering' && game.remaining <= 3;

  const status = {
    reading: 'Listen to question narration. Your 10 seconds start right after.',
    answering: game.mic ? 'Say an option (1–4) or tap your answer.' : 'Tap an answer or press keys [1]–[4].',
    recognizing: 'Checking your voice answer…',
    feedback: game.roundComplete ? 'Round complete!' : `Next question in ${advance} seconds`,
    audioBlocked: 'Narration needs your permission to play.',
    audioError: 'Narration is unavailable.',
  }[phase];

  return <>
    <nav className="mode-nav" aria-label="Experience">
      <button onClick={() => onNavigate('home')}>All experiences</button>
      <div className="nav-center-callsign">
        {hasEnteredName && playerName && (
          <span className="nav-player-pill" title="Current Explorer Callsign">
            <User size={13} /> {playerName}
            <button className="nav-change-link" onClick={handleChangeName}>(change)</button>
          </span>
        )}
      </div>
      <button onClick={() => onNavigate('ai')}>Explore with Interactive AI <ArrowRight size={16} /></button>
    </nav>

    <section className="trivia-layout centered-trivia-layout" aria-label="Astronomy trivia">
      <div className="trivia-play">
        {waiting ? (
          <div className="trivia-empty" role="status">
            <Volume2 size={32} />
            <h2>{phase === 'connecting' ? 'Connecting to your host…' : 'Finding your next question…'}</h2>
            <p>{game.notice || 'A moment to get the universe talking.'}</p>
          </div>
        ) : (!hasEnteredName && phase === 'setup') ? (
          /* ===================================================================
             SCREEN 1: User Name / Callsign Entry Screen (Empty by default)
             =================================================================== */
          <div className="name-entry-screen" role="region" aria-label="Player Registration">
            <div className="name-entry-card">
              <div className="name-entry-header">
                <span className="setup-eyebrow">
                  <User size={13} />
                  Player Name
                </span>
                <h2 className="name-entry-title">Enter your name.</h2>
                <p className="name-entry-subtitle">
                  Your score and accuracy will be recorded on the session leaderboard.
                </p>
              </div>

              <form onSubmit={handleNameSubmit} className="name-entry-form">
                <div className="name-input-wrapper">
                  <User className="name-input-icon" size={20} />
                  <input
                    ref={nameInputRef}
                    type="text"
                    className="name-input-field"
                    placeholder="Enter your name..."
                    value={nameInput}
                    onChange={(e) => setNameInput(e.target.value)}
                    maxLength={24}
                    autoFocus
                    aria-label="Your name"
                  />
                  {nameInput.trim().length > 0 && (
                    <button
                      type="button"
                      className="name-clear-btn"
                      onClick={() => setNameInput('')}
                      aria-label="Clear name input"
                    >
                      <X size={16} />
                    </button>
                  )}
                </div>

                <div className="name-action-row">
                  <button type="submit" className="primary-action name-continue-btn">
                    Continue <ArrowRight size={16} />
                  </button>
                  <button type="button" className="secondary-action name-guest-btn" onClick={handleGuest}>
                    Continue as Guest
                  </button>
                </div>
              </form>

              <div className="name-entry-footer-hint">
                <span>Display format: <strong>&lt;Title&gt; [{nameInput.trim() || 'Your Name'}]</strong></span>
              </div>
            </div>
          </div>
        ) : phase === 'setup' ? (
          /* ===================================================================
             SCREEN 2: Cosmic Domain & Difficulty Selection Screen (Fits 100vh)
             =================================================================== */
          <div className="trivia-setup-screen" aria-label="Select cosmic domain and difficulty">
            <div className="setup-header">
              <div className="setup-top-badge-row">
                <span className="setup-player-badge">
                  <User size={13} /> Player: <strong>{playerName}</strong>
                  <button className="change-callsign-link" onClick={handleChangeName}>Change</button>
                </span>
                <div className="setup-guarantee-badges">
                  <span className="setup-cu-guarantee-pill" title="Every round features at least 1 guaranteed CU Boulder discovery">
                    🏔️ Guaranteed CU Boulder Discovery
                  </span>
                  <span className="setup-eyebrow-mini">6 Questions / Round</span>
                </div>
              </div>
              <h2 className="setup-title">Choose your cosmic expedition.</h2>
              <p className="setup-subtitle">
                Select your cosmic domain and challenge tier below, or speak your selection.
              </p>
            </div>

            {game.total > 0 && (
              <div className="setup-session-strip" role="status">
                <div className="session-strip-info">
                  <span>Score: <strong>{(game.points || 0).toLocaleString()} pts</strong></span>
                  <span className="session-dot">•</span>
                  <span>Record: <strong>{game.score}/{game.total}</strong> ({game.accuracy || 0}%)</span>
                  {game.bestStreak > 0 && (
                    <>
                      <span className="session-dot">•</span>
                      <span>Streak: <strong>{game.bestStreak}</strong></span>
                    </>
                  )}
                </div>
                <button
                  className="score-reset-btn"
                  onClick={() => actions.current.resetScore?.()}
                  title="Reset session score and question history"
                >
                  <RotateCcw size={12} />
                  <span>Reset score</span>
                </button>
              </div>
            )}

            {/* Step 1: 4 Distinct Cosmic Domain Cards */}
            <div className="setup-section-block">
              <div className="setup-section-heading">
                <span className="section-step-num">Step 1</span>
                <h3>Cosmic Domain</h3>
                <span className="section-hint">4 Distinct Modes · Zero Repeated Questions</span>
              </div>
              <div className="mode-grid" role="radiogroup" aria-label="Cosmic Modes">
                {TRIVIA_MODES.map((mode, idx) => {
                  const isSelected = (game.mode || 'everything') === mode.id;
                  return (
                    <button
                      key={mode.id}
                      type="button"
                      role="radio"
                      aria-checked={isSelected}
                      className={`mode-card ${isSelected ? 'selected' : ''}`}
                      onClick={() => actions.current.chooseMode?.(mode.id)}
                    >
                      <div className="mode-card-header">
                        <span className="mode-card-icon" aria-hidden="true">{mode.icon}</span>
                        <span className="mode-card-badge">{mode.badge}</span>
                        <span className="mode-card-num">[{idx + 1}]</span>
                      </div>
                      <h4 className="mode-card-title">{mode.title}</h4>
                      <p className="mode-card-desc">{mode.description}</p>
                      <div className="mode-card-status">
                        {isSelected ? (
                          <span className="mode-selected-pill"><Check size={11} /> Selected</span>
                        ) : (
                          <span className="mode-select-prompt">Select domain</span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Step 2: 4 Difficulty Levels */}
            <div className="setup-section-block">
              <div className="setup-section-heading">
                <span className="section-step-num">Step 2</span>
                <h3>Expedition Difficulty</h3>
                <span className="section-hint">Base points scale with tier</span>
              </div>
              <div className="difficulty-grid" role="group" aria-label="Difficulty levels">
                {DIFFICULTY_OPTIONS.map((diff, idx) => {
                  const isCurrent = (game.difficulty || 'all') === diff.id;
                  return (
                    <button
                      key={diff.id}
                      type="button"
                      className={`difficulty-card ${isCurrent ? 'selected' : ''}`}
                      onClick={() => actions.current.chooseDifficulty?.(diff.id, game.mode || 'everything')}
                      aria-label={`${diff.title}, ${diff.levelName}. ${diff.pointsLabel}.`}
                    >
                      <div className="diff-card-top">
                        <span className="diff-option-num">{idx + 1}</span>
                        <span className={`diff-badge diff-${diff.id}`}>
                          {diff.stars} {diff.levelName}
                        </span>
                      </div>
                      <h4 className="diff-card-title">{diff.title}</h4>
                      <p className="diff-card-subtitle">{diff.subtitle}</p>
                      <div className="diff-card-footer">
                        <span className="diff-points-tag">{diff.pointsLabel}</span>
                        <span className="diff-action-prompt">
                          Start <ArrowRight size={14} />
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Launch Action Bar */}
            <div className="setup-launch-bar">
              <button
                type="button"
                className="primary-action setup-launch-btn"
                onClick={() => actions.current.start?.(game.difficulty || 'all', game.mode || 'everything')}
              >
                <span>Launch Expedition: <strong>{currentMode.shortTitle}</strong> ({currentDiff.title})</span>
                <ArrowRight size={17} />
              </button>
            </div>

            <div className={`setup-voice-bar ${game.mic ? 'voice-active' : 'voice-paused'}`}>
              <div className="voice-bar-left">
                {game.mic ? (
                  <span className="sound-wave sound-listening" aria-hidden="true">
                    <span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" />
                  </span>
                ) : (
                  <MicOff size={16} className="voice-bar-icon" />
                )}
                <span className="voice-bar-status">
                  {phase === 'recognizing'
                    ? 'Analyzing your voice command…'
                    : game.mic
                    ? 'Listening: Say “Solar System”, “Galaxy”, “Universe”, or “Stargazer” to start'
                    : 'Voice input paused. Turn on mic or tap any domain & level above.'}
                </span>
              </div>
              {!game.mic && (
                <button
                  className="voice-bar-enable-btn"
                  onClick={() => actions.current.toggleMic?.()}
                >
                  <Mic size={14} /> Enable voice
                </button>
              )}
            </div>

            {game.heard && (
              <p className="trivia-heard setup-heard">
                <span>Heard voice command:</span> “{game.heard}”
              </p>
            )}

            {game.notice && (
              <p className="trivia-notice setup-notice" role="status">
                {game.notice}
              </p>
            )}

            <div className="setup-hints-bar">
              <span>🎙️ Voice: Say domain (“Solar System”, “Galaxy”) & level name</span>
              <span>⌨️ Keys: Press [1–4] for domain · [Enter] Launch Expedition</span>
            </div>
          </div>
        ) : ['paused', 'empty', 'disconnected'].includes(phase) ? (
          <div className="trivia-empty">
            <h2>{phase === 'paused' ? 'Take a little space.' : phase === 'empty' ? 'Level explored.' : 'Let’s reconnect.'}</h2>
            <p>{phase === 'paused' ? 'Your score and question history are saved. Come back for a fresh question whenever you’re ready.' : game.notice}</p>
            {phase === 'empty' && (
              <div className="empty-diff-actions">
                <button className="secondary-action" onClick={() => actions.current.changeDifficulty()}>
                  Select another level
                </button>
              </div>
            )}
            {phase === 'disconnected' && (
              <button className="primary-action" onClick={() => actions.current.reconnect?.()}>
                <RefreshCw size={17} /> Reconnect now
              </button>
            )}
            {phase !== 'disconnected' && (
              <button className="primary-action" onClick={() => actions.current.resume()}>
                <Play size={17} />{phase === 'paused' ? 'Keep exploring' : 'Try fresh questions'}
              </button>
            )}
            <button className="secondary-action" onClick={() => onNavigate('ai')}>
              Visit Interactive AI <ArrowRight size={16} />
            </button>
          </div>
        ) : game.roundComplete ? (
          /* ===================================================================
             SCREEN 3: Exciting Milestone & Hall of Fame Leaderboard (Fits 100vh)
             =================================================================== */
          <div className="trivia-completion-screen" role="region" aria-label={`Round ${game.round || 1} Complete`}>
            <StardustCelebration />

            {/* Completion Header Banner */}
            <div className="completion-header">
              <div className="astro-distinction-badge">
                <Trophy size={14} />
                <span>Round {game.round || 1} Complete · {currentMode.icon} {currentMode.title}</span>
              </div>

              <div className="astro-title-banner">
                <div className="title-text-group">
                  <span className="title-prefix-label">Leaderboard Designation</span>
                  <h2 className="unique-astro-title">
                    {savedResult?.astroTitle || generateUniqueAstroTitle(playerName, game.accuracy)}
                  </h2>
                </div>
                {savedResult?.userRank && (
                  <div className="user-rank-badge">
                    <span className="rank-label">Rank</span>
                    <strong className="rank-number">#{savedResult.userRank}</strong>
                  </div>
                )}
              </div>

              <p className="completion-motivation-text">
                All {game.roundTotal || 6} questions completed in <strong>{currentMode.title}</strong> · <strong>{currentDiff.title}</strong>.
              </p>
            </div>

            {/* Split Content: Performance Summary (Left) & Hall of Fame Leaderboard (Right) */}
            <div className="completion-content-split">
              {/* Left Column: Metrics & CU Badge */}
              <div className="completion-left-pane">
                <div className="completion-metrics-grid" role="group" aria-label="Round achievements">
                  <div className="completion-metric-card">
                    <span className="metric-val positive">
                      {game.roundCorrect ?? result?.round_correct ?? 0} / {game.roundTotal || 6}
                    </span>
                    <span className="metric-lbl">Correct</span>
                    <span className="metric-sub">
                      {Math.round(((game.roundCorrect ?? result?.round_correct ?? 0) / (game.roundTotal || 6)) * 100)}% accuracy
                    </span>
                  </div>

                  <div className="completion-metric-card">
                    <span className="metric-val accent">
                      +{(game.roundPoints ?? result?.round_points ?? 0).toLocaleString()}
                    </span>
                    <span className="metric-lbl">Round Pts</span>
                    <span className="metric-sub">Earned this round</span>
                  </div>

                  <div className="completion-metric-card">
                    <span className="metric-val">
                      {(game.points || 0).toLocaleString()}
                    </span>
                    <span className="metric-lbl">Total Score</span>
                    <span className="metric-sub">{game.score} of {game.total} total</span>
                  </div>

                  <div className="completion-metric-card">
                    <span className="metric-val accent">
                      {game.bestStreak || game.streak || 0}
                    </span>
                    <span className="metric-lbl">Best Streak</span>
                    <span className="metric-sub">
                      {(game.streak >= 5 ? '🔥 1.5× mult' : game.streak >= 3 ? '🔥 1.25× mult' : 'Keep answering!')}
                    </span>
                  </div>
                </div>

                <div className="completion-cu-card">
                  <span className="cu-card-icon" aria-hidden="true">🏔️</span>
                  <div className="cu-card-content">
                    <h4>CU Boulder Astrophysics & Fiske Planetarium</h4>
                    <p>
                      LASP deep space missions, Fiske 8K Dome, CASA, and planetary discoveries.
                    </p>
                  </div>
                </div>
              </div>

              {/* Right Column: Hall of Fame Leaderboard */}
              <div className="completion-right-pane">
                <div className="leaderboard-card">
                  <div className="leaderboard-header">
                    <div className="leaderboard-title-group">
                      <Award size={16} className="leaderboard-icon" />
                      <h3>Hall of Fame Leaderboard</h3>
                    </div>
                    <span className="leaderboard-count">Top Explorers</span>
                  </div>

                  <div className="leaderboard-table-wrap">
                    <table className="leaderboard-table" aria-label="Top trivia scores">
                      <thead>
                        <tr>
                          <th className="th-rank">Rank</th>
                          <th className="th-player">Explorer & Distinction</th>
                          <th className="th-score">Score</th>
                          <th className="th-acc">Acc</th>
                        </tr>
                      </thead>
                      <tbody>
                        {leaderboard.slice(0, 5).map((entry, idx) => {
                          const isCurrentUser = entry.isUser || entry.id === savedResult?.entry?.id;
                          return (
                            <tr key={entry.id || idx} className={isCurrentUser ? 'current-user-row' : ''}>
                              <td className="td-rank">
                                {idx === 0 ? '🥇' : idx === 1 ? '🥈' : idx === 2 ? '🥉' : `#${idx + 1}`}
                              </td>
                              <td className="td-player">
                                <span className="entry-title-text" title={entry.astroTitle}>
                                  {entry.astroTitle}
                                </span>
                                {isCurrentUser && <span className="you-pill">You</span>}
                              </td>
                              <td className="td-score">
                                <strong>{(entry.score || 0).toLocaleString()}</strong>
                              </td>
                              <td className="td-acc">{entry.accuracy || 100}%</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>

            {/* Action Bar */}
            <div className="completion-actions">
              <button
                className="primary-action start-next-round-btn"
                onClick={() => actions.current.next()}
                autoFocus
              >
                Start Round {(game.round || 1) + 1} ({currentMode.shortTitle}) <ArrowRight size={18} />
              </button>
              <button
                className="secondary-action"
                onClick={() => actions.current.changeMode?.()}
              >
                <Compass size={16} />Select another domain or level
              </button>
              <button
                className="secondary-action"
                onClick={() => onNavigate('ai')}>
                Explore with Interactive AI <ArrowRight size={16} />
              </button>
            </div>

            <div className="completion-hints-bar">
              <span>⌨️ Press [Enter] or [Space] to immediately launch Round {(game.round || 1) + 1}</span>
            </div>
          </div>
        ) : q && <>
          {/* ===================================================================
             SCREEN 4: Centered Question HUD & Content (Fits 100vh)
             =================================================================== */}
          <div className="trivia-hud-bar" role="region" aria-label="Trivia status and score">
            <div className="hud-left-group">
              {hasEnteredName && playerName && (
                <span className="hud-player-tag" title="Explorer Callsign">
                  <User size={12} /> {playerName}
                </span>
              )}
              <div className="hud-round-badge">
                <span className="hud-round-label">
                  Round {game.round || 1} · Q{game.roundQuestion || 1} of {game.roundTotal || 6}
                </span>
                <div className="round-pip-track" aria-hidden="true" title={`Question ${game.roundQuestion || 1} of ${game.roundTotal || 6}`}>
                  {Array.from({ length: game.roundTotal || 6 }).map((_, i) => {
                    const step = i + 1;
                    const isDone = (game.roundQuestion || 1) > step || ((game.roundQuestion || 1) === step && result);
                    const isCurrent = (game.roundQuestion || 1) === step && !result;
                    return (
                      <span
                        key={i}
                        className={`round-pip ${isDone ? 'done' : ''} ${isCurrent ? 'current' : ''}`}
                      />
                    );
                  })}
                </div>
              </div>
              <div className="hud-mode-pill" title={`Active Cosmic Domain: ${currentMode.title}`}>
                <span className="hud-mode-icon">{currentMode.icon}</span>
                <span className="hud-mode-name">{currentMode.shortTitle}</span>
              </div>
              <div className="hud-category-group">
                <span className="hud-category-pill">{q.category}</span>
                {(q.is_cu || q.category === 'CU Astrophysics') && (
                  <span className="cu-tag" title="Guaranteed CU Boulder discovery in this round">
                    🏔️ CU Boulder
                  </span>
                )}
                <span className={`diff-badge diff-${q.difficulty || 'medium'}`}>
                  {q.difficulty === 'easy' ? '★ Stargazer' : q.difficulty === 'hard' ? '★★★ Astrophysicist' : '★★ Astronomer'}
                </span>
              </div>
            </div>

            <div className="hud-right-group">
              <div className="hud-score-chip" title="Current total points">
                <strong className="hud-score-val">{(game.points || 0).toLocaleString()}</strong>
                <span className="hud-score-unit">pts</span>
              </div>

              {game.streak > 1 && (
                <div className={`hud-streak-pill ${game.streak >= 5 ? 'streak-supernova' : game.streak >= 3 ? 'streak-flame' : ''}`} title="Consecutive correct answers">
                  {game.streak >= 5 ? <Sparkles size={13} className="streak-spin-icon" /> : <Zap size={13} />}
                  <span>{game.streak} streak</span>
                  {game.streak >= 3 && (
                    <small className="streak-mult-badge">
                      {game.streak >= 5 ? '🔥 1.5×' : '🔥 1.25×'}
                    </small>
                  )}
                </div>
              )}

              <div className="hud-stats-group" title="Session accuracy and record">
                <span className="hud-stat-cell">
                  <strong>{game.score}</strong>/{game.total}
                  <small>correct</small>
                </span>
                <span className="hud-stat-cell">
                  <strong>{game.accuracy || 0}%</strong>
                  <small>acc</small>
                </span>
                {game.bestStreak > 0 && (
                  <span className="hud-stat-cell">
                    <strong>{game.bestStreak}</strong>
                    <small>best</small>
                  </span>
                )}
              </div>

              {game.total > 0 && (
                <button
                  className="hud-reset-btn"
                  onClick={() => actions.current.resetScore?.()}
                  title="Reset session score and question history"
                  aria-label="Reset score"
                >
                  <RotateCcw size={12} />
                </button>
              )}
            </div>
          </div>

          <h2 className="trivia-question question-enter-anim" key={q.id} ref={heading} tabIndex={-1}>{q.question}</h2>

          <div className="trivia-timing">
            <p role="status">
              {phase === 'reading' && (
                <span className="sound-wave" aria-hidden="true">
                  <span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" />
                </span>
              )}
              {phase === 'answering' && game.mic && (
                <span className="sound-wave sound-listening" aria-hidden="true">
                  <span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" />
                </span>
              )}
              {status}
            </p>
            {!result && (
              <span className={`trivia-seconds ${isUrgent ? 'urgent' : ''}`} aria-label={`${game.remaining} seconds remaining`}>
                {game.remaining}<small>sec</small>
              </span>
            )}
          </div>

          <div className="trivia-time-track" aria-hidden="true">
            <span
              className={isUrgent ? 'urgent' : ''}
              style={{ width: `${result ? 0 : (game.remaining / 10) * 100}%` }}
            />
          </div>

          <div className="trivia-options" key={q.id} role="group" aria-label="Answer choices">
            {q.options.map((option, index) => {
              const isSelected = result && result.selected === index;
              const isCorrect = result?.correct_index === index;
              const isWrong = isSelected && !isCorrect;
              return (
                <button
                  key={index}
                  className={`trivia-option option-stagger-${index} ${isCorrect ? 'correct correct-bounce' : ''} ${isWrong ? 'incorrect shake-wrong' : ''}`}
                  disabled={phase !== 'answering'}
                  onClick={() => actions.current.answer(index)}
                  aria-keyshortcuts={`${index + 1}`}
                  aria-label={`Option ${index + 1}: ${option}${isCorrect ? ', correct answer' : ''}${isWrong ? ', your answer' : ''}`}
                >
                  <span className="option-number">{index + 1}</span>
                  <span className="option-text">{option}</span>
                  {isCorrect ? (
                    <Check size={24} className="check-icon-bounce" aria-hidden="true" />
                  ) : isWrong ? (
                    <X size={24} className="cross-icon-shake" aria-hidden="true" />
                  ) : null}
                </button>
              );
            })}
          </div>

          {result && (
            <section className="trivia-explanation explanation-reveal-anim" aria-live="polite">
              <div className="explanation-header">
                <h3 className={result.correct ? 'result-title-correct' : 'result-title-wrong'}>
                  {result.correct ? '✨ Correct!' : result.selected === null ? '⏰ Time’s up.' : 'Not quite.'}
                </h3>
                {result.correct && (
                  <span className="round-points-pill points-bounce">
                    +{result.question_points || result.round_points} pts
                    {result.streak_multiplier > 1 && (
                      <small className="flame-mult-tag">
                        🔥 {result.streak_multiplier}× streak!
                      </small>
                    )}
                  </span>
                )}
              </div>
              {!result.correct && (
                <p className="result-answer-callout">
                  The correct answer is Option {result.correct_index + 1}: <strong>{q.options[result.correct_index]}</strong>
                </p>
              )}
              {result.correct && result.speed_bonus > 0 && (
                <div className="trivia-source">
                  <span className="speed-bonus-tag speed-zap-anim">
                    ⚡ +{result.speed_bonus} speed bonus!
                  </span>
                </div>
              )}
            </section>
          )}

          {game.heard && <p className="trivia-heard">Heard: “{game.heard}”</p>}
          {game.notice && <p className="trivia-notice" role="status">{game.notice}</p>}

          {['audioBlocked', 'audioError'].includes(phase) && (
            <div className="trivia-actions">
              {!(phase === 'audioError' && result) && (
                <button
                  className="primary-action"
                  onClick={() => phase === 'audioError' ? actions.current.send({ type: 'retry_narration', question_id: q.id }) : actions.current.play()}
                >
                  <Volume2 size={17} />Play narration
                </button>
              )}
              <button className="secondary-action" onClick={() => actions.current.silent()}>Read silently</button>
            </div>
          )}

          <div className="trivia-actions">
            <div className="action-buttons-left">
              <button
                className={`secondary-action mic-toggle-btn ${game.mic ? 'mic-active' : ''}`}
                aria-pressed={game.mic}
                onClick={() => actions.current.toggleMic?.()}
                disabled={phase === 'disconnected'}
              >
                {game.mic ? <Mic size={17} /> : <MicOff size={17} />}
                {game.mic ? 'Voice answers on' : 'Enable voice answers'}
              </button>
              <button className="secondary-action" onClick={() => actions.current.changeMode?.()}>
                <Compass size={16} />Change domain & level
              </button>
              <button className="secondary-action" onClick={() => actions.current.pause()}>
                <Pause size={16} />Pause game
              </button>
            </div>
            <div className="action-buttons-right">
              {phase === 'feedback' && (
                <button className="primary-action" onClick={() => actions.current.next()}>
                  Next question <ArrowRight size={18} />
                </button>
              )}
            </div>
          </div>
          <p className="trivia-mic-hint">
            Say “option one”, “option two”, “option three”, or “option four”. Microphone listens only during answer time.
          </p>
        </>}
      </div>
    </section>
  </>;
}
