"""Runs a script with all non-loopback network access blocked and logged. Usage: python offline_guard.py script.py [args]"""
import socket, sys, runpy, json, os, atexit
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
NAME = os.path.basename(sys.argv[1])
atexit.register(lambda: (json.dump({"script": NAME, "blocked_external_attempts": attempts}, open("evidence/offline_guard_%s.json" % NAME, "w")), print("OFFLINE GUARD: blocked external attempts =", attempts)))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
