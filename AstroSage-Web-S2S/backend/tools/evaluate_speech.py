"""Local enrollment split and baseline/candidate evaluation; never trains implicitly."""
import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import soundfile as sf
from speech_samples import sample_root


def words(text):
    return re.findall(r"[\w]+(?:'[\w]+)?", text.lower())

def errors(reference, hypothesis):
    a, b = words(reference), words(hypothesis)
    previous = list(range(len(b)+1))
    for i, left in enumerate(a, 1):
        current = [i]
        for j, right in enumerate(b, 1):
            current.append(min(current[-1]+1, previous[j]+1, previous[j-1]+(left != right)))
        previous = current
    return previous[-1], len(a)


def prepare(root, destination):
    if destination.exists():
        raise ValueError('Split already exists. Keep the same held-out set for comparisons.')
    samples = []
    for metadata in sorted(root.glob('*/metadata.json')):
        row = json.loads(metadata.read_text())
        if row.get('consent') is not True: continue
        row['id'] = metadata.parent.name
        row['sha256'] = hashlib.sha256((metadata.parent/'audio.wav').read_bytes()).hexdigest()
        samples.append(row)
    sessions = sorted({row['session'] for row in samples})
    if len(sessions) < 2:
        raise ValueError('Collect at least two separate recording sessions before splitting. More varied sessions are preferable.')
    random.Random(2026).shuffle(sessions)
    held_out = set(sessions[:max(1, len(sessions)//5)])
    manifest = {'version':1, 'samples':[{**row,'split':'eval' if row['session'] in held_out else 'train'} for row in samples]}
    destination.write_text(json.dumps(manifest, indent=2))
    return {'train': sum(row['split']=='train' for row in manifest['samples']), 'eval':sum(row['split']=='eval' for row in manifest['samples'])}


def evaluate(root, manifest):
    from stt import recognize_audio, MODEL_NAME
    rows = []
    for item in json.loads(manifest.read_text())['samples']:
        if item['split'] != 'eval': continue
        if not re.fullmatch(r'[a-f0-9-]{36}', item['id']): raise ValueError('Invalid sample ID')
        path = root/item['id']/'audio.wav'
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Evaluation audio changed after split creation')
        audio, sr = sf.read(path, dtype='float32')
        if sr != 16000 or audio.ndim != 1: raise ValueError('Expected 16 kHz mono WAV')
        result = recognize_audio(audio, manual=True)
        distance, count = errors(item['transcript'], result.text)
        rows.append({'id':item['id'],'status':result.status,'reference':item['transcript'],
                     'hypothesis':result.text,'word_errors':distance,'reference_words':count})
    total = sum(row['reference_words'] for row in rows)
    return {'model':MODEL_NAME,'samples':rows,'wer':sum(r['word_errors'] for r in rows)/total if total else None,
            'review_or_rejection_rate':sum(r['status']!='accepted' for r in rows)/len(rows) if rows else None,
            'note':'Speaker-specific evaluation, not a clinical or general severe-dysarthria accuracy claim.'}

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','evaluate'])
    parser.add_argument('--samples',type=Path,default=sample_root())
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=prepare(args.samples,args.manifest) if args.action=='prepare' else evaluate(args.samples,args.manifest)
    serialized=json.dumps(result,indent=2)
    if args.output: args.output.write_text(serialized+'\n')
    print(serialized)
