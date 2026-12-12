# spark-voice-assistant

A modular, speech-powered assistant built using GPT, ElevenLabs, and LangGraph. Designed for simplicity, clarity, and future expansion.

## Try the offline demo

From the cloned repository, run this command with Python 3.10 or later (tested with Python 3.13).

```bash
python src/main.py --demo
```

The demo prints a sample question and answer, then exits. To hear the answer aloud with your computer's default voice, run this instead.

```bash
python src/main.py --demo --local-speech
```

Both commands run offline with the Python standard library. You can skip API keys, Python package installation, and FFmpeg.

- **Windows** uses an installed Windows voice through Windows PowerShell and System.Speech.
- **macOS** uses the built-in `say` command.
- **Linux** uses the first available command on your `PATH` from `espeak-ng`, `espeak`, and `spd-say`. Some distributions ship without a speech engine.

If playback fails or a supported engine is missing, the demo still prints the answer and shows a short warning. Local speech is available only with `--demo`.

## S.P.A.R.K. — Speech-Powered Agent for Reasoning & Knowledge

**S.P.A.R.K.** is a lightweight terminal assistant. Type a message to get a text reply. Enable speech to hear the reply aloud.

Built during the [Microsoft AI Agents Hackathon 2025](https://microsoft.github.io/AI_Agents_Hackathon/), the system demonstrates agentic flow control with:

- **OpenAI GPT-4o** — Language reasoning & dialogue
- **ElevenLabs** — Expressive voice synthesis
- **LangGraph** — Modular state graph for agent logic

---

## 🔧 Features

- ✉️ Text-based AI assistant (GPT-4o by default)
- 🎧 Optional system voice for the offline demo and ElevenLabs speech for live chat
- 📂 ElevenLabs replies saved as `.wav` files in `assets/voice_samples/`
- ⚖️ Modular agent logic via LangGraph
- ❄️ Graceful fallback to text-only output

---

## 📆 Technologies Used

| Tool         | Role                               |
|--------------|------------------------------------|
| OpenAI GPT-4o| Language model                     |
| ElevenLabs   | Text-to-speech voice generation   |
| LangGraph    | State management & agent logic    |
| Python       | Core language                     |
| Cursor IDE   | AI-native coding environment      |

---

## Live chat

In a Python virtual environment, install the live chat dependencies:

```bash
python -m pip install -r requirements.txt
```

Set your own `OPENAI_API_KEY` in the environment, or copy `env.example` to `.env` in the project root and set it there. Live prompts go to OpenAI and use your account's API credits.

Live chat defaults to `gpt-4o`. To use another model, set `OPENAI_MODEL` in the same environment or `.env` file to a Chat Completions model ID your account can access.

```bash
python src/main.py
```

Type a message to see the reply, or type `exit` to quit.

### Optional ElevenLabs speech

To also hear each reply, set your own `ELEVENLABS_API_KEY` and install FFmpeg with `ffplay` on your `PATH`. [FFmpeg downloads](https://ffmpeg.org/download.html)

```bash
python src/main.py --speak
```

In this mode S.P.A.R.K. sends reply text to ElevenLabs, using your account's speech credits. It saves each reply as a WAV file in `assets/voice_samples/` under the directory where you started the app.

Type `/replay` to hear the last WAV saved in this chat session. Replay reads the file locally and uses no additional OpenAI or ElevenLabs credits.

**Privacy.** Recordings stay on disk after you quit. Delete them when you no longer need them. Git ignores `.env` files and the recordings folder, but cloud storage services may still sync them. The offline demo saves no recordings, even with `--local-speech`.

A restricted ElevenLabs key needs **Text to Speech** access. You can leave **Voices Read** off. On the Free plan, use a voice saved to your account with Voice Design. In **My Voices**, open that voice’s menu, choose **Copy voice ID**, and set `ELEVENLABS_VOICE_ID` alongside your API keys. ElevenLabs restricts Voice Library voices on the free API. [Voice types and API access](https://elevenlabs.io/docs/overview/capabilities/voices)

Through December 31, 2026, S.P.A.R.K. defaults to George (`JBFqnCBsd6RMkjVDRZzb`) for accounts that have access to that voice. A December 8 test on an existing free account generated one 24 kHz WAV with George and played it twice from that single request. Starting January 1, 2027 (UTC), set a different, eligible voice ID to enable speech. If the ID is missing or still points to George, the app continues in text mode. [ElevenLabs default voice retirement](https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices)

---

## 📁 Project Structure

```text
spark-voice-assistant/
├── src/
│   ├── main.py             # Entry point
│   ├── graph.py            # LangGraph agent logic
│   └── voice.py            # ElevenLabs interface
├── assets/
│   └── voice_samples/      # Created when saving spoken replies
├── env.example             # Configuration template for live use
├── requirements.txt
├── README.md
```

---

## License

The [MIT license](LICENSE) covers the project’s source code. ElevenLabs’ terms apply to audio generated with ElevenLabs, including attribution and commercial use under the plan you used to generate it. See the [ElevenLabs publishing guidance](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform).

---

## 🎥 Original hackathon demo

A video demonstration accompanied the April 2025 hackathon submission. The recording is now private. [Original Microsoft hackathon entry](https://github.com/microsoft/AI_Agents_Hackathon/issues/668)

---

## 📄 Submission Note

S.P.A.R.K. was designed and submitted solo by @am2ai in under 12 hours.

> This is a **prototype** created for educational and hackathon purposes. While functional, it is a base for future exploration and experimentation.

---

## 📌 Future Enhancements (Optional)

- Integration with Notion or productivity tools
- Memory & personalization
- Web or mobile interface
- Long-form multi-turn memory

Not part of current submission, but design allows for easy evolution.

### 🚀 Advanced Concept: Voice AI Bridge for VS Code

A proposed VS Code extension would let developers talk to S.P.A.R.K. while coding in the editor.

---

✨ Thank you for reviewing S.P.A.R.K. Let it ignite your curiosity.
