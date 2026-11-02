import React, { useState, useEffect, useRef } from 'react';
import {
  ArrowLeft, ArrowRight, Volume2, VolumeX, Mic, MicOff, Square, Play,
  Pause, Expand, X, ExternalLink, Orbit, Sparkles, CircleDot,
  Search, Award, Rocket, Moon, HelpCircle, CheckCircle2
} from 'lucide-react';
import { DEEP_DIVE_TOPICS, getTopicById } from './deepDiveData';
import './deepdive.css';

const ICON_MAP = {
  CircleDot: CircleDot,
  Sparkles: Sparkles,
  Search: Search,
  Award: Award,
  Rocket: Rocket,
  Moon: Moon
};

export default function DeepDiveView({ onNavigate }) {
  const [selectedTopicId, setSelectedTopicId] = useState(null);
  const [activeChapterIndex, setActiveChapterIndex] = useState(0);
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [isAnswering, setIsAnswering] = useState(false);
  const [qnaHistory, setQnaHistory] = useState([]);
  const [textInput, setTextInput] = useState('');
  const [micActive, setMicActive] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState('Voice ready: select topic or speak questions anytime.');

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

  // Auto-switch image when chapter changes
  useEffect(() => {
    if (currentChapter && currentTopic) {
      const imgIdx = currentTopic.images.findIndex(img => img.id === currentChapter.imageId);
      if (imgIdx !== -1) {
        setActiveImageIndex(imgIdx);
      }
    }
  }, [activeChapterIndex, currentTopic]);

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

    audio.onplay = () => setIsPlayingAudio(true);
    audio.onended = () => {
      setIsPlayingAudio(false);
      URL.revokeObjectURL(url);
      currentAudioRef.current = null;
    };
    audio.onerror = () => {
      setIsPlayingAudio(false);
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
              <ArrowLeft size={16} />
              <span>Experiences</span>
            </button>
            <div className="deepdive-brand">
              <Orbit size={24} className="brand-orbit" />
              <span>Deep Dive<span className="brand-dot">.</span></span>
            </div>
          </div>
          <span className="header-tag">Curated Astrophysical Frontiers</span>
        </header>

        <main className="deepdive-catalog-main">
          <div className="catalog-headline">
            <div className="headline-text">
              <h1>Six frontiers of deep discovery.</h1>
              <p>Explore authoritative astrophysics dossiers, verified space photography, and spoken inquiry.</p>
            </div>
            <div className="voice-callout">
              <span className="voice-indicator" />
              <span>Voice enabled · Select any topic or speak naturally</span>
            </div>
          </div>

          <div className="topics-grid">
            {DEEP_DIVE_TOPICS.map((topic, index) => {
              const IconComp = ICON_MAP[topic.icon] || Sparkles;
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
                  <div className="card-top">
                    <span className="topic-category">{topic.category}</span>
                    <span className="topic-num">0{index + 1}</span>
                  </div>

                  <div className="card-thumb-frame">
                    <img src={thumbUrl} alt={topic.title} className="card-thumb-img" loading="lazy" />
                    <div className="thumb-scrim" />
                    <span className="card-badge">{topic.badge || `${topic.images.length} Photos`}</span>
                  </div>

                  <div className="card-body">
                    <h2>{topic.title}</h2>
                    <p className="card-tagline">{topic.tagline}</p>
                  </div>

                  <div className="card-footer">
                    <span className="card-cta">
                      Enter exhibit <ArrowRight size={15} />
                    </span>
                    <IconComp size={18} className="card-icon" />
                  </div>
                </div>
              );
            })}
          </div>
        </main>

        <footer className="deepdive-catalog-footer">
          <span>Swiss Editorial Architecture · 100vh Viewport Containment</span>
          <span>Powered by Kokoro-82M Neural Audio & NASA Deep Space Archives</span>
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
            <ArrowLeft size={16} />
            <span>All Frontiers</span>
          </button>
          <div className="deepdive-brand">
            <Orbit size={20} className="brand-orbit" />
            <span>{currentTopic.title}</span>
          </div>
        </div>
        <div className="header-right">
          <span className="category-pill">{currentTopic.category}</span>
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
        <section className="exhibit-stage" aria-label="Curated Space Imagery">
          <div className="stage-top-meta">
            <span className="panel-label">OBSERVATORY</span>
            <span className="stage-target">{activeImage?.target || currentTopic.title}</span>
          </div>

          <div className="main-image-frame">
            <span className="corner-mark corner-tl" aria-hidden="true" />
            <span className="corner-mark corner-br" aria-hidden="true" />

            {activeImage?.image_url ? (
              <img
                src={activeImage.image_url}
                alt={activeImage.title}
                className="stage-photo"
              />
            ) : (
              <div className="photo-placeholder">Observatory Image Unavailable</div>
            )}

            <button
              className="expand-btn"
              onClick={() => setIsModalOpen(true)}
              aria-label="Inspect high resolution image"
            >
              <Expand size={16} />
            </button>

            <div className="photo-scrim">
              <span className="photo-credit">{activeImage?.agency || activeImage?.observatory}</span>
              <h3 className="photo-title">{activeImage?.title}</h3>
            </div>
          </div>

          {/* FILMSTRIP THUMBNAILS CAROUSEL */}
          <div className="filmstrip-bar" aria-label="Curated pre-saved image gallery">
            <span className="filmstrip-label">PRE-SAVED ARCHIVE:</span>
            <div className="filmstrip-track">
              {currentImages.map((img, idx) => (
                <button
                  key={img.id || idx}
                  className={`filmstrip-thumb ${idx === activeImageIndex ? 'active' : ''}`}
                  onClick={() => setActiveImageIndex(idx)}
                  aria-label={`View photo ${idx + 1}: ${img.title}`}
                >
                  <img src={img.image_url} alt={img.title} />
                  <span className="thumb-idx">{idx + 1}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="stage-caption-box">
            <p>{activeImage?.caption}</p>
            <div className="caption-meta">
              {activeImage?.distance && (
                <span className="meta-badge">Distance: {activeImage.distance}</span>
              )}
              {activeImage?.source_url && (
                <a
                  href={activeImage.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="source-link"
                >
                  Verified NASA Archive <ExternalLink size={12} />
                </a>
              )}
            </div>
          </div>
        </section>

        {/* RIGHT COLUMN: CHAPTER NARRATIVES, AUDIO DOCK & INQUIRY */}
        <section className="exhibit-editorial" aria-label="Topic Dossier and Spoken Narrative">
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

          {/* ACTIVE CHAPTER CARD */}
          <div className="chapter-content-pane">
            <div className="chapter-header">
              <h2>{currentChapter?.title}</h2>
              <div className="voice-audio-controls">
                <button
                  className={`audio-toggle-btn ${isPlayingAudio ? 'playing' : ''}`}
                  onClick={() => {
                    if (isPlayingAudio) {
                      stopAudioPlayback();
                    } else {
                      speakChapterText(currentChapter?.spokenText);
                    }
                  }}
                  aria-label={isPlayingAudio ? "Stop spoken narration" : "Listen to narration"}
                >
                  {audioLoading ? (
                    <span className="audio-loading-dot" />
                  ) : isPlayingAudio ? (
                    <>
                      <Square size={14} fill="currentColor" />
                      <span>Stop Narration</span>
                      <span className="audio-wave-anim">
                        <span /><span /><span />
                      </span>
                    </>
                  ) : (
                    <>
                      <Volume2 size={15} />
                      <span>Listen to Chapter</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* SPOKEN NARRATIVE PARAGRAPH */}
            <div className="chapter-spoken-quote">
              <span className="quote-mark">“</span>
              <p>{currentChapter?.spokenText}</p>
            </div>

            {/* VERIFIED KEY INSIGHTS DOSSIER */}
            <div className="insights-dossier">
              <span className="dossier-heading">VERIFIED ASTROPHYSICAL DOSSIER</span>
              <ul className="dossier-list">
                {currentChapter?.dossier.map((point, i) => (
                  <li key={i} className="dossier-item">
                    <span className="dossier-bullet">✦</span>
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* CURIOSITY QUERY PROMPTS */}
            <div className="curiosity-section">
              <span className="curiosity-heading">EXPLORE FURTHER WITH ASTROSAGE:</span>
              <div className="curiosity-chips">
                {currentTopic.suggestedQuestions.map((q, idx) => (
                  <button
                    key={idx}
                    className="curiosity-chip"
                    onClick={() => handleAskPrompt(q)}
                  >
                    <span>{q}</span>
                    <ArrowRight size={13} />
                  </button>
                ))}
              </div>
            </div>

            {/* LIVE CONVERSATION STREAM / Q&A FEED */}
            {qnaHistory.length > 0 && (
              <div className="qna-feed">
                {qnaHistory.slice(-3).map((item, idx) => (
                  <div key={idx} className={`qna-bubble ${item.role}`}>
                    <span className="qna-speaker">{item.role === 'user' ? 'YOU' : 'ASTROSAGE'}</span>
                    <p>{item.text}</p>
                  </div>
                ))}
                {isAnswering && (
                  <div className="qna-bubble assistant streaming">
                    <span className="qna-speaker">ASTROSAGE</span>
                    <p>{transcript || 'Consulting deep space catalog…'}</p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* BOTTOM DOCK: SPEECH & TEXT INPUT */}
          <div className="editorial-dock">
            <form onSubmit={handleSendText} className="dock-form">
              <input
                type="text"
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder={`Ask AstroSage about ${currentTopic.title.toLowerCase()}…`}
                className="dock-input"
              />
              <button
                type="button"
                className={`dock-mic-btn ${micActive ? 'recording' : ''}`}
                onClick={toggleMic}
                aria-label={micActive ? 'Stop listening' : 'Start microphone'}
              >
                {micActive ? <MicOff size={18} /> : <Mic size={18} />}
              </button>
              <button
                type="submit"
                className="dock-send-btn"
                disabled={!textInput.trim()}
              >
                Inquire
              </button>
            </form>
            <div className="dock-status-bar">
              <span className="voice-status-pill">{voiceNotice}</span>
              {isPlayingAudio && (
                <button className="dock-stop-btn" onClick={stopAudioPlayback}>
                  <Square size={11} fill="currentColor" /> Barge In / Stop
                </button>
              )}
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
