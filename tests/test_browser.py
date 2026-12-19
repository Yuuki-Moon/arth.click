"""The built site in a real browser: language behaviour and readable colours."""
import functools
import http.server
import threading

import pytest
from playwright.sync_api import sync_playwright


# The contrast ratio between an element's text and its nearest solid background.
CONTRAST = """selector => {
  const canvas = document.createElement('canvas').getContext('2d');
  const pixel = colour => {
    canvas.clearRect(0, 0, 1, 1);
    canvas.fillStyle = colour;
    canvas.fillRect(0, 0, 1, 1);
    return [...canvas.getImageData(0, 0, 1, 1).data];
  };
  const luminance = rgba => {
    const [r, g, b] = rgba.slice(0, 3).map(v => v / 255)
      .map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const element = document.querySelector(selector);
  let behind = element;
  while (pixel(getComputedStyle(behind).backgroundColor)[3] < 255) behind = behind.parentElement;
  const levels = [getComputedStyle(element).color, getComputedStyle(behind).backgroundColor]
    .map(colour => luminance(pixel(colour))).sort((a, b) => b - a);
  return (levels[0] + 0.05) / (levels[1] + 0.05);
}"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture
def address(site):
    site.pages()
    handler = functools.partial(QuietHandler, directory=str(site.output_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()
    server.server_close()


@pytest.fixture
def visit(browser, address):
    """Open a path as a new visitor with the given browser languages."""
    contexts = []

    def open_page(path="", languages=("en-US",), storage=True, **options):
        context = browser.new_context(locale=languages[0], **options)
        contexts.append(context)
        context.add_init_script(
            f"Object.defineProperty(navigator, 'languages', {{get: () => {list(languages)!r}}})"
        )
        if not storage:
            context.add_init_script(
                "Object.defineProperty(window, 'localStorage', {get() { throw new Error('blocked') }})"
            )
        page = context.new_page()
        page.goto(address + path)
        return page

    yield open_page
    for context in contexts:
        context.close()


def assert_shows(page, language):
    text = {"en": "Makes samples.", "pt": "Faz amostras."}[language]
    page.get_by_text(text).wait_for(timeout=3000)


@pytest.mark.parametrize(
    "languages, expected",
    [
        (["pt-BR"], "pt"),
        (["pt-PT"], "pt"),
        (["pt"], "pt"),
        (["en-US"], "en"),
        (["de-DE"], "en"),
        (["en-US", "pt-BR"], "en"),
        (["pt-BR", "en-US"], "pt"),
    ],
)
def test_first_visit_follows_the_preferred_browser_language(visit, languages, expected):
    assert_shows(visit(languages=languages), expected)


def test_choosing_english_is_remembered(visit, address):
    page = visit(languages=["pt-BR"])
    page.get_by_role("link", name="English").click()
    assert_shows(page, "en")
    page.goto("about:blank")
    page.goto(address)
    assert_shows(page, "en")


def test_choosing_portuguese_is_remembered(visit, address):
    page = visit(languages=["en-US"])
    page.get_by_role("link", name="Português").click()
    assert_shows(page, "pt")
    page.goto("about:blank")
    page.goto(address)
    assert_shows(page, "pt")


def test_a_direct_portuguese_link_stays_portuguese(visit):
    assert_shows(visit("pt/", languages=["en-US"]), "pt")


def test_the_switch_works_when_storage_is_blocked(visit):
    page = visit(languages=["pt-BR"], storage=False)
    assert_shows(page, "pt")
    page.get_by_role("link", name="English").click()
    assert_shows(page, "en")


def test_everything_works_without_javascript(visit):
    page = visit(languages=["pt-BR"], java_script_enabled=False)
    assert_shows(page, "en")
    page.get_by_role("link", name="Português").click()
    assert_shows(page, "pt")
    page.get_by_role("link", name="English").click()
    assert_shows(page, "en")


@pytest.mark.parametrize("accent", ["#e8590c", "#ffd43b", "#1a1a5e", "#ffffff", "#000000"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_accent_coloured_text_is_readable_for_any_accent(site, visit, accent, scheme):
    site.content["site"]["accent"] = accent
    site.pages()
    page = visit(color_scheme=scheme)
    for selector in (".source", ".placeholder"):
        assert page.evaluate(CONTRAST, selector) >= 4.5


@pytest.mark.parametrize("path", ["", "pt/"])
def test_the_pixel_fonts_load_from_the_site_itself(visit, path):
    page = visit(path)
    loaded = page.evaluate("document.fonts.ready.then(fonts => [...fonts].map(f => [f.family, f.status]))")
    assert len(loaded) == 2
    assert all(status == "loaded" for _, status in loaded)
