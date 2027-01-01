import ctypes
import threading
import time


class EndlessLoopError(Exception):
    def __str__(self):
        return "This takes too long - is there an endless loop?"


class TimeLimit:
    def __init__(self, longest_seconds):
        self.longest_seconds = longest_seconds
        self.check_interval = 0.25
        self.guarded_thread_id = threading.get_ident()
        self.lock = threading.Lock()
        self.deadline = None
        self.has_interrupted = False
        threading.Thread(target=self.watch, daemon=True).start()

    def __enter__(self):
        with self.lock:
            self.deadline = time.monotonic() + self.longest_seconds
            self.has_interrupted = False
        return self

    def __exit__(self, error_type, error, traceback):
        with self.lock:
            self.deadline = None
            if self.has_interrupted:
                self.raise_in_guarded_thread(None)

    def watch(self):
        while True:
            time.sleep(self.check_interval)
            with self.lock:
                if self.deadline is not None and time.monotonic() > self.deadline:
                    self.deadline = None
                    self.has_interrupted = True
                    self.raise_in_guarded_thread(EndlessLoopError)

    def raise_in_guarded_thread(self, error_type):
        error_reference = None if error_type is None else ctypes.py_object(error_type)
        ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(self.guarded_thread_id),
                                                   error_reference)
