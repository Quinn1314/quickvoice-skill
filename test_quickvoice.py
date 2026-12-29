"""Run with python -m unittest discover. Real synthesis is optional."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

from quickvoice import read_text, verify_models

ROOT = Path(__file__).resolve().parent


class UnitTests(unittest.TestCase):
    def test_text_accepts_utf8(self):
        self.assertEqual(read_text(io.BytesIO("你好。".encode())), "你好。")

    def test_empty(self):
        with self.assertRaises(ValueError):
            read_text(io.BytesIO(b" "))

    def test_long(self):
        with self.assertRaises(ValueError):
            read_text(io.BytesIO(b"x" * 101))

    def test_bounded(self):
        with self.assertRaises(ValueError):
            read_text(io.BytesIO(b"x" * 10000))

    def test_nul(self):
        with self.assertRaises(ValueError):
            read_text(io.BytesIO(b"hi\x00"))

    def test_invalid_utf8(self):
        with self.assertRaises(UnicodeError):
            read_text(io.BytesIO(b"\xff"))

    def test_wrong_model(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                verify_models(Path(directory))

    def test_bad_cli_returns_without_loading_model(self):
        r = subprocess.run([sys.executable, str(ROOT / "speak.py"),
                            "--model-dir", "missing"],
                           input=b"", capture_output=True, cwd=ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, b"")

    @unittest.skipUnless(os.environ.get("QUICKVOICE_TEST_MODELS"), "Set QUICKVOICE_TEST_MODELS to verified local files.")
    def test_real_synthesis_unique_wav(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for _ in range(2):
                result = subprocess.run(
                    [sys.executable, "-B", str(ROOT / "speak.py"),
                     "--model-dir", os.environ["QUICKVOICE_TEST_MODELS"],
                     "--out-dir", directory, "--speaker", "mei", "--metrics"],
                    input="你好呀，今天过得怎么样？".encode(),
                    cwd=ROOT, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
                path = Path(result.stdout.decode().strip())
                self.assertTrue(path.is_file())
                with wave.open(str(path), "rb") as sound:
                    self.assertEqual(sound.getnchannels(), 1)
                    self.assertEqual(sound.getframerate(), 24000)
                    self.assertEqual(sound.getsampwidth(), 2)
                    self.assertGreater(sound.getnframes(), 0)
                paths.append(path)
            self.assertNotEqual(*paths)

    def test_create_voice_requires_consent(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "create_voice.py"),
             "--model-dir", "missing", "--audio", "missing.wav",
             "--transcript-file", "missing.txt"],
            capture_output=True, cwd=ROOT)
        self.assertEqual(result.returncode, 2)

    @unittest.skipUnless(os.environ.get("QUICKVOICE_TEST_ENCODER") and os.environ.get("QUICKVOICE_TEST_MODELS"),
                         "Set QUICKVOICE_TEST_ENCODER=1 and QUICKVOICE_TEST_MODELS to run the optional encode test.")
    def test_stock_sample_encode_and_reload(self):
        # Use only an original sentence synthesized with the publisher's stock
        # voice, never a person's private recording.
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            models = os.environ["QUICKVOICE_TEST_MODELS"]
            sentence = "你好呀，今天我们慢慢聊一聊。天气很好，记得出去走走，放松一下心情。"
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "speak.py"), "--model-dir", models,
                 "--speaker", "mei", "--out-dir", directory],
                input=sentence.encode(), cwd=ROOT, capture_output=True, check=True, timeout=60)
            sample = Path(result.stdout.decode().strip())
            with wave.open(str(sample), "rb") as sound:
                self.assertGreaterEqual(sound.getnframes() / sound.getframerate(), 5)
            transcript = temp / "transcript.txt"
            transcript.write_text(sentence, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "create_voice.py"), "--model-dir", models,
                 "--audio", str(sample), "--transcript-file", str(transcript),
                 "--private-dir", str(temp / "profile"), "--i-have-consent"],
                cwd=ROOT, capture_output=True, check=True, timeout=60)
            config = Path(result.stdout.decode().strip())
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "speak.py"), "--model-dir", models,
                 "--voice-config", str(config), "--out-dir", directory],
                input="你好，很开心见到你。".encode(), cwd=ROOT,
                capture_output=True, check=True, timeout=60)
            with wave.open(result.stdout.decode().strip(), "rb") as sound:
                self.assertEqual(sound.getframerate(), 24000)
                self.assertGreater(sound.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()

