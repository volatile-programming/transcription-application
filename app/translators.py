"""Translation providers: Argos (local), DeepL (API) and Google Cloud Translation (API)."""
import importlib.util
import json
import threading
import urllib.error
import urllib.parse
import urllib.request

from . import config

# Shown in the target-language combo box. Not every provider supports every
# language; an unsupported pair returns a clear error from the provider.
LANGUAGES = {
    "en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian",
    "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "ru": "Russian", "uk": "Ukrainian",
    "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "ar": "Arabic", "tr": "Turkish",
    "sv": "Swedish", "hi": "Hindi",
}

CHUNK_CHARS = 4500  # keep requests well under provider size limits


class TranslationError(Exception):
    pass


def _chunks(text: str):
    """Split on line breaks into chunks of at most CHUNK_CHARS (long lines are split hard)."""
    buf = ""
    for line in text.split("\n"):
        while len(line) > CHUNK_CHARS:
            if buf:
                yield buf
                buf = ""
            yield line[:CHUNK_CHARS]
            line = line[CHUNK_CHARS:]
        candidate = f"{buf}\n{line}" if buf else line
        if len(candidate) > CHUNK_CHARS:
            yield buf
            buf = line
        else:
            buf = candidate
    if buf:
        yield buf


# ---------- Argos Translate (local, offline after packages are downloaded) ----------
_argos_lock = threading.Lock()


def _argos_ensure(from_code: str, to_code: str) -> bool:
    import argostranslate.package as pkg

    installed = {(p.from_code, p.to_code) for p in pkg.get_installed_packages()}
    if (from_code, to_code) in installed:
        return True
    pkg.update_package_index()
    for p in pkg.get_available_packages():
        if p.from_code == from_code and p.to_code == to_code:
            pkg.install_from_path(p.download())
            return True
    return False


def _argos(text: str, source: str, target: str) -> str:
    import argostranslate.translate as tr

    with _argos_lock:  # avoid parallel package downloads
        if _argos_ensure(source, target):
            steps = [(source, target)]
        elif source != "en" and target != "en" and _argos_ensure(source, "en") and _argos_ensure("en", target):
            steps = [(source, "en"), ("en", target)]  # pivot through English
        else:
            raise TranslationError(f"Argos has no language package for {source} → {target}.")

    for frm, to in steps:
        text = "\n".join(tr.translate(chunk, frm, to) for chunk in _chunks(text))
    return text


# ---------- DeepL ----------
def _deepl(text: str, source: str, target: str) -> str:
    if not config.DEEPL_API_KEY:
        raise TranslationError("DEEPL_API_KEY is not set in .env.")
    import deepl

    # DeepL needs a regional variant for some target languages.
    target_code = {"en": "EN-US", "pt": "PT-BR"}.get(target, target.upper())
    client = deepl.DeepLClient(config.DEEPL_API_KEY)
    try:
        results = client.translate_text(list(_chunks(text)), source_lang=source.upper() or None, target_lang=target_code)
    except deepl.DeepLException as exc:
        raise TranslationError(f"DeepL: {exc}") from exc
    return "\n".join(r.text for r in results)


# ---------- Google Cloud Translation (Basic / v2 REST, API key) ----------
GOOGLE_URL = "https://translation.googleapis.com/language/translate/v2"


def _google(text: str, source: str, target: str) -> str:
    if not config.GOOGLE_TRANSLATE_API_KEY:
        raise TranslationError("GOOGLE_TRANSLATE_API_KEY is not set in .env.")
    out = []
    for chunk in _chunks(text):
        body = urllib.parse.urlencode(
            {"q": chunk, "target": target, "source": source, "format": "text"}
        ).encode()
        req = urllib.request.Request(
            f"{GOOGLE_URL}?key={urllib.parse.quote(config.GOOGLE_TRANSLATE_API_KEY)}", data=body, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as exc:
            raise TranslationError(f"Google: {exc.code} {exc.read().decode(errors='replace')[:300]}") from exc
        out.append(data["data"]["translations"][0]["translatedText"])
    return "\n".join(out)


PROVIDERS = {
    "argos": ("Argos (local, free)", _argos),
    "deepl": ("DeepL (API)", _deepl),
    "google": ("Google Cloud (API)", _google),
}


def available_providers() -> list[dict]:
    configured = {"argos": importlib.util.find_spec("argostranslate") is not None, "deepl": bool(config.DEEPL_API_KEY), "google": bool(config.GOOGLE_TRANSLATE_API_KEY)}
    return [{"id": k, "label": v[0], "enabled": configured[k]} for k, v in PROVIDERS.items()]


def translate(provider: str, text: str, source: str, target: str) -> str:
    if provider not in PROVIDERS:
        raise TranslationError(f"Unknown provider: {provider}")
    if source == target:
        return text
    return PROVIDERS[provider][1](text, source, target)
