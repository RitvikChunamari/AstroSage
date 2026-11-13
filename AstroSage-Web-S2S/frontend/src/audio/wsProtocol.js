const DEV_FRONTEND_PORTS = new Set(['5173', '4173', '3000']);

export function resolveWsUrl(locationLike) {
  const loc = locationLike || (typeof window !== 'undefined' ? window.location : null);
  if (!loc) return 'ws://localhost:8000/ws';
  const protocol = loc.protocol === 'https:' ? 'wss:' : 'ws:';
  const port = String(loc.port || '');
  if (DEV_FRONTEND_PORTS.has(port)) {
    const hostName = loc.hostname || 'localhost';
    return `${protocol}//${hostName}:8000/ws`;
  }
  const host = loc.host || `${loc.hostname || 'localhost'}${port ? `:${port}` : ''}`;
  return `${protocol}//${host}/ws`;
}

export function buildDeepDiveContextMessage(topic, chapter) {
  if (!topic || !topic.id) {
    return {
      type: 'deepdive_context',
      topic_id: null,
      topic_title: '',
      chapter_title: '',
      chapter_summary: '',
    };
  }
  return {
    type: 'deepdive_context',
    topic_id: String(topic.id),
    topic_title: String(topic.title || ''),
    chapter_title: String(chapter?.title || ''),
    chapter_summary: String(chapter?.summary || ''),
  };
}

export function createAudioTurnQueue() {
  const items = [];
  return {
    enqueue(blob, turnId = null, ignoredTurnId = 0) {
      if (blob == null) return false;
      if (turnId != null && turnId <= ignoredTurnId) {
        return false;
      }
      items.push({ blob, turnId });
      return true;
    },
    shift() {
      return items.length > 0 ? items.shift() : null;
    },
    clear() {
      items.length = 0;
    },
    size() {
      return items.length;
    },
    hasPending() {
      return items.length > 0;
    },
  };
}

export function shouldSuppressMicPlayback({ voicePlaying = false, externalPlaying = false } = {}) {
  return Boolean(voicePlaying || externalPlaying);
}
