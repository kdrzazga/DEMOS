import argparse
import ast
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class TestAppFinder:

    def __init__(self, root):
        self.root = root
        self.ignored_tests = ['test_c64_frame','manger_test','sine_roots_test','breadbin_test','asian_test']

    def is_ignored(self, path):
        accepted_names = (path.stem, path.name, path.with_suffix("").as_posix(), path.as_posix())
        return any(name in self.ignored_tests for name in accepted_names)

    def find(self):
        listed = subprocess.run(["git", "ls-files", "-z", "*.py"], cwd=self.root, capture_output=True, check=True)
        paths = sorted(Path(name) for name in listed.stdout.decode("utf-8").split("\0") if name)
        return [path for path in paths if self._is_test_app(path)]

    def _is_test_app(self, path):
        full_path = self.root / path
        return ("test" in path.name.lower() and full_path.resolve() != Path(__file__).resolve()
                and self._has_main(full_path))

    def _has_main(self, path):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), str(path))
        return any(self._is_main_function(node) or self._is_main_guard(node) for node in tree.body)

    @staticmethod
    def _is_main_function(node):
        return isinstance(node, ast.FunctionDef) and node.name == "main"

    @staticmethod
    def _is_main_guard(node):
        return isinstance(node, ast.If) and "__name__" in ast.unparse(node.test) and "__main__" in ast.unparse(node.test)


class AppResult:

    def __init__(self, path, passed, outcome, output):
        self.path = path
        self.passed = passed
        self.outcome = outcome
        self.output = output


class ScreenCamera:

    def __init__(self, folder):
        self.folder = folder
        self.longest_capture_seconds = 15

    def capture(self, app_path):
        self.folder.mkdir(parents=True, exist_ok=True)
        picture_path = self.folder / ("_".join(app_path.with_suffix("").parts) + ".png")
        command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-draw_mouse", "0",
                   "-i", os.environ.get("DISPLAY", ":0"), "-frames:v", "1", str(picture_path)]
        try:
            subprocess.run(command, stdin=subprocess.DEVNULL, check=True, timeout=self.longest_capture_seconds)
        except (OSError, subprocess.SubprocessError) as error:
            print(f"::warning file={app_path.as_posix()}::No screenshot: {error}", flush=True)


class AppRunner:

    def __init__(self, root, seconds, screenshot_second, camera):
        self.root = root
        self.seconds = seconds
        self.screenshot_second = min(screenshot_second, seconds)
        self.camera = camera
        self.seconds_to_stop = 5
        self.environment = dict(os.environ, PYTHONPATH=str(root), PYTHONUNBUFFERED="1", PYTHONFAULTHANDLER="1",
                                PYTHONIOENCODING="utf-8")

    def run(self, path):
        with tempfile.TemporaryFile() as output_file:
            process = subprocess.Popen([sys.executable, str(self.root / path)], cwd=(self.root / path).parent,
                                       env=self.environment, stdin=subprocess.DEVNULL, stdout=output_file,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            started = time.monotonic()
            try:
                exit_code = self._wait_and_capture(process, path)
            except subprocess.TimeoutExpired:
                exit_code = None
                self._stop(process)
            elapsed = time.monotonic() - started
            output_file.seek(0)
            output = output_file.read().decode("utf-8", errors="replace")
        if exit_code is None:
            return AppResult(path, True, f"still running after {self.seconds} s, stopped", output)
        return AppResult(path, exit_code == 0, f"exited with code {exit_code} after {elapsed:.1f} s", output)

    def _wait_and_capture(self, process, path):
        if self.camera is None:
            return process.wait(self.seconds)
        try:
            return process.wait(self.screenshot_second)
        except subprocess.TimeoutExpired:
            self.camera.capture(path)
        return process.wait(self.seconds - self.screenshot_second)

    def _stop(self, process):
        self._signal(process, "SIGTERM")
        try:
            process.wait(self.seconds_to_stop)
        except subprocess.TimeoutExpired:
            self._signal(process, "SIGKILL")
            process.wait()

    @staticmethod
    def _signal(process, signal_name):
        if hasattr(os, "killpg"):
            try:
                os.killpg(process.pid, getattr(signal, signal_name))
            except ProcessLookupError:
                pass
        else:
            process.kill()


class Report:

    def __init__(self):
        self.output_lines_shown = 60
        self.results = []
        self.ignored_paths = []

    def add(self, result):
        self.results.append(result)
        print(f"{'PASS' if result.passed else 'FAIL'}  {result.path.as_posix()}  ({result.outcome})", flush=True)
        if not result.passed:
            print("\n".join(result.output.splitlines()[-self.output_lines_shown:]), flush=True)
            print(f"::error file={result.path.as_posix()}::{result.outcome}", flush=True)

    def add_ignored(self, path):
        self.ignored_paths.append(path)
        print(f"SKIP  {path.as_posix()}  (ignored)", flush=True)

    @property
    def failures(self):
        return [result for result in self.results if not result.passed]

    def finish(self):
        self._print_final_report()
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_path:
            rows = [f"| {'✅' if result.passed else '❌'} | `{result.path.as_posix()}` | {result.outcome} |"
                    for result in self.results]
            rows += [f"| ⏭️ | `{path.as_posix()}` | ignored |" for path in self.ignored_paths]
            with open(summary_path, "a", encoding="utf-8") as summary:
                summary.write("\n".join(["| | App | Outcome |", "|---|---|---|", *rows]) + "\n")

    def _print_final_report(self):
        separator = "=" * 70
        print(f"\n{separator}\nTEST REPORT\n{separator}")
        print(f"{len(self.results) - len(self.failures)} passed, {len(self.failures)} failed, "
              f"{len(self.ignored_paths)} ignored")
        if self.failures:
            print("\nFailed tests:")
            for result in self.failures:
                print(f"  {result.path.as_posix()}  ({result.outcome})")
                print(f"      {self._last_line(result.output)}")
        if self.ignored_paths:
            print("\nIgnored tests:")
            for path in self.ignored_paths:
                print(f"  {path.as_posix()}")
        print(separator, flush=True)

    @staticmethod
    def _last_line(output):
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        return lines[-1] if lines else "no output"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=20)
    parser.add_argument("--screenshot-second", type=int, default=19)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--shard", type=int, default=1)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--list", action="store_true")
    options = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    finder = TestAppFinder(root)
    apps = finder.find()[options.shard - 1::options.shards]
    if not apps:
        sys.exit("No test apps found")
    if options.list:
        print("\n".join(path.as_posix() for path in apps))
        return
    camera = ScreenCamera(options.screenshots) if options.screenshots else None
    runner = AppRunner(root, options.seconds, options.screenshot_second, camera)
    report = Report()
    for path in apps:
        if finder.is_ignored(path):
            report.add_ignored(path)
        else:
            report.add(runner.run(path))
    report.finish()
    sys.exit(1 if report.failures else 0)


if __name__ == "__main__":
    main()
