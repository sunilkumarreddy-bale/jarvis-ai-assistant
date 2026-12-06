#!/bin/bash
# Builds a real macOS app (own window, Python bundled) and dist/Jarvis-AI-Assistant.dmg.
# Run on macOS: needs Python 3.12 and Homebrew portaudio (brew install portaudio).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"; cd "$ROOT"

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt pywebview pyinstaller pyaudio

rm -rf build dist
pyinstaller --noconfirm --windowed --name Jarvis --icon Jarvis.icns \
  --osx-bundle-identifier com.jarvis.assistant \
  --add-data "jarvis_workplace.html:." \
  --collect-submodules webview \
  jarvis_app.py

PL=dist/Jarvis.app/Contents/Info.plist
plutil -replace NSMicrophoneUsageDescription -string "Jarvis listens to your voice commands." "$PL"
plutil -replace NSAppleEventsUsageDescription -string "Jarvis controls system volume and opens apps for you." "$PL"
plutil -replace CFBundleDisplayName -string "Jarvis" "$PL"
plutil -replace LSMinimumSystemVersion -string "12.0" "$PL"
codesign --force --deep --sign - dist/Jarvis.app

STAGE=build/dmg; rm -rf "$STAGE"; mkdir -p "$STAGE"
cp -R dist/Jarvis.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
cat > "$STAGE/READ ME FIRST.txt" <<'TXT'
JARVIS AI ASSISTANT - macOS

1. Drag Jarvis into the Applications folder.
2. First launch: right-click Jarvis > Open > Open (the app is not signed by Apple).
   If macOS still blocks it: System Settings > Privacy & Security > Open Anyway.
3. Allow microphone access when asked, then speak a command
   (e.g. "Jarvis, open VS Code") or type it in the box at the bottom.

Optional AI answers: get a free key at https://console.groq.com/keys
and type   set key <your key>   in the command box.
TXT
hdiutil create -volname "Jarvis AI Assistant" -srcfolder "$STAGE" -ov -format UDZO dist/Jarvis-AI-Assistant.dmg
echo "Built dist/Jarvis-AI-Assistant.dmg"
