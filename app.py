from flask import Flask, render_template, jsonify, request
from database.db import get_connection, create_tables
from datetime import datetime
import random
import re
import requests


app = Flask(__name__)

create_tables()


@app.route("/")
def home():
    return render_template("index.html")


WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "instagram": "https://www.instagram.com",
    "spotify": "https://open.spotify.com",
    "brew and beyond": "https://brew-and-beyond-198v.onrender.com",
    "brew & beyond": "https://brew-and-beyond-198v.onrender.com",
}

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "Why did the developer go broke? Because he used up all his cache.",
    "There are only 10 types of people: those who understand binary and those who don't.",
    "Why do Java developers wear glasses? Because they don't C sharp.",
]

WEATHER_CODES = {
    0: "clear skies", 1: "mostly clear", 2: "partly cloudy",
    3: "overcast", 45: "foggy", 48: "foggy",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow",
    80: "light rain showers", 81: "rain showers",
    82: "heavy rain showers", 95: "thunderstorms",
}


def save_item(table, text):
    connection = get_connection()
    connection.execute(
        f"INSERT INTO {table} (text) VALUES (?)", (text,)
    )
    connection.commit()
    connection.close()


def get_items(table, limit=5):
    connection = get_connection()
    rows = connection.execute(
        f"SELECT text FROM {table} ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    connection.close()
    return [row["text"] for row in rows]


def get_weather(city):
    """Free weather from Open-Meteo. No API key needed."""
    geo = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1},
        timeout=10
    )
    geo.raise_for_status()
    results = geo.json().get("results")

    if not results:
        return None

    place = results[0]

    forecast = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "timezone": "auto"
        },
        timeout=10
    )
    forecast.raise_for_status()
    current = forecast.json()["current"]

    condition = WEATHER_CODES.get(
        current["weather_code"], "changing conditions"
    )

    return (
        f"In {place['name']} it's currently "
        f"{round(current['temperature_2m'])} degrees with "
        f"{condition}, and wind at "
        f"{round(current['wind_speed_10m'])} kilometres per hour."
    )


def calculate(command):
    """Handle simple spoken maths safely, without eval()."""
    text = command
    text = text.replace("what is", "").replace("calculate", "")
    text = text.replace("plus", "+").replace("minus", "-")
    text = text.replace("multiplied by", "*").replace("times", "*")
    text = text.replace("divided by", "/").replace("into", "*")
    text = text.strip(" ?")

    percent = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:percent|%)\s*of\s*(\d+(?:\.\d+)?)", text)
    if percent:
        value = float(percent.group(1)) / 100 * float(percent.group(2))
        return f"{percent.group(1)} percent of {percent.group(2)} is {value:g}."

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*([+\-*/x])\s*(\d+(?:\.\d+)?)", text
    )
    if not match:
        return None

    a, operator, b = float(match.group(1)), match.group(2), float(match.group(3))

    if operator == "+":
        result = a + b
    elif operator == "-":
        result = a - b
    elif operator in ["*", "x"]:
        result = a * b
    else:
        if b == 0:
            return "You can't divide by zero."
        result = a / b

    return f"{a:g} {operator} {b:g} equals {result:g}."


