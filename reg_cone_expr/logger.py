import sys
import time

class Logger:
    def __init__(self, debug: bool = True):
        self.debug = debug
        self.start_time = time.monotonic()

    def configure(self, debug: bool, reset_time: bool = True) -> None:
        self.debug = debug
        if reset_time:
            self.start_time = time.monotonic()

    def log(self, message: str) -> None:
        if not self.debug:
            return
        elapsed = time.monotonic() - self.start_time
        print(f"[+{elapsed:6.1f}s] {message}", file=sys.stderr, flush=True)


logger = Logger()
