import React from 'react';
import { UserCheck, Sparkles, Volume2 } from 'lucide-react';

export default function CharacterSelector({ characters, activeCharacter, onSelect }) {
  const defaultList = [
    { id: 'celeste', name: 'Celeste', tagline: 'Soulful & Empathetic' },
    { id: 'orion', name: 'Orion', tagline: 'Cinematic Storyteller' },
    { id: 'nova', name: 'Nova', tagline: 'Vibrant & Playful' }
  ];

  const list = characters && characters.length > 0 ? characters : defaultList;

  return (
    <div className="flex items-center gap-1.5 p-1 rounded-full bg-black/40 border border-white/10 backdrop-blur-2xl">
      {list.map((char) => {
        const isActive = activeCharacter === char.id;
        return (
          <button
            key={char.id}
            onClick={() => onSelect(char.id)}
            className={`px-3 py-1 rounded-full text-xs font-mono transition-all duration-300 flex items-center gap-1.5 ${
              isActive
                ? 'bg-cyan-500/20 border border-cyan-400/50 text-cyan-300 shadow-sm shadow-cyan-500/20 font-semibold'
                : 'text-gray-400 hover:text-gray-200 hover:bg-white/5 border border-transparent'
            }`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-cyan-400 animate-pulse' : 'bg-gray-600'}`} />
            <span>{char.name}</span>
          </button>
        );
      })}
    </div>
  );
}
