"""Browser end-to-end tests: real server, real Chrome, stand-in Whisper model and Argos."""
import re

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def _upload(page, base, media, name="speech.m4a", title="E2E meeting", speaker="Ana Lopez", date="2026-09-15"):
    page.goto(base + "/")
    page.set_input_files("#file", str(media / name))
    expect(page.locator("#drop-text")).to_have_text(name)
    page.fill("input[name=title]", title)
    page.fill("input[name=speaker]", speaker)
    page.fill("input[name=recorded_date]", date)
    page.click("#upload-btn")
    page.wait_for_url(re.compile(r"/t/\d+$"))


def test_upload_transcribe_view(page, live_server, media):
    _upload(page, live_server, media, "speech.mp4")
    expect(page.locator("#text")).to_contain_text("Welcome to the meeting.", timeout=15000)
    expect(page.locator(".meta")).to_contain_text("Ana Lopez · 2026-09-15")
    expect(page.locator("h1")).to_have_text("E2E meeting")


def test_rejects_unsupported_file(page, live_server, media):
    page.goto(live_server + "/")
    page.set_input_files("#file", str(media / "bad.txt"))
    page.fill("input[name=title]", "x")
    page.fill("input[name=speaker]", "y")
    page.click("#upload-btn")
    expect(page.locator("#upload-msg")).to_contain_text("Unsupported file type '.txt'")
    expect(page.locator("#upload-btn")).to_be_enabled()


def test_required_fields_block_submit(page, live_server, media):
    page.goto(live_server + "/")
    page.set_input_files("#file", str(media / "speech.m4a"))
    page.click("#upload-btn")
    assert page.url.rstrip("/") == live_server  # browser validation kept us on the page
    assert page.locator("input[name=title]").evaluate("el => el.validity.valueMissing")


def test_search_edit_translate_delete(page, live_server, media):
    _upload(page, live_server, media, title="Budget review", speaker="Carlos Ruiz")
    expect(page.locator("#text")).to_be_visible(timeout=15000)
    detail_url = page.url

    # live search
    page.goto(live_server + "/")
    page.fill("input[type=search]", "Carlos")
    expect(page.locator("#list")).to_contain_text("Budget review")
    page.fill("input[type=search]", "zzzz-nothing")
    expect(page.locator("#list")).to_contain_text("No transcripts match")

    # edit
    page.goto(detail_url)
    page.click("text=Edit")
    expect(page.locator("#edit-form")).to_be_visible()
    expect(page.locator("#text")).to_be_hidden()
    page.fill("#edit-form input[name=title]", "Budget review v2")
    page.fill("#edit-form textarea", "Edited line.")
    page.click("#edit-form >> text=Save")
    expect(page.locator("h1")).to_have_text("Budget review v2")
    expect(page.locator("#text")).to_have_text("Edited line.")

    # translate (provider dropdown + target language)
    page.select_option("select[name=provider]", "argos")
    page.select_option("select[name=target_lang]", "es")
    page.click(".translate-form button")
    expect(page.locator(".translation").first).to_contain_text("[en->es] Edited line.")
    expect(page.locator("select[name=provider] option[value=deepl]")).to_be_disabled()

    # downloads
    with page.expect_download() as dl:
        page.click("a[href$='download.srt']")
    assert dl.value.suggested_filename == "Budget_review_v2.srt"

    # delete translation, then transcript
    page.once("dialog", lambda d: d.accept())
    page.locator(".translation .btn.danger").first.click()
    expect(page.locator(".translation")).to_have_count(0)
    page.once("dialog", lambda d: d.accept())
    page.click("form[action$='/delete'] button")
    page.wait_for_url(live_server + "/")
    expect(page.locator("#list")).not_to_contain_text("Budget review v2")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_theme_and_no_external_requests(chrome, live_server, scheme):
    ctx = chrome.new_context(color_scheme=scheme)
    page = ctx.new_page()
    hosts = set()
    page.on("request", lambda r: hosts.add(re.sub(r"^https?://([^/]+).*", r"\1", r.url)))
    page.goto(live_server + "/")
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert (bg == "rgb(15, 17, 21)") == (scheme == "dark")
    assert hosts == {live_server.split("//")[1]}
    ctx.close()


def test_mobile_layout_has_no_horizontal_scroll(chrome, live_server):
    ctx = chrome.new_context(viewport={"width": 375, "height": 800})
    page = ctx.new_page()
    page.goto(live_server + "/")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    title_box = page.locator("input[name=title]").bounding_box()
    speaker_box = page.locator("input[name=speaker]").bounding_box()
    assert speaker_box["y"] > title_box["y"]  # fields stack in one column
    ctx.close()
