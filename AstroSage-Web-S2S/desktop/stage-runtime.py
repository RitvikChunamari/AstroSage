"""Create a relocatable, offline runtime from this project's installed assets."""
from pathlib import Path
import shutil, subprocess, json, os
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'desktop'/'runtime'
OUT.mkdir(exist_ok=True)
def copytree(src,dest):
    if dest.exists(): return
    print(f'Bundling {src.name}',flush=True)
    shutil.copytree(src,dest,symlinks=False,ignore=shutil.ignore_patterns('__pycache__','.DS_Store'))
source_python=Path('/Library/Frameworks/Python.framework/Versions/3.14')
python=OUT/'python'
venv_site=ROOT/'backend/venv/lib/python3.14/site-packages'
target_site=python/'lib/python3.14/site-packages'
if not python.exists():
    python.mkdir()
    shutil.copy2(source_python/'Python',python/'Python')
    (python/'bin').mkdir()
    shutil.copy2(source_python/'bin/python3.14',python/'bin/python3.14')
    copytree(source_python/'lib',python/'lib')
    shutil.rmtree(target_site)
    copytree(venv_site,target_site)
else:
    if target_site.exists():
        shutil.rmtree(target_site)
    copytree(venv_site,target_site)

copytree(source_python/'Resources/Python.app',python/'Resources/Python.app')
# Relocate every non-system Python dependency and re-sign edited Mach-O files.
magic={b'\xcf\xfa\xed\xfe',b'\xce\xfa\xed\xfe',b'\xca\xfe\xba\xbe',b'\xbe\xba\xfe\xca'}
external=[]; count=0
for file in python.rglob('*'):
    if not file.is_file(): continue
    with file.open('rb') as f:
        if f.read(4) not in magic: continue
    info=subprocess.check_output(['otool','-L',str(file)],text=True)
    changes=[]
    for line in info.splitlines():
        if not line.startswith('\t'):continue
        dep=line.strip().split(' (')[0]
        if dep.startswith('/') and Path(dep).name == file.name:
            continue  # A dylib's install-name is an identity, not a dependency.
        if dep.startswith(str(source_python)):
            target=python/Path(dep).relative_to(source_python)
            replacement='@loader_path/'+os.path.relpath(target,file.parent)
            changes.extend(['-change',dep,replacement])
        elif dep.startswith('/') and not dep.startswith(('/System/','/usr/lib/')):
            external.append((str(file.relative_to(OUT)),dep))
    if changes:
        subprocess.run(['install_name_tool',*changes,str(file)],check=True,capture_output=True)
        subprocess.run(['codesign','--force','--sign','-',str(file)],check=True,capture_output=True)
    count+=1
print('Audited Mach-O files:',count,'external:',external,flush=True)
if external:raise RuntimeError('Unbundled native dependencies')
# Package current source only, never developer conversation caches or work files.
backend=OUT/'backend';backend.mkdir(exist_ok=True)
for stale_py in backend.glob('*.py'): stale_py.unlink()
for file in (ROOT/'backend').glob('*.py'):shutil.copy2(file,backend/file.name)
for name in ['services','visuals','models','tools','trivia']:
    if (backend/name).exists(): shutil.rmtree(backend/name)
    shutil.copytree(ROOT/'backend'/name,backend/name,ignore=shutil.ignore_patterns('__pycache__','.DS_Store'))
for stale_dir in ['tests']:
    if (backend/stale_dir).exists(): shutil.rmtree(backend/stale_dir)
for name in ['kokoro-v1.0.onnx','voices-v1.0.bin']:
    if not (backend/name).exists():shutil.copy2(ROOT/'backend'/name,backend/name)
if (OUT/'frontend').exists(): shutil.rmtree(OUT/'frontend')
shutil.copytree(ROOT/'frontend/dist',OUT/'frontend')
# Copy the exact Ollama model manifest and its referenced blobs only.
models=Path.home()/'.ollama/models'
manifest_rel=Path('manifests/registry.ollama.ai/library/astrosage/8b')
manifest=json.loads((models/manifest_rel).read_text())
(OUT/'models'/manifest_rel).parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(models/manifest_rel,OUT/'models'/manifest_rel)
(OUT/'models/blobs').mkdir(parents=True,exist_ok=True)
for item in [manifest['config'],*manifest['layers']]:
    name=item['digest'].replace(':','-'); target=OUT/'models/blobs'/name
    if not target.exists():shutil.copy2(models/'blobs'/name,target)
whisper=Path.home()/'.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo-q4/snapshots'
copytree(next(whisper.iterdir()),OUT/'whisper')
# Bundled Ollama and colocated native libraries; no Ollama installation required.
ollama=Path('/Applications/Ollama.app/Contents/Resources')
copytree(ollama,OUT/'ollama')
print('Runtime staged',flush=True)
