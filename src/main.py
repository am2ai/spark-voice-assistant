import argparse
import html
import os
import sys


def main():
    parser = argparse.ArgumentParser(description="Chat with S.P.A.R.K. in your terminal.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--demo", action="store_true", help="Show an offline sample exchange and exit.")
    modes.add_argument("--speak", action="store_true", help="Read live chat replies aloud using ElevenLabs.")
    args = parser.parse_args()

    if args.demo:
        print("S.P.A.R.K. offline demo (sample exchange)")
        print("You: What is the Moon made of?")
        print("S.P.A.R.K.: The Moon is mostly rock, with a small metallic core.")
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

    speak_reply = None
    if args.speak:
        if os.getenv("ELEVENLABS_API_KEY"):
            try:
                from voice import speak as speak_reply
            except ModuleNotFoundError:
                print("Speech dependencies are missing. Continuing with text replies.", file=sys.stderr)
        else:
            print("Set ELEVENLABS_API_KEY to enable speech. Continuing with text replies.", file=sys.stderr)

    print("\nWelcome to S.P.A.R.K. — Your Speech-Powered Agent for Reasoning & Knowledge")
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

        try:
            response = graph.invoke({"input": user_input})
        except OpenAIError:
            parser.exit(1, "OpenAI could not complete the request. Check your connection, API key, and model access.\n")
        output = response.get("output", "")
        print(f"S.P.A.R.K.: {output}", flush=True)
        if speak_reply is not None:
            speak_reply(output)


if __name__ == "__main__":
    main()
