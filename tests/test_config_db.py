import os

from app import config, db


def test_load_dotenv_reads_values_and_keeps_existing_env(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text(
        "# comment\n\nNOEQUALS\nT_NEW_A = 'quoted'\nT_NEW_B=\"double\"\nT_EXISTING=from_file\n", encoding="utf-8"
    )
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    monkeypatch.setenv("T_EXISTING", "from_env")
    monkeypatch.delenv("T_NEW_A", raising=False)
    monkeypatch.delenv("T_NEW_B", raising=False)
    config._load_dotenv()
    assert os.environ["T_NEW_A"] == "quoted"
    assert os.environ["T_NEW_B"] == "double"
    assert os.environ["T_EXISTING"] == "from_env"
    assert "NOEQUALS" not in os.environ
    monkeypatch.delenv("T_NEW_A")
    monkeypatch.delenv("T_NEW_B")


def test_load_dotenv_without_file_does_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BASE_DIR", tmp_path)
    config._load_dotenv()  # no error


def test_schema_creates_tables_and_cascade_delete():
    db.init_db()
    with db.get_db() as conn:
        tid = conn.execute(
            "INSERT INTO transcripts (title, speaker, recorded_date, original_filename) VALUES ('t','s','2026-01-01','f')"
        ).lastrowid
        conn.execute("INSERT INTO translations (transcript_id, provider, target_lang, text) VALUES (?, 'p', 'es', 'x')", (tid,))
    with db.get_db() as conn:
        conn.execute("DELETE FROM transcripts WHERE id = ?", (tid,))
        assert conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0] == 0
