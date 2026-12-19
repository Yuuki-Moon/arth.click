"""Sample content, separate from the real content, and a way to run the build."""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent


def sample_content():
    return {
        "site": {
            "url": "https://example.test",
            "name": "Sample Person",
            "bio": {"en": "Makes samples.", "pt": "Faz amostras."},
            "accent": "#e8590c",
        },
        "links": [
            {"label": {"en": "Email", "pt": "E-mail"}, "url": "mailto:sam@example.test"},
            {"label": "Zeta", "url": "https://zeta.example/sam"},
            {"label": "Alpha", "url": "https://alpha.example/sam"},
        ],
        "projects": [
            {
                "title": "Second Wind",
                "url": "https://github.com/sam/second-wind",
                "source": "GitHub",
                "description": {"en": "A wind tool.", "pt": "Uma ferramenta de vento."},
            },
            {
                "title": "Anvil",
                "url": "https://sam.itch.example/anvil",
                "source": "itch.io",
                "description": {"en": "A heavy game.", "pt": "Um jogo pesado."},
            },
        ],
    }


class Site:
    """A content directory on disk plus the build command run against it."""

    def __init__(self, tmp_path):
        self.content = sample_content()
        self.content_dir = tmp_path / "content"
        self.output_dir = tmp_path / "out"
        (self.content_dir / "images").mkdir(parents=True)

    def build(self):
        for name, data in self.content.items():
            text = data if isinstance(data, str) else yaml.safe_dump(data, allow_unicode=True)
            (self.content_dir / f"{name}.yaml").write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(ROOT / "build.py"), str(self.content_dir), str(self.output_dir)],
            capture_output=True,
            text=True,
        )

    def pages(self):
        result = self.build()
        assert result.returncode == 0, result.stderr
        return {
            "en": (self.output_dir / "index.html").read_text(encoding="utf-8"),
            "pt": (self.output_dir / "pt" / "index.html").read_text(encoding="utf-8"),
        }

    def errors(self):
        result = self.build()
        assert result.returncode != 0, "the build should have failed"
        assert "Traceback" not in result.stderr
        return result.stderr


@pytest.fixture
def site(tmp_path):
    return Site(tmp_path)
