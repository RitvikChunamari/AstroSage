import test from 'node:test';
import assert from 'node:assert/strict';

import {
  createInitialTurnContext,
  reduceTurnEvent,
  canAcceptSpeechTrigger,
} from '../src/audio/turnState.js';
import {
  resampleFloat32,
  float32ToInt16,
  FrameChunker,
} from '../src/audio/pcm.js';

test('voice barge-in transitions SPEAKING to RECORDING cleanly while stale interrupted/audio_done stay fenced', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'MIC_STARTED' });
  assert.equal(ctx.appState, 'LISTENING');

  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 1 });
  assert.equal(ctx.appState, 'SPEAKING');
  assert.equal(ctx.activeAssistantTurnId, 1);

  // Full-duplex default: voice barge-in interrupts AI and moves straight to RECORDING
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_start', barge_in: true });
  assert.equal(ctx.appState, 'RECORDING');
  assert.equal(ctx.recordingTurn, true);
  assert.equal(ctx.ignoredTurnId, 1);

  // Half-duplex opt-out: explicit allowBargeIn: false ignores speech_start while AI talks
  let halfDuplex = createInitialTurnContext();
  halfDuplex = reduceTurnEvent(halfDuplex, { type: 'MIC_STARTED' });
  halfDuplex = reduceTurnEvent(halfDuplex, { type: 'transcript_start', turn_id: 1 });
  halfDuplex = reduceTurnEvent(halfDuplex, { type: 'vad_state', state: 'speech_start', barge_in: true, allowBargeIn: false });
  assert.equal(halfDuplex.appState, 'SPEAKING');
  assert.equal(halfDuplex.recordingTurn, false);

  // Explicit Stop button interrupts half-duplex AI and returns to LISTENING
  halfDuplex = reduceTurnEvent(halfDuplex, { type: 'LOCAL_INTERRUPT' });
  assert.equal(halfDuplex.appState, 'LISTENING');
  assert.equal(halfDuplex.ignoredTurnId, 1);

  // Stale interrupted confirmation arrives for turn 1 while user is STILL recording
  ctx = reduceTurnEvent(ctx, { type: 'interrupted', turn_id: 1 });
  assert.equal(ctx.appState, 'RECORDING');
  assert.equal(ctx.recordingTurn, true);

  // User finishes speaking -> PROCESSING
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_end', reason: 'silence' });
  assert.equal(ctx.appState, 'PROCESSING');
  assert.equal(ctx.recordingTurn, false);

  // Late interrupted or audio_done for turn 1 must NEVER drop PROCESSING back to LISTENING
  ctx = reduceTurnEvent(ctx, { type: 'interrupted', turn_id: 1 });
  assert.equal(ctx.appState, 'PROCESSING');
  ctx = reduceTurnEvent(ctx, { type: 'audio_done', turn_id: 1 });
  assert.equal(ctx.appState, 'PROCESSING');
});

test('stale transcript_start from cancelled turn is dropped once explicit interrupt starts a new turn', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'MIC_STARTED' });
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 2 });
  ctx = reduceTurnEvent(ctx, { type: 'LOCAL_INTERRUPT' });
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_start', barge_in: false });
  ctx = reduceTurnEvent(ctx, { type: 'interrupted', turn_id: 2 });

  // Stale turn_id <= ignoredTurnId must be ignored
  const afterStale = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 2 });
  assert.equal(afterStale.appState, 'RECORDING');

  // Turn 3 after speech_end must advance to SPEAKING
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_end', reason: 'silence' });
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 3 });
  assert.equal(ctx.appState, 'SPEAKING');
  assert.equal(ctx.activeAssistantTurnId, 3);
});

