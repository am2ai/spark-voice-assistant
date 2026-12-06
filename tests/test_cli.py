import subprocess
import sys
import unittest
from pathlib import Path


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
