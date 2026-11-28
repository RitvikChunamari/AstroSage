#!/usr/bin/env bash
# AstroSage One-Command macOS Installer (Zero Gatekeeper prompts, SHA-256 verified, 100% offline after install)
set -euo pipefail

REPO="${ASTROSAGE_REPO:-RitvikChunamari/AstroSage}"
TAG="${ASTROSAGE_TAG:-v1.0.0}"
BASE_URL="${ASTROSAGE_RELEASE_URL:-https://github.com/${REPO}/releases/download/${TAG}}"
MODEL_BLOB="sha256-4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e"

echo "============================================================"
echo "  AstroSage Installer for macOS (Apple Silicon)"
echo "============================================================"
echo ""

ARCH="$(uname -m)"
if [[ "$ARCH" != "arm64" ]] && [[ "$(sysctl -in sysctl.proc_translated 2>/dev/null || echo 0)" != "1" ]]; then
  echo "ERROR: This prebuilt AstroSage desktop app requires an Apple Silicon Mac (M1/M2/M3/M4+)."
  echo "On an Intel Mac, clone https://github.com/${REPO} and run ./install.sh instead."
  exit 1
fi

if [[ -n "${ASTROSAGE_DEST_APP:-}" ]]; then
  DEST_APP="$ASTROSAGE_DEST_APP"
  mkdir -p "$(dirname "$DEST_APP")"
elif [[ -w "/Applications" ]] && { [[ ! -e "/Applications/AstroSage.app" ]] || [[ -w "/Applications/AstroSage.app" ]]; }; then
  DEST_APP="/Applications/AstroSage.app"
else
  mkdir -p "$HOME/Applications"
  DEST_APP="$HOME/Applications/AstroSage.app"
fi
echo "Install target: $DEST_APP"

CACHE_DIR="${ASTROSAGE_CACHE_DIR:-$HOME/Library/Caches/AstroSageSetup}"
STAGE_DIR="$CACHE_DIR/Staging"
mkdir -p "$CACHE_DIR"

SUMS_FILE="$CACHE_DIR/SHA256SUMS-macOS-AppleSilicon.txt"
echo "Fetching verified release manifest from GitHub (${TAG})..."
curl -fL --retry 3 --retry-delay 2 --silent --show-error \
  -o "$SUMS_FILE" \
  "${BASE_URL}/SHA256SUMS-macOS-AppleSilicon.txt"

expected_sha() {
  local fname="$1"
  awk -v f="$fname" '$2 == f { print tolower($1); exit }' "$SUMS_FILE"
}

verify_sha() {
  local fpath="$1"
  local expected="$2"
  local actual
  actual="$(shasum -a 256 "$fpath" | awk '{print tolower($1)}')"
  [[ "$actual" == "$expected" ]]
}

fetch_part() {
  local fname="$1"
  local label="$2"
  local expected
  expected="$(expected_sha "$fname")"
  if [[ -z "$expected" ]]; then
    echo "ERROR: Missing checksum for $fname in release manifest." >&2
    exit 1
  fi

  local search_dirs=("$HOME/Downloads" "$HOME/Desktop" "$PWD")
  if [[ -n "${ASTROSAGE_LOCAL_DIR:-}" ]]; then
    search_dirs=("$ASTROSAGE_LOCAL_DIR" "${search_dirs[@]}")
  fi

  for local_dir in "${search_dirs[@]}"; do
    if [[ -f "${local_dir}/${fname}" ]] && verify_sha "${local_dir}/${fname}" "$expected"; then
      echo "Reusing verified local ${local_dir}/${fname}" >&2
      echo "${local_dir}/${fname}"
      return 0
    fi
  done

  local cached="${CACHE_DIR}/${fname}"
  if [[ -f "$cached" ]] && verify_sha "$cached" "$expected"; then
    echo "Reusing cached ${fname}" >&2
    echo "$cached"
    return 0
  fi

  local tmp="${cached}.downloading"
  rm -f "$tmp"
  echo "${label} (${fname})..." >&2
  curl -fL --retry 3 --retry-delay 3 --connect-timeout 30 -# -o "$tmp" "${BASE_URL}/${fname}"
  echo "Verifying SHA-256 for ${fname}..." >&2
  if ! verify_sha "$tmp" "$expected"; then
    rm -f "$tmp"
    echo "ERROR: SHA-256 verification failed for ${fname}." >&2
    exit 1
  fi
  mv -f "$tmp" "$cached"
  echo "$cached"
}

APP_PARTS=()
while IFS= read -r fname; do
  if [[ -n "$fname" ]]; then
    APP_PARTS+=("$fname")
  fi
done < <(awk '$2 ~ /^astrosage-mac-arm64-app\.tar\.gz\.part-/ { print $2 }' "$SUMS_FILE")

MODEL_PARTS=()
while IFS= read -r fname; do
  if [[ -n "$fname" ]]; then
    MODEL_PARTS+=("$fname")
  fi
done < <(awk '$2 ~ /^astrosage-llm-8b\.part-/ { print $2 }' "$SUMS_FILE")

