"""Opt-in local clap detector. Releases the microphone before activating voice."""
import array
import math
import queue
import threading
import time


def rms_level(data):
    samples = array.array('h')
    samples.frombytes(data)
    if not samples:
        return 0.0
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples))


class ClapDetector:
    def __init__(self, callback, threshold=3500):
        self.callback = callback
        self.threshold = threshold
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        if self.thread and self.thread.is_alive():
            return
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)

    def _listen(self):
        result = None
        try:
            import sounddevice as sd
            blocks = queue.Queue(maxsize=8)
            device = sd.query_devices(None, 'input')
            rate = int(device['default_samplerate'])
            def receive(indata, frames, timing, status):
                try:
                    blocks.put_nowait(bytes(indata))
                except queue.Full:
                    pass
            # Opening and closing a mic can make a pop; ignore the first second.
            started = time.monotonic()
            with sd.RawInputStream(samplerate=rate, blocksize=2048, dtype='int16', channels=1, callback=receive):
                while not self.stop_event.is_set():
                    try:
                        data = blocks.get(timeout=.15)
                    except queue.Empty:
                        continue
                    if time.monotonic() - started > 1.0 and rms_level(data) >= self.threshold:
                        result = ('clap', None)
                        break
        except Exception as exc:
            if not self.stop_event.is_set():
                result = ('error', str(exc))
        # Tell the UI only after the microphone stream has closed.
        if result and not self.stop_event.is_set():
            self.callback(result)
