#!/bin/bash
# Builds dist/Jarvis-AI-Assistant.dmg. Run on macOS (uses hdiutil).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAGE="$ROOT/build/stage"; APP="$STAGE/Jarvis.app/Contents"
rm -rf "$ROOT/build" && mkdir -p "$APP/MacOS" "$APP/Resources/app" "$ROOT/dist"
cp "$ROOT/macos/Info.plist" "$APP/"
printf 'APPL????' > "$APP/PkgInfo"
cp "$ROOT/macos/Jarvis" "$APP/MacOS/"
cp "$ROOT/macos/run.command" "$ROOT/macos/Jarvis.icns" "$APP/Resources/"
cp "$ROOT"/jarvis_*.py "$ROOT"/requirements.txt "$ROOT"/jarvis_workplace.html "$APP/Resources/app/"
chmod +x "$APP/MacOS/Jarvis" "$APP/Resources/run.command"
cp "$ROOT/jarvis_workplace.html" "$STAGE/Jarvis HUD.html"
cp "$ROOT/macos/READ ME FIRST.txt" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
rm -f "$ROOT/dist/Jarvis-AI-Assistant.dmg"
hdiutil create -volname "Jarvis AI Assistant" -srcfolder "$STAGE" -ov -format UDZO "$ROOT/dist/Jarvis-AI-Assistant.dmg"
echo "Built: dist/Jarvis-AI-Assistant.dmg"
