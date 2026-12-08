import io
import os
import runpy
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


SRC = Path(__file__).resolve().parents[1] / "src"


class LiveChatTests(unittest.TestCase):
    def setUp(self):
        self.chat = Mock(return_value={"output": "Hello back."})
        self.convert = Mock(return_value=[b"sample ", b"audio"])
        self.play = Mock()
        self.clock = Mock(wraps=datetime)
        client = SimpleNamespace(text_to_speech=SimpleNamespace(convert=self.convert))
        self.speech_client = Mock(return_value=client)
        self.modules = {
            "dotenv": SimpleNamespace(load_dotenv=lambda: None),
            "openai": SimpleNamespace(OpenAIError=RuntimeError),
            "graph": SimpleNamespace(
                build_conversation_graph=lambda: SimpleNamespace(invoke=self.chat)
            ),
            "elevenlabs": SimpleNamespace(VoiceSettings=dict),
            "elevenlabs.client": SimpleNamespace(ElevenLabs=self.speech_client),
            "elevenlabs.core": SimpleNamespace(ApiError=type("ApiError", (Exception,), {})),
            "elevenlabs.play": SimpleNamespace(play=self.play),
        }

    def run_chat(self, args, inputs, *, voice_id="account-voice", now=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with ExitStack() as stack:
            directory = stack.enter_context(tempfile.TemporaryDirectory())
            stack.callback(os.chdir, Path.cwd())
            os.chdir(directory)
            env = {"OPENAI_API_KEY": "offline", "ELEVENLABS_API_KEY": "offline"}
            if voice_id is not None:
                env["ELEVENLABS_VOICE_ID"] = voice_id
            stack.enter_context(patch.dict(os.environ, env, clear=True))
            stack.enter_context(patch.dict(sys.modules, self.modules))
            sys.modules.pop("voice", None)
            stack.enter_context(patch.object(sys, "path", [str(SRC), *sys.path]))
            if now is not None:
                self.clock.now.return_value = now
                stack.enter_context(patch("voice.datetime", self.clock))
            stack.enter_context(patch.object(sys, "argv", ["main.py", *args]))
            stack.enter_context(patch("builtins.input", side_effect=[*inputs, "exit"]))
            stack.enter_context(redirect_stdout(stdout))
            stack.enter_context(redirect_stderr(stderr))
            runpy.run_path(str(SRC / "main.py"), run_name="__main__")
            recordings = [p.read_bytes() for p in Path("assets/voice_samples").glob("*.wav")]
        return stdout.getvalue(), stderr.getvalue(), recordings

    def test_text_chat_with_speech_disabled(self):
        output, errors, recordings = self.run_chat([], ["/replay", "Hello"])
        self.assertIn("Hello back.", output)
        self.assertEqual(errors, "")
        self.chat.assert_called_once_with({"input": "Hello"})
        self.speech_client.assert_not_called()
        self.assertEqual(recordings, [])

    def test_spoken_reply_and_local_replay(self):
        before_retirement = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        output, errors, recordings = self.run_chat(
            ["--speak"], ["Hello", "/replay"], voice_id=None, now=before_retirement
        )
        self.assertIn("Hello back.", output)
        self.assertEqual(errors, "")
        self.chat.assert_called_once_with({"input": "Hello"})
        self.convert.assert_called_once()
        request = self.convert.call_args.kwargs
        self.assertEqual(request["text"], "Hello back.")
        self.assertEqual(request["voice_id"], "JBFqnCBsd6RMkjVDRZzb")
        self.assertEqual(request["output_format"], "wav_24000")
        self.assertEqual(recordings, [b"sample audio"])
        played = [call.args[0] for call in self.play.call_args_list]
        self.assertEqual(played, [recordings[0], recordings[0]])

    def test_chat_crossing_midnight_shows_one_hint_and_replays_saved_audio(self):
        before_midnight = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        midnight = datetime(2027, 1, 1, tzinfo=timezone.utc)

        def advance_to_midnight(_audio):
            self.clock.now.return_value = midnight

        self.play.side_effect = advance_to_midnight
        output, errors, recordings = self.run_chat(
            ["--speak"], ["First", "Second", "Third", "/replay"], voice_id=None, now=before_midnight
        )

        self.assertEqual(errors.count("Set ELEVENLABS_VOICE_ID"), 1)
        self.assertEqual(output.count("Hello back."), 3)
        self.assertEqual(self.chat.call_count, 3)
        self.convert.assert_called_once()
        self.assertEqual(recordings, [b"sample audio"])
        played = [call.args[0] for call in self.play.call_args_list]
        self.assertEqual(played, [recordings[0], recordings[0]])

    def test_missing_or_retired_voice_continues_in_text_after_retirement(self):
        after_retirement = datetime(2027, 1, 1, tzinfo=timezone.utc)
        for voice_id in (None, "   ", "JBFqnCBsd6RMkjVDRZzb"):
            with self.subTest(voice_id=voice_id):
                output, errors, recordings = self.run_chat(
                    ["--speak"], ["First", "Second"], voice_id=voice_id, now=after_retirement
                )
                self.assertEqual(output.count("Hello back."), 2)
                self.assertEqual(errors.count("Set ELEVENLABS_VOICE_ID"), 1)
                self.speech_client.assert_not_called()
                self.assertEqual(recordings, [])

    def test_configured_voice_works_after_retirement(self):
        after_retirement = datetime(2027, 1, 1, tzinfo=timezone.utc)
        _, errors, recordings = self.run_chat(
            ["--speak"], ["Hello"], voice_id=" account-voice ", now=after_retirement
        )
        self.assertEqual(errors, "")
        self.assertEqual(recordings, [b"sample audio"])
        self.convert.assert_called_once()
        self.assertEqual(self.convert.call_args.kwargs["voice_id"], "account-voice")

    def test_replay_keeps_latest_saved_reply_after_synthesis_fails(self):
        self.convert.side_effect = [[b"first"], [b"second"], OSError("offline"), []]
        _, errors, recordings = self.run_chat(
            ["--speak"], ["First", "Second", "Third", "Fourth", "/replay"]
        )
        self.assertIn("Could not generate or save audio", errors)
        self.assertIn("ElevenLabs returned no audio", errors)
        self.assertCountEqual(recordings, [b"first", b"second"])
        self.assertEqual(self.chat.call_count, 4)
        self.assertEqual(self.convert.call_count, 4)
        played = [call.args[0] for call in self.play.call_args_list]
        self.assertEqual(played, [b"first", b"second", b"second"])
