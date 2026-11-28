"""Build the latest macOS Apple Silicon app, offline .dmg, and <2 GiB GitHub one-click installer."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
RELEASE = DESKTOP / "release"
MAC_APP_SRC = RELEASE / "AstroSage-darwin-arm64" / "AstroSage.app"
INSTALLED_APP = Path.home() / "Applications" / "AstroSage.app"
DMG_SOURCE = RELEASE / "dmg-source"
OUT_DMG = RELEASE / "AstroSage-1.0.0-Apple-Silicon.dmg"

GITHUB_MAC_STAGE = RELEASE / "github-mac"
GITHUB_WIN_STAGE = RELEASE / "github-windows"
INSTALLER_STAGE = RELEASE / "AstroSage-Mac-Installer-Stage"
OUT_GITHUB_DMG = GITHUB_MAC_STAGE / "Install-AstroSage-macOS-AppleSilicon.dmg"

MODEL_BLOB_NAME = "sha256-4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
MODEL_SHA256 = "4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"
MODEL_SIZE = 4_920_734_880
GITHUB_ASSET_LIMIT_BYTES = 2 * 1024 * 1024 * 1024
PART_BYTES = 1_800_000_000
DEFAULT_RELEASE_BASE_URL = os.environ.get(
    "ASTROSAGE_MAC_RELEASE_URL",
    "https://github.com/RitvikChunamari/AstroSage/releases/download/v1.0.0",
)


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


def _split_file(src_path: Path, out_dir: Path, prefix: str) -> list[dict]:
    """Split a large file into <=1.8 GB parts and return GitHub manifest descriptors."""
    out_dir.mkdir(parents=True, exist_ok=True)
    parts: list[dict] = []
    idx = 0
    with open(src_path, "rb") as src:
        while True:
            part_path = out_dir / f"{prefix}.part-{idx:02d}"
            h = hashlib.sha256()
            written = 0
            with open(part_path, "wb") as dst:
                while written < PART_BYTES:
                    buf = src.read(min(8 * 1024 * 1024, PART_BYTES - written))
                    if not buf:
                        break
                    dst.write(buf)
                    h.update(buf)
                    written += len(buf)
            if written == 0:
                part_path.unlink(missing_ok=True)
                break
            if written >= GITHUB_ASSET_LIMIT_BYTES:
                raise RuntimeError(f"Asset {part_path.name} exceeds 2 GiB GitHub limit ({written} bytes)")
            parts.append({"name": part_path.name, "sha256": h.hexdigest(), "size": written})
            idx += 1
    if not parts:
        raise RuntimeError(f"No chunks written from empty source {src_path}")
    return parts


def _ensure_model_parts(blob_src: Path, out_dir: Path) -> list[dict]:
    """Reuse or generate verified <1.8 GB Ollama model parts matching Windows Release v1.0.0."""
    model_parts: list[dict] = []
    # Prefer linking directly from sibling github-windows stage when present on disk.
    win_parts = [GITHUB_WIN_STAGE / f"astrosage-llm-8b.part-{i:02d}" for i in range(3)]
    if all(p.is_file() for p in win_parts):
        combined = hashlib.sha256()
        total = 0
        for p in win_parts:
            h = hashlib.sha256()
            sz = p.stat().st_size
            total += sz
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
                    h.update(chunk)
                    combined.update(chunk)
            dst = out_dir / p.name
            _link_or_copy(p, dst)
            model_parts.append({"name": p.name, "sha256": h.hexdigest(), "size": sz})
        if total == MODEL_SIZE and combined.hexdigest() == MODEL_SHA256:
            return model_parts

    # Fall back to splitting straight from Mac's bundled blob.
    if not blob_src.is_file():
        raise RuntimeError(f"Missing macOS Ollama model blob at {blob_src}")
    if _sha256_file(blob_src) != MODEL_SHA256:
        raise RuntimeError(f"Unexpected macOS model blob SHA-256 at {blob_src}")
    return _split_file(blob_src, out_dir, "astrosage-llm-8b")


def _clean_bundle_mutable_files(app_path: Path) -> None:
    """Remove caches and Ollama metadata files so codesign seals stay clean."""
    rt = app_path / "Contents" / "Resources" / "runtime"
    if not rt.is_dir():
        return
    for dirty_dir in list(rt.rglob("__pycache__")):
        if dirty_dir.is_dir():
            shutil.rmtree(dirty_dir, ignore_errors=True)
    for dirty_file in list(rt.rglob("*.pyc")) + list(rt.rglob(".DS_Store")):
        if dirty_file.is_file():
            dirty_file.unlink(missing_ok=True)
    for meta_dir in (rt / "models" / "metadata", rt / "models" / "manifests-v2"):
        if meta_dir.exists():
            shutil.rmtree(meta_dir, ignore_errors=True)


def _sign_app(app_path: Path) -> None:
    _clean_bundle_mutable_files(app_path)
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app_path)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app_path)], check=True)


def _sync_installed_app(src_app: Path, dst_app: Path) -> None:
    dst_app.parent.mkdir(parents=True, exist_ok=True)
    if dst_app.exists():
        shutil.rmtree(dst_app)
    subprocess.run(["ditto", str(src_app), str(dst_app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(dst_app)], check=True)


def _build_native_installer_app(manifest: dict, stage_dir: Path) -> Path:
    """Compile mac-installer.swift into Install AstroSage.app."""
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    app_dir = stage_dir / "Install AstroSage.app"
    contents = app_dir / "Contents"
    macos = contents / "MacOS"
    resources = contents / "Resources"
    macos.mkdir(parents=True, exist_ok=True)
    resources.mkdir(parents=True, exist_ok=True)

    info_plist = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key><string>en</string>
  <key>CFBundleExecutable</key><string>InstallAstroSage</string>
  <key>CFBundleIconFile</key><string>AstroSage</string>
  <key>CFBundleIdentifier</key><string>org.astrosage.installer</string>
  <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
  <key>CFBundleName</key><string>Install AstroSage</string>
  <key>CFBundleDisplayName</key><string>Install AstroSage</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>NSDownloadsFolderUsageDescription</key><string>Install AstroSage checks your Downloads folder for any release files you already downloaded.</string>
  <key>NSDesktopFolderUsageDescription</key><string>Install AstroSage checks your Desktop folder for any release files you already downloaded.</string>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
"""
    (contents / "Info.plist").write_text(info_plist, encoding="utf-8")
    shutil.copy2(DESKTOP / "AstroSage.icns", resources / "AstroSage.icns")
    (resources / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    swift_src = DESKTOP / "mac-installer.swift"
    bin_arm64 = macos / "InstallAstroSage-arm64"
    bin_x64 = macos / "InstallAstroSage-x86_64"
    bin_out = macos / "InstallAstroSage"
    for target_triple, out_slice in (
        ("arm64-apple-macosx13.0", bin_arm64),
        ("x86_64-apple-macosx13.0", bin_x64),
    ):
        subprocess.run(
            [
                "swiftc",
                "-O",
                "-target",
                target_triple,
                "-framework",
                "AppKit",
                "-framework",
                "Foundation",
                str(swift_src),
                "-o",
                str(out_slice),
            ],
            check=True,
        )
    subprocess.run(["lipo", "-create", str(bin_arm64), str(bin_x64), "-output", str(bin_out)], check=True)
    bin_arm64.unlink(missing_ok=True)
    bin_x64.unlink(missing_ok=True)
    bin_out.chmod(0o755)
    _sign_app(app_dir)

    readme_first = stage_dir / "README - If Blocked by Gatekeeper.txt"
    readme_first.write_text(
        """AstroSage for macOS (Apple Silicon)
====================================

OPTION 1 (Zero Gatekeeper Prompts — Fastest):
Open Terminal and run:

  curl -fsSL https://raw.githubusercontent.com/RitvikChunamari/AstroSage/main/install-mac.sh | bash

OPTION 2 (GUI Installer inside this DMG):
1. Double-click "Install AstroSage.app".
2. If macOS says "Apple could not verify 'Install AstroSage'":
   - Click Done.
   - Open System Settings -> Privacy & Security.
   - Scroll down and click "Open Anyway" next to "Install AstroSage".
3. Click "Install AstroSage" and wait for the verified download & install to finish.
   AstroSage runs 100% offline once installed.
""",
        encoding="utf-8",
    )
    return app_dir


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
    parser.add_argument("--skip-stage", action="store_true", help="Reuse existing staged AstroSage-darwin-arm64/AstroSage.app.")
    parser.add_argument("--skip-full-dmg", action="store_true", help="Skip rebuilding full offline AstroSage-1.0.0-Apple-Silicon.dmg.")
    parser.add_argument("--keep-python", action="store_true", help="Pass --keep-python to stage-runtime.py.")
    parser.add_argument("--sync-installed", action="store_true", help="Also refresh ~/Applications/AstroSage.app from the new build.")
    parser.add_argument("--release-url", default=DEFAULT_RELEASE_BASE_URL, help="Base download URL for GitHub Release assets.")
    args = parser.parse_args()

    if not args.skip_stage:
        print("1/6 Building fresh production frontend...", flush=True)
        subprocess.run(["npm", "run", "build"], cwd=ROOT / "frontend", check=True)

        print("2/6 Staging latest macOS Apple Silicon runtime (voices, MLX models, backend, Ollama)...", flush=True)
        stage_cmd = [sys.executable, str(DESKTOP / "stage-runtime.py")]
        if args.keep_python:
            stage_cmd.append("--keep-python")
        subprocess.run(stage_cmd, cwd=DESKTOP, check=True)

        print("3/6 Packaging AstroSage.app and deep code-signing...", flush=True)
        subprocess.run(["npm", "run", "package"], cwd=DESKTOP, check=True)
        _sign_app(MAC_APP_SRC)
        if args.sync_installed:
            print(f"Syncing {INSTALLED_APP}...", flush=True)
            _sync_installed_app(MAC_APP_SRC, INSTALLED_APP)
    else:
        print("1-3/6 Reusing staged AstroSage-darwin-arm64/AstroSage.app (--skip-stage)...", flush=True)
        if not (MAC_APP_SRC / "Contents" / "MacOS" / "AstroSage").is_file():
            raise RuntimeError(f"Missing {MAC_APP_SRC}")
        _sign_app(MAC_APP_SRC)

    if GITHUB_MAC_STAGE.exists():
        shutil.rmtree(GITHUB_MAC_STAGE)
    GITHUB_MAC_STAGE.mkdir(parents=True, exist_ok=True)

    print("4/6 Packing AstroSage.app archive (excluding 4.58 GiB LLM blob) into <1.8 GB parts...", flush=True)
    tmp_tar = RELEASE / "astrosage-mac-arm64-app.tar.gz"
    if tmp_tar.exists():
        tmp_tar.unlink()
    env = {**os.environ, "COPYFILE_DISABLE": "1"}
    exclude_rel = f"AstroSage.app/Contents/Resources/runtime/models/blobs/{MODEL_BLOB_NAME}"
    subprocess.run(
        [
            "/usr/bin/tar",
            "--exclude",
            exclude_rel,
            "-czf",
            str(tmp_tar),
            "-C",
            str(MAC_APP_SRC.parent),
            "AstroSage.app",
        ],
        env=env,
        check=True,
    )
    app_parts = _split_file(tmp_tar, GITHUB_MAC_STAGE, "astrosage-mac-arm64-app.tar.gz")
    tmp_tar.unlink()

    blob_src = MAC_APP_SRC / "Contents" / "Resources" / "runtime" / "models" / "blobs" / MODEL_BLOB_NAME
    model_parts = _ensure_model_parts(blob_src, GITHUB_MAC_STAGE)

    print("5/6 Compiling native macOS one-click Setup GUI (Install-AstroSage-macOS-AppleSilicon.dmg)...", flush=True)
    manifest = {
        "appName": "AstroSage",
        "version": "1.0.0",
        "releaseBaseUrl": args.release_url,
        "repo": "RitvikChunamari/AstroSage",
        "tag": "v1.0.0",
        "modelBlobName": MODEL_BLOB_NAME,
        "modelSha256": MODEL_SHA256,
        "modelSize": MODEL_SIZE,
        "appArchiveParts": app_parts,
        "modelParts": model_parts,
    }
    _build_native_installer_app(manifest, INSTALLER_STAGE)
    if OUT_GITHUB_DMG.exists():
        OUT_GITHUB_DMG.unlink()
    subprocess.run(
        [
            "hdiutil",
            "create",
            "-volname",
            "Install AstroSage",
            "-srcfolder",
            str(INSTALLER_STAGE),
            "-ov",
            "-format",
            "UDZO",
            str(OUT_GITHUB_DMG),
        ],
        check=True,
    )
    if OUT_GITHUB_DMG.stat().st_size >= GITHUB_ASSET_LIMIT_BYTES:
        raise RuntimeError(f"{OUT_GITHUB_DMG.name} exceeds GitHub 2 GiB limit")

    sum_lines = [
        f"{_sha256_file(OUT_GITHUB_DMG)}  {OUT_GITHUB_DMG.name}",
        *[f"{p['sha256']}  {p['name']}" for p in app_parts],
        *[f"{p['sha256']}  {p['name']}" for p in model_parts],
        f"{MODEL_SHA256}  {MODEL_BLOB_NAME}",
    ]
    (GITHUB_MAC_STAGE / "SHA256SUMS-macOS-AppleSilicon.txt").write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    if not args.skip_full_dmg:
        print("6/6 Building updated full standalone AstroSage-1.0.0-Apple-Silicon.dmg...", flush=True)
        if DMG_SOURCE.exists():
            shutil.rmtree(DMG_SOURCE)
        DMG_SOURCE.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ditto", str(MAC_APP_SRC), str(DMG_SOURCE / "AstroSage.app")], check=True)
        apps_link = DMG_SOURCE / "Applications"
        if apps_link.exists() or apps_link.is_symlink():
            apps_link.unlink()
        apps_link.symlink_to("/Applications")
        if OUT_DMG.exists():
            OUT_DMG.unlink()
        subprocess.run(
            [
                "hdiutil",
                "create",
                "-volname",
                "AstroSage",
                "-srcfolder",
                str(DMG_SOURCE),
                "-ov",
                "-format",
                "UDZO",
                str(OUT_DMG),
            ],
            check=True,
        )
        shutil.rmtree(DMG_SOURCE, ignore_errors=True)
        _refresh_sha256sums()

    print(f"macOS GitHub release assets ready: {GITHUB_MAC_STAGE}", flush=True)
    for item in sorted(GITHUB_MAC_STAGE.iterdir()):
        print(f"  {item.name}: {item.stat().st_size} bytes", flush=True)


if __name__ == "__main__":
    main()
