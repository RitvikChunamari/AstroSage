import { useEffect, useRef, useState } from 'react';
import { ForegroundGate } from '../audio/foreground';
import { formatDifficultyLabel } from './difficultyMeta.js';

function deviceSession() {
  try {
    let id = localStorage.getItem('astrosage-trivia-session-v1');
    if (!id) { id = crypto.randomUUID(); localStorage.setItem('astrosage-trivia-session-v1', id); }
    return id;
  } catch { return crypto.randomUUID(); }
}

export default function useTrivia() {
  const [state, setState] = useState({
    phase: 'connecting',
    question: null,
    result: null,
    score: 0,
    total: 0,
    points: 0,
    streak: 0,
    bestStreak: 0,
    accuracy: 0,
    difficulty: 'all',
    mode: (() => {
      try { return localStorage.getItem('astrosage-trivia-mode-v1') || 'everything'; }
      catch { return 'everything'; }
    })(),
    round: 1,
    roundQuestion: 0,
    roundTotal: 6,
    roundCorrect: 0,
    roundPoints: 0,
    roundComplete: false,
    notice: '',
    heard: '',
    deadline: 0
  });
  const [mic, setMic] = useState(false);
  const [remaining, setRemaining] = useState(10);
  const stateRef = useRef(state);
  const controls = useRef({});
  const sessionRef = useRef(null);
  if (!sessionRef.current) sessionRef.current = deviceSession();
  const update = patch => setState(prev => { const next = { ...prev, ...patch }; stateRef.current = next; return next; });

  useEffect(() => {
    let disposed = false, ws, audio, audioUrl, stream, ctx, processor;
    let kind = '', sentAll = false, ended = false, acknowledged = false;
    let buffers = [], speaking = false, silence = 0, started = 0;
    const gate = new ForegroundGate();
    const send = data => { if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(data)); };
    const stopAudio = () => {
      if (audio) { audio.onended = audio.onerror = audio.onplaying = null; audio.pause(); audio = null; }
      if (audioUrl) { URL.revokeObjectURL(audioUrl); audioUrl = null; }
    };
    const finishPlayback = () => {
      if (!sentAll || !ended || acknowledged || disposed) return;
      acknowledged = true;
      console.info('[Trivia playback] complete', kind);
      if (kind === 'question') send({ type: 'playback_finished', question_id: stateRef.current.question.id });
      else if (kind === 'setup') { /* setup narration completed */ }
      else update({ phase: 'feedback', notice: '' });
    };
    const play = () => {
      if (!audio) return;
      audio.play().then(() => { if (!disposed) update({ notice: '' }); }).catch(() => {
        if (!disposed) update({ phase: 'audioBlocked', notice: 'Tap Play narration to hear this round. The timer has not started.' });
      });
    };
    const sendVoice = () => {
      speaking = false;
      if (!buffers.length || ws?.readyState !== WebSocket.OPEN) return;
      const size = buffers.reduce((sum, part) => sum + part.length, 0);
      const merged = new Float32Array(size); let offset = 0;
      for (const part of buffers) { merged.set(part, offset); offset += part.length; }
      buffers = [];
      // Only process voice input when actively answering a question with mic enabled
      const voiceActive = stateRef.current.phase === 'answering';
      if (size < 3200 || !voiceActive) return;
      update({ phase: 'recognizing' });
      ws.send(merged.buffer);
    };
    const stopMic = () => {
      stream?.getTracks().forEach(t => t.stop()); stream = null;
      processor?.disconnect(); processor = null;
      ctx?.close().catch(() => {}); ctx = null;
      buffers = []; speaking = false;
      if (!disposed) setMic(false);
    };
    controls.current = {
      send,
      answer: index => {
        if (stateRef.current.phase !== 'answering') return;
        send({ type: 'answer', index, question_id: stateRef.current.question.id });
      },
      chooseMode: (mode, start = false) => {
        try { localStorage.setItem('astrosage-trivia-mode-v1', mode); } catch {}
        update({ mode });
        send({ type: 'choose_mode', mode, start });
      },
      setMode: mode => {
        try { localStorage.setItem('astrosage-trivia-mode-v1', mode); } catch {}
        update({ mode });
        send({ type: 'set_mode', mode });
      },
      changeMode: () => {
        stopAudio();
        update({ phase: 'setup', question: null, result: null, notice: 'Choose a cosmic domain and difficulty.' });
        send({ type: 'change_mode' });
      },
      selectDifficulty: difficulty => {
        update({ difficulty });
      },
      chooseDifficulty: (difficulty, modeOverride) => {
        stopAudio();
        const m = modeOverride || stateRef.current.mode || 'everything';
        try { localStorage.setItem('astrosage-trivia-mode-v1', m); } catch {}
        update({ difficulty, mode: m, isTransitioning: true, notice: `Starting ${formatDifficultyLabel(difficulty)}…` });
        send({ type: 'choose_difficulty', difficulty, mode: m });
      },
      start: (difficulty, mode) => {
        stopAudio();
        const d = difficulty || stateRef.current.difficulty || 'all';
        const m = mode || stateRef.current.mode || 'everything';
        try { localStorage.setItem('astrosage-trivia-mode-v1', m); } catch {}
        update({ difficulty: d, mode: m, isTransitioning: true, notice: 'Launching expedition…' });
        send({ type: 'start', difficulty: d, mode: m });
      },
      changeDifficulty: () => {
        stopAudio();
        update({ phase: 'setup', question: null, result: null, isTransitioning: false, notice: 'Choose a cosmic domain and difficulty level.' });
        send({ type: 'change_difficulty' });
      },
      next: () => {
        stopAudio();
        // Maintain UI continuity between questions without setting phase: 'loading' to prevent blank screen flicker
        update({ result: null, notice: '', heard: '', isTransitioning: true });
        send({ type: 'next' });
      },
      pause: () => { stopAudio(); buffers = []; speaking = false; update({ phase: 'paused', isTransitioning: false, notice: '' }); send({ type: 'pause' }); },
      resume: () => { update({ isTransitioning: true, notice: '' }); send({ type: 'resume' }); },
      play: () => { update({ phase: kind === 'question' ? 'reading' : (kind === 'setup' ? 'setup' : 'explaining') }); play(); },
      silent: () => {
        stopAudio();
        if (kind === 'explanation') update({ phase: 'feedback', notice: '' });
        else if (kind === 'setup') { send({ type: 'read_silently', question_id: 'setup' }); }
        else { update({ notice: 'Reading silently this round.' }); send({ type: 'read_silently', question_id: stateRef.current.question.id }); }
      },
      setDifficulty: difficulty => {
        update({ difficulty });
        send({ type: 'set_difficulty', difficulty, fetch_next: ['idle', 'empty', 'feedback', 'setup'].includes(stateRef.current.phase) });
      },
      resetScore: () => {
        send({ type: 'reset_score' });
      },
      reconnect: () => {
        connectWs();
      },
      toggleMic: async () => {
        if (stream) { stopMic(); return; }
        update({ notice: 'Allow microphone access to say your option or level. Tapping always works.' });
        try {
          const acquired = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false, channelCount: 1 } });
          if (disposed) { acquired.getTracks().forEach(t => t.stop()); return; }
          stream = acquired;
          const AudioCtx = window.AudioContext || window.webkitAudioContext;
          try {
            ctx = new AudioCtx({ sampleRate: 16000 });
          } catch {
            ctx = new AudioCtx();
          }
          await ctx.resume();
          const source = ctx.createMediaStreamSource(stream);
          processor = ctx.createScriptProcessor(1024, 1, 1);
          const pre = [];
          processor.onaudioprocess = event => {
            const voiceActive = ['answering', 'setup'].includes(stateRef.current.phase);
            if (!voiceActive) { buffers = []; speaking = false; pre.length = 0; return; }
            const rawPart = event.inputBuffer.getChannelData(0);
            let part;
            if (ctx.sampleRate && ctx.sampleRate !== 16000) {
              const ratio = ctx.sampleRate / 16000;
              const outLen = Math.floor(rawPart.length / ratio);
              part = new Float32Array(outLen);
              for (let i = 0; i < outLen; i++) {
                const pos = i * ratio;
                const idx = Math.floor(pos);
                const frac = pos - idx;
                const s0 = rawPart[idx];
                const s1 = idx + 1 < rawPart.length ? rawPart[idx + 1] : s0;
                part[i] = s0 + (s1 - s0) * frac;
              }
            } else {
              part = new Float32Array(rawPart);
            }
            const evidence = gate.update(part, speaking);
            if (!speaking && evidence.onset) { speaking = true; started = performance.now(); silence = 0; buffers = [...pre]; }
            if (speaking) {
              buffers.push(part);
              if (evidence.voiced) silence = 0;
              else if (!silence) silence = performance.now();
              if ((silence && performance.now() - silence > 450) || performance.now() - started > 5000 || (stateRef.current.deadline && stateRef.current.deadline - performance.now() < 300)) sendVoice();
            } else { pre.push(part); if (pre.length > 10) pre.shift(); }
          };
          source.connect(processor); processor.connect(ctx.destination);
          setMic(true); update({ notice: 'Voice ready. Say your level or answer choice.' });
        } catch { stopMic(); update({ notice: 'Microphone unavailable. Allow it in browser settings, or tap.' }); }
      },
    };
    let reconnectTimer = null;
    const connectWs = () => {
      if (disposed) return;
      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return;
      try {
        if (ws) {
          ws.onclose = null;
          ws.onerror = null;
          ws.onmessage = null;
          ws.close();
        }
      } catch (e) {}

      update({ phase: 'connecting', notice: 'Connecting to trivia host…' });
      const base = window.location.port === '5173' ? 'localhost:8000' : window.location.host;
      const initialMode = stateRef.current.mode || 'everything';
      ws = new WebSocket(`${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${base}/ws/trivia?session=${encodeURIComponent(sessionRef.current)}&mode=${encodeURIComponent(initialMode)}`);
      ws.onmessage = event => {
        if (disposed) return;
        if (typeof event.data !== 'string') {
          if (stateRef.current.phase === 'paused') return;
          stopAudio(); audioUrl = URL.createObjectURL(new Blob([event.data], { type: 'audio/wav' }));
          audio = new Audio(audioUrl);
          audio.onplaying = () => console.info('[Trivia playback] playing', kind);
          audio.onended = () => { ended = true; stopAudio(); finishPlayback(); };
          audio.onerror = () => update({ phase: 'audioBlocked', notice: 'Audio could not play. Try Play narration or Read silently.' });
          play(); return;
        }
        const data = JSON.parse(event.data);
        switch (data.type) {
          case 'setup':
          case 'connected':
            update({
              phase: 'setup',
              question: null,
              result: null,
              score: data.score || 0,
              total: data.total || 0,
              points: data.points || 0,
              streak: data.streak || 0,
              bestStreak: data.best_streak || 0,
              accuracy: data.accuracy || 0,
              difficulty: data.difficulty || stateRef.current.difficulty || 'all',
              mode: data.mode || stateRef.current.mode || 'everything',
              round: data.round || 1,
              roundQuestion: data.round_question || 0,
              roundTotal: data.round_total || 6,
              roundCorrect: 0,
              roundPoints: 0,
              roundComplete: false,
              notice: 'Select a cosmic domain & difficulty level, or say your choice.',
              heard: '',
            });
            break;
          case 'mode_selected':
            if (data.mode) {
              try { localStorage.setItem('astrosage-trivia-mode-v1', data.mode); } catch {}
            }
            update({
              mode: data.mode,
              heard: data.heard || stateRef.current.heard,
              notice: `Cosmic domain: ${
                data.mode === 'solar-system' ? 'Our Solar System' :
                data.mode === 'galaxy' ? 'Our Galaxy' :
                data.mode === 'universe' ? 'Universe & Multiverse' : 'Everything Under the Sun'
              }`,
            });
            break;
          case 'difficulty_selected':
            update({
              difficulty: data.difficulty,
              mode: data.mode || stateRef.current.mode,
              heard: data.heard || stateRef.current.heard,
              notice: `Level selected: ${formatDifficultyLabel(data.difficulty)}`,
            });
            break;
          case 'setup_retry':
            update({
              phase: 'setup',
              notice: data.message || 'Say a domain or level (“Solar System”, “Galaxy”, “Stargazer”), or tap an option.',
              heard: data.heard || stateRef.current.heard,
            });
            break;
          case 'question': {
            stopAudio(); kind = 'question'; sentAll = ended = acknowledged = false;
            const waitForNarration = data.read_questions !== false;
            const sec = Math.ceil(Number(data.seconds) || 10);
            update({
              phase: waitForNarration ? 'reading' : 'answering',
              question: data.question,
              result: null,
              score: data.score,
              total: data.total,
              points: data.points || 0,
              streak: data.streak || 0,
              bestStreak: data.best_streak || 0,
              accuracy: data.accuracy || 0,
              difficulty: data.difficulty || stateRef.current.difficulty,
              mode: data.mode || stateRef.current.mode || 'everything',
              round: data.round || 1,
              roundQuestion: data.round_question || 1,
              roundTotal: data.round_total || 6,
              roundCorrect: data.round_correct || 0,
              roundPoints: data.round_points || 0,
              roundComplete: false,
              heard: '',
              notice: '',
              deadline: waitForNarration ? 0 : performance.now() + sec * 1000,
            });
            setRemaining(sec);
            break;
          }
          case 'narration': kind = data.kind; sentAll = ended = acknowledged = false; break;
          case 'narration_done': sentAll = true; finishPlayback(); break;
          case 'narration_error': kind = data.kind; update({ phase: 'audioError', notice: data.message }); break;
          case 'answer_window': update({ phase: 'answering', deadline: performance.now() + data.seconds * 1000 }); setRemaining(Math.ceil(data.seconds)); break;
          case 'recognizing': update({ phase: 'recognizing', notice: 'Checking your voice input…' }); break;
          case 'heard': update({ heard: data.text }); break;
          case 'answer_retry': update({ notice: data.message }); break;
          case 'result':
            buffers = []; speaking = false;
            update({
              phase: 'feedback',
              result: data,
              score: data.score,
              total: data.total,
              points: data.points || 0,
              streak: data.streak || 0,
              bestStreak: data.best_streak || 0,
              accuracy: data.accuracy || 0,
              mode: data.mode || stateRef.current.mode,
              round: data.round || stateRef.current.round || 1,
              roundQuestion: data.round_question || stateRef.current.roundQuestion || 1,
              roundTotal: data.round_total || 6,
              roundCorrect: data.round_correct ?? stateRef.current.roundCorrect,
              roundPoints: data.round_points ?? stateRef.current.roundPoints,
              roundComplete: !!data.round_complete,
              notice: '',
            });
            break;
          case 'difficulty_changed':
            update({ difficulty: data.difficulty });
            break;
          case 'mode_changed':
            update({ mode: data.mode });
            break;
          case 'score_reset':
            update({
              score: data.score || 0,
              total: data.total || 0,
              points: data.points || 0,
              streak: data.streak || 0,
              bestStreak: data.best_streak || 0,
              accuracy: data.accuracy || 0,
              mode: data.mode || stateRef.current.mode,
              difficulty: data.difficulty || stateRef.current.difficulty,
              round: 1,
              roundQuestion: 0,
              roundTotal: 6,
              roundCorrect: 0,
              roundPoints: 0,
              roundComplete: false,
              notice: 'Score and session history reset.',
            });
            break;
          case 'paused': stopAudio(); update({ phase: 'paused' }); break;
          case 'loading': update({ phase: 'loading', notice: data.message }); break;
          case 'empty': update({ phase: 'empty', notice: data.message }); break;
          default: break;
        }
      };
      ws.onerror = (err) => {
        console.warn('[Trivia WS] Connection error:', err);
      };
      ws.onclose = (evt) => {
        stopAudio();
        stopMic();
        if (!disposed) {
          update({
            phase: 'disconnected',
            notice: 'Connection lost. Tap Reconnect now or return to experiences. Your score is saved.'
          });
          if (!evt?.wasClean) {
            clearTimeout(reconnectTimer);
            reconnectTimer = setTimeout(() => {
              if (!disposed && stateRef.current.phase === 'disconnected') {
                console.info('[Trivia WS] Attempting automatic reconnection...');
                connectWs();
              }
            }, 2000);
          }
        }
      };
    };

    connectWs();
    return () => {
      disposed = true;
      clearTimeout(reconnectTimer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
      stopAudio();
      stopMic();
      controls.current = {};
    };
  }, []);

  useEffect(() => {
    if (state.phase !== 'answering') return;
    const tick = () => setRemaining(Math.max(0, Math.ceil((state.deadline - performance.now()) / 1000)));
    const timer = setInterval(tick, 100); tick();
    return () => clearInterval(timer);
  }, [state.phase, state.deadline]);
  useEffect(() => {
    const onKey = e => {
      if (e.altKey || e.metaKey || e.ctrlKey || /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      if (e.key === 'Enter' || e.key === ' ') {
        if (stateRef.current.roundComplete) {
          e.preventDefault();
          controls.current.next();
          return;
        }
      }
      if (/^[1-5]$/.test(e.key)) {
        if (stateRef.current.phase === 'answering' && /^[1-4]$/.test(e.key)) {
          e.preventDefault();
          controls.current.answer(Number(e.key) - 1);
        } else if (stateRef.current.phase === 'setup') {
          e.preventDefault();
          const diffs = ['easy', 'medium', 'hard', 'expert', 'all'];
          controls.current.chooseDifficulty(diffs[Number(e.key) - 1]);
        }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  return { ...state, mic, remaining, actions: controls };
}
