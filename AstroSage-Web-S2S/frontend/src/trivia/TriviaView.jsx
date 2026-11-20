import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, X, Mic, MicOff, Pause, Play, Volume2, Zap, RotateCcw, Compass, Sparkles, User, Trophy, Award, RefreshCw, Orbit } from 'lucide-react';
import useTrivia from './useTrivia';
import { DIFFICULTY_OPTIONS, getDifficultyOption } from './difficultyMeta.js';
import { generateUniqueAstroTitle, getLeaderboard, saveLeaderboardEntry } from './leaderboard';
import VoiceNameButton from '../components/VoiceNameButton';

export const TRIVIA_MODES = [
  {
    id: 'everything',
    title: 'Everything Under the Sun',
    shortTitle: 'All Cosmos',
    icon: '☀️',
    badge: 'Comprehensive',
    tagline: 'All cosmic realms & eras',
  },
  {
    id: 'solar-system',
    title: 'Our Solar System',
    shortTitle: 'Solar System',
    icon: '🪐',
    badge: 'Planetary',
    tagline: 'Sun, planets & moons',
  },
  {
    id: 'galaxy',
    title: 'Our Galaxy',
    shortTitle: 'Milky Way',
    icon: '🌌',
    badge: 'Galactic',
    tagline: 'Milky Way spiral & stars',
  },
  {
    id: 'universe',
    title: 'Universe & Multiverse',
    shortTitle: 'Cosmology',
    icon: '🔭',
    badge: 'Cosmology',
    tagline: 'Cosmology & dark energy',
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

export default function TriviaView({ onNavigate, explorerName = '', onUpdateExplorerName }) {
  const game = useTrivia();
  const { question: q, result, phase, actions } = game;
  const [advance, setAdvance] = useState(4);
  const heading = useRef(null);
  const nameInputRef = useRef(null);

  // Player Name State - initialized from global explorerName if set
  const [playerName, setPlayerName] = useState(explorerName || '');
  const [hasEnteredName, setHasEnteredName] = useState(() => Boolean(explorerName && explorerName.trim().length > 0));
  const [nameInput, setNameInput] = useState(''); // Strict empty string initial value

  // Keep in sync if global explorerName changes
  useEffect(() => {
    if (explorerName && !playerName) {
      setPlayerName(explorerName);
      setHasEnteredName(true);
    }
  }, [explorerName]);

  // Leaderboard & Distinction State
  const [savedResult, setSavedResult] = useState(null);
  const [leaderboard, setLeaderboard] = useState(() => getLeaderboard());

  const currentDiff = getDifficultyOption(game.difficulty);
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
    onUpdateExplorerName?.(clean);
    try { localStorage.setItem('astrosage-explorer-name', clean); } catch {}
  };

  const handleGuest = () => {
    const clean = 'Guest Explorer';
    setPlayerName(clean);
    setHasEnteredName(true);
    onUpdateExplorerName?.(clean);
    try { localStorage.setItem('astrosage-explorer-name', clean); } catch {}
  };

  const handleChangeName = () => {
    setNameInput('');
    setHasEnteredName(false);
  };

  const waiting = ['connecting', 'loading'].includes(phase);
  const isUrgent = phase === 'answering' && game.remaining <= 3;
  const hasVisual = Boolean(q && (q.visual?.image_url || q.visual_url));
  const isQuestionScreen =
    hasEnteredName &&
    !(waiting && !q) &&
    phase !== 'modeSelect' &&
    !['paused', 'empty', 'disconnected'].includes(phase) &&
    !game.roundComplete &&
    Boolean(q);

  const status = {
    reading: 'Reading question aloud… timer starts once finished.',
    answering: game.mic ? 'Say an option (1–4) or tap your answer.' : 'Tap an answer or press keys [1]–[4].',
    recognizing: 'Checking your voice answer…',
    feedback: game.roundComplete ? 'Round complete!' : `Next question in ${advance} seconds`,
    audioBlocked: 'Narration needs your permission to play.',
    audioError: 'Narration is unavailable.',
  }[phase];

  return <div className="app-shell trivia-shell">
    <nav className="mode-nav" aria-label="Experience">
      <button onClick={() => onNavigate('home')}>All experiences</button>
      <div className="nav-center-callsign">
        {hasEnteredName && playerName && (
          <span className="nav-player-pill" title="Current Explorer Callsign">
            <User size={13} /> {playerName}
            <button type="button" className="nav-change-link" onClick={handleChangeName}>(change)</button>
          </span>
        )}
      </div>
      <button onClick={() => onNavigate('ai')}>Explore with Interactive AI <ArrowRight size={16} /></button>
    </nav>

    <section className="trivia-layout centered-trivia-layout" aria-label="Astronomy trivia">
      <div className={`trivia-play ${isQuestionScreen ? 'is-question-active' : 'is-stage-scroll'}`}>
        {(!hasEnteredName) ? (
          /* ===================================================================
             SCREEN 1: User Name / Callsign Entry Screen (Rock solid, no flicker)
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
                  <VoiceNameButton
                    onVoiceName={(spoken) => {
                      setNameInput(spoken);
                      nameInputRef.current?.focus();
                    }}
                    title="Speak your name"
                  />
                  {nameInput.trim().length > 0 && (
                    <button
                      type="button"
                      className="name-clear-btn"
                      onClick={() => {
                        setNameInput('');
                        nameInputRef.current?.focus();
                      }}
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
        ) : (waiting && !q) ? (
          <div className="trivia-empty" role="status">
            <div className="trivia-loading-orb">
              <Orbit size={32} />
            </div>
            <h2>{phase === 'connecting' ? 'Connecting to your planetarium host…' : 'Preparing cosmic question…'}</h2>
            <p>{game.notice || 'Calibrating cosmic telemetry.'}</p>
          </div>
        ) : phase === 'setup' ? (
          /* ===================================================================
             SCREEN 2: Cosmic Domain & Difficulty Selection Screen (Fits 100vh)
             =================================================================== */
          <div className="trivia-setup-screen" aria-label="Select cosmic domain and difficulty">
            <div className="setup-header">
              <div className="setup-top-badge-row">
                <span className="setup-player-badge">
                  <User size={13} /> Callsign: <strong>{playerName}</strong>
                  <button type="button" className="change-callsign-link" onClick={handleChangeName}>Change</button>
                </span>
                <span className="setup-cu-guarantee-pill" title="Every round features at least 1 guaranteed CU Boulder discovery">
                  🏔️ Guaranteed CU Boulder Question
                </span>
              </div>
              <h2 className="setup-title">Choose your cosmic expedition.</h2>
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

            {/* Cosmic Domain Selection */}
            <div className="setup-section-block">
              <div className="setup-section-heading">
                <span className="section-category-label">1. Cosmic Domain</span>
              </div>
              <div className="mode-grid" role="radiogroup" aria-label="Cosmic Modes">
                {TRIVIA_MODES.map((mode) => {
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
                      <div className="mode-card-top">
                        <span className="mode-card-icon" aria-hidden="true">{mode.icon}</span>
                        {isSelected && (
                          <span className="mode-card-check" aria-label="Selected">
                            <Check size={14} />
                          </span>
                        )}
                      </div>
                      <div className="mode-card-body">
                        <h4 className="mode-card-title">{mode.title}</h4>
                        <p className="mode-card-tagline">{mode.tagline}</p>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Difficulty Tier Selection */}
            <div className="setup-section-block">
              <div className="setup-section-heading">
                <span className="section-category-label">2. Challenge Tier</span>
              </div>
              <div className="difficulty-grid" role="group" aria-label="Difficulty levels">
                {DIFFICULTY_OPTIONS.map((diff) => {
                  const isSelected = (game.difficulty || 'all') === diff.id;
                  return (
                    <button
                      key={diff.id}
                      type="button"
                      className={`difficulty-card ${isSelected ? 'selected' : ''}`}
                      onClick={() => {
                        if (isSelected) {
                          actions.current.start?.(diff.id, game.mode || 'everything');
                        } else {
                          actions.current.selectDifficulty?.(diff.id);
                        }
                      }}
                      aria-label={`${diff.title}, ${diff.levelName}. ${diff.pointsLabel}.`}
                    >
                      <div className="diff-card-header">
                        <span className={`diff-badge diff-${diff.id}`}>
                          {diff.stars} {diff.levelName}
                        </span>
                        <span className="diff-points-tag">{diff.pointsLabel}</span>
                      </div>
                      <h4 className="diff-card-title">{diff.title}</h4>
                      {diff.description && <p className="diff-card-desc">{diff.description}</p>}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Prominent Launch Action Bar */}
            <div className="setup-launch-bar">
              <button
                type="button"
                className="primary-action setup-launch-btn"
                onClick={() => actions.current.start?.(game.difficulty || 'all', game.mode || 'everything')}
              >
                <span>Launch Expedition: <strong>{currentMode.title}</strong> · {currentDiff.title}</span>
                <ArrowRight size={18} />
              </button>
            </div>

            {/* Sleek 1-line Voice & Hotkeys Bar */}
            <div className={`setup-voice-bar ${game.mic ? 'voice-active' : 'voice-paused'}`}>
              <div className="voice-bar-left">
                {game.mic ? (
                  <span className="sound-wave sound-listening" aria-hidden="true">
                    <span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" /><span className="sound-bar" />
                  </span>
                ) : (
                  <MicOff size={14} className="voice-bar-icon" />
                )}
                <span className="voice-bar-status">
                  {game.mic
                    ? 'Voice ready: say a domain or difficulty to choose'
                    : 'Voice off'}
                </span>
                {!game.mic && (
                  <button
                    type="button"
                    className="voice-bar-enable-btn"
                    onClick={() => actions.current.toggleMic?.()}
                  >
                    <Mic size={12} /> Enable voice
                  </button>
                )}
              </div>
              <span className="setup-keys-hint">Keys [1–4] select domain · [Enter] launch</span>
            </div>

            {game.heard && (
              <p className="trivia-heard setup-heard">
                <span>Heard:</span> “{game.heard}”
              </p>
            )}

            {game.notice && !game.notice.toLowerCase().includes('cosmic domain') && (
              <p className="trivia-notice setup-notice" role="status">
                {game.notice}
              </p>
            )}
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
                className="secondary-action token-claim-btn"
                onClick={() => onNavigate('sorting')}
                style={{ borderColor: 'var(--accent-gold, #cfb87c)', color: 'var(--accent-gold, #cfb87c)' }}
              >
                <Sparkles size={16} /> Claim Observatory House & Token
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
                  {q.difficulty === 'easy' ? '★ Stargazer' : q.difficulty === 'hard' ? '★★★ Astrophysicist' : q.difficulty === 'expert' ? '★★★★ Cosmic Scholar' : '★★ Astronomer'}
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

          <div className="trivia-question-scroll">
            <div className={`active-question-container ${hasVisual ? 'has-visual' : ''}`} key={q.id}>
              <div className={`question-stage-grid ${hasVisual ? 'has-visual' : ''}`}>
                {hasVisual && (
                  <div className="trivia-question-visual" aria-hidden="true">
                    <img
                      src={q.visual?.image_url || q.visual_url}
                      alt={q.visual?.title || 'Celestial observation'}
                      className="trivia-visual-preview"
                      loading="eager"
                    />
                    {q.visual?.caption && (
                      <span className="trivia-visual-caption" title={q.visual.caption}>{q.visual.caption}</span>
                    )}
                  </div>
                )}

                <div className="question-prompt-block">
                  <h2 className="trivia-question question-enter-anim" ref={heading} tabIndex={-1}>{q.question}</h2>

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
                </div>
              </div>

              <div className="trivia-options" role="group" aria-label="Answer choices">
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
            </div>
          </div>

          <div className="trivia-bottom-dock">
            {(game.heard || game.notice) && (
              <div className="trivia-feedback-strip">
                {game.heard && <p className="trivia-heard">Heard: “{game.heard}”</p>}
                {game.notice && <p className="trivia-notice" role="status">{game.notice}</p>}
              </div>
            )}

            {['audioBlocked', 'audioError'].includes(phase) && (
              <div className="trivia-actions trivia-audio-actions">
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
          </div>
        </>}
      </div>
    </section>
  </div>;
}
