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
  const errorTimerRef = useRef(null);
  const onTranscriptRef = useRef(onTranscript);
  const onErrorRef = useRef(onError);

  onTranscriptRef.current = onTranscript;
  onErrorRef.current = onError;

  const setTimedError = useCallback((msg) => {
    clearTimeout(errorTimerRef.current);
    setErrorNotice(msg);
    if (msg) {
      errorTimerRef.current = setTimeout(() => {
        setErrorNotice(null);
      }, 4500);
    }
  }, []);

  const clearError = useCallback(() => {
    clearTimeout(errorTimerRef.current);
    setErrorNotice(null);
  }, []);

  useEffect(() => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    setIsSupported(Boolean(SpeechRecognition));
    return () => {
      clearTimeout(errorTimerRef.current);
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {}
        recognitionRef.current = null;
      }
    };
  }, []);

  const formatName = (rawText) => {
    if (!rawText) return '';
    // Strip leading/trailing punctuation and normalize spacing
    const cleaned = rawText
      .trim()
      .replace(/^[,./#!$%^&*;:{}=\-_`~()\s]+|[,./#!$%^&*;:{}=\-_`~()\s]+$/g, '')
      .replace(/\s+/g, ' ');
    if (!cleaned) return '';
    // Capitalize words cleanly and match the 24-character callsign limit
    return cleaned.replace(/\b\w/g, (char) => char.toUpperCase()).slice(0, 24).trimEnd();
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
    clearError();
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      const msg = 'Voice input unavailable in this browser — type name instead.';
      setTimedError(msg);
      onErrorRef.current?.(msg);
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
        clearError();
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
          if (formatted) {
            setTranscript(formatted);
            onTranscriptRef.current?.(formatted);
          }
        }
      };

      recognition.onerror = (event) => {
        if (event.error === 'aborted') {
          setIsListening(false);
          return;
        }
        let msg = 'Voice input failed — type name instead.';
        if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
          msg = 'Mic permission denied — allow access or type.';
        } else if (event.error === 'no-speech') {
          msg = 'No speech heard — try again.';
        } else if (event.error === 'audio-capture') {
          msg = 'No microphone detected — type name instead.';
        } else if (event.error === 'network') {
          msg = 'Speech service offline — type name instead.';
        }
        setTimedError(msg);
        setIsListening(false);
        onErrorRef.current?.(msg);
      };

      recognition.onend = () => {
        setIsListening(false);
        recognitionRef.current = null;
      };

      recognitionRef.current = recognition;
      recognition.start();
    } catch (err) {
      const msg = 'Could not start voice input — type name instead.';
      setTimedError(msg);
      setIsListening(false);
      onErrorRef.current?.(msg);
    }
  }, [clearError, setTimedError, stop]);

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
    clearError,
    start,
    stop,
    toggle
  };
}
