import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis import voice


class FakeStream:
    def __init__(self, **kwargs):
        self.callback = kwargs["callback"]

    def __enter__(self):
        self.callback(b"audio", 5, None, None)
        return self

    def __exit__(self, *args):
        return False


class FakeRecognizer:
    def __init__(self, model, rate):
        self.rate = rate

    def AcceptWaveform(self, block):
        return block == b"audio"

    def Result(self):
        return '{"text":"hello jarvis"}'


class VoiceTests(unittest.TestCase):
    def test_one_audio_turn_becomes_a_transcript(self):
        fake_sound = types.SimpleNamespace(
            query_devices=lambda *args: {"default_samplerate": 16000},
            RawInputStream=FakeStream,
        )
        fake_vosk = types.SimpleNamespace(
            KaldiRecognizer=FakeRecognizer,
            Model=lambda path: object(),
            SetLogLevel=lambda value: None,
        )
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(voice, "MODEL_PATH", Path(folder)), \
             patch.dict(sys.modules, {"sounddevice": fake_sound, "vosk": fake_vosk}):
            messages = []
            result = voice.Listener().listen(threading.Event(), messages.append)
        self.assertEqual(result, "hello jarvis")
        self.assertIn("LISTENING — SPEAK NOW", messages)


if __name__ == "__main__":
    unittest.main()
