import io
import json
import sys
import types
import urllib.error

import pytest

from app import config, translators


def test_chunks_respects_limit_and_keeps_lines(monkeypatch):
    monkeypatch.setattr(translators, "CHUNK_CHARS", 10)
    text = "aaaa\nbbbb\ncccccccccccccccccccccc\ndd"
    chunks = list(translators._chunks(text))
    assert all(len(c) <= 10 for c in chunks)
    assert "".join(c.replace("\n", "") for c in chunks) == text.replace("\n", "")
    assert chunks[0] == "aaaa\nbbbb"


def test_chunks_long_first_line_and_empty(monkeypatch):
    monkeypatch.setattr(translators, "CHUNK_CHARS", 4)
    assert list(translators._chunks("abcdefgh")) == ["abcd", "efgh"]
    assert list(translators._chunks("")) == []


def test_translate_same_language_returns_text():
    assert translators.translate("argos", "hola", "es", "es") == "hola"


def test_translate_unknown_provider():
    with pytest.raises(translators.TranslationError):
        translators.translate("nope", "x", "en", "es")


def test_available_providers_reflect_keys(monkeypatch):
    monkeypatch.setattr(config, "DEEPL_API_KEY", "k")
    monkeypatch.setattr(config, "GOOGLE_TRANSLATE_API_KEY", "")
    monkeypatch.setattr(translators.importlib.util, "find_spec", lambda name: None)
    got = {p["id"]: p["enabled"] for p in translators.available_providers()}
    assert got == {"argos": False, "deepl": True, "google": False}


# ---------------- Argos ----------------
class _Pkg:
    def __init__(self, f, t):
        self.from_code, self.to_code = f, t

    def download(self):
        return f"{self.from_code}_{self.to_code}.argosmodel"


@pytest.fixture
def fake_argos(monkeypatch):
    state = {"installed": [], "available": [], "installs": []}
    package = types.ModuleType("argostranslate.package")
    package.get_installed_packages = lambda: state["installed"]
    package.update_package_index = lambda: None
    package.get_available_packages = lambda: state["available"]

    def install_from_path(path):
        state["installs"].append(path)
        f, t = path.split(".")[0].split("_")
        state["installed"].append(_Pkg(f, t))

    package.install_from_path = install_from_path
    translate = types.ModuleType("argostranslate.translate")
    translate.translate = lambda q, f, t: f"{q}|{f}>{t}"
    root = types.ModuleType("argostranslate")
    root.package, root.translate = package, translate
    monkeypatch.setitem(sys.modules, "argostranslate", root)
    monkeypatch.setitem(sys.modules, "argostranslate.package", package)
    monkeypatch.setitem(sys.modules, "argostranslate.translate", translate)
    return state


def test_argos_direct_pair_already_installed(fake_argos):
    fake_argos["installed"].append(_Pkg("en", "es"))
    assert translators.translate("argos", "hi", "en", "es") == "hi|en>es"
    assert fake_argos["installs"] == []


def test_argos_downloads_missing_pair(fake_argos):
    fake_argos["available"].append(_Pkg("en", "fr"))
    assert translators.translate("argos", "hi", "en", "fr") == "hi|en>fr"
    assert fake_argos["installs"] == ["en_fr.argosmodel"]


def test_argos_pivots_through_english(fake_argos):
    fake_argos["available"] += [_Pkg("es", "en"), _Pkg("en", "de")]
    assert translators.translate("argos", "hola", "es", "de") == "hola|es>en|en>de"


def test_argos_no_package(fake_argos):
    with pytest.raises(translators.TranslationError, match="no language package"):
        translators.translate("argos", "x", "en", "xx")


# ---------------- DeepL ----------------
@pytest.fixture
def fake_deepl(monkeypatch):
    calls = {}
    mod = types.ModuleType("deepl")

    class DeepLException(Exception):
        pass

    class DeepLClient:
        def __init__(self, key):
            calls["key"] = key

        def translate_text(self, texts, source_lang=None, target_lang=None):
            calls.update(texts=texts, source=source_lang, target=target_lang)
            if calls.get("fail"):
                raise DeepLException("quota exceeded")
            return [types.SimpleNamespace(text=t.upper()) for t in texts]

    mod.DeepLClient, mod.DeepLException = DeepLClient, DeepLException
    monkeypatch.setitem(sys.modules, "deepl", mod)
    monkeypatch.setattr(config, "DEEPL_API_KEY", "secret")
    return calls


def test_deepl_requires_key(monkeypatch):
    monkeypatch.setattr(config, "DEEPL_API_KEY", "")
    with pytest.raises(translators.TranslationError, match="DEEPL_API_KEY"):
        translators.translate("deepl", "x", "es", "en")


@pytest.mark.parametrize("target,code", [("en", "EN-US"), ("pt", "PT-BR"), ("de", "DE")])
def test_deepl_target_codes(fake_deepl, target, code):
    assert translators.translate("deepl", "hola", "es", target) == "HOLA"
    assert fake_deepl == {"key": "secret", "texts": ["hola"], "source": "ES", "target": code}


def test_deepl_error_is_wrapped(fake_deepl):
    fake_deepl["fail"] = True
    with pytest.raises(translators.TranslationError, match="DeepL: quota exceeded"):
        translators.translate("deepl", "hola", "es", "en")


# ---------------- Google ----------------
def test_google_requires_key(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_TRANSLATE_API_KEY", "")
    with pytest.raises(translators.TranslationError, match="GOOGLE_TRANSLATE_API_KEY"):
        translators.translate("google", "x", "es", "en")


def test_google_success(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_TRANSLATE_API_KEY", "k&y")
    seen = []

    def urlopen(req, timeout):
        seen.append(req)
        body = json.dumps({"data": {"translations": [{"translatedText": "hello"}]}}).encode()
        return io.BytesIO(body)

    monkeypatch.setattr(translators.urllib.request, "urlopen", urlopen)
    assert translators.translate("google", "hola", "es", "en") == "hello"
    assert seen[0].full_url.endswith("?key=k%26y")
    assert b"target=en" in seen[0].data and b"source=es" in seen[0].data


def test_google_http_error(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_TRANSLATE_API_KEY", "k")

    def urlopen(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b"API key not valid"))

    monkeypatch.setattr(translators.urllib.request, "urlopen", urlopen)
    with pytest.raises(translators.TranslationError, match="Google: 403 API key not valid"):
        translators.translate("google", "hola", "es", "en")
