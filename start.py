import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import threading
import time

import web

BASE_DIR = Path(__file__).parent
TCP_HOST = os.environ.get("TCP_HOST", "127.0.0.1")
TCP_PORT = int(os.environ.get("TCP_PORT", "5050"))
WEB_HOST = os.environ.get("HOST", "0.0.0.0")
WEB_PORT = int(os.environ.get("PORT", "8000"))


def wait_for_tcp(host, port, proc, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server.py exited early with code {proc.returncode}")
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"server.py did not start listening on {host}:{port}")


def main():
    server_proc = subprocess.Popen([sys.executable, str(BASE_DIR / "server.py")])
    shutting_down = threading.Event()

    def cleanup():
        shutting_down.set()
        if server_proc.poll() is None:
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_proc.kill()

    def watch_server():
        code = server_proc.wait()
        if not shutting_down.is_set():
            print(f"server.py exited with code {code}; shutting down.", flush=True)
            os._exit(code or 1)

    httpd = None

    def handle_signal(signum, frame):
        if httpd is not None:
            threading.Thread(target=httpd.shutdown, daemon=True).start()
        cleanup()

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    try:
        wait_for_tcp(TCP_HOST, TCP_PORT, server_proc)
        threading.Thread(target=watch_server, daemon=True).start()
        print(f"Web UI running at http://{WEB_HOST}:{WEB_PORT}", flush=True)
        httpd = web.ThreadingHTTPServer((WEB_HOST, WEB_PORT), web.Handler)
        httpd.serve_forever()
    finally:
        cleanup()


if __name__ == "__main__":
    main()
