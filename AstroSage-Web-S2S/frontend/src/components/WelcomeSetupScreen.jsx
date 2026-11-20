import React, { useState, useRef, useEffect } from 'react';
import { Orbit, Sun, Moon, ArrowRight, Volume2, Square, Sparkles, Check, User } from 'lucide-react';
import VoiceNameButton from './VoiceNameButton';
import { VOICE_CHARACTER_PRESETS, getVoiceCharacterPreset, normalizeVoiceCharacterId } from '../audio/voiceCharacters';
import { resolveApiUrl } from '../visuals/proxyUrl';

export default function WelcomeSetupScreen({
  initialName = '',
  initialCharacter = 'experienced_astrophysicist',
  night = true,
  allowBack = false,
  onBack = null,
  onToggleTheme,
  onComplete,
}) {
  const [name, setName] = useState(initialName || '');
  const [selectedChar, setSelectedChar] = useState(
    normalizeVoiceCharacterId(initialCharacter)
  );
  const [previewingId, setPreviewingId] = useState(null);
  const [loadingId, setLoadingId] = useState(null);
  const [previewError, setPreviewError] = useState('');
  const audioRef = useRef(null);
  const urlRef = useRef('');

  const stopPreview = () => {
    if (audioRef.current) {
      try {
        audioRef.current.onended = null;
        audioRef.current.onerror = null;
        audioRef.current.pause();
      } catch {}
      audioRef.current = null;
    }
    if (urlRef.current) {
      try {
        URL.revokeObjectURL(urlRef.current);
      } catch {}
      urlRef.current = '';
    }
    setPreviewingId(null);
  };

  useEffect(() => {
    return () => stopPreview();
  }, []);

  const warmCharacter = (cid) => {
    try {
      fetch(resolveApiUrl(`/api/voice/characters/${cid}/preview?warm_only=1`), {
        method: 'POST',
      }).catch(() => {});
    } catch {}
  };

  const handleSelectCharacter = (cid) => {
    setSelectedChar(cid);
    setPreviewError('');
    warmCharacter(cid);
  };

  const handlePreview = async (e, cid) => {
    e.stopPropagation();
    setPreviewError('');
    if (previewingId === cid) {
      stopPreview();
      return;
    }
    stopPreview();
    setSelectedChar(cid);
    setLoadingId(cid);
    try {
      const resp = await fetch(resolveApiUrl(`/api/voice/characters/${cid}/preview`), {
        method: 'POST',
      });
      if (!resp.ok) throw new Error(`Preview unavailable (${resp.status})`);
      const blob = await resp.blob();
      const objUrl = URL.createObjectURL(blob);
      urlRef.current = objUrl;
      const audio = new Audio(objUrl);
      audioRef.current = audio;
      setLoadingId(null);
      setPreviewingId(cid);
      audio.onended = () => stopPreview();
      audio.onerror = () => {
        stopPreview();
        setPreviewError('Could not play voice preview in this browser.');
      };
      await audio.play();
    } catch (err) {
      setLoadingId(null);
      setPreviewError(err?.message || 'Voice preview failed.');
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    stopPreview();
    warmCharacter(selectedChar);
    const cleanedName = (name || '').trim();
    onComplete?.({ explorerName: cleanedName, voiceCharacter: selectedChar });
  };

  const activePreset = getVoiceCharacterPreset(selectedChar);

  return (
    <div className="app-shell setup-shell">
      <header className="masthead">
        <div className="brand">
          <Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" />
          <span translate="no">AstroSage<span className="brand-period">.</span></span>
        </div>
        <p className="brand-description">Personal<br />setup.</p>
        <div className="header-controls">
          {allowBack && onBack && (
            <button type="button" className="theme-button" onClick={() => { stopPreview(); onBack(); }}>
              <span>Back to Planetarium</span>
            </button>
          )}
          <button
            type="button"
            className="theme-button"
            onClick={onToggleTheme}
            aria-label={night ? 'Switch to day view' : 'Switch to night view'}
          >
            {night ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
            <span>{night ? 'Day view' : 'Night view'}</span>
          </button>
        </div>
      </header>

      <main id="main-content" className="setup-main">
        <form className="setup-grid" onSubmit={handleSubmit}>
          <section className="setup-identity-col" aria-labelledby="setup-heading">
            <span className="setup-step-tag">01 · Explorer Identity</span>
            <h1 id="setup-heading">Choose your guide.<br /><span>Start exploring.</span></h1>
            <p className="setup-lead">
              Pick the voice guide for your planetarium session, and optionally add a display name for Trivia leaderboards and certificates.
            </p>

            <div className="setup-field-block">
              <label htmlFor="setup-explorer-name" className="setup-field-label">
                <User size={13} aria-hidden="true" />
                <span>Explorer Name (Optional)</span>
              </label>
              <div className="setup-name-row">
                <input
                  id="setup-explorer-name"
                  name="explorerName"
                  data-testid="setup-name-input"
                  type="text"
                  className="setup-name-input"
                  placeholder="Optional name for Trivia & certificates..."
                  aria-describedby="setup-name-help"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  maxLength={24}
                  autoFocus
                />
                <VoiceNameButton
                  onVoiceName={(spoken) => setName(spoken)}
                  title="Speak your name"
                />
              </div>
              <p id="setup-name-help" className="setup-field-hint">
                Used only for Trivia scores and archival certificates—never spoken aloud in conversation.
              </p>
            </div>

            <div className="setup-summary-strip" role="status">
              <span className="setup-summary-label">Selected Companion</span>
              <strong>{activePreset.name}</strong>
              <span className="setup-summary-badge">{activePreset.badge}</span>
            </div>

            <div className="setup-actions-row">
              <button
                type="submit"
                className="swiss-btn-primary setup-enter-btn"
                data-testid="setup-enter-btn"
              >
                <span>Enter Planetarium</span>
                <ArrowRight size={16} aria-hidden="true" />
              </button>
            </div>
            {previewError && <p className="setup-preview-error" role="alert">{previewError}</p>}
          </section>

          <section className="setup-voices-col" aria-labelledby="voice-design-heading">
            <div className="setup-voices-head">
              <span className="setup-step-tag" id="voice-design-heading">02 · Guide Voices</span>
              <span className="setup-voices-hint">Click to select · Audition sample</span>
            </div>
            <div className="setup-voice-list" role="radiogroup" aria-labelledby="voice-design-heading">
              {VOICE_CHARACTER_PRESETS.map((preset) => {
                const isSelected = selectedChar === preset.id;
                const isPlaying = previewingId === preset.id;
                const isLoading = loadingId === preset.id;
                return (
                  <div
                    key={preset.id}
                    role="radio"
                    tabIndex={0}
                    aria-checked={isSelected}
                    data-testid={`setup-voice-${preset.id}`}
                    className={`setup-voice-card ${isSelected ? 'is-selected' : ''}`}
                    onClick={() => handleSelectCharacter(preset.id)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        handleSelectCharacter(preset.id);
                      }
                    }}
                  >
                    <div className="setup-voice-top">
                      <div className="setup-voice-title-wrap">
                        <span className="setup-voice-check" aria-hidden="true">
                          {isSelected ? <Check size={13} /> : <Sparkles size={13} />}
                        </span>
                        <div>
                          <h2>{preset.name}</h2>
                          <span className="setup-voice-badge">{preset.badge}</span>
                        </div>
                      </div>
                      <button
                        type="button"
                        className={`setup-preview-btn ${isPlaying ? 'is-playing' : ''}`}
                        data-testid={`setup-preview-${preset.id}`}
                        onClick={(e) => handlePreview(e, preset.id)}
                        aria-label={isPlaying ? `Stop ${preset.name} preview` : `Hear ${preset.name} voice preview`}
                      >
                        {isPlaying ? <Square size={12} aria-hidden="true" /> : <Volume2 size={13} aria-hidden="true" />}
                        <span>{isLoading ? 'Loading…' : isPlaying ? 'Stop' : 'Hear Voice'}</span>
                      </button>
                    </div>
                    <p className="setup-voice-desc">{preset.description}</p>
                    <p className="setup-voice-quote">“{preset.sampleQuote}”</p>
                  </div>
                );
              })}
            </div>
          </section>
        </form>
      </main>

      <footer className="page-footer">
        <span className="footer-brand"><Orbit size={14} aria-hidden="true" />AstroSage</span>
        <span>CU Boulder &amp; Fiske Planetarium</span>
      </footer>
    </div>
  );
}
