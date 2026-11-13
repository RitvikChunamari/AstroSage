export const DIFFICULTY_OPTIONS = [
  {
    id: 'easy',
    levelName: 'Easy',
    stars: '★',
    title: 'Stargazer',
    pointsLabel: '100 pts',
    description: 'Picture clues & bright fundamentals',
  },
  {
    id: 'medium',
    levelName: 'Medium',
    stars: '★★',
    title: 'Astronomer',
    pointsLabel: '150 pts',
    description: 'Conceptual planetary & star science',
  },
  {
    id: 'hard',
    levelName: 'Hard',
    stars: '★★★',
    title: 'Astrophysicist',
    pointsLabel: '250 pts',
    description: 'Quantitative physics & space frontiers',
  },
  {
    id: 'expert',
    levelName: 'Expert',
    stars: '★★★★',
    title: 'Cosmic Scholar',
    pointsLabel: '400 pts',
    description: 'Research-grade derivations & limits',
  },
  {
    id: 'all',
    levelName: 'Mixed',
    stars: '✦',
    title: 'All Levels',
    pointsLabel: 'Dynamic',
    description: 'Balanced sweep across every tier',
  },
];

export function getDifficultyOption(id) {
  return DIFFICULTY_OPTIONS.find((opt) => opt.id === id) || DIFFICULTY_OPTIONS[DIFFICULTY_OPTIONS.length - 1];
}

export function formatDifficultyLabel(id) {
  return getDifficultyOption(id).title;
}
