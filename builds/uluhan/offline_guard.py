"""Runs a script with all non-loopback network access blocked and logged.

Usage:  python offline_guard.py [--as-is] script.py [args]
  default : also sets HF_HUB_OFFLINE / GRADIO_ANALYTICS_ENABLED=False / ULTRALYTICS_OFFLINE, which MASK some
            libraries' own network use (so a clean result says less).
  --as-is : sets nothing, so the script's DEFAULT network behaviour (Gradio telemetry, weight downloads) is what gets logged.
Stop long-running apps with Ctrl-C so the log is written. Only Python-level sockets (DNS lookup + connect) are seen;
native code that opens sockets itself is not. A real Wi-Fi-off run is stronger evidence than this guard."""
import socket, sys, runpy, json, os, atexit

AS_IS = len(sys.argv) > 1 and sys.argv[1] == "--as-is"
if AS_IS:
    sys.argv.pop(1)
else:
    os.environ.update(HF_HUB_OFFLINE="1", GRADIO_ANALYTICS_ENABLED="False", YOLO_OFFLINE="1", ULTRALYTICS_OFFLINE="1")
attempts = []
def ok(h): return h in ("127.0.0.1", "localhost", "::1", "0.0.0.0", "")
_gai, _conn = socket.getaddrinfo, socket.socket.connect
def gai(host, *a, **k):
    if isinstance(host, str) and not ok(host): attempts.append(("dns", host)); raise socket.gaierror("blocked by offline_guard")
    return _gai(host, *a, **k)
def conn(self, addr):
    if isinstance(addr, tuple) and not ok(addr[0]): attempts.append(("connect", str(addr[0]))); raise OSError("blocked by offline_guard")
    return _conn(self, addr)
socket.getaddrinfo, socket.socket.connect = gai, conn
MODE = "as-is" if AS_IS else "masked-env"
NAME = os.path.basename(sys.argv[1]) + ("_asis" if AS_IS else "")
def _report():
    os.makedirs("evidence", exist_ok=True)
    json.dump({"script": NAME, "mode": MODE, "blocked_external_attempts": attempts}, open("evidence/offline_guard_%s.json" % NAME, "w"))
    print(f"OFFLINE GUARD ({MODE}): blocked external attempts =", attempts)
atexit.register(_report)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
