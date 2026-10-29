import React, { useRef, useEffect } from 'react';
import { Mic, MicOff, Send, Square } from 'lucide-react';

export default function AcousticDock({ 
  voiceMode, onVoiceMode, onManualRecord, voiceNotice, onSpeechSetup,
  isActive, 
  appState, 
  onToggle, 
  onInterrupt,
  stream, 
  textInput,
  setTextInput,
  onSendText,
  connected,
  error
}) {
  const canvasRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const animFrameRef = useRef(null);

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

    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      audioContextRef.current = audioCtx;
      const analyser = audioCtx.createAnalyser();
      analyserRef.current = analyser;
      analyser.fftSize = 64;

      const source = audioCtx.createMediaStreamSource(stream);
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
          if (appState === 'RECORDING') {
            fillColor = '#e5b77b';
          } else if (appState === 'SPEAKING' || appState === 'SPEAKING_TAIL') {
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
      if (audioContextRef.current) audioContextRef.current.close();
    };
  }, [isActive, stream, appState]);

  const busy = ['SPEAKING', 'SPEAKING_TAIL', 'PROCESSING'].includes(appState);
  return (
    <div className="composer">
      {error && <p className="inline-error" role="alert">{error}</p>}
      <form onSubmit={e => { e.preventDefault(); if (textInput.trim() && connected) { onSendText(textInput); setTextInput(''); } }}>
        <label htmlFor="cosmic-question">Ask a question</label>
        <div className="input-row">
          <input id="cosmic-question" name="question" autoComplete="off" type="text" value={textInput} onChange={e => setTextInput(e.target.value)} placeholder="Ask about the universe…" />
          <button className="send-button" type="submit" disabled={!textInput.trim() || !connected} aria-label="Send question"><Send size={19} aria-hidden="true" /></button>
        </div>
      </form>
      <div className="voice-options">
        <label htmlFor="voice-mode">Recording</label>
        <select id="voice-mode" value={voiceMode} disabled={isActive} onChange={e => onVoiceMode(e.target.value)}>
          <option value="automatic">Automatic</option>
          <option value="patient">Allow longer pauses</option>
          <option value="manual">Choose when to send</option>
        </select>
        <button type="button" className="text-button" disabled={isActive || busy} onClick={onSpeechSetup}>Speech setup</button>
      </div>
      {voiceNotice && <p className="input-hint" role="status">{voiceNotice}</p>}
      <div className="composer-controls">
        <button type="button" onClick={onToggle} disabled={!connected && !isActive} className={`voice-button ${isActive ? 'voice-active' : ''}`} aria-pressed={isActive}>
          {isActive ? <MicOff size={16} aria-hidden="true" /> : <Mic size={16} aria-hidden="true" />}<span>{isActive ? 'Turn off mic' : 'Use your voice'}</span>
        </button>
        {isActive && voiceMode === 'manual' && <button type="button" className="voice-button" disabled={busy} onClick={onManualRecord}>{appState === 'RECORDING' ? 'Send recording' : 'Start recording'}</button>}
        {isActive && <canvas ref={canvasRef} width={96} height={20} className="voice-waveform" aria-hidden="true" />}
        {busy ? <button type="button" onClick={onInterrupt} className="stop-button"><Square size={12} fill="currentColor" aria-hidden="true" />Stop</button> : <span className="input-hint">{isActive ? 'Microphone on' : 'Text or voice, your choice'}</span>}
      </div>
    </div>
  );
}
