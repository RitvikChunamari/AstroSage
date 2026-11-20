export const DEFAULT_VOICE_CHARACTER_ID = 'experienced_astrophysicist';

export const VOICE_CHARACTER_PRESETS = [
  {
    id: 'experienced_astrophysicist',
    name: 'Experienced Astrophysicist',
    badge: 'Thoughtful Documentary Narrator',
    description: 'Warm, measured baritone with contemplative pacing and vivid cosmic perspective.',
    sampleQuote: 'Hi, I am AstroSage.',
  },
  {
    id: 'cosmic_expert',
    name: 'Cosmic Expert',
    badge: 'Energetic Science Communicator',
    description: 'Vibrant, commanding baritone with lively physics analogies and engaging cadence.',
    sampleQuote: 'Hi, I am AstroSage.',
  },
  {
    id: 'astrosage',
    name: 'AstroSage Live',
    badge: 'Warm Live Conversational Guide',
    description: 'Warm, grounded live guide with calm conversational cadence and natural clarity.',
    sampleQuote: 'Hi, I am AstroSage.',
  },
  {
    id: 'astrosage_classic',
    name: 'AstroSage Classic',
    badge: 'Warm Classic Narrator',
    description: 'The original warm planetarium guide voice with steady, clear narration.',
    sampleQuote: 'Hi, I am AstroSage.',
  },
];

export function normalizeVoiceCharacterId(characterId) {
  return VOICE_CHARACTER_PRESETS.some((item) => item.id === characterId)
    ? characterId
    : DEFAULT_VOICE_CHARACTER_ID;
}

export function getVoiceCharacterPreset(characterId) {
  return (
    VOICE_CHARACTER_PRESETS.find((item) => item.id === characterId) ||
    VOICE_CHARACTER_PRESETS[0]
  );
}
