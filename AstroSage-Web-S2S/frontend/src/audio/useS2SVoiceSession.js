import { useState, useEffect, useRef, useCallback } from 'react';
import {
  createInitialTurnContext,
  reduceTurnEvent,
  canAcceptSpeechTrigger,
} from './turnState';
import { connectPcmCapture } from './pcm';
import {
  resolveWsUrl,
  createAudioTurnQueue,
  shouldSuppressMicPlayback,
} from './wsProtocol';

export function useS2SVoiceSession({
  contextMessage = null,
  externalPlaying = false,
  onBeforeTurnStart = null,
  onVisualReceived = null,
} = {}) {
  const [voiceMode, setVoiceMode] = useState('automatic');
  const voiceModeRef = useRef('automatic');
  const [voiceNotice, setVoiceNotice] = useState('');
  const micActiveRef = useRef(false);
  const playbackEndedRef = useRef(0);
  const turnCtxRef = useRef(createInitialTurnContext());
  const [isActive, setIsActive] = useState(false);
  const [appState, setAppState] = useState('IDLE');
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [activeVisual, setActiveVisual] = useState(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState('');
  const [clearedMessages, setClearedMessages] = useState(null);
  const [textInput, setTextInput] = useState('');

  const reconnectRef = useRef(null);
  const disposedRef = useRef(false);
  const wsRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioContextRef = useRef(null);
  const disconnectCaptureRef = useRef(null);
  const stateRef = useRef(appState);

  const audioTurnIdRef = useRef(0);
  const audioQueueRef = useRef(createAudioTurnQueue());
  const isPlayingAudioRef = useRef(false);
  const currentAudioRef = useRef(null);
  const currentAudioUrlRef = useRef('');

  const externalPlayingRef = useRef(Boolean(externalPlaying));
  const onBeforeTurnStartRef = useRef(onBeforeTurnStart);
  const onVisualReceivedRef = useRef(onVisualReceived);
  const latestContextRef = useRef(contextMessage);
  const activeAssistantTurnRef = useRef(null);
  const pendingTurnVisualRef = useRef(null);
  const isStreamingRef = useRef(false);

  onBeforeTurnStartRef.current = onBeforeTurnStart;
  onVisualReceivedRef.current = onVisualReceived;
  latestContextRef.current = contextMessage;

  useEffect(() => {
    stateRef.current = appState;
  }, [appState]);

  useEffect(() => {
    isStreamingRef.current = isStreaming;
  }, [isStreaming]);

  const dispatchTurn = useCallback((event) => {
    const next = reduceTurnEvent(turnCtxRef.current, event);
    turnCtxRef.current = next;
    stateRef.current = next.appState;
    setAppState(next.appState);
    return next;
  }, []);

  const notifyPlaybackState = useCallback((playing) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'playback_state', playing }));
    }
  }, []);

  const syncCombinedPlaybackState = useCallback(() => {
    notifyPlaybackState(
      shouldSuppressMicPlayback({
        voicePlaying: isPlayingAudioRef.current,
        externalPlaying: externalPlayingRef.current,
      })
    );
  }, [notifyPlaybackState]);

  useEffect(() => {
    externalPlayingRef.current = Boolean(externalPlaying);
    syncCombinedPlaybackState();
  }, [externalPlaying, syncCombinedPlaybackState]);

  const sendVoiceSettings = useCallback((mode = voiceModeRef.current) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'voice_settings',
          manual: mode === 'manual',
          pause_mode: mode === 'patient' ? 'patient' : 'normal',
          stream_vad: true,
          ai_playing: shouldSuppressMicPlayback({
            voicePlaying: isPlayingAudioRef.current,
            externalPlaying: externalPlayingRef.current,
          }),
        })
      );
    }
  }, []);

  const playNextAudio = useCallback(() => {
    while (audioQueueRef.current.hasPending()) {
      const item = audioQueueRef.current.shift();
      if (item && item.turnId === audioTurnIdRef.current) {
        const wasPlaying = isPlayingAudioRef.current;
        isPlayingAudioRef.current = true;
        if (!wasPlaying) syncCombinedPlaybackState();

        const audioUrl = URL.createObjectURL(item.blob);
        const audio = new Audio(audioUrl);
        currentAudioRef.current = audio;
        currentAudioUrlRef.current = audioUrl;

        const finishChunk = () => {
          URL.revokeObjectURL(audioUrl);
          if (currentAudioUrlRef.current === audioUrl) {
            currentAudioUrlRef.current = '';
          }
          currentAudioRef.current = null;
          playNextAudio();
        };

        audio.onplaying = () => console.info('[Speech playback] playing', { duration: audio.duration });
        audio.onended = () => {
          console.info('[Speech playback] ended', { duration: audio.duration });
          finishChunk();
        };
        audio.onerror = () => {
          console.error('[Speech playback] failed', audio.error);
          finishChunk();
        };
        audio.play().catch((err) => {
          console.error('Audio playback error:', err);
          finishChunk();
        });
        return;
      }
    }

    const wasPlaying = isPlayingAudioRef.current;
    isPlayingAudioRef.current = false;
    playbackEndedRef.current = Date.now();
    currentAudioRef.current = null;
    currentAudioUrlRef.current = '';
    if (wasPlaying) syncCombinedPlaybackState();
    const next = dispatchTurn({ type: 'PLAYBACK_ENDED', now: playbackEndedRef.current, drained: true });
    if (micActiveRef.current && next.appState === 'LISTENING') {
      setVoiceNotice('Voice ready. Ask your next question.');
    }
  }, [dispatchTurn, syncCombinedPlaybackState]);

  const stopPlayback = useCallback(
    (sendInterrupt = true) => {
      console.log('[Playback] Halting audio immediately.');
      audioTurnIdRef.current += 1;
      if (currentAudioRef.current) {
        try {
          currentAudioRef.current.onended = null;
          currentAudioRef.current.onerror = null;
          currentAudioRef.current.onplaying = null;
          currentAudioRef.current.pause();
          currentAudioRef.current.src = '';
        } catch {}
        currentAudioRef.current = null;
      }
      if (currentAudioUrlRef.current) {
        try {
          URL.revokeObjectURL(currentAudioUrlRef.current);
        } catch {}
        currentAudioUrlRef.current = '';
      }
      const wasPlaying = isPlayingAudioRef.current;
      audioQueueRef.current.clear();
      isPlayingAudioRef.current = false;
      setIsStreaming(false);
      playbackEndedRef.current = Date.now();
      if (wasPlaying) syncCombinedPlaybackState();
      dispatchTurn({ type: 'PLAYBACK_ENDED', now: playbackEndedRef.current, drained: false });

      if (sendInterrupt && wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'interrupt' }));
      }
    },
    [dispatchTurn, syncCombinedPlaybackState]
  );

  const bargeIn = useCallback(() => {
    console.log('[Barge-in] Stopping all playback immediately.');
    onBeforeTurnStartRef.current?.('interrupt');
    stopPlayback(true);
    dispatchTurn({ type: 'LOCAL_INTERRUPT' });
  }, [dispatchTurn, stopPlayback]);

  const commitCurrentTurn = useCallback(() => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    dispatchTurn({ type: 'LOCAL_COMMIT_TURN' });
    setVoiceNotice('Sending your question…');
    wsRef.current.send(JSON.stringify({ type: 'commit_turn' }));
  }, [dispatchTurn]);

  const sendTextQuery = useCallback(
    (text) => {
      if (!text || !text.trim()) return;
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setError('Connection lost. Your question is saved; try again once reconnected.');
        return;
      }
      onBeforeTurnStartRef.current?.('text_query');
      setError('');
      setClearedMessages(null);
      if (
        isPlayingAudioRef.current ||
        isStreamingRef.current ||
        ['SPEAKING', 'SPEAKING_TAIL', 'PROCESSING'].includes(stateRef.current)
      ) {
        stopPlayback(true);
      }
      dispatchTurn({ type: 'LOCAL_TEXT_QUERY' });
      wsRef.current.send(JSON.stringify({ type: 'user_text', text: text.trim() }));
    },
    [dispatchTurn, stopPlayback]
  );

  const contextKey = contextMessage ? JSON.stringify(contextMessage) : '';

  useEffect(() => {
    if (latestContextRef.current && wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(latestContextRef.current));
    }
  }, [contextKey]);

  const connectWebSocket = useCallback(() => {
    const wsUrl = resolveWsUrl();
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setError('');
      console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`);
      if (latestContextRef.current) {
        ws.send(JSON.stringify(latestContextRef.current));
      }
      if (micActiveRef.current) {
        sendVoiceSettings();
      }
    };

    ws.onmessage = async (event) => {
      if (typeof event.data === 'string') {
        const data = JSON.parse(event.data);
        const turnId = data.turn_id;
        const stale = turnId != null && turnId <= turnCtxRef.current.ignoredTurnId;

        if (data.type === 'vad_state') {
          if (data.state === 'speech_start') {
            if (
              isPlayingAudioRef.current ||
              externalPlayingRef.current ||
              isStreamingRef.current ||
              ['SPEAKING', 'SPEAKING_TAIL', 'PROCESSING'].includes(stateRef.current)
            ) {
              return;
            }
            setError('');
            dispatchTurn(data);
            setVoiceNotice('Listening to your question…');
          } else if (data.state === 'speech_end') {
            dispatchTurn(data);
            setVoiceNotice('Preparing your answer…');
          } else if (data.state === 'speech_discarded') {
            dispatchTurn(data);
            setVoiceNotice('Voice ready. Ask your next question.');
          }
        } else if (data.type === 'transcript') {
          if (stale) return;
          setMessages((prev) => [...prev, { role: data.role, text: data.text }]);
        } else if (data.type === 'media_hud') {
          if (stale || (turnId != null && turnId < turnCtxRef.current.activeAssistantTurnId) || !data.visual?.image_url) {
            return;
          }
          console.log('[Visual Received]', data.visual);
          setActiveVisual(data.visual);
          pendingTurnVisualRef.current = {
            turnId: turnId ?? activeAssistantTurnRef.current,
            visual: data.visual,
          };
          if (turnId != null) {
            setMessages((prev) =>
              prev.map((m) => (m.role === 'assistant' && m.turnId === turnId ? { ...m, visual: data.visual } : m))
            );
          }
          onVisualReceivedRef.current?.(data.visual, turnId);
        } else if (data.type === 'transcript_start') {
          onBeforeTurnStartRef.current?.('assistant_reply');
          const next = dispatchTurn(data);
          if (!stale && next.appState === 'SPEAKING') {
            audioTurnIdRef.current += 1;
            audioQueueRef.current.clear();
            activeAssistantTurnRef.current = turnId ?? activeAssistantTurnRef.current;
            pendingTurnVisualRef.current = null;
            setIsStreaming(true);
            setStreamingText('');
            setVoiceNotice(
              micActiveRef.current ? 'AstroSage is answering… Wait for the reply to finish, or tap Stop.' : ''
            );
          }
        } else if (data.type === 'transcript_chunk') {
          if (stale || turnCtxRef.current.recordingTurn) return;
          setStreamingText((prev) => prev + data.text);
        } else if (data.type === 'transcript_end') {
          if (!stale) setIsStreaming(false);
        } else if (data.type === 'interrupted') {
          stopPlayback(false);
          const next = dispatchTurn(data);
          if (micActiveRef.current && next.appState === 'LISTENING') {
            setVoiceNotice('Voice ready. Ask your next question.');
          }
        } else if (data.type === 'speech_rejected' || data.type === 'speech_review') {
          const prevRecording = turnCtxRef.current.recordingTurn;
          const next = dispatchTurn(data);
          if (stale || (prevRecording && next.appState === 'RECORDING')) return;
          syncCombinedPlaybackState();
          if (data.type === 'speech_review') {
            setTextInput(data.text || '');
            setVoiceNotice('Please review what was heard, then press Send.');
          } else {
            setVoiceNotice('No clear speech detected. Try again, or choose manual recording.');
          }
        } else if (data.type === 'audio_done') {
          const next = dispatchTurn({ ...data, isPlayingAudio: isPlayingAudioRef.current });
          if (!isPlayingAudioRef.current) {
            syncCombinedPlaybackState();
            if (micActiveRef.current && next.appState === 'LISTENING') {
              setVoiceNotice('Voice ready. Ask your next question.');
            }
          }
        } else if (data.type === 'error') {
          if (stale) return;
          console.error(data.message);
          setIsStreaming(false);
          setError(data.message || 'Something went wrong. Please try again.');
          syncCombinedPlaybackState();
          dispatchTurn(data);
        }
      } else {
        if (!turnCtxRef.current.acceptingAudio || turnCtxRef.current.recordingTurn || stateRef.current === 'RECORDING') {
          return;
        }
        stateRef.current = 'SPEAKING';
        setAppState('SPEAKING');
        const blob = event.data;
        const queued = audioQueueRef.current.enqueue(blob, audioTurnIdRef.current, -1);
        if (queued && !isPlayingAudioRef.current) {
          playNextAudio();
        }
      }
    };

    ws.onerror = (err) => console.error('[WebSocket] Error:', err);
    ws.onclose = () => {
      console.log('[WebSocket] Connection closed. Retrying in 2s...');
      setConnected(false);
      dispatchTurn({ type: 'MIC_STOPPED' });
      if (!disposedRef.current) reconnectRef.current = setTimeout(connectWebSocket, 2000);
    };
  }, [dispatchTurn, playNextAudio, sendVoiceSettings, stopPlayback, syncCombinedPlaybackState]);

  useEffect(() => {
    disposedRef.current = false;
    connectWebSocket();
    return () => {
      disposedRef.current = true;
      micActiveRef.current = false;
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
      disconnectCaptureRef.current?.();
      disconnectCaptureRef.current = null;
      audioContextRef.current?.close().catch(() => {});
      if (currentAudioRef.current) {
        currentAudioRef.current.onended = null;
        currentAudioRef.current.onerror = null;
        currentAudioRef.current.pause();
        currentAudioRef.current = null;
      }
      if (currentAudioUrlRef.current) {
        try {
          URL.revokeObjectURL(currentAudioUrlRef.current);
        } catch {}
        currentAudioUrlRef.current = '';
      }
      audioQueueRef.current.clear();
      clearTimeout(reconnectRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, [connectWebSocket]);

  useEffect(() => {
    if (!isStreaming && streamingText !== '') {
      const turnId = activeAssistantTurnRef.current;
      const pendingVis =
        pendingTurnVisualRef.current && pendingTurnVisualRef.current.turnId === turnId
          ? pendingTurnVisualRef.current.visual
          : null;
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: streamingText,
          ...(turnId != null ? { turnId } : {}),
          ...(pendingVis ? { visual: pendingVis } : {}),
        },
      ]);
      pendingTurnVisualRef.current = null;
      setStreamingText('');
    }
  }, [isStreaming, streamingText]);

  const toggleAssistant = useCallback(async () => {
    if (micActiveRef.current) {
      micActiveRef.current = false;
      setIsActive(false);
      dispatchTurn({ type: 'MIC_STOPPED' });
      setVoiceNotice('');
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop());
        mediaStreamRef.current = null;
      }
      if (disconnectCaptureRef.current) {
        disconnectCaptureRef.current();
        disconnectCaptureRef.current = null;
      }
      if (audioContextRef.current) {
        audioContextRef.current.close().catch(() => {});
        audioContextRef.current = null;
      }
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          noiseSuppression: true,
          echoCancellation: true,
          autoGainControl: false,
          channelCount: 1,
        },
      });
      if (disposedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      mediaStreamRef.current = stream;

      const audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 16000 });
      if (audioContext.state === 'suspended') await audioContext.resume();
      audioContextRef.current = audioContext;

      const disconnect = await connectPcmCapture(audioContext, stream, (pcmBuffer) => {
        if (!micActiveRef.current || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
          return;
        }
        const combinedPlaying = shouldSuppressMicPlayback({
          voicePlaying: isPlayingAudioRef.current,
          externalPlaying: externalPlayingRef.current,
        });
        if (
          !canAcceptSpeechTrigger(turnCtxRef.current, {
            now: Date.now(),
            isPlayingAudio: combinedPlaying,
            echoGuardMs: 300,
          })
        ) {
          return;
        }
        wsRef.current.send(pcmBuffer);
      });

      if (disposedRef.current) {
        disconnect();
        audioContext.close().catch(() => {});
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      disconnectCaptureRef.current = disconnect;
      micActiveRef.current = true;
      dispatchTurn({ type: 'MIC_STARTED' });
      sendVoiceSettings();
      setVoiceNotice('Voice ready. Ask your question.');
      setIsActive(true);
    } catch (err) {
      console.error('Microphone initialization error:', err);
      setError('Microphone unavailable. Allow microphone access in your browser settings, or type your question.');
    }
  }, [dispatchTurn, sendVoiceSettings]);

  const changeVoiceMode = useCallback(
    (mode) => {
      voiceModeRef.current = mode;
      setVoiceMode(mode);
      if (micActiveRef.current) {
        sendVoiceSettings(mode);
      }
    },
    [sendVoiceSettings]
  );

  const manualRecord = useCallback(() => {
    if (turnCtxRef.current.recordingTurn || stateRef.current === 'RECORDING') {
      commitCurrentTurn();
      return;
    }
    onBeforeTurnStartRef.current?.('manual_record');
    stopPlayback(true);
    sendVoiceSettings('manual');
    dispatchTurn({ type: 'LOCAL_START_MANUAL_RECORDING' });
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'activity_start' }));
    }
    setVoiceNotice('Recording until you choose Send recording (up to 55 seconds).');
  }, [commitCurrentTurn, dispatchTurn, sendVoiceSettings, stopPlayback]);

  const clearConversation = useCallback(() => {
    setClearedMessages(messages);
    setMessages([]);
    setStreamingText('');
  }, [messages]);

  const undoClear = useCallback(() => {
    setMessages(clearedMessages || []);
    setClearedMessages(null);
  }, [clearedMessages]);

  return {
    voiceMode,
    changeVoiceMode,
    voiceNotice,
    setVoiceNotice,
    isActive,
    appState,
    messages,
    isStreaming,
    streamingText,
    activeVisual,
    setActiveVisual,
    connected,
    error,
    setError,
    clearedMessages,
    textInput,
    setTextInput,
    stream: mediaStreamRef.current,
    audioContext: audioContextRef.current,
    toggleAssistant,
    manualRecord,
    commitCurrentTurn,
    sendTextQuery,
    bargeIn,
    stopPlayback,
    clearConversation,
    undoClear,
  };
}
