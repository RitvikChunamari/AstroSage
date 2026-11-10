import { useState, useRef, useCallback, useEffect } from 'react';

/**
 * Custom hook for instantaneous voice transcription (e.g. for player names / callsigns).
 * Uses browser Web Speech API (SpeechRecognition / webkitSpeechRecognition).
 */
export function useVoiceInput({ onTranscript, onError } = {}) {
  const [isListening, setIsListening] = useState(false);
  const [isSupported, setIsSupported] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [errorNotice, setErrorNotice] = useState(null);
  const recognitionRef = useRef(null);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    setIsSupported(Boolean(SpeechRecognition));
  }, []);

  const formatName = (rawText) => {
    if (!rawText) return '';
    // Strip trailing punctuation like full stops, commas
    let cleaned = rawText.trim().replace(/[.,/#!$%^&*;:{}=\-_`~()]+$/, '').trim();
    // Capitalize words cleanly
    return cleaned.replace(/\b\w/g, (char) => char.toUpperCase());
  };

  const stop = useCallback(() => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
    setIsListening(false);
  }, []);

  const start = useCallback(() => {
    setErrorNotice(null);
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      const msg = 'Voice recognition is not supported in this browser. Please type your name.';
      setErrorNotice(msg);
      onError?.(msg);
      return;
    }

    if (recognitionRef.current) {
      stop();
    }

    try {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = true;
      recognition.lang = 'en-US';

      recognition.onstart = () => {
        setIsListening(true);
        setErrorNotice(null);
      };

      recognition.onresult = (event) => {
        let finalStr = '';
        let interimStr = '';
        for (let i = event.resultIndex; i < event.results.length; ++i) {
          if (event.results[i].isFinal) {
            finalStr += event.results[i][0].transcript;
          } else {
            interimStr += event.results[i][0].transcript;
          }
        }
        const text = finalStr || interimStr;
        if (text) {
          const formatted = formatName(text);
          setTranscript(formatted);
          onTranscript?.(formatted);
        }
      };

      recognition.onerror = (event) => {
        let msg = 'Voice recognition encountered an error.';
        if (event.error === 'not-allowed') {
          msg = 'Microphone access was denied. Please allow microphone permissions.';
        } else if (event.error === 'no-speech') {
          msg = 'No speech detected. Please try speaking again.';
        }
        setErrorNotice(msg);
        setIsListening(false);
        onError?.(msg);
      };

      recognition.onend = () => {
        setIsListening(false);
        recognitionRef.current = null;
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      const msg = 'Could not start voice recognition.';
      setErrorNotice(msg);
      setIsListening(false);
      onError?.(msg);
    }
  }, [onTranscript, onError, stop]);

  const toggle = useCallback(() => {
    if (isListening) {
      stop();
    } else {
      start();
    }
  }, [isListening, start, stop]);

  return {
    isListening,
    isSupported,
    transcript,
    errorNotice,
    start,
    stop,
    toggle
  };
}
