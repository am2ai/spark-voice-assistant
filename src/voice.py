import os
import sys
import uuid
from datetime import date, datetime, timezone
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from elevenlabs.core import ApiError
from elevenlabs.play import play


DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"  # George
GEORGE_RETIREMENT_DATE = date(2026, 12, 31)
VOICE_ID_HINT = "Set ELEVENLABS_VOICE_ID to a voice available to your account. Continuing with text replies."


def get_voice_id() -> str | None:
    voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_VOICE_ID
    if voice_id == DEFAULT_VOICE_ID and datetime.now(timezone.utc).date() > GEORGE_RETIREMENT_DATE:
        print(VOICE_ID_HINT, file=sys.stderr)
        return None
    return voice_id


@cache
def _get_speech_client() -> ElevenLabs:
    return ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))


def replay(path: Path) -> None:
    try:
        play(path.read_bytes())
    except Exception:
        print(f"Could not play {path}. Check that the WAV exists and ffplay is installed.", file=sys.stderr)


def speak(text: str, *, voice_id: str | None = None) -> Path | None:
    try:
        load_dotenv()
        if voice_id is None:
            voice_id = get_voice_id()
            if voice_id is None:
                return None
        client = _get_speech_client()
        audio_stream = client.text_to_speech.convert(
            text=text,
            voice_id=voice_id,
            model_id="eleven_multilingual_v2",
            output_format="wav_24000",
            voice_settings=VoiceSettings(
                stability=0.5,
                similarity_boost=0.5
            )
        )
        audio = b"".join(audio_stream)
        if not audio:
            print("ElevenLabs returned no audio for this reply.", file=sys.stderr)
            return None

        # Unique filename for saving
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_id = uuid.uuid4().hex[:6]
        path = Path("assets/voice_samples") / f"output_{timestamp}_{file_id}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(audio)
    except ApiError as error:
        print(f"ElevenLabs request failed (HTTP {error.status_code}). Check the API key, voice ID, and available credits.", file=sys.stderr)
        return None
    except Exception:
        print("Could not generate or save audio. Check your connection and the output directory.", file=sys.stderr)
        return None

    replay(path)
    return path
