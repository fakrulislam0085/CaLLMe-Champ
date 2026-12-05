"""SafePlate - offline proof. Graft from Uluhan's REACH (his offline_guard.py, in this repo's history at tag solo-builds-2026-12-05), reused as-is
in its core: every non-local DNS lookup or connection is blocked and logged.

Two ways to use it:
  python offline_guard.py plate.py --selftest      # run any script under the guard (Uluhan's way)
  import offline_guard; offline_guard.install()     # the app does this at start-up
Each run writes evidence/offline_check_<script>.json: how many outside attempts were blocked
(should be 0) and how many local connections (127.0.0.1: LM Studio / Ollama) were made.
"""
import atexit
import json
import os
import runpy
import socket
import sys
import time

os.environ.update(HF_HUB_OFFLINE="1", GRADIO_ANALYTICS_ENABLED="False", YOLO_OFFLINE="True",
                  ULTRALYTICS_OFFLINE="1")
HERE = os.path.dirname(os.path.abspath(__file__))
attempts, local = [], {"n": 0}
_state = {"installed": False, "name": None, "args": []}


def ok(h):
    return h in ("127.0.0.1", "localhost", "::1", "0.0.0.0", "")


_gai, _conn = socket.getaddrinfo, socket.socket.connect


def gai(host, *a, **k):
    if isinstance(host, bytes):
        host = host.decode(errors="replace")
    if isinstance(host, str) and not ok(host):
        attempts.append(("dns", host)); write()
        raise socket.gaierror("blocked by offline_guard")
    return _gai(host, *a, **k)


def conn(self, addr):
    if isinstance(addr, tuple) and not ok(addr[0]):
        attempts.append(("connect", str(addr[0]))); write()
        raise OSError("blocked by offline_guard")
    if isinstance(addr, tuple):
        local["n"] += 1
    return _conn(self, addr)


def write():
    if not _state["name"]:
        return
    os.makedirs(os.path.join(HERE, "evidence"), exist_ok=True)
    path = os.path.join(HERE, "evidence", f"offline_check_{_state['name']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"script": _state["name"], "args": _state["args"],
                   "written_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "blocked_external_attempts_count": len(attempts),
                   "blocked_external_attempts": attempts,
                   "local_connections": local["n"]}, f, indent=2)


def install(name=None, args=None):
    if _state["installed"]:
        return
    socket.getaddrinfo, socket.socket.connect = gai, conn
    _state.update(installed=True, name=name or os.path.splitext(os.path.basename(sys.argv[0]))[0],
                  args=list(args if args is not None else sys.argv[1:]))
    atexit.register(lambda: (write(), print("OFFLINE GUARD: blocked external attempts =", len(attempts),
                                            attempts or "", "| local connections =", local["n"])))
    write()


if __name__ == "__main__":
    script = sys.argv[1]
    install(os.path.splitext(os.path.basename(script))[0], sys.argv[2:])
    sys.argv = sys.argv[1:]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name="__main__")
