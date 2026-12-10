#!/usr/bin/env python3
"""<App name>: local browser GUI (template).

Run:   bash scripts/run_gui.sh            (or .venv/bin/python app_pkg/app.py --port 7890)
Test:  .venv/bin/python app_pkg/app.py --selftest
Serves on 127.0.0.1 only. No network access at run time. Standard library only (add vendored packages as needed).
"""
import os

# Must be set before any Hugging Face library is imported anywhere.
for _name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE"):
    os.environ.setdefault(_name, "1")

import argparse
import json
import signal
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
DEFAULT_PORT = 7890  # <- pick a port no other project uses (7861, 7862, 7870, 7880 are taken)
LOCK = threading.RLock()
APP = {"port": 0, "settings": {}}
JOB = {"running": False, "cmd": None, "log": [], "returncode": None, "proc": None}


# ----------------------------------------------------------------------------- files

def write_json_atomic(path, data):
    """Write JSON so a crash never leaves a half-written file: temp file in the same folder, then os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


# ----------------------------------------------------------------------------- background job

def start_job(cmd, cwd=None, env=None):
    """Run an external command in its own process group, collecting stdout+stderr line by line."""
    with LOCK:
        if JOB["running"]:
            raise ValueError("A job is already running.")
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1, start_new_session=True)
        JOB.update(running=True, cmd=cmd, log=[], returncode=None, proc=proc)

    def pump():
        for line in proc.stdout:
            with LOCK:
                JOB["log"].append(line.rstrip("\n"))
                del JOB["log"][:-5000]  # keep the tail only
        proc.wait()
        with LOCK:
            JOB.update(running=False, returncode=proc.returncode, proc=None)

    threading.Thread(target=pump, daemon=True).start()


def stop_job(grace=5.0):
    """SIGINT, then SIGTERM, then SIGKILL on the whole process group."""
    proc = JOB.get("proc")
    if not proc:
        return
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            continue


def job_state():
    with LOCK:
        return {k: JOB[k] for k in ("running", "cmd", "returncode")} | {"log": JOB["log"][-500:]}


# ----------------------------------------------------------------------------- http

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet
        pass

    def reply(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def host_ok(self):
        # Blocks DNS rebinding: only requests addressed to this machine's loopback are served.
        return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

    def do_GET(self):
        if not self.host_ok():
            return self.reply({"error": "Forbidden"}, 403)
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/":
                body = (HERE / "page.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif url.path == "/api/state":
                self.reply({"port": APP["port"], "settings": APP["settings"], "job": job_state()})
            elif url.path == "/api/echo":  # example GET with a query
                self.reply({"echo": query.get("q", "")})
            else:
                self.reply({"error": "Not found"}, 404)
        except (KeyError, ValueError, TypeError, FileNotFoundError) as exc:
            self.reply({"error": f"{type(exc).__name__}: {exc}"}, 400)

    def do_POST(self):
        # JSON only: a plain HTML form from another site cannot send this content type without a CORS preflight.
        if not self.host_ok() or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.reply({"error": "Forbidden"}, 403)
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            path = urlparse(self.path).path
            if path == "/api/settings":
                with LOCK:
                    APP["settings"].update(req)
                return self.reply({"settings": APP["settings"]})
            if path == "/api/run":
                start_job([str(x) for x in req["cmd"]])
                return self.reply(job_state())
            if path == "/api/stop":
                stop_job()
                return self.reply(job_state())
            return self.reply({"error": "Not found"}, 404)
        except (KeyError, ValueError, TypeError, FileNotFoundError, json.JSONDecodeError) as exc:
            return self.reply({"error": f"{type(exc).__name__}: {exc}"}, 400)


def serve(port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    APP["port"] = server.server_address[1]
    return server


# ----------------------------------------------------------------------------- selftest

def selftest():
    """Everything that can be checked without GPU or real data: files, job runner, HTTP guards."""
    import http.client

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "out" / "x.json"
        write_json_atomic(p, {"a": 1})
        assert json.loads(p.read_text()) == {"a": 1}

    start_job([sys.executable, "-c", "print('hello'); print('done')"])
    for _ in range(100):
        if not job_state()["running"]:
            break
        time.sleep(0.05)
    st = job_state()
    assert st["returncode"] == 0 and st["log"] == ["hello", "done"], st

    start_job([sys.executable, "-c", "import time\nwhile True: time.sleep(0.1)"])
    stop_job(grace=2)
    for _ in range(100):
        if not job_state()["running"]:
            break
        time.sleep(0.05)
    assert not job_state()["running"]

    server = serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def call(method, path, body=None, host="127.0.0.1", ctype="application/json"):
        c = http.client.HTTPConnection("127.0.0.1", APP["port"], timeout=5)
        headers = {"Host": host}
        if body is not None:
            headers["Content-Type"] = ctype
        c.request(method, path, body=None if body is None else json.dumps(body), headers=headers)
        r = c.getresponse()
        return r.status, r.read()

    assert call("GET", "/")[0] == 200
    assert call("GET", "/api/state")[0] == 200
    assert call("GET", "/api/state", host="evil.example")[0] == 403            # DNS rebinding
    assert call("POST", "/api/settings", {"x": 1}, ctype="text/plain")[0] == 403  # form-style POST
    status, body = call("POST", "/api/settings", {"x": 1})
    assert status == 200 and json.loads(body)["settings"]["x"] == 1
    assert call("POST", "/api/run", {})[0] == 400                               # bad request -> clean 400
    server.shutdown()
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    # Started in the background (nohup, `&`, some tmux setups) SIGINT is ignored and children inherit that,
    # so the Stop button's SIGINT would do nothing. Restore the normal handler; exec'd children then get the default.
    signal.signal(signal.SIGINT, signal.default_int_handler)
    if args.selftest:
        return selftest()
    server = serve(args.port)
    url = f"http://127.0.0.1:{APP['port']}/"
    print(f"App: {url}  (loopback only; remote: ssh -N -L {APP['port']}:127.0.0.1:{APP['port']} <user>@<server>)")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        stop_job()


if __name__ == "__main__":
    main()
