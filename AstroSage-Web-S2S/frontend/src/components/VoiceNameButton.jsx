import React from 'react';
import { Mic } from 'lucide-react';
import { useVoiceInput } from '../hooks/useVoiceInput';

export default function VoiceNameButton({ onVoiceName, className = '', title = 'Speak your name' }) {
  const { isListening, isSupported, errorNotice, clearError, stop, toggle } = useVoiceInput({
    onTranscript: (name) => {
      if (name && onVoiceName) {
        onVoiceName(name);
      }
    }
  });

  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      if (isListening) stop();
      if (errorNotice) clearError();
    }
  };

  return (
    <div className="voice-input-wrapper" onKeyDown={handleKeyDown}>
      <button
        type="button"
        onClick={toggle}
        className={`voice-name-btn ${isListening ? 'listening' : ''} ${!isSupported ? 'is-unsupported' : ''} ${className}`.trim()}
        title={isListening ? 'Listening… click to stop' : title}
        aria-label={isListening ? 'Listening for speech, click to stop' : title}
        aria-pressed={isListening}
      >
        <Mic size={16} className={isListening ? 'voice-pulse-icon' : ''} aria-hidden="true" />
      </button>

      {isListening && (
        <span className="voice-status-pill" role="status">
          Listening…
        </span>
      )}

      {errorNotice && (
        <span className="voice-error-tooltip" role="alert" onClick={clearError}>
          {errorNotice}
        </span>
      )}
    </div>
  );
}