@app.route("/api/command", methods=["POST"])
def handle_command():

    data = request.get_json()
    command = (data.get("command") or "").strip().lower()

    if not command:
        return jsonify({"reply": "I didn't catch that. Please try again."})

    # Daily briefing
    if "good morning" in command or "briefing" in command:
        today = datetime.now().strftime("%A, %d %B")
        now = datetime.now().strftime("%I:%M %p")
        parts = [f"Good morning Tanushka! It's {today}, {now}."]
        try:
            weather = get_weather("Indore")
            if weather:
                parts.append(weather)
        except requests.RequestException:
            pass
        reminders = get_items("reminders", 3)
        if reminders:
            parts.append("Your reminders: " + "; ".join(reminders) + ".")
        else:
            parts.append("You have no reminders today.")
        parts.append("Have a wonderful day!")
        return jsonify({"reply": " ".join(parts)})

    # Greetings
    if any(word in command for word in ["hello", "hi", "hey"]):
        return jsonify({"reply": "Hello Tanushka! How can I help you today?"})

    # Identity
    if "your name" in command or "who are you" in command:
        return jsonify({
            "reply": "I'm your voice assistant, built by Tanushka "
                     "using Python, Flask, and the Web Speech API."
        })

    # Weather: "weather in Indore" / "what's the weather"
    if "weather" in command:
        match = re.search(r"weather (?:in|at|for) (.+)", command)
        city = match.group(1).strip(" ?") if match else "Indore"
        try:
            weather = get_weather(city)
        except requests.RequestException:
            weather = None
        if weather:
            return jsonify({"reply": weather})
        return jsonify({
            "reply": f"Sorry, I couldn't find weather for {city}."
        })

    # Calculator
    maths = calculate(command)
    if maths:
        return jsonify({"reply": maths})

    # Timer: "set a timer for 5 minutes" / "timer for 30 seconds"
    timer_match = re.search(
        r"timer (?:for )?(\d+)\s*(second|minute|hour)", command
    )
    if timer_match:
        amount = int(timer_match.group(1))
        unit = timer_match.group(2)
        seconds = amount * {"second": 1, "minute": 60, "hour": 3600}[unit]
        return jsonify({
            "reply": f"Timer set for {amount} {unit}"
                     f"{'s' if amount != 1 else ''}. I'll let you know.",
            "action": "start_timer",
            "seconds": seconds
        })

    # Time and date
    if "time" in command:
        now = datetime.now().strftime("%I:%M %p")
        return jsonify({"reply": f"The time is {now}."})

    if "date" in command or "day is it" in command:
        today = datetime.now().strftime("%A, %d %B %Y")
        return jsonify({"reply": f"Today is {today}."})

    # Joke
    if "joke" in command:
        return jsonify({"reply": random.choice(JOKES)})

    # Reminders
    if command.startswith("remind me to "):
        reminder = command.replace("remind me to ", "", 1).strip()
        save_item("reminders", reminder)
        return jsonify({"reply": f"Done. I'll remind you to {reminder}."})

    if "reminder" in command:
        reminders = get_items("reminders")
        if not reminders:
            return jsonify({
                "reply": "You have no reminders yet. "
                         "Say: remind me to, followed by your task."
            })
        return jsonify({
            "reply": "Your reminders are: " + "; ".join(reminders)
        })

    # Notes
    if command.startswith("take a note") or command.startswith("note "):
        note = re.sub(r"^(take a note|note)[: ]*", "", command).strip()
        if note:
            save_item("notes", note)
            return jsonify({"reply": f"Note saved: {note}."})

    if "my notes" in command or "read notes" in command:
        notes = get_items("notes")
        if not notes:
            return jsonify({"reply": "You have no notes yet."})
        return jsonify({"reply": "Your notes are: " + "; ".join(notes)})

    # Tasks
    if command.startswith("add task"):
        task = re.sub(r"^add task[: ]*", "", command).strip()
        if task:
            save_item("tasks", task)
            return jsonify({"reply": f"Task added: {task}."})

    if "my tasks" in command or "to do" in command or "todo" in command:
        tasks = get_items("tasks")
        if not tasks:
            return jsonify({"reply": "Your task list is empty. Nice!"})
        return jsonify({"reply": "Your tasks are: " + "; ".join(tasks)})

    # Play music: "play Arijit Singh"
    if command.startswith("play "):
        query = command.replace("play ", "", 1).strip()
        return jsonify({
            "reply": f"Playing {query} on YouTube.",
            "action": "open_url",
            "url": "https://www.youtube.com/results?search_query=" +
                   query.replace(" ", "+")
        })

    # Find cafes: connect to Brew & Beyond
    if "cafe" in command or "coffee" in command:
        return jsonify({
            "reply": "Opening Brew and Beyond, your cafe finder.",
            "action": "open_url",
            "url": "https://brew-and-beyond-198v.onrender.com"
        })

    # Open a website
    if command.startswith("open "):
        site = command.replace("open ", "", 1).strip()
        url = WEBSITES.get(site)
        if url:
            return jsonify({
                "reply": f"Opening {site} for you.",
                "action": "open_url",
                "url": url
            })
        return jsonify({
            "reply": f"Sorry, I don't know how to open {site} yet."
        })

    # Web search
    if command.startswith("search for "):
        query = command.replace("search for ", "", 1).strip()
        return jsonify({
            "reply": f"Searching Google for {query}.",
            "action": "open_url",
            "url": "https://www.google.com/search?q=" +
                   query.replace(" ", "+")
        })

    if "thank" in command:
        return jsonify({"reply": "You're most welcome!"})

    return jsonify({
        "reply": "I'm still learning. Try asking for the weather, "
                 "a calculation, a timer, or say good morning "
                 "for your daily briefing."
    })


if __name__ == "__main__":
    app.run(debug=True, port=5001)