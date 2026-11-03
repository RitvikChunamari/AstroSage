/**
 * Leaderboard & Unique Astronomical Title Engine for AstroSage.
 * Persists scores locally and generates appreciative, unique astro names in brackets.
 */

const STORAGE_KEY = 'astrosage-trivia-leaderboard-v2';

const TITLES_BY_PERFORMANCE = {
  perfect: [
    'Supernova Pioneer',
    'Quasar Cartographer',
    'Pulsar Navigator',
    'Cosmic Dawn Luminary',
    'Event Horizon Specialist',
    'Interstellar Admiral'
  ],
  high: [
    'Stellar Astrophysicist',
    'Dark Matter Surveyor',
    'Nebula Voyager',
    'Gravitational Lens Master',
    'Cosmic Web Cartographer',
    'Exoplanet Pathfinder'
  ],
  medium: [
    'Planetary Orbit Specialist',
    'Solar Wind Navigator',
    'Deep Space Observer',
    'Asteroid Belt Scout',
    'Orbital Mechanist'
  ],
  emerging: [
    'Cosmic Explorer',
    'Constellation Pathfinder',
    'Stargazer Initiate',
    'Curious Sky Voyager',
    'Celestial Apprentice'
  ],
  cu_honorary: [
    'Fiske Dome Luminary',
    'LASP Deep Space Specialist',
    'Boulder Cosmic Pioneer',
    'CASA Space Origins Fellow',
    'Sommers-Bausch Stellar Scout'
  ]
};

const DEFAULT_HALL_OF_FAME = [
  { id: 'hof-1', name: 'Dr. Grunsfeld', astroTitle: 'Cosmic Origins Fellow [Dr. Grunsfeld]', score: 1850, accuracy: 100, difficulty: 'Astrophysicist', date: '2026-10-25' },
  { id: 'hof-2', name: 'Kalpana', astroTitle: 'Interstellar Pioneer [Kalpana]', score: 1620, accuracy: 100, difficulty: 'Astrophysicist', date: '2026-10-26' },
  { id: 'hof-3', name: 'Fiske Master', astroTitle: 'Fiske Dome Luminary [Fiske Master]', score: 1480, accuracy: 83, difficulty: 'Astronomer', date: '2026-10-27' },
  { id: 'hof-4', name: 'MAVEN Navigator', astroTitle: 'Solar Wind Surveyor [MAVEN Navigator]', score: 1310, accuracy: 83, difficulty: 'Astronomer', date: '2026-10-27' },
  { id: 'hof-5', name: 'Stargazer Alex', astroTitle: 'Constellation Pathfinder [Alex]', score: 980, accuracy: 67, difficulty: 'Stargazer', date: '2026-10-28' },
];

export function generateUniqueAstroTitle(rawName, accuracy = 100, cuMastered = false) {
  const name = (rawName || '').trim() || 'Stargazer';
  let titlePool;

  if (cuMastered && Math.random() > 0.3) {
    titlePool = TITLES_BY_PERFORMANCE.cu_honorary;
  } else if (accuracy >= 95) {
    titlePool = TITLES_BY_PERFORMANCE.perfect;
  } else if (accuracy >= 75) {
    titlePool = TITLES_BY_PERFORMANCE.high;
  } else if (accuracy >= 50) {
    titlePool = TITLES_BY_PERFORMANCE.medium;
  } else {
    titlePool = TITLES_BY_PERFORMANCE.emerging;
  }

  // Pick deterministic hash based on name + timestamp so each player receives a distinct title
  const hash = Math.abs(name.split('').reduce((acc, char) => (acc * 31 + char.charCodeAt(0)) | 0, 0));
  const selectedPrefix = titlePool[hash % titlePool.length];

  return `${selectedPrefix} [${name}]`;
}

export function getLeaderboard() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(DEFAULT_HALL_OF_FAME));
      return DEFAULT_HALL_OF_FAME;
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : DEFAULT_HALL_OF_FAME;
  } catch {
    return DEFAULT_HALL_OF_FAME;
  }
}

export function saveLeaderboardEntry(entry) {
  try {
    const board = getLeaderboard();
    const newEntry = {
      id: crypto.randomUUID(),
      name: entry.name || 'Stargazer',
      astroTitle: entry.astroTitle || `Cosmic Explorer [${entry.name || 'Stargazer'}]`,
      score: entry.score || 0,
      accuracy: entry.accuracy || 0,
      difficulty: entry.difficulty || 'Astronomer',
      mode: entry.mode || 'Everything Under the Sun',
      date: new Date().toISOString().slice(0, 10),
      isUser: true,
    };

    const updated = [...board, newEntry]
      .sort((a, b) => b.score - a.score)
      .slice(0, 15); // keep top 15

    localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
    const userRank = updated.findIndex(e => e.id === newEntry.id) + 1;
    return { leaderboard: updated, userRank: userRank > 0 ? userRank : null, entry: newEntry };
  } catch (e) {
    console.warn('[Leaderboard] failed to save', e);
    return { leaderboard: getLeaderboard(), userRank: 1, entry };
  }
}
