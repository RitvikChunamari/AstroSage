import React, { useRef, useEffect } from 'react';
import { Mic, MicOff, Send, Square } from 'lucide-react';

export default function AcousticDock({ 
  isActive, 
  appState, 
  onToggle, 
  onInterrupt,
  stream, 
  textInput,
  setTextInput,
  onSendText
}) {
  const canvasRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const animFrameRef = useRef(null);

  useEffect(() => {
    if (!isActive || !stream) {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
      const canvas = canvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
      return;
    }

    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      audioContextRef.current = audioCtx;
      const analyser = audioCtx.createAnalyser();
      analyserRef.current = analyser;
      analyser.fftSize = 64;

      const source = audioCtx.createMediaStreamSource(stream);
      source.connect(analyser);

      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');

      const draw = () => {
        animFrameRef.current = requestAnimationFrame(draw);
        analyser.getByteFrequencyData(dataArray);

        ctx.clearRect(0, 0, canvas.width, canvas.height);

        const width = canvas.width;
        const height = canvas.height;
        const barWidth = (width / bufferLength) * 1.5;
        let x = 0;

        for (let i = 0; i < bufferLength; i++) {
          const barHeight = (dataArray[i] / 255) * height * 0.85;

          let fillColor = 'rgba(255, 255, 255, 0.45)';
          if (appState === 'RECORDING') {
            fillColor = 'rgba(244, 63, 94, 0.85)';
          } else if (appState === 'SPEAKING' || appState === 'SPEAKING_TAIL') {
            fillColor = 'rgba(52, 211, 153, 0.85)';
          }

          ctx.fillStyle = fillColor;
          ctx.beginPath();
          ctx.roundRect(x, height - Math.max(barHeight, 2), barWidth - 1, Math.max(barHeight, 2), 1.5);
          ctx.fill();

          x += barWidth;
        }
      };

      draw();
    } catch (err) {
      console.error("Dock waveform error:", err);
    }

    return () => {
      if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
      if (audioContextRef.current) audioContextRef.current.close();
    };
  }, [isActive, stream, appState]);

  return (
    <div className="w-full flex items-center gap-2.5 bg-[#0a0b12]/85 border border-white/10 rounded-full p-1.5 pl-2 backdrop-blur-2xl shadow-[0_8px_32px_rgba(0,0,0,0.6)] focus-within:border-cyan-400/40 transition-all">
      {/* Primary Voice Action Button */}
      <button
        type="button"
        onClick={onToggle}
        className={`px-4 py-2 rounded-full font-mono text-xs font-semibold tracking-wider transition-all duration-200 flex items-center gap-2 cursor-pointer shrink-0 ${
          isActive
            ? 'bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/40 shadow-md shadow-rose-500/10'
            : 'bg-white hover:bg-neutral-100 text-black shadow-lg shadow-white/10 active:scale-95'
        }`}
        title={isActive ? "Microphone active — click to disconnect" : "Start Voice Conversation"}
      >
        {isActive ? <MicOff size={14} className="text-rose-400" /> : <Mic size={14} className="text-black" />}
        <span>{isActive ? "MUTE" : "VOICE"}</span>
      </button>

      {/* Mini Precision Waveform Canvas when active */}
      {isActive && (
        <div className="w-20 md:w-24 h-5 flex items-center justify-center shrink-0">
          <canvas
            ref={canvasRef}
            width={96}
            height={20}
            className="w-full h-full opacity-90"
          />
        </div>
      )}

      {isActive && <div className="h-4 w-[1px] bg-white/10 shrink-0" />}

      {/* Unified Text Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (textInput.trim()) {
            onSendText(textInput);
            setTextInput("");
          }
        }}
        className="flex-1 flex items-center gap-2 min-w-0 pr-1"
      >
        <input
          type="text"
          value={textInput}
          onChange={(e) => setTextInput(e.target.value)}
          placeholder={isActive ? "Or type a cosmic question..." : "Ask or explore (e.g. 'Show me Saturn')..."}
          className="flex-1 bg-transparent text-xs md:text-sm text-neutral-100 placeholder-neutral-500 outline-none font-sans px-2"
        />

        {textInput.trim() && (
          <button
            type="submit"
            className="p-1.5 rounded-full bg-cyan-400 hover:bg-cyan-300 text-black transition-all shrink-0 cursor-pointer shadow-sm"
            title="Send query"
          >
            <Send size={13} />
          </button>
        )}
      </form>

      {/* Explicit Stop Button when Assistant is speaking */}
      {(appState === 'SPEAKING' || appState === 'SPEAKING_TAIL') && (
        <button
          type="button"
          onClick={onInterrupt}
          className="px-3 py-1.5 rounded-full font-mono text-[11px] font-semibold tracking-wider bg-rose-600 hover:bg-rose-700 text-white shadow-md flex items-center gap-1.5 animate-pulse shrink-0 cursor-pointer mr-1"
          title="Stop speech"
        >
          <Square size={10} className="fill-current" />
          <span>STOP</span>
        </button>
      )}
    </div>
  );
}
