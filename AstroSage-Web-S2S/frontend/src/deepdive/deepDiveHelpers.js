export function computeBlackHoleMarkerPercent(bhDistance) {
  const dist = Number.isFinite(Number(bhDistance)) ? Number(bhDistance) : 3.5;
  const clamped = Math.max(1.0, Math.min(8.0, dist));
  return Math.round((50 + ((clamped - 1.0) / 7.0) * 40) * 100) / 100;
}

export function computeLightboxFilterClass(spectralFilter) {
  if (!spectralFilter || spectralFilter === 'natural' || spectralFilter === 'visible') return '';
  return `filter-${spectralFilter}`;
}

export function createClearHistorySnapshot(history) {
  return {
    previous: Array.isArray(history) ? [...history] : [],
    next: [],
  };
}
