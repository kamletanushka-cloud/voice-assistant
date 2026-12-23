// =====================================
// VOICE ASSISTANT
// Speech recognition + speech synthesis
// =====================================

const micButton = document.getElementById("mic-button");
const statusText = document.getElementById("status-text");
const chatHistory = document.getElementById("chat-history");


// Add a chat bubble to the conversation
function addBubble(text, who) {

    const bubble = document.createElement("div");
    bubble.className = `bubble ${who}-bubble`;
    bubble.textContent = text;
    chatHistory.appendChild(bubble);
    chatHistory.scrollTop = chatHistory.scrollHeight;
}


// Speak a reply out loud
function speak(text) {

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";
    utterance.rate = 1;
    utterance.pitch = 1.05;

    speechSynthesis.cancel();
    speechSynthesis.speak(utterance);
}


// Timer that speaks when it finishes
function startTimer(seconds) {

    setTimeout(function() {
        addBubble("⏰ Time's up!", "assistant");
        speak("Time's up!");
    }, seconds * 1000);
}


// Send what the user said to Python and handle the reply
async function sendCommand(command) {

    addBubble(command, "user");
    statusText.textContent = "Thinking...";

    try {

        const response = await fetch("/api/command", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ command: command })
        });

        const data = await response.json();

        addBubble(data.reply, "assistant");
        statusText.textContent = "Tap the mic to talk again";
        speak(data.reply);

        if (data.action === "open_url" && data.url) {
            setTimeout(function() {
                window.open(data.url, "_blank");
            }, 1200);
        }

        if (data.action === "start_timer" && data.seconds) {
            startTimer(data.seconds);
        }

    } catch (error) {

        addBubble(
            "Sorry, something went wrong. Please try again.",
            "assistant"
        );
        statusText.textContent = "Tap the mic to try again";
        console.error(error);

    }
}


// Set up speech recognition (best in Chrome)
const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

if (!SpeechRecognition) {

    statusText.textContent =
        "Speech recognition is not supported in this browser. " +
        "Please open this page in Google Chrome.";
    micButton.disabled = true;

} else {

    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    let listening = false;

    micButton.addEventListener("click", function() {

        if (listening) {
            recognition.stop();
            return;
        }

        speechSynthesis.cancel();
        recognition.start();
    });

    recognition.addEventListener("start", function() {
        listening = true;
        micButton.classList.add("listening");
        statusText.textContent = "Listening... speak now";
    });

    recognition.addEventListener("result", function(event) {
        const command = event.results[0][0].transcript;
        sendCommand(command);
    });

    recognition.addEventListener("end", function() {
        listening = false;
        micButton.classList.remove("listening");

        if (statusText.textContent === "Listening... speak now") {
            statusText.textContent = "Tap the mic to start";
        }
    });

    recognition.addEventListener("error", function(event) {

        listening = false;
        micButton.classList.remove("listening");

        if (event.error === "not-allowed") {
            statusText.textContent =
                "Microphone access was blocked. Please allow " +
                "the mic in your browser settings and try again.";
        } else if (event.error === "no-speech") {
            statusText.textContent =
                "I didn't hear anything. Tap the mic and try again.";
        } else {
            statusText.textContent =
                "Something went wrong. Tap the mic to try again.";
        }

        console.error(event.error);
    });
}