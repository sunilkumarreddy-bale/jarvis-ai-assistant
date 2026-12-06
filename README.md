# ⚡ Jarvis AI Personal Assistant - Complete Setup

> **A real voice-controlled AI executive assistant for your computer.**
> Features voice app launching, YouTube playback, WhatsApp automation, email briefings, live stock market analysis (Buy/Sell calls), rate-limit failover, and a 3D holographic Iron Man HUD!

---

## 🚀 Quick Start (In 60 Seconds)

### On macOS / Linux:
```bash
chmod +x install.sh
./install.sh
```

### On Windows:
Double-click `install.bat` or run:
```cmd
install.bat
```

---

## 🎙️ Voice Commands Cheat-Sheet

| What You Say | What Jarvis Does |
| :--- | :--- |
| `"Jarvis, open VS Code"` | Launches Visual Studio Code instantly |
| `"Play lofi on YouTube"` | Opens YouTube and starts playing lofi music |
| `"Stock market report"` | Analyzes Nifty, Sensex, Reliance, Nvidia & crypto |
| `"Should I buy Reliance?"` | Checks moving averages and gives Buy/Sell advice |
| `"Check my unread emails"` | Reads your unread mail and provides a 30s briefing |
| `"Send WhatsApp message to Pallavi"` | Opens WhatsApp Web and drafts a message |
| `"Volume up" / "Mute"` | Adjusts your system volume hands-free |

---

## 🛡️ Best Part: Hybrid Failover (Zero Crashes)
When cloud LLMs hit daily token limits or rate limits (HTTP 429), standard assistants crash and give error messages. 
Jarvis has an **Automatic Cooldown & Local Fallback Engine**:
- Detects the exact rate-limit duration.
- Switches instantly to offline local code.
- Executes your commands locally without interruption!

---

## 🌐 Holographic Iron Man HUD
Double click `jarvis_workplace.html` in your browser to experience the glowing cyber reactor core, animated globe, live voice audio visualizer, and live market quotes.
# jarvis-ai-assistant

---

## 🍎 macOS App (.dmg)

Download **Jarvis-AI-Assistant.dmg** from the [Releases](../../releases) page.

1. Open the DMG and drag **Jarvis.app** into **Applications**.
2. First launch: right-click → **Open** → **Open** (the app is not signed by Apple).
3. Jarvis opens in Terminal; the first launch installs its Python packages (1–2 min).
4. Allow microphone access for Terminal.

**Needs:** macOS 11+, Python 3 ([python.org](https://www.python.org/downloads/macos/)). For voice input: Homebrew + `brew install portaudio` (otherwise you can type commands).

**Build it yourself on a Mac:** `./scripts/build_dmg.sh` → `dist/Jarvis-AI-Assistant.dmg`.
GitHub Actions (`.github/workflows/build-macos.yml`) builds the DMG on every push to `main`, and pushing a tag like `v1.0.0` publishes it as a Release.

_Based on [saipradeep77964/jarvis-ai-assistant](https://github.com/saipradeep77964/jarvis-ai-assistant)._
