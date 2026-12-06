"""
jarvis_app.py - Jarvis as a real macOS app (own window, no Terminal).

- Opens the holographic HUD (jarvis_workplace.html) in a native window (pywebview).
- Serves live data to the HUD on a local port: /api/state, /api/cmd.
- Listens to the microphone in the background, thinks, acts and speaks.
- A command box at the bottom of the HUD lets you type commands too.
"""

import json
import os
import shutil
import ssl
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

# Frozen apps don't see the system CA bundle: point SSL at certifi.
try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass

import jarvis_brain
import jarvis_market

BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
HUD_FILE = os.path.join(BASE, "jarvis_workplace.html")
KEYDIR = os.path.expanduser("~/.openjarvis")

LOCK = threading.Lock()
STATE = {
    "state": "starting",
    "note": "Calibrating systems",
    "mode": "hybrid",
    "last_you": "",
    "tool_active": False,
    "model": "Groq / Llama-3.3 + Local",
    "t_rec": 0.0,
    "t_think": 0.0,
    "last_tool": "",
    "tools": 0,
    "facts": 0,
    "mail_age": None,
    "chat": [],
    "cards": [],
    "stocks": [],
    "sys": {},
    "mic": {"n": 0, "a": []},
}
_chat_i = 0
_card_i = 0


def _now():
    return time.strftime("%H:%M:%S")


def set_state(**kw):
    with LOCK:
        STATE.update(kw)


def add_chat(kind, text):
    global _chat_i
    with LOCK:
        _chat_i += 1
        STATE["chat"].append({"i": _chat_i, "k": kind, "x": text, "t": _now()})
        STATE["chat"] = STATE["chat"][-80:]


def add_card(title, body):
    global _card_i
    with LOCK:
        _card_i += 1
        STATE["cards"].insert(0, {"i": _card_i, "title": title, "body": body, "t": _now()})
        STATE["cards"] = STATE["cards"][:6]


def push_level(v):
    with LOCK:
        m = STATE["mic"]
        m["n"] += 1
        m["a"] = (m["a"] + [round(max(0.0, min(1.0, v)), 3)])[-20:]


def speak(text):
    if not text:
        return
    set_state(state="speaking")
    try:
        if sys.platform == "darwin":
            subprocess.run(["say", text[:600]])
        else:
            time.sleep(min(4, len(text) / 20))
    except Exception:
        pass


def _mode_note():
    if jarvis_brain._get_api_key():
        return "hybrid", "Cloud AI + local commands"
    return "local", "Offline mode - type 'set key <groq key>' for AI answers"


def handle_command(text, spoken=False):
    """Runs one command end to end and updates the HUD."""
    text = (text or "").strip()
    if not text:
        return ""
    low = text.lower()

    # Groq key setup from the HUD: "set key gsk_..." or just paste a gsk_ key
    key = None
    if low.startswith("set key ") or low.startswith("set groq key "):
        key = text.split()[-1]
    elif text.startswith("gsk_") and " " not in text:
        key = text
    if key:
        os.makedirs(KEYDIR, exist_ok=True)
        path = os.path.join(KEYDIR, "free.key")
        with open(path, "w") as f:
            f.write(key.strip())
        os.chmod(path, 0o600)
        jarvis_brain._client = None
        add_chat("sys", "Groq API key saved. Cloud AI is now active.")
        mode, note = _mode_note()
        set_state(mode=mode, note=note, state="listening")
        return "Key saved."

    if "jarvis" in low:
        text = low.replace("jarvis", "").strip(" ,.!?") or text
    add_chat("you", text)
    set_state(state="thinking", last_you=text, tool_active=True)

    t0 = time.time()
    try:
        reply = jarvis_brain.think(text)
    except Exception as e:
        reply = f"Something went wrong: {e}"
    dt = time.time() - t0

    with LOCK:
        STATE["tools"] = int(STATE["tools"]) + 1
        STATE["t_think"] = dt
        STATE["last_tool"] = text[:28]
        STATE["tool_active"] = False

    add_chat("jarvis", reply)
    if any(k in low for k in ("stock", "market", "nifty", "sensex", "crypto", "bitcoin")):
        add_card("MARKET BRIEFING", reply)
        threading.Thread(target=refresh_stocks, daemon=True).start()
    elif any(k in low for k in ("mail", "email", "inbox")):
        add_card("INBOX BRIEFING", reply)
        set_state(mail_age=0)

    speak(reply)
    set_state(state="listening")
    return reply


# ---------------- Background workers ----------------

def refresh_stocks():
    out = []
    for sym, name in jarvis_market.DEFAULT_TICKERS.items():
        try:
            chart = jarvis_market._fetch_chart(sym)
            d = jarvis_market.analyze_ticker(sym)
        except Exception:
            chart, d = None, None
        if not d:
            out.append({"sym": sym, "name": name, "err": True})
            continue
        closes = []
        if chart:
            closes = [c for c in chart.get("indicators", {}).get("quote", [{}])[0].get("close", []) if c is not None]
        spark = closes[-40:] if closes else []
        mom = round((closes[-1] - closes[0]) / closes[0] * 100, 2) if len(closes) > 1 and closes[0] else 0.0
        sma = sum(closes[-15:]) / len(closes[-15:]) if closes else d["price"]
        out.append({
            "sym": sym.replace(".NS", ""), "name": name, "price": d["price"],
            "pct": d["pct_change"], "spark": spark, "mom": mom,
            "above": d["price"] >= sma, "stale": False,
        })
    set_state(stocks=out)


