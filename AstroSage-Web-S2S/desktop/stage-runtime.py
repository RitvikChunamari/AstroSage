"""Create a relocatable, offline Apple Silicon runtime from this project's installed assets."""
from pathlib import Path
import shutil, subprocess, json, os, argparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'desktop' / 'runtime'
OUT.mkdir(exist_ok=True)
EXISTING_APP_RUNTIME = Path.home() / 'Applications' / 'AstroSage.app' / 'Contents' / 'Resources' / 'runtime'


def copytree(src, dest, replace=False):
    if dest.exists():
        if not replace:
            return
        shutil.rmtree(dest)
    print(f'Bundling {src.name} -> {dest.name}', flush=True)
    shutil.copytree(src, dest, symlinks=False, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))


def _latest_hf_snapshot(repo_dir: str, required_file: str = 'config.json') -> Path | None:
    base = Path.home() / '.cache' / 'huggingface' / 'hub' / repo_dir / 'snapshots'
    if not base.is_dir():
        return None
    snaps = sorted((p for p in base.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)
    for snap in snaps:
        if (snap / required_file).exists() or any(snap.glob('*.safetensors')) or any(snap.glob('*.npz')):
            return snap
    return snaps[0] if snaps else None


def _bundle_model_dir(name: str, hf_repo: str | None, required_file: str, prefer_existing_app: bool = False):
    target = OUT / name
    app_candidate = EXISTING_APP_RUNTIME / name
    hf_candidate = _latest_hf_snapshot(hf_repo, required_file=required_file) if hf_repo else None

    if prefer_existing_app and app_candidate.is_dir() and (app_candidate / required_file).exists():
        src = app_candidate
    elif hf_candidate and hf_candidate.is_dir():
        src = hf_candidate
    elif app_candidate.is_dir() and (app_candidate / required_file).exists():
        src = app_candidate
    elif target.is_dir() and (target / required_file).exists():
        print(f'Reusing already-staged {name}', flush=True)
        return
    else:
        raise RuntimeError(f'Missing offline model directory for {name} (checked HF {hf_repo} and {app_candidate})')

    if target.resolve() == src.resolve():
        return
    copytree(src, target, replace=True)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--keep-python', action='store_true', help='Skip rebuilding relocatable Python framework if already present.')
args = parser.parse_args()

source_python = Path('/Library/Frameworks/Python.framework/Versions/3.14')
python = OUT / 'python'
venv_site = ROOT / 'backend/venv/lib/python3.14/site-packages'
target_site = python / 'lib/python3.14/site-packages'
if not (args.keep_python and (python / 'bin/python3.14').is_file()):
    if not python.exists():
        python.mkdir()
        shutil.copy2(source_python / 'Python', python / 'Python')
        (python / 'bin').mkdir()
        shutil.copy2(source_python / 'bin/python3.14', python / 'bin/python3.14')
        copytree(source_python / 'lib', python / 'lib')
        shutil.rmtree(target_site)
        copytree(venv_site, target_site)
    else:
        if target_site.exists():
            shutil.rmtree(target_site)
        copytree(venv_site, target_site)

    copytree(source_python / 'Resources/Python.app', python / 'Resources/Python.app')
    # Relocate every non-system Python dependency and re-sign edited Mach-O files.
    magic = {b'\xcf\xfa\xed\xfe', b'\xce\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca'}
    external = []
    count = 0
    for file in python.rglob('*'):
        if not file.is_file():
            continue
        with file.open('rb') as f:
            if f.read(4) not in magic:
                continue
        info = subprocess.check_output(['otool', '-L', str(file)], text=True)
        changes = []
        for line in info.splitlines():
            if not line.startswith('\t'):
                continue
            dep = line.strip().split(' (')[0]
            if dep.startswith('/') and Path(dep).name == file.name:
                continue  # A dylib's install-name is an identity, not a dependency.
            if dep.startswith(str(source_python)):
                target = python / Path(dep).relative_to(source_python)
                replacement = '@loader_path/' + os.path.relpath(target, file.parent)
                changes.extend(['-change', dep, replacement])
            elif dep.startswith('/') and not dep.startswith(('/System/', '/usr/lib/')):
                external.append((str(file.relative_to(OUT)), dep))
        if changes:
            subprocess.run(['install_name_tool', *changes, str(file)], check=True, capture_output=True)
            subprocess.run(['codesign', '--force', '--sign', '-', str(file)], check=True, capture_output=True)
        count += 1
    print('Audited Mach-O files:', count, 'external:', external, flush=True)
    if external:
        raise RuntimeError(f'Unbundled native dependencies: {external}')

# Package current source only, never developer conversation caches or work files.
backend = OUT / 'backend'
backend.mkdir(exist_ok=True)
for stale_py in backend.glob('*.py'):
    stale_py.unlink()
for file in (ROOT / 'backend').glob('*.py'):
    shutil.copy2(file, backend / file.name)
for name in ['services', 'visuals', 'models', 'tools', 'trivia', 'voices']:
    src_sub = ROOT / 'backend' / name
    if (backend / name).exists():
        shutil.rmtree(backend / name)
    if src_sub.is_dir():
        shutil.copytree(src_sub, backend / name, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
for stale_dir in ['tests']:
    if (backend / stale_dir).exists():
        shutil.rmtree(backend / stale_dir)
for name in ['kokoro-v1.0.onnx', 'voices-v1.0.bin']:
    if not (backend / name).exists():
        shutil.copy2(ROOT / 'backend' / name, backend / name)

if (OUT / 'frontend').exists():
    shutil.rmtree(OUT / 'frontend')
shutil.copytree(ROOT / 'frontend/dist', OUT / 'frontend')

# Copy the exact Ollama model manifest and its referenced blobs only.
models = Path.home() / '.ollama/models'
manifest_rel = Path('manifests/registry.ollama.ai/library/astrosage/8b')
manifest = json.loads((models / manifest_rel).read_text())
(OUT / 'models' / manifest_rel).parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(models / manifest_rel, OUT / 'models' / manifest_rel)
(OUT / 'models/blobs').mkdir(parents=True, exist_ok=True)
for item in [manifest['config'], *manifest['layers']]:
    name = item['digest'].replace(':', '-')
    target = OUT / 'models/blobs' / name
    if not target.exists():
        shutil.copy2(models / 'blobs' / name, target)

# Bundle all offline MLX STT & TTS voice engines (Parakeet dysarthria, Whisper, Qwen3, Chatterbox, S3Tokenizer, Soprano).
_bundle_model_dir('parakeet_dysarthria', 'models--dys-asr--parakeet-tdt-0.6b-syn-soup', 'model.safetensors', prefer_existing_app=True)
_bundle_model_dir('whisper', 'models--mlx-community--whisper-small-mlx-q4', 'weights.npz')
_bundle_model_dir('qwen3', 'models--mlx-community--Qwen3-TTS-12Hz-0.6B-Base-4bit', 'model.safetensors')
_bundle_model_dir('chatterbox', 'models--mlx-community--chatterbox-turbo-8bit', 'model.safetensors')
_bundle_model_dir('s3tokenizer', 'models--mlx-community--S3TokenizerV2', 'model.safetensors')
_bundle_model_dir('soprano', 'models--mlx-community--Soprano-80M-bf16', 'model.safetensors')

# Bundled Ollama and colocated native libraries; no Ollama installation required.
ollama = Path('/Applications/Ollama.app/Contents/Resources')
if ollama.is_dir():
    copytree(ollama, OUT / 'ollama', replace=True)
elif EXISTING_APP_RUNTIME.joinpath('ollama').is_dir():
    copytree(EXISTING_APP_RUNTIME / 'ollama', OUT / 'ollama', replace=True)
elif not (OUT / 'ollama').is_dir():
    raise RuntimeError('Missing Ollama.app runtime directory')

# Strip mutable caches/metadata inside runtime/ so Electron bundle code signatures stay spotless.
for dirty_dir in list(OUT.rglob('__pycache__')):
    if dirty_dir.is_dir():
        shutil.rmtree(dirty_dir, ignore_errors=True)
for dirty_file in list(OUT.rglob('*.pyc')) + list(OUT.rglob('.DS_Store')):
    if dirty_file.is_file():
        dirty_file.unlink(missing_ok=True)
for meta_dir in (OUT / 'models' / 'metadata', OUT / 'models' / 'manifests-v2'):
    if meta_dir.exists():
        shutil.rmtree(meta_dir, ignore_errors=True)

print('Runtime staged cleanly:', OUT, flush=True)
