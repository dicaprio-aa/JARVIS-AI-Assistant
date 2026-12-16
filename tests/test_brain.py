import datetime
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from jarvis import brain


class FakeOllama(BaseHTTPRequestHandler):
    received = None
    response_code = 200

    def do_GET(self):
        data = json.dumps({"models": [{"name": "llama3.2:3b"}]}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        size = int(self.headers["Content-Length"])
        type(self).received = json.loads(self.rfile.read(size))
        self.send_response(type(self).response_code)
        self.end_headers()
        self.wfile.write(json.dumps({"message": {"content": "Hello, Ashiq!"}}).encode())

    def log_message(self, format, *args):
        pass


class BrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.previous_url = brain.BASE_URL
        brain.BASE_URL = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        brain.BASE_URL = cls.previous_url
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def setUp(self):
        FakeOllama.response_code = 200

    def test_chat_uses_local_service_and_preserves_context(self):
        previous = [{"role": "user", "content": "My name is Ashiq."},
                    {"role": "assistant", "content": "Nice to meet you."}]
        self.assertEqual(brain.chat(previous, "Say hello"), "Hello, Ashiq!")
        payload = FakeOllama.received
        self.assertEqual(payload["model"], "llama3.2:3b")
        self.assertEqual(payload["messages"][-3:], previous + [{"role": "user", "content": "Say hello"}])
        self.assertFalse(payload["stream"])

    def test_missing_model_is_explained(self):
        FakeOllama.response_code = 404
        with self.assertRaisesRegex(brain.BrainError, "ollama pull llama3.2:3b"):
            brain.chat([], "hello")

    def test_status_identifies_installed_model(self):
        self.assertEqual(brain.status(), "AI READY")

    def test_time_and_date_use_computer_clock(self):
        now = datetime.datetime(2026, 12, 16, 18, 7)
        self.assertEqual(brain.local_answer("Hey Jarvis, what time is it?", now), "It is 6:07 PM.")
        self.assertEqual(brain.local_answer("what's the date?", now), "Today is Wednesday, 16 December 2026.")
        self.assertIsNone(brain.local_answer("Explain how time works", now))


if __name__ == "__main__":
    unittest.main()
