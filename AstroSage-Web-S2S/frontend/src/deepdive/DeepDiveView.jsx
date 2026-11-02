import React, { useState, useEffect, useRef } from 'react';
import {
  ArrowLeft, ArrowRight, Volume2, Mic, MicOff, Square, Expand, X, ExternalLink, Orbit, Sun, Moon,
  RotateCcw, Sliders, Sparkles, Radio, Layers
} from 'lucide-react';
import { DEEP_DIVE_TOPICS, getTopicById } from './deepDiveData';
import TopicInteractiveLab from './TopicInteractiveLab';
import './deepdive.css';

export default function DeepDiveView({ onNavigate }) {
  const [selectedTopicId, setSelectedTopicId] = useState(null);
  const [activeChapterIndex, setActiveChapterIndex] = useState(0);
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioDuration, setAudioDuration] = useState(0);
  const [audioCurrentTime, setAudioCurrentTime] = useState(0);
  const [autoTour, setAutoTour] = useState(false);
  const [spectralFilter, setSpectralFilter] = useState('natural');
  const [viewMode, setViewMode] = useState('notes'); // 'notes' | 'lab'
  const [transcript, setTranscript] = useState('');
  const [isAnswering, setIsAnswering] = useState(false);
  const [qnaHistory, setQnaHistory] = useState([]);
  const [textInput, setTextInput] = useState('');
  const [micActive, setMicActive] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState('Voice ready: select topic or speak questions anytime.');
  const [night, setNight] = useState(() => { try { return localStorage.getItem('astrosage-planetarium-theme') !== 'day'; } catch { return true; } });

  useEffect(() => {
    document.documentElement.dataset.theme = night ? 'night' : 'day';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', night ? '#101417' : '#eeece5');
    try { localStorage.setItem('astrosage-planetarium-theme', night ? 'night' : 'day'); } catch {}
  }, [night]);

  const currentAudioRef = useRef(null);
  const audioTurnIdRef = useRef(0);
  const wsRef = useRef(null);
  const audioContextRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const processorRef = useRef(null);
  const audioBufferRef = useRef([]);

  const currentTopic = selectedTopicId ? getTopicById(selectedTopicId) : null;
  const currentChapter = currentTopic ? currentTopic.chapters[activeChapterIndex] || currentTopic.chapters[0] : null;
  const currentImages = currentTopic ? currentTopic.images : [];
  const activeImage = currentImages[activeImageIndex] || currentImages[0] || null;

  const autoTourRef = useRef(autoTour);
  autoTourRef.current = autoTour;
  const activeChapterIndexRef = useRef(activeChapterIndex);
  activeChapterIndexRef.current = activeChapterIndex;
  const currentTopicRef = useRef(currentTopic);
  currentTopicRef.current = currentTopic;

  const formatTime = (t) => {
    if (!t || isNaN(t)) return '0:00';
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  const rewindAudio = (sec = 10) => {
    if (currentAudioRef.current) {
      currentAudioRef.current.currentTime = Math.max(0, currentAudioRef.current.currentTime - sec);
    }
  };

  // Auto-switch image when chapter changes
  useEffect(() => {
    if (currentChapter && currentTopic) {
      const imgIdx = currentTopic.images.findIndex(img => img.id === currentChapter.imageId);
      if (imgIdx !== -1) {
        setActiveImageIndex(imgIdx);
      }
    }
  }, [activeChapterIndex, currentTopic]);

  // Keyboard navigation shortcuts
  useEffect(() => {
    if (!selectedTopicId) return;
    const handleKeyDown = (e) => {
      if (/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName)) return;

      if (['1', '2', '3', '4'].includes(e.key)) {
        const idx = parseInt(e.key, 10) - 1;
        if (currentTopic && idx < currentTopic.chapters.length) {
          stopAudioPlayback();
          setActiveChapterIndex(idx);
        }
      } else if (e.key === ' ') {
        e.preventDefault();
        if (isPlayingAudio) {
          stopAudioPlayback();
        } else if (currentChapter) {
          speakChapterText(currentChapter.spokenText);
        }
      } else if (e.key === 'ArrowLeft') {
        setActiveImageIndex(i => (i > 0 ? i - 1 : currentImages.length - 1));
      } else if (e.key === 'ArrowRight') {
        setActiveImageIndex(i => (i < currentImages.length - 1 ? i + 1 : 0));
      } else if (e.key === 't' || e.key === 'T') {
        setViewMode(m => m === 'notes' ? 'lab' : 'notes');
      } else if (e.key === 'f' || e.key === 'F') {
        setIsModalOpen(true);
      } else if (e.key === 'Escape') {
        if (isModalOpen) {
          setIsModalOpen(false);
        } else {
          stopAudioPlayback();
          setSelectedTopicId(null);
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [selectedTopicId, isPlayingAudio, currentChapter, currentImages.length, isModalOpen, autoTour]);

  // Clean audio when leaving topic
  useEffect(() => {
    return () => {
      stopAudioPlayback();
      cleanupMic();
      if (wsRef.current) {
        try { wsRef.current.close(); } catch {}
      }
    };
  }, []);

  // When a topic is opened, auto-speak the chapter intro
  useEffect(() => {
    if (selectedTopicId && currentChapter) {
      speakChapterText(currentChapter.spokenText);
    } else {
      stopAudioPlayback();
    }
  }, [selectedTopicId, activeChapterIndex]);

  // Connect to WebSocket for interactive voice/text Q&A in exhibit
  useEffect(() => {
    if (!selectedTopicId) return;

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws`;
    const socket = new WebSocket(wsUrl);
    wsRef.current = socket;

    socket.onopen = () => {
      console.log('[DeepDive WS] Connected for topic:', selectedTopicId);
    };

    socket.onmessage = async (event) => {
      if (typeof event.data === 'string') {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'transcript') {
            if (data.role === 'user') {
              setQnaHistory(prev => [...prev, { role: 'user', text: data.text }]);
              setTranscript('');
              setIsAnswering(true);
            }
          } else if (data.type === 'transcript_chunk') {
            setTranscript(prev => prev + data.chunk);
          } else if (data.type === 'transcript_end') {
            setIsAnswering(false);
            setQnaHistory(prev => [...prev, { role: 'assistant', text: transcript }]);
          } else if (data.type === 'interrupted') {
            setIsAnswering(false);
            stopAudioPlayback();
          } else if (data.type === 'speech_rejected') {
            setVoiceNotice('Speech unclear. Please try asking again.');
          }
        } catch (e) {
          console.error('[DeepDive WS] Parse error:', e);
        }
      } else if (event.data instanceof Blob) {
        // Direct audio response from server
        playAudioBlob(event.data);
      }
    };

    socket.onerror = (err) => {
      console.warn('[DeepDive WS] Connection error:', err);
    };

    return () => {
      try { socket.close(); } catch {}
    };
  }, [selectedTopicId]);

  // Synthesize speech via Kokoro TTS
  const speakChapterText = async (text) => {
    stopAudioPlayback();
    if (!text) return;

    setAudioLoading(true);
    const turnId = ++audioTurnIdRef.current;

    try {
      const resp = await fetch('/api/deepdive/speak', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text })
      });

      if (!resp.ok) {
        throw new Error(`TTS status ${resp.status}`);
      }

      const blob = await resp.blob();
      if (turnId === audioTurnIdRef.current) {
        setAudioLoading(false);
        playAudioBlob(blob);
      }
    } catch (err) {
      console.warn('[DeepDive TTS] Speech generation error:', err);
      setAudioLoading(false);
    }
  };

  const playAudioBlob = (blob) => {
    stopAudioPlayback();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    currentAudioRef.current = audio;

    audio.ontimeupdate = () => {
      if (audio.duration && !isNaN(audio.duration)) {
        setAudioCurrentTime(audio.currentTime);
        setAudioDuration(audio.duration);
      }
    };

    audio.onplay = () => setIsPlayingAudio(true);
    audio.onended = () => {
      setIsPlayingAudio(false);
      setAudioCurrentTime(0);
      URL.revokeObjectURL(url);
      currentAudioRef.current = null;
      if (autoTourRef.current && currentTopicRef.current) {
        if (activeChapterIndexRef.current < currentTopicRef.current.chapters.length - 1) {
          setActiveChapterIndex(i => i + 1);
        }
      }
    };
    audio.onerror = () => {
      setIsPlayingAudio(false);
      setAudioCurrentTime(0);
      URL.revokeObjectURL(url);
      currentAudioRef.current = null;
    };

    audio.play().catch(e => {
      console.warn('[DeepDive Audio] Playback prevented:', e);
      setIsPlayingAudio(false);
    });
  };

  const stopAudioPlayback = () => {
    audioTurnIdRef.current++;
    if (currentAudioRef.current) {
      try {
        currentAudioRef.current.pause();
        currentAudioRef.current.currentTime = 0;
      } catch {}
      currentAudioRef.current = null;
    }
    setIsPlayingAudio(false);
    setAudioLoading(false);
    setAudioCurrentTime(0);

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'interrupt' }));
    }
  };

  // Toggle Microphone
  const toggleMic = async () => {
    if (micActive) {
      cleanupMic();
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true
        }
      });
      mediaStreamRef.current = stream;

      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx({ sampleRate: 16000 });
      audioContextRef.current = ctx;

      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        const inputData = e.inputBuffer.getChannelData(0);
        // Downsample or buffer PCM
        const pcm16 = new Int16Array(inputData.length);
        for (let i = 0; i < inputData.length; i++) {
          const s = Math.max(-1, Math.min(1, inputData[i]));
          pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
        }

        if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
          wsRef.current.send(pcm16.buffer);
        }
      };

      source.connect(processor);
      processor.connect(ctx.destination);
      setMicActive(true);
      setVoiceNotice('Listening... speak your question clearly.');
    } catch (err) {
      console.error('[DeepDive Mic] Error initializing audio:', err);
      setVoiceNotice('Microphone access denied or unavailable.');
    }
  };

  const cleanupMic = () => {
    if (processorRef.current) {
      try { processorRef.current.disconnect(); } catch {}
      processorRef.current = null;
    }
    if (audioContextRef.current) {
      try { audioContextRef.current.close(); } catch {}
      audioContextRef.current = null;
    }
    if (mediaStreamRef.current) {
      try {
        mediaStreamRef.current.getTracks().forEach(t => t.stop());
      } catch {}
      mediaStreamRef.current = null;
    }
    setMicActive(false);
  };

  const handleSendText = (e) => {
    e?.preventDefault();
    const query = textInput.trim();
    if (!query) return;

    stopAudioPlayback();
    setQnaHistory(prev => [...prev, { role: 'user', text: query }]);
    setTextInput('');
    setIsAnswering(true);
    setTranscript('');

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'text_query', text: query }));
    }
  };

  const handleAskPrompt = (promptText) => {
    stopAudioPlayback();
    setQnaHistory(prev => [...prev, { role: 'user', text: promptText }]);
    setIsAnswering(true);
    setTranscript('');

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: 'text_query', text: promptText }));
    }
  };

  // ---------------------------------------------------------------------------
  // SCREEN 1: 6-TOPIC CATALOG SELECTION
  // ---------------------------------------------------------------------------
  if (!selectedTopicId) {
    return (
      <div className="deepdive-shell">
        <header className="deepdive-header">
          <div className="header-left">
            <button className="back-link" onClick={() => onNavigate('home')} aria-label="Return to experiences">
              <ArrowLeft size={15} />
              <span>Experiences</span>
            </button>
            <div className="deepdive-brand">
              <Orbit size={20} className="brand-orbit" />
              <span>Deep Dive<span className="brand-dot">.</span></span>
            </div>
          </div>
          <div className="header-right">
            <span className="header-tag">6 Topics</span>
            <button className="theme-button" onClick={() => setNight(v => !v)} aria-label={night ? 'Switch to day view' : 'Switch to night view'}>
              {night ? <Sun size={15} /> : <Moon size={15} />}
              <span>{night ? 'Day view' : 'Night view'}</span>
            </button>
          </div>
        </header>

        <main className="deepdive-catalog-main">
          <div className="catalog-headline">
            <div className="headline-text">
              <h1>Cosmic Deep Dive</h1>
              <p>Select a subject to explore imagery, research data, and narrated chapters.</p>
            </div>
          </div>

          <div className="topics-grid">
            {DEEP_DIVE_TOPICS.map((topic, index) => {
              const thumbUrl = topic.images[0]?.image_url || '/space-bg.jpg';
              return (
                <div
                  key={topic.id}
                  className="topic-card"
                  onClick={() => {
                    setSelectedTopicId(topic.id);
                    setActiveChapterIndex(0);
                    setActiveImageIndex(0);
                  }}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      setSelectedTopicId(topic.id);
                      setActiveChapterIndex(0);
                      setActiveImageIndex(0);
                    }
                  }}
                >
                  <div className="card-thumb-frame">
                    <img src={thumbUrl} alt={topic.title} className="card-thumb-img" loading="lazy" />
                    <span className="card-category-tag">{topic.category}</span>
                  </div>

                  <div className="card-body">
                    <div className="card-title-row">
                      <h2>{topic.title}</h2>
                      <ArrowRight size={15} className="card-arrow" />
                    </div>
                    <p className="card-tagline">{topic.tagline}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </main>

        <footer className="deepdive-catalog-footer">
          <span>AstroSage Deep Dive</span>
          <span>NASA Archives · Kokoro Audio</span>
        </footer>
      </div>
    );
  }

  // ---------------------------------------------------------------------------
  // SCREEN 2: SPLIT SWISS MULTIMEDIA EXHIBIT
  // ---------------------------------------------------------------------------
  return (
    <div className="deepdive-exhibit-shell">
      <header className="exhibit-header">
        <div className="header-left">
          <button
            className="back-link"
            onClick={() => {
              stopAudioPlayback();
              setSelectedTopicId(null);
            }}
            aria-label="Return to topics"
          >
            <ArrowLeft size={15} />
            <span>All Topics</span>
          </button>
          <div className="deepdive-brand">
            <span>{currentTopic.title}</span>
          </div>
        </div>
        <div className="header-right">
          <span className="category-pill">{currentTopic.category}</span>
          <button className="theme-button" onClick={() => setNight(v => !v)} aria-label={night ? 'Switch to day view' : 'Switch to night view'}>
            {night ? <Sun size={15} /> : <Moon size={15} />}
            <span>{night ? 'Day view' : 'Night view'}</span>
          </button>
          <button
            className="theme-nav-btn"
            onClick={() => onNavigate('home')}
            aria-label="Exit to home menu"
          >
            Exit
          </button>
        </div>
      </header>

      <main className="exhibit-viewport">
        {/* LEFT COLUMN: CURATED OBSERVATORY VIEWPORT & FILMSTRIP */}
        <section className="exhibit-stage" aria-label="Space Imagery">
          <div className="main-image-frame">
            {activeImage?.image_url ? (
              <img
                src={activeImage.image_url}
                alt={activeImage.title}
                className={`stage-photo filter-${spectralFilter}`}
              />
            ) : (
              <div className="photo-placeholder">Image unavailable</div>
            )}

            <button
              className="expand-btn"
              onClick={() => setIsModalOpen(true)}
              aria-label="Inspect high resolution image"
            >
              <Expand size={15} />
            </button>

            <div className="photo-scrim">
              <span className="photo-credit">{activeImage?.agency || activeImage?.observatory}</span>
              <h3 className="photo-title">{activeImage?.title}</h3>
            </div>
          </div>

          {/* SPECTRAL WAVELENGTH BAND BAR */}
          <div className="spectral-bar" aria-label="Observatory Spectral Band">
            <span className="spectral-label"><Radio size={11} /> Spectral Band</span>
            <div className="spectral-chips">
              {[
                { id: 'natural', label: 'Natural' },
                { id: 'infrared', label: 'Infrared' },
                { id: 'xray', label: 'X-Ray' },
                { id: 'radio', label: 'Radio' },
                { id: 'contrast', label: 'High-Pass' },
              ].map(band => (
                <button
                  key={band.id}
                  className={`spectral-chip ${spectralFilter === band.id ? 'active' : ''}`}
                  onClick={() => setSpectralFilter(band.id)}
                  title={`Simulated ${band.label} band`}
                >
                  {band.label}
                </button>
              ))}
            </div>
          </div>

          {/* FILMSTRIP THUMBNAILS CAROUSEL */}
          <div className="filmstrip-bar" aria-label="Image gallery">
            <div className="filmstrip-track">
              {currentImages.map((img, idx) => (
                <button
                  key={img.id || idx}
                  className={`filmstrip-thumb ${idx === activeImageIndex ? 'active' : ''}`}
                  onClick={() => setActiveImageIndex(idx)}
                  aria-label={`View photo ${idx + 1}: ${img.title}`}
                >
                  <img src={img.image_url} alt={img.title} />
                </button>
              ))}
            </div>
          </div>

          <div className="stage-caption-box">
            <p>{activeImage?.caption}</p>
            <div className="caption-meta">
              {activeImage?.distance && (
                <span className="meta-badge">{activeImage.distance}</span>
              )}
              {activeImage?.source_url && (
                <a
                  href={activeImage.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="source-link"
                >
                  NASA Archive <ExternalLink size={11} />
                </a>
              )}
            </div>
          </div>
        </section>

        {/* RIGHT COLUMN: CHAPTER NARRATIVES, LAB & KEY DATA */}
        <section className="exhibit-editorial" aria-label="Topic Notes and Spoken Narrative">
          {/* VIEW MODE SELECTOR: DOSSIER vs INTERACTIVE LAB */}
          <div className="view-mode-bar">
            <div className="view-mode-selector">
              <button
                className={`view-mode-btn ${viewMode === 'notes' ? 'active' : ''}`}
                onClick={() => setViewMode('notes')}
              >
                <Layers size={13} />
                <span>Research Dossier</span>
              </button>
              <button
                className={`view-mode-btn ${viewMode === 'lab' ? 'active' : ''}`}
                onClick={() => setViewMode('lab')}
              >
                <Sliders size={13} />
                <span>Interactive Lab</span>
              </button>
            </div>
          </div>

          {/* CHAPTER NAVIGATION TABS */}
          <div className="chapter-tabs" role="tablist">
            {currentTopic.chapters.map((ch, idx) => (
              <button
                key={ch.id}
                role="tab"
                aria-selected={idx === activeChapterIndex}
                className={`chapter-tab ${idx === activeChapterIndex ? 'active' : ''}`}
                onClick={() => {
                  stopAudioPlayback();
                  setActiveChapterIndex(idx);
                }}
              >
                <span className="tab-num">0{idx + 1}</span>
                <span className="tab-title">{ch.shortTitle}</span>
              </button>
            ))}
          </div>

          {viewMode === 'notes' ? (
            /* ACTIVE CHAPTER CARD */
            <div className="chapter-content-pane">
              <div className="chapter-header">
                <h2>{currentChapter?.title}</h2>
                <div className="voice-audio-controls">
                  {isPlayingAudio && (
                    <button
                      className="audio-rewind-btn"
                      onClick={() => rewindAudio(10)}
                      title="Rewind 10 seconds"
                    >
                      <RotateCcw size={11} />
                      <span>-10s</span>
                    </button>
                  )}
                  <button
                    className={`auto-tour-btn ${autoTour ? 'active' : ''}`}
                    onClick={() => setAutoTour(v => !v)}
                    title={autoTour ? 'Auto tour enabled: will play all chapters sequentially' : 'Enable sequential tour'}
                  >
                    <Sparkles size={11} />
                    <span>Auto Tour</span>
                  </button>
                  <button
                    className={`audio-toggle-btn ${isPlayingAudio ? 'playing' : ''}`}
                    onClick={() => {
                      if (isPlayingAudio) {
                        stopAudioPlayback();
                      } else {
                        speakChapterText(currentChapter?.spokenText);
                      }
                    }}
                    aria-label={isPlayingAudio ? 'Stop narration' : 'Listen to narration'}
                  >
                    {audioLoading ? (
                      <span className="audio-loading-dot" />
                    ) : isPlayingAudio ? (
                      <>
                        <Square size={11} fill="currentColor" />
                        <span>Stop</span>
                        <span className="audio-time-stamp">
                          {formatTime(audioCurrentTime)} / {formatTime(audioDuration)}
                        </span>
                        <span className="audio-wave-anim">
                          <span /><span /><span />
                        </span>
                      </>
                    ) : (
                      <>
                        <Volume2 size={13} />
                        <span>Listen</span>
                      </>
                    )}
                  </button>
                </div>
              </div>

              {/* SPOKEN NARRATIVE PARAGRAPH */}
              <p className="chapter-narrative">{currentChapter?.spokenText}</p>

              {/* KEY DATA / RESEARCH FINDINGS */}
              <div className="chapter-key-points">
                <span className="key-points-heading">Key Observations & Data</span>
                <ul className="key-points-list">
                  {currentChapter?.dossier.map((point, i) => (
                    <li key={i} className="key-point-item">
                      <span className="point-dash">—</span>
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* LIVE CONVERSATION STREAM / Q&A FEED */}
              {qnaHistory.length > 0 && (
                <div className="qna-feed">
                  {qnaHistory.slice(-2).map((item, idx) => (
                    <div key={idx} className={`qna-bubble ${item.role}`}>
                      <span className="qna-speaker">{item.role === 'user' ? 'Question' : 'AstroSage'}</span>
                      <p>{item.text}</p>
                    </div>
                  ))}
                  {isAnswering && (
                    <div className="qna-bubble assistant streaming">
                      <span className="qna-speaker">AstroSage</span>
                      <p>{transcript || 'Searching astrophysics catalog…'}</p>
                    </div>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div className="chapter-content-pane lab-container-pane">
              <TopicInteractiveLab topicId={selectedTopicId} />
            </div>
          )}

          {/* BOTTOM DOCK: SPEECH & TEXT INPUT & KEYBOARD SHORTCUTS */}
          <div className="editorial-dock">
            <form onSubmit={handleSendText} className="dock-form">
              <input
                type="text"
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder={`Ask about ${currentTopic.title.toLowerCase()}…`}
                className="dock-input"
              />
              <button
                type="button"
                className={`dock-mic-btn ${micActive ? 'recording' : ''}`}
                onClick={toggleMic}
                aria-label={micActive ? 'Stop listening' : 'Start microphone'}
                title={micActive ? 'Mute' : 'Voice input'}
              >
                {micActive ? <MicOff size={15} /> : <Mic size={15} />}
              </button>
              <button
                type="submit"
                className="dock-send-btn"
                disabled={!textInput.trim()}
              >
                Ask
              </button>
            </form>
            <div className="dock-status-bar">
              <div className="dock-status-left">
                {micActive && <span className="mic-active-tag">Listening…</span>}
                {isPlayingAudio && (
                  <button className="dock-stop-btn" onClick={stopAudioPlayback}>
                    <Square size={9} fill="currentColor" /> Stop audio
                  </button>
                )}
              </div>
              <span className="keyboard-hints">
                [1–4] Chapters · [Space] Voice · [← →] Photos · [T] Lab · [F] Fullscreen
              </span>
            </div>
          </div>
        </section>
      </main>

      {/* FULL-VIEWPORT MODAL LIGHTBOX */}
      {isModalOpen && (
        <dialog className="deepdive-lightbox" open>
          <div className="lightbox-chrome">
            <div className="lightbox-title">
              <h2>{activeImage?.title}</h2>
              <span>{activeImage?.agency || activeImage?.observatory}</span>
            </div>
            <button
              className="lightbox-close"
              onClick={() => setIsModalOpen(false)}
              aria-label="Close modal image"
            >
              <X size={24} />
            </button>
          </div>
          <div className="lightbox-body">
            <img src={activeImage?.image_url} alt={activeImage?.title} className="lightbox-image" />
          </div>
          <p className="lightbox-caption">{activeImage?.caption}</p>
        </dialog>
      )}
    </div>
  );
}
