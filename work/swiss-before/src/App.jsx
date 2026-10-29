import React, { useState, useEffect, useRef } from 'react';
import ObservatoryViewport from './components/ObservatoryViewport';
import ConversationBox from './components/ConversationBox';
import AcousticDock from './components/AcousticDock';

export default function App() {
  const [isActive, setIsActive] = useState(false);
  const [appState, setAppState] = useState('IDLE');
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [activeVisual, setActiveVisual] = useState(null);
  const [isLogsOpen, setIsLogsOpen] = useState(false);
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
        currentAudioRef.current.pause();
        currentAudioRef.current.src = "";
      } catch (e) {}
      currentAudioRef.current = null;
    }
    audioQueueRef.current = [];
    isPlayingAudioRef.current = false;
    setIsStreaming(false);

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "interrupt" }));
    }
  };

  const sendTextQuery = (text) => {
    if (!text || !text.trim()) return;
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

    ws.onopen = () => console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`);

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
      setTimeout(connectWebSocket, 2000);
    };
  };

  useEffect(() => {
    connectWebSocket();
    return () => {
      if (wsRef.current) wsRef.current.close();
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
    }
  };

  return (
    <div className="relative h-screen w-screen bg-[#040406] text-neutral-100 flex flex-col overflow-hidden font-sans select-none antialiased">
      
      {/* Fixed Atmospheric Deep-Space Background with Cinematic Tint */}
      <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden">
        <img 
          src="/space-bg.jpg" 
          alt="" 
          className="w-full h-full object-cover scale-105 motion-safe:animate-kenburns opacity-35 mix-blend-screen"
        />
        {/* Dark Vignette and Tint Overlays to maintain contrast and elegance */}
        <div className="absolute inset-0 bg-gradient-to-t from-[#040406] via-[#040406]/75 to-[#040406]/90" />
        <div 
          className="absolute inset-0" 
          style={{
            background: 'radial-gradient(circle at 50% 35%, rgba(15, 20, 35, 0.3) 0%, rgba(4, 4, 6, 0.85) 70%, rgba(4, 4, 6, 0.98) 100%)'
          }} 
        />
        {/* Subtle Stardust Grid Texture */}
        <div className="absolute inset-0 bg-[radial-gradient(#ffffff08_1px,transparent_1px)] [background-size:32px_32px] opacity-40" />
      </div>

      {/* Minimalist Swiss Header */}
      <header className="relative z-20 pt-4 pb-2 px-6 max-w-7xl mx-auto w-full flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2.5">
          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-[0_0_8px_rgba(34,211,238,0.7)]" />
          <h1 className="text-xs font-mono font-bold tracking-[0.3em] text-white uppercase">
            ASTROSAGE
          </h1>
        </div>

        <div className="flex items-center gap-2 text-[10px] font-mono tracking-widest text-neutral-400 uppercase">
          <span className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-emerald-400 animate-pulse' : 'bg-neutral-600'}`} />
          <span>{isActive ? 'VOICE LINK ACTIVE' : 'STANDBY'}</span>
        </div>
      </header>

      {/* Main Two-Box Split Screen Stage */}
      <main className="relative z-10 flex-1 min-h-0 px-6 py-2 max-w-7xl mx-auto w-full flex flex-col overflow-hidden">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 flex-1 min-h-0 items-stretch overflow-hidden">
          
          {/* Box 1: Celestial Viewport (Left, 7 columns on desktop) */}
          <div className="lg:col-span-7 flex flex-col h-full min-h-0">
            <ObservatoryViewport 
              visual={activeVisual} 
              appState={appState}
              streamingText={streamingText}
            />
          </div>

          {/* Box 2: Live Chat Conversation (Right, 5 columns on desktop) */}
          <div className="lg:col-span-5 flex flex-col h-full min-h-0">
            <ConversationBox
              messages={messages}
              streamingText={streamingText}
              isStreaming={isStreaming}
              appState={appState}
              onClear={() => setMessages([])}
            />
          </div>

        </div>
      </main>

      {/* Unified Floating Swiss Command Capsule */}
      <footer className="sticky bottom-0 z-30 pb-4 pt-2 px-6 flex flex-col items-center max-w-2xl mx-auto w-full shrink-0">
        <AcousticDock
          isActive={isActive}
          appState={appState}
          onToggle={toggleAssistant}
          onInterrupt={bargeIn}
          stream={mediaStreamRef.current}
          textInput={textInput}
          setTextInput={setTextInput}
          onSendText={sendTextQuery}
        />
      </footer>
    </div>
  );
}
