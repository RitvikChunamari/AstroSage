"""CPU-only speech evidence and streaming Silero VAD session state."""
from collections import deque
from functools import lru_cache
from pathlib import Path
import re
import numpy as np
import onnxruntime as ort

SAMPLE_RATE = 16000
FRAME_SAMPLES = 512
FRAME_MS = 32

_STANDALONE_SHORT_TURNS = frozenset({
    'hi', 'hello', 'hey', 'hiya', 'howdy',
    'thanks', 'thank', 'okay', 'ok', 'yes', 'yeah', 'yep', 'no', 'nope',
    'bye', 'goodbye', 'stop', 'wait', 'cool', 'nice', 'great', 'sure',
    'thank you', 'good morning', 'good afternoon', 'good evening', 'got it',
})

_INCOMPLETE_TRAILING_WORDS = frozenset({
    # Conjunctions and clause connectors
    'and', 'or', 'but', 'so', 'because', 'since', 'while', 'if', 'although', 'though',
    'unless', 'until', 'whereas', 'whether', 'than', 'that', 'which', 'who', 'whom', 'whose',
    # Prepositions
    'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'about', 'into', 'through',
    'during', 'before', 'after', 'above', 'below', 'between', 'under', 'over', 'around', 'near',
    # Articles, determiners, quantifiers
    'the', 'a', 'an', 'this', 'these', 'those', 'my', 'your', 'his', 'her', 'its', 'our', 'their',
    'some', 'any', 'every', 'each', 'all', 'both', 'few', 'many', 'much', 'more', 'most',
    # Auxiliaries and modals waiting for main predicate/object
    'is', 'are', 'am', 'was', 'were', 'be', 'been', 'being',
    'have', 'has', 'had', 'do', 'does', 'did',
    'will', 'would', 'can', 'could', 'shall', 'should', 'may', 'might', 'must',
    # Openers/fillers that almost always precede a topic
    'uh', 'um', 'er', 'erm', 'well', 'like', 'tell', 'explain', 'describe', 'show', 'give', 'mean',
})

_WORD_RE = re.compile(r"[a-zA-Z0-9']+")


def is_complete_spoken_turn(text: str) -> bool:
    """Return True if a transcript reads like a finished turn safe for early Smart-Turn commit."""
    cleaned = (text or '').strip()
    if not cleaned:
        return False
    words = [w.lower() for w in _WORD_RE.findall(cleaned)]
    if not words:
        return False
    joined = ' '.join(words)
    if joined in _STANDALONE_SHORT_TURNS:
        return True
    if words[-1] in _INCOMPLETE_TRAILING_WORDS:
        return False
    # Hold very short 1-2 word non-greeting fragments (e.g. "what about", "why do", "black") for patient continuation.
    if len(words) < 3:
        return False
    # Incomplete question starters like "what happens if" or "tell me what"
    if len(words) <= 3 and words[0] in {'tell', 'explain', 'what', 'why', 'how', 'when', 'where', 'who'} and words[-1] in _INCOMPLETE_TRAILING_WORDS:
        return False
    return True


@lru_cache(maxsize=1)
def detector():
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(str(Path(__file__).parent / 'models/silero_vad.onnx'),
                               sess_options=opts, providers=['CPUExecutionProvider'])


def _onnx_frame_prob(session, context, state, block):
    samples = np.concatenate((context, block), axis=1)
    output, new_state = session.run(None, {'input': samples, 'state': state, 'sr': np.array(SAMPLE_RATE, np.int64)})
    return float(output.squeeze()), new_state, block[:, -64:]


def speech_evidence(audio):
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim != 1 or not 3200 <= len(audio) <= SAMPLE_RATE * 60 or not np.isfinite(audio).all():
        return {'valid': False, 'speech': False, 'seconds': 0., 'peak_probability': 0.}
    # Reject digital silence without loading the network; retain very quiet speech.
    if np.max(np.abs(audio)) < 1e-5:
        return {'valid': True, 'speech': False, 'seconds': 0., 'peak_probability': 0.}
    state = np.zeros((2, 1, 128), np.float32)
    context = np.zeros((1, 64), np.float32)
    probabilities = []
    session = detector()
    for start in range(0, len(audio), FRAME_SAMPLES):
        block = np.pad(audio[start:start + FRAME_SAMPLES], (0, max(0, start + FRAME_SAMPLES - len(audio))))[None, :]
        prob, state, context = _onnx_frame_prob(session, context, state, block)
        probabilities.append(prob)
    probabilities = np.asarray(probabilities)
    # Count speech evidence, not total clip length (which includes pauses).
    # Softened to 0.30 so breathier or softer dysarthric speech still registers while noise stays rejected.
    seconds = float(np.count_nonzero(probabilities >= .30) * .032)
    return {'valid': True, 'speech': seconds >= .096, 'seconds': seconds,
            'peak_probability': float(probabilities.max(initial=0))}


