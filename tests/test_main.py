import base64

import pytest

from app import config, main, translators
from app.db import get_db
from tests.conftest import wait_for_status
from tests.fakes import fake_translate

FORM = {"title": "Team sync", "speaker": "Jane Doe", "recorded_date": "2026-10-03", "language": ""}


def upload(client, media, name="speech.m4a", **overrides):
    data = {**FORM, **overrides}
    with open(media / name, "rb") as fh:
        return client.post("/upload", data=data, files={"file": (name, fh)}, follow_redirects=False)


@pytest.fixture
def done(client, media):
    r = upload(client, media)
    tid = int(r.headers["location"].rsplit("/", 1)[1])
    assert wait_for_status(tid) == "done"
    return tid


# ---------------- pages and upload ----------------
def test_index_empty(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "No transcripts yet" in r.text
    assert 'type="date"' in r.text


def test_upload_redirects_and_transcribes(client, media):
    r = upload(client, media, "speech.mp4")
    assert r.status_code == 303 and r.headers["location"].startswith("/t/")
    tid = int(r.headers["location"].rsplit("/", 1)[1])
    assert wait_for_status(tid) == "done"
    page = client.get(f"/t/{tid}").text
    assert "Welcome to the meeting." in page and "Jane Doe" in page and "2026-10-03" in page


@pytest.mark.parametrize(
    "overrides,name,status",
    [
        ({}, "bad.txt", 400),
        ({"language": "xx"}, "speech.m4a", 400),
        ({"title": "  "}, "speech.m4a", 400),
        ({"recorded_date": "03/10/2026"}, "speech.m4a", 400),
    ],
)
def test_upload_validation(client, media, overrides, name, status):
    assert upload(client, media, name, **overrides).status_code == status
    with get_db() as db:
        assert db.execute("SELECT COUNT(*) FROM transcripts").fetchone()[0] == 0


def test_upload_too_large(client, media, monkeypatch):
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 0)
    r = upload(client, media)
    assert r.status_code == 413
    assert list(config.UPLOAD_DIR.iterdir()) == []


def test_status_fragment_polls_then_refreshes(client, media, monkeypatch):
    monkeypatch.setattr(main.transcriber, "enqueue", lambda tid: None)  # keep it queued
    tid = int(upload(client, media).headers["location"].rsplit("/", 1)[1])
    r = client.get(f"/t/{tid}/status")
    assert 'hx-trigger="every 2s"' in r.text and "HX-Refresh" not in r.headers
    assert "Waiting in queue" in client.get(f"/t/{tid}").text
    with get_db() as db:
        db.execute("UPDATE transcripts SET status='processing', progress=0.5 WHERE id=?", (tid,))
    assert "50%" in client.get(f"/t/{tid}/status").text
    assert "50%" in client.get("/").text
    with get_db() as db:
        db.execute("UPDATE transcripts SET status='error', error='boom' WHERE id=?", (tid,))
    assert "Transcription failed: boom" in client.get(f"/t/{tid}/status").text
    with get_db() as db:
        db.execute("UPDATE transcripts SET status='done' WHERE id=?", (tid,))
    assert client.get(f"/t/{tid}/status").headers["HX-Refresh"] == "true"


def test_missing_transcript_404(client):
    assert client.get("/t/12345").status_code == 404


# ---------------- list and search ----------------
def test_search_full_page_and_fragment(client, done):
    assert "Team sync" in client.get("/?q=Jane").text
    frag = client.get("/?q=meeting", headers={"HX-Request": "true", "HX-Target": "list"})
    assert "Team sync" in frag.text and "<html" not in frag.text
    assert "No transcripts match" in client.get("/?q=zzz").text


# ---------------- edit / delete ----------------
def test_edit(client, done):
    r = client.post(
        f"/t/{done}/edit",
        data={"title": "New title", "speaker": "Bob", "recorded_date": "2026-09-01", "text": "edited text"},
    )
    assert r.status_code == 200
    assert "New title" in r.text and "Bob" in r.text and "edited text" in r.text


def test_edit_rejects_bad_date(client, done):
    r = client.post(f"/t/{done}/edit", data={"title": "a", "speaker": "b", "recorded_date": "nope", "text": ""})
    assert r.status_code == 400


