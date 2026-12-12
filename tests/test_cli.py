import io
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


ENTRY_POINT = Path(__file__).resolve().parents[1] / "src" / "main.py"


class OfflineDemoTests(unittest.TestCase):
    def run_cli(self, *args):
        # A fresh Python install has no live-chat SDKs in site-packages.
        return subprocess.run(
            [sys.executable, "-I", "-S", str(ENTRY_POINT), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def run_spoken_demo(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", [str(ENTRY_POINT), "--demo", "--local-speech"]):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                runpy.run_path(str(ENTRY_POINT), run_name="__main__")
        return stdout.getvalue(), stderr.getvalue()

    def test_local_speech_requires_demo(self):
        result = self.run_cli("--local-speech")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--local-speech requires --demo", result.stderr)

    def test_local_speech_reads_only_the_printed_reply(self):
        platforms = [
            ("win32", "powershell.exe", ["-NoProfile", "-NonInteractive", "-Command"]),
            ("darwin", "say", []),
            ("linux", "espeak-ng", ["--stdin"]),
            ("linux", "espeak", ["--stdin"]),
            ("linux", "spd-say", ["--wait", "--pipe-mode"]),
        ]
        for platform, executable, flags in platforms:
            with self.subTest(engine=executable), patch.object(sys, "platform", platform):
                installed = {executable: executable}
                with patch("shutil.which", side_effect=installed.get), patch("subprocess.run") as run:
                    output, errors = self.run_spoken_demo()
                self.assertEqual(errors, "")
                run.assert_called_once()
                command = run.call_args.args[0]
                self.assertTrue(command[0].endswith(executable))
                self.assertEqual(command[1:1 + len(flags)], flags)
                self.assertTrue(run.call_args.kwargs["check"])
                self.assertGreater(run.call_args.kwargs["timeout"], 0)
                reply = output.split("S.P.A.R.K.: ")[1].strip()
                self.assertEqual(run.call_args.kwargs["input"].strip(), reply)
                self.assertNotIn(reply, " ".join(command))

    def test_missing_speech_engine_keeps_text_demo(self):
        with patch.object(sys, "platform", "linux"), patch("shutil.which", return_value=None):
            with patch("subprocess.run") as run:
                output, errors = self.run_spoken_demo()
        run.assert_not_called()
        self.assertIn("The Moon is mostly rock", output)
        self.assertIn("Local speech", errors)

    def test_failed_or_stalled_playback_keeps_text_demo(self):
        failures = [
            OSError(),
            subprocess.CalledProcessError(1, "say"),
            subprocess.TimeoutExpired("say", 20),
        ]
        for error in failures:
            with self.subTest(error=error), patch.object(sys, "platform", "darwin"):
                with patch("subprocess.run", side_effect=error):
                    output, errors = self.run_spoken_demo()
                self.assertIn("The Moon is mostly rock", output)
                self.assertIn("Local speech", errors)

    def test_demo_runs_without_packages_or_input(self):
        result = self.run_cli("--demo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("sample exchange", result.stdout)
        self.assertIn("You:", result.stdout)
        self.assertIn("S.P.A.R.K.:", result.stdout)

    def test_demo_rejects_live_speech(self):
        result = self.run_cli("--demo", "--speak")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--speak", result.stderr)


if __name__ == "__main__":
    unittest.main()
