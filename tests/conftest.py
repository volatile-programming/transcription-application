import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

# Isolate all data before the app modules are imported (config reads env at import time).
_TMP = Path(tempfile.mkdtemp(prefix="transcriber-tests-"))
os.environ["DATA_DIR"] = str(_TMP / "data")
for key in ("DEEPL_API_KEY", "GOOGLE_TRANSLATE_API_KEY", "APP_USERNAME", "APP_PASSWORD"):
    os.environ[key] = ""

from app import config, transcriber  # noqa: E402
from app.db import get_db, init_db  # noqa: E402
from tests.fakes import FakeWhisperModel  # noqa: E402

MEDIA_DIR = _TMP / "media"


def _make_media() -> None:
    """Create small test media with FFmpeg if it is available, else with PyAV."""
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    import av
    import numpy as np

    def write(path, with_video):
        with av.open(str(path), "w") as out:
            a = out.add_stream("aac", rate=16000)
            a.layout = "mono"
            if with_video:
                v = out.add_stream("libx264" if "libx264" in av.codecs_available else "mpeg4", rate=10)
                v.width, v.height, v.pix_fmt = 64, 64, "yuv420p"
                for _ in range(20):
                    frame = av.VideoFrame.from_ndarray(np.zeros((64, 64, 3), dtype=np.uint8), format="rgb24")
                    for p in v.encode(frame):
                        out.mux(p)
                for p in v.encode():
                    out.mux(p)
            t = np.arange(16000 * 2) / 16000
            samples = (0.2 * np.sin(2 * np.pi * 440 * t)).astype(np.float32).reshape(1, -1)
            for i in range(0, samples.shape[1], 1024):
                frame = av.AudioFrame.from_ndarray(samples[:, i : i + 1024].copy(), format="fltp", layout="mono")
                frame.sample_rate = 16000
                for p in a.encode(frame):
                    out.mux(p)
            for p in a.encode():
                out.mux(p)

    write(MEDIA_DIR / "speech.m4a", with_video=False)
    write(MEDIA_DIR / "speech.mp4", with_video=True)
    (MEDIA_DIR / "bad.txt").write_text("not media")
    (MEDIA_DIR / "broken.mp3").write_bytes(b"this is not an mp3")


_make_media()


@pytest.fixture(scope="session")
def media() -> Path:
    return MEDIA_DIR


@pytest.fixture(autouse=True)
def clean_state(request, monkeypatch):
    """Fresh database, uploads folder and model for every test.
    Tests marked "model" keep the real faster-whisper model."""
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setattr("faster_whisper.WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(transcriber, "_model", None)
    init_db()
    with get_db() as db:
        db.execute("DELETE FROM translations")
        db.execute("DELETE FROM transcripts")
    shutil.rmtree(config.UPLOAD_DIR, ignore_errors=True)
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    yield


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


def wait_for_status(tid: int, wanted=("done", "error"), timeout=20.0) -> str:
    end = time.time() + timeout
    while time.time() < end:
        with get_db() as db:
            status = db.execute("SELECT status FROM transcripts WHERE id = ?", (tid,)).fetchone()["status"]
        if status in wanted:
            return status
        time.sleep(0.05)
    raise TimeoutError(f"transcript {tid} still not in {wanted}")


# ---------------- e2e: run the real server in a subprocess ----------------
@pytest.fixture(scope="session")
def live_server():
    port = 8765
    data_dir = _TMP / "e2e-data"
    env = {**os.environ, "DATA_DIR": str(data_dir), "E2E_PORT": str(port)}
    root = Path(__file__).resolve().parent.parent
    proc = subprocess.Popen([sys.executable, "-m", "tests.e2e.server"], cwd=root, env=env)
    import urllib.request

    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(url + "/health", timeout=1)
            break
        except Exception:
            time.sleep(0.1)
    else:
        proc.kill()
        raise RuntimeError("live server did not start")
    yield url
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture(scope="session")
def chrome():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        path = os.getenv("E2E_CHROME_PATH")  # optional: explicit Chrome/Chromium executable
        b = p.chromium.launch(executable_path=path) if path else p.chromium.launch(channel="chrome")
        yield b
        b.close()


@pytest.fixture
def page(chrome):
    ctx = chrome.new_context(accept_downloads=True)
    pg = ctx.new_page()
    yield pg
    ctx.close()
