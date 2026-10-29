import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, X, Mic, MicOff, Pause, Play, Volume2, Zap, RotateCcw, Compass, Sparkles, User, Trophy, Award, RefreshCw } from 'lucide-react';
import useTrivia from './useTrivia';
import { generateUniqueAstroTitle, getLeaderboard, saveLeaderboardEntry } from './leaderboard';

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
    subtitle: 'Solar System & Planetary Wonders',
    pointsLabel: '100 base pts',
  },
  {
    id: 'medium',
    levelName: 'Medium',
    stars: '★★',
    title: 'Astronomer',
    subtitle: 'Stellar Evolution & Exoplanets',
    pointsLabel: '150 base pts',
  },
  {
    id: 'hard',
    levelName: 'Hard',
    stars: '★★★',
    title: 'Astrophysicist',
    subtitle: 'General Relativity & Cosmology',
    pointsLabel: '250 base pts',
  },
  {
    id: 'all',
    levelName: 'Curated Mix',
    stars: '✦',
    title: 'All Levels',
    subtitle: 'Comprehensive Cosmic Expedition',
    pointsLabel: 'Dynamic pts',
  },
];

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

  useEffect(() => {
    if (q) heading.current?.focus();
  }, [q?.id]);

  // Block 1-4 shortcuts when on Name Entry screen
  useEffect(() => {
    const blockKeysIfNoName = (e) => {
      if (!hasEnteredName && phase === 'setup' && /^[1-4]$/.test(e.key)) {
        if (!/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName)) {
          e.stopPropagation();
        }
      }
    };
    window.addEventListener('keydown', blockKeysIfNoName, true);
    return () => window.removeEventListener('keydown', blockKeysIfNoName, true);
  }, [hasEnteredName, phase]);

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
  }, [game.roundComplete, playerName, game.accuracy, game.points, game.roundCorrect, currentDiff.title, savedResult]);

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
          <div className="name-entry-screen" role="region" aria-label="Expedition Registration">
            <div className="name-entry-card">
              <div className="name-entry-header">
                <span className="setup-eyebrow">
                  <Sparkles size={13} />
                  Cosmic Expedition Registration
                </span>
                <h2 className="name-entry-title">Enter your callsign.</h2>
                <p className="name-entry-subtitle">
                  Personalize your astronomical journey, compete on the Hall of Fame leaderboard, and earn unique cosmic distinctions.
                </p>
              </div>

              <form onSubmit={handleNameSubmit} className="name-entry-form">
                <div className="name-input-wrapper">
                  <User className="name-input-icon" size={20} />
                  <input
                    ref={nameInputRef}
                    type="text"
                    className="name-input-field"
                    placeholder="Enter your name or callsign..."
                    value={nameInput}
                    onChange={(e) => setNameInput(e.target.value)}
                    maxLength={24}
                    autoFocus
                    aria-label="Your name or callsign"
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
                    Continue to Difficulty Selection <ArrowRight size={16} />
                  </button>
                  <button type="button" className="secondary-action name-guest-btn" onClick={handleGuest}>
                    Explore as Guest
                  </button>
                </div>
              </form>

              <div className="name-entry-footer-hint">
                <span>✦ Your distinction will be awarded as: <strong>&lt;Unique Astro Title&gt; [{nameInput.trim() || 'Your Name'}]</strong></span>
              </div>
            </div>
          </div>
        ) : phase === 'setup' ? (
          /* ===================================================================
             SCREEN 2: Decluttered Difficulty Selection Screen (Fits 100vh)
             =================================================================== */
          <div className="trivia-setup-screen" aria-label="Select difficulty level">
            <div className="setup-header">
              <div className="setup-top-badge-row">
                <span className="setup-player-badge">
                  <User size={13} /> Explorer: <strong>{playerName}</strong>
                  <button className="change-callsign-link" onClick={handleChangeName}>Change</button>
                </span>
                <span className="setup-eyebrow-mini">6 Questions · 1 CU Boulder Discovery</span>
              </div>
              <h2 className="setup-title">Choose your difficulty level.</h2>
              <p className="setup-subtitle">
                Say your level by voice or tap an option below to launch your expedition.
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
                    ? 'Listening: Say “Stargazer”, “Astronomer”, “Astrophysicist”, “All levels”, or “Option 1–4”'
                    : 'Voice input paused. Turn on mic or tap any level below.'}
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

            {/* Decluttered 4 Cards: Compact, No verbose paragraphs, fits on 100vh */}
            <div className="difficulty-grid" role="group" aria-label="Difficulty levels">
              {DIFFICULTY_OPTIONS.map((diff, idx) => {
                const isCurrent = (game.difficulty || 'all') === diff.id;
                return (
                  <button
                    key={diff.id}
                    className={`difficulty-card ${isCurrent ? 'selected' : ''}`}
                    onClick={() => actions.current.chooseDifficulty?.(diff.id)}
                    aria-label={`Option ${idx + 1}: ${diff.title}, ${diff.levelName}. ${diff.pointsLabel}.`}
                  >
                    <div className="diff-card-top">
                      <span className="diff-option-num">{idx + 1}</span>
                      <span className={`diff-badge diff-${diff.id}`}>
                        {diff.stars} {diff.levelName}
                      </span>
                    </div>
                    <h3 className="diff-card-title">{diff.title}</h3>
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

            <div className="setup-hints-bar">
              <span>🎙️ Voice: Say level name or “Option 1–4”</span>
              <span>⌨️ Keys: Press [1], [2], [3], or [4]</span>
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
            {/* Prestigious Header Banner */}
            <div className="completion-header">
              <div className="astro-distinction-badge">
                <Sparkles size={14} />
                <span>Cosmic Distinction Awarded · Round {game.round || 1} Complete</span>
              </div>

              <div className="astro-title-banner">
                <div className="trophy-wrap">
                  <Trophy size={32} className="trophy-icon" />
                </div>
                <div className="title-text-group">
                  <span className="title-prefix-label">Official Astronomical Designation</span>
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
                Outstanding curiosity! You explored all {game.roundTotal || 6} questions in the <strong>{currentDiff.title}</strong> expedition. University of Colorado Boulder astrophysics and deep space exploration celebrate your cosmic pursuit.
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
                      {(game.streak >= 5 ? '1.5× mult' : game.streak >= 3 ? '1.25× mult' : 'Keep answering!')}
                    </span>
                  </div>
                </div>

                <div className="completion-cu-card">
                  <span className="cu-card-icon" aria-hidden="true">🏔️</span>
                  <div className="cu-card-content">
                    <h4>CU Boulder Astrophysics & Fiske Planetarium Knowledge</h4>
                    <p>
                      Featuring discoveries from CU Boulder (LASP, Fiske 8K Dome, CASA, JILA, and MAVEN).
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
                Start Round {(game.round || 1) + 1} <ArrowRight size={18} />
              </button>
              <button
                className="secondary-action"
                onClick={() => actions.current.changeDifficulty?.()}
              >
                <Compass size={16} />Select another level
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
              <div className="hud-category-group">
                <span className="hud-category-pill">{q.category}</span>
                {q.category === 'CU Astrophysics' && (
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
                <div className="hud-streak-pill" title="Consecutive correct answers">
                  <Zap size={13} />
                  <span>{game.streak} streak</span>
                  {game.streak >= 3 && <small>{game.streak >= 5 ? '1.5×' : '1.25×'}</small>}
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

          <h2 className="trivia-question" ref={heading} tabIndex={-1}>{q.question}</h2>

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

          <div className="trivia-options" role="group" aria-label="Answer choices">
            {q.options.map((option, index) => {
              const correct = result?.correct_index === index;
              const wrong = result && result.selected === index && !correct;
              return (
                <button
                  key={index}
                  className={`trivia-option ${correct ? 'correct' : ''} ${wrong ? 'incorrect' : ''}`}
                  disabled={phase !== 'answering'}
                  onClick={() => actions.current.answer(index)}
                  aria-keyshortcuts={`${index + 1}`}
                  aria-label={`Option ${index + 1}: ${option}${correct ? ', correct answer' : ''}${wrong ? ', your answer' : ''}`}
                >
                  <span className="option-number">{index + 1}</span>
                  <span className="option-text">{option}</span>
                  {correct ? <Check size={24} aria-hidden="true" /> : wrong ? <X size={24} aria-hidden="true" /> : null}
                </button>
              );
            })}
          </div>

          {result && (
            <section className="trivia-explanation" aria-live="polite">
              <div className="explanation-header">
                <h3>{result.correct ? 'Correct!' : result.selected === null ? 'Time’s up.' : 'Not quite.'}</h3>
                {result.correct && (
                  <span className="round-points-pill">
                    +{result.question_points || result.round_points} pts
                    {result.streak_multiplier > 1 && <small> ({result.streak_multiplier}× streak!)</small>}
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
                  <span className="speed-bonus-tag">⚡ +{result.speed_bonus} speed bonus</span>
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
              <button className="secondary-action" onClick={() => actions.current.changeDifficulty?.()}>
                <Compass size={16} />Change level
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