def stocks_loop():
    while True:
        try:
            refresh_stocks()
        except Exception:
            pass
        time.sleep(90)


def sys_loop():
    try:
        import psutil
    except Exception:
        return
    while True:
        try:
            s = {
                "cpu": psutil.cpu_percent(interval=None),
                "ram": psutil.virtual_memory().percent,
            }
            du = shutil.disk_usage(os.path.expanduser("~"))
            s["disk"] = round(du.used / du.total * 100, 1)
            s["free"] = round(du.free / 1e9)
            bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
            if bat:
                s["bat"] = round(bat.percent)
                s["plug"] = bool(bat.power_plugged)
            s["up"] = int(time.time() - psutil.boot_time())
            set_state(sys=s)
        except Exception:
            pass
        time.sleep(2)


def voice_loop():
    try:
        import speech_recognition as sr
        import audioop  # noqa: F401  (used by speech_recognition)
    except Exception:
        sr = None
    mode, note = _mode_note()
    if sr is None:
        set_state(state="listening", mode=mode, note="Voice unavailable - type commands below")
        return
    try:
        mic = sr.Microphone()
    except Exception:
        set_state(state="listening", mode=mode, note="No microphone found - type commands below")
        return

    rec = sr.Recognizer()
    rec.dynamic_energy_threshold = True
    rec.pause_threshold = 0.8
    try:
        with mic as source:
            rec.adjust_for_ambient_noise(source, duration=1.0)
    except Exception as e:
        set_state(state="listening", mode=mode, note="Microphone blocked - allow it in System Settings > Privacy > Microphone")
        add_chat("sys", f"Microphone error: {e}")
        return

    set_state(state="listening", mode=mode, note=note)
    add_chat("sys", "Jarvis online. Speak a command, or type one below.")

    while True:
        if STATE["state"] in ("thinking", "speaking"):
            time.sleep(0.2)
            continue
        try:
            with mic as source:
                audio = rec.listen(source, timeout=8, phrase_time_limit=8)
            try:
                import audioop
                push_level(min(1.0, audioop.rms(audio.get_raw_data(), audio.sample_width) / 4000))
            except Exception:
                pass
            set_state(state="recognizing")
            t0 = time.time()
            q = rec.recognize_google(audio).strip()
            set_state(t_rec=time.time() - t0)
            if q:
                handle_command(q, spoken=True)
            else:
                set_state(state="listening")
        except sr.WaitTimeoutError:
            set_state(state="listening")
        except sr.UnknownValueError:
            set_state(state="listening")
        except Exception as e:
            set_state(state="listening", note=f"Voice: {str(e)[:60]}")
            time.sleep(1)


# ---------------- Local web server for the HUD ----------------

CMD_BAR = """
<style>
#jcmd{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:50;
  display:flex;gap:8px;width:min(560px,80vw)}
#jcmd input{flex:1;background:rgba(0,20,40,.75);border:1px solid rgba(0,200,255,.5);
  color:#bff4ff;padding:10px 14px;border-radius:10px;font:14px ui-monospace,Menlo,monospace;outline:none}
#jcmd input:focus{border-color:#00e5ff;box-shadow:0 0 12px rgba(0,229,255,.4)}
#jcmd button{background:rgba(0,200,255,.18);border:1px solid rgba(0,200,255,.6);color:#bff4ff;
  border-radius:10px;padding:0 16px;font:13px ui-monospace,Menlo,monospace;cursor:pointer}
</style>
<form id="jcmd" autocomplete="off">
  <input id="jcmdi" placeholder="Type a command… e.g. open VS Code · stock market report">
  <button>SEND</button>
</form>
<script>
document.getElementById('jcmd').addEventListener('submit', async (e) => {
  e.preventDefault();
  const i = document.getElementById('jcmdi'); const t = i.value.trim();
  if (!t) return; i.value = '';
  try { await fetch('/api/cmd', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({text:t})}); } catch (_) {}
});
</script>
"""


def hud_html():
    with open(HUD_FILE, "r", encoding="utf-8") as f:
        html = f.read()
    return html.replace("</body>", CMD_BAR + "\n</body>") if "</body>" in html else html + CMD_BAR


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, hud_html(), "text/html; charset=utf-8")
        elif path == "/api/state":
            with LOCK:
                body = json.dumps(STATE)
            self._send(200, body, "application/json")
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self):
        if urlparse(self.path).path != "/api/cmd":
            return self._send(404, "not found", "text/plain")
        n = int(self.headers.get("Content-Length") or 0)
        try:
            text = json.loads(self.rfile.read(n) or b"{}").get("text", "")
        except Exception:
            text = ""
        threading.Thread(target=handle_command, args=(text,), daemon=True).start()
        self._send(200, '{"ok":true}', "application/json")


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def main():
    port = start_server()
    for fn in (voice_loop, stocks_loop, sys_loop):
        threading.Thread(target=fn, daemon=True).start()
    url = f"http://127.0.0.1:{port}/"

    if "--no-window" in sys.argv:
        print(url, flush=True)
        while True:
            time.sleep(3600)

    import webview
    webview.create_window("Jarvis AI Assistant", url, width=1440, height=900,
                          min_size=(1000, 650), background_color="#02060c")
    webview.start()


if __name__ == "__main__":
    main()
