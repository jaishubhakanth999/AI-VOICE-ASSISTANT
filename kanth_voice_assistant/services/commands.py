from __future__ import annotations

import re
import webbrowser
from dataclasses import dataclass
from urllib.parse import quote_plus, urlparse


COMMON_SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "openrouter": "https://openrouter.ai",
    "chatgpt": "https://chatgpt.com",
    "github": "https://github.com",
    "stackoverflow": "https://stackoverflow.com",
    "wikipedia": "https://www.wikipedia.org",
    "weather": "https://www.google.com/search?q=weather",
    "maps": "https://www.google.com/maps",
}

ALLOWED_SCHEMES = {"http", "https"}


@dataclass
class BrowserCommandResult:
    opened: bool
    url: str
    message: str


def is_safe_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ALLOWED_SCHEMES and bool(parsed.netloc) and "." in parsed.netloc and " " not in parsed.netloc


def normalize_url(raw_target: str) -> str:
    target = raw_target.strip().lower()

    if target in COMMON_SITES:
        return COMMON_SITES[target]

    if target.startswith("www."):
        target = "https://" + target

    if target.startswith("http://") or target.startswith("https://"):
        parsed = urlparse(target)
        if parsed.scheme not in ALLOWED_SCHEMES:
            raise ValueError("Only http and https websites are allowed.")
        if not is_safe_url(target):
            raise ValueError("That does not look like a valid website URL.")
        return target

    # If the phrase looks like a simple domain, open it as a website.
    if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}(/.*)?", target):
        url = "https://" + target
        if is_safe_url(url):
            return url

    # Otherwise treat it as a web search.
    return "https://www.google.com/search?q=" + quote_plus(raw_target.strip())


def open_in_browser(target: str) -> BrowserCommandResult:
    url = normalize_url(target)
    webbrowser.open_new_tab(url)
    return BrowserCommandResult(
        opened=True,
        url=url,
        message=f"Done boss, I opened {url} in your browser.",
    )


def strip_wake_prefix(text: str) -> str:
    return re.sub(r"^\s*kanth[,:;\-\s]*", "", text.strip(), flags=re.IGNORECASE).strip()


def extract_browser_target(text: str) -> str | None:
    command = strip_wake_prefix(text)
    patterns = [
        r"^open\s+(.+)$",
        r"^launch\s+(.+)$",
        r"^go\s+to\s+(.+)$",
        r"^search\s+(?:for\s+)?(.+)$",
    ]
    for pattern in patterns:
        match = re.match(pattern, command, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def extract_weather_city(text: str) -> str | None:
    command = strip_wake_prefix(text)
    patterns = [
        r"weather\s+(?:in|at|for)\s+(.+)$",
        r"what(?:'s| is)\s+the\s+weather\s+(?:in|at|for)\s+(.+)$",
        r"tell\s+me\s+weather\s+(?:in|at|for)\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, command, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip(" ?.!")
    return None


def extract_summary_topic(text: str) -> str | None:
    command = strip_wake_prefix(text)
    patterns = [
        r"summari[sz]e\s+(?:about\s+)?(.+)$",
        r"give\s+me\s+(?:a\s+)?summary\s+(?:about|of|on)\s+(.+)$",
        r"brief\s+me\s+(?:about|on)\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, command, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip(" ?.!")
    return None
