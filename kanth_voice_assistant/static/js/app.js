const listenBtn = document.getElementById("listenBtn");
const stopBtn = document.getElementById("stopBtn");
const muteBtn = document.getElementById("muteBtn");
const clearBtn = document.getElementById("clearBtn");
const commandForm = document.getElementById("commandForm");
const commandInput = document.getElementById("commandInput");
const chatLog = document.getElementById("chatLog");
const connectionStatus = document.getElementById("connectionStatus");
const orbWrap = document.getElementById("orbWrap");

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;
let listening = false;
let muted = false;
let busy = false;
let history = [];


function setStatus(label, mode = "ready") {
  connectionStatus.className = `status-pill ${mode}`;
  connectionStatus.querySelector("span:last-child").textContent = label;
  orbWrap.classList.remove("listening", "thinking", "speaking");
  if (["listening", "thinking", "speaking"].includes(mode)) {
    orbWrap.classList.add(mode);
  }
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function addMessage(role, content) {
  const message = document.createElement("div");
  message.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "U" : "K";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = escapeHtml(content)
    .replace(/\n/g, "<br>")
    .replace(/\*\*(.*?)\*\*/g, "<b>$1</b>");
  message.appendChild(avatar);
  message.appendChild(bubble);
  chatLog.appendChild(message);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function remember(role, content) {
  history.push({ role, content });
  history = history.slice(-10);
}

function normalizeSpokenAnswer(text) {
  const clean = String(text || "").trim();
  if (!clean) return "Sorry boss, I do not have an answer.";
  if (/\bboss\b/i.test(clean)) return clean;
  return `Boss, ${clean}`;
}

function speak(text) {
  if (muted || !("speechSynthesis" in window)) return;
  const utterance = new SpeechSynthesisUtterance(normalizeSpokenAnswer(text));
  utterance.rate = 1.04;
  utterance.pitch = 1.02;
  utterance.volume = 1;

  const voices = window.speechSynthesis.getVoices();
  const englishVoice = voices.find(v => /en/i.test(v.lang) && /female|zira|samantha|google uk english female/i.test(v.name))
    || voices.find(v => /en/i.test(v.lang))
    || voices[0];
  if (englishVoice) utterance.voice = englishVoice;

  utterance.onstart = () => setStatus("Speaking", "speaking");
  utterance.onend = () => setStatus(listening ? "Listening" : "Ready", listening ? "listening" : "ready");
  utterance.onerror = () => setStatus(listening ? "Listening" : "Ready", listening ? "listening" : "ready");

  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

async function sendCommand(rawCommand) {
  const command = String(rawCommand || "").trim();
  if (!command || busy) return;

  busy = true;
  setStatus("Thinking", "thinking");
  addMessage("user", command);
  remember("user", command);

  try {
    const response = await fetch("/api/command", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: command, history })
    });
    const data = await response.json();
    const answer = normalizeSpokenAnswer(data.answer || "Sorry boss, empty response.");

    addMessage("assistant", answer);
    remember("assistant", answer);
    speak(answer);

    if (!response.ok || !data.ok) {
      setStatus("Error", "error");
      setTimeout(() => setStatus(listening ? "Listening" : "Ready", listening ? "listening" : "ready"), 1600);
    }
  } catch (error) {
    const answer = `Sorry boss, backend connection failed: ${error.message}`;
    addMessage("assistant", answer);
    remember("assistant", answer);
    speak(answer);
    setStatus("Error", "error");
  } finally {
    busy = false;
    if (!window.speechSynthesis.speaking) {
      setStatus(listening ? "Listening" : "Ready", listening ? "listening" : "ready");
    }
  }
}

function setupRecognition() {
  if (!SpeechRecognition) {
    listenBtn.disabled = true;
    addMessage("assistant", "Boss, your browser does not support Web Speech Recognition. Use Chrome or Edge, or type commands below.");
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = "en-IN";

  recognition.onstart = () => {
    listening = true;
    setStatus("Listening", "listening");
  };

  recognition.onend = () => {
    if (listening) {
      try {
        recognition.start();
      } catch (_) {
        setTimeout(() => {
          try { recognition.start(); } catch (_) {}
        }, 500);
      }
    } else {
      setStatus("Ready", "ready");
    }
  };

  recognition.onerror = (event) => {
    if (event.error === "not-allowed") {
      listening = false;
      setStatus("Mic Blocked", "error");
      addMessage("assistant", "Boss, microphone permission is blocked. Allow microphone access in your browser settings.");
    }
  };

  recognition.onresult = (event) => {
    let finalText = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) {
        finalText += event.results[i][0].transcript + " ";
      }
    }
    finalText = finalText.trim();
    if (!finalText || busy || window.speechSynthesis.speaking) return;

    // Continuous command mode: no wake word required.
    // Every completed phrase is treated as a command/question.
    sendCommand(finalText);
  };
}

listenBtn.addEventListener("click", () => {
  if (!recognition) setupRecognition();
  if (!recognition) return;
  listening = true;
  try {
    recognition.start();
  } catch (_) {
    setStatus("Listening", "listening");
  }
});

stopBtn.addEventListener("click", () => {
  listening = false;
  if (recognition) recognition.stop();
  window.speechSynthesis.cancel();
  setStatus("Ready", "ready");
});

muteBtn.addEventListener("click", () => {
  muted = !muted;
  muteBtn.textContent = muted ? "Unmute Voice" : "Mute Voice";
  if (muted) window.speechSynthesis.cancel();
  addMessage("assistant", muted ? "Boss, voice output is muted." : "Boss, voice output is enabled.");
});

clearBtn.addEventListener("click", () => {
  chatLog.innerHTML = "";
  history = [];
  addMessage("assistant", "Boss, conversation cleared. I am ready again.");
});

commandForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const command = commandInput.value.trim();
  commandInput.value = "";
  sendCommand(command);
});

document.querySelectorAll(".quick-actions button").forEach(button => {
  button.addEventListener("click", () => {
    sendCommand(button.dataset.command);
  });
});

window.speechSynthesis?.addEventListener?.("voiceschanged", () => {});
setupRecognition();
