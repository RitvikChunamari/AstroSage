import React from 'react';
import { Mic, MicOff } from 'lucide-react';
import { useVoiceInput } from '../hooks/useVoiceInput';

export default function VoiceNameButton({ onVoiceName, className = '', title = 'Speak your name' }) {
  const { isListening, isSupported, errorNotice, toggle } = useVoiceInput({
    onTranscript: (name) => {
      if (name && onVoiceName) {
        onVoiceName(name);
      }
    }
  });

  return (
    <div className="voice-input-wrapper" style={{ position: 'relative', display: 'inline-flex', alignItems: 'center' }}>
      <button
        type="button"
        onClick={toggle}
        className={`voice-name-btn ${isListening ? 'listening' : ''} ${className}`}
        title={isListening ? 'Listening… click to stop' : title}
        aria-label={isListening ? 'Listening for speech, click to stop' : title}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          background: isListening ? 'var(--accent)' : 'transparent',
          color: isListening ? 'var(--paper)' : 'var(--text-muted)',
          border: isListening ? '1px solid var(--accent)' : '1px solid var(--line)',
          borderRadius: 0,
          cursor: 'pointer',
          padding: '6px',
          width: '34px',
          height: '34px',
          transition: 'all 0.15s ease',
          flexShrink: 0
        }}
      >
        {isListening ? (
          <Mic size={16} className="voice-pulse-icon" style={{ animation: 'voicePulse 1.2s infinite' }} />
        ) : (
          <Mic size={16} />
        )}
      </button>

      {isListening && (
        <span 
          className="voice-status-pill"
          style={{
            position: 'absolute',
            bottom: '-24px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: 'var(--accent)',
            color: 'var(--paper)',
            fontSize: '10px',
            fontWeight: 700,
            letterSpacing: '0.06em',
            padding: '2px 6px',
            whiteSpace: 'nowrap',
            zIndex: 10,
            textTransform: 'uppercase'
          }}
        >
          Listening…
        </span>
      )}

      {errorNotice && (
        <span 
          className="voice-error-tooltip"
          style={{
            position: 'absolute',
            bottom: '-28px',
            left: '50%',
            transform: 'translateX(-50%)',
            background: '#ff5252',
            color: '#ffffff',
            fontSize: '10px',
            padding: '2px 6px',
            whiteSpace: 'nowrap',
            zIndex: 10
          }}
        >
          {errorNotice}
        </span>
      )}
    </div>
  );
}
