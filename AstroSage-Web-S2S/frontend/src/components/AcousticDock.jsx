import React, { useRef, useEffect, useId, useState } from 'react';
import { Mic, MicOff, Send, Square, SlidersHorizontal } from 'lucide-react';
import { getVoiceCharacterPreset, VOICE_CHARACTER_PRESETS } from '../audio/voiceCharacters';

export default function AcousticDock({ 
  voiceMode, onVoiceMode, onManualRecord, onCommitTurn, voiceNotice, onSpeechSetup,
  isActive, 
  appState, 
  onToggle, 
  onInterrupt,
  stream, 
  audioContext,
  textInput,
  setTextInput,
  onSendText,
  connected,
  error,
  voiceCharacter = null,
  onSelectVoiceCharacter = null,
  inputId = 'cosmic-question',
  inputLabel = 'Ask a question',
  placeholder = 'Ask about the universe…',
  voiceModeId = 'voice-mode',
  extraBusy = false,
  variant = 'default',
}) {
  const canvasRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const animFrameRef = useRef(null);
  const appStateRef = useRef(appState);
  const triggerRef = useRef(null);
  const popoverRef = useRef(null);
  const popoverId = useId();
  const voiceSelectId = useId();
  const [optionsOpen, setOptionsOpen] = useState(false);

  const supportsPopover =
    typeof HTMLElement !== 'undefined' &&
    Object.hasOwn(HTMLElement.prototype, 'popover');

  useEffect(() => {
    appStateRef.current = appState;
  }, [appState]);

  const positionPopover = () => {
    const node = popoverRef.current;
    const trigger = triggerRef.current;
    if (!node || !trigger || typeof window === 'undefined') return;
    const tRect = trigger.getBoundingClientRect();
    const pRect = node.getBoundingClientRect();
    const width = pRect.width || 272;
    const height = pRect.height || 200;
    const gap = 8;
    const aboveTop = tRect.top - height - gap;
    const top = aboveTop >= 8 ? aboveTop : Math.min(window.innerHeight - height - 8, tRect.bottom + gap);
    const left = Math.max(8, Math.min(tRect.right - width, window.innerWidth - width - 8));
    node.style.top = `${Math.round(top)}px`;
    node.style.left = `${Math.round(left)}px`;
  };

  useEffect(() => {
    const node = popoverRef.current;
    if (!node) return undefined;
    if (supportsPopover) {
      node.setAttribute('popover', 'auto');
      const onTogglePopover = (event) => {
        const isOpen = event.newState === 'open';
        setOptionsOpen(isOpen);
        if (isOpen) requestAnimationFrame(positionPopover);
      };
      node.addEventListener('toggle', onTogglePopover);
      return () => node.removeEventListener('toggle', onTogglePopover);
    }
    if (!optionsOpen) return undefined;
    requestAnimationFrame(positionPopover);
    const onPointerDown = (event) => {
      if (node.contains(event.target) || triggerRef.current?.contains(event.target)) return;
      setOptionsOpen(false);
    };
    const onKeyDown = (event) => {
      if (event.key === 'Escape') {
        setOptionsOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [optionsOpen, supportsPopover]);

  useEffect(() => {
    if (!isActive || !stream) {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
      const canvas = canvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
      return;
    }

    let createdOwnCtx = false;
    let source = null;
    let analyser = null;
    try {
      const audioCtx = audioContext || new (window.AudioContext || window.webkitAudioContext)();
      createdOwnCtx = !audioContext;
      audioContextRef.current = createdOwnCtx ? audioCtx : null;
      analyser = audioCtx.createAnalyser();
      analyserRef.current = analyser;
      analyser.fftSize = 64;

      source = audioCtx.createMediaStreamSource(stream);
      source.connect(analyser);

      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');

      const draw = () => {
        animFrameRef.current = requestAnimationFrame(draw);
        analyser.getByteFrequencyData(dataArray);

        ctx.clearRect(0, 0, canvas.width, canvas.height);

        const width = canvas.width;
        const height = canvas.height;
        const barWidth = (width / bufferLength) * 1.5;
        let x = 0;

        for (let i = 0; i < bufferLength; i++) {
          const barHeight = (dataArray[i] / 255) * height * 0.85;

          let fillColor = '#e5b77b';
          const currentState = appStateRef.current;
          if (currentState === 'RECORDING') {
            fillColor = '#e5b77b';
          } else if (currentState === 'SPEAKING' || currentState === 'SPEAKING_TAIL') {
            fillColor = '#9abaae';
          }

          ctx.fillStyle = fillColor;
          ctx.beginPath();
          ctx.roundRect(x, height - Math.max(barHeight, 2), barWidth - 1, Math.max(barHeight, 2), 1.5);
          ctx.fill();

          x += barWidth;
        }
      };

      draw();
    } catch (err) {
      console.error("Dock waveform error:", err);
    }

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
      try { source?.disconnect(); } catch {}
      try { analyser?.disconnect(); } catch {}
      if (createdOwnCtx && audioContextRef.current) {
        audioContextRef.current.close().catch(() => {});
        audioContextRef.current = null;
      }
    };
  }, [isActive, stream, audioContext]);

  const busy = ['SPEAKING', 'SPEAKING_TAIL', 'PROCESSING'].includes(appState) || Boolean(extraBusy);
  const activePreset = voiceCharacter ? getVoiceCharacterPreset(voiceCharacter) : null;

  const toggleOptions = () => {
    const node = popoverRef.current;
    if (supportsPopover && node?.togglePopover) {
      node.togglePopover();
    } else {
      setOptionsOpen((prev) => !prev);
    }
  };

  return (
    <div className={`composer${variant && variant !== 'default' ? ` composer-${variant}` : ''}`}>
      {error && <p className="inline-error" role="alert">{error}</p>}
      <form onSubmit={e => { e.preventDefault(); if (textInput.trim() && connected) { onSendText(textInput); setTextInput(''); } }}>
        <label htmlFor={inputId} className="sr-only">{inputLabel}</label>
        <div className="input-row">
          <input id={inputId} name="question" autoComplete="off" type="text" value={textInput} onChange={e => setTextInput(e.target.value)} placeholder={placeholder} />
          <button className="send-button" type="submit" disabled={!textInput.trim() || !connected} aria-label="Send question"><Send size={19} aria-hidden="true" /></button>
        </div>
      </form>
      {voiceNotice && <p className="input-hint">{voiceNotice}</p>}
      <div className="composer-controls">
        <button type="button" onClick={onToggle} disabled={!connected && !isActive} className={`voice-button ${isActive ? 'voice-active' : ''}`} aria-pressed={isActive}>
          {isActive ? <MicOff size={16} aria-hidden="true" /> : <Mic size={16} aria-hidden="true" />}<span>{isActive ? 'Turn off mic' : 'Use your voice'}</span>
        </button>
        {isActive && voiceMode === 'manual' && <button type="button" className="voice-button" disabled={busy} onClick={onManualRecord}>{appState === 'RECORDING' ? 'Send recording' : 'Start recording'}</button>}
        {isActive && voiceMode !== 'manual' && appState === 'RECORDING' && onCommitTurn && (
          <button type="button" className="voice-button" onClick={onCommitTurn}>
            <Send size={13} aria-hidden="true" /><span>Send now</span>
          </button>
        )}
        {isActive && <canvas ref={canvasRef} width={96} height={20} className="voice-waveform" aria-hidden="true" />}
        {busy && <button type="button" onClick={onInterrupt} className="stop-button"><Square size={12} fill="currentColor" aria-hidden="true" />Stop</button>}
        <div className="audio-options-anchor">
          <button
            ref={triggerRef}
            type="button"
            className={`audio-options-btn ${optionsOpen ? 'is-open' : ''}`}
            data-testid="voice-audio-options-btn"
            aria-haspopup="dialog"
            aria-expanded={optionsOpen}
            aria-controls={popoverId}
            onClick={toggleOptions}
          >
            <SlidersHorizontal size={14} aria-hidden="true" />
            <span>{activePreset ? `Voice · ${activePreset.name}` : 'Audio'}</span>
          </button>
          <div
            ref={popoverRef}
            id={popoverId}
            className="audio-options-popover"
            data-open={optionsOpen ? 'true' : 'false'}
            aria-label="Voice and audio settings"
          >
            {onSelectVoiceCharacter && (
              <div className="audio-options-field">
                <label htmlFor={voiceSelectId}>Guide voice</label>
                <select
                  id={voiceSelectId}
                  data-testid="voice-character-select"
                  value={voiceCharacter || 'experienced_astrophysicist'}
                  onChange={(e) => onSelectVoiceCharacter(e.target.value)}
                >
                  {VOICE_CHARACTER_PRESETS.map((preset) => (
                    <option key={preset.id} value={preset.id}>
                      {preset.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div className="audio-options-field">
              <label htmlFor={voiceModeId}>Recording</label>
              <select id={voiceModeId} value={voiceMode} disabled={isActive} onChange={e => onVoiceMode(e.target.value)}>
                <option value="patient">Patient pauses (recommended)</option>
                <option value="automatic">Quick pauses</option>
                <option value="manual">Choose when to send</option>
              </select>
            </div>
            {onSpeechSetup && (
              <div className="audio-options-footer">
                <button
                  type="button"
                  className="text-button"
                  disabled={isActive || busy}
                  onClick={() => {
                    if (supportsPopover && popoverRef.current?.hidePopover) popoverRef.current.hidePopover();
                    else setOptionsOpen(false);
                    onSpeechSetup();
                  }}
                >
                  Personal speech samples…
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
