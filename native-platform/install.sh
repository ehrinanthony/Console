#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
os=$(uname -s)
case "$os" in
  Darwin)
    resource="$HOME/Library/Application Support/REAPER"
    plugins="$HOME/Library/Audio/Plug-Ins/CLAP"
    verify=(shasum -a 256 -c)
    ;;
  Linux)
    [[ $(uname -m) == x86_64 ]] || { echo "Linux x86-64 required." >&2; exit 1; }
    resource="${XDG_CONFIG_HOME:-$HOME/.config}/REAPER"
    plugins="$HOME/.clap"
    verify=(sha256sum -c)
    ;;
  *) echo "Unsupported operating system." >&2; exit 1 ;;
esac
[[ $(cat Platform.txt) == "$os" ]] || { echo "Download the Console build for $os." >&2; exit 1; }
if pgrep -ix reaper >/dev/null; then
  echo "Close REAPER before installing Console." >&2
  exit 1
else
  [[ $? -eq 1 ]] || exit 1
fi
"${verify[@]}" SHA256SUMS.txt >/dev/null
resource="${REAPER_RESOURCE_PATH:-$resource}"
plugins="${CONSOLE_CLAP_PATH:-$plugins}"
backup="$resource/Console Archives/Native-$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$plugins" "$resource/Scripts" "$resource/ColorThemes"
install_item() {
  local source="$1" target="$2" saved="$backup/$1"
  if [[ -e "$target" || -L "$target" ]]; then
    mkdir -p "$(dirname "$saved")"
    mv "$target" "$saved"
  fi
  cp -R "$source" "$target"
}
for name in ConsoleFX ConsoleTape; do
  install_item "CLAP/$name.clap" "$plugins/$name.clap"
  if [[ "$os" == Darwin ]]; then
    chmod +x "$plugins/$name.clap/Contents/MacOS/$name"
    codesign --verify --strict "$plugins/$name.clap"
  fi
done
# Keep user files and local settings alongside the shipped scripts.
for folder in Scripts ColorThemes 'Native Notices'; do
  while IFS= read -r -d '' file; do
    mkdir -p "$resource/$(dirname "$file")"
    install_item "$file" "$resource/$file"
  done < <(find "$folder" -type f -print0)
done
echo "Installed Console to $resource and $plugins"
if [[ -d "$backup" ]]; then echo "Previous files saved in $backup"; fi
echo "In REAPER's Action List, load Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua."
