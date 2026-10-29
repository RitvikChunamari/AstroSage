"""CPU-only speech evidence. No speaker identity or distance is inferred."""
from pathlib import Path
from functools import lru_cache
import numpy as np
import onnxruntime as ort

@lru_cache(maxsize=1)
def detector():
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(str(Path(__file__).parent / 'models/silero_vad.onnx'),
                               sess_options=opts, providers=['CPUExecutionProvider'])

def speech_evidence(audio):
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim != 1 or not 3200 <= len(audio) <= 16000 * 60 or not np.isfinite(audio).all():
        return {'valid': False, 'speech': False, 'seconds': 0., 'peak_probability': 0.}
    # Reject digital silence without loading the network; retain very quiet speech.
    if np.max(np.abs(audio)) < 1e-5:
        return {'valid': True, 'speech': False, 'seconds': 0., 'peak_probability': 0.}
    state = np.zeros((2, 1, 128), np.float32)
    context = np.zeros((1, 64), np.float32)
    probabilities = []
    session = detector()
    for start in range(0, len(audio), 512):
        block = np.pad(audio[start:start+512], (0, max(0, start+512-len(audio))))[None, :]
        samples = np.concatenate((context, block), axis=1)
        output, state = session.run(None, {'input': samples, 'state': state, 'sr': np.array(16000, np.int64)})
        probabilities.append(float(output.squeeze()))
        context = block[:, -64:]
    probabilities = np.asarray(probabilities)
    # Count speech evidence, not total clip length (which includes pauses).
    seconds = float(np.count_nonzero(probabilities >= .35) * .032)
    return {'valid': True, 'speech': seconds >= .128, 'seconds': seconds,
            'peak_probability': float(probabilities.max(initial=0))}
