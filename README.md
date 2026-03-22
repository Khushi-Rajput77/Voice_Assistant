# ⚡ Jarvis — AI Voice Assistant

A feature-rich desktop voice assistant built with PyQt6, featuring a stunning neon dark-theme UI, real-time AI chat, weather lookup, email sending, reminders, and web search — all controllable by voice or keyboard.

---

## ✨ Features

| Page | What it does |
|---|---|
| 🏠 **Home** | Mic button for voice commands, type-to-run input, quick chips |
| 🌤 **Weather** | Live weather for any city via OpenWeatherMap |
| 🧠 **AI Chat** | Natural language chat powered by Groq + LLaMA 3.3 70B |
| 📧 **Email** | Send Gmail emails directly from the app |
| ⏰ **Reminders** | Background timers with popup + voice alerts |
| 🔍 **Search** | Google, YouTube, Wikipedia — all in one place |
| ⚙ **Settings** | Custom commands, privacy/audit log, error monitor |

---

## 🖥 Requirements

- Python 3.9+
- A microphone (optional — app works without one via keyboard)
- Internet connection for Weather, AI, Email, and Voice Recognition

---

## 📦 Installation

### 1. Clone the repo

```bash
git clone https://github.com/your-username/jarvis.git
cd jarvis
```

### 2. Install dependencies

**Core (required):**
```bash
pip install PyQt6 python-dotenv requests
```

**Voice (optional — for mic input and text-to-speech):**
```bash
pip install SpeechRecognition pyttsx3 pyaudio
```

> On Windows, if `pyaudio` fails: `pip install pipwin && pipwin install pyaudio`  
> On Linux: `sudo apt install portaudio19-dev python3-pyaudio`  
> On macOS: `brew install portaudio && pip install pyaudio`

**AI Chat (optional):**
```bash
pip install groq
```

**Wikipedia Search (optional):**
```bash
pip install wikipedia
```

**Install everything at once:**
```bash
pip install PyQt6 python-dotenv requests SpeechRecognition pyttsx3 pyaudio groq wikipedia
```

---

## ⚙ Configuration

Create a `.env` file in the same folder as `jarvis.py`:

```env
# Assistant name (shown in UI and spoken responses)
ASSISTANT_NAME=Jarvis

# OpenWeatherMap — free tier works fine
# Get key at: https://openweathermap.org/api
WEATHER_API_KEY=your_openweathermap_key_here

# Groq — free, very fast LLaMA inference
# Get key at: https://console.groq.com
GROQ_API_KEY=your_groq_key_here

# Gmail — use an App Password, NOT your real password
# Generate at: https://myaccount.google.com/apppasswords
EMAIL_ADDRESS=your_gmail@gmail.com
EMAIL_PASSWORD=your_16_char_app_password
```

> **All fields are optional.** Features that lack a key are gracefully disabled with a clear ✗ badge in the UI.

---

## 🚀 Running the App

```bash
python jarvis.py
```

---

## 🗣 Voice Commands

Speak into the mic (or type in the Home input box):

| Say... | Result |
|---|---|
| `"what time is it"` | Speaks the current time |
| `"what is today's date"` | Speaks today's date |
| `"joke"` | Tells a programmer joke |
| `"weather in Tokyo"` | Opens Weather page for Tokyo |
| `"who is Einstein"` | Searches Wikipedia |
| `"search dark matter"` | Googles the query |
| `"youtube lo-fi music"` | Searches YouTube |
| `"email"` | Opens the Email page |
| `"remind me"` | Opens the Reminders page |
| `"settings"` | Opens the Settings page |
| *(anything else)* | Sent to AI Chat (LLaMA 3.3) |

---

## 🛠 Custom Commands

In **Settings → Custom Commands**, add your own trigger phrases and responses.  
These are saved to `custom_commands.json` and persist across restarts.

**Example:**

| Trigger | Response |
|---|---|
| `open youtube` | `Opening YouTube for you!` |
| `good morning` | `Good morning! Have a great day!` |

Custom commands are checked **before** built-in commands, so they always take priority.

---

## 📁 Project Structure

```
jarvis/
├── jarvis.py               ← Main application (single file)
├── .env                    ← API keys and config (create this yourself)
├── custom_commands.json    ← Auto-created when you add custom commands
└── README.md
```

---

## 🔒 Security & Privacy

- All API keys are loaded from `.env` — never hardcoded
- Email password is never displayed in the UI
- Voice commands are logged with sensitive data auto-masked (emails, phone numbers hidden)
- All network calls use HTTPS/TLS
- Data is only sent to: OpenWeatherMap, Groq, and Gmail SMTP
- Audit log and error log are viewable (and clearable) in Settings

---

## 🧩 Optional Dependencies Summary

| Package | Purpose | Required? |
|---|---|---|
| `PyQt6` | Desktop UI framework | ✅ Yes |
| `python-dotenv` | Load `.env` config | ✅ Yes |
| `requests` | Weather API calls | ✅ Yes |
| `SpeechRecognition` | Microphone input | ⬜ Optional |
| `pyttsx3` | Text-to-speech output | ⬜ Optional |
| `pyaudio` | Audio device access | ⬜ Optional |
| `groq` | LLaMA AI chat | ⬜ Optional |
| `wikipedia` | Wikipedia search | ⬜ Optional |

---

## 🐛 Troubleshooting

**App won't start:**  
→ Make sure PyQt6 is installed: `pip install PyQt6`

**Mic not working:**  
→ Check Settings → Error Log for details  
→ Ensure `pyaudio` and `SpeechRecognition` are installed  
→ Plug in a microphone before launching

**AI Chat says "not configured":**  
→ Add `GROQ_API_KEY` to your `.env` file  
→ Get a free key at https://console.groq.com

**Weather shows "API key not set":**  
→ Add `WEATHER_API_KEY` to `.env`  
→ Get a free key at https://openweathermap.org/api

**Gmail login failed:**  
→ Use an App Password, not your Gmail password  
→ Enable 2FA first, then generate at https://myaccount.google.com/apppasswords

**Streamlit warnings in terminal:**  
→ These are harmless — see the note at the bottom of this file

---

## 📄 License

MIT — free to use, modify, and distribute.