if [[ "${#APP_PARTS[@]}" -eq 0 ]] || [[ "${#MODEL_PARTS[@]}" -eq 0 ]]; then
  echo "ERROR: Release manifest did not list expected app and model parts."
  exit 1
fi

MODEL_SHA="$(expected_sha "$MODEL_BLOB")"
EXISTING_BLOB=""
for cand in \
  "${DEST_APP}/Contents/Resources/runtime/models/blobs/${MODEL_BLOB}" \
  "/Applications/AstroSage.app/Contents/Resources/runtime/models/blobs/${MODEL_BLOB}" \
  "$HOME/Applications/AstroSage.app/Contents/Resources/runtime/models/blobs/${MODEL_BLOB}" \
  "$HOME/.ollama/models/blobs/${MODEL_BLOB}"; do
  if [[ -f "$cand" ]] && verify_sha "$cand" "$MODEL_SHA"; then
    EXISTING_BLOB="$cand"
    break
  fi
done

if [[ -z "${ASTROSAGE_SKIP_OPEN:-}" ]]; then
  osascript -e 'tell application "AstroSage" to quit' >/dev/null 2>&1 || true
fi

DOWNLOADED_APP=()
idx=0
for part in "${APP_PARTS[@]}"; do
  idx=$((idx + 1))
  p="$(fetch_part "$part" "[App ${idx}/${#APP_PARTS[@]}] Downloading AstroSage app")"
  DOWNLOADED_APP+=("$p")
done

rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"
echo "Extracting AstroSage.app..."
cat "${DOWNLOADED_APP[@]}" | tar -xzf - -C "$STAGE_DIR"

for p in "${DOWNLOADED_APP[@]}"; do
  if [[ "$p" == "${CACHE_DIR}/"* ]]; then
    rm -f "$p"
  fi
done

STAGED_APP="${STAGE_DIR}/AstroSage.app"
if [[ ! -x "${STAGED_APP}/Contents/MacOS/AstroSage" ]]; then
  echo "ERROR: AstroSage.app executable missing after extraction."
  exit 1
fi

BLOB_DEST="${STAGED_APP}/Contents/Resources/runtime/models/blobs/${MODEL_BLOB}"
mkdir -p "$(dirname "$BLOB_DEST")"

if [[ -n "$EXISTING_BLOB" ]]; then
  echo "Reusing verified local 8B astronomy brain..."
  cp -c "$EXISTING_BLOB" "$BLOB_DEST" 2>/dev/null || cp "$EXISTING_BLOB" "$BLOB_DEST"
else
  DOWNLOADED_MODEL=()
  idx=0
  for part in "${MODEL_PARTS[@]}"; do
    idx=$((idx + 1))
    p="$(fetch_part "$part" "[Brain ${idx}/${#MODEL_PARTS[@]}] Downloading offline 8B astronomy model")"
    DOWNLOADED_MODEL+=("$p")
  done
  echo "Assembling & verifying offline 8B astronomy brain..."
  cat "${DOWNLOADED_MODEL[@]}" > "${BLOB_DEST}.assembling"
  if ! verify_sha "${BLOB_DEST}.assembling" "$MODEL_SHA"; then
    rm -f "${BLOB_DEST}.assembling"
    echo "ERROR: Assembled astronomy model failed SHA-256 verification."
    exit 1
  fi
  mv -f "${BLOB_DEST}.assembling" "$BLOB_DEST"
  for p in "${DOWNLOADED_MODEL[@]}"; do
    if [[ "$p" == "${CACHE_DIR}/"* ]]; then
      rm -f "$p"
    fi
  done
fi

echo "Installing into ${DEST_APP}..."
xattr -dr com.apple.quarantine "$STAGED_APP" >/dev/null 2>&1 || true
if ! { rm -rf "$DEST_APP" && ditto "$STAGED_APP" "$DEST_APP"; }; then
  if [[ -z "${ASTROSAGE_DEST_APP:-}" ]] && [[ "$DEST_APP" != "$HOME/Applications/AstroSage.app" ]]; then
    echo "Cannot replace $DEST_APP; installing into $HOME/Applications/AstroSage.app instead..."
    mkdir -p "$HOME/Applications"
    DEST_APP="$HOME/Applications/AstroSage.app"
    rm -rf "$DEST_APP"
    ditto "$STAGED_APP" "$DEST_APP"
  else
    echo "ERROR: Could not install AstroSage.app into $DEST_APP."
    exit 1
  fi
fi
xattr -dr com.apple.quarantine "$DEST_APP" >/dev/null 2>&1 || true

if ! codesign --verify --deep --strict "$DEST_APP" >/dev/null 2>&1; then
  echo "Refreshing local ad-hoc signature..."
  codesign --force --deep --sign - "$DEST_APP" >/dev/null 2>&1 || true
fi

rm -rf "$STAGE_DIR"
rm -f "$SUMS_FILE"
rmdir "$CACHE_DIR" >/dev/null 2>&1 || true

echo ""
echo "AstroSage installed cleanly at: $DEST_APP"
if [[ -z "${ASTROSAGE_SKIP_OPEN:-}" ]]; then
  echo "Launching AstroSage..."
  open "$DEST_APP"
fi