test('full-duplex mic stays active during SPEAKING with AEC while muting only during PROCESSING or half-duplex opt-out', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'MIC_STARTED' });
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1000, isPlayingAudio: false, echoGuardMs: 300 }),
    true
  );

  // Blocked while processing user speech
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_start' });
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_end', reason: 'silence' });
  assert.equal(ctx.appState, 'PROCESSING');
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1050, isPlayingAudio: false, echoGuardMs: 300 }),
    false
  );

  // Full-duplex enabled (default): mic streams during SPEAKING & SPEAKING_TAIL for hands-free barge-in
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 1 });
  assert.equal(ctx.appState, 'SPEAKING');
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1100, isPlayingAudio: true, allowBargeIn: true, echoGuardMs: 300 }),
    true
  );
  // Half-duplex opt-out (manual or externalPlaying): mic stays muted
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1100, isPlayingAudio: true, allowBargeIn: false, echoGuardMs: 300 }),
    false
  );

  ctx = reduceTurnEvent(ctx, { type: 'audio_done', turn_id: 1, isPlayingAudio: true });
  assert.equal(ctx.appState, 'SPEAKING_TAIL');
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1200, isPlayingAudio: true, allowBargeIn: true, echoGuardMs: 300 }),
    true
  );
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 1200, isPlayingAudio: true, allowBargeIn: false, echoGuardMs: 300 }),
    false
  );

  // Playback drains -> returns to LISTENING; half-duplex enforces 300ms echo guard, full-duplex stays ready
  ctx = reduceTurnEvent(ctx, { type: 'PLAYBACK_ENDED', now: 2000, drained: true });
  assert.equal(ctx.appState, 'LISTENING');
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 2150, isPlayingAudio: false, allowBargeIn: false, echoGuardMs: 300 }),
    false
  );
  assert.equal(
    canAcceptSpeechTrigger(ctx, { now: 2350, isPlayingAudio: false, allowBargeIn: false, echoGuardMs: 300 }),
    true
  );
});

test('audio_done after queue already drained immediately restores LISTENING and blocks stray binary audio after manual Stop', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'MIC_STARTED' });
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 1 });
  assert.equal(ctx.acceptingAudio, true);

  // Queue drained before audio_done arrived (or 0 audio chunks)
  ctx = reduceTurnEvent(ctx, { type: 'audio_done', turn_id: 1, isPlayingAudio: false });
  assert.equal(ctx.appState, 'LISTENING');
  assert.equal(ctx.acceptingAudio, false);

  // Manual Stop during turn 2 ignores further binary audio
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 2 });
  assert.equal(ctx.acceptingAudio, true);
  ctx = reduceTurnEvent(ctx, { type: 'LOCAL_INTERRUPT' });
  assert.equal(ctx.appState, 'LISTENING');
  assert.equal(ctx.acceptingAudio, false);
});

test('speech_discarded and speech_rejected cleanly reset recording flag to LISTENING', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'MIC_STARTED' });
  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_start', barge_in: false });
  assert.equal(ctx.appState, 'RECORDING');

  ctx = reduceTurnEvent(ctx, { type: 'vad_state', state: 'speech_discarded' });
  assert.equal(ctx.appState, 'LISTENING');
  assert.equal(ctx.recordingTurn, false);
});

test('resampleFloat32 + FrameChunker produces 16kHz Int16 512-sample frames cleanly', () => {
  const inRate = 48000;
  const inSamples = new Float32Array(1440); // 30ms @ 48kHz -> 480 samples @ 16kHz
  for (let i = 0; i < inSamples.length; i++) {
    inSamples[i] = 0.5 * Math.sin((2 * Math.PI * 440 * i) / inRate);
  }
  const resampled = resampleFloat32(inSamples, inRate, 16000);
  assert.equal(resampled.length, 480);

  const pcm = float32ToInt16(resampled);
  assert.equal(pcm.length, 480);
  assert.ok(pcm instanceof Int16Array);

  const chunker = new FrameChunker(512);
  const frames1 = chunker.push(new Int16Array(128).fill(100));
  assert.equal(frames1.length, 0);
  const frames2 = chunker.push(new Int16Array(512).fill(200));
  assert.equal(frames2.length, 1);
  assert.equal(frames2[0].length, 512);
});

test('LOCAL_TEXT_QUERY and LOCAL_START_MANUAL_RECORDING fence off stale chunks from previous turn', () => {
  let ctx = createInitialTurnContext();
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 4 });
  assert.equal(ctx.appState, 'SPEAKING');

  // Sending a follow-up text query immediately bumps ignoredTurnId past turn 4
  ctx = reduceTurnEvent(ctx, { type: 'LOCAL_TEXT_QUERY' });
  assert.equal(ctx.appState, 'PROCESSING');
  assert.equal(ctx.ignoredTurnId, 4);

  // Late audio_done for turn 4 must be ignored so turn 5 doesn't lose PROCESSING
  ctx = reduceTurnEvent(ctx, { type: 'audio_done', turn_id: 4, isPlayingAudio: false });
  assert.equal(ctx.appState, 'PROCESSING');

  // Starting manual recording during turn 5 bumps ignoredTurnId cleanly too
  ctx = reduceTurnEvent(ctx, { type: 'transcript_start', turn_id: 5 });
  assert.equal(ctx.appState, 'SPEAKING');
  ctx = reduceTurnEvent(ctx, { type: 'LOCAL_START_MANUAL_RECORDING' });
  assert.equal(ctx.appState, 'RECORDING');
  assert.equal(ctx.ignoredTurnId, 5);
});
