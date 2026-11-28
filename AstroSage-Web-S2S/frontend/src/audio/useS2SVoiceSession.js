import { useState, useEffect, useRef, useCallback } from 'react';
import {
  createInitialTurnContext,
  reduceTurnEvent,
  canAcceptSpeechTrigger,
} from './turnState';
import { connectPcmCapture } from './pcm';
import { StreamPcmPlayer } from './pcmPlayer';
import {
  resolveWsUrl,
  createAudioTurnQueue,
  shouldSuppressMicPlayback,
} from './wsProtocol';

export function useS2SVoiceSession({
  contextMessage = null,
  externalPlaying = false,
  explorerName = '',
  voiceCharacter = 'experienced_astrophysicist',
  onChangeVoiceCharacter = null,
  onBeforeTurnStart = null,
  onVisualReceived = null,
} = {}) {
  const initialVoiceMode = (() => {
    try {
      const saved = localStorage.getItem('astrosage-voice-mode');
      if (saved === 'patient' || saved === 'automatic' || saved === 'manual') return saved;
    } catch {}
    return 'patient';
  })();
  const [voiceMode, setVoiceMode] = useState(initialVoiceMode);
  const voiceModeRef = useRef(initialVoiceMode);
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
  const [activeCallout, setActiveCallout] = useState(null);
  const [docentEmotion, setDocentEmotion] = useState({ id: 'warm_guide', label: 'Warm Docent', badge: 'Warm Guide' });
  const [emotionOverride, setEmotionOverride] = useState('auto');
  const emotionOverrideRef = useRef('auto');
  const [ttsEngine, setTtsEngine] = useState('soprano');
  const ttsEngineRef = useRef('soprano');
  const [isAuditioning, setIsAuditioning] = useState(false);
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
  const activeVisualRef = useRef(null);

  const audioTurnIdRef = useRef(0);
  const audioQueueRef = useRef(createAudioTurnQueue());
  const isPlayingAudioRef = useRef(false);
  const currentAudioRef = useRef(null);
  const currentAudioUrlRef = useRef('');
  const pcmPlayerRef = useRef(null);
  const streamPcmRef = useRef({ active: false, sampleRate: 32000, turnId: 0 });
  const aecGuardUntilRef = useRef(0);

  const ensurePcmPlayer = useCallback(() => {
    if (!pcmPlayerRef.current) {
      pcmPlayerRef.current = new StreamPcmPlayer();
    }
    return pcmPlayerRef.current;
  }, []);

  const externalPlayingRef = useRef(Boolean(externalPlaying));
  const explorerNameRef = useRef(explorerName || '');
  const voiceCharacterRef = useRef(voiceCharacter || 'experienced_astrophysicist');
  const onChangeVoiceCharacterRef = useRef(onChangeVoiceCharacter);
  const onBeforeTurnStartRef = useRef(onBeforeTurnStart);
  const onVisualReceivedRef = useRef(onVisualReceived);
  const latestContextRef = useRef(contextMessage);
  const activeAssistantTurnRef = useRef(null);
  const pendingTurnVisualRef = useRef(null);
  const pendingTurnCalloutRef = useRef(null);
  const pendingTurnEmotionRef = useRef(null);
  const isStreamingRef = useRef(false);

  explorerNameRef.current = explorerName || '';
  voiceCharacterRef.current = voiceCharacter || 'experienced_astrophysicist';
  onChangeVoiceCharacterRef.current = onChangeVoiceCharacter;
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
          allow_barge_in: mode !== 'manual',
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
    setIsAuditioning(false);
    playbackEndedRef.current = Date.now();
    currentAudioRef.current = null;
    currentAudioUrlRef.current = '';
    if (wasPlaying) syncCombinedPlaybackState();
    const next = dispatchTurn({ type: 'PLAYBACK_ENDED', now: playbackEndedRef.current, drained: true });
    if (micActiveRef.current && next.appState === 'LISTENING') {
      setVoiceNotice('');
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
      streamPcmRef.current = { active: false, sampleRate: 32000, turnId: 0 };
      pcmPlayerRef.current?.interrupt();
      audioQueueRef.current.clear();
      isPlayingAudioRef.current = false;
      setIsAuditioning(false);
      setIsStreaming(false);
      playbackEndedRef.current = Date.now();
      aecGuardUntilRef.current = sendInterrupt ? 0 : Math.max(aecGuardUntilRef.current, playbackEndedRef.current + 260);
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
    setVoiceNotice('');
    wsRef.current.send(JSON.stringify({ type: 'commit_turn' }));
  }, [dispatchTurn]);

  const sendTextQuery = useCallback(
    (text) => {
      if (!text || !text.trim()) return;
      ensurePcmPlayer().warmup();
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setError('Connection lost. Your question is saved; try again once reconnected.');
        return;
      }
      ensurePcmPlayer().warmup();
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

  const inspectVisualRegion = useCallback(
    ({
      regionId = null,
      label = '',
      x = null,
      y = null,
      detail = '',
      position_hint = '',
      zoom = 1.85,
      radius = 11,
      prompt = '',
    } = {}) => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setError('Connection lost. Your question is saved; try again once reconnected.');
        return;
      }
      ensurePcmPlayer().warmup();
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
      if (x != null && y != null) {
        setActiveCallout({
          region_id: regionId || 'custom_spot',
          label: label || 'Selected Feature',
          x: Number(x),
          y: Number(y),
          radius: Number(radius) || 11,
          zoom: Number(zoom) || 1.85,
          position_hint,
          detail,
        });
      }
      const queryText =
        (prompt || '').trim() ||
        (label
          ? `Point out ${label} in this image and tell me what is happening there.`
          : 'What are we looking at right here in the image?');
      dispatchTurn({ type: 'LOCAL_TEXT_QUERY' });
      wsRef.current.send(
        JSON.stringify({
          type: 'visual_inspect',
          text: queryText,
          ...(regionId ? { region_id: regionId } : {}),
          ...(x != null && y != null
            ? { click_xy: [Number(Number(x).toFixed(1)), Number(Number(y).toFixed(1))] }
            : {}),
        })
      );
    },
    [dispatchTurn, stopPlayback]
  );

  const selectEmotionOverride = useCallback((emotionId) => {
    const next = emotionId || 'auto';
    emotionOverrideRef.current = next;
    setEmotionOverride(next);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'set_emotion',
          emotion: next,
          engine: ttsEngineRef.current,
        })
      );
    }
  }, []);

  const selectTtsEngine = useCallback((engineId) => {
    const cleaned = String(engineId || '').trim().toLowerCase();
    const next = ['soprano', 'chatterbox', 'kokoro', 'qwen3'].includes(cleaned) ? cleaned : 'soprano';
    ttsEngineRef.current = next;
    setTtsEngine(next);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'set_emotion',
          emotion: emotionOverrideRef.current,
          engine: next,
        })
      );
    }
  }, []);

  const auditionEmotion = useCallback(
    (emotionId) => {
      if (wsRef.current?.readyState !== WebSocket.OPEN) {
        setError('Connection lost. Your voice sample will play once reconnected.');
        return;
      }
      const target =
        emotionId ||
        (emotionOverrideRef.current !== 'auto' ? emotionOverrideRef.current : docentEmotion?.id || 'happy');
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
      setIsAuditioning(true);
      ensurePcmPlayer().warmup();
      dispatchTurn({ type: 'LOCAL_TEXT_QUERY' });
      wsRef.current.send(
        JSON.stringify({
          type: 'audition_emotion',
          emotion: target,
          engine: ttsEngineRef.current,
        })
      );
    },
    [dispatchTurn, docentEmotion, stopPlayback]
  );

  const contextKey = contextMessage ? JSON.stringify(contextMessage) : '';

  useEffect(() => {
    if (latestContextRef.current && wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(latestContextRef.current));
    }
  }, [contextKey]);

  useEffect(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'set_persona',
          character: voiceCharacter || 'experienced_astrophysicist',
          explorer_name: explorerName || '',
        })
      );
    }
  }, [voiceCharacter, explorerName]);

  const connectWebSocket = useCallback(() => {
    const wsUrl = resolveWsUrl();
    const ws = new WebSocket(wsUrl);
    ws.binaryType = 'arraybuffer';
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setError('');
      console.log(`[WebSocket] Connected to AstroSage S2S at ${wsUrl}`);
      if (latestContextRef.current) {
        ws.send(JSON.stringify(latestContextRef.current));
      }
      ws.send(
        JSON.stringify({
          type: 'set_persona',
          character: voiceCharacterRef.current || 'experienced_astrophysicist',
          explorer_name: explorerNameRef.current || '',
        })
      );
      if (emotionOverrideRef.current !== 'auto') {
        ws.send(
          JSON.stringify({
            type: 'set_emotion',
            emotion: emotionOverrideRef.current,
            engine: ttsEngineRef.current,
          })
        );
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
            const duplexBargeIn = voiceModeRef.current !== 'manual' && !externalPlayingRef.current;
            if (!duplexBargeIn) {
              if (
                isPlayingAudioRef.current ||
                externalPlayingRef.current ||
                isStreamingRef.current ||
                ['SPEAKING', 'SPEAKING_TAIL', 'PROCESSING'].includes(stateRef.current)
              ) {
                return;
              }
            } else if (externalPlayingRef.current || stateRef.current === 'PROCESSING') {
              return;
            }
            if (
              data.barge_in ||
              isPlayingAudioRef.current ||
              isStreamingRef.current ||
              ['SPEAKING', 'SPEAKING_TAIL'].includes(stateRef.current)
            ) {
              stopPlayback(false);
            }
            setError('');
            dispatchTurn({ ...data, allowBargeIn: duplexBargeIn });
            setVoiceNotice('');
          } else if (data.state === 'speech_end') {
            dispatchTurn(data);
            setVoiceNotice('');
          } else if (data.state === 'speech_discarded') {
            dispatchTurn(data);
            setVoiceNotice('');
          }
        } else if (data.type === 'transcript') {
          if (stale) return;
          setMessages((prev) => [...prev, { role: data.role, text: data.text }]);
        } else if (data.type === 'media_hud') {
          if (stale || (turnId != null && turnId < turnCtxRef.current.activeAssistantTurnId) || !data.visual?.image_url) {
            return;
          }
          console.log('[Visual Received]', data.visual);
          if (activeVisualRef.current?.image_url && activeVisualRef.current.image_url !== data.visual.image_url) {
            setActiveCallout(null);
          }
          activeVisualRef.current = data.visual;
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
        } else if (data.type === 'visual_callout') {
          if (stale || (turnId != null && turnId < turnCtxRef.current.activeAssistantTurnId) || !data.callout) {
            return;
          }
          setActiveCallout(data.callout);
          pendingTurnCalloutRef.current = {
            turnId: turnId ?? activeAssistantTurnRef.current,
            callout: data.callout,
          };
          if (turnId != null) {
            setMessages((prev) =>
              prev.map((m) => (m.role === 'assistant' && m.turnId === turnId ? { ...m, callout: data.callout } : m))
            );
          }
        } else if (data.type === 'docent_emotion') {
          if (stale || !data.emotion) {
            return;
          }
          setDocentEmotion(data.emotion);
          if (typeof data.override === 'string') {
            emotionOverrideRef.current = data.override;
            setEmotionOverride(data.override);
          }
          if (typeof data.engine === 'string') {
            ttsEngineRef.current = data.engine;
            setTtsEngine(data.engine);
          }
          if (turnId != null) {
            pendingTurnEmotionRef.current = {
              turnId,
              emotion: data.emotion,
            };
            setMessages((prev) =>
              prev.map((m) => (m.role === 'assistant' && m.turnId === turnId ? { ...m, emotion: data.emotion } : m))
            );
          }
        } else if (data.type === 'persona_state') {
          if (typeof data.engine === 'string') {
            ttsEngineRef.current = data.engine;
            setTtsEngine(data.engine);
          }
          if (data.character?.id && data.character.id !== voiceCharacterRef.current) {
            onChangeVoiceCharacterRef.current?.(data.character.id);
          }
        } else if (data.type === 'transcript_start') {
          onBeforeTurnStartRef.current?.('assistant_reply');
          const next = dispatchTurn(data);
          if (!stale && next.appState === 'SPEAKING') {
            audioTurnIdRef.current += 1;
            audioQueueRef.current.clear();
            activeAssistantTurnRef.current = turnId ?? activeAssistantTurnRef.current;
            if (pendingTurnVisualRef.current?.turnId !== turnId) pendingTurnVisualRef.current = null;
            if (pendingTurnCalloutRef.current?.turnId !== turnId) pendingTurnCalloutRef.current = null;
            if (pendingTurnEmotionRef.current?.turnId !== turnId) pendingTurnEmotionRef.current = null;
            setIsStreaming(true);
            setStreamingText('');
            setVoiceNotice('');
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
            setVoiceNotice('');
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
            setVoiceNotice('');
          }
        } else if (data.type === 'audio_stream_start') {
          if (stale) return;
          aecGuardUntilRef.current = Math.max(aecGuardUntilRef.current, Date.now() + 550);
          const rate = Number(data.sample_rate) || 32000;
          streamPcmRef.current = {
            active: true,
            sampleRate: rate,
            turnId: turnId ?? activeAssistantTurnRef.current,
          };
          const player = ensurePcmPlayer();
          player.startStream({
            sampleRate: rate,
            onPlayStateChange: (playing) => {
              const prev = isPlayingAudioRef.current;
              isPlayingAudioRef.current = playing;
              if (playing && !prev) {
                aecGuardUntilRef.current = Math.max(aecGuardUntilRef.current, Date.now() + 550);
              }
              if (prev !== playing) syncCombinedPlaybackState();
            },
            onDrain: () => {
              streamPcmRef.current.active = false;
              const prev = isPlayingAudioRef.current;
              isPlayingAudioRef.current = false;
              setIsAuditioning(false);
              playbackEndedRef.current = Date.now();
              aecGuardUntilRef.current = Math.max(aecGuardUntilRef.current, playbackEndedRef.current + 260);
              if (prev) syncCombinedPlaybackState();
              const next = dispatchTurn({
                type: 'PLAYBACK_ENDED',
                now: playbackEndedRef.current,
                drained: true,
              });
              if (micActiveRef.current && next.appState === 'LISTENING') {
                setVoiceNotice('');
              }
            },
          });
        } else if (data.type === 'audio_done') {
          if (streamPcmRef.current.active && pcmPlayerRef.current) {
            pcmPlayerRef.current.markStreamEnd();
            const stillPlaying = isPlayingAudioRef.current || pcmPlayerRef.current.isPlaying;
            const next = dispatchTurn({ ...data, isPlayingAudio: stillPlaying });
            if (!stillPlaying) {
              streamPcmRef.current.active = false;
              setIsAuditioning(false);
              syncCombinedPlaybackState();
              if (micActiveRef.current && next.appState === 'LISTENING') {
                setVoiceNotice('');
              }
            }
          } else {
            const next = dispatchTurn({ ...data, isPlayingAudio: isPlayingAudioRef.current });
            if (!isPlayingAudioRef.current) {
              setIsAuditioning(false);
              syncCombinedPlaybackState();
              if (micActiveRef.current && next.appState === 'LISTENING') {
                setVoiceNotice('');
              }
            }
          }
        } else if (data.type === 'error') {
          if (stale) return;
          console.error(data.message);
          setIsAuditioning(false);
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
        const payload = event.data;
        const buf = payload instanceof ArrayBuffer ? payload : await payload.arrayBuffer?.();
        const bytes = buf ? new Uint8Array(buf) : null;
        const isRiffWav =
          bytes &&
          bytes.length >= 4 &&
          bytes[0] === 0x52 &&
          bytes[1] === 0x49 &&
          bytes[2] === 0x46 &&
          bytes[3] === 0x46;
        if (streamPcmRef.current.active && buf && !isRiffWav) {
          ensurePcmPlayer().pushPcm16(buf);
        } else {
          const blob =
            payload instanceof Blob
              ? payload
              : new Blob([buf || payload], { type: 'audio/wav' });
          const queued = audioQueueRef.current.enqueue(blob, audioTurnIdRef.current, -1);
          if (queued && !isPlayingAudioRef.current) {
            playNextAudio();
          }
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
      pcmPlayerRef.current?.dispose();
      pcmPlayerRef.current = null;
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
      const pendingCallout =
        pendingTurnCalloutRef.current && pendingTurnCalloutRef.current.turnId === turnId
          ? pendingTurnCalloutRef.current.callout
          : null;
      const pendingEmotion =
        pendingTurnEmotionRef.current && pendingTurnEmotionRef.current.turnId === turnId
          ? pendingTurnEmotionRef.current.emotion
          : null;
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: streamingText,
          ...(turnId != null ? { turnId } : {}),
          ...(pendingVis ? { visual: pendingVis } : {}),
          ...(pendingCallout ? { callout: pendingCallout } : {}),
          ...(pendingEmotion ? { emotion: pendingEmotion } : {}),
        },
      ]);
      pendingTurnVisualRef.current = null;
      pendingTurnCalloutRef.current = null;
      pendingTurnEmotionRef.current = null;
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

      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      let audioContext;
      try {
        audioContext = new AudioCtx({ sampleRate: 16000 });
      } catch {
        audioContext = new AudioCtx();
      }
      if (audioContext.state === 'suspended') await audioContext.resume();
      audioContextRef.current = audioContext;
      ensurePcmPlayer().warmup();

      const disconnect = await connectPcmCapture(audioContext, stream, (pcmBuffer) => {
        if (!micActiveRef.current || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
          return;
        }
        const now = Date.now();
        if (!turnCtxRef.current.recordingTurn && now < aecGuardUntilRef.current) {
          return;
        }
        const combinedPlaying = shouldSuppressMicPlayback({
          voicePlaying: isPlayingAudioRef.current,
          externalPlaying: externalPlayingRef.current,
        });
        const allowBargeIn = voiceModeRef.current !== 'manual' && !externalPlayingRef.current;
        if (
          !canAcceptSpeechTrigger(turnCtxRef.current, {
            now,
            isPlayingAudio: combinedPlaying,
            allowBargeIn,
            echoGuardMs: 450,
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
      setVoiceNotice('');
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
      try {
        localStorage.setItem('astrosage-voice-mode', mode);
      } catch {}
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
    setVoiceNotice('');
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
    activeCallout,
    setActiveCallout,
    docentEmotion,
    emotionOverride,
    ttsEngine,
    isAuditioning,
    selectEmotionOverride,
    selectTtsEngine,
    auditionEmotion,
    inspectVisualRegion,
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
