import argparse
import html
import os
import shutil
import subprocess
import sys


def local_speech_command():
    if sys.platform == "win32":
        powershell = os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"),
            r"System32\WindowsPowerShell\v1.0\powershell.exe",
        )
        script = (
            "$ErrorActionPreference = 'Stop'; "
            "Add-Type -AssemblyName System.Speech; "
            "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "try { $voice.Speak([Console]::In.ReadToEnd()) } finally { $voice.Dispose() }"
        )
        return [powershell, "-NoProfile", "-NonInteractive", "-Command", script]
    if sys.platform == "darwin":
        return ["/usr/bin/say"]
    if sys.platform.startswith("linux"):
        espeak = shutil.which("espeak-ng") or shutil.which("espeak")
        if espeak:
            return [espeak, "--stdin"]
        dispatcher = shutil.which("spd-say")
        if dispatcher:
            return [dispatcher, "--wait", "--pipe-mode"]
    return None


def speak_demo_reply(reply):
    command = local_speech_command()
    if command is None:
        print("Local speech unavailable. No supported speech engine found.", file=sys.stderr)
        return

    try:
        subprocess.run(
            command,
            input=reply + "\n",
            encoding="utf-8",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        print("Local speech failed. Check your system voice and audio output.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Chat with S.P.A.R.K. in your terminal.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--demo", action="store_true", help="Show an offline sample exchange and exit.")
    modes.add_argument("--speak", action="store_true", help="Read live chat replies aloud using ElevenLabs.")
    parser.add_argument(
        "--local-speech", action="store_true", help="Read the --demo reply using a system voice."
    )
    args = parser.parse_args()
    if args.local_speech and not args.demo:
        parser.error("--local-speech requires --demo")

    if args.demo:
        print("S.P.A.R.K. offline demo (sample exchange)")
        print("You: What is the Moon made of?")
        reply = "The Moon is mostly rock, with a small metallic core."
        print(f"S.P.A.R.K.: {reply}", flush=True)
        if args.local_speech:
            speak_demo_reply(reply)
        return

    try:
        from dotenv import load_dotenv
        from openai import OpenAIError
        from graph import build_conversation_graph
    except ModuleNotFoundError:
        parser.exit(1, "For live chat, install the dependencies with python -m pip install -r requirements.txt\n")
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        parser.exit(1, "Set OPENAI_API_KEY for live chat, or run with --demo for the offline sample.\n")

    speech = None
    last_recording = None
    if args.speak:
        if os.getenv("ELEVENLABS_API_KEY"):
            try:
                import voice as speech
            except ModuleNotFoundError:
                print("Speech dependencies are missing. Continuing with text replies.", file=sys.stderr)
        else:
            print("Set ELEVENLABS_API_KEY to enable speech. Continuing with text replies.", file=sys.stderr)

    voice_id = speech.get_voice_id() if speech is not None else None

    print("\nWelcome to S.P.A.R.K. — Your Speech-Powered Agent for Reasoning & Knowledge")
    if voice_id is not None:
        print("Type '/replay' to hear the last saved reply.")
    print("Type 'exit' to quit.\n")

    graph = build_conversation_graph()

    while True:
        try:
            user_input = input("You: ")
        except EOFError:
            break
        user_input = html.escape(user_input.strip())
        if user_input.lower() in ["exit", "quit"]:
            break
        if user_input.lower() == "/replay":
            if last_recording is None:
                print("No spoken reply has been saved in this session.")
            else:
                speech.replay(last_recording)
            continue

        try:
            response = graph.invoke({"input": user_input})
        except OpenAIError:
            parser.exit(1, "OpenAI could not complete the request. Check your connection, API key, and model access.\n")
        output = response.get("output", "")
        print(f"S.P.A.R.K.: {output}", flush=True)
        if voice_id is not None:
            voice_id = speech.get_voice_id()
            if voice_id is None:
                continue
            recording = speech.speak(output, voice_id=voice_id)
            if recording is not None:
                last_recording = recording


if __name__ == "__main__":
    main()