def test_delete_removes_row_and_kept_upload(client, media, monkeypatch):
    monkeypatch.setattr(main.transcriber, "enqueue", lambda tid: None)
    tid = int(upload(client, media).headers["location"].rsplit("/", 1)[1])
    assert len(list(config.UPLOAD_DIR.iterdir())) == 1
    r = client.post(f"/t/{tid}/delete", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert client.get(f"/t/{tid}").status_code == 404
    assert list(config.UPLOAD_DIR.iterdir()) == []


def test_delete_done_transcript(client, done):
    assert client.post(f"/t/{done}/delete", follow_redirects=False).status_code == 303


# ---------------- downloads ----------------
def test_download_txt_and_srt(client, done):
    txt = client.get(f"/t/{done}/download.txt")
    assert txt.headers["content-disposition"] == 'attachment; filename="Team_sync.txt"'
    assert txt.text.startswith("Team sync\nSpeaker: Jane Doe\nDate: 2026-10-03\n\nHello everyone.")
    srt = client.get(f"/t/{done}/download.srt").text
    assert srt.startswith("1\n00:00:00,000 --> 00:00:01,")
    assert "2\n00:00:01," in srt and "Welcome to the meeting." in srt


def test_srt_time_and_safe_name():
    assert main._srt_time(3725.5) == "01:02:05,500"
    assert main._safe_name("  ***  ") == "transcript"
    assert main._safe_name("Año 2026: résumé!") == "Año_2026_résumé"


# ---------------- translation ----------------
def test_translate_store_replace_download_delete(client, done, monkeypatch):
    monkeypatch.setitem(translators.PROVIDERS, "argos", ("Argos", fake_translate))
    r = client.post(f"/t/{done}/translate", data={"provider": "argos", "target_lang": "es"})
    assert r.status_code == 200 and "[en-&gt;es] Hello everyone." in r.text
    client.post(f"/t/{done}/translate", data={"provider": "argos", "target_lang": "es"})
    with get_db() as db:
        rows = db.execute("SELECT id FROM translations").fetchall()
    assert len(rows) == 1
    trid = rows[0]["id"]
    assert "[en-&gt;es]" in client.get(f"/t/{done}").text
    dl = client.get(f"/translations/{trid}/download.txt")
    assert dl.headers["content-disposition"] == 'attachment; filename="Team_sync.es.txt"'
    assert client.post(f"/translations/{trid}/delete").text == ""
    assert client.get(f"/translations/{trid}/download.txt").status_code == 404


def test_translate_provider_errors_are_shown(client, done, monkeypatch):
    r = client.post(f"/t/{done}/translate", data={"provider": "deepl", "target_lang": "de"})
    assert "DEEPL_API_KEY" in r.text and "notice error" in r.text

    def boom(text, s, t):
        raise OSError("network down")

    monkeypatch.setitem(translators.PROVIDERS, "argos", ("Argos", boom))
    r = client.post(f"/t/{done}/translate", data={"provider": "argos", "target_lang": "de"})
    assert "Translation failed: network down" in r.text


def test_translate_rejects_bad_requests(client, done, media, monkeypatch):
    assert client.post(f"/t/{done}/translate", data={"provider": "argos", "target_lang": "xx"}).status_code == 400
    monkeypatch.setattr(main.transcriber, "enqueue", lambda tid: None)
    queued = int(upload(client, media).headers["location"].rsplit("/", 1)[1])
    assert client.post(f"/t/{queued}/translate", data={"provider": "argos", "target_lang": "es"}).status_code == 400


# ---------------- auth and health ----------------
def test_basic_auth(client, monkeypatch):
    monkeypatch.setattr(config, "APP_USERNAME", "admin")
    monkeypatch.setattr(config, "APP_PASSWORD", "pw")
    assert client.get("/").status_code == 401
    assert client.get("/").headers["www-authenticate"].startswith("Basic")
    good = base64.b64encode(b"admin:pw").decode()
    bad = base64.b64encode(b"admin:nope").decode()
    assert client.get("/", headers={"Authorization": f"Basic {good}"}).status_code == 200
    assert client.get("/", headers={"Authorization": f"Basic {bad}"}).status_code == 401
    assert client.get("/", headers={"Authorization": "Basic !!!notbase64"}).status_code == 401
    assert client.get("/health").json()["ok"] is True