class StreamingSileroVAD:
    """Stateful per-connection streaming VAD using bundled 16kHz Silero ONNX."""

    def __init__(
        self,
        *,
        pause_mode='normal',
        ai_speaking=False,
        allow_barge_in=True,
        manual=False,
        silence_duration_ms=None,
        prefix_padding_frames=10,
        max_utterance_ms=55000,
        speech_threshold=0.42,
        release_threshold=0.30,
        strong_resume_threshold=0.65,
        barge_in_threshold=0.78,
        barge_in_rms_threshold=0.028,
        onset_frames_normal=3,
        onset_frames_barge_in=6,
        prob_fn=None,
    ):
        self.frame_samples = FRAME_SAMPLES
        self.frame_ms = FRAME_MS
        self.prefix_padding_frames = prefix_padding_frames
        self.max_utterance_ms = max_utterance_ms
        self.speech_threshold = speech_threshold
        self.release_threshold = release_threshold
        self.strong_resume_threshold = strong_resume_threshold
        self.barge_in_threshold = barge_in_threshold
        self.barge_in_rms_threshold = barge_in_rms_threshold
        self.onset_frames_normal = onset_frames_normal
        self.onset_frames_barge_in = onset_frames_barge_in
        self.prob_fn = prob_fn
        self._explicit_silence_ms = silence_duration_ms

        self.pause_mode = pause_mode
        self.ai_speaking = bool(ai_speaking)
        self.allow_barge_in = bool(allow_barge_in)
        self.manual = bool(manual)
        self.silence_duration_ms = self._resolve_silence_ms(pause_mode)

        self._session = None if prob_fn is not None else detector()
        self._state = np.zeros((2, 1, 128), np.float32)
        self._context = np.zeros((1, 64), np.float32)

        self._pending = np.zeros(0, dtype=np.float32)
        self._pre_roll = deque(maxlen=14 if pause_mode == 'patient' else self.prefix_padding_frames)
        self._utterance_frames = []
        self._last_active_index = 0
        self.speaking = False
        self._manual_recording = False
        self._onset_count = 0
        self._resume_streak = 0
        self._silence_ms = 0
        self._utterance_ms = 0
        self._speculated_active_index = None

    def _resolve_silence_ms(self, pause_mode):
        if self._explicit_silence_ms is not None:
            return int(self._explicit_silence_ms)
        return 2200 if pause_mode == 'patient' else 320

    def set_options(self, *, pause_mode=None, ai_speaking=None, allow_barge_in=None, manual=None):
        if pause_mode is not None:
            self.pause_mode = pause_mode
            self.silence_duration_ms = self._resolve_silence_ms(pause_mode)
            target_preroll = 14 if pause_mode == 'patient' else self.prefix_padding_frames
            if self._pre_roll.maxlen != target_preroll:
                self._pre_roll = deque(self._pre_roll, maxlen=target_preroll)
        if allow_barge_in is not None:
            self.allow_barge_in = bool(allow_barge_in)
        if ai_speaking is not None:
            was_speaking = self.ai_speaking
            self.ai_speaking = bool(ai_speaking)
            if was_speaking != self.ai_speaking and not self.allow_barge_in:
                self.reset_turn(clear_vad_state=True, clear_pending=True)
        if manual is not None:
            self.manual = bool(manual)
            if not self.manual:
                self._manual_recording = False

    def start_manual_activity(self):
        self.reset_turn(clear_pending=False)
        self._manual_recording = True
        self.speaking = True
        return {'type': 'speech_start', 'barge_in': bool(self.ai_speaking)}

    def reset_turn(self, *, clear_vad_state=True, clear_pending=True):
        self.speaking = False
        self._manual_recording = False
        self._utterance_frames = []
        self._last_active_index = 0
        self._onset_count = 0
        self._resume_streak = 0
        self._silence_ms = 0
        self._utterance_ms = 0
        self._speculated_active_index = None
        if clear_pending:
            self._pending = np.zeros(0, dtype=np.float32)
            self._pre_roll.clear()
        if clear_vad_state:
            self._state = np.zeros((2, 1, 128), np.float32)
            self._context = np.zeros((1, 64), np.float32)

    def _frame_probability(self, frame):
        if self.prob_fn is not None:
            return float(self.prob_fn(frame))
        if np.max(np.abs(frame)) < 1e-6:
            return 0.0
        block = frame[None, :]
        prob, self._state, self._context = _onnx_frame_prob(self._session, self._context, self._state, block)
        return prob

    def _finalize_audio(self, *, reason):
        frames = self._utterance_frames
        if reason == 'silence' and frames:
            # Keep ~256ms trailing context after the last voiced frame without holding long silence tails.
            end_idx = min(len(frames), self._last_active_index + 8)
            frames = frames[:end_idx]
        if not frames:
            self.reset_turn(clear_pending=False)
            return None
        audio = np.concatenate(frames).astype(np.float32, copy=False)
        self.reset_turn(clear_pending=False)
        if reason == 'manual':
            if len(audio) < 1024:
                return None
            if len(audio) < 3200:
                audio = np.pad(audio, (0, 3200 - len(audio)))
        elif len(audio) < 3200:
            return {'type': 'speech_discarded'}
        return {'type': 'speech_end', 'audio': audio, 'reason': reason}

    def force_commit(self):
        if not self._utterance_frames and len(self._pending) == 0:
            self.reset_turn()
            return None
        frames = list(self._utterance_frames)
        if len(self._pending) > 0:
            frames.append(self._pending.copy())
        self._utterance_frames = frames
        self._last_active_index = len(frames)
        result = self._finalize_audio(reason='manual')
        self.reset_turn()
        if result and result['type'] == 'speech_end':
            return result
        return None

    def take_speculative_snapshot(self, min_silence_ms=384, min_voiced_frames=8):
        """Non-destructively snapshot buffered patient speech once per pause stretch."""
        if (
            self.manual
            or self.pause_mode != 'patient'
            or not self.speaking
            or self.ai_speaking
            or self._last_active_index < min_voiced_frames
            or self._silence_ms < min_silence_ms
            or self._speculated_active_index == self._last_active_index
        ):
            return None
        end_idx = min(len(self._utterance_frames), self._last_active_index + 8)
        frames = self._utterance_frames[:end_idx]
        if not frames:
            return None
        audio = np.concatenate(frames).astype(np.float32, copy=True)
        if len(audio) < 3200:
            return None
        self._speculated_active_index = self._last_active_index
        return audio, int(self._last_active_index)

    def commit_speculative_turn(self, expected_active_index, min_silence_ms=384):
        """Commit an open patient-mode utterance early only if no new speech arrived."""
        if (
            self.manual
            or not self.speaking
            or self.ai_speaking
            or self._last_active_index != expected_active_index
            or self._silence_ms < min_silence_ms
        ):
            return None
        return self._finalize_audio(reason='silence')

    def _step_frame(self, frame):
        events = []
        if self.ai_speaking and not self.allow_barge_in:
            if self.speaking or self._onset_count or self._pre_roll:
                self.reset_turn(clear_vad_state=False, clear_pending=False)
                self._pre_roll.clear()
            return events

        if self.manual:
            if not self._manual_recording:
                self._pre_roll.append(frame)
                return events
            self._utterance_frames.append(frame)
            self._utterance_ms += self.frame_ms
            if self._utterance_ms >= self.max_utterance_ms:
                committed = self._finalize_audio(reason='max_duration')
                if committed:
                    events.append(committed)
            return events

        rms = float(np.sqrt(np.mean(frame * frame)))
        prob = self._frame_probability(frame)

        is_patient = self.pause_mode == 'patient'
        eff_speech_thresh = min(self.speech_threshold, 0.34) if is_patient else self.speech_threshold
        eff_release_thresh = min(self.release_threshold, 0.22) if is_patient else self.release_threshold
        eff_onset_normal = min(self.onset_frames_normal, 2) if is_patient else self.onset_frames_normal

        if not self.speaking:
            self._pre_roll.append(frame)
            thresh = self.barge_in_threshold if self.ai_speaking else eff_speech_thresh
            rms_ok = rms >= self.barge_in_rms_threshold if self.ai_speaking else rms >= 1e-4
            need = self.onset_frames_barge_in if self.ai_speaking else eff_onset_normal
            if prob >= thresh and rms_ok:
                self._onset_count += 1
                if self._onset_count >= need:
                    self.speaking = True
                    self._utterance_frames = list(self._pre_roll)
                    self._pre_roll.clear()
                    self._last_active_index = len(self._utterance_frames)
                    self._silence_ms = 0
                    self._utterance_ms = len(self._utterance_frames) * self.frame_ms
                    self._onset_count = 0
                    self._resume_streak = 0
                    events.append({'type': 'speech_start', 'barge_in': bool(self.ai_speaking)})
            else:
                self._onset_count = 0
            return events

        self._utterance_frames.append(frame)
        self._utterance_ms += self.frame_ms

        if prob >= eff_release_thresh:
            self._resume_streak += 1
            if self._resume_streak >= 2 or prob >= self.strong_resume_threshold:
                self._silence_ms = 0
                self._last_active_index = len(self._utterance_frames)
        else:
            self._resume_streak = 0
            self._silence_ms += self.frame_ms

        if self._silence_ms >= self.silence_duration_ms:
            committed = self._finalize_audio(reason='silence')
            if committed:
                events.append(committed)
        elif self._utterance_ms >= self.max_utterance_ms:
            committed = self._finalize_audio(reason='max_duration')
            if committed:
                events.append(committed)

        return events

    def process_float32(self, samples):
        arr = np.asarray(samples, dtype=np.float32).reshape(-1)
        if len(arr) == 0:
            return []
        self._pending = np.concatenate((self._pending, arr)) if len(self._pending) else arr.copy()
        events = []
        while len(self._pending) >= self.frame_samples:
            frame = self._pending[:self.frame_samples]
            self._pending = self._pending[self.frame_samples:]
            events.extend(self._step_frame(frame))
        return events

    def process_pcm16(self, chunk_bytes):
        valid_len = len(chunk_bytes) - (len(chunk_bytes) % 2)
        if valid_len <= 0:
            return []
        samples = np.frombuffer(chunk_bytes[:valid_len], dtype='<i2').astype(np.float32) / 32768.0
        return self.process_float32(samples)

