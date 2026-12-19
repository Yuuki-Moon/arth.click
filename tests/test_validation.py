"""The build command refuses bad content and says what to fix."""
import pytest


def change(content, path, value):
    """Set content[path...] to value, or delete it when value is None."""
    target = content
    for key in path[:-1]:
        target = target[key]
    if value is None:
        del target[path[-1]]
    else:
        target[path[-1]] = value


@pytest.mark.parametrize(
    "path, value, expected",
    [
        (("site", "name"), None, ["site.yaml", "name", "missing"]),
        (("site", "bio", "pt"), None, ["site.yaml", "bio.pt", "missing"]),
        (("site", "accent"), "orange-ish", ["site.yaml", "accent", "#"]),
        (("site", "url"), "example.test", ["site.yaml", "url"]),
        (("links", 1, "url"), None, ["links.yaml", "entry 2 (Zeta)", "url", "missing"]),
        (("links", 1, "label"), "", ["links.yaml", "entry 2", "label", "missing"]),
        (("links", 0, "label", "pt"), None, ["links.yaml", "entry 1 (Email)", "label.pt", "missing"]),
        (("links", 1, "url"), "zeta.example/sam", ["links.yaml", "entry 2 (Zeta)", "url", "https://"]),
        (("links", 1, "url"), "javascript:alert(1)", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "url"), "https://", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "url"), "https://zeta.example:abc/", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "url"), "https://..", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "url"), "https://zeta<.example", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "url"), "https://zeta/sam", ["links.yaml", "entry 2 (Zeta)", "url"]),
        (("links", 1, "colour"), "red", ["links.yaml", "entry 2 (Zeta)", "colour", "unknown"]),
        (("projects", 1, "title"), None, ["projects.yaml", "entry 2", "title", "missing"]),
        (("projects", 1, "source"), None, ["projects.yaml", "entry 2 (Anvil)", "source", "missing"]),
        (("projects", 1, "description", "en"), None, ["projects.yaml", "entry 2 (Anvil)", "description.en", "missing"]),
        (("projects", 1, "description"), "Only one", ["projects.yaml", "entry 2 (Anvil)", "description", "en", "pt"]),
        (("projects", 1, "status"), {"en": "Done"}, ["projects.yaml", "entry 2 (Anvil)", "status.pt", "missing"]),
        (("projects", 1, "tags"), "Python", ["projects.yaml", "entry 2 (Anvil)", "tags", "list"]),
        (
            ("projects", 1, "image"),
            {"file": "nope.png", "alt": {"en": "a", "pt": "b"}},
            ["projects.yaml", "entry 2 (Anvil)", "image.file", "nope.png"],
        ),
        (
            ("projects", 1, "image"),
            {"file": "../site.yaml", "alt": {"en": "a", "pt": "b"}},
            ["projects.yaml", "entry 2 (Anvil)", "image.file"],
        ),
        (("projects", 1, "image"), {"file": "nope.png"}, ["projects.yaml", "entry 2 (Anvil)", "image.alt", "missing"]),
        (("links",), {"label": "Zeta"}, ["links.yaml", "list"]),
        (("links",), "- label: [unclosed", ["links.yaml", "line"]),
    ],
)
def test_a_mistake_is_reported_with_its_file_entry_and_field(site, path, value, expected):
    change(site.content, path, value)
    errors = site.errors()
    for part in expected:
        assert part in errors
    assert not site.output_dir.exists()


def test_several_mistakes_are_reported_together(site):
    del site.content["site"]["name"]
    del site.content["links"][1]["url"]
    del site.content["projects"][0]["description"]["pt"]
    errors = site.errors()
    assert "site.yaml" in errors and "links.yaml" in errors and "projects.yaml" in errors


def test_a_missing_file_is_reported(site):
    site.build()
    (site.content_dir / "links.yaml").unlink()
    del site.content["links"]
    assert "links.yaml" in site.errors()


def test_a_failed_build_leaves_the_previous_site_alone(site):
    before = site.pages()
    del site.content["links"][1]["url"]
    site.errors()
    assert (site.output_dir / "index.html").read_text(encoding="utf-8") == before["en"]


@pytest.mark.parametrize("empty", ["links", "projects"])
def test_an_empty_list_is_allowed(site, empty):
    site.content[empty] = ""
    site.pages()


def test_the_output_cannot_overwrite_the_content(site):
    image = site.content_dir / "images" / "keep.png"
    image.write_bytes(b"keep")
    site.output_dir = site.content_dir
    assert "output" in site.errors()
    assert image.read_bytes() == b"keep"
    assert not (site.content_dir / "index.html").exists()


def test_a_forgotten_dash_between_entries_is_reported(site):
    site.content["links"] = (
        "- label: LinkedIn\n"
        "  url: https://linkedin.example/sam\n"
        "  label: Mastodon\n"
        "  url: https://mastodon.example/sam\n"
    )
    errors = site.errors()
    assert "links.yaml, line 3" in errors
    assert "label appears twice" in errors


def test_an_unquoted_colon_in_a_text_is_explained(site):
    site.content["links"] = "- label: Zeta: the site\n  url: https://zeta.example\n"
    errors = site.errors()
    assert "links.yaml, line 1" in errors
    assert "quotes" in errors


@pytest.mark.parametrize("title", ["2048", "2024-13-45", "Yes", "1.10"])
def test_unquoted_numbers_dates_and_words_are_ordinary_text(site, title):
    site.content["projects"] = (
        f"- title: {title}\n"
        "  url: https://games.example\n"
        "  source: Games\n"
        "  description: {en: A game., pt: Um jogo.}\n"
        f"  tags: [{title}]\n"
    )
    for page in site.pages().values():
        assert page.count(f">{title}<") == 2
