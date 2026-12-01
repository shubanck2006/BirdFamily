#!/bin/bash
set -eu

root="$(cd "$(dirname "$0")" && pwd)"
release="v0.3.0"
release_url="https://github.com/shubanck2006/BirdFamily/releases/download/$release"

if [[ "$(uname -s)" != Darwin ]]; then
  printf '%s\n' 'Showcase.command runs on macOS. On Windows use Showcase.cmd.' >&2
  exit 1
fi

open_game() (
  local arch folder app scratch asset
  arch="$(uname -m)"
  # uname reports x86_64 in a translated shell on Apple Silicon.
  if [[ "$(sysctl -in hw.optional.arm64 2>/dev/null || true)" == 1 ]]; then
    arch=arm64
  fi
  asset="BirdFamily-macOS-$arch.zip"
  folder="$root/Builds/Showcase-$release-$arch"
  app="$folder/Bird Family.app"

  if [[ ! -x "$app/Contents/MacOS/BirdFamily-AR" ]]; then
    mkdir -p "$root/Builds"
    scratch="$(mktemp -d "$root/Builds/.macos-showcase.XXXXXXXX")"
    trap 'rm -rf -- "$scratch"' EXIT
    printf 'Downloading Bird Family for macOS (%s)...\n' "$arch"
    curl -fLsS "$release_url/$asset" -o "$scratch/$asset"
    curl -fLsS "$release_url/macOS-SHA256.txt" -o "$scratch/macOS-SHA256.txt"
    (
      cd "$scratch"
      awk -v file="$asset" '$2 == file { print; found=1 } END { if (!found) exit 1 }' macOS-SHA256.txt > checksum
      shasum -a 256 -c checksum
    )
    ditto -x -k "$scratch/$asset" "$scratch/extracted"
    codesign --verify --deep --strict "$scratch/extracted/Bird Family macOS/Bird Family.app"
    if [[ -e "$folder" ]]; then
      printf 'Move the incomplete folder aside and try again: %s\n' "$folder" >&2
      exit 1
    fi
    mv "$scratch/extracted/Bird Family macOS" "$folder"
  fi

  printf 'Printable marker: %s\n' "$folder/Print AR Marker.pdf"
  open "$app"
)

open_editors() {
  local version unity lock pid
  version="$(sed -n 's/^m_EditorVersion: //p' "$root/ProjectSettings/ProjectVersion.txt" | tr -d '\r')"
  unity="${BIRDFAMILY_UNITY_APP:-/Applications/Unity/Hub/Editor/$version/Unity.app}"
  lock="$root/Library/EditorInstance.json"
  pid=""
  if [[ -f "$lock" ]]; then
    pid="$(plutil -extract process_id raw -o - "$lock" 2>/dev/null || true)"
  fi
  if [[ -n "$pid" ]] && ps -p "$pid" -o comm= | grep -q '/Unity$'; then
    printf '%s\n' 'Project already open in Unity. Choose Bird Family > Open Showcase Scene.'
  elif [[ -d "$unity" ]]; then
    open -n -a "$unity" --args -projectPath "$root" -executeMethod BirdFamilyShowcase.OpenScene
  else
    printf 'Unity %s was not found. Use Unity Hub, or set BIRDFAMILY_UNITY_APP.\n' "$version"
  fi

  if ! open -a 'Visual Studio Code' "$root" "$root/Assets/Scripts/ContentManager.cs" \
    "$root/Assets/Scripts/BabyBird.cs" "$root/windows_ar/main.py" "$root/windows_ar/tracking.py"; then
    printf '%s\n' 'VS Code could not open. See README.md for the walkthrough files.'
  fi
}

case "${1:-}" in
  --game-only) open_game ;;
  --editors-only) open_editors ;;
  "")
    open_game
    open_editors
    ;;
  *)
    printf '%s\n' 'Usage: ./Showcase.command [--game-only | --editors-only]' >&2
    exit 1
    ;;
esac
