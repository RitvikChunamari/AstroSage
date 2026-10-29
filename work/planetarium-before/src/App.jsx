import React, { useState, useEffect, useRef } from 'react';
import ObservatoryViewport from './components/ObservatoryViewport';
import ConversationBox from './components/ConversationBox';
import AcousticDock from './components/AcousticDock';
import { Moon, Sun, Orbit } from 'lucide-react';

export default function App() {
  const [isActive, setIsActive] = useState(false);
  const [appState, setAppState] = useState('IDLE');
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [activeVisual, setActiveVisual] = useState(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState('');
  const [clearedMessages, setClearedMessages] = useState(null);
  const [nightMode, setNightMode] = useState(() => { try { return localStorage.getItem('astrosage-theme') === 'night'; } catch { return false; } });
  const reconnectRef = useRef(null);
  const disposedRef = useRef(false);
  useEffect(() => {
    document.documentElement.dataset.theme = nightMode ? 'night' : 'day';
    try { localStorage.setItem('astrosage-theme', nightMode ? 'night' : 'day'); } catch {}
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', nightMode ? '#191e1c' : '#f2f1ed');
  }, [nightMode]);
  const [textInput, setTextInput] = useState("");

  const wsRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);

  const audioBufferRef = useRef([]);
  const preSpeechBufferRef = useRef([]);
  const isSpeakingRef = useRef(false);
  const silenceStartRef = useRef(null);
  const stateRef = useRef(appState);

  const SILENCE_THRESHOLD = 0.008;
  const SILENCE_DURATION_MS = 1500;
  const PRE_SPEECH_FRAMES = 5;

  const audioTurnIdRef = useRef(0);
  const audioQueueRef = useRef([]);
  const isPlayingAudioRef = useRef(false);
  const currentAudioRef = useRef(null);

  useEffect(() => {
    stateRef.current = appState;
  }, [appState]);

  const playNextAudio = () => {
    while (audioQueueRef.current.length > 0) {
      const item = audioQueueRef.current.shift();
      if (item && item.turnId === audioTurnIdRef.current) {
        isPlayingAudioRef.current = true;
        const audioUrl = URL.createObjectURL(item.blob);
        const audio = new Audio(audioUrl);
        currentAudioRef.current = audio;

        audio.onplaying = () => console.info("[Speech playback] playing", { duration: audio.duration });
        audio.onended = () => {
          console.info("[Speech playback] ended", { duration: audio.duration });
          URL.revokeObjectURL(audioUrl);
          currentAudioRef.current = null;
          playNextAudio();
        };
        audio.onerror = () => {
          console.error("[Speech playback] failed", audio.error);
          URL.revokeObjectURL(audioUrl);
          currentAudioRef.current = null;
          playNextAudio();
        };
        audio.play().catch(err => {
          console.error("Audio playback error:", err);
          URL.revokeObjectURL(audioUrl);
          currentAudioRef.current = null;
          playNextAudio();
        });
        return;
      }
    }

    isPlayingAudioRef.current = false;
    currentAudioRef.current = null;
    if (stateRef.current === 'SPEAKING_TAIL' || stateRef.current === 'SPEAKING') {
      setAppState('LISTENING');
    }
  };

  const bargeIn = () => {
    console.log("[Barge-in] Stopping all playback immediately.");
    audioTurnIdRef.current += 1; // Invalidate all pending chunks
    if (currentAudioRef.current) {
      try {
        currentAudioRef.current.onended = null;
        currentAudioRef.current.onerror = null;
        currentAudioRef.current.onplaying = null;
        currentAudioRef.current.pause();
        currentAudioRef.current.src = "";
      } catch (e) {}
      currentAudioRef.current = null;
    }
    audioQueueRef.current = [];
    isPlayingAudioRef.current = false;
    setIsStreaming(false);
    setAppState('IDLE');

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "interrupt" }));
    }
  };

  const sendTextQuery = (text) => {
    if (!text || !text.trim()) return;
    if (wsRef.current?.readyState !== WebSocket.OPEN) { setError('Connection lost. Your question is saved above; try again once reconnected.'); return; }
    setError('');
    setClearedMessages(null);
    bargeIn();
    setAppState('PROCESSING');
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "user_text", text: text.trim() }));
    }
  };

  const connectWebSocket = () => {
    const isLocalVite = window.location.port === '5173';
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = isLocalVite 
      ? 'ws://localhost:8000/ws' 
      : `${protocol}//${window.location.host}/ws`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => { setConnected(true); setError(''); console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`); };

    ws.onmessage = async (event) => {
      if (typeof event.data === 'string') {
        const data = JSON.parse(event.data);
        if (data.type === 'transcript') {
          setMessages(prev => [...prev, { role: data.role, text: data.text }]);
        } else if (data.type === 'media_hud') {
          // Hero Visual Telemetry from NASA / Observatories
          console.log("[Visual Received]", data.visual);
          setActiveVisual(data.visual);
        } else if (data.type === 'transcript_start') {
          audioTurnIdRef.current += 1;
          audioQueueRef.current = [];
          setIsStreaming(true);
          setStreamingText("");
          setAppState('SPEAKING');
        } else if (data.type === 'transcript_chunk') {
          setStreamingText(prev => prev + data.text);
        } else if (data.type === 'transcript_end') {
          setIsStreaming(false);
        } else if (data.type === 'interrupted') {
          audioTurnIdRef.current += 1;
          if (currentAudioRef.current) {
            try {
              currentAudioRef.current.onended = null;
        currentAudioRef.current.onerror = null;
        currentAudioRef.current.onplaying = null;
        currentAudioRef.current.pause();
              currentAudioRef.current.src = "";
            } catch (e) {}
            currentAudioRef.current = null;
          }
          audioQueueRef.current = [];
          isPlayingAudioRef.current = false;
          setIsStreaming(false);
          setAppState('LISTENING');
        } else if (data.type === 'audio_done') {
          if (isPlayingAudioRef.current) {
            setAppState('SPEAKING_TAIL');
          } else {
            setAppState('LISTENING');
          }
        } else if (data.type === 'error') {
          console.error(data.message);
          setError(data.message || 'Something went wrong. Please try again.');
          setAppState('LISTENING');
        }
      } else {
        // Binary WAV chunk received
        // Drop chunk if user is currently speaking or recording
        if (isSpeakingRef.current || stateRef.current === 'RECORDING') {
          console.log("[Barge-in] Discarded incoming audio chunk during active speech.");
          return;
        }
        setAppState('SPEAKING');
        const blob = event.data;
        audioQueueRef.current.push({ blob, turnId: audioTurnIdRef.current });

        if (!isPlayingAudioRef.current) {
          playNextAudio();
        }
      }
    };

    ws.onerror = (err) => console.error('[WebSocket] Error:', err);
    ws.onclose = () => {
      console.log('[WebSocket] Connection closed. Retrying in 2s...');
      setConnected(false);
      setAppState('IDLE');
      if (!disposedRef.current) reconnectRef.current = setTimeout(connectWebSocket, 2000);
    };
  };

  useEffect(() => {
    disposedRef.current = false;
    connectWebSocket();
    return () => {
      disposedRef.current = true;
      clearTimeout(reconnectRef.current);
      if (wsRef.current) { wsRef.current.onclose = null; wsRef.current.close(); }
    };
  }, []);

  useEffect(() => {
    if (!isStreaming && streamingText !== "") {
      setMessages(prev => [...prev, { role: 'assistant', text: streamingText }]);
      setStreamingText("");
    }
  }, [isStreaming]);

  const sendAudioToBackend = () => {
    setAppState('PROCESSING');

    const totalLength = audioBufferRef.current.reduce((acc, val) => acc + val.length, 0);
    if (totalLength < 16000 * 0.5) {
      setAppState('LISTENING');
      return;
    }

    const combined = new Float32Array(totalLength);
    let offset = 0;
    for (const arr of audioBufferRef.current) {
      combined.set(arr, offset);
      offset += arr.length;
    }

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(combined.buffer);
    }
  };

  const toggleAssistant = async () => {
    if (isActive) {
      setIsActive(false);
      setAppState('IDLE');
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach(track => track.stop());
      }
      if (processorRef.current) processorRef.current.disconnect();
      if (audioContextRef.current) audioContextRef.current.close();
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          noiseSuppression: true,
          echoCancellation: true,
          autoGainControl: true
        }
      });
      mediaStreamRef.current = stream;

      const audioContext = new window.AudioContext({ sampleRate: 16000 });
      audioContextRef.current = audioContext;

      const source = audioContext.createMediaStreamSource(stream);
      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (stateRef.current === 'IDLE' || stateRef.current === 'PROCESSING') {
          return;
        }

        const channelData = e.inputBuffer.getChannelData(0);
        const bufferCopy = new Float32Array(channelData);

        let sum = 0;
        for (let i = 0; i < channelData.length; i++) {
          sum += channelData[i] * channelData[i];
        }
        const rms = Math.sqrt(sum / channelData.length);

        if (rms > SILENCE_THRESHOLD) {
          if (!isSpeakingRef.current) {
            if (stateRef.current === 'SPEAKING' || stateRef.current === 'SPEAKING_TAIL') {
              bargeIn();
            }
            isSpeakingRef.current = true;
            setAppState('RECORDING');
            audioBufferRef.current = [...preSpeechBufferRef.current];
          }
          silenceStartRef.current = null;
        } else {
          if (isSpeakingRef.current) {
            if (!silenceStartRef.current) {
              silenceStartRef.current = Date.now();
            } else if (Date.now() - silenceStartRef.current > SILENCE_DURATION_MS) {
              isSpeakingRef.current = false;
              silenceStartRef.current = null;
              sendAudioToBackend();
              return;
            }
          }
        }

        if (isSpeakingRef.current) {
          audioBufferRef.current.push(bufferCopy);
        } else {
          preSpeechBufferRef.current.push(bufferCopy);
          if (preSpeechBufferRef.current.length > PRE_SPEECH_FRAMES) {
            preSpeechBufferRef.current.shift();
          }
        }
      };

      source.connect(processor);
      processor.connect(audioContext.destination);

      setIsActive(true);
      setAppState('LISTENING');
    } catch (err) {
      console.error('Microphone initialization error:', err);
      setError('Microphone unavailable. Allow microphone access in your browser settings, or type your question.');
    }
  };

  const clearConversation = () => { setClearedMessages(messages); setMessages([]); setStreamingText(''); };
  const undoClear = () => { setMessages(clearedMessages || []); setClearedMessages(null); };

  return (
    <div className="app-shell">
      <a className="skip-link" href="#cosmic-question">Skip to your question</a>
      <header className="masthead">
        <div className="brand"><Orbit className="brand-mark" size={40} strokeWidth={1.6} aria-hidden="true" /><span translate="no">AstroSage<span className="brand-period">.</span></span></div>
        <p className="brand-description">A conversation<br />with the cosmos.</p>
        <div className="header-controls">
          <span className={`connection-state ${connected ? 'is-connected' : ''}`} role="status"><span className="status-dot" />{connected ? 'Connected' : 'Reconnecting…'}</span>
          <button className="theme-button" onClick={() => setNightMode(v => !v)} aria-label={nightMode ? 'Switch to day view' : 'Switch to night view'} aria-pressed={nightMode}>{nightMode ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}<span>{nightMode ? 'Day view' : 'Night view'}</span></button>
        </div>
      </header>
      <main id="main-content">
        <div className="section-intro"><h1>The universe, in perspective.</h1><span>Look closer. Ask further.</span></div>
        <div className="workspace">
          <ObservatoryViewport visual={activeVisual} appState={appState} streamingText={streamingText} onExplore={sendTextQuery} connected={connected} />
          <ConversationBox messages={messages} streamingText={streamingText} isStreaming={isStreaming} appState={appState} onClear={clearConversation} onUndo={undoClear} canUndo={!!clearedMessages} onSendText={sendTextQuery} connected={connected}>
            <AcousticDock isActive={isActive} appState={appState} onToggle={toggleAssistant} onInterrupt={bargeIn} stream={mediaStreamRef.current} textInput={textInput} setTextInput={setTextInput} onSendText={sendTextQuery} connected={connected} error={error} />
          </ConversationBox>
        </div>
      </main>
      <footer className="page-footer"><span>Astronomy, through dialogue.</span><span>{isActive ? 'Microphone on' : 'Microphone off'}<span className="footer-divider">/</span>Text & voice</span></footer>
    </div>
  );
}
