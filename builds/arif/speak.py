"""LabelGuard - offline speech with zero extra dependencies.

Uses the Windows built-in System.Speech synthesiser through PowerShell.
Nothing is downloaded and nothing leaves the laptop.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile

_DIR = os.path.join(tempfile.gettempdir(), "labelguard_tts")
_TIMEOUT_S = 20


def speak_to_wav(text: str) -> str | None:
    """Write `text` as speech to a .wav file and return its path. None on failure; never raises."""
    try:
        text = " ".join(str(text or "").split())
        if not text:
            return None
        os.makedirs(_DIR, exist_ok=True)
        path = os.path.join(_DIR, hashlib.sha1(text.encode("utf-8")).hexdigest()[:16] + ".wav")
        if os.path.isfile(path) and os.path.getsize(path) > 44:
            return path                      # same sentence as before: reuse, no synthesis
        safe_text = text.replace("'", "''")
        safe_path = path.replace("'", "''")
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.SetOutputToWaveFile('{safe_path}'); "
            f"$s.Speak('{safe_text}'); "
            "$s.Dispose()"
        )
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        done = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, timeout=_TIMEOUT_S, creationflags=flags)
        if done.returncode == 0 and os.path.isfile(path) and os.path.getsize(path) > 44:
            return path
        try:
            if os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass
        return None
    except Exception:
        return None


if __name__ == "__main__":
    import sys
    import time
    t0 = time.perf_counter()
    p = speak_to_wav(" ".join(sys.argv[1:]) or "Not safe for you. This contains milk and nuts.")
    print(p, f"{time.perf_counter() - t0:.2f} s")
