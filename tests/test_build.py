"""The build command: sample content in, pages or clear errors out."""
import re


def assert_in_order(text, *parts):
    positions = [text.index(part) for part in parts]
    assert positions == sorted(positions)


def test_links_appear_in_file_order_on_both_pages(site):
    for page in site.pages().values():
        assert_in_order(
            page,
            'href="mailto:sam@example.test"',
            'href="https://zeta.example/sam"',
            'href="https://alpha.example/sam"',
        )


def test_each_page_shows_only_its_own_language(site):
    pages = site.pages()
    assert '<html lang="en"' in pages["en"]
    assert '<html lang="pt-BR"' in pages["pt"]
    for text in ("Makes samples.", "A wind tool.", "A heavy game.", ">Email<"):
        assert text in pages["en"]
        assert text not in pages["pt"]
    for text in ("Faz amostras.", "Uma ferramenta de vento.", "Um jogo pesado.", ">E-mail<"):
        assert text in pages["pt"]
        assert text not in pages["en"]


def test_text_that_is_the_same_in_both_languages_is_written_once(site):
    for page in site.pages().values():
        assert "Sample Person" in page
        assert ">Zeta<" in page


def test_projects_appear_in_file_order_with_their_source(site):
    for page in site.pages().values():
        assert_in_order(
            page,
            'href="https://github.com/sam/second-wind"',
            "Second Wind",
            "GitHub",
            'href="https://sam.itch.example/anvil"',
            "Anvil",
            "itch.io",
        )


def test_a_project_from_an_unknown_site_still_builds(site):
    site.content["projects"][0]["source"] = "Some New Place"
    for page in site.pages().values():
        assert "Some New Place" in page


def test_optional_project_details_are_shown_when_present(site):
    (site.content_dir / "images" / "wind.png").write_bytes(b"pixels")
    site.content["projects"][0].update(
        image={"file": "wind.png", "alt": {"en": "A windmill", "pt": "Um moinho"}},
        tags=["Python", "Weather"],
        status={"en": "In development", "pt": "Em desenvolvimento"},
    )
    pages = site.pages()
    for page in pages.values():
        assert "Python" in page and "Weather" in page
    assert 'alt="A windmill"' in pages["en"] and "In development" in pages["en"]
    assert 'alt="Um moinho"' in pages["pt"] and "Em desenvolvimento" in pages["pt"]
    assert 'src="images/wind.png"' in pages["en"]
    assert 'src="../images/wind.png"' in pages["pt"]
    assert (site.output_dir / "images" / "wind.png").read_bytes() == b"pixels"


def test_a_project_without_an_image_gets_a_placeholder(site):
    for page in site.pages().values():
        assert "<img" not in page
        assert page.count('class="cover placeholder"') == 2


def test_special_characters_are_escaped(site):
    site.content["projects"][0]["title"] = "<script>alert(1)</script> & co"
    for page in site.pages().values():
        assert "<script>alert(1)" not in page
        assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; co" in page


def test_the_accent_colour_comes_from_the_site_settings(site):
    site.content["site"]["accent"] = "#123456"
    for page in site.pages().values():
        assert "#123456" in page


def test_pages_point_to_each_other_for_search_engines_and_previews(site):
    pages = site.pages()
    for page in pages.values():
        assert '<link rel="alternate" hreflang="en" href="https://example.test/">' in page
        assert '<link rel="alternate" hreflang="pt-BR" href="https://example.test/pt/">' in page
    assert '<link rel="canonical" href="https://example.test/">' in pages["en"]
    assert '<link rel="canonical" href="https://example.test/pt/">' in pages["pt"]
    assert '<meta name="description" content="Makes samples.">' in pages["en"]
    assert '<meta name="description" content="Faz amostras.">' in pages["pt"]
    assert "<title>Sample Person – Links and projects</title>" in pages["en"]
    assert "<title>Sample Person – Links e projetos</title>" in pages["pt"]
    assert '<meta property="og:title" content="Sample Person – Links and projects">' in pages["en"]
    assert '<meta property="og:title" content="Sample Person – Links e projetos">' in pages["pt"]
    assert 'content="https://example.test/social.png"' in pages["en"]
    assert (site.output_dir / "social.png").is_file()


def test_the_page_makes_no_third_party_requests(site):
    for page in site.pages().values():
        for url in re.findall(r'(?:src|srcset)="([^"]+)"|<link rel="(?:stylesheet|icon)"[^>]*href="([^"]+)"', page):
            assert "//" not in "".join(url)


def test_files_removed_from_the_content_disappear_from_the_output(site):
    image = site.content_dir / "images" / "old.png"
    image.write_bytes(b"old")
    site.pages()
    image.unlink()
    site.pages()
    assert not (site.output_dir / "images" / "old.png").exists()
