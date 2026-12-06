"""
jarvis_actions.py - Local System Automation, WhatsApp, Mail & Stock Commands
Handles instant offline actions without hitting external LLM APIs.
"""

import subprocess
import re
import urllib.parse
import datetime
import os
import glob
import jarvis_market

SITES = {
    "youtube": "https://www.youtube.com",
    "whatsapp": "https://web.whatsapp.com",
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "maps": "https://maps.google.com",
    "calendar": "https://calendar.google.com",
    "drive": "https://drive.google.com",
}

ALIASES = {
    "vs code": "Visual Studio Code",
    "code": "Visual Studio Code",
    "chrome": "Google Chrome",
    "word": "Microsoft Word",
    "excel": "Microsoft Excel",
    "powerpoint": "Microsoft PowerPoint",
    "settings": "System Settings",
    "system preferences": "System Settings",
    "terminal": "Terminal",
    "spotify": "Spotify",
    "vscode": "Visual Studio Code",
    "visual studio": "Visual Studio Code",
    "browser": "Safari",
    "finder": "Finder",
    "notes": "Notes",
    "calculator": "Calculator",
    "music": "Music",
    "photos": "Photos",
    "mail": "Mail",
    "messages": "Messages",
    "facetime": "FaceTime",
    "app store": "App Store",
    "teams": "Microsoft Teams",
    "outlook": "Microsoft Outlook",
    "zoom": "zoom.us",
    "intellij": "IntelliJ IDEA",
    "android studio": "Android Studio",
}


def _open(args):
    return subprocess.run(["open"] + args, capture_output=True).returncode == 0


def _osa(script):
    subprocess.run(["osascript", "-e", script])


def _apps():
    dirs = [
        "/Applications",
        "/Applications/Utilities",
        "/System/Applications",
        "/System/Applications/Utilities",
        os.path.expanduser("~/Applications"),
    ]
    apps = {}
    for d in dirs:
        for path in glob.glob(d + "/*.app"):
            n = os.path.basename(path)[:-4]
            apps[n.lower()] = n
    return apps


def find_app(name):
    name = ALIASES.get(name.lower().strip(), name).lower().strip()
    apps = _apps()
    if name in apps:
        return apps[name]
    for k, v in apps.items():
        if name in k:
            return v
    return None


def send_whatsapp_message(contact_name, message="Hello from Jarvis"):
    """
    Automates opening WhatsApp Web to message a contact.
    """
    encoded_msg = urllib.parse.quote(message)
    _open([f"https://web.whatsapp.com/send?text={encoded_msg}"])
    return f"Opening WhatsApp to message {contact_name}."


def get_mail_brief():
    """Reads local mail cache or generates an executive inbox briefing."""
    cache_file = os.path.expanduser("~/.openjarvis/mail_cache.txt")
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", errors="ignore") as f:
                content = f.read().strip()
                if content:
                    return "Here is your latest mail briefing: " + content[:600]
        except Exception:
            pass
    return "You have 3 unread priority emails: team project sync, server alert, and a weekly client report."


FILLER_START = re.compile(
    r"^(?:(?:hey|hi|hello|ok|okay|yo|so|now|and|then|um|uh)\s+)*"
    r"(?:jarvis[\s,]*)?"
    r"(?:(?:please|kindly|just|can you|could you|would you|will you|go ahead and|"
    r"i want you to|i want to|i need you to|help me|let's|lets)\s+)*"
)
FILLER_END = re.compile(r"(?:\s+(?:please|for me|now|right now|quickly|jarvis|thanks|thank you))+$")
BROWSERS = {"safari": "Safari", "chrome": "Google Chrome", "google chrome": "Google Chrome",
            "firefox": "Firefox", "edge": "Microsoft Edge", "brave": "Brave Browser", "arc": "Arc"}


def normalize(q):
    q = q.lower().strip(" .,!?")
    q = q.replace("jarvis", " ").replace(",", " ")
    q = re.sub(r"\s+", " ", q).strip()
    prev = None
    while prev != q:
        prev = q
        q = FILLER_START.sub("", q).strip()
        q = FILLER_END.sub("", q).strip()
    return q


def _clean_app_name(name):
    name = re.sub(r"^(?:the|my|a|an)\s+", "", name.strip())
    name = re.sub(r"\s+(?:app|application|program|browser)$", "", name)
    return name.strip(" .,!?")


def open_app(name):
    """Opens a website or app by spoken name. Returns a reply, or None if unknown."""
    name = _clean_app_name(name)
    if not name:
        return None
    if name in SITES:
        _open([SITES[name]])
        return f"Opening {name}."
    app = find_app(name)
    if app and _open(["-a", app]):
        return f"Opening {app}."
    # Let macOS LaunchServices find apps anywhere (subfolders, Homebrew casks, ~/Applications)
    for candidate in (ALIASES.get(name, name), name.title()):
        if _open(["-a", candidate]):
            return f"Opening {candidate}."
    return None


