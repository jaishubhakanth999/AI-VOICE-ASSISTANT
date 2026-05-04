from __future__ import annotations

import re
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, render_template, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from readability import Document

from config import settings
from services.commands import extract_browser_target, extract_summary_topic, extract_weather_city, open_in_browser
from services.openrouter_client import OpenRouterError, ask_openrouter
from services.weather import get_weather_summary


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.flask_secret_key
    app.config["JSON_SORT_KEYS"] = False

    limiter = Limiter(
        key_func=get_remote_address,
        app=app,
        default_limits=[settings.rate_limit_default],
        storage_uri="memory://",
    )

    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), payment=()"
        # Keep microphone allowed by browser prompt; do not disable it here.
        return response

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"ok": True, "assistant": "Kanth", "model": settings.openrouter_model})

    @app.post("/api/command")
    @limiter.limit(settings.rate_limit_ai)
    def command():
        data = request.get_json(silent=True) or {}
        message = sanitize_text(data.get("message", ""), max_len=4000)
        history = data.get("history", [])

        if not message:
            return jsonify({"ok": False, "answer": "Boss, please say or type a command first."}), 400

        try:
            browser_target = extract_browser_target(message)
            if browser_target:
                result = open_in_browser(browser_target)
                return jsonify({
                    "ok": True,
                    "type": "browser",
                    "answer": result.message,
                    "url": result.url,
                    "speak": True,
                })

            city = extract_weather_city(message)
            if city:
                answer = get_weather_summary(city)
                return jsonify({"ok": True, "type": "weather", "answer": answer, "speak": True})

            topic = extract_summary_topic(message)
            if topic:
                answer = summarize_topic(topic, history)
                return jsonify({"ok": True, "type": "summary", "answer": answer, "speak": True})

            answer = ask_openrouter(message, safe_history(history))
            return jsonify({"ok": True, "type": "chat", "answer": answer, "speak": True})

        except OpenRouterError as exc:
            return jsonify({"ok": False, "answer": f"Boss, AI service error: {exc}", "speak": True}), 502
        except Exception as exc:  # Keep frontend stable while developing locally.
            return jsonify({"ok": False, "answer": f"Sorry boss, I hit an error: {exc}", "speak": True}), 500

    @app.post("/api/weather")
    @limiter.limit(settings.rate_limit_weather)
    def weather():
        data = request.get_json(silent=True) or {}
        city = sanitize_text(data.get("city", ""), max_len=120)
        if not city:
            return jsonify({"ok": False, "answer": "Boss, please give me a city name."}), 400
        try:
            return jsonify({"ok": True, "answer": get_weather_summary(city), "speak": True})
        except Exception as exc:
            return jsonify({"ok": False, "answer": f"Sorry boss, weather failed: {exc}", "speak": True}), 500

    @app.post("/api/open")
    @limiter.limit("20 per minute")
    def open_browser():
        data = request.get_json(silent=True) or {}
        target = sanitize_text(data.get("target", ""), max_len=300)
        if not target:
            return jsonify({"ok": False, "answer": "Boss, please tell me what to open."}), 400
        try:
            result = open_in_browser(target)
            return jsonify({"ok": True, "answer": result.message, "url": result.url, "speak": True})
        except Exception as exc:
            return jsonify({"ok": False, "answer": f"Sorry boss, I could not open it: {exc}", "speak": True}), 400

    @app.post("/api/summarize-url")
    @limiter.limit(settings.rate_limit_summary)
    def summarize_url():
        data = request.get_json(silent=True) or {}
        url = sanitize_text(data.get("url", ""), max_len=500)
        if not url.startswith(("http://", "https://")):
            return jsonify({"ok": False, "answer": "Boss, please provide a valid http or https URL."}), 400
        try:
            text = fetch_readable_text(url)
            prompt = (
                "Summarize this web page for the user in simple language. "
                "Address the user as boss. Include main points and useful takeaways.\n\n"
                f"URL: {url}\n\nCONTENT:\n{text[:6000]}"
            )
            answer = ask_openrouter(prompt, [])
            return jsonify({"ok": True, "answer": answer, "speak": True})
        except Exception as exc:
            return jsonify({"ok": False, "answer": f"Sorry boss, URL summary failed: {exc}", "speak": True}), 500

    return app


def sanitize_text(value: Any, *, max_len: int) -> str:
    text = str(value or "")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    return text.strip()[:max_len]


def safe_history(history: Any) -> List[Dict[str, str]]:
    if not isinstance(history, list):
        return []
    safe: List[Dict[str, str]] = []
    for item in history[-10:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = sanitize_text(item.get("content", ""), max_len=2000)
        if role in {"user", "assistant"} and content:
            safe.append({"role": role, "content": content})
    return safe


def summarize_topic(topic: str, history: List[Dict[str, str]]) -> str:
    prompt = (
        f"Give a clear, beginner-friendly but useful summary about: {topic}. "
        "Use headings only if helpful. Mention practical examples. Address me as boss."
    )
    return ask_openrouter(prompt, safe_history(history), temperature=0.4, max_tokens=900)


def fetch_readable_text(url: str) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 KanthVoiceAssistant/1.0 (+http://localhost:5000)",
    }
    response = requests.get(url, headers=headers, timeout=25)
    response.raise_for_status()
    html = response.text
    readable_html = Document(html).summary()
    soup = BeautifulSoup(readable_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if len(text) < 300:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = soup.get_text(" ", strip=True)
    if not text:
        raise RuntimeError("I could not extract readable text from that page.")
    return text


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
