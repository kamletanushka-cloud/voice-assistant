# Voice Virtual Assistant

A voice-enabled AI assistant web app. Tap the mic, speak a
command, and the assistant replies out loud — daily briefing
with live weather, reminders, notes, tasks, timer, calculator,
music and web search.

**Live demo:** https://voice-assistant-qh0c.onrender.com

![Voice Assistant](voice1.png)
![Voice Assistant chat](voice2.png)

## Features

- Speech recognition using the browser Web Speech API
- Spoken replies using speech synthesis
- Daily briefing: date, time, live weather and reminders
- Live weather for any city via the free Open-Meteo API
- Voice calculator, timer, jokes, web search and music
- Reminders, notes and tasks stored in SQLite
- Chat history with message bubbles
- Connects to Brew & Beyond cafe finder by voice

## Tech Stack

- Frontend: HTML, CSS, JavaScript, Web Speech API
- Backend: Python, Flask
- Database: SQLite
- Weather: Open-Meteo API (free, no key required)

## Run Locally

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5001 in Google Chrome
(speech recognition works best in Chrome).
