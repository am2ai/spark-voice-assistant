import os
import sys
import uuid
from datetime import datetime
from functools import cache

from dotenv import load_dotenv
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from elevenlabs.core import ApiError
from elevenlabs.play import play


DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"  # George


@cache
def _get_speech_client() -> ElevenLabs:
    load_dotenv()
    return ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))


def speak(text: str):
    try:
        client = _get_speech_client()
        audio_stream = client.text_to_speech.convert(
            text=text,
            voice_id=os.getenv("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_VOICE_ID,
            model_id="eleven_multilingual_v2",
            output_format="wav_24000",
            voice_settings=VoiceSettings(
                stability=0.5,
                similarity_boost=0.5
            )
        )
        audio = b"".join(audio_stream)

        # Unique filename for saving
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_id = uuid.uuid4().hex[:6]
        filename = f"assets/voice_samples/output_{timestamp}_{file_id}.wav"

        os.makedirs("assets/voice_samples", exist_ok=True)
        with open(filename, "wb") as f:
            f.write(audio)

        play(audio)
    except ApiError as error:
        print(f"ElevenLabs request failed (HTTP {error.status_code}). Check the API key, voice ID, and available credits.", file=sys.stderr)
    except Exception:
        print("Could not generate, save, or play audio. Check your connection and FFmpeg installation.", file=sys.stderr)
