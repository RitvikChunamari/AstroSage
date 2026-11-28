"""Build the Windows x64 one-click installer (.exe + GitHub Release parts + local Setup ISO)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
RELEASE = DESKTOP / "release"
WIN_APP = RELEASE / "AstroSage-win32-x64"
ISO_STAGE = RELEASE / "AstroSage-Setup-Stage"
PAYLOAD_DIR = ISO_STAGE / "_payload"
OUT_ISO = RELEASE / "AstroSage-1.0.0-Windows-x64-Setup.iso"
GITHUB_STAGE = RELEASE / "github-windows"

MODEL_BLOB_NAME = "sha256-4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
MODEL_SHA256 = "4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
DEFAULT_RELEASE_BASE_URL = os.environ.get(
    "ASTROSAGE_WIN_RELEASE_URL",
    "https://github.com/RitvikChunamari/AstroSage/releases/download/v1.0.0",
)
# Keep every GitHub Release asset comfortably below GitHub's 2 GiB hard limit.
GITHUB_ASSET_LIMIT_BYTES = 2 * 1024 * 1024 * 1024
MODEL_PART_BYTES = 1_800_000_000


def _find_makensis() -> str:
    found = shutil.which("makensis")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/makensis", "/usr/local/bin/makensis"):
        if Path(candidate).is_file():
            return candidate
    raise RuntimeError("makensis (NSIS) is required to build Install AstroSage.exe.")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except Exception:
        shutil.copy2(src, dst)


def _link_or_copy_tree(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel_root = Path(root).relative_to(src)
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname == ".DS_Store" or fname.endswith(".pyc"):
                continue
            _link_or_copy(Path(root) / fname, target_dir / fname)


def _write_app_zip(win_app: Path, dst_zip: Path) -> None:
    """Package AstroSage-win32-x64 including Ollama manifests, excluding only the 4.58 GiB model blob."""
    if dst_zip.exists():
        dst_zip.unlink()
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    large_blob_rel = Path("resources") / "runtime" / "models" / "blobs" / MODEL_BLOB_NAME
    with zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for file_path in sorted(win_app.rglob("*")):
            if file_path.is_dir():
                continue
            rel = file_path.relative_to(win_app)
            if rel == large_blob_rel:
                continue
            # Preserve clean forward slashes inside ZIP so Windows tar.exe & ZipFile extract accurately.
            zf.write(file_path, rel.as_posix())


def _split_model_blob(blob_path: Path, out_dir: Path) -> tuple[list[tuple[Path, str]], str]:
    """Split the 4.58 GiB GGUF blob into <=1.8 GB chunks and return chunk hashes + full hash."""
    if not blob_path.is_file():
        raise RuntimeError(f"Missing model blob at {blob_path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    full_hash = hashlib.sha256()
    parts: list[tuple[Path, str]] = []
    idx = 0
    with open(blob_path, "rb") as src:
        while True:
            part_path = out_dir / f"astrosage-llm-8b.part-{idx:02d}"
            part_hash = hashlib.sha256()
            written = 0
            with open(part_path, "wb") as dst:
                while written < MODEL_PART_BYTES:
                    to_read = min(8 * 1024 * 1024, MODEL_PART_BYTES - written)
                    buf = src.read(to_read)
                    if not buf:
                        break
                    dst.write(buf)
                    part_hash.update(buf)
                    full_hash.update(buf)
                    written += len(buf)
            if written == 0:
                part_path.unlink(missing_ok=True)
                break
            parts.append((part_path, part_hash.hexdigest()))
            idx += 1
    if len(parts) != 3:
        raise RuntimeError(f"Expected 3 model parts (<=1.8 GB each), got {len(parts)}")
    return parts, full_hash.hexdigest()


def _refresh_sha256sums() -> None:
    sha_file = RELEASE / "SHA256SUMS.txt"
    entries = []
    for artifact in sorted(RELEASE.glob("AstroSage-*")):
        if not artifact.is_file():
            continue
        entries.append(f"{_sha256_file(artifact)}  {artifact.name}")
    sha_file.write_text("\n".join(entries) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-stage",
        action="store_true",
        help="Reuse existing AstroSage-win32-x64 staged directory without rebuilding frontend/runtime.",
    )
    parser.add_argument(
        "--release-url",
        default=DEFAULT_RELEASE_BASE_URL,
        help="GitHub Release download base URL embedded in Install-AstroSage-Windows-x64.exe.",
    )
    args = parser.parse_args()

    if not args.skip_stage:
        print("1/6 Building fresh production frontend...", flush=True)
        subprocess.run(["npm", "run", "build"], cwd=ROOT / "frontend", check=True)

        print("2/6 Staging Windows x64 application & offline models...", flush=True)
        subprocess.run(["npm", "run", "package:win"], cwd=DESKTOP, check=True)
        subprocess.run([sys.executable, str(DESKTOP / "stage-runtime-win.py")], cwd=DESKTOP, check=True)
    else:
        print("1-2/6 Reusing staged Windows x64 runtime (--skip-stage)...", flush=True)
        if not (WIN_APP / "AstroSage.exe").is_file():
            raise RuntimeError(f"--skip-stage passed, but {WIN_APP / 'AstroSage.exe'} is missing.")

    # Remove any partial/stale incomplete Windows zip left in release/
    stale_zip = RELEASE / "AstroSage-1.0.0-Windows-x64.zip"
    if stale_zip.exists():
        stale_zip.unlink()

    if ISO_STAGE.exists():
        shutil.rmtree(ISO_STAGE)
    if GITHUB_STAGE.exists():
        shutil.rmtree(GITHUB_STAGE)
    PAYLOAD_DIR.mkdir(parents=True, exist_ok=True)
    GITHUB_STAGE.mkdir(parents=True, exist_ok=True)

    print("3/6 Packing runtime app archive and linking offline astronomy model...", flush=True)
    app_zip = PAYLOAD_DIR / "app.zip"
    _write_app_zip(WIN_APP, app_zip)
    app_zip_sha = _sha256_file(app_zip)
    gh_app_zip = GITHUB_STAGE / "astrosage-win64-app.zip"
    _link_or_copy(app_zip, gh_app_zip)

    _link_or_copy_tree(WIN_APP / "resources" / "runtime" / "models", PAYLOAD_DIR / "models")

    print("4/6 Preparing verified <2 GiB GitHub Release payload parts...", flush=True)
    blob_src = WIN_APP / "resources" / "runtime" / "models" / "blobs" / MODEL_BLOB_NAME
    parts, full_model_sha = _split_model_blob(blob_src, GITHUB_STAGE)
    if full_model_sha != MODEL_SHA256:
        raise RuntimeError(f"Model blob SHA-256 mismatch: expected {MODEL_SHA256}, got {full_model_sha}")

    print("5/6 Compiling native Windows Setup wizard (Install-AstroSage-Windows-x64.exe)...", flush=True)
    makensis = _find_makensis()
    win_manifest_path = ISO_STAGE / "windows-manifest.json"
    win_manifest = {
        "appName": "AstroSage",
        "version": "1.0.0",
        "releaseBaseUrl": args.release_url,
        "repo": "RitvikChunamari/AstroSage",
        "tag": "v1.0.0",
        "appZip": {
            "name": gh_app_zip.name,
            "sha256": app_zip_sha,
            "size": gh_app_zip.stat().st_size,
        },
        "modelBlobName": MODEL_BLOB_NAME,
        "modelSha256": full_model_sha,
        "modelSize": blob_src.stat().st_size,
        "modelParts": [
            {"name": p.name, "sha256": sha, "size": p.stat().st_size}
            for p, sha in parts
        ],
    }
    win_manifest_path.write_text(json.dumps(win_manifest, indent=2) + "\n", encoding="utf-8")

    out_exe = ISO_STAGE / "Install AstroSage.exe"
    subprocess.run(
        [
            makensis,
            f"-DOUT_EXE={out_exe}",
            f"-DICON_PATH={DESKTOP / 'icon.ico'}",
            f"-DFETCH_PS1={DESKTOP / 'fetch-payload.ps1'}",
            f"-DMANIFEST_JSON={win_manifest_path}",
            f"-DRELEASE_BASE_URL={args.release_url}",
            str(DESKTOP / "installer.nsi"),
        ],
        check=True,
    )
    win_manifest_path.unlink(missing_ok=True)
    if not out_exe.is_file():
        raise RuntimeError(f"Expected compiled setup wizard at {out_exe}")

    gh_exe = GITHUB_STAGE / "Install-AstroSage-Windows-x64.exe"
    shutil.copy2(out_exe, gh_exe)
    gh_exe_sha = _sha256_file(gh_exe)

    gh_sums_lines = [
        f"{gh_exe_sha}  {gh_exe.name}",
        f"{app_zip_sha}  {gh_app_zip.name}",
        *[f"{sha}  {p.name}" for p, sha in parts],
        f"{full_model_sha}  {MODEL_BLOB_NAME}",
    ]
    (GITHUB_STAGE / "SHA256SUMS-Windows-x64.txt").write_text("\n".join(gh_sums_lines) + "\n", encoding="utf-8")

    for asset in sorted(GITHUB_STAGE.iterdir()):
        size = asset.stat().st_size
        if size >= GITHUB_ASSET_LIMIT_BYTES:
            raise RuntimeError(f"GitHub asset {asset.name} exceeds 2 GiB limit ({size} bytes).")

    print("6/6 Building single-file Windows Setup ISO...", flush=True)
    if OUT_ISO.exists():
        OUT_ISO.unlink()
    subprocess.run(
        [
            "hdiutil",
            "makehybrid",
            "-udf",
            "-udf-version",
            "1.02",
            "-udf-volume-name",
            "AstroSage Setup",
            "-hide-udf",
            "*_payload*",
            "-o",
            str(OUT_ISO),
            str(ISO_STAGE),
        ],
        check=True,
    )
    _refresh_sha256sums()
    print(f"Windows 1-click GitHub release staged: {GITHUB_STAGE}", flush=True)
    print(f"Windows 1-click Setup ISO ready: {OUT_ISO} ({OUT_ISO.stat().st_size / (1024 ** 3):.2f} GiB)", flush=True)


if __name__ == "__main__":
    main()
