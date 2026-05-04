# contributor
M Jai Subhakanth (CDS/2025/1384)

# AI Voice Assistant

A local Python + Flask voice assistant with a Jarvis-style animated UI, OpenRouter AI answers, browser-opening commands, weather summaries, URL summaries, and spoken replies that respectfully address you as **boss**.

## Features

- Python Flask backend
- Modern animated web UI
- Continuous listening mode without wake word
- Voice input using browser Web Speech Recognition
- Voice output using browser Speech Synthesis
- OpenRouter AI integration through backend only
- Weather summaries using Open-Meteo
- Browser commands like:
  - `open YouTube`
  - `open OpenRouter`
  - `search Python Flask tutorial`
- Topic summaries like:
  - `summarize machine learning in simple words`
- URL summarizer endpoint:
  - POST `/api/summarize-url` with `{ "url": "https://example.com" }`
- Rate limiting and security headers
- API key protected in `.env`, never exposed to frontend

## Folder Structure

```txt
kanth_voice_assistant/
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── services/
│   ├── commands.py
│   ├── openrouter_client.py
│   └── weather.py
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Setup on Windows

Open PowerShell inside this folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
notepad .env
python app.py
```

Then open:

```txt
http://127.0.0.1:5000
```

## Setup on macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env
python app.py
```

Then open:

```txt
http://127.0.0.1:5000
```

## Required OpenRouter Setup

1. Create or open your OpenRouter account.
2. Create an API key.
3. Paste it in `.env`:

```env
OPENROUTER_API_KEY=your-real-key-here
OPENROUTER_MODEL=openai/gpt-4o-mini
```

You can change `OPENROUTER_MODEL` to any model available in your OpenRouter account.

## Browser Voice Notes

Voice recognition works best in Chrome or Edge. The browser will ask for microphone permission. After you press Start Listening, the assistant continuously treats completed speech as commands. If speech recognition does not start, type commands in the input box.

## Example Commands

```txt
weather in Chennai
open YouTube
open github.com
search best Python projects
summarize data structures in simple words
explain Flask routing
```

## Security Notes

- Do not commit `.env` to GitHub.
- Rotate your OpenRouter key if it is exposed.
- The browser never receives your OpenRouter API key.
- Rate limiting is enabled in `app.py`.
- Browser opening is restricted to normal `http` and `https` websites/searches.

## Troubleshooting

### `OpenRouter API key is missing`

Check your `.env` file and make sure this line has your real key:

```env
OPENROUTER_API_KEY=sk-or-v1-...
```

Restart the Flask server after editing `.env`.

### Microphone not working

Use Chrome/Edge and allow microphone permission in the browser. You can still type commands manually.

### Website opens but AI does not answer

Check your terminal. Common causes:

- Invalid API key
- No OpenRouter credits
- Wrong model name
- Internet not connected

## Troubleshooting: `lxml.html.clean` ImportError

If you see this error:

```text
ImportError: lxml.html.clean module is now a separate project lxml_html_clean.
```

Install the patched requirements again:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The fixed requirements use `lxml[html_clean]==5.3.0`, which installs the missing HTML cleaner dependency used by `readability-lxml`.

If you see a `RequestsDependencyWarning`, install inside the project virtual environment or run:

```powershell
pip install --force-reinstall -r requirements.txt
```
