import React, { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import {
  ArrowLeft, ArrowRight, Volume2, Square, Expand, X, ExternalLink, Orbit, Sun, Moon,
  RotateCcw, Sliders, Radio, Layers, ChevronLeft, ChevronRight, Trash2, Sparkles, BookOpen
} from 'lucide-react';
import { DEEP_DIVE_TOPICS, getTopicById } from './deepDiveData';
import TopicInteractiveLab from './TopicInteractiveLab';
import AcousticDock from '../components/AcousticDock';
import SpeechSetup from '../components/SpeechSetup';
import { useS2SVoiceSession } from '../audio/useS2SVoiceSession';
import { buildDeepDiveContextMessage } from '../audio/wsProtocol';
import { applyThemeScheme, readNightPreference, subscribeThemeStorage } from '../theme/themePreference';
import { bindDialogLightDismiss } from '../components/dialogLightDismiss';
import {
  shouldStartProxied,
  canProxyHttpsUrl,
  resolveVisualSrc,
  resolveApiUrl,
} from '../visuals/proxyUrl';
import {
  computeLightboxFilterClass,
  createClearHistorySnapshot,
} from './deepDiveHelpers';
import './deepdive.css';

const SPECTRAL_BANDS = [
  { id: 'natural', label: 'Visible' },
  { id: 'infrared', label: 'Infrared' },
  { id: 'xray', label: 'X-Ray' },
  { id: 'radio', label: 'Radio' },
  { id: 'contrast', label: 'Hi-Contrast' },
];

function QnaVisualThumb({ visual, onInspect }) {
  const rawUrl = visual?.image_url || '';
  const initialProxy = shouldStartProxied(rawUrl);
  const [state, setState] = useState({ url: rawUrl, useProxy: initialProxy, failed: false });

  useEffect(() => {
    setState({ url: rawUrl, useProxy: shouldStartProxied(rawUrl), failed: false });
  }, [rawUrl]);

  if (!rawUrl || state.failed) return null;
  const src = resolveVisualSrc(rawUrl, state.useProxy);

  const handleError = () => {
    if (!state.useProxy && canProxyHttpsUrl(rawUrl)) {
      setState({ url: rawUrl, useProxy: true, failed: false });
      return;
    }
    setState((prev) => ({ ...prev, failed: true }));
  };

  return (
    <div className="qna-visual-card">
      <img
        src={src}
        alt={visual.title || visual.target || 'Observatory visual'}
        className="qna-visual-img"
        loading="lazy"
        onError={handleError}
      />
      <div className="qna-visual-meta">
        <div className="qna-visual-text">
          <strong>{visual.title || visual.target}</strong>
          {(visual.observatory || visual.agency) && (
            <span>{visual.observatory || visual.agency}</span>
          )}
        </div>
        <button
          type="button"
          className="qna-visual-inspect"
          onClick={() => onInspect(visual)}
          aria-label={`Inspect ${visual.title || 'visual'} fullscreen`}
        >
          <Expand size={13} aria-hidden="true" />
          <span>Inspect</span>
        </button>
      </div>
    </div>
  );
}

export default function DeepDiveView({
  explorerName = '',
  voiceCharacter = 'experienced_astrophysicist',
  onChangeVoiceCharacter = null,
  onNavigate,
}) {
  const [selectedTopicId, setSelectedTopicId] = useState(null);
  const [activeChapterIndex, setActiveChapterIndex] = useState(0);
  const [activeImageIndex, setActiveImageIndex] = useState(0);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [lightboxOverrideVisual, setLightboxOverrideVisual] = useState(null);
  const [stageImageFailed, setStageImageFailed] = useState(false);
  const [spectralFilter, setSpectralFilter] = useState('natural');
  const [viewMode, setViewMode] = useState('notes');
  const [showSpeechSetup, setShowSpeechSetup] = useState(false);
  const [localClearedHistory, setLocalClearedHistory] = useState(null);

  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioDuration, setAudioDuration] = useState(0);
  const [audioCurrentTime, setAudioCurrentTime] = useState(0);
  const [chapterTtsError, setChapterTtsError] = useState('');
  const [autoTour, setAutoTour] = useState(false);

  const [night, setNight] = useState(readNightPreference);

  useEffect(() => {
    applyThemeScheme(night);
  }, [night]);

  useEffect(() => subscribeThemeStorage(setNight), []);

  const currentTopic = selectedTopicId ? getTopicById(selectedTopicId) : null;
  const currentChapter = currentTopic ? currentTopic.chapters[activeChapterIndex] || currentTopic.chapters[0] : null;
  const currentImages = currentTopic ? currentTopic.images : [];
  const activeImage = currentImages[activeImageIndex] || currentImages[0] || null;

  const chapterAudioRef = useRef(null);
  const chapterAudioUrlRef = useRef('');
  const chapterTurnIdRef = useRef(0);
  const isPlayingChapterRef = useRef(false);
  const autoTourRef = useRef(autoTour);
  const activeChapterIndexRef = useRef(activeChapterIndex);
  const currentTopicRef = useRef(currentTopic);
  const expandTriggerRef = useRef(null);
  const lightboxDialogRef = useRef(null);
  const qnaFeedRef = useRef(null);

  isPlayingChapterRef.current = isPlayingAudio;
  autoTourRef.current = autoTour;
  activeChapterIndexRef.current = activeChapterIndex;
  currentTopicRef.current = currentTopic;

  const stopChapterAudio = useCallback(() => {
    chapterTurnIdRef.current += 1;
    if (chapterAudioRef.current) {
      try {
        chapterAudioRef.current.ontimeupdate = null;
        chapterAudioRef.current.onplay = null;
        chapterAudioRef.current.onended = null;
        chapterAudioRef.current.onerror = null;
        chapterAudioRef.current.pause();
        chapterAudioRef.current.src = '';
      } catch {}
      chapterAudioRef.current = null;
    }
    if (chapterAudioUrlRef.current) {
      try {
        URL.revokeObjectURL(chapterAudioUrlRef.current);
      } catch {}
      chapterAudioUrlRef.current = '';
    }
    setIsPlayingAudio(false);
    isPlayingChapterRef.current = false;
    setAudioLoading(false);
    setAudioCurrentTime(0);
  }, []);

  const handleBeforeTurnStart = useCallback(
    (reason) => {
      stopChapterAudio();
      if (reason !== 'assistant_reply') {
        setAutoTour(false);
      }
    },
    [stopChapterAudio]
  );

  const contextMessage = useMemo(
    () => buildDeepDiveContextMessage(currentTopic, currentChapter),
    [currentTopic, currentChapter]
  );

  const {
    voiceMode,
    changeVoiceMode,
    voiceNotice,
    isActive,
    appState,
    messages,
    isStreaming,
    streamingText,
    connected,
    error,
    setError,
    clearedMessages,
    textInput,
    setTextInput,
    stream,
    audioContext,
    toggleAssistant,
    manualRecord,
    commitCurrentTurn,
    sendTextQuery,
    bargeIn,
    clearConversation,
    undoClear,
  } = useS2SVoiceSession({
    contextMessage,
    explorerName,
    voiceCharacter,
    onChangeVoiceCharacter,
    externalPlaying: isPlayingAudio || audioLoading,
    onBeforeTurnStart: handleBeforeTurnStart,
  });

  const handleClearQna = useCallback(() => {
    setLocalClearedHistory(createClearHistorySnapshot(messages).previous);
    clearConversation();
  }, [clearConversation, messages]);

  const handleUndoQna = useCallback(() => {
    setLocalClearedHistory(null);
    undoClear();
  }, [undoClear]);

  useEffect(() => {
    if (qnaFeedRef.current) {
      qnaFeedRef.current.scrollTop = qnaFeedRef.current.scrollHeight;
    }
  }, [messages.length, streamingText]);

  useEffect(() => {
    setStageImageFailed(false);
  }, [activeImage?.image_url]);

  useEffect(() => {
    if (currentChapter && currentTopic) {
      const imgIdx = currentTopic.images.findIndex((img) => img.id === currentChapter.imageId);
      if (imgIdx !== -1) {
        setActiveImageIndex(imgIdx);
      }
    }
  }, [activeChapterIndex, currentTopic, currentChapter]);

  const speakChapterText = useCallback(
    async (text, { isReplay = false } = {}) => {
      stopChapterAudio();
      if (!text) return;
      setChapterTtsError('');
      setAudioLoading(true);
      const turnId = ++chapterTurnIdRef.current;

      try {
        const resp = await fetch(resolveApiUrl('/api/deepdive/speak'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ text }),
        });
        if (!resp.ok) {
          throw new Error(`TTS status ${resp.status}`);
        }
        const blob = await resp.blob();
        if (turnId !== chapterTurnIdRef.current) return;

        setAudioLoading(false);
        const url = URL.createObjectURL(blob);
        chapterAudioUrlRef.current = url;
        const audio = new Audio(url);
        chapterAudioRef.current = audio;

        const cleanupAudio = () => {
          URL.revokeObjectURL(url);
          if (chapterAudioUrlRef.current === url) {
            chapterAudioUrlRef.current = '';
          }
          if (chapterAudioRef.current === audio) {
            chapterAudioRef.current = null;
          }
          setIsPlayingAudio(false);
          isPlayingChapterRef.current = false;
          setAudioCurrentTime(0);
        };

        audio.ontimeupdate = () => {
          if (audio.duration && !Number.isNaN(audio.duration)) {
            setAudioCurrentTime(audio.currentTime);
            setAudioDuration(audio.duration);
          }
        };
        audio.onplay = () => {
          setIsPlayingAudio(true);
          isPlayingChapterRef.current = true;
        };
        audio.onended = () => {
          cleanupAudio();
          if (!isReplay && autoTourRef.current && currentTopicRef.current) {
            if (activeChapterIndexRef.current < currentTopicRef.current.chapters.length - 1) {
              setActiveChapterIndex((i) => i + 1);
            } else {
              setAutoTour(false);
            }
          }
        };
        audio.onerror = () => {
          cleanupAudio();
          setChapterTtsError('Audio narration unavailable.');
        };
        audio.play().catch((err) => {
          console.warn('[DeepDive Audio] Playback prevented:', err);
          cleanupAudio();
        });
      } catch (err) {
        console.warn('[DeepDive TTS] Speech generation error:', err);
        setAudioLoading(false);
        setChapterTtsError('Unable to synthesize narration right now.');
      }
    },
    [stopChapterAudio]
  );

  useEffect(() => {
    if (selectedTopicId && currentChapter) {
      speakChapterText(currentChapter.spokenText);
    } else {
      stopChapterAudio();
    }
    return () => {
      stopChapterAudio();
    };
  }, [selectedTopicId, activeChapterIndex, speakChapterText, stopChapterAudio]);

  const openLightbox = useCallback((overrideVisual = null) => {
    setLightboxOverrideVisual(overrideVisual);
    setIsModalOpen(true);
  }, []);

  const closeLightbox = useCallback(() => {
    setIsModalOpen(false);
    setLightboxOverrideVisual(null);
  }, []);

  useEffect(() => {
    const dlg = lightboxDialogRef.current;
    if (!dlg) return;
    if (isModalOpen) {
      if (!dlg.open) dlg.showModal();
    } else {
      if (dlg.open) dlg.close();
      expandTriggerRef.current?.focus();
    }
    return bindDialogLightDismiss(dlg, closeLightbox);
  }, [isModalOpen, closeLightbox]);

  const rewindAudio = (sec = 10) => {
    if (chapterAudioRef.current) {
      chapterAudioRef.current.currentTime = Math.max(0, chapterAudioRef.current.currentTime - sec);
    }
  };

  const formatTime = (t) => {
    if (!t || Number.isNaN(t)) return '0:00';
    const m = Math.floor(t / 60);
    const s = Math.floor(t % 60);
    return `${m}:${s < 10 ? '0' : ''}${s}`;
  };

  const handleAskPrompt = useCallback(
    (promptText) => {
      if (!promptText || !promptText.trim()) return;
      stopChapterAudio();
      setAutoTour(false);
      setLocalClearedHistory(null);
      setError('');
      sendTextQuery(promptText);
    },
    [sendTextQuery, setError, stopChapterAudio]
  );

  useEffect(() => {
    if (!selectedTopicId) return;
    const handleKeyDown = (e) => {
      if (showSpeechSetup) return;
      const tag = e.target?.tagName || '';
      if (/INPUT|TEXTAREA|SELECT/.test(tag)) return;

      if (isModalOpen) {
        if (!lightboxOverrideVisual && currentImages.length > 1) {
          if (e.key === 'ArrowLeft') {
            e.preventDefault();
            setActiveImageIndex((i) => (i > 0 ? i - 1 : currentImages.length - 1));
          } else if (e.key === 'ArrowRight') {
            e.preventDefault();
            setActiveImageIndex((i) => (i < currentImages.length - 1 ? i + 1 : 0));
          }
        }
        return;
      }

      if (['1', '2', '3', '4'].includes(e.key)) {
        const idx = parseInt(e.key, 10) - 1;
        if (currentTopic && idx < currentTopic.chapters.length) {
          stopChapterAudio();
          setAutoTour(false);
          setActiveChapterIndex(idx);
        }
      } else if (e.key === ' ' && !/BUTTON|A|SUMMARY/.test(tag)) {
        e.preventDefault();
        if (isPlayingChapterRef.current || audioLoading) {
          stopChapterAudio();
        } else if (currentChapter) {
          speakChapterText(currentChapter.spokenText);
        }
      } else if (e.key === 'ArrowLeft') {
        setActiveImageIndex((i) => (i > 0 ? i - 1 : currentImages.length - 1));
      } else if (e.key === 'ArrowRight') {
        setActiveImageIndex((i) => (i < currentImages.length - 1 ? i + 1 : 0));
      } else if (e.key === 't' || e.key === 'T') {
        setViewMode((m) => (m === 'notes' ? 'lab' : 'notes'));
      } else if (e.key === 'f' || e.key === 'F') {
        openLightbox(null);
      } else if (e.key === 'Escape') {
        stopChapterAudio();
        setAutoTour(false);
        setSelectedTopicId(null);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [
    selectedTopicId,
    showSpeechSetup,
    isModalOpen,
    lightboxOverrideVisual,
    currentTopic,
    currentChapter,
    currentImages.length,
    audioLoading,
    speakChapterText,
    stopChapterAudio,
    openLightbox,
  ]);

  const handleSelectTopic = (topicId) => {
    setSelectedTopicId(topicId);
    setActiveChapterIndex(0);
    setActiveImageIndex(0);
    setViewMode('notes');
    setSpectralFilter('natural');
    setAutoTour(false);
    setLocalClearedHistory(null);
    if (messages.length > 0) {
      clearConversation();
    }
  };

  // =========================================================================
  // 1. TOPIC CATALOG VIEW
  // =========================================================================
  if (!selectedTopicId || !currentTopic) {
    return (
      <div className="deepdive-shell">
        <a className="skip-link" href="#deepdive-catalog-main">Skip to deep dive exhibits</a>
        <header className="deepdive-header">
          <div className="header-left">
            <button type="button" className="back-link" onClick={() => onNavigate('home')} aria-label="Return to experiences">
              <ArrowLeft size={16} aria-hidden="true" />
              <span>All Experiences</span>
            </button>
            <div className="deepdive-brand">
              <Orbit size={20} className="brand-orbit" aria-hidden="true" />
              <span translate="no">Deep Dive<span className="brand-dot">.</span></span>
            </div>
          </div>
          <div className="header-right">
            <span className={`connection-state ${connected ? 'is-connected' : ''}`} role="status">
              <span className="status-dot" />
              {connected ? 'Ready to explore' : 'Connecting…'}
            </span>
            {explorerName && <span className="header-tag">{explorerName}</span>}
            <span className="header-tag">6 Exhibits</span>
            <button
              type="button"
              className="theme-button"
              onClick={() => setNight((v) => !v)}
              aria-label={night ? 'Switch to day view' : 'Switch to night view'}
              aria-pressed={night}
            >
              {night ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
              <span>{night ? 'Day' : 'Night'}</span>
            </button>
          </div>
        </header>

        <main id="deepdive-catalog-main" className="deepdive-catalog-main">
          <div className="catalog-headline">
            <div className="headline-text">
              <h1>Deep Dive</h1>
              <p>Six curated astrophysical exhibits combining multi-wavelength imagery, voiced narratives, live physics simulators, and interactive AI guidance.</p>
            </div>
            <div className="catalog-summary-pills" aria-hidden="true">
              <span>24 Chapters</span>
              <span>6 Interactive Labs</span>
              <span>Voice + Text Guide</span>
            </div>
          </div>

          <div className="topics-grid">
            {DEEP_DIVE_TOPICS.map((topic, idx) => {
              const thumbUrl = topic.images[0]?.image_url || '';
              return (
                <button
                  type="button"
                  key={topic.id}
                  className="topic-card"
                  onClick={() => handleSelectTopic(topic.id)}
                  aria-label={`Open exhibit ${idx + 1}: ${topic.title}`}
                >
                  <div className="card-thumb-frame">
                    <img src={thumbUrl} alt={topic.title} className="card-thumb-img" loading="lazy" />
                    <span className="card-index-badge">0{idx + 1}</span>
                    <span className="card-category-tag">{topic.category}</span>
                  </div>
                  <div className="card-body">
                    <div className="card-title-row">
                      <h2>{topic.title}</h2>
                      <ArrowRight size={15} className="card-arrow" aria-hidden="true" />
                    </div>
                    <p className="card-tagline">{topic.tagline}</p>
                    <div className="card-footer-meta">
                      <span>{topic.chapters.length} chapters</span>
                      <span>Interactive lab</span>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </main>

        <footer className="deepdive-catalog-footer">
          <span>AstroSage Editorial Planetarium Archive · CU Boulder / Fiske Curated</span>
          <span>Select an exhibit to start voiced exploration</span>
        </footer>
      </div>
    );
  }

  // =========================================================================
  // 2. SPLIT EXHIBIT VIEWPORT (STAGE + EDITORIAL + LIVE VOICE AI)
  // =========================================================================
  const lightboxVisual = lightboxOverrideVisual || activeImage;
  const lightboxFilterClass = lightboxOverrideVisual ? '' : computeLightboxFilterClass(spectralFilter);
  const lightboxSrc = lightboxVisual?.image_url
    ? resolveVisualSrc(lightboxVisual.image_url, shouldStartProxied(lightboxVisual.image_url))
    : '';
  const hasVisibleQna = messages.length > 0 || isStreaming || Boolean(streamingText);
  const starterPrompts = (currentTopic.suggestedQuestions || []).slice(0, 2);

  return (
    <div className="deepdive-exhibit-shell">
      <a className="skip-link" href="#deepdive-question">Skip to ask AstroSage</a>
      <header className="exhibit-header">
        <div className="header-left">
          <button
            type="button"
            className="back-link"
            onClick={() => {
              stopChapterAudio();
              setAutoTour(false);
              setSelectedTopicId(null);
            }}
          >
            <ArrowLeft size={16} aria-hidden="true" />
            <span>All Topics</span>
          </button>
          <div className="deepdive-brand">
            <Orbit size={18} className="brand-orbit" aria-hidden="true" />
            <span className="topic-header-title">{currentTopic.title}</span>
          </div>
        </div>

        <div className="header-right">
          <span className={`connection-state ${connected ? 'is-connected' : ''}`} role="status">
            <span className="status-dot" />
            {connected ? 'Ready' : 'Connecting…'}
          </span>
          <span className="category-pill">{currentTopic.category}</span>
          <button
            type="button"
            className="theme-button"
            onClick={() => setNight((v) => !v)}
            aria-label={night ? 'Switch to day view' : 'Switch to night view'}
            aria-pressed={night}
          >
            {night ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
            <span>{night ? 'Day' : 'Night'}</span>
          </button>
          <button
            type="button"
            className="theme-nav-btn"
            onClick={() => {
              stopChapterAudio();
              onNavigate('home');
            }}
          >
            Home
          </button>
        </div>
      </header>

      <main className="exhibit-viewport">
        {/* LEFT STAGE: OBSERVATORY IMAGERY & MULTI-WAVELENGTH FILTERS */}
        <section className="exhibit-stage" aria-label="Space Imagery">
          <div className="main-image-frame">
            {activeImage?.image_url && !stageImageFailed ? (
              <img
                src={activeImage.image_url}
                alt={activeImage.title}
                className={`stage-photo filter-${spectralFilter}`}
                onError={() => setStageImageFailed(true)}
              />
            ) : (
              <div className="photo-placeholder">
                <span>Observatory plate temporarily unavailable</span>
              </div>
            )}

            <button
              ref={expandTriggerRef}
              type="button"
              className="expand-btn"
              onClick={() => openLightbox(null)}
              title="Inspect fullscreen (F)"
              aria-label="Inspect image fullscreen"
            >
              <Expand size={15} aria-hidden="true" />
            </button>

            <div className="photo-scrim">
              <span className="photo-credit">{activeImage?.agency || activeImage?.observatory}</span>
              <h3 className="photo-title">{activeImage?.title}</h3>
            </div>
          </div>

          <div className="spectral-bar" role="group" aria-label="Observatory Spectral Band">
            <span className="spectral-label"><Radio size={11} aria-hidden="true" /> Spectral Band</span>
            <div className="spectral-chips">
              {SPECTRAL_BANDS.map((band) => (
                <button
                  type="button"
                  key={band.id}
                  className={`spectral-chip ${spectralFilter === band.id ? 'active' : ''}`}
                  aria-pressed={spectralFilter === band.id}
                  onClick={() => setSpectralFilter(band.id)}
                >
                  {band.label}
                </button>
              ))}
            </div>
          </div>

          <div className="filmstrip-bar" aria-label="Image gallery">
            <div className="filmstrip-track">
              {currentImages.map((img, idx) => (
                <button
                  type="button"
                  key={img.id}
                  className={`filmstrip-thumb ${idx === activeImageIndex ? 'active' : ''}`}
                  aria-pressed={idx === activeImageIndex}
                  onClick={() => setActiveImageIndex(idx)}
                  title={img.title}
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
                  rel="noopener noreferrer"
                  className="source-link"
                >
                  <span>Source</span>
                  <ExternalLink size={11} aria-hidden="true" />
                </a>
              )}
            </div>
          </div>
        </section>

        {/* RIGHT EDITORIAL: CHAPTERS, INTERACTIVE LABS & FULL VOICE AI */}
        <section className="exhibit-editorial" aria-label="Exhibit Notes, Simulation Lab, and Live AI">
          <div className="view-mode-bar">
            <div className="view-mode-selector" role="tablist" aria-label="Exhibit mode">
              <button
                type="button"
                role="tab"
                aria-selected={viewMode === 'notes'}
                className={`view-mode-btn ${viewMode === 'notes' ? 'active' : ''}`}
                onClick={() => setViewMode('notes')}
              >
                <BookOpen size={13} aria-hidden="true" />
                <span>Exhibit Notes</span>
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={viewMode === 'lab'}
                className={`view-mode-btn ${viewMode === 'lab' ? 'active' : ''}`}
                onClick={() => setViewMode('lab')}
              >
                <Sliders size={13} aria-hidden="true" />
                <span>Interactive Lab</span>
              </button>
            </div>

            <div className="voice-audio-controls">
              {(isPlayingAudio || audioCurrentTime > 0) && (
                <button
                  type="button"
                  className="audio-rewind-btn"
                  onClick={() => rewindAudio(10)}
                  title="Rewind chapter audio 10 seconds"
                  aria-label="Rewind 10 seconds"
                >
                  <RotateCcw size={12} aria-hidden="true" />
                  <span>-10s</span>
                </button>
              )}

              <button
                type="button"
                className={`auto-tour-btn ${autoTour ? 'active' : ''}`}
                aria-pressed={autoTour}
                onClick={() => setAutoTour((v) => !v)}
                title="Automatically advance to next chapter after narration"
              >
                <span>{autoTour ? 'Tour On' : 'Auto Tour'}</span>
              </button>

              <button
                type="button"
                className={`audio-toggle-btn ${isPlayingAudio ? 'playing' : ''}`}
                onClick={() => {
                  if (isPlayingAudio || audioLoading) {
                    stopChapterAudio();
                    setAutoTour(false);
                  } else if (currentChapter) {
                    speakChapterText(currentChapter.spokenText);
                  }
                }}
              >
                {isPlayingAudio ? (
                  <>
                    <Square size={12} fill="currentColor" aria-hidden="true" />
                    <span>Stop Audio</span>
                  </>
                ) : audioLoading ? (
                  <>
                    <span className="audio-loading-dot" />
                    <span>Loading…</span>
                  </>
                ) : (
                  <>
                    <Volume2 size={14} aria-hidden="true" />
                    <span>Listen</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {viewMode === 'notes' && (
            <div className="chapter-tabs" role="tablist" aria-label="Exhibit chapters">
              {currentTopic.chapters.map((ch, idx) => (
                <button
                  type="button"
                  key={ch.id}
                  role="tab"
                  aria-selected={idx === activeChapterIndex}
                  className={`chapter-tab ${idx === activeChapterIndex ? 'active' : ''}`}
                  onClick={() => {
                    stopChapterAudio();
                    setAutoTour(false);
                    setActiveChapterIndex(idx);
                  }}
                >
                  <span className="tab-num">0{idx + 1}</span>
                  <span className="tab-title">{ch.shortTitle}</span>
                </button>
              ))}
            </div>
          )}

          {viewMode === 'notes' ? (
            <div className="chapter-content-pane">
              <div className="chapter-header">
                <h2>{currentChapter?.title}</h2>
                {isPlayingAudio && (
                  <div className="audio-progress-inline" aria-live="off">
                    {audioDuration > 0 && (
                      <span className="audio-time-stamp">
                        {formatTime(audioCurrentTime)} / {formatTime(audioDuration)}
                      </span>
                    )}
                    <span className="audio-wave-anim" aria-hidden="true">
                      <i /><i /><i /><i />
                    </span>
                  </div>
                )}
              </div>

              {chapterTtsError && (
                <p className="inline-error" role="status">{chapterTtsError}</p>
              )}

              <p className="chapter-narrative">{currentChapter?.spokenText}</p>

              <div className="chapter-key-points">
                <span className="key-points-heading">Key Observations &amp; Data</span>
                <ul className="key-points-list">
                  {currentChapter?.dossier.map((point, i) => (
                    <li key={i} className="key-point-item">
                      <span className="point-dash">—</span>
                      <span>{point}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="chapter-step-nav">
                <button
                  type="button"
                  className="chapter-step-btn"
                  disabled={activeChapterIndex === 0}
                  onClick={() => {
                    stopChapterAudio();
                    setAutoTour(false);
                    setActiveChapterIndex((i) => Math.max(0, i - 1));
                  }}
                >
                  <ChevronLeft size={14} aria-hidden="true" />
                  <span>Previous Chapter</span>
                </button>
                <span className="chapter-step-counter">
                  Chapter {activeChapterIndex + 1} of {currentTopic.chapters.length}
                </span>
                <button
                  type="button"
                  className="chapter-step-btn"
                  disabled={activeChapterIndex >= currentTopic.chapters.length - 1}
                  onClick={() => {
                    stopChapterAudio();
                    setAutoTour(false);
                    setActiveChapterIndex((i) => Math.min(currentTopic.chapters.length - 1, i + 1));
                  }}
                >
                  <span>Next Chapter</span>
                  <ChevronRight size={14} aria-hidden="true" />
                </button>
              </div>
            </div>
          ) : (
            <div className="chapter-content-pane lab-container-pane">
              <TopicInteractiveLab
                topicId={currentTopic.id}
                onAskQuestion={handleAskPrompt}
                connected={connected}
              />
            </div>
          )}

          {/* FULL-PARITY INTERACTIVE AI SECTION */}
          <div className="editorial-qna-section">
            <div className="qna-section-bar">
              <span className="qna-section-title">
                <Layers size={12} aria-hidden="true" />
                Ask AstroSage · Exhibit Guide
              </span>
              <div className="qna-bar-actions">
                {(clearedMessages || localClearedHistory) && (
                  <button type="button" className="qna-util-btn" onClick={handleUndoQna}>
                    Undo clear
                  </button>
                )}
                {messages.length > 0 && (
                  <button type="button" className="qna-util-btn" onClick={handleClearQna}>
                    <Trash2 size={11} aria-hidden="true" />
                    <span>Clear</span>
                  </button>
                )}
              </div>
            </div>

            {!hasVisibleQna ? (
              starterPrompts.length > 0 && (
                <div className="qna-starters" role="group" aria-label="Suggested exhibit questions">
                  {starterPrompts.map((prompt) => (
                    <button
                      type="button"
                      key={prompt}
                      className="qna-starter-chip"
                      disabled={!connected}
                      onClick={() => handleAskPrompt(prompt)}
                    >
                      <Sparkles size={11} aria-hidden="true" />
                      <span>{prompt}</span>
                    </button>
                  ))}
                </div>
              )
            ) : (
              <div ref={qnaFeedRef} className="qna-feed" aria-live="polite">
                {messages.map((item, idx) => (
                  <div key={`${item.role}-${idx}`} className={`qna-bubble ${item.role}`}>
                    <div className="qna-bubble-head">
                      <span className="qna-speaker">{item.role === 'user' ? 'Question' : 'AstroSage'}</span>
                      {item.role === 'assistant' && item.text && (
                        <button
                          type="button"
                          className="qna-replay-btn"
                          onClick={() => speakChapterText(item.text, { isReplay: true })}
                          aria-label="Listen to this reply again"
                        >
                          <Volume2 size={11} aria-hidden="true" />
                          <span>Listen</span>
                        </button>
                      )}
                    </div>
                    <p>{item.text}</p>
                    {item.role === 'assistant' && item.visual?.image_url && (
                      <QnaVisualThumb visual={item.visual} onInspect={(vis) => openLightbox(vis)} />
                    )}
                  </div>
                ))}
                {(isStreaming || streamingText) && (
                  <div className="qna-bubble assistant streaming">
                    <div className="qna-bubble-head">
                      <span className="qna-speaker">AstroSage</span>
                    </div>
                    <p>
                      {streamingText || 'Thinking…'}
                      <span className="typing-mark" aria-hidden="true" />
                    </p>
                  </div>
                )}
              </div>
            )}

            <div className="editorial-dock">
              <AcousticDock
                variant="compact"
                inputId="deepdive-question"
                inputLabel={`Ask about ${currentTopic.title}`}
                voiceModeId="deepdive-voice-mode"
                placeholder={`Ask by voice or text about ${currentChapter?.shortTitle || currentTopic.title}…`}
                voiceMode={voiceMode}
                onVoiceMode={changeVoiceMode}
                onManualRecord={manualRecord}
                onCommitTurn={commitCurrentTurn}
                voiceNotice={voiceNotice}
                onSpeechSetup={() => setShowSpeechSetup(true)}
                isActive={isActive}
                appState={appState}
                onToggle={toggleAssistant}
                onInterrupt={bargeIn}
                stream={stream}
                audioContext={audioContext}
                textInput={textInput}
                setTextInput={setTextInput}
                onSendText={sendTextQuery}
                connected={connected}
                error={error}
                voiceCharacter={voiceCharacter}
                onSelectVoiceCharacter={onChangeVoiceCharacter}
                extraBusy={isPlayingAudio || audioLoading}
                extraStatusHint={
                  isPlayingAudio
                    ? 'Chapter narration active · Tap Stop or ask a question'
                    : isActive
                      ? 'Microphone listening for exhibit questions'
                      : 'Space audio · 1–4 chapters · T lab · F expand'
                }
              />
            </div>
          </div>
        </section>
      </main>

      {showSpeechSetup && <SpeechSetup onClose={() => setShowSpeechSetup(false)} />}

      <dialog
        ref={lightboxDialogRef}
        closedby="any"
        className="deepdive-lightbox"
        aria-label={lightboxVisual?.title || 'Inspect observatory imagery'}
        onCancel={(e) => {
          e.preventDefault();
          closeLightbox();
        }}
        onClose={closeLightbox}
      >
        <div className="lightbox-chrome">
          <div className="lightbox-title">
            <h2>{lightboxVisual?.title || currentTopic.title}</h2>
            <span>
              {lightboxVisual?.agency || lightboxVisual?.observatory}
              {!lightboxOverrideVisual && spectralFilter !== 'natural' ? ` · ${spectralFilter.toUpperCase()} BAND` : ''}
            </span>
          </div>
          <div className="lightbox-actions">
            {!lightboxOverrideVisual && currentImages.length > 1 && (
              <div className="lightbox-nav">
                <button
                  type="button"
                  className="lightbox-nav-btn"
                  onClick={() => setActiveImageIndex((i) => (i > 0 ? i - 1 : currentImages.length - 1))}
                  aria-label="Previous image"
                >
                  <ChevronLeft size={16} aria-hidden="true" />
                </button>
                <span className="lightbox-counter">
                  {activeImageIndex + 1} / {currentImages.length}
                </span>
                <button
                  type="button"
                  className="lightbox-nav-btn"
                  onClick={() => setActiveImageIndex((i) => (i < currentImages.length - 1 ? i + 1 : 0))}
                  aria-label="Next image"
                >
                  <ChevronRight size={16} aria-hidden="true" />
                </button>
              </div>
            )}
            <button
              type="button"
              className="lightbox-close"
              onClick={closeLightbox}
              aria-label="Close fullscreen viewer"
            >
              <X size={20} aria-hidden="true" />
            </button>
          </div>
        </div>
        <div className="lightbox-body">
          {lightboxSrc && (
            <img
              src={lightboxSrc}
              alt={lightboxVisual?.title || 'Observatory photograph'}
              className={`lightbox-image ${lightboxFilterClass}`.trim()}
            />
          )}
        </div>
        <p className="lightbox-caption">{lightboxVisual?.caption}</p>
      </dialog>
    </div>
  );
}
