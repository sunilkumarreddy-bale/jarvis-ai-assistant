#!/bin/bash
# Jarvis launcher: first run sets up Python env in ~/Library/Application Support/Jarvis
APP_RES="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="$HOME/Library/Application Support/Jarvis"
VENV="$HOME_DIR/.venv"
mkdir -p "$HOME_DIR"
# Always refresh code from the app bundle (so updating the app updates Jarvis)
cp -f "$APP_RES/app/"* "$HOME_DIR/"
cd "$HOME_DIR"
clear
echo "=================================================="
echo "        ⚡ JARVIS AI ASSISTANT ⚡"
echo "=================================================="

if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ Python 3 not found."
  echo "   Install it from https://www.python.org/downloads/macos/ (or run: xcode-select --install)"
  echo "   then open Jarvis again."
  read -p "Press Enter to close..."; exit 1
fi

if [ ! -f "$VENV/.ready" ]; then
  echo "📦 First launch: setting up Jarvis (takes 1-2 minutes)..."
  python3 -m venv "$VENV" || { read -p "venv failed. Press Enter..."; exit 1; }
  source "$VENV/bin/activate"
  pip install --upgrade pip -q
  pip install -r requirements.txt pyttsx3 -q || { read -p "Install failed. Press Enter..."; exit 1; }
  # PyAudio is needed for the microphone; it needs PortAudio on macOS
  if ! pip install pyaudio -q 2>/dev/null; then
    if command -v brew >/dev/null 2>&1; then
      echo "🎙️  Installing PortAudio via Homebrew for microphone support..."
      brew install portaudio && pip install pyaudio -q
    fi
  fi
  python -c "import pyaudio" 2>/dev/null || echo "⚠️  Microphone support not installed (needs Homebrew: brew install portaudio). Jarvis will use typed commands."
  touch "$VENV/.ready"
else
  source "$VENV/bin/activate"
fi

KEYDIR="$HOME/.openjarvis"; mkdir -p "$KEYDIR"
if [ ! -f "$KEYDIR/free.key" ] && [ -z "$GROQ_API_KEY" ]; then
  echo ""
  echo "🔑 Optional: free Groq API key from https://console.groq.com/keys"
  read -p "Paste key (or press Enter to skip / offline mode): " K
  if [ -n "$K" ]; then echo "$K" > "$KEYDIR/free.key"; chmod 600 "$KEYDIR/free.key"; echo "✅ Saved."; fi
fi

echo ""
echo "▶ Starting Jarvis... (Ctrl+C to quit)"
python jarvis_voice.py
echo ""; read -p "Jarvis stopped. Press Enter to close..."
