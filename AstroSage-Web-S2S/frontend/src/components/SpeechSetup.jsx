import React, { useEffect, useRef, useState } from 'react';
import { bindDialogLightDismiss } from './dialogLightDismiss';

export default function SpeechSetup({ onClose }) {
  const dialog = useRef(null);
  const capture = useRef(null);
  const samples = useRef([]);
  const session = useRef(crypto.randomUUID());
  const [consent, setConsent] = useState(false);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [audio, setAudio] = useState(null);
  const [preview, setPreview] = useState('');
  const [transcript, setTranscript] = useState('');
  const [notice, setNotice] = useState('');
  const stopTracks = () => {
    const current = capture.current;
    if (!current) return;
    clearTimeout(current.timer);
    current.stream.getTracks().forEach(track => track.stop());
    current.processor.disconnect();
    current.context.close();
    capture.current = null;
  };
  useEffect(() => {
    const previous = document.activeElement;
    const dlg = dialog.current;
    dlg.showModal();
    const unbind = bindDialogLightDismiss(dlg, onClose);
    return () => {
      unbind();
      stopTracks();
      previous?.focus();
    };
  }, [onClose]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);
  const stop = () => {
    stopTracks();
    setRecording(false);
    const length = samples.current.reduce((sum, item) => sum + item.length, 0);
    const combined = new Float32Array(length);
    let offset = 0;
    for (const item of samples.current) { combined.set(item, offset); offset += item.length; }
    setAudio(combined);
    // Local WAV preview only; no recording leaves this browser until Save.
    const wav = new ArrayBuffer(44 + length * 2); const view = new DataView(wav);
    const text = (at, value) => [...value].forEach((char, i) => view.setUint8(at+i, char.charCodeAt(0)));
    text(0,'RIFF'); view.setUint32(4,36+length*2,true); text(8,'WAVE'); text(12,'fmt ');
    view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,1,true);
    view.setUint32(24,16000,true); view.setUint32(28,32000,true); view.setUint16(32,2,true); view.setUint16(34,16,true);
    text(36,'data'); view.setUint32(40,length*2,true);
    combined.forEach((value,i) => view.setInt16(44+i*2,Math.max(-1,Math.min(1,value))*32767,true));
    setPreview(URL.createObjectURL(new Blob([wav],{type:'audio/wav'})));
  };
  const start = async () => {
    setBusy(true); setNotice('');
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:false,autoGainControl:false}});
      if (!dialog.current?.open) { stream.getTracks().forEach(t=>t.stop()); return; }
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      let context;
      try {
        context = new AudioCtx({ sampleRate: 16000 });
      } catch {
        context = new AudioCtx();
      }
      if (context.state === 'suspended') await context.resume();
      const processor = context.createScriptProcessor(1024,1,1);
      samples.current = []; setAudio(null); setPreview('');
      processor.onaudioprocess = event => {
        const raw = event.inputBuffer.getChannelData(0);
        if (context.sampleRate && context.sampleRate !== 16000) {
          const ratio = context.sampleRate / 16000;
          const outLen = Math.floor(raw.length / ratio);
          const resampled = new Float32Array(outLen);
          for (let i = 0; i < outLen; i++) {
            const pos = i * ratio;
            const idx = Math.floor(pos);
            const frac = pos - idx;
            const s0 = raw[idx];
            const s1 = idx + 1 < raw.length ? raw[idx + 1] : s0;
            resampled[i] = s0 + (s1 - s0) * frac;
          }
          samples.current.push(resampled);
        } else {
          samples.current.push(new Float32Array(raw));
        }
      };
      context.createMediaStreamSource(stream).connect(processor); processor.connect(context.destination);
      capture.current = {stream,context,processor,timer:setTimeout(stop,59000)};
      setRecording(true);
    } catch { stream?.getTracks().forEach(t=>t.stop()); setNotice('Microphone access failed. No sample was saved.'); }
    finally { setBusy(false); }
  };
  const save = async () => {
    setBusy(true); setNotice('');
    try {
      const bytes = new Uint8Array(audio.buffer); let binary = '';
      for (let i=0;i<bytes.length;i+=8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
      const origin = window.location.port === '5173' ? 'http://127.0.0.1:8000' : '';
      const response = await fetch(`${origin}/speech/samples`,{method:'POST',headers:{'Content-Type':'application/json','X-AstroSage-Local':'1'},body:JSON.stringify({consent,session:session.current,transcript,audio:btoa(binary)})});
      const result = await response.json(); if (!response.ok) throw new Error(result.detail || 'Save failed');
      setNotice(`Saved locally in ${result.location}. No model has been trained yet.`);
      setAudio(null); setPreview(''); setTranscript('');
    } catch (error) { setNotice(error.message); }
    finally { setBusy(false); }
  };
  return <dialog ref={dialog} closedby="any" aria-labelledby="speech-setup-title" className="speech-dialog" onCancel={onClose} onClose={onClose}>
    <div className="dialog-heading"><h2 id="speech-setup-title">Personal speech samples</h2><button type="button" className="text-button" onClick={onClose}>Close</button></div>
    <p>Help prepare recognition for one speaker. Record in short, comfortable sessions. An assistant may type the speaker’s intended words; check them together.</p>
    <p>These samples stay on this Mac. Ordinary conversations are never added. This prepares a dataset; it does not train or validate a model.</p>
    <label><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} disabled={recording || busy} /> The speaker agrees to recording and local use for speech personalization and evaluation.</label>
    <p>Suggested prompt: “Tell me about the Moon.” You can use your own words. Keep natural pauses and repetitions.</p>
    <button type="button" className="voice-button" disabled={!consent || busy} onClick={recording ? stop : start}>{recording ? 'Finish recording' : 'Record a sample'}</button>
    {recording && <p role="status">Recording. Take your time; choose Finish recording when ready. Maximum 59 seconds.</p>}
    {preview && <audio controls src={preview} />}
    <label htmlFor="sample-transcript">Accurate transcript of what was said</label>
    <textarea id="sample-transcript" value={transcript} maxLength={4000} rows={4} onChange={e=>setTranscript(e.target.value)} placeholder="Review the recording, then type the words here." />
    <div className="composer-controls"><button type="button" className="voice-button" disabled={!audio || !transcript.trim() || !consent || busy || recording} onClick={save}>Save reviewed sample</button><button type="button" className="text-button" disabled={!audio || busy} onClick={()=>{setAudio(null);setPreview('');setTranscript('');}}>Discard recording</button></div>
    {notice && <p role="status">{notice}</p>}
  </dialog>;
}