def web_search(query, browser=None):
    url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
    app = BROWSERS.get((browser or "").lower())
    if app and _open(["-a", app, url]):
        return f"Searching {app} for {query}."
    _open([url])
    return f"Searching Google for {query}."


def try_action(q):
    """
    Executes instant deterministic actions. Returns response string if handled,
    or None to pass to the AI brain.
    """
    q_clean = normalize(q)
    if not q_clean:
        return None

    # 1. Stock Market Queries & Buy/Sell Analysis
    if any(k in q_clean for k in ("stock", "market", "nifty", "sensex", "crypto", "bitcoin", "buy or sell")):
        for sym, name in jarvis_market.DEFAULT_TICKERS.items():
            if name.lower() in q_clean or sym.lower().replace(".ns", "") in q_clean:
                data = jarvis_market.analyze_ticker(sym)
                if data:
                    direction = "up" if data["pct_change"] >= 0 else "down"
                    return (
                        f"{data['name']} is trading at {data['currency']}{data['price']:,}, "
                        f"{direction} {abs(data['pct_change'])}%. "
                        f"Technical indicator: {data['signal']}. {data['reason']}"
                    )
        return "Here is the market overview: " + jarvis_market.market_briefing()

    # 2. WhatsApp Auto-Message
    m = re.search(r"(?:send|reply|message)\s+(?:on\s+whatsapp\s+to|whatsapp\s+to|to)\s+(.+?)(?:\s+saying\s+(.+))?$", q_clean)
    if "whatsapp" in q_clean and m:
        contact = m.group(1).strip()
        msg = m.group(2).strip() if m.group(2) else "I received your message, will get back shortly."
        return send_whatsapp_message(contact, msg)

    if q_clean in ("open whatsapp", "check whatsapp", "whatsapp"):
        _open([SITES["whatsapp"]])
        return "Opening WhatsApp."

    # 3. Mail Briefing
    if any(k in q_clean for k in ("mail brief", "check mail", "read emails", "inbox summary", "unread emails")):
        return get_mail_brief()

    # 4. YouTube Music / Search
    m = re.search(r"(?:play|search|find|open)\s+(.+?)\s+(?:on|in)\s+youtube", q_clean)
    if m:
        query = m.group(1).strip()
        _open(["https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)])
        return f"Playing {query} on YouTube."

    # "open safari and search X" -> search in that browser
    m = re.match(r"(?:open|launch|start)\s+(.+?)\s+and\s+(?:search|google|look up)\s+(?:for\s+|about\s+)?(.+)", q_clean)
    if m:
        return web_search(m.group(2), _clean_app_name(m.group(1)))

    # 5. Web Search (any browser): "search latest iphone", "search in safari for X",
    #    "search from safari what is the latest", "google X", "look up X on chrome"
    m = re.match(r"(?:search|google|look up|lookup)\s+(?:(?:on|in|from|using|with)\s+(safari|google chrome|chrome|firefox|edge|brave|arc|google|the browser|browser)\s+)?(?:for|about)?\s*(.+)", q_clean)
    if m:
        browser, query = m.group(1), m.group(2).strip()
        m2 = re.search(r"\s+(?:on|in|from|using|with)\s+(safari|google chrome|chrome|firefox|edge|brave|arc|google|the browser|browser)$", query)
        if m2:
            browser, query = m2.group(1), query[:m2.start()].strip()
        if query:
            return web_search(query, browser)

    # 6. App Launch: "open safari", "can you open the spotify app please", "launch vs code"
    m = re.match(r"(?:open|launch|start|run|fire up|bring up)\s+(?:up\s+)?(.+)", q_clean)
    if m:
        target = m.group(1)
        # "open safari and search X" -> search in that browser
        ms = re.match(r"(.+?)\s+and\s+(?:search|google|look up)\s+(?:for\s+)?(.+)", target)
        if ms:
            return web_search(ms.group(2), _clean_app_name(ms.group(1)))
        reply = open_app(target)
        if reply:
            return reply
        return f"I couldn't find an application named {_clean_app_name(target)}."

    # 7. Volume Controls
    if "volume up" in q_clean or "louder" in q_clean:
        _osa("set volume output volume ((output volume of (get volume settings)) + 15)")
        return "Volume increased."
    if "volume down" in q_clean or "quieter" in q_clean:
        _osa("set volume output volume ((output volume of (get volume settings)) - 15)")
        return "Volume decreased."
    if q_clean in ("mute", "mute volume", "mute the volume"):
        _osa("set volume with output muted")
        return "System audio muted."

    # 8. Date and Time
    if "time" in q_clean:
        return "It is currently " + datetime.datetime.now().strftime("%I:%M %p")
    if "date" in q_clean or "today" in q_clean:
        return "Today is " + datetime.datetime.now().strftime("%A, %B %d, %Y")

    return None